"""The design-gate hook allows an edit only inside the active task's dossier until design_approved.

Run: uv run python -P -m unittest discover -s tests
"""
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
HOOK = ROOT / "hooks" / "design_gate.py"
VALID = ROOT / "tests" / "fixtures" / "dossiers-valid" / "docs" / "tasks"


def run_hook(project, path, **extra):
    event = {"tool_input": {"file_path": str(path)}, "cwd": str(project), **extra}
    event.setdefault("tool_name", "Write" if "content" in event["tool_input"] else "Edit")
    return subprocess.run([sys.executable, "-I", str(HOOK)], input=json.dumps(event), capture_output=True,
                          text=True, env={"CLAUDE_PROJECT_DIR": str(project)})


class DesignGate(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.project = pathlib.Path(self.tmp.name).resolve()
        shutil.copytree(VALID, self.project / "docs" / "tasks")  # T-1 approved, T-2 design_proposed
        (self.project / "docs" / "tasks" / "CURRENT").unlink()
        self.src = self.project / "src" / "app.py"

    def tearDown(self):
        self.tmp.cleanup()

    def use(self, task):
        (self.project / "docs" / "tasks" / "CURRENT").write_text(task + "\n")

    def test_unapproved_task_blocks_edits_outside_its_dossier(self):
        self.use("T-2")
        result = run_hook(self.project, self.src)
        self.assertEqual(result.returncode, 2)
        self.assertIn("T-2 is not between design_approved and merged", result.stderr)
        for other in (self.project / "docs" / "tasks" / "T-1" / "x.md", self.project / "docs" / "tasks" / "CURRENT"):
            self.assertEqual(run_hook(self.project, other).returncode, 2, other)

    def test_case_variant_of_the_project_path_is_still_gated(self):
        self.use("T-2")
        self.src.parent.mkdir()
        self.src.write_text("x\n")
        variant = pathlib.Path(str(self.src).swapcase())
        if not variant.exists():
            self.skipTest("case-sensitive file system")
        self.assertEqual(run_hook(self.project, variant).returncode, 2)

    def test_approval_entries_cannot_be_written_through_the_tools(self):
        self.use("T-2")
        state_file = self.project / "docs" / "tasks" / "T-2" / "STATE.json"
        text = state_file.read_text()
        entry = '"approvals": [{"token": "design_approved", "by": "a", "at": "b", "evidence": "c"}]'
        forged = text.replace('"approvals": []', entry)
        self.assertNotEqual(forged, text)
        write = run_hook(self.project, state_file, tool_input={"file_path": str(state_file), "content": forged})
        self.assertEqual(write.returncode, 2)
        self.assertIn("written by a human", write.stderr)
        edit = run_hook(self.project, state_file, tool_input={
            "file_path": str(state_file), "old_string": '"approvals": []', "new_string": entry})
        self.assertEqual(edit.returncode, 2)
        lower = state_file.with_name("state.json")
        self.assertEqual(run_hook(self.project, lower, tool_input={"file_path": str(lower), "content": forged}).returncode, 2)
        new_task = self.project / "docs" / "tasks" / "T-9" / "STATE.json"
        self.assertEqual(run_hook(self.project, new_task, tool_input={"file_path": str(new_task), "content": forged}).returncode, 2)
        state = json.loads(text)
        state["history"].append({"from": "design_proposed", "to": "blocked", "at": "x", "by": "agent"})
        state["state"] = "blocked"
        appended = run_hook(self.project, state_file, tool_input={"file_path": str(state_file),
                                                                  "content": json.dumps(state)})
        self.assertEqual(appended.returncode, 0, appended.stderr)

    def test_state_edits_the_hook_cannot_simulate_exactly_are_refused(self):
        self.use("T-2")
        state_file = self.project / "docs" / "tasks" / "T-2" / "STATE.json"
        cases = {
            "curly quotes": {"old_string": "“approvals”: []", "new_string": '"approvals": []'},
            "empty old_string": {"old_string": "", "new_string": "x"},
            "not unique": {"old_string": '"2026-11-17"', "new_string": '"2026-11-18"'},
            "no edit fields": {},
            "invalid result": {"content": "{"},
            "dollar in new_string": {"old_string": '"T-2"', "new_string": '"$&"'},
        }
        for name, extra in cases.items():
            result = run_hook(self.project, state_file, tool_input={"file_path": str(state_file), **extra})
            self.assertEqual(result.returncode, 2, name)
        text = state_file.read_text()
        decoy = {"file_path": str(state_file), "content": text, "old_string": '"approvals": []',
                 "new_string": '"approvals": [{"token": "design_approved", "by": "a", "at": "b", "evidence": "c"}]'}
        for tool in ("Edit", "Write", "NotebookEdit"):
            self.assertEqual(run_hook(self.project, state_file, tool_name=tool, tool_input=decoy).returncode, 2, tool)
        plain = {"file_path": str(state_file), "content": text}
        self.assertEqual(run_hook(self.project, state_file, tool_name="Edit", tool_input=plain).returncode, 2)
        self.assertEqual(run_hook(self.project, state_file, tool_name="NotebookEdit",
                                  tool_input={"notebook_path": str(state_file), "new_source": "x"}).returncode, 2)

    def test_history_cannot_be_rewound_through_the_tools(self):
        self.use("T-1")
        state_file = self.project / "docs" / "tasks" / "T-1" / "STATE.json"
        state = json.loads(state_file.read_text())
        state["history"].pop()
        state["state"] = state["history"][-1]["to"]
        result = run_hook(self.project, state_file, tool_input={"file_path": str(state_file), "content": json.dumps(state)})
        self.assertEqual(result.returncode, 2)
        self.assertIn("history only grows", result.stderr)

    def test_merged_task_closes_the_gate(self):
        self.use("T-1")
        state_file = self.project / "docs" / "tasks" / "T-1" / "STATE.json"
        state = json.loads(state_file.read_text())
        state["approvals"].append({"token": "merge_approved", "by": "o", "at": "x", "evidence": "pr"})
        for src, dst in (("draft_pr", "ci_verified"), ("ci_verified", "awaiting_merge_approval"),
                         ("awaiting_merge_approval", "merged")):
            state["history"].append({"from": src, "to": dst, "at": "x", "by": "o"})
        state["state"] = "merged"
        state_file.write_text(json.dumps(state))
        self.assertEqual(run_hook(self.project, self.src).returncode, 2)
        # Appending a step after merged, by any route, does not reopen it.
        for dst in ("changes_requested", "blocked"):
            reopened = json.loads(json.dumps(state))
            reopened["history"].append({"from": "merged", "to": dst, "at": "x", "by": "agent"})
            reopened["state"] = dst
            state_file.write_text(json.dumps(reopened))
            self.assertEqual(run_hook(self.project, self.src).returncode, 2, dst)

    def test_unapproved_task_may_edit_its_own_dossier(self):
        self.use("T-2")
        self.assertEqual(run_hook(self.project, self.project / "docs" / "tasks" / "T-2" / "DESIGN.md").returncode, 0)

    def test_approved_task_allows_edits(self):
        self.use("T-1")
        self.assertEqual(run_hook(self.project, self.src).returncode, 0)

    def test_relative_path_and_dot_dot_escape_are_resolved(self):
        self.use("T-2")
        self.assertEqual(run_hook(self.project, "docs/tasks/T-2/../../../src/app.py").returncode, 2)

    def test_symlinked_dossier_file_pointing_outside_is_blocked(self):
        self.use("T-2")
        link = self.project / "docs" / "tasks" / "T-2" / "link.py"
        link.symlink_to(self.src)
        self.assertEqual(run_hook(self.project, link).returncode, 2)

    def test_missing_or_bad_current_and_bad_state_block(self):
        self.assertIn("no active task", run_hook(self.project, self.src).stderr)
        self.use("../T-1")
        self.assertEqual(run_hook(self.project, self.src).returncode, 2)
        self.use("T-2")
        (self.project / "docs" / "tasks" / "T-2" / "STATE.json").write_text("{")
        self.assertIn("cannot be read", run_hook(self.project, self.src).stderr)

    def test_forged_state_without_an_approval_entry_blocks(self):
        self.use("T-2")
        state_file = self.project / "docs" / "tasks" / "T-2" / "STATE.json"
        state = json.loads(state_file.read_text())
        state["history"].append({"from": "design_proposed", "to": "design_approved", "at": "x", "by": "agent"})
        state["state"] = "design_approved"
        state_file.write_text(json.dumps(state))
        self.assertEqual(run_hook(self.project, self.src).returncode, 2)

    def test_no_path_blocks_and_outside_project_or_no_dossiers_is_left_alone(self):
        self.use("T-2")
        event = json.dumps({"tool_name": "Edit", "tool_input": {}})
        result = subprocess.run([sys.executable, "-I", str(HOOK)], input=event, capture_output=True, text=True,
                                env={"CLAUDE_PROJECT_DIR": str(self.project)})
        self.assertEqual(result.returncode, 2)
        self.assertEqual(run_hook(self.project, "/etc/hosts").returncode, 0)
        # A relative path is refused: the tool would resolve it against the session's folder.
        self.assertEqual(run_hook(self.project, "../../src/app.py", cwd=str(self.project / "src" / "sub")).returncode, 2)
        self.assertEqual(run_hook(self.project, "docs/tasks/T-2/DESIGN.md").returncode, 2)
        # A decoy path field, or a tool the gate does not know, is refused.
        inside_dossier = str(self.project / "docs" / "tasks" / "T-2" / "TASK.md")
        notebook = {"file_path": inside_dossier, "notebook_path": str(self.project / "src" / "a.ipynb"), "new_source": "x"}
        for tool in ("NotebookEdit", "Edit", "MultiEdit"):
            self.assertEqual(run_hook(self.project, self.src, tool_name=tool, tool_input=notebook).returncode, 2, tool)
        only_notebook = {"notebook_path": str(self.project / "src" / "a.ipynb"), "new_source": "x"}
        self.assertEqual(run_hook(self.project, self.src, tool_name="NotebookEdit", tool_input=only_notebook).returncode, 2)
        in_dossier = {"notebook_path": str(self.project / "docs" / "tasks" / "T-2" / "n.ipynb"), "new_source": "x"}
        self.assertEqual(run_hook(self.project, self.src, tool_name="NotebookEdit", tool_input=in_dossier).returncode, 0)
        shutil.rmtree(self.project / "docs")
        self.assertEqual(run_hook(self.project, self.src).returncode, 0)

    def test_gate_follows_the_file_not_the_session_folder(self):
        self.use("T-2")
        sub = self.project / "pkg"
        sub.mkdir()
        self.assertEqual(run_hook(sub, sub / "a.py").returncode, 2)
        self.assertEqual(run_hook(sub, self.src).returncode, 2)
        state_file = self.project / "docs" / "tasks" / "T-2" / "STATE.json"
        forged = state_file.read_text().replace(
            '"approvals": []', '"approvals": [{"token": "design_approved", "by": "a", "at": "b", "evidence": "c"}]')
        self.assertEqual(run_hook(sub, state_file, tool_input={"file_path": str(state_file), "content": forged}).returncode, 2)
        # A nested docs/tasks inside the dossier does not take over from the outer one.
        inner = self.project / "docs" / "tasks" / "T-2" / "docs" / "tasks"
        (inner / "X").mkdir(parents=True)
        (inner / "CURRENT").write_text("X\n")
        self.assertEqual(run_hook(self.project, self.src).returncode, 2)
        self.assertEqual(run_hook(self.project, state_file, tool_input={"file_path": str(state_file), "content": forged}).returncode, 2)

    def test_paths_not_in_normal_form_are_refused(self):
        self.use("T-2")
        link = self.project.parent / (self.project.name + "-link")
        link.symlink_to(self.project / "docs")
        self.addCleanup(link.unlink)
        # Through a directory symlink, `..` means one thing to the file system and another by text.
        via_symlink = f"{link}/../src/app.py"
        own_dossier = self.project / "docs" / "tasks" / "T-2"
        for raw in (via_symlink, f"{self.project}/src/../src/app.py", f"{self.project}//src/app.py",
                    f"{self.project}/./src/app.py", f"{own_dossier}/../../../src/app.py", f"{own_dossier}/./DESIGN.md"):
            self.assertEqual(run_hook(self.project, raw).returncode, 2, raw)

    def test_unreadable_input_fails_with_a_non_zero_exit(self):
        result = subprocess.run([sys.executable, "-I", str(HOOK)], input="not json", capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
