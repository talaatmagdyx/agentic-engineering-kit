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
        result, records = run_profile(target, pathlib.Path(self.tmp.name) / "evidence.json", self.env)
        self.assertEqual(result.returncode, 1)
        audit = records["osv-scanner"]
        self.assertEqual((audit["status"], audit["exit_code"], audit["artifact_sha256"]), ("blocked", None, None))
        self.assertTrue(audit["notes"].startswith("osv-scanner is 2.7.1, not the pinned 2.7.0"), audit["notes"])

    def test_a_lock_with_no_third_party_package_is_nothing_to_audit_not_pass(self):
        fake(self.bin, "gitleaks", "8.30.1")  # no osv-scanner at all: an empty lock needs none
        target = pathlib.Path(self.tmp.name) / "svc"
        shutil.copytree(SERVICE, target, ignore=shutil.ignore_patterns("__pycache__", ".*_cache"))
        (target / "uv.lock").write_text(EMPTY_LOCK)
        evidence = pathlib.Path(self.tmp.name) / "evidence.json"
        result, records = run_profile(target, evidence, self.env)
        audit = records["osv-scanner"]
        self.assertEqual((audit["status"], audit["exit_code"]), ("nothing_to_audit", None))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        jsonschema.validate(json.loads(evidence.read_text()), SCHEMA)

    def test_only_a_lock_with_no_third_party_package_counts_as_empty(self):
        lock = pathlib.Path(self.tmp.name) / "uv.lock"
        lock.write_text(EMPTY_LOCK)
        self.assertEqual(python_profile.third_party_packages(lock), 0)
        lock.write_text(EMPTY_LOCK + '\n[[package]]\nname = "urllib3"\nversion = "1.24.1"\n'
                        'source = { registry = "https://pypi.org/simple" }\n')
        self.assertEqual(python_profile.third_party_packages(lock), 1)
        lock.write_text("not toml [")
        self.assertIsNone(python_profile.third_party_packages(lock))
        self.assertIsNone(python_profile.third_party_packages(lock.with_name("absent.lock")))


if __name__ == "__main__":
    unittest.main()
