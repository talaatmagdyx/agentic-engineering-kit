"""Stop gate: a Claude Code Stop hook that runs the fast checks before the agent finishes a turn.

Usage: python3 -I hooks/stop_gate.py   (reads the hook's JSON on stdin)

When the project has adopted the kit (it has `docs/tasks`, and its `aek.yaml`, if any, names the python
profile) and the active task's design is approved, this runs `ruff check` and `ruff format --check` on the
repository's uncommitted Python files under the project and, if either fails, exits 2 so the agent sees
the output and keeps working. Those files may include a person's own work in progress: the message says
so. It asks once per stop: when Claude is already continuing because of a stop hook it lets the stop
through, so it cannot loop. Ruff comes only from the kit checkout named in `AEK_KIT`, or from the plugin's
own environment; with neither it does nothing, and never takes a ruff from PATH, which the agent could
have written. Git runs with no hooks and no fsmonitor. This is fast feedback (L2), not a gate: the full
gates are `verify.py --profile python`, and CI runs them again.
"""
import importlib.util
import json
import os
import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
NO_HOOKS = ["-c", "core.hooksPath=/dev/null", "-c", "core.fsmonitor=false"]


def find_ruff():
    for root in filter(None, (os.environ.get("AEK_KIT"), os.environ.get("CLAUDE_PLUGIN_ROOT"), str(HERE.parent))):
        program = pathlib.Path(root) / ".venv" / "bin" / "ruff"
        if program.is_file():
            return str(program)
    return None


def git(top, *args):
    result = subprocess.run(["git", *NO_HOOKS, "-C", str(top), *args], capture_output=True, text=True, timeout=10)
    return result.stdout if result.returncode == 0 else None


def changed_python(top, project):
    """Uncommitted and new `.py`/`.pyi` files under `project`, as paths from the repository root `top`."""
    tracked = git(top, "diff", "--name-only", "-z", "--no-renames", "HEAD", "--", "*.py", "*.pyi") or ""
    new = git(top, "ls-files", "-z", "--others", "--exclude-standard", "--", "*.py", "*.pyi") or ""
    names = {n for n in (tracked + "\0" + new).split("\0") if n}
    under = [n for n in names if (top / n).resolve().is_relative_to(project) and (top / n).is_file()]
    return sorted(f"./{n}" for n in under)


def design_gate():
    spec = importlib.util.spec_from_file_location("design_gate", HERE / "design_gate.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def approved(tasks):
    """Whether the active task may change code: before that, the design gate forbids the edits a lint
    message would ask for."""
    gate = design_gate()
    task_id = gate.active_task(tasks)
    if not gate.TASK_ID.match(task_id or ""):
        return False
    try:
        return gate.design_approved(json.loads((tasks / task_id / "STATE.json").read_text()), task_id)
    except (OSError, ValueError, RecursionError):
        return False


def decide(event):
    """None to let the agent stop, or the message that sends it back to work."""
    if not isinstance(event, dict) or event.get("stop_hook_active"):
        return None
    project = pathlib.Path(os.environ.get("CLAUDE_PROJECT_DIR") or event.get("cwd") or ".").resolve()
    tasks = project / "docs" / "tasks"
    manifest = project / "aek.yaml"
    if not tasks.is_dir() or (manifest.is_file() and not re.search(r"^profile:\s*python\s*$", manifest.read_text(errors="replace"), re.M)):
        return None
    ruff = find_ruff()
    top = (git(project, "rev-parse", "--show-toplevel") or "").strip()
    if not ruff or not top or not approved(tasks):
        return None
    top = pathlib.Path(top).resolve()
    files = changed_python(top, project)
    if not files:
        return None
    failures = []
    for label, args in (("lint", ["check"]), ("format", ["format", "--check"])):
        result = subprocess.run([ruff, *args, "--no-cache", *files], cwd=top, capture_output=True, text=True, timeout=30)
        if result.returncode != 0:
            lines = [line for line in (result.stdout + result.stderr).splitlines() if line.strip()]
            failures.append(f"{label} fails on uncommitted Python files:\n" + "\n".join(f"    | {line[:300]}" for line in lines[-25:]))
    if not failures:
        return None
    return ("\n".join(failures) + "\nFix the files this task changed; if a file is someone else's work in progress, "
            "say so instead of editing it. Then run the full gates (verify.py --profile python) before you finish.")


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
