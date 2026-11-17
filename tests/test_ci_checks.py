"""Risk floor and adoption-grade checks (B10-2).

Run: uv run python -P -m unittest discover -s tests
"""
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import ci_checks  # noqa: E402  # pyright: ignore[reportMissingImports]

IDENT = ["-c", "user.name=t", "-c", "user.email=t@example.invalid"]
ENFORCED_RULES = [
    {"type": "pull_request", "parameters": {"required_approving_review_count": 1, "require_code_owner_review": True,
                                            "dismiss_stale_reviews_on_push": True}},
    {"type": "required_status_checks", "parameters": {"required_status_checks": [{"context": "verify"}]}},
    {"type": "non_fast_forward"},
]


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout.strip()


def commit(repo, files, message="change"):
    for name, text in files.items():
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text(text)
    git(repo, "add", "-A")
    git(repo, *IDENT, "commit", "-qm", message)
    return git(repo, "rev-parse", "HEAD")


class RiskFloor(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = pathlib.Path(self.tmp.name)
        git(self.repo, "init", "-q")
        self.base = commit(self.repo, {"README.md": "# r\n", "app.py": "x = 1\n",
                                       "docs/tasks/T-1/TASK.md": "# T-1\n\n- Risk: low\n"})
        self.rules = ci_checks.floor_rules()

    def tearDown(self):
        self.tmp.cleanup()

    def test_paths_map_to_their_floor(self):
        for paths, expected in ((["README.md", "docs/a.md"], "low"), (["app.py"], "medium"),
                                ([".github/workflows/ci.yml"], "high"), (["svc/ruff.toml"], "high"),
                                (["db/migrations/001.py"], "high"), (["AGENTS.md"], "high"),
                                (["README.md", "aek.yaml"], "high")):
            with self.subTest(paths=paths):
                self.assertEqual(ci_checks.risk_floor(paths, self.rules)[0], expected)

    def test_a_task_declared_below_the_floor_fails(self):
        head = commit(self.repo, {".github/workflows/ci.yml": "name: ci\n"})
        code, line = ci_checks.check_risk(self.repo, self.base, head, "T-1", self.rules)
        self.assertEqual(code, 1)
        self.assertIn("risk floor high (.github/workflows/ci.yml: CI configuration)", line)
        self.assertIn("declares low, lower than high", line)

    def test_a_floor_above_low_needs_a_task_unless_report_only(self):
        head = commit(self.repo, {"app.py": "x = 2\n"})
        code, line = ci_checks.check_risk(self.repo, self.base, head, None, self.rules)
        self.assertEqual(code, 1)
        self.assertIn("no task declared", line)
        self.assertEqual(ci_checks.check_risk(self.repo, self.base, head, None, self.rules, report_only=True)[0], 0)
        docs = commit(self.repo, {"README.md": "# r2\n"})
        self.assertEqual(ci_checks.check_risk(self.repo, head, docs, None, self.rules)[0], 0)

    def test_a_pull_request_cannot_lower_the_class_its_base_declares(self):
        base = commit(self.repo, {"docs/tasks/T-1/TASK.md": "# T-1\n\n- Risk: high\n"})
        head = commit(self.repo, {"docs/tasks/T-1/TASK.md": "# T-1\n\n- Risk: low\n", "README.md": "# r2\n"})
        code, line = ci_checks.check_risk(self.repo, base, head, "T-1", self.rules)
        self.assertEqual(code, 1)
        self.assertIn("the base declares high", line)

    def test_renaming_the_task_does_not_drop_the_class_the_base_declared(self):
        base = commit(self.repo, {"docs/tasks/CURRENT": "T-1\n", "docs/tasks/T-1/TASK.md": "# T-1\n\n- Risk: critical\n"})
        head = commit(self.repo, {"docs/tasks/CURRENT": "T-2\n", "docs/tasks/T-2/TASK.md": "# T-2\n\n- Risk: medium\n",
                                  "app.py": "x = 2\n"})
        code, line = ci_checks.check_risk(self.repo, base, head, "T-2", self.rules)
        self.assertEqual(code, 1)
        self.assertIn("the base declares critical for T-1", line)

    def test_a_task_at_or_above_the_floor_passes_and_a_missing_class_fails(self):
        head = commit(self.repo, {"README.md": "# r2\n"})
        self.assertEqual(ci_checks.check_risk(self.repo, self.base, head, "T-1", self.rules)[0], 0)
        head = commit(self.repo, {"docs/tasks/T-1/TASK.md": "# T-1\n\nno class\n", "app.py": "x = 2\n"})
        code, line = ci_checks.check_risk(self.repo, self.base, head, "T-1", self.rules)
        self.assertEqual(code, 1)
        self.assertIn("declares no risk class", line)


class Grade(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = pathlib.Path(self.tmp.name)
        git(self.repo, "init", "-q", "-b", "main")
        commit(self.repo, {"README.md": "# r\n"})

    def tearDown(self):
        self.tmp.cleanup()

    def test_a_missing_or_invalid_grade_fails(self):
        self.assertIn("missing", ci_checks.check_grade(self.repo, "main")[1])
        commit(self.repo, {"aek.yaml": "adoption_grade: strongish\n"})
        self.assertEqual(ci_checks.check_grade(self.repo, "main")[0], 1)

    def test_the_grade_is_read_from_the_base_ref_not_the_pull_request(self):
        commit(self.repo, {"aek.yaml": "adoption_grade: enforced\n"})
        git(self.repo, "checkout", "-q", "-b", "pr")
        commit(self.repo, {"aek.yaml": "adoption_grade: advisory\n"})
        old = os.environ.pop("GITHUB_REPOSITORY", None)
        try:
            code, line = ci_checks.check_grade(self.repo, "main")  # the PR says advisory; main says enforced
        finally:
            if old is not None:
                os.environ["GITHUB_REPOSITORY"] = old
        self.assertEqual(code, 1)
        self.assertIn("grade enforced", line)
        self.assertEqual(ci_checks.check_grade(self.repo, "pr")[0], 0)

    def test_an_enforced_grade_needs_the_host_rules_it_claims(self):
        commit(self.repo, {"aek.yaml": "adoption_grade: enforced\nkit_revision: " + "a" * 40 + "\n"})
        self.assertIn("AEK_BRANCH", ci_checks.check_grade(self.repo, "main", lambda r, b: ENFORCED_RULES)[1])
        os.environ.update(GITHUB_REPOSITORY="owner/repo", AEK_BRANCH="main")
        try:
            self.assertEqual(ci_checks.check_grade(self.repo, "main", lambda r, b: ENFORCED_RULES)[0], 0)
            for drop, problem in ((0, "approving review"), (1, "status check"), (2, "force pushes")):
                rules = [r for i, r in enumerate(ENFORCED_RULES) if i != drop]
                code, line = ci_checks.check_grade(self.repo, "main", lambda r, b, rules=rules: rules)
                self.assertEqual(code, 1, drop)
                self.assertIn(problem, line)
            for key, problem in (("require_code_owner_review", "code owner"), ("dismiss_stale_reviews_on_push", "dismiss")):
                weak = [{**ENFORCED_RULES[0], "parameters": {**ENFORCED_RULES[0]["parameters"], key: False}}, *ENFORCED_RULES[1:]]
                self.assertIn(problem, ci_checks.check_grade(self.repo, "main", lambda r, b, weak=weak: weak)[1])
            other = [ENFORCED_RULES[0], {"type": "required_status_checks",
                                         "parameters": {"required_status_checks": [{"context": "lint"}]}}, ENFORCED_RULES[2]]
            self.assertIn("verify status check", ci_checks.check_grade(self.repo, "main", lambda r, b: other)[1])
            # Two rulesets: one requires a code owner, the other dismisses stale approvals; both apply.
            split = [{"type": "pull_request", "parameters": {"required_approving_review_count": 1, "require_code_owner_review": True}},
                     {"type": "pull_request", "parameters": {"dismiss_stale_reviews_on_push": True}}, *ENFORCED_RULES[1:]]
            self.assertEqual(ci_checks.check_grade(self.repo, "main", lambda r, b: split)[0], 0)
            self.assertIn("could not be read", ci_checks.check_grade(self.repo, "main", lambda r, b: None)[1])
        finally:
            del os.environ["GITHUB_REPOSITORY"], os.environ["AEK_BRANCH"]


if __name__ == "__main__":
    unittest.main()
