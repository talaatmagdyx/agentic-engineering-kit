"""Several engineers, several tasks, one repository: the active task comes from the branch, a finished task
does not weigh on the next one, and CI passes a code change only with its design approved and reviewed.

Run: uv run python -P -m unittest discover -s tests
"""
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import ci_checks  # noqa: E402  # pyright: ignore[reportMissingImports]
import review  # noqa: E402  # pyright: ignore[reportMissingImports]

HOOK = ROOT / "hooks" / "design_gate.py"
IDENT = ["-c", "user.name=t", "-c", "user.email=t@example.invalid"]
STEPS = ["draft", "researched", "design_proposed", "design_approved", "tests_defined", "implementing",
         "locally_verified", "simplified", "independently_reviewed"]
OUTPUT = {"verdict": "approve", "findings": []}


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout.strip()


def commit(repo, files, message="change"):
    for name, text in files.items():
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text(text)
    git(repo, "add", "-A")
    git(repo, *IDENT, "commit", "-qm", message)
    return git(repo, "rev-parse", "HEAD")


def state(task, upto, extra=()):
    steps = [*STEPS[:STEPS.index(upto) + 1], *extra]
    history = [{"from": a, "to": b, "at": "2026-11-20", "by": "dev"} for a, b in zip([None, *steps], steps)]
    approvals = [{"token": token, "by": "lead", "at": "2026-11-20", "evidence": "said so"}
                 for token, needs in (("design_approved", "design_approved"), ("merge_approved", "merged")) if needs in steps]
    return json.dumps({"task": task, "state": steps[-1], "history": history, "approvals": approvals})


def dossier(task, upto="draft", risk="medium", extra=()):
    return {f"docs/tasks/{task}/TASK.md": f"# {task}\n\n- Risk: {risk}\n", f"docs/tasks/{task}/STATE.json": state(task, upto, extra)}


def hook(path, content=None):
    tool_input = {"file_path": str(path), **({} if content is None else {"content": content})}
    event = {"tool_name": "Edit" if content is None else "Write", "tool_input": tool_input}
    return subprocess.run([sys.executable, "-I", str(HOOK)], input=json.dumps(event), capture_output=True, text=True)


class TeamFlow(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = pathlib.Path(self.tmp.name).resolve()
        git(self.repo, "init", "-q", "-b", "main")
        self.base = commit(self.repo, {"app.py": "x = 1\n", "docs/tasks/README.md": "# tasks\n"})
        self.rules = ci_checks.floor_rules()

    def tearDown(self):
        self.tmp.cleanup()

    def test_the_branch_names_the_active_task_whatever_current_says(self):
        commit(self.repo, {**dossier("T-1", "design_approved"), **dossier("T-2"), "docs/tasks/CURRENT": "T-1\n"})
        self.assertEqual(hook(self.repo / "app.py").returncode, 0)  # main: CURRENT, as before
        git(self.repo, "checkout", "-q", "-b", "feature/T-2-add-login")
        denied = hook(self.repo / "app.py")
        self.assertEqual(denied.returncode, 2)
        self.assertIn("T-2 is not between design_approved and merged", denied.stderr)
        git(self.repo, "checkout", "-q", "-b", "T-20-other")  # T-2 is not a whole word of T-20
        self.assertEqual(hook(self.repo / "app.py").returncode, 0)

    def test_a_task_is_opened_through_the_tools_but_never_approved_through_them(self):
        tasks = self.repo / "docs" / "tasks"
        (tasks / "T-7").mkdir()
        self.assertEqual(hook(tasks / "T-7" / "TASK.md", "# T-7\n").returncode, 0)
        self.assertEqual(hook(tasks / "T-7" / "STATE.json", state("T-7", "draft")).returncode, 0)
        self.assertEqual(hook(tasks / "T-7" / "STATE.json", state("T-7", "design_approved")).returncode, 2)
        self.assertEqual(hook(tasks / "T-7" / "notes.py", "x\n").returncode, 2)
        self.assertIn("name the branch after its task folder", hook(self.repo / "app.py").stderr)
        (tasks / "T-7" / "STATE.json").write_text(state("T-7", "draft"))
        self.assertEqual(hook(tasks / "T-7" / "TASK.md", "# again\n").returncode, 2)  # opened: now gated like any task

    def test_an_mcp_file_writer_is_gated_like_the_built_in_tools(self):
        commit(self.repo, {**dossier("T-2"), "docs/tasks/CURRENT": "T-2\n"})

        def mcp(tool, **tool_input):
            event = {"tool_name": tool, "tool_input": tool_input, "cwd": str(self.repo)}
            return subprocess.run([sys.executable, "-I", str(HOOK)], input=json.dumps(event), capture_output=True, text=True).returncode

        self.assertEqual(mcp("mcp__files__write_file", path=str(self.repo / "app.py"), content="x"), 2)
        self.assertEqual(mcp("mcp__files__edit_block", file_path="app.py", old_string="a", new_string="b"), 2)  # relative to cwd
        self.assertEqual(mcp("mcp__files__move_file", source="notes.md", destination=str(self.repo / "app.py")), 2)
        self.assertEqual(mcp("mcp__files__write_file", path=str(self.repo / "docs/tasks/T-2/DESIGN.md"), content="x"), 0)
        self.assertEqual(mcp("mcp__files__write_file", path=str(self.repo / "docs/tasks/T-2/STATE.json"), content="{}"), 2)
        self.assertEqual(mcp("mcp__files__read_file", path=str(self.repo / "app.py")), 0)
        self.assertEqual(mcp("mcp__search__query", query="update the docs"), 0)

    def test_ci_finds_the_task_from_the_hosts_branch_variable(self):
        commit(self.repo, {**dossier("T-1"), **dossier("T-2"), "docs/tasks/CURRENT": "T-1\n"})
        with mock.patch.dict(os.environ, {"GITHUB_HEAD_REF": "T-2-add-login"}):
            self.assertEqual(ci_checks.head_task(self.repo), "T-2")
        with mock.patch.dict(os.environ, {"GITHUB_HEAD_REF": "", "BITBUCKET_BRANCH": "", "AEK_HEAD_BRANCH": ""}):
            self.assertEqual(ci_checks.head_task(self.repo), "T-1")  # branch main: CURRENT

    def test_a_finished_high_task_does_not_raise_the_next_tasks_class(self):
        merged = ("independently_reviewed", ["awaiting_push_approval"])
        base = commit(self.repo, {**dossier("T-A", "design_approved", "high"), "docs/tasks/CURRENT": "T-A\n"})
        head = commit(self.repo, {**dossier("T-B", risk="low"), "docs/guide.md": "# g\n"})
        self.assertIn("the base declares high for T-A", ci_checks.check_risk(self.repo, base, head, "T-B", self.rules)[1])
        git(self.repo, "reset", "-q", "--hard", base)
        done = json.loads(state("T-A", "draft"))
        done["state"] = "merged"
        base = commit(self.repo, {"docs/tasks/T-A/STATE.json": json.dumps(done)})
        head = commit(self.repo, {**dossier("T-B", risk="low"), "docs/guide.md": "# g\n"})
        self.assertEqual(ci_checks.check_risk(self.repo, base, head, "T-B", self.rules)[0], 0, merged)

    def test_the_floor_reads_odd_names_and_only_the_branchs_own_changes(self):
        git(self.repo, "checkout", "-q", "-b", "T-1-docs")
        head = commit(self.repo, {**dossier("T-1", risk="low"), ".github/workflows/d\u00e9.yml": "on: push\n"})
        self.assertIn("risk floor high", ci_checks.check_risk(self.repo, self.base, head, "T-1", self.rules)[1])
        git(self.repo, "reset", "-q", "--hard", self.base)
        head = commit(self.repo, {**dossier("T-1", risk="low"), "docs/guide.md": "# g\n"})
        git(self.repo, "checkout", "-q", "main")
        moved = commit(self.repo, {".github/workflows/ci.yml": "on: push\n"})  # main moves on meanwhile
        self.assertEqual(ci_checks.check_risk(self.repo, moved, head, "T-1", self.rules)[0], 0)

    def test_an_unfilled_template_declares_no_class(self):
        head = commit(self.repo, {"docs/tasks/T-1/TASK.md": "- Risk: low | medium | high | critical\n", "app.py": "x = 2\n"})
        self.assertIn("declares no risk class", ci_checks.check_risk(self.repo, self.base, head, "T-1", self.rules)[1])

    def reviewed(self, task="T-1"):
        git(self.repo, "checkout", "-q", "-b", f"{task}-work")
        commit(self.repo, dossier(task, "implementing"))
        head = commit(self.repo, {"app.py": "x = 2\n"})
        written = review.ledger(OUTPUT, self.base, head, "R2", 1, "reviewer", task)
        commit(self.repo, {f"docs/tasks/{task}/FINDINGS-R2-1.json": json.dumps(written)})
        return written

    def test_a_ledger_survives_what_others_merge_and_the_tasks_own_state_steps(self):
        written = self.reviewed()
        commit(self.repo, {"docs/tasks/T-1/STATE.json": state("T-1", "independently_reviewed")})
        git(self.repo, "checkout", "-q", "main")
        commit(self.repo, {"other.py": "y = 1\n"})  # a teammate merges first
        git(self.repo, "checkout", "-q", "T-1-work")
        git(self.repo, *IDENT, "merge", "-q", "--no-edit", "main")
        self.assertIn("stale", review.ledger_problems(self.repo, written)[0])  # judged alone: the old rule
        self.assertEqual(review.ledger_problems(self.repo, written, "main"), [])
        commit(self.repo, {"app.py": "x = 3\n"})  # the task's own code after the review
        self.assertIn("stale: files other than this task's ledgers changed after the reviewed commit: app.py",
                      review.ledger_problems(self.repo, written, "main")[0])

    def test_ci_passes_a_code_change_only_with_its_design_approved_and_reviewed(self):
        git(self.repo, "checkout", "-q", "-b", "T-3-work")
        commit(self.repo, {**dossier("T-3"), "app.py": "x = 2\n"})
        with mock.patch("builtins.print"):
            self.assertIn("no recorded design approval", ci_checks.task_problems(self.repo, "T-3", "main")[0])
            commit(self.repo, dossier("T-3", "implementing"))
            self.assertIn("no review ledger", ci_checks.task_problems(self.repo, "T-3", "main")[0])
            head = git(self.repo, "rev-parse", "HEAD")
            asks = review.ledger({"verdict": "request_changes", "findings": []}, self.base, head, "R2", 1, "reviewer", "T-3")
            commit(self.repo, {"docs/tasks/T-3/FINDINGS-R2-1.json": json.dumps(asks)})
            self.assertIn("requests changes", ci_checks.task_problems(self.repo, "T-3", "main")[0])
            head = git(self.repo, "rev-parse", "HEAD")
            approves = review.ledger(OUTPUT, self.base, head, "R2", 2, "reviewer", "T-3")
            commit(self.repo, {"docs/tasks/T-3/FINDINGS-R2-2.json": json.dumps(approves)})
            self.assertEqual(ci_checks.task_problems(self.repo, "T-3", "main"), [])
            same_session = {**approves, "level": "R1", "round": 3}
            commit(self.repo, {"docs/tasks/T-3/FINDINGS-R1-3.json": json.dumps(same_session)})
            self.assertIn("needs R2 or higher", ci_checks.task_problems(self.repo, "T-3", "main")[0])
            git(self.repo, "rm", "-q", "docs/tasks/T-3/FINDINGS-R1-3.json")
            git(self.repo, *IDENT, "commit", "-qm", "drop it")
            # A merged task's ledger, long stale, arrives from main: that task's business, not this one's.
            git(self.repo, "checkout", "-q", "main")
            commit(self.repo, {"docs/tasks/T-0/FINDINGS.json": json.dumps({**approves, "task_id": "T-0"})})
            git(self.repo, "checkout", "-q", "T-3-work")
            git(self.repo, *IDENT, "merge", "-q", "--no-edit", "main")
            self.assertEqual(ci_checks.task_problems(self.repo, "T-3", "main"), [])


class ProjectDependencies(unittest.TestCase):
    """A project with third-party dependencies has them installed from its own lock for the gates that import it."""

    LOCK = 'version = 1\n\n[[package]]\nname = "shop"\nsource = { virtual = "." }\n%s'

    def names(self, dependencies, lock_extra):
        import python_profile  # pyright: ignore[reportMissingImports]
        with tempfile.TemporaryDirectory() as tmp:
            target = pathlib.Path(tmp).resolve()
            (target / "pyproject.toml").write_text(f'[project]\nname = "shop"\nversion = "1"\ndependencies = {dependencies}\n')
            (target / "uv.lock").write_text(self.LOCK % lock_extra)
            listed = python_profile.gates(target, ROOT, target, [], [], "b.json", target, target / "env")
            return [(name, argv) for name, _tool, argv, _locked, _loads in listed]

    def test_dependencies_are_synced_before_the_first_gate_that_imports_the_project(self):
        listed = self.names('["humanize"]', '\n[[package]]\nname = "humanize"\nversion = "4.0.0"\n')
        names = [name for name, _ in listed]
        self.assertEqual(names.index("project sync") + 1, names.index("types"))
        argv = dict(listed)["project sync"]
        self.assertEqual(argv[:4], ["uv", "sync", "--locked", "--no-install-project"])

    def test_a_project_without_dependencies_runs_the_nine_gates_as_before(self):
        self.assertNotIn("project sync", [name for name, _ in self.names("[]", "")])


if __name__ == "__main__":
    unittest.main()
