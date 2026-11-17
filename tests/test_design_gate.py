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
    event = {"tool_name": "Edit", "tool_input": {"file_path": str(path)}, "cwd": str(project), **extra}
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
        self.assertIn("T-2 has no design_approved record", result.stderr)
        for other in (self.project / "docs" / "tasks" / "T-1" / "x.md", self.project / "docs" / "tasks" / "CURRENT"):
            self.assertEqual(run_hook(self.project, other).returncode, 2, other)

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
        shutil.rmtree(self.project / "docs")
        self.assertEqual(run_hook(self.project, self.src).returncode, 0)

    def test_unreadable_input_fails_with_a_non_zero_exit(self):
        result = subprocess.run([sys.executable, "-I", str(HOOK)], input="not json", capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
