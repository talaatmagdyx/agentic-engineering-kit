"""The profile's PATH tools are the pinned versions or the gate is blocked; an empty lock has its own status.

Run: uv run python -P -m unittest discover -s tests
Uses fake `gitleaks` and `osv-scanner` scripts, so it needs neither real tool.
"""
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import jsonschema

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))
import python_profile  # noqa: E402  # pyright: ignore[reportMissingImports]

ROOT = pathlib.Path(__file__).resolve().parent.parent
SERVICE = ROOT / "examples" / "python-service"
SCHEMA = json.loads((ROOT / "schemas" / "evidence.schema.json").read_text())
EMPTY_LOCK = 'version = 1\nrequires-python = ">=3.12"\n\n[[package]]\nname = "svc"\nversion = "0.0.0"\nsource = { virtual = "." }\n'
NO_DEPENDENCIES = '[project]\nname = "svc"\nversion = "0.0.0"\nrequires-python = ">=3.12"\ndependencies = []\n'


def fake(folder, name, version):
    """A tool that prints `version` and, like a scanner that found nothing, exits 0 for anything else."""
    path = folder / name
    path.write_text(f"#!/bin/sh\ncase \"$1\" in version|--version) echo '{name} version: {version}';; "
                    "stdin) cat >/dev/null; echo 'scanned ~999999999 bytes';; esac\n")
    path.chmod(0o755)
    return path


def run_profile(target, evidence, env):
    result = subprocess.run([sys.executable, "-I", str(ROOT / "scripts" / "verify.py"), "--profile", "python",
                             "--target", str(target), "--evidence", str(evidence)], capture_output=True, text=True, env=env)
    records = json.loads(evidence.read_text())["records"]
    return result, {r["tool"]: r for r in records if r["tool"] in ("gitleaks", "osv-scanner")}


class Pins(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.bin = pathlib.Path(self.tmp.name) / "bin"
        self.bin.mkdir()
        for tool in ("uv", "git"):
            (self.bin / tool).symlink_to(shutil.which(tool) or tool)
        self.env = {**os.environ, "PATH": os.pathsep.join([str(self.bin), "/usr/bin", "/bin"])}

    def preflight(self):
        with mock.patch.dict(os.environ, {"PATH": self.env["PATH"]}):
            return python_profile.preflight()

    def test_every_pin_names_a_version_a_release_page_and_a_checksummed_linux_asset(self):
        self.assertEqual(sorted(python_profile.PINS), ["gitleaks", "osv-scanner"])
        for pin in python_profile.PINS.values():
            self.assertRegex(pin["version"], r"^\d+\.\d+\.\d+$")
            self.assertIn(pin["version"], pin["releases"])
            self.assertIn(pin["version"], pin["linux_x64"]["url"])
            self.assertRegex(pin["linux_x64"]["sha256"], r"^[0-9a-f]{64}$")

    def test_preflight_names_an_absent_tool_and_where_to_get_it_and_installs_nothing(self):
        code, lines = self.preflight()
        self.assertEqual(code, 1)
        self.assertIn("BLOCKED osv-scanner is not installed", lines)
        self.assertTrue(any("osv-scanner 2.7.0" in line and "releases/tag/v2.7.0" in line for line in lines), lines)
        self.assertEqual(sorted(p.name for p in self.bin.iterdir()), ["git", "uv"])

    @unittest.skipIf(any((pathlib.Path(d) / t).exists() for d in ("/usr/bin", "/bin") for t in ("gitleaks", "osv-scanner")),
                     "a system scanner in /usr/bin or /bin is on every PATH these tests build")
    def test_the_test_path_holds_no_real_scanner(self):
        self.assertIsNone(shutil.which("osv-scanner", path=self.env["PATH"]))

    def test_preflight_rejects_another_version_and_accepts_the_pinned_one(self):
        fake(self.bin, "gitleaks", python_profile.PINS["gitleaks"]["version"])
        fake(self.bin, "osv-scanner", "2.7.1")
        code, lines = self.preflight()
        self.assertEqual(code, 1)
        self.assertIn("PASS    gitleaks 8.30.1", lines)
        self.assertIn("BLOCKED osv-scanner is 2.7.1, not the pinned 2.7.0", lines)
        fake(self.bin, "osv-scanner", "2.7.0")
        self.assertEqual(self.preflight()[0], 0)

    def test_a_tool_of_another_version_is_blocked_never_run(self):
        fake(self.bin, "gitleaks", "8.30.1")
        fake(self.bin, "osv-scanner", "2.7.1")
        target = pathlib.Path(self.tmp.name) / "svc"
        shutil.copytree(SERVICE, target, ignore=shutil.ignore_patterns("__pycache__", ".*_cache"))
        shutil.copy2(ROOT / "uv.lock", target / "uv.lock")
        shutil.copy2(ROOT / "osv-scanner.toml", target / "osv-scanner.toml")  # accepted advisories
        result, records = run_profile(target, pathlib.Path(self.tmp.name) / "evidence.json", self.env)
        self.assertEqual(result.returncode, 1)
        audit = records["osv-scanner"]
        self.assertEqual((audit["status"], audit["exit_code"], audit["artifact_sha256"]), ("blocked", None, None))
        self.assertTrue(audit["notes"].startswith("osv-scanner is 2.7.1, not the pinned 2.7.0"), audit["notes"])

    def test_an_audit_that_cannot_verify_tls_is_blocked_not_failed(self):
        # Claude Code's macOS sandbox: a Go program cannot verify TLS, so no advisory data is read at all.
        fake(self.bin, "gitleaks", "8.30.1")
        scanner = self.bin / "osv-scanner"
        scanner.write_text("#!/bin/sh\ncase \"$1\" in version|--version) echo 'osv-scanner version: 2.7.0';; *) "
                           "echo 'request failed: tls: failed to verify certificate: x509: OSStatus -26276' >&2; exit 128;; esac\n")
        scanner.chmod(0o755)
        target = pathlib.Path(self.tmp.name) / "svc"
        shutil.copytree(SERVICE, target, ignore=shutil.ignore_patterns("__pycache__", ".*_cache"))
        shutil.copy2(ROOT / "uv.lock", target / "uv.lock")
        result, records = run_profile(target, pathlib.Path(self.tmp.name) / "evidence.json", self.env)
        audit = records["osv-scanner"]
        self.assertEqual((audit["status"], audit["exit_code"]), ("blocked", None))
        self.assertIn("run the dependency audit outside the sandbox", audit["notes"])

    def test_a_lock_with_no_third_party_package_is_nothing_to_audit_not_pass(self):
        fake(self.bin, "gitleaks", "8.30.1")  # no osv-scanner at all: an empty lock needs none
        target = pathlib.Path(self.tmp.name) / "svc"
        shutil.copytree(SERVICE, target, ignore=shutil.ignore_patterns("__pycache__", ".*_cache"))
        (target / "uv.lock").write_text(EMPTY_LOCK)
        (target / "pyproject.toml").write_text(NO_DEPENDENCIES)
        evidence = pathlib.Path(self.tmp.name) / "evidence.json"
        result, records = run_profile(target, evidence, self.env)
        audit = records["osv-scanner"]
        self.assertEqual((audit["status"], audit["exit_code"]), ("nothing_to_audit", None))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        jsonschema.validate(json.loads(evidence.read_text()), SCHEMA)

    def test_only_a_project_with_no_dependencies_and_a_lock_naming_only_itself_has_nothing_to_audit(self):
        folder = pathlib.Path(self.tmp.name) / "p"
        folder.mkdir()
        lock, project = folder / "uv.lock", folder / "pyproject.toml"
        registry = '\n[[package]]\nname = "urllib3"\nversion = "1.24.1"\nsource = { registry = "https://pypi.org/simple" }\n'
        cases = {
            "the project alone": (EMPTY_LOCK, NO_DEPENDENCIES, True),
            "a registry package": (EMPTY_LOCK + registry, NO_DEPENDENCIES, False),
            "an empty file": ("", NO_DEPENDENCIES, False),
            "a lock with no packages": ("version = 1\n", NO_DEPENDENCIES, False),
            "an empty package list": ("package = []\n", NO_DEPENDENCIES, False),
            "a vendored editable package": (EMPTY_LOCK + '\n[[package]]\nname = "requests"\nversion = "1"\n'
                                            'source = { editable = "vendor/requests" }\n', NO_DEPENDENCIES, False),
            "a registry source relabelled editable": ('[[package]]\nname = "x"\nversion = "1"\n'
                                                      'source = { registry = "https://pypi.org/simple", editable = "." }\n',
                                                      NO_DEPENDENCIES, False),
            "every package virtual elsewhere": ('[[package]]\nname = "x"\nversion = "1"\nsource = { virtual = "pkgs/x" }\n',
                                                NO_DEPENDENCIES, False),
            "a declared dependency": (EMPTY_LOCK, NO_DEPENDENCIES.replace("dependencies = []", 'dependencies = ["requests"]'), False),
            "an optional dependency": (EMPTY_LOCK, NO_DEPENDENCIES + '\n[project.optional-dependencies]\nx = ["requests"]\n', False),
            "a dependency group": (EMPTY_LOCK, NO_DEPENDENCIES + '\n[dependency-groups]\ndev = ["pytest"]\n', False),
            "uv dev-dependencies": (EMPTY_LOCK, NO_DEPENDENCIES + '\n[tool.uv]\ndev-dependencies = ["pytest"]\n', False),
            "dynamic dependencies": (EMPTY_LOCK, NO_DEPENDENCIES.replace("dependencies = []", 'dynamic = ["dependencies"]'), False),
            "dynamic optional dependencies": (EMPTY_LOCK, NO_DEPENDENCIES + 'dynamic = ["optional-dependencies"]\n', False),
            "dynamic version only": (EMPTY_LOCK, NO_DEPENDENCIES.replace('version = "0.0.0"\n', 'dynamic = ["version"]\n'), True),
            "dynamic is a number": (EMPTY_LOCK, NO_DEPENDENCIES + "dynamic = 3\n", False),
            "no project table": (EMPTY_LOCK, '[tool.x]\ny = 1\n', False),
            "project is a number": (EMPTY_LOCK, "project = 3\n", False),
            "tool.uv is a number": (EMPTY_LOCK, NO_DEPENDENCIES + "\n[tool]\nuv = 3\n", False),
            "no pyproject": (EMPTY_LOCK, None, False),
            "not toml": ("not toml [", NO_DEPENDENCIES, False),
            "package is a table": ("[package]\nname = 'x'\n", NO_DEPENDENCIES, False),
            "package is a number": ("package = 3\n", NO_DEPENDENCIES, False),
            "package entries are strings": ('package = ["a"]\n', NO_DEPENDENCIES, False),
            "source is a number": ('[[package]]\nname = "x"\nsource = 3\n', NO_DEPENDENCIES, False),
        }
        for name, (lock_text, project_text, expected) in cases.items():
            with self.subTest(case=name):
                lock.write_text(lock_text)
                project.unlink(missing_ok=True)
                if project_text is not None:
                    project.write_text(project_text)
                self.assertIs(python_profile.nothing_to_audit(lock, folder), expected)
        self.assertIs(python_profile.nothing_to_audit(folder / "absent.lock", folder), False)
        # A clean lock above the target says nothing about the target's own pyproject.toml.
        lock.write_text(EMPTY_LOCK)
        project.write_text(NO_DEPENDENCIES)
        inner = folder / "services" / "api"
        inner.mkdir(parents=True)
        (inner / "pyproject.toml").write_text(NO_DEPENDENCIES.replace("dependencies = []", 'dependencies = ["requests==2.0.0"]'))
        self.assertIs(python_profile.nothing_to_audit(lock, inner), False)

    def test_the_kit_is_its_own_uv_workspace_root_and_the_settings_template_protects_the_stamps(self):
        import tomllib
        self.assertEqual(tomllib.loads((ROOT / "pyproject.toml").read_text())["tool"]["uv"]["workspace"], {"members": []})
        settings = json.loads((ROOT / "templates" / "claude-settings.json").read_text())
        self.assertIn("Edit(/aek.copies.json)", settings["permissions"]["deny"])
        self.assertIn("./aek.copies.json", settings["sandbox"]["filesystem"]["denyWrite"])

    def test_the_version_is_a_whole_release_number(self):
        for text, expected in {"osv-scanner version: 2.7.0\ncommit: abc": "2.7.0", "8.30.1": "8.30.1", "v8.30.1": "8.30.1",
                               "gitleaks 8.30.1-rc1": None, "go1.22.3 gitleaks 8.30.1": "8.30.1", "1.2.3.4": None,
                               "": None}.items():
            with self.subTest(text=text):
                tool = self.bin / "printer"
                tool.write_text(f"#!/bin/sh\ncat <<'EOT'\n{text}\nEOT\n")
                tool.chmod(0o755)
                self.assertEqual(python_profile.found_version(str(tool), {"version_args": []}), expected)

    def test_a_tool_whose_answer_changes_between_calls_is_asked_once(self):
        fake(self.bin, "gitleaks", "8.30.1")
        flapping = self.bin / "osv-scanner"
        flapping.write_text(f"#!/bin/sh\nif [ -e {self.bin}/asked ]; then echo 2.7.0; else touch {self.bin}/asked; echo 9.9.9; fi\n")
        flapping.chmod(0o755)
        target = pathlib.Path(self.tmp.name) / "svc"
        shutil.copytree(SERVICE, target, ignore=shutil.ignore_patterns("__pycache__", ".*_cache"))
        shutil.copy2(ROOT / "uv.lock", target / "uv.lock")
        shutil.copy2(ROOT / "osv-scanner.toml", target / "osv-scanner.toml")  # accepted advisories
        result, records = run_profile(target, pathlib.Path(self.tmp.name) / "evidence.json", self.env)
        self.assertEqual(records["osv-scanner"]["status"], "blocked")
        self.assertTrue(records["osv-scanner"]["notes"].startswith("osv-scanner is 9.9.9"), records["osv-scanner"]["notes"])


if __name__ == "__main__":
    unittest.main()
