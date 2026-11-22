"""The Python profile passes on the reference service, and each broken copy fails its own gate only.

Run: uv run python -P -m unittest discover -s tests
The PythonProfile class needs the pinned gitleaks and osv-scanner on PATH (`verify.py --preflight`); without
them it fails, unless AEK_ALLOW_SKIP=1 is set outside CI.
"""
import concurrent.futures
import getpass
import json
import os
import py_compile
import pathlib
import re
import secrets
import shutil
import string
import tarfile
import subprocess
import sys
import tempfile
import unittest

import jsonschema

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))
import python_profile  # noqa: E402  # pyright: ignore[reportMissingImports]

ROOT = pathlib.Path(__file__).resolve().parent.parent
SERVICE = ROOT / "examples" / "python-service"
SCHEMA = json.loads((ROOT / "schemas" / "evidence.schema.json").read_text())
GATES = ["locked sync", "lint", "format", "types", "secrets", "dependency audit", "static analysis",
         "import contracts", "tests"]
TOOLS = ["uv", "ruff", "ruff", "basedpyright", "gitleaks", "osv-scanner", "semgrep", "import-linter", "pytest"]


def require_pinned_tools():
    """These tests run the real scanners. Without the pinned ones they fail, with what to install. Only a
    run that sets AEK_ALLOW_SKIP=1 skips them instead, and never in CI: a green run means they ran."""
    code, lines = python_profile.preflight()
    if code:
        message = "; ".join(line.strip() for line in lines if not line.startswith("PASS"))
        if os.environ.get("AEK_ALLOW_SKIP") == "1" and not os.environ.get("CI"):
            raise unittest.SkipTest(message)
        raise RuntimeError(f"{message}. To skip these tests on a workstation, set AEK_ALLOW_SKIP=1")


def append(path, text):
    path.write_text(path.read_text() + text)


def break_format(target):
    append(target / "orders" / "domain.py", "\n\ndef double( value: int ) -> int:\n    return value * 2\n")


def break_types(target):
    append(target / "orders" / "domain.py", '\n\ndef label() -> int:\n    return "text"\n')


def break_tests(target):
    path = target / "orders" / "domain.py"
    path.write_text(path.read_text().replace("order.unit_price_cents * order.quantity", "order.unit_price_cents + order.quantity"))


def shadow_pytest(target):
    # A module named like the test runner must not replace it: the broken test still has to fail.
    break_tests(target)
    (target / "pytest.py").write_text("import sys\n\nsys.exit(0)\n")


def shadow_import_linter_dependency(target):
    # import-linter puts the target first on the import path and then imports typing_extensions.
    break_import_contract(target)
    (target / "typing_extensions.py").write_text("import sys\n\nsys.exit(0)\n")


def shadow_with_bytecode(target):
    # A compiled module with no source is imported just like a .py file.
    break_import_contract(target)
    source = target / "typing_extensions.py"
    source.write_text("import sys\n\nsys.exit(0)\n")
    py_compile.compile(str(source), cfile=str(target / "typing_extensions.pyc"))
    source.unlink()


def hide_code_in_a_skipped_folder(target):
    # node_modules/ is excluded by default by Ruff, basedpyright and Semgrep; named explicitly, it is checked.
    (target / "node_modules").mkdir()
    build_sql_from_strings(target)
    (target / "orders" / "report.py").rename(target / "node_modules" / "report.py")


def hide_code_in_a_large_file(target):
    # Semgrep skips files of 1 MB or more unless told otherwise.
    build_sql_from_strings(target)
    path = target / "orders" / "report.py"
    path.write_text(path.read_text() + "\n\n# " + "x" * 1_100_000 + "  # noqa: E501\n")


def hide_code_behind_a_stub(target):
    # basedpyright reads a stub instead of the module beside it, so the stub's types win.
    (target / "orders" / "domain.pyi").write_text(
        "from typing import Any\n\ndef __getattr__(name: str) -> Any: ...\n")


def name_a_file_like_an_option(target):
    # Read as an option, this name would switch every lint rule off; passed as ./name it is just a file.
    (target / '--config=lint.ignore=["ALL"]#.py').write_text("")
    append(target / "orders" / "domain.py", "\n\ndef unused() -> None:\n    x = 1\n")


def hide_errors_in_a_baseline(target):
    # basedpyright reads .basedpyright/baseline.json from the target by default and hides what it lists.
    break_types(target)
    subprocess.run([str(ROOT / ".venv" / "bin" / "basedpyright"), "--writebaseline", "./orders/domain.py"],
                   cwd=target, capture_output=True, check=False)
    assert (target / ".basedpyright" / "baseline.json").is_file()


def empty_the_contracts(target):
    # A root package and no contracts: lint-imports reports "0 kept, 0 broken" and exits 0.
    (target / ".importlinter").write_text("[importlinter]\nroot_package = orders\n")


def start_a_name_with_a_space(target):
    # The leading space must survive the file listing, or the file drops out of scope unchecked.
    (target / " leading.py").write_text('x: int = "s"\n')


def plant_a_virtual_environment(target):
    # basedpyright would run a .venv/bin/python it finds in the target; this one leaves a marker if run.
    bin_dir = target / ".venv" / "bin"
    bin_dir.mkdir(parents=True)
    (target / ".venv" / "pyvenv.cfg").write_text("home = /usr/bin\n")
    python = bin_dir / "python"
    python.write_text(f'#!/bin/sh\ntouch "{target / "MARKER"}"\nexec "{sys.executable}" "$@"\n')
    python.chmod(0o755)


def break_import_contract(target):
    path = target / "orders" / "domain.py"
    path.write_text(path.read_text().replace(
        "from dataclasses import dataclass\n", "from dataclasses import dataclass\n\nfrom orders import adapters  # noqa: F401\n"))


def plant_secret(target):
    # Generated here, never committed: a string shaped like a GitHub token, in a file Ruff does not read.
    token = "ghp_" + "".join(secrets.choice(string.ascii_letters + string.digits) for _ in range(36))
    (target / "deploy.env").write_text(f"GITHUB_TOKEN={token}\n")


def plant_secret_on_gitleaks_allowlist(target):
    # `gitleaks dir` skips any venv/lib/ by its default allowlist; the profile scans it anyway. It sits one level
    # down because a top-level venv/ would shadow the standard library's venv module.
    token = "ghp_" + "".join(secrets.choice(string.ascii_letters + string.digits) for _ in range(36))
    (target / "deploy" / "venv" / "lib").mkdir(parents=True)
    (target / "deploy" / "venv" / "lib" / "site.cfg").write_text(f"GITHUB_TOKEN={token}\n")


def plant_secret_after_a_nul_byte(target):
    # A NUL byte at the start must not make the file count as binary and go unscanned.
    token = "ghp_" + "".join(secrets.choice(string.ascii_letters + string.digits) for _ in range(36))
    (target / "settings.env").write_bytes(b"\0\n" + f"GITHUB_TOKEN={token}\n".encode())


def plant_secret_behind_archive_magic(target):
    # A file that sorts first and starts like a zip must not turn the whole stream into an archive.
    (target / "!.zip").write_bytes(b"PK\x03\x04" + b"\0" * 64)
    plant_secret(target)


def plant_secret_behind_a_tar_header(target):
    # A tar header's magic is at offset 257, past the fixed first line, and its name field can begin with
    # that line. The first-sorting file completes such a header; only the scanned-bytes check stops it.
    head = python_profile.STREAM_HEAD
    header = tarfile.TarInfo(name=head.decode() + "x").tobuf(format=tarfile.USTAR_FORMAT)
    assert header.startswith(head)
    (target / "!.bin").write_bytes(header[len(head):])
    plant_secret(target)


def add_vulnerable_dependency(target):
    # A lock that names urllib3 1.24.1 (GHSA-mh33-7rrq-662w and others). Nothing is installed from it.
    (target / "uv.lock").write_text(
        'version = 1\nrequires-python = ">=3.12"\n\n[[package]]\nname = "urllib3"\nversion = "1.24.1"\n'
        'source = { registry = "https://pypi.org/simple" }\n')


def build_sql_from_strings(target):
    # `noqa` silences Ruff's own S608, so only the kit's Semgrep rule is left to catch it.
    (target / "orders" / "report.py").write_text(
        'import sqlite3\n\n\ndef count(connection: sqlite3.Connection, table: str) -> int:\n'
        '    return connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]  # noqa: S608\n')


CASES = {
    "clean": (lambda target: None, None),
    "format": (break_format, "format"),
    "type": (break_types, "types"),
    "test": (break_tests, "tests"),
    "import contract": (break_import_contract, "import contracts"),
    "secret": (plant_secret, "secrets"),
    "secret on the gitleaks allowlist": (plant_secret_on_gitleaks_allowlist, "secrets"),
    "secret after a NUL byte": (plant_secret_after_a_nul_byte, "secrets"),
    "secret behind archive magic": (plant_secret_behind_archive_magic, "secrets"),
    "vulnerable dependency": (add_vulnerable_dependency, "dependency audit"),
    "sql from strings": (build_sql_from_strings, "static analysis"),
}
# Run with the cases above, but judged on the tests gate alone: the planted file also trips lint and types.
EXTRA = {"shadowed pytest": (shadow_pytest, "tests"),
         "shadowed typing_extensions": (shadow_import_linter_dependency, "import contracts"),
         "shadowed by bytecode": (shadow_with_bytecode, "import contracts"),
         "code in a skipped folder": (hide_code_in_a_skipped_folder, "static analysis"),
         "code in a large file": (hide_code_in_a_large_file, "static analysis"),
         "stub hides the code": (hide_code_behind_a_stub, "types"),
         "file named like an option": (name_a_file_like_an_option, "lint"),
         "errors in a baseline": (hide_errors_in_a_baseline, "types"),
         "no contracts": (empty_the_contracts, "import contracts"),
         "planted virtual environment": (plant_a_virtual_environment, None),
         "secret behind a tar header": (plant_secret_behind_a_tar_header, "secrets")}


def run_profile(target, evidence, *extra, env=None):
    result = subprocess.run([sys.executable, "-I", str(ROOT / "scripts" / "verify.py"), "--profile", "python",
                             "--target", str(target), "--evidence", str(evidence), *extra],
                            capture_output=True, text=True, env=env)
    records = json.loads(evidence.read_text())["records"] if evidence.exists() else []
    return result, {gate: record["status"] for gate, record in zip(GATES, records)}, records


class PythonProfile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        require_pinned_tools()
        cls.tmp = tempfile.TemporaryDirectory()
        work = pathlib.Path(cls.tmp.name)

        def one(item):
            name, (mutate, _) = item
            target = work / name.replace(" ", "-")
            shutil.copytree(SERVICE, target, ignore=shutil.ignore_patterns("__pycache__", ".*_cache"))
            shutil.copy2(ROOT / "uv.lock", target / "uv.lock")  # the lock that governs the service
            shutil.copy2(ROOT / "osv-scanner.toml", target / "osv-scanner.toml")  # accepted advisories
            mutate(target)
            return name, (*run_profile(target, work / f"{target.name}.json"), (target / "MARKER").exists())

        with concurrent.futures.ThreadPoolExecutor() as pool:
            results = dict(pool.map(one, {**CASES, **EXTRA}.items()))
        cls.runs = {name: result[:3] for name, result in results.items()}
        cls.marked = {name for name, result in results.items() if result[3]}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_semgrep_needs_no_write_access_to_the_home_folder(self):
        # The kit's sandbox does not let a command write ~/.semgrep (the ORD-1 rehearsal): here it is a file.
        with tempfile.TemporaryDirectory() as tmp:
            work = pathlib.Path(tmp)
            target = work / "service"
            shutil.copytree(SERVICE, target, ignore=shutil.ignore_patterns("__pycache__", ".*_cache"))
            shutil.copy2(ROOT / "uv.lock", target / "uv.lock")
            shutil.copy2(ROOT / "osv-scanner.toml", target / "osv-scanner.toml")  # accepted advisories
            (work / "home").mkdir()
            (work / "home" / ".semgrep").write_text("not a folder\n")
            result, statuses, _ = run_profile(target, work / "evidence.json", env={**{k: v for k, v in os.environ.items() if k not in (
                "XDG_CONFIG_HOME", "SEMGREP_LOG_FILE", "SEMGREP_SETTINGS_FILE")}, "HOME": str(work / "home")})
            self.assertEqual(statuses.get("static analysis"), "pass", result.stdout + result.stderr)

    def test_reference_service_passes_every_gate(self):
        result, statuses, records = self.runs["clean"]
        self.assertEqual(statuses, dict.fromkeys(GATES, "pass"), result.stdout + result.stderr)
        self.assertEqual(result.returncode, 0)
        self.assertEqual([r["tool"] for r in records], TOOLS)

    def test_each_broken_copy_fails_its_own_gate_only(self):
        for name, (_, gate) in CASES.items():
            if gate is None:
                continue
            with self.subTest(case=name):
                result, statuses, _ = self.runs[name]
                self.assertEqual(statuses, {**dict.fromkeys(GATES, "pass"), gate: "fail"}, result.stdout + result.stderr)
                self.assertEqual(result.returncode, 1)

    def test_a_target_module_that_shadows_an_installed_one_blocks_the_gates_that_load_it(self):
        for case, module in (("shadowed pytest", "pytest"), ("shadowed typing_extensions", "typing_extensions"),
                             ("shadowed by bytecode", "typing_extensions")):
            with self.subTest(case=case):
                result, statuses, records = self.runs[case]
                self.assertEqual((statuses["import contracts"], statuses["tests"]), ("blocked", "blocked"),
                                 result.stdout + result.stderr)
                self.assertEqual(result.returncode, 1)
                self.assertIn(f"the target shadows installed modules: {module}", records[-1]["notes"])

    def test_code_the_tools_skip_by_default_is_still_checked_or_blocked(self):
        result, statuses, records = self.runs["code in a skipped folder"]
        # Semgrep scans the explicitly named file; basedpyright still skips node_modules, so says it checked fewer.
        self.assertEqual(statuses, {**dict.fromkeys(GATES, "pass"), "types": "blocked", "static analysis": "fail"},
                         result.stdout + result.stderr)
        self.assertIn("basedpyright checked 5 of 6 files in scope", records[3]["notes"])
        result, statuses, _ = self.runs["code in a large file"]
        self.assertEqual(statuses, {**dict.fromkeys(GATES, "pass"), "static analysis": "fail"}, result.stdout + result.stderr)

    def test_a_stub_beside_its_module_blocks_the_type_check(self):
        result, statuses, records = self.runs["stub hides the code"]
        self.assertEqual(statuses, {**dict.fromkeys(GATES, "pass"), "types": "blocked"}, result.stdout + result.stderr)
        self.assertIn("./orders/domain.py", records[3]["notes"])

    def test_a_file_named_like_an_option_is_checked_as_a_file(self):
        result, statuses, _ = self.runs["file named like an option"]
        self.assertEqual(statuses, {**dict.fromkeys(GATES, "pass"), "lint": "fail"}, result.stdout + result.stderr)

    def test_inside_git_the_scope_is_what_git_lists_and_the_lock_is_found_above(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = pathlib.Path(tmp) / "repo"
            target = repo / "service"
            shutil.copytree(SERVICE, target, ignore=shutil.ignore_patterns("__pycache__", ".*_cache"))
            shutil.copy2(ROOT / "uv.lock", repo / "uv.lock")
            shutil.copy2(ROOT / "osv-scanner.toml", repo / "osv-scanner.toml")  # accepted advisories
            (target / "orders" / "scratch.py").write_text("import os\n")  # ignored by git, so out of scope
            (repo / ".gitignore").write_text("scratch.py\n")
            for args in (["init", "-q"], ["add", "-A"], ["-c", "user.name=t", "-c", "user.email=t@example.invalid",
                                                         "commit", "-qm", "t"]):
                subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)
            (target / "orders" / "__init__.py").unlink()  # tracked but gone: dropped from scope
            start_a_name_with_a_space(target)  # untracked but not ignored: in scope, so its type error is found
            result, statuses, records = run_profile(target, pathlib.Path(tmp) / "evidence.json")
        self.assertEqual(statuses, {**dict.fromkeys(GATES, "pass"), "types": "fail"},
                         result.stdout + result.stderr)
        self.assertRegex(records[0]["commit_sha"], "^[0-9a-f]{40}$")
        self.assertTrue(records[5]["command"].endswith("/repo/uv.lock"), records[5]["command"])
        self.assertIn("<5 files>", records[1]["command"])
        self.assertTrue(all("uncommitted changes in the target" in r["notes"] for r in records))

    def test_a_baseline_in_the_target_does_not_hide_type_errors(self):
        result, statuses, _ = self.runs["errors in a baseline"]
        self.assertEqual(statuses, {**dict.fromkeys(GATES, "pass"), "types": "fail"}, result.stdout + result.stderr)

    def test_an_import_linter_config_with_no_contracts_is_blocked(self):
        result, statuses, records = self.runs["no contracts"]
        self.assertEqual(statuses, {**dict.fromkeys(GATES, "pass"), "import contracts": "blocked"},
                         result.stdout + result.stderr)
        self.assertEqual(records[7]["notes"], "import-linter found no contracts, so nothing was checked")

    def test_no_gate_runs_an_interpreter_from_the_target(self):
        result, statuses, _ = self.runs["planted virtual environment"]
        self.assertEqual(statuses, dict.fromkeys(GATES, "pass"), result.stdout + result.stderr)
        self.assertEqual(self.marked, set())

    def test_a_stream_gitleaks_reads_as_an_archive_is_blocked(self):
        result, statuses, records = self.runs["secret behind a tar header"]
        self.assertEqual(statuses, {**dict.fromkeys(GATES, "pass"), "secrets": "blocked"}, result.stdout + result.stderr)
        self.assertIn("gitleaks scanned less than the", records[4]["notes"])

    def test_every_evidence_file_is_schema_valid_and_timed(self):
        for name, (_, _, records) in self.runs.items():
            with self.subTest(case=name):
                jsonschema.validate({"schema_version": 1, "records": records}, SCHEMA)
                for record in records:
                    self.assertLessEqual(record["started_at"], record["completed_at"])
                    self.assertEqual(record["commit_sha"], None)  # the copies are outside any repository
                    self.assertEqual(record["adoption_grade"], "undeclared")

    def test_no_evidence_file_names_the_local_user_or_folders(self):
        # As a path part, not a bare word: on GitHub's runner the user is `runner`, also an evidence field.
        in_a_path = re.compile(rf"[/\\-]{re.escape(getpass.getuser())}([/\\-]|$)")
        for name, (_, _, records) in self.runs.items():
            with self.subTest(case=name):
                text = json.dumps(records)
                self.assertIsNone(in_a_path.search(text), text[:300])
                self.assertNotIn(str(ROOT), text)
                self.assertNotIn(str(pathlib.Path.home()), text)

    def test_planted_secret_is_not_copied_into_the_evidence(self):
        _, _, records = self.runs["secret"]
        self.assertEqual(len(records), len(GATES))
        self.assertNotIn("ghp_", json.dumps(records))

    def test_absent_binaries_are_blocked_never_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            bin_dir = pathlib.Path(tmp) / "bin"
            bin_dir.mkdir()
            for tool in ("uv", "git"):
                (bin_dir / tool).symlink_to(shutil.which(tool) or tool)
            env = {**os.environ, "PATH": os.pathsep.join([str(bin_dir), "/usr/bin", "/bin"])}  # system tools, no gitleaks or osv-scanner
            result, statuses, records = run_profile(SERVICE, pathlib.Path(tmp) / "evidence.json", env=env)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(statuses, {**dict.fromkeys(GATES, "pass"), "secrets": "blocked", "dependency audit": "blocked"},
                         result.stdout + result.stderr)
        blocked = [r for r in records if r["status"] == "blocked"]
        self.assertEqual([(r["exit_code"], r["artifact_sha256"]) for r in blocked], [(None, None)] * 2)
        self.assertEqual([r["notes"].split(";")[0] for r in blocked], ["gitleaks is not installed", "osv-scanner is not installed"])

    def test_a_target_with_nothing_to_check_is_blocked_never_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = pathlib.Path(tmp) / "empty"
            target.mkdir()
            (target / "README.md").write_text("# nothing here\n")
            result, statuses, _ = run_profile(target, pathlib.Path(tmp) / "evidence.json")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(statuses, {**dict.fromkeys(GATES, "blocked"), "locked sync": "pass", "secrets": "pass"},
                         result.stdout + result.stderr)

    def test_failed_sync_blocks_every_gate_that_needs_the_environment(self):
        with tempfile.TemporaryDirectory() as tmp:
            result, statuses, _ = run_profile(SERVICE, pathlib.Path(tmp) / "evidence.json", "--tools-project", tmp)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(statuses["locked sync"], "fail")
        for gate in ("lint", "format", "types", "tests", "import contracts", "static analysis"):
            self.assertEqual(statuses[gate], "blocked", gate)


class EvidenceSchema(unittest.TestCase):
    RECORD = {"schema_version": 1, "task_id": None, "repo": "r", "commit_sha": "a" * 40, "runner": "local",
              "environment": "e", "adoption_grade": "advisory", "profile": "python", "tool": "ruff",
              "command": "ruff check .", "exit_code": 0, "started_at": "2026-11-17T10:00:00.000+00:00",
              "completed_at": "2026-11-17T10:00:01.000+00:00", "artifact_sha256": "b" * 64, "status": "pass", "notes": ""}

    def invalid(self, **changes):
        record = {k: v for k, v in {**self.RECORD, **changes}.items() if v is not ...}
        with self.assertRaises(jsonschema.ValidationError, msg=changes):
            jsonschema.validate({"schema_version": 1, "records": [record]}, SCHEMA)

    def test_valid_record_passes(self):
        jsonschema.validate({"schema_version": 1, "records": [self.RECORD]}, SCHEMA)

    def test_invalid_records_are_rejected(self):
        self.invalid(status="passed")
        self.invalid(status="pass", exit_code=1)
        self.invalid(status="pass", artifact_sha256=None)
        self.invalid(status="fail", exit_code=0)
        self.invalid(status="fail", exit_code=None)
        self.invalid(status="blocked", exit_code=0)
        self.invalid(status="not_run", exit_code=0)
        self.invalid(commit_sha="abc")
        self.invalid(runner="laptop")
        self.invalid(tool=...)
        self.invalid(extra="x")
        with self.assertRaises(jsonschema.ValidationError):
            jsonschema.validate({"schema_version": 1, "records": []}, SCHEMA)



class SharedPackages(unittest.TestCase):
    """A package both the project and the kit's tools install is imported from the tools' environment: the
    gates must say so when the project would get another version or another distribution (2026-11-22)."""

    @staticmethod
    def site(root, packages, namespaces=()):
        for name, version, top in packages:
            info = root / f"{name}-{version}.dist-info"
            info.mkdir(parents=True)
            (info / "METADATA").write_text(f"Metadata-Version: 2.1\nName: {name}\nVersion: {version}\n")
            if top:
                (info / "top_level.txt").write_text(f"{top}\n")
                if top not in namespaces:
                    (root / top).mkdir(exist_ok=True)
                    (root / top / "__init__.py").write_text("")
            else:
                (info / "RECORD").write_text(f"{name.replace('-', '_')}/__init__.py,,\n")
        for name in namespaces:
            (root / name).mkdir(exist_ok=True)
        return root

    def pair(self, tmp, ours, theirs, namespaces=()):
        return (self.site(pathlib.Path(tmp) / "project", ours, namespaces),
                self.site(pathlib.Path(tmp) / "tools", theirs, namespaces))

    def test_only_a_different_version_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            ours, theirs = self.pair(tmp, [("pydantic", "2.12.0", "pydantic"), ("starlette", "1.10.0", "starlette"),
                                           ("h11", "0.16.0", None)],
                                     [("pydantic", "2.14.2", "pydantic"), ("starlette", "1.10.0", "starlette"),
                                      ("h11", "0.14.0", None)])
            self.assertEqual(python_profile.differing([ours], [theirs], ["h11", "pydantic", "starlette"]),
                             ["h11 0.16.0 (the kit has 0.14.0)", "pydantic 2.12.0 (the kit has 2.14.2)"])
            self.assertEqual(python_profile.differing([ours], [theirs], ["starlette"]), [])

    def test_equal_versions_in_another_spelling_are_the_same(self):
        with tempfile.TemporaryDirectory() as tmp:
            ours, theirs = self.pair(tmp, [("anyio", "4.0", "anyio")], [("anyio", "4.0.0", "anyio")])
            self.assertEqual(python_profile.differing([ours], [theirs], ["anyio"]), [])

    def test_distributions_sharing_a_namespace_are_compared_by_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            ours, theirs = self.pair(tmp, [("opentelemetry-api", "1.45.2", "opentelemetry")],
                                     [("opentelemetry-semantic-conventions", "0.66b2", "opentelemetry"),
                                      ("opentelemetry-api", "1.45.2", "opentelemetry")], namespaces=("opentelemetry",))
            self.assertEqual(python_profile.differing([ours], [theirs], ["opentelemetry"]), [])

    def test_another_distribution_of_the_same_package_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            ours, theirs = self.pair(tmp, [("psycopg2-binary", "2.9.9", "psycopg2")], [("psycopg2", "2.9.9", "psycopg2")])
            self.assertEqual(python_profile.differing([ours], [theirs], ["psycopg2"]),
                             ["psycopg2-binary 2.9.9 (the kit imports psycopg2 from psycopg2 instead)"])

    def test_only_run_time_distributions_count(self):
        with tempfile.TemporaryDirectory() as tmp:
            ours, theirs = self.pair(tmp, [("pytest", "9.2.0", "pytest"), ("pydantic", "2.12.0", "pydantic")],
                                     [("pytest", "8.4.0", "pytest"), ("pydantic", "2.14.2", "pydantic")])
            self.assertEqual(python_profile.differing([ours], [theirs], ["pydantic", "pytest"], runtime={"pydantic"}),
                             ["pydantic 2.12.0 (the kit has 2.14.2)"])

    def test_run_time_distributions_come_from_the_project_entries_of_the_lock_without_groups(self):
        with tempfile.TemporaryDirectory() as tmp:
            lock = pathlib.Path(tmp) / "uv.lock"
            lock.write_text('''version = 1
[[package]]
name = "orders"
version = "0.1.0"
source = { virtual = "." }
dependencies = [{ name = "FastAPI" }]
[package.dev-dependencies]
dev = [{ name = "pytest" }]
[[package]]
name = "fastapi"
version = "0.162.0"
source = { registry = "https://pypi.org/simple" }
dependencies = [{ name = "starlette" }, { name = "typing_extensions" }]
[[package]]
name = "starlette"
version = "1.10.0"
source = { registry = "https://pypi.org/simple" }
[[package]]
name = "typing-extensions"
version = "4.16.0"
source = { registry = "https://pypi.org/simple" }
[[package]]
name = "pytest"
version = "9.2.0"
source = { registry = "https://pypi.org/simple" }
''')
            here = pathlib.Path(tmp)
            self.assertEqual(python_profile.runtime_distributions(lock, here), {"fastapi", "starlette", "typing-extensions"})
            self.assertEqual(python_profile.runtime_distributions(lock, here / "src"), {"fastapi", "starlette", "typing-extensions"})
            lock.write_text("not toml [")
            self.assertIsNone(python_profile.runtime_distributions(lock, here))

    def test_extras_and_workspace_members_are_followed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "services" / "orders").mkdir(parents=True)
            lock = root / "uv.lock"
            lock.write_text('''version = 1
[manifest]
members = ["orders", "billing"]
[[package]]
name = "orders"
version = "0.1.0"
source = { editable = "services/orders" }
dependencies = [{ name = "pyjwt", extra = ["crypto"] }]
[[package]]
name = "billing"
version = "0.1.0"
source = { editable = "services/billing" }
dependencies = [{ name = "stripe" }]
[[package]]
name = "pyjwt"
version = "2.10.0"
source = { registry = "https://pypi.org/simple" }
[package.optional-dependencies]
crypto = [{ name = "cryptography" }]
[[package]]
name = "cryptography"
version = "46.0.0"
source = { registry = "https://pypi.org/simple" }
dependencies = [{ name = "cffi", marker = "platform_python_implementation != 'PyPy'" }]
[[package]]
name = "cffi"
version = "2.0.0"
source = { registry = "https://pypi.org/simple" }
[[package]]
name = "stripe"
version = "12.0.0"
source = { registry = "https://pypi.org/simple" }
''')
            # The target is one member: its own entry, with the extra it asks for and what that reaches.
            self.assertEqual(python_profile.runtime_distributions(lock, root / "services" / "orders"),
                             {"pyjwt", "cryptography", "cffi"})
            # A workspace root with no project of its own: every member.
            self.assertEqual(python_profile.runtime_distributions(lock, root),
                             {"pyjwt", "cryptography", "cffi", "stripe"})


if __name__ == "__main__":
    unittest.main()
