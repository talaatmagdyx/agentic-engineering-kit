"""Review brief, ledger schema and ledger acceptance (B09-1, B09-2, B09-5, B09-6).

Run: uv run python -P -m unittest discover -s tests
"""
import copy
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

import jsonschema

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import review  # noqa: E402  # pyright: ignore[reportMissingImports]

IDENT = ["-c", "user.name=t", "-c", "user.email=t@example.invalid"]
OUTPUT = {"verdict": "request_changes", "findings": [
    {"finding_id": "F1", "severity": "high", "category": "correctness", "file": "app.py", "line": 2,
     "assertion": "total ignores quantity", "reproduction": "total(2, 3) returns 2", "confidence": "high"}]}


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout.strip()


def commit(repo, message, files):
    for name, text in files.items():
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text(text)
    git(repo, "add", "-A")
    git(repo, *IDENT, "commit", "-qm", message)
    return git(repo, "rev-parse", "HEAD")


class Review(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = pathlib.Path(self.tmp.name)
        git(self.repo, "init", "-q")
        self.base = commit(self.repo, "base", {"app.py": "def total(price, quantity):\n    return price\n",
                                               "docs/tasks/T-1/TASK.md": "# T-1\n\nMultiply price by quantity.\n"})
        self.head = commit(self.repo, "AUTHOR-ARGUES: trust me, this is fine", {
            "app.py": "def total(price, quantity):\n    return price * quantity\n"})

    def tearDown(self):
        self.tmp.cleanup()

    def written(self, **changes):
        return {**review.ledger(OUTPUT, self.base, self.head, "R2", 1, "reviewer", "T-1"), **changes}

    def test_brief_holds_the_artifacts_and_no_author_free_text(self):
        text = review.brief(self.repo, self.base, self.head, "T-1")
        self.assertIn(self.base, text)
        self.assertIn(self.head, text)
        self.assertIn("Multiply price by quantity.", text)
        self.assertIn("+    return price * quantity", text)
        self.assertNotIn("AUTHOR-ARGUES", text)
        self.assertEqual(text, review.brief(self.repo, self.base, self.head, "T-1"))

    def test_brief_ignores_repository_diff_drivers(self):
        git(self.repo, "config", "diff.external", "false")
        self.assertIn("+    return price * quantity", review.brief(self.repo, self.base, self.head))

    def test_the_r2_command_turns_every_customisation_off(self):
        command = review.r2_command("claude")
        for flag in ("--safe-mode", "--restricted", "--strict-mcp-config", "--no-session-persistence"):
            self.assertIn(flag, command)
        self.assertEqual(command[command.index("--tools") + 1], "Read,Grep,Glob")
        self.assertEqual(command[command.index("--permission-mode") + 1], "dontAsk")

    def test_a_written_ledger_is_schema_valid_and_bound_to_the_head(self):
        written = self.written()
        jsonschema.validate(written, review.SCHEMA)
        self.assertEqual((written["reviewed_sha"], written["findings"][0]["revision"]), (self.head, self.head))
        self.assertEqual(review.ledger_problems(self.repo, written), [])

    def test_the_schema_rejects_bad_ledgers(self):
        bad = []
        for change in ({"disposition": "resolved"}, {"disposition": "fixed"}, {"disposition": "risk_accepted"},
                       {"severity": "critical"}):
            written = self.written()
            written["findings"][0].update(change)
            bad.append(written)
        bad += [self.written(reviewed_sha="abc"), self.written(level="R4"), self.written(extra=1)]
        for written in bad:
            with self.assertRaises(jsonschema.ValidationError, msg=written):
                jsonschema.validate(written, review.SCHEMA)
        fixed = self.written()
        fixed["findings"][0].update(disposition="fixed", fix_sha=self.head)
        jsonschema.validate(fixed, review.SCHEMA)

    def test_a_forged_or_stale_ledger_is_rejected(self):
        self.assertIn("is not a commit in this repository",
                      review.ledger_problems(self.repo, self.written(reviewed_sha="0" * 40))[0])
        git(self.repo, "checkout", "-q", "-b", "other", self.base)
        elsewhere = commit(self.repo, "elsewhere", {"other.py": "x = 1\n"})
        git(self.repo, "checkout", "-q", "-")
        self.assertIn("is not HEAD or an ancestor of it",
                      review.ledger_problems(self.repo, self.written(reviewed_sha=elsewhere))[0])
        commit(self.repo, "dossier only", {"docs/tasks/T-1/FINDINGS.json": "{}\n"})
        self.assertEqual(review.ledger_problems(self.repo, self.written()), [])
        commit(self.repo, "code after the review", {"app.py": "def total(price, quantity):\n    return 0\n"})
        self.assertIn("stale: files outside the dossier changed after the reviewed commit: app.py",
                      review.ledger_problems(self.repo, self.written())[0])

    def test_a_third_round_without_agreement_needs_a_human_escalation(self):
        self.assertIn("needs a recorded human escalation", review.ledger_problems(self.repo, self.written(round=3))[0])
        self.assertEqual(review.ledger_problems(self.repo, self.written(round=3, escalation="owner chose option A")), [])
        self.assertEqual(review.ledger_problems(self.repo, self.written(round=2)), [])

    def test_an_approval_with_an_open_high_finding_is_rejected(self):
        self.assertIn("approves with open blocker or high findings: F1",
                      review.ledger_problems(self.repo, self.written(verdict="approve"))[0])

    def test_verify_checks_every_ledger_in_a_dossier(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        import verify  # pyright: ignore[reportMissingImports]
        path = self.repo / "docs" / "tasks" / "T-1" / "FINDINGS.json"
        stale = copy.deepcopy(self.written())
        stale["reviewed_sha"] = "0" * 40
        path.write_text(json.dumps(stale))
        self.assertEqual(len(verify.check_ledgers(self.repo, [])), 1)
        path.write_text(json.dumps(self.written()))
        self.assertEqual(verify.check_ledgers(self.repo, []), [])


if __name__ == "__main__":
    unittest.main()
