"""Stop gate: a Claude Code Stop hook that runs the fast checks before the agent finishes a turn.

Usage: python3 -I hooks/stop_gate.py   (reads the hook's JSON on stdin)

When the project has adopted the kit (it has `docs/tasks`) and holds uncommitted Python files, this runs
`ruff check` and `ruff format --check` on those files and, if either fails, exits 2 so the agent sees
the output and keeps working. It asks once per stop: when Claude is already continuing because of a stop
hook it lets the stop through, so it cannot loop. Ruff comes from the kit checkout named in `AEK_KIT`, else
from the plugin's own environment, else from `PATH` (then it may not be the pinned version, and the
message says so). With no ruff it does nothing. This is fast feedback (L2), not a gate: the full gates
are `verify.py --profile python`, and CI runs them again.
"""
import json
import os
import pathlib
import shutil
import subprocess
import sys


def find_ruff():
    """(program, pinned) or (None, False)."""
    roots = [os.environ.get("AEK_KIT"), os.environ.get("CLAUDE_PLUGIN_ROOT"), str(pathlib.Path(__file__).resolve().parent.parent)]
    for root in filter(None, roots):
        program = pathlib.Path(root) / ".venv" / "bin" / "ruff"
        if program.is_file():
            return str(program), True
    return shutil.which("ruff"), False


def changed_python(project):
    listed = subprocess.run(["git", "-c", "core.hooksPath=/dev/null", "-C", str(project), "status", "--porcelain", "-z",
                             "--untracked-files=all", "--", "*.py", "*.pyi"], capture_output=True, text=True, timeout=20)
    if listed.returncode != 0:
        return []
    # Each entry is "XY name"; a rename is followed by its old name, which no longer exists and drops out.
    names = [entry[3:] for entry in listed.stdout.split("\0") if len(entry) > 3]
    return sorted(f"./{name}" for name in names if (project / name).is_file())


def decide(event):
    """None to let the agent stop, or the message that sends it back to work."""
    if not isinstance(event, dict) or event.get("stop_hook_active"):
        return None
    project = pathlib.Path(os.environ.get("CLAUDE_PROJECT_DIR") or event.get("cwd") or ".").resolve()
    if not (project / "docs" / "tasks").is_dir():
        return None
    files = changed_python(project)
    ruff, pinned = find_ruff()
    if not files or not ruff:
        return None
    failures = []
    for label, args in (("lint", ["check"]), ("format", ["format", "--check"])):
        result = subprocess.run([ruff, *args, "--no-cache", *files], cwd=project, capture_output=True, text=True, timeout=60)
        if result.returncode != 0:
            lines = [line for line in (result.stdout + result.stderr).splitlines() if line.strip()]
            failures.append(f"{label} fails on the files you changed:\n" + "\n".join(f"    | {line[:300]}" for line in lines[-25:]))
    if not failures:
        return None
    note = "" if pinned else "\n(This ruff is the one on PATH, which may not be the kit's pinned version.)"
    return ("\n".join(failures) + "\nFix these, then run the full gates (verify.py --profile python) before you finish." + note)


def main():
    try:
        reason = decide(json.load(sys.stdin))
    except Exception:  # feedback only: a broken check never traps the agent in a turn
        return
    if reason:
        print(reason, file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
