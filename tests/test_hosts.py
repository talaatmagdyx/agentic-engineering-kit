"""The installer writes the CI stub of the consumer's recorded host; a consumer with no recorded host is GitHub.

Run: uv run python -P -m unittest discover -s tests
Reads the templates from the kit's HEAD commit, like the installer.
"""
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import ci_checks  # noqa: E402  # pyright: ignore[reportMissingImports]
import consumer  # noqa: E402  # pyright: ignore[reportMissingImports]

HEAD = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
GITHUB, BITBUCKET, SETTINGS = ".github/workflows/aek-verify.yml", "bitbucket-pipelines.yml", ".claude/settings.json"


class Hosts(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.target = pathlib.Path(self.tmp.name)

    def stamps(self):
        return json.loads((self.target / "aek.copies.json").read_text())

    def test_with_no_host_the_install_is_githubs_as_before(self):
        self.assertEqual(consumer.install(self.target, HEAD, "acme")[0], 0)
        self.assertTrue((self.target / GITHUB).is_file())
        self.assertFalse((self.target / BITBUCKET).exists())
        self.assertEqual(self.stamps()["host"], "github")
        self.assertEqual(consumer.check(self.target)[0], 0)

    def test_stamps_written_before_hosts_existed_mean_github(self):
        consumer.install(self.target, HEAD, "acme")
        stamps = self.stamps()
        del stamps["host"]
        (self.target / "aek.copies.json").write_text(json.dumps(stamps))
        self.assertEqual(consumer.check(self.target)[0], 0)
        self.assertEqual(consumer.install(self.target, HEAD)[0], 0)
        self.assertFalse((self.target / BITBUCKET).exists())

    def test_a_bitbucket_install_writes_the_pipeline_and_no_github_workflow(self):
        code, lines = consumer.install(self.target, HEAD, "acme", host="bitbucket")
        self.assertEqual(code, 0, lines)
        self.assertFalse((self.target / ".github").exists())
        pipeline = (self.target / BITBUCKET).read_text()
        self.assertIn("https://github.com/acme/agentic-engineering-kit.git", pipeline)
        self.assertNotIn("KIT_OWNER", pipeline)
        self.assertEqual(sorted(self.stamps()["copies"]), sorted([SETTINGS, BITBUCKET]))
        self.assertEqual(consumer.check(self.target)[0], 0)
        self.assertEqual(consumer.install(self.target, HEAD)[0], 0)  # an upgrade keeps the recorded host
        self.assertFalse((self.target / ".github").exists())

    def test_a_changed_pipeline_fails_the_check_and_is_left_alone(self):
        consumer.install(self.target, HEAD, "acme", host="bitbucket")
        (self.target / BITBUCKET).write_text("pipelines: {}\n")
        self.assertEqual(consumer.check(self.target)[0], 1)
        code, lines = consumer.install(self.target, HEAD)
        self.assertEqual(code, 1)
        self.assertIn(f"REPORT  {BITBUCKET}: changed since it was copied; left for a human", lines)
        self.assertEqual((self.target / BITBUCKET).read_text(), "pipelines: {}\n")

    def test_the_host_cannot_be_switched_in_place_or_set_to_something_unknown(self):
        consumer.install(self.target, HEAD, "acme")
        code, lines = consumer.install(self.target, HEAD, host="bitbucket")
        self.assertEqual((code, lines), (1, ["BLOCKED the consumer is installed for github; uninstall before installing for bitbucket"]))
        self.assertFalse((self.target / BITBUCKET).exists())
        self.assertEqual(consumer.install(self.target, HEAD, host="gitlab")[0], 1)

    def test_a_host_named_in_the_stamps_by_the_consumer_cannot_name_other_paths(self):
        consumer.install(self.target, HEAD, "acme")
        stamps = self.stamps()
        stamps["host"] = "../../etc"
        (self.target / "aek.copies.json").write_text(json.dumps(stamps))
        self.assertEqual(consumer.load_stamps(self.target)["host"], "github")

    def test_uninstall_removes_the_bitbucket_copy(self):
        consumer.install(self.target, HEAD, "acme", host="bitbucket")
        self.assertEqual(consumer.uninstall(self.target)[0], 0)
        self.assertEqual([p.name for p in self.target.iterdir()], [])


class SharedSequence(unittest.TestCase):
    """`run_ci` runs the checks in the documented order and stops at the first failure."""

    def run_ci(self, grade=0, risk=0, ledgers=(), consumer_code=0, profile=0):
        calls = []
        with tempfile.TemporaryDirectory() as tmp:
            repo = pathlib.Path(tmp)
            for name in ledgers:
                (repo / "docs" / "tasks" / "T1").mkdir(parents=True, exist_ok=True)
                (repo / "docs" / "tasks" / "T1" / name).write_text("{}")
            with mock.patch.object(ci_checks, "check_grade", lambda *a: (calls.append("grade"), (grade, "g"))[1]), \
                 mock.patch.object(ci_checks, "check_risk", lambda *a: (calls.append("risk"), (risk, "r"))[1]), \
                 mock.patch.object(ci_checks, "git", lambda *a: None), \
                 mock.patch("review.check_ledger", lambda repo, path: (calls.append(f"ledger {path.name}"), 0)[1]), \
                 mock.patch("consumer.check", lambda repo: (calls.append("consumer"), (consumer_code, ["c"]))[1]), \
                 mock.patch("python_profile.run", lambda *a: (calls.append("profile"), profile)[1]), \
                 mock.patch("builtins.print"):
                return ci_checks.run_ci(repo, "origin/main", repo / "evidence.json", repo), calls

    def test_every_check_runs_in_order_with_the_profile_last(self):
        code, calls = self.run_ci(ledgers=["FINDINGS.json", "FINDINGS-2.json"])
        self.assertEqual(code, 0)
        self.assertEqual(calls, ["grade", "risk", "ledger FINDINGS-2.json", "ledger FINDINGS.json", "consumer", "profile"])

    def test_the_first_failure_stops_the_sequence(self):
        self.assertEqual(self.run_ci(grade=1), (1, ["grade"]))
        self.assertEqual(self.run_ci(risk=1), (1, ["grade", "risk"]))
        self.assertEqual(self.run_ci(consumer_code=1), (1, ["grade", "risk", "consumer"]))
        self.assertEqual(self.run_ci(profile=1), (1, ["grade", "risk", "consumer", "profile"]))


if __name__ == "__main__":
    unittest.main()
