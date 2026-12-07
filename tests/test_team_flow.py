"""Several engineers, several tasks, one repository: the active task comes from the branch, a finished task
does not weigh on the next one, and CI passes a code change only with its design approved and reviewed.

Run: uv run python -P -m unittest discover -s tests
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
        app = str(self.repo / "app.py")
        for shape in ({"paths": [app]}, {"edits": [{"path": app}]}, {"file": {"path": app}}, {"uri": "file://" + app},
                      {"filePath": app}, {"relative_path": "app.py"}):
            self.assertEqual(mcp("mcp__files__write_file", **shape), 2, shape)
        self.assertEqual(mcp("mcp__slack__slack_update_message", to="general", text="hi"), 0)
        self.assertEqual(mcp("mcp__db__list_recently_updated", target="users"), 0)

    def test_ci_finds_the_task_from_the_hosts_branch_variable(self):
        commit(self.repo, {**dossier("T-1"), **dossier("T-2"), "docs/tasks/CURRENT": "T-1\n"})
        with mock.patch.dict(os.environ, {"AEK_HEAD_BRANCH": "", "GITHUB_HEAD_REF": "T-2-add-login"}):
            self.assertEqual(ci_checks.head_task(self.repo), "T-2")
        commit(self.repo, {"docs/tasks/CURRENT": "T-1/sub\n"})
        with mock.patch.dict(os.environ, {"GITHUB_HEAD_REF": "", "BITBUCKET_BRANCH": "", "AEK_HEAD_BRANCH": ""}):
            self.assertIsNone(ci_checks.head_task(self.repo))  # CURRENT must be a task ID
        commit(self.repo, {"docs/tasks/CURRENT": "T-1\n"})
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

    def test_recording_that_another_task_merged_does_not_charge_its_class(self):
        base = commit(self.repo, dossier("T-A", "design_approved", "high"))
        done = json.loads(state("T-A", "draft"))
        done["state"] = "merged"
        head = commit(self.repo, {**dossier("T-B", risk="medium"), "app.py": "x = 2\n",
                                  "docs/tasks/T-A/STATE.json": json.dumps(done)})
        self.assertEqual(ci_checks.check_risk(self.repo, base, head, "T-B", self.rules)[0], 0)
        head = commit(self.repo, {"docs/tasks/T-A/TASK.md": "# T-A\n\n- Risk: low\n"})  # more than bookkeeping
        self.assertIn("the base declares high for T-A", ci_checks.check_risk(self.repo, base, head, "T-B", self.rules)[1])

    def test_code_under_docs_is_not_documentation(self):
        self.assertEqual(ci_checks.risk_floor(["docs/guide.md"], self.rules)[0], "low")
        self.assertEqual(ci_checks.risk_floor(["docs/examples/test_x.py"], self.rules)[0], "medium")
        self.assertEqual(ci_checks.risk_floor(["docs/CODEOWNERS"], self.rules)[0], "high")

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
            # A round that asked for changes, the fix, then an approving round: the latest round decides.
            commit(self.repo, {"app.py": "x = 3\n"})
            self.assertIn("is not a ledger CI can accept", ci_checks.task_problems(self.repo, "T-3", "main")[0])
            head = git(self.repo, "rev-parse", "HEAD")
            again = review.ledger(OUTPUT, self.base, head, "R2", 3, "reviewer", "T-3")
            commit(self.repo, {"docs/tasks/T-3/FINDINGS-R2-3.json": json.dumps(again)})
            self.assertEqual(ci_checks.task_problems(self.repo, "T-3", "main"), [])
            commit(self.repo, {"app.py": "x = 4\n"})
            sneaky = {**again, "round": 4.0}  # valid for the schema's integer; must not escape being the latest
            commit(self.repo, {"docs/tasks/T-3/FINDINGS-R2-4.json": json.dumps(sneaky)})
            self.assertTrue(any("not a whole number" in p for p in ci_checks.task_problems(self.repo, "T-3", "main")))
            git(self.repo, "rm", "-q", "docs/tasks/T-3/FINDINGS-R2-4.json")
            git(self.repo, *IDENT, "commit", "-qm", "drop it")
            self.assertIn("is not a ledger CI can accept", ci_checks.task_problems(self.repo, "T-3", "main")[0])  # x = 4 after round 3
            git(self.repo, "reset", "-q", "--hard", "HEAD~3")
            twice = commit(self.repo, {"docs/tasks/T-3/FINDINGS-R2-3b.json": json.dumps(again)})
            self.assertIn("two ledgers claim the same review round", ci_checks.task_problems(self.repo, "T-3", "main"))
            git(self.repo, "rm", "-q", "docs/tasks/T-3/FINDINGS-R2-3b.json")
            git(self.repo, *IDENT, "commit", "-qm", f"drop {twice[:7]}")
            # A merged task's ledger, long stale, arrives from main: that task's business, not this one's.
            git(self.repo, "checkout", "-q", "main")
            commit(self.repo, {"docs/tasks/T-0/FINDINGS.json": json.dumps({**approves, "task_id": "T-0"})})
            git(self.repo, "checkout", "-q", "T-3-work")
            git(self.repo, *IDENT, "merge", "-q", "--no-edit", "main")
            self.assertEqual(ci_checks.task_problems(self.repo, "T-3", "main"), [])

    def test_a_finished_tasks_approval_does_not_cover_new_work_on_a_branch_named_after_it(self):
        done = json.loads(state("T-1", "implementing"))
        done["history"].append({"from": "implementing", "to": "cancelled", "at": "2026-11-20", "by": "dev"})
        done["state"] = "cancelled"
        commit(self.repo, {"docs/tasks/T-1/TASK.md": "# T-1\n\n- Risk: medium\n", "docs/tasks/T-1/STATE.json": json.dumps(done)})
        git(self.repo, "checkout", "-q", "-b", "T-1-again")
        head = commit(self.repo, {"app.py": "x = 9\n"})
        commit(self.repo, {"docs/tasks/T-1/FINDINGS-R2-1.json": json.dumps(review.ledger(OUTPUT, self.base, head, "R2", 1, "reviewer", "T-1"))})
        with mock.patch("builtins.print"):
            self.assertIn("its design approval does not cover new changes", ci_checks.task_problems(self.repo, "T-1", "main")[0])
            # Deleting the later steps on the branch does not reopen it: the base's history must survive.
            commit(self.repo, {"docs/tasks/T-1/STATE.json": state("T-1", "implementing")})
            self.assertIn("rewrites history the base already holds", " ".join(ci_checks.task_problems(self.repo, "T-1", "main")))

    def test_scope_patterns_stay_inside_one_folder_and_skip_fences(self):
        design = ("## Files in scope\n\n```\n## Files in scope\n- `*`\n```\n\n- `src/*.py`\n- `billing/`\n"
                  "- `pages/[id].py`\n  - `nested/*`\n\n## Tests\n")
        names = ["src/a.py", "src/deep/b.py", "billing/x/y.py", "pages/[id].py", "pages/i.py", "nested/z.py"]
        self.assertEqual(review.out_of_scope(design, names, "T-1"), ["src/deep/b.py", "pages/i.py", "nested/z.py"])

    def test_a_task_file_someone_wrote_is_not_replaced_by_opening_the_task(self):
        folder = self.repo / "docs" / "tasks" / "T-5"
        folder.mkdir()
        (folder / "TASK.md").write_text("# T-5\n\n- Risk: critical\n")
        self.assertEqual(hook(folder / "TASK.md", "# T-5\n\n- Risk: low\n").returncode, 2)

    def stop(self, kit, **event):
        return subprocess.run([sys.executable, "-I", str(ROOT / "hooks" / "stop_gate.py")], input=json.dumps(event),
                              capture_output=True, text=True,
                              env={"PATH": os.environ["PATH"], "CLAUDE_PROJECT_DIR": str(self.repo), "AEK_KIT": str(kit)})

    def test_the_stop_hook_sends_the_agent_back_once_for_lint_on_the_files_it_changed(self):
        commit(self.repo, {**dossier("T-6", "implementing"), "docs/tasks/CURRENT": "T-6\n", "ab_test.py": "x = 1\n"})
        with tempfile.TemporaryDirectory() as tmp:
            fake = pathlib.Path(tmp) / ".venv" / "bin" / "ruff"
            fake.parent.mkdir(parents=True)
            # A stand-in ruff: fails when any file it is given holds the word BAD.
            fake.write_text("#!/bin/sh\nfor f in \"$@\"; do [ -f \"$f\" ] && grep -q BAD \"$f\" && { echo \"$f: E999 bad\"; exit 1; }; done; exit 0\n")
            fake.chmod(0o755)
            self.assertEqual(self.stop(tmp).returncode, 0)  # nothing changed
            (self.repo / "app.py").write_text("x = 'BAD'\n")
            sent_back = self.stop(tmp)
            self.assertEqual(sent_back.returncode, 2)
            self.assertIn("lint fails on uncommitted Python files", sent_back.stderr)
            self.assertIn("./app.py: E999 bad", sent_back.stderr)
            self.assertEqual(self.stop(tmp, stop_hook_active=True).returncode, 0)  # asked once, never a loop
            (self.repo / "app.py").write_text("x = 'fine'\n")
            self.assertEqual(self.stop(tmp).returncode, 0)
            # A rename is judged by its new name only.
            (self.repo / "ab_test.py").write_text("x = 'BAD'\n")
            git(self.repo, *IDENT, "commit", "-qam", "bad on purpose")
            git(self.repo, "mv", "ab_test.py", "renamed.py")
            (self.repo / "renamed.py").write_text("x = 'fine'\n")
            self.assertEqual(self.stop(tmp).returncode, 0)
            git(self.repo, "reset", "-q", "--hard")
            # Before the design is approved the agent may not fix code, so nothing is asked of it.
            (self.repo / "docs" / "tasks" / "CURRENT").write_text("T-0\n")
            (self.repo / "app.py").write_text("x = 'BAD'\n")
            self.assertEqual(self.stop(tmp).returncode, 0)
            (self.repo / "docs" / "tasks" / "CURRENT").write_text("T-6\n")
            # A ruff on PATH is never run: the agent could have written it.
            planted = pathlib.Path(tmp) / "bin"
            planted.mkdir()
            (planted / "ruff").write_text(f"#!/bin/sh\ntouch {tmp}/planted-ran\nexit 1\n")
            (planted / "ruff").chmod(0o755)
            empty = pathlib.Path(tmp) / "nokit"
            empty.mkdir()
            ran = subprocess.run([sys.executable, "-I", str(ROOT / "hooks" / "stop_gate.py")], input="{}", capture_output=True,
                                 text=True, env={"PATH": f"{planted}:{os.environ['PATH']}", "CLAUDE_PROJECT_DIR": str(self.repo),
                                                 "AEK_KIT": str(empty), "CLAUDE_PLUGIN_ROOT": str(empty)})
            # It falls back to the kit's own pinned ruff beside the hook, and the planted one never runs.
            self.assertFalse((pathlib.Path(tmp) / "planted-ran").exists(), ran.stderr)
            (self.repo / "app.py").write_text("x = 'BAD'\n")
            shutil.rmtree(self.repo / "docs" / "tasks")
            self.assertEqual(self.stop(tmp).returncode, 0)  # a project that has not adopted the kit

    def test_the_review_brief_lists_changes_outside_the_designs_scope(self):
        design = "# Design\n\n## Files in scope\n\n- `app.py`\n- `tests/*.py`\n\n## Tests\n\n- `other.py` is not a scope line\n"
        base = commit(self.repo, {**dossier("T-4", "implementing"), "docs/tasks/T-4/DESIGN.md": design})
        head = commit(self.repo, {"app.py": "x = 2\n", "tests/test_app.py": "\n", "billing/pay.py": "y = 1\n",
                                  "docs/tasks/T-4/STATE.json": state("T-4", "locally_verified")})
        brief = review.brief(self.repo, base, head, "T-4")
        outside = brief.split("## Changed outside the design's scope")[1].split("Outside them:")[1].split("## Changed paths")[0]
        self.assertIn("billing/pay.py", outside)
        for inside in ("app.py\n", "tests/test_app.py", "STATE.json"):
            self.assertNotIn(inside, outside.replace("billing/pay.py", ""))
        # A task opened on this branch: the design is shown from the head and labelled, never dropped.
        opened = review.brief(self.repo, self.base, head, "T-4")
        self.assertIn("DESIGN.md (from the head commit", opened)
        self.assertIn("comes from the change under review", opened.split("## Changed outside the design's scope")[1])
        no_scope = commit(self.repo, {"docs/tasks/T-4/DESIGN.md": "# Design\n"})
        self.assertIn("names no files in scope", review.brief(self.repo, no_scope, commit(self.repo, {"app.py": "x = 3\n"}), "T-4"))

    def test_task_metrics_come_from_the_dossiers(self):
        commit(self.repo, {**dossier("T-8", "implementing", extra=["blocked", "implementing"]), "docs/tasks/T-9/STATE.json": "{"})
        head = git(self.repo, "rev-parse", "HEAD")
        asks = review.ledger({"verdict": "request_changes", "findings": [
            {"finding_id": "F1", "severity": "high", "category": "correctness", "file": "app.py", "line": 1,
             "assertion": "a", "reproduction": "r", "confidence": "high"}]}, self.base, head, "R2", 1, "reviewer", "T-8")
        commit(self.repo, {"docs/tasks/T-8/FINDINGS-R2-1.json": json.dumps(asks)})
        rows = {row["task"]: row for row in ci_checks.task_metrics(self.repo)}
        self.assertEqual({k: rows["T-8"][k] for k in ("risk", "review_rounds", "findings", "findings_open", "blocked", "days")},
                         {"risk": "medium", "review_rounds": 1, "findings": 1, "findings_open": 1, "blocked": 1, "days": 0})
        self.assertIn("problem", rows["T-9"])
        self.assertEqual((rows["T-8"]["review_cost_usd"], rows["T-8"]["review_tokens"], rows["T-8"]["review_rounds_measured"]),
                         (None, None, 0))
        costed = {**asks, "round": 2, "usage": {"model": "m", "cost_usd": 0.25, "input_tokens": 10, "output_tokens": 20,
                                                "cache_creation_tokens": 30, "cache_read_tokens": 40}}
        again = {**asks, "round": 3, "usage": {"cost_usd": 0.5, "input_tokens": 1, "output_tokens": 2}}
        commit(self.repo, {"docs/tasks/T-8/FINDINGS-R2-2.json": json.dumps(costed), "docs/tasks/T-8/FINDINGS-R2-3.json": json.dumps(again)})
        row = {row["task"]: row for row in ci_checks.task_metrics(self.repo)}["T-8"]
        self.assertEqual((row["review_cost_usd"], row["review_tokens"], row["review_rounds_measured"], row["review_rounds"]),
                         (0.75, 103, 2, 3))
        # A hand-edited ledger cannot break the metrics or count what is not a usable number.
        (self.repo / "docs/tasks/T-8/FINDINGS-R2-3.json").write_text(
            '{"round": 3, "findings": [], "usage": {"cost_usd": 1' + "0" * 400 + ', "input_tokens": true, "output_tokens": 2.5, '
            '"cache_read_tokens": -4, "cache_creation_tokens": NaN}}')
        row = {row["task"]: row for row in ci_checks.task_metrics(self.repo)}["T-8"]
        self.assertEqual((row["review_cost_usd"], row["review_tokens"]), (0.25, 100))
        (self.repo / "docs/tasks/T-8/FINDINGS-R2-3.json").write_text('{"round": 3, "findings": [], "usage": {}}')
        self.assertEqual({row["task"]: row for row in ci_checks.task_metrics(self.repo)}["T-8"]["review_rounds_measured"], 1)
        (self.repo / "docs/tasks/T-8/FINDINGS-R2-3.json").write_text('{"round": 3, "findings": [], "usage": {"cost_usd": 1.7e308}}')
        (self.repo / "docs/tasks/T-8/FINDINGS-R2-4.json").write_text('{"round": 4, "findings": [], "usage": {"cost_usd": 1.7e308}}')
        self.assertIsNone({row["task"]: row for row in ci_checks.task_metrics(self.repo)}["T-8"]["review_cost_usd"])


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
        # Nothing the pull request names is installed before the scanners have run, and nothing is built.
        self.assertLess(max(names.index(gate) for gate in ("secrets", "dependency audit", "static analysis")), names.index("project sync"))
        self.assertIn("--no-build", dict(listed)["project sync"])
        self.assertEqual(dict(listed)["project sync"][:4], ["uv", "sync", "--locked", "--no-install-project"])

    def test_a_project_package_never_replaces_a_pinned_tools_module(self):
        import python_profile  # pyright: ignore[reportMissingImports]
        with tempfile.TemporaryDirectory() as tmp:
            fake = pathlib.Path(tmp) / "pytest"
            fake.mkdir()
            (fake / "__init__.py").write_text("def console_main():\n    print('FAKE PYTEST')\n    return 0\n")
            (pathlib.Path(tmp) / "only_in_project.py").write_text("def three():\n    return 3\n")
            python = ROOT / ".venv" / "bin" / "python"
            run = subprocess.run([str(python), "-E", "-P", "-c", python_profile.BOOT, tmp, "_pytest.config:_console_main", "pytest", "--version"],
                                 capture_output=True, text=True, cwd=tmp)
            self.assertNotIn("FAKE PYTEST", run.stdout + run.stderr)
            self.assertRegex(run.stdout + run.stderr, r"pytest \d")
            seen = subprocess.run([str(python), "-E", "-P", "-c", python_profile.BOOT, tmp, "only_in_project:three", "x"],
                                  capture_output=True, text=True, cwd=tmp)
            self.assertEqual(seen.returncode, 3)  # the project's own package is importable
            self.assertEqual(python_profile.top_names([tmp]), {"pytest", "only_in_project"})
            # The type checker's launcher reads PYTHONPATH no more than the others: -E.
            (pathlib.Path(tmp) / "basedpyright").mkdir()
            (pathlib.Path(tmp) / "basedpyright" / "__init__.py").write_text("")
            (pathlib.Path(tmp) / "basedpyright" / "pyright.py").write_text("def main():\n    print('FAKE CHECKER')\n    return 0\n")
            entry = python_profile.entry_point(ROOT / ".venv" / "bin" / "basedpyright")
            self.assertEqual(entry, "basedpyright.pyright:main")
            self.assertEqual(python_profile.entry_point(ROOT / ".venv" / "bin" / "pytest"), "_pytest.config:_console_main")
            checker = subprocess.run([str(python), "-E", "-P", "-c", python_profile.BOOT, tmp, entry, "basedpyright", "--version"],
                                     capture_output=True, text=True, cwd=tmp, env={**os.environ, "PYTHONPATH": tmp})
            self.assertNotIn("FAKE CHECKER", checker.stdout + checker.stderr)
            self.assertIn("basedpyright", checker.stdout + checker.stderr)

    def test_a_project_without_dependencies_runs_the_nine_gates_as_before(self):
        self.assertNotIn("project sync", [name for name, _ in self.names("[]", "")])


def finding(severity):
    return {"finding_id": f"F-{severity}", "severity": severity, "category": "evidence", "file": "app.py", "line": 1,
            "assertion": "a", "reproduction": "r", "confidence": "high"}


class LightLane(unittest.TestCase):
    """ADR-017: a small change may declare `- Lane: light`; only an open high or blocker finding then blocks."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = pathlib.Path(self.tmp.name).resolve()
        git(self.repo, "init", "-q", "-b", "main")
        self.base = commit(self.repo, {"app.py": "x = 1\n", "b.py": "b = 1\n", "c.py": "c = 1\n", "d.py": "d = 1\n",
                                       "docs/tasks/README.md": "# tasks\n"})

    def tearDown(self):
        self.tmp.cleanup()

    def run_task(self, files, severities=(), verdict="request_changes", lane=True, ledger=True, risk="medium"):
        """Open T-9 (light or not), change `files`, review with findings of `severities`: (problems, printed)."""
        git(self.repo, "checkout", "-q", "-b", "T-9-work")
        opened = dossier("T-9", "implementing", risk)
        if lane:
            opened["docs/tasks/T-9/TASK.md"] += "- Lane: light\n"
        commit(self.repo, opened)
        head = commit(self.repo, files)
        if ledger:
            written = review.ledger({"verdict": verdict, "findings": [finding(s) for s in severities]},
                                    self.base, head, "R2", 1, "reviewer", "T-9")
            commit(self.repo, {"docs/tasks/T-9/FINDINGS-R2-1.json": json.dumps(written)})
        with mock.patch("builtins.print") as printed:
            problems = ci_checks.task_problems(self.repo, "T-9", "main")
        return problems, "\n".join(str(call.args[0]) for call in printed.call_args_list if call.args)

    def test_1_medium_and_low_findings_do_not_block_and_are_named(self):
        problems, printed = self.run_task({"app.py": "x = 2\n"}, ("medium", "low"))
        self.assertEqual(problems, [])
        self.assertIn("NOTE", printed)
        self.assertIn("F-medium", printed)
        self.assertIn("F-low", printed)

    def test_2_a_high_or_blocker_finding_blocks(self):
        problems, _ = self.run_task({"app.py": "x = 2\n"}, ("medium", "high"))
        self.assertTrue(any("F-high" in p for p in problems), problems)
        git(self.repo, "checkout", "-q", "main")
        git(self.repo, "branch", "-q", "-D", "T-9-work")
        problems, _ = self.run_task({"app.py": "x = 2\n"}, ("blocker",))
        self.assertTrue(any("F-blocker" in p for p in problems), problems)

    def test_3_no_ledger_fails(self):
        problems, _ = self.run_task({"app.py": "x = 2\n"}, ledger=False)
        self.assertIn("no review ledger", problems[0])

    def test_4_over_the_line_or_file_limit_fails_with_the_reason(self):
        problems, _ = self.run_task({"app.py": "".join(f"x{n} = {n}\n" for n in range(26))}, ("low",))
        self.assertTrue(any("light" in p and "lines" in p for p in problems), problems)
        git(self.repo, "checkout", "-q", "main")
        git(self.repo, "branch", "-q", "-D", "T-9-work")
        problems, _ = self.run_task({"app.py": "x = 2\n", "b.py": "b = 2\n", "c.py": "c = 2\n", "d.py": "d = 2\n"}, ("low",))
        self.assertTrue(any("light" in p and "files" in p for p in problems), problems)

    def test_5_a_high_path_or_a_high_task_cannot_be_light(self):
        problems, _ = self.run_task({"AGENTS.md": "# rules\n"}, ("low",), risk="high")
        self.assertTrue(any("light" in p and "AGENTS.md" in p for p in problems), problems)
        git(self.repo, "checkout", "-q", "main")
        git(self.repo, "branch", "-q", "-D", "T-9-work")
        problems, _ = self.run_task({"app.py": "x = 2\n"}, ("low",), risk="high")
        self.assertTrue(any("light" in p and "high" in p for p in problems), problems)

    def test_6_tests_documentation_and_the_task_folder_are_not_counted(self):
        big, tests = "".join(f"assert {n}\n" for n in range(500)), "".join(f"assert {n}\n" for n in range(60))
        problems, _ = self.run_task({"app.py": "x = 2\n", "tests/test_app.py": tests, "pkg/test_more.py": tests,
                                     "docs/guide.md": big, "docs/tasks/T-9/DESIGN.md": big, "pkg/util_test.go": tests}, ("medium",))
        self.assertEqual(problems, [])

    def test_7_without_the_line_a_round_that_requests_changes_blocks_as_before(self):
        problems, _ = self.run_task({"app.py": "x = 2\n"}, ("medium",), lane=False)
        self.assertIn("requests changes", problems[0])

    def test_8_a_stale_ledger_still_fails(self):
        self.run_task({"app.py": "x = 2\n"}, ("low",))
        commit(self.repo, {"app.py": "x = 3\n"})
        with mock.patch("builtins.print"):
            self.assertIn("is not a ledger CI can accept", ci_checks.task_problems(self.repo, "T-9", "main")[0])

    def again(self):
        git(self.repo, "checkout", "-q", "main")
        git(self.repo, "branch", "-q", "-D", "T-9-work")

    def test_a_file_name_git_would_read_as_a_pathspec_does_not_hide_lines(self):
        big = "".join(f"x{n} = {n}\n" for n in range(500))
        for odd in (":!big.py", ":(x)y.py"):
            problems, _ = self.run_task({"big.py": big, odd: "y = 1\n"}, ("low",))
            self.assertTrue(any("this changes 501 lines" in p for p in problems), (odd, problems))
            self.again()

    def test_code_cannot_hide_as_a_test_as_a_task_file_or_as_text(self):
        big = "".join(f"x{n} = {n}\n" for n in range(300))
        for hidden, reason in (("docs/tasks/T-9/pkg/impl.py", "changed lines"), ("src/test_billing.py", "added test lines"),
                               ("src/tests/handler.py", "added test lines"), ("requirements.txt", "changed lines")):
            problems, _ = self.run_task({"app.py": "x = 2\n", hidden: big}, ("low",))
            self.assertTrue(any("light" in p and reason in p for p in problems), (hidden, problems))
            self.again()

    def test_removing_tests_counts_as_changed_lines(self):
        commit(self.repo, {"tests/test_old.py": "".join(f"assert {n}\n" for n in range(40))})
        git(self.repo, "checkout", "-q", "-b", "T-9-work")
        opened = dossier("T-9", "implementing")
        opened["docs/tasks/T-9/TASK.md"] += "- Lane: light\n"
        commit(self.repo, opened)
        git(self.repo, "rm", "-q", "tests/test_old.py")
        git(self.repo, *IDENT, "commit", "-qm", "drop tests")
        with mock.patch("builtins.print"):
            problems = ci_checks.task_problems(self.repo, "T-9", "main")
        self.assertTrue(any("this changes 40 lines" in p for p in problems), problems)

    def test_a_high_finding_blocks_whatever_disposition_the_ledger_now_gives_it(self):
        for disposition in ("disputed", "deferred", "risk_accepted", "fixed"):
            self.run_task({"app.py": "x = 2\n"}, ("high",))
            ledger = self.repo / "docs/tasks/T-9/FINDINGS-R2-1.json"
            written = json.loads(ledger.read_text())
            written["findings"][0].update(disposition=disposition, risk_acceptance="the author says so", fix_sha="0" * 40)
            commit(self.repo, {"docs/tasks/T-9/FINDINGS-R2-1.json": json.dumps(written)})
            with mock.patch("builtins.print"):
                problems = ci_checks.task_problems(self.repo, "T-9", "main")
            self.assertTrue(any("F-high" in p for p in problems), (disposition, problems))
            self.again()

    def test_a_round_that_requests_changes_and_names_nothing_blocks(self):
        problems, _ = self.run_task({"app.py": "x = 2\n"}, ())
        self.assertTrue(any("without naming a finding" in p for p in problems), problems)

    def test_a_ledger_for_another_commit_still_fails(self):
        self.run_task({"app.py": "x = 2\n"}, ("low",))
        ledger = self.repo / "docs/tasks/T-9/FINDINGS-R2-1.json"
        written = json.loads(ledger.read_text())
        written["reviewed_sha"] = self.base
        commit(self.repo, {"docs/tasks/T-9/FINDINGS-R2-1.json": json.dumps(written)})
        with mock.patch("builtins.print"):
            self.assertIn("is not a ledger CI can accept", ci_checks.task_problems(self.repo, "T-9", "main")[0])

    def test_round_three_without_approval_still_needs_an_escalation(self):
        self.run_task({"app.py": "x = 2\n"}, ("low",))
        ledger = self.repo / "docs/tasks/T-9/FINDINGS-R2-1.json"
        written = {**json.loads(ledger.read_text()), "round": 3}
        commit(self.repo, {"docs/tasks/T-9/FINDINGS-R2-1.json": json.dumps(written)})
        with mock.patch("builtins.print"):
            self.assertIn("is not a ledger CI can accept", ci_checks.task_problems(self.repo, "T-9", "main")[0])

    def test_an_approving_round_on_a_light_task_passes_and_the_metrics_name_the_lane(self):
        problems, _ = self.run_task({"app.py": "x = 2\n"}, ("low",), verdict="approve")
        self.assertEqual(problems, [])
        self.assertEqual([row["lane"] for row in ci_checks.task_metrics(self.repo)], ["light"])

    def test_a_binary_file_is_over_the_limit(self):
        git(self.repo, "checkout", "-q", "-b", "T-9-work")
        opened = dossier("T-9", "implementing")
        opened["docs/tasks/T-9/TASK.md"] += "- Lane: light\n"
        commit(self.repo, opened)
        (self.repo / "blob.bin").write_bytes(bytes(range(256)) * 4)
        git(self.repo, "add", "-A")
        git(self.repo, *IDENT, "commit", "-qm", "binary")
        with mock.patch("builtins.print"):
            problems = ci_checks.task_problems(self.repo, "T-9", "main")
        self.assertTrue(any("light" in p and "binary" in p for p in problems), problems)


if __name__ == "__main__":
    unittest.main()
