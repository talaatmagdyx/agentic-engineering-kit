"""The Go profile (ADR-016): the reference service passes, each broken copy fails its own gate only, and a gate
with nothing to check or no tool is blocked. Also its selection in aek.yaml, its install and its CI dispatch.

Run: uv run python -P -m unittest discover -s tests
The GoProfile class needs `go` and `gofmt` on PATH and the pinned gitleaks and osv-scanner (`verify.py
--preflight --profile go`); without them it fails, unless AEK_ALLOW_SKIP=1 is set outside CI. The install tests
read the templates from the kit's HEAD commit, like the installer.
"""
import concurrent.futures
import json
import os
import pathlib
import secrets
import shutil
import string
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import jsonschema

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import ci_checks  # noqa: E402  # pyright: ignore[reportMissingImports]
import consumer  # noqa: E402  # pyright: ignore[reportMissingImports]
import go_profile  # noqa: E402  # pyright: ignore[reportMissingImports]
import simplifier_parity  # noqa: E402  # pyright: ignore[reportMissingImports]

SERVICE = ROOT / "examples" / "go-service"
SCHEMA = json.loads((ROOT / "schemas" / "evidence.schema.json").read_text())
GATES = ["format", "vet", "secrets", "dependency audit", "tests"]
TOOLS = ["gofmt", "go", "gitleaks", "osv-scanner", "go"]
CLEAN = {**dict.fromkeys(GATES, "pass"), "dependency audit": "nothing_to_audit"}
HEAD = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
BEFORE_GO = "6fa0dea6e09e5c6bfccd934a5169316c0119df7b"  # the last kit commit before the Go profile
SETTINGS, GITHUB, BITBUCKET = ".claude/settings.json", ".github/workflows/aek-verify.yml", "bitbucket-pipelines.yml"


def require_go_and_pinned_tools():
    """These tests run the real toolchain and scanners. Without them they fail, with what to install. Only a run
    that sets AEK_ALLOW_SKIP=1 skips them instead, and never in CI: a green run means they ran."""
    code, lines = go_profile.preflight()
    missing = [f"{tool} is not installed" for tool in ("go", "gofmt") if not shutil.which(tool)]
    if code or missing:
        message = "; ".join(missing + [line.strip() for line in lines if not line.startswith("PASS")])
        if os.environ.get("AEK_ALLOW_SKIP") == "1" and not os.environ.get("CI"):
            raise unittest.SkipTest(message)
        raise RuntimeError(f"{message}. To skip these tests on a workstation, set AEK_ALLOW_SKIP=1")


def append(path, text):
    path.write_text(path.read_text() + text)


def break_format(target):
    append(target / "orders" / "orders.go", "\nfunc  Spaced( ) int { return 1 }\n")


def break_vet(target):
    # A self-assignment: `go vet` reports it, and the subset of vet that `go test` runs does not.
    append(target / "orders" / "orders.go", "\nfunc Same(n int) int {\n\tn = n\n\treturn n\n}\n")


def break_tests(target):
    path = target / "orders" / "orders.go"
    path.write_text(path.read_text().replace("unitPriceCents * quantity", "unitPriceCents + quantity"))


def add_a_data_race(target):
    (target / "orders" / "race_test.go").write_text(
        "package orders\n\nimport \"testing\"\n\nfunc TestCounter(t *testing.T) {\n\tcount := 0\n"
        "\tdone := make(chan bool)\n\tgo func() {\n\t\tcount++\n\t\tdone <- true\n\t}()\n\tcount++\n\t<-done\n"
        "\tif count == 0 {\n\t\tt.Fatal(\"no count\")\n\t}\n}\n")


def plant_secret(target):
    # Generated here, never committed: a string shaped like a GitHub token.
    token = "ghp_" + "".join(secrets.choice(string.ascii_letters + string.digits) for _ in range(36))
    (target / "deploy.env").write_text(f"GITHUB_TOKEN={token}\n")


def remove_go_mod(target):
    (target / "go.mod").unlink()


def remove_tests(target):
    for path in target.rglob("*_test.go"):
        path.unlink()


def add_a_nested_module(target):
    # `./...` stops at a folder with its own go.mod, so its code would be neither vetted nor tested.
    (target / "tools").mkdir()
    (target / "tools" / "go.mod").write_text("module example.com/tools\n\ngo 1.22\n")
    (target / "tools" / "tools.go").write_text("package tools\n\nfunc Same(n int) int {\n\tn = n\n\treturn n\n}\n")


def require_a_newer_go(target):
    path = target / "go.mod"
    path.write_text(path.read_text().replace("go 1.22", "go 1.99"))


CASES = {
    "clean": (lambda target: None, None),
    "format": (break_format, "format"),
    "vet": (break_vet, "vet"),
    "test": (break_tests, "tests"),
    "data race": (add_a_data_race, "tests"),
    "secret": (plant_secret, "secrets"),
}
EXTRA = {"no go.mod": remove_go_mod, "no tests": remove_tests, "nested module": add_a_nested_module,
         "newer go": require_a_newer_go}


def run_profile(target, evidence, *extra, env=None):
    result = subprocess.run([sys.executable, "-I", str(ROOT / "scripts" / "verify.py"), "--profile", "go",
                             "--target", str(target), "--evidence", str(evidence), *extra],
                            capture_output=True, text=True, env=env)
    records = json.loads(evidence.read_text())["records"] if evidence.exists() else []
    return result, {gate: record["status"] for gate, record in zip(GATES, records)}, records


def copy_service(target):
    shutil.copytree(SERVICE, target)
    return target


class GoProfile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        require_go_and_pinned_tools()
        cls.tmp = tempfile.TemporaryDirectory()
        work = pathlib.Path(cls.tmp.name)

        def one(item):
            name, mutate = item
            target = copy_service(work / name.replace(" ", "-").replace(".", ""))
            mutate(target)
            return name, run_profile(target, work / f"{target.name}.json")

        with concurrent.futures.ThreadPoolExecutor() as pool:
            cls.runs = dict(pool.map(one, {**{n: m for n, (m, _) in CASES.items()}, **EXTRA}.items()))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_reference_service_passes_every_gate(self):
        result, statuses, records = self.runs["clean"]
        self.assertEqual(statuses, CLEAN, result.stdout + result.stderr)
        self.assertEqual(result.returncode, 0)
        self.assertEqual([r["tool"] for r in records], TOOLS)
        self.assertEqual({r["profile"] for r in records}, {"go"})
        self.assertEqual(records[4]["command"], "go test -race -count=1 ./...")
        self.assertRegex(records[0]["environment"], r"; go1\.\d+")

    def test_each_broken_copy_fails_its_own_gate_only(self):
        for name, (_, gate) in CASES.items():
            if gate is None:
                continue
            with self.subTest(case=name):
                result, statuses, _ = self.runs[name]
                self.assertEqual(statuses, {**CLEAN, gate: "fail"}, result.stdout + result.stderr)
                self.assertEqual(result.returncode, 1)

    def test_a_data_race_is_what_fails_the_tests(self):
        result, _, _ = self.runs["data race"]
        self.assertIn("DATA RACE", result.stdout)

    def test_gofmt_is_given_every_go_file_by_name(self):
        _, _, records = self.runs["format"]
        self.assertEqual(records[0]["command"], "gofmt -l -d <2 files>")
        self.assertIn("orders.go", records[0]["notes"] + self.runs["format"][0].stdout)

    def test_no_go_mod_is_blocked_never_pass(self):
        result, statuses, records = self.runs["no go.mod"]
        self.assertEqual(result.returncode, 1)
        self.assertEqual(statuses, {**dict.fromkeys(GATES, "blocked"), "secrets": "pass"}, result.stdout + result.stderr)
        self.assertTrue(records[1]["notes"].startswith("the target has no go.mod"), records[1]["notes"])

    def test_no_test_file_blocks_the_tests(self):
        result, statuses, records = self.runs["no tests"]
        self.assertEqual(statuses, {**CLEAN, "tests": "blocked"}, result.stdout + result.stderr)
        self.assertTrue(records[4]["notes"].startswith("the target has no _test.go file"), records[4]["notes"])

    def test_a_nested_module_blocks_vet_and_tests(self):
        result, statuses, records = self.runs["nested module"]
        # gofmt is given the nested module's file by name, so the format gate still covers it.
        self.assertEqual(statuses, {**CLEAN, "vet": "blocked", "tests": "blocked"}, result.stdout + result.stderr)
        self.assertIn("./tools/go.mod", records[1]["notes"])

    def test_go_mod_cannot_make_the_gates_fetch_another_toolchain(self):
        result, statuses, records = self.runs["newer go"]
        self.assertEqual((statuses["vet"], statuses["tests"]), ("fail", "fail"), result.stdout + result.stderr)
        self.assertIn("GOTOOLCHAIN=local", records[1]["notes"])

    def test_every_evidence_file_is_schema_valid(self):
        for name, (_, _, records) in self.runs.items():
            with self.subTest(case=name):
                jsonschema.validate({"schema_version": 1, "records": records}, SCHEMA)
                self.assertEqual([r["profile"] for r in records], ["go"] * 5)
                text = json.dumps(records)
                self.assertNotIn(str(ROOT), text)
                self.assertNotIn(str(pathlib.Path.home()), text)


def fake(folder, name, version):
    """A tool that prints `version`, and otherwise prints its arguments and exits 0."""
    path = folder / name
    path.write_text(f"#!/bin/sh\ncase \"$1\" in version|--version) echo '{name} version: {version}';; "
                    "*) echo \"$@\";; esac\n")
    path.chmod(0o755)
    return path


class ToolsOnPath(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.work = pathlib.Path(self.tmp.name)
        self.bin = self.work / "bin"
        self.bin.mkdir()
        for tool in ("git", "uv", "gitleaks"):
            if shutil.which(tool):
                (self.bin / tool).symlink_to(shutil.which(tool))
        self.env = {**os.environ, "PATH": os.pathsep.join([str(self.bin), "/usr/bin", "/bin"])}

    def test_go_missing_from_path_blocks_its_gates(self):
        result, statuses, records = run_profile(copy_service(self.work / "svc"), self.work / "e.json", env=self.env)
        self.assertEqual(result.returncode, 1)
        self.assertEqual({g: statuses[g] for g in ("format", "vet", "tests")}, dict.fromkeys(("format", "vet", "tests"), "blocked"))
        self.assertEqual([records[i]["notes"] for i in (0, 1, 4)],
                         ["gofmt is not installed", "go is not installed", "go is not installed"])
        jsonschema.validate({"schema_version": 1, "records": records}, SCHEMA)

    def test_a_module_with_requirements_is_audited_from_its_go_mod(self):
        fake(self.bin, "osv-scanner", go_profile.PINS["osv-scanner"]["version"])
        target = copy_service(self.work / "svc")
        append(target / "go.mod", "\nrequire example.com/dep v1.0.0\n")
        _, statuses, records = run_profile(target, self.work / "e.json", env=self.env)
        self.assertEqual(statuses["dependency audit"], "pass", records[3])
        self.assertEqual(records[3]["command"], "osv-scanner scan source --lockfile <target>/go.mod")

    def test_a_go_mod_without_requirements_has_nothing_to_audit(self):
        with tempfile.TemporaryDirectory() as tmp:
            mod = pathlib.Path(tmp) / "go.mod"
            mod.write_text("module example.com/x\n\ngo 1.22\n\n// require example.com/commented v1.0.0\n")
            self.assertTrue(go_profile.nothing_to_audit(mod))
            for text in ("require example.com/a v1.0.0\n", "require (\n\texample.com/a v1.0.0\n)\n"):
                mod.write_text(f"module example.com/x\n\ngo 1.22\n\n{text}")
                self.assertFalse(go_profile.nothing_to_audit(mod), text)


class Pins(unittest.TestCase):
    def test_the_go_profile_pins_the_same_scanners_as_the_python_profile(self):
        import python_profile  # pyright: ignore[reportMissingImports]

        self.assertEqual(go_profile.PINS, python_profile.PINS)


class RiskFloor(unittest.TestCase):
    def test_go_gate_definitions_are_high(self):
        rules = ci_checks.floor_rules()
        for path in ("go.mod", "go.sum", ".golangci.yml", ".golangci.yaml", "svc/go.mod", "svc/go.sum",
                     "svc/.golangci.yml", "svc/.golangci.yaml"):
            self.assertEqual(ci_checks.risk_floor([path], rules)[0], "high", path)
        self.assertEqual(ci_checks.risk_floor(["orders/orders.go"], rules)[0], "medium")


class SimplifierTests(unittest.TestCase):
    def test_go_test_files_and_testdata_are_test_files(self):
        for path in ("orders_test.go", "orders/orders_test.go", "testdata/case.json", "orders/testdata/x.go"):
            self.assertTrue(simplifier_parity.TEST_FILE.search(path), path)
        for path in ("orders/orders.go", "orders/testing.go", "contest.go", "test.go.txt/x"):
            self.assertFalse(simplifier_parity.TEST_FILE.search(path), path)


class GoInstall(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.target = pathlib.Path(self.tmp.name)

    def install(self, rev=HEAD, **kwargs):
        return consumer.install(self.target, rev, "acme", **{"profile": "go", **kwargs})

    def test_install_writes_the_go_stub_and_settings_and_the_profile(self):
        code, lines = self.install()
        self.assertEqual(code, 0, lines)
        self.assertRegex((self.target / "aek.yaml").read_text(), r"(?m)^profile: go$")
        stamps = json.loads((self.target / "aek.copies.json").read_text())["copies"]
        self.assertEqual(stamps[SETTINGS]["template"], "templates/claude-settings-go.json")
        self.assertEqual(stamps[GITHUB]["template"], "templates/ci/github-verify-go.yml")
        self.assertIn("--ci --profile go", (self.target / GITHUB).read_text())
        self.assertEqual(consumer.check(self.target), (0, [f"PASS    consumer: both channels name {HEAD}; no copy has drifted"]))

    def test_the_go_settings_add_the_go_commands_and_hosts_and_remove_nothing(self):
        python = json.loads((ROOT / "templates" / "claude-settings.json").read_text())
        go = json.loads((ROOT / "templates" / "claude-settings-go.json").read_text())
        allow = go["permissions"].pop("allow")
        for command in ("go build", "go test", "go vet", "gofmt", "go mod download"):
            self.assertIn(f"Bash({command} *)", allow)
        self.assertNotIn("allow", python["permissions"])
        domains = go["sandbox"]["network"]["allowedDomains"]
        self.assertEqual(domains, python["sandbox"]["network"]["allowedDomains"] + ["proxy.golang.org", "sum.golang.org"])
        go["sandbox"]["network"]["allowedDomains"] = python["sandbox"]["network"]["allowedDomains"]
        self.assertEqual(go, python)

    def test_a_python_check_of_a_go_consumer_fails(self):
        self.install()
        (self.target / "aek.yaml").write_text((self.target / "aek.yaml").read_text().replace("profile: go", "profile: python"))
        self.assertEqual(consumer.check(self.target)[0], 1)

    def test_a_go_install_on_bitbucket_is_refused_and_writes_nothing(self):
        code, lines = self.install(host="bitbucket")
        self.assertEqual(code, 1)
        self.assertIn("Bitbucket", lines[0])
        self.assertEqual(list(self.target.iterdir()), [])

    def test_a_revision_without_the_go_profile_is_refused(self):
        code, lines = self.install(BEFORE_GO)
        self.assertEqual(code, 1)
        self.assertIn("has no go profile", lines[0])
        self.assertEqual(list(self.target.iterdir()), [])

    def test_a_python_consumer_cannot_be_switched_to_go_in_place(self):
        self.assertEqual(consumer.install(self.target, HEAD, "acme")[0], 0)
        before = {p.name: p.read_bytes() for p in self.target.rglob("*") if p.is_file()}
        code, lines = self.install()
        self.assertEqual(code, 1)
        self.assertIn("profile: python", lines[0])
        self.assertEqual({p.name: p.read_bytes() for p in self.target.rglob("*") if p.is_file()}, before)

    def test_a_reinstall_keeps_the_go_profile_without_the_flag(self):
        self.assertEqual(self.install()[0], 0)
        code, lines = consumer.install(self.target, HEAD, "acme")
        self.assertEqual(code, 0, lines)
        self.assertRegex((self.target / "aek.yaml").read_text(), r"(?m)^profile: go$")
        stamps = json.loads((self.target / "aek.copies.json").read_text())["copies"]
        self.assertEqual(stamps[SETTINGS]["template"], "templates/claude-settings-go.json")
        self.assertEqual(consumer.check(self.target)[0], 0)

    def test_an_unknown_profile_in_aek_yaml_fails_the_check(self):
        self.install()
        (self.target / "aek.yaml").write_text((self.target / "aek.yaml").read_text().replace("profile: go", "profile: rust"))
        code, lines = consumer.check(self.target)
        self.assertEqual(code, 1)
        self.assertTrue(any("profile" in line for line in lines), lines)

    def test_the_manifest_profile_is_python_when_unnamed(self):
        self.assertEqual(consumer.manifest_profile(self.target), ("python", None))
        (self.target / "aek.yaml").write_text("aek_revision: " + "a" * 40 + "\n")
        self.assertEqual(consumer.manifest_profile(self.target), ("python", None))
        (self.target / "aek.yaml").write_text("profile: go  # the language profile\n")
        self.assertEqual(consumer.manifest_profile(self.target), ("go", None))


class ProfileFlag(unittest.TestCase):
    """`--ci` and `--simplifier-parity` read the profile from aek.yaml; a `--profile` that disagrees fails."""

    def verify(self, target, *args):
        return subprocess.run([sys.executable, "-I", str(ROOT / "scripts" / "verify.py"), *args, "--target", str(target)],
                              capture_output=True, text=True)

    def test_a_ci_profile_that_disagrees_with_aek_yaml_fails_before_any_check(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = pathlib.Path(tmp)
            for manifest, flag in (("profile: python\n", "go"), ("profile: go\n", "python"), ("", "go")):
                (target / "aek.yaml").write_text(manifest)
                result = self.verify(target, "--ci", "--profile", flag, "--base-ref", "main", "--evidence", str(target / "e.json"))
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                self.assertIn(f"--profile {flag} disagrees with aek.yaml", result.stdout + result.stderr)
                self.assertNotIn("grade", result.stdout)

    def test_a_simplifier_profile_that_disagrees_with_aek_yaml_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = pathlib.Path(tmp)
            subprocess.run(["git", "-C", tmp, "init", "-q"], check=True)
            (target / "aek.yaml").write_text("profile: python\n")
            result = self.verify(target, "--simplifier-parity", "HEAD", "--profile", "go", "--evidence", str(target / "e.json"))
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertIn("--profile go disagrees with aek.yaml", result.stdout + result.stderr)

    def test_run_ci_runs_the_go_profile_for_a_go_consumer_and_python_by_default(self):
        for profile, runs in (("go", "go_profile.run"), (None, "python_profile.run")):
            with self.subTest(profile=profile), tempfile.TemporaryDirectory() as tmp:
                calls = []
                with mock.patch.object(ci_checks, "check_grade", lambda *a: (0, "g")), \
                     mock.patch.object(ci_checks, "check_risk", lambda *a: (0, "r")), \
                     mock.patch.object(ci_checks, "head_task", lambda repo: None), \
                     mock.patch.object(ci_checks, "check_claims", lambda *a: (0, "k")), \
                     mock.patch("consumer.check", lambda *a: (0, ["c"])), \
                     mock.patch("consumer.base_problems", lambda *a: []), \
                     mock.patch("go_profile.run", lambda *a: calls.append("go_profile.run") or 0), \
                     mock.patch("python_profile.run", lambda *a: calls.append("python_profile.run") or 0), \
                     mock.patch.dict(os.environ, {}), mock.patch("builtins.print"):
                    args =(pathlib.Path(tmp), "main", pathlib.Path(tmp) / "e.json", pathlib.Path(tmp))
                    code = ci_checks.run_ci(*args, profile) if profile else ci_checks.run_ci(*args)
                self.assertEqual((code, calls), (0, [runs]))


if __name__ == "__main__":
    unittest.main()
