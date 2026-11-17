"""Design gate: a Claude Code PreToolUse hook for Edit, Write and NotebookEdit (ADR-012, FR-04).

Usage: python3 -I hooks/design_gate.py   (reads the hook's JSON on stdin)

Active only in a project that has `docs/tasks`. The active task is named in `docs/tasks/CURRENT`.
Before that task's `STATE.json` records `design_approved`, an edit is allowed only inside the
task's own dossier; any other edit inside the project is denied with exit code 2. This is L2:
`disableAllHooks`, a local settings file, `--bare` or a shell write gets past it.

The state rules here are also used by `scripts/verify.py` to check every dossier.
"""
import json
import os
import pathlib
import re
import sys

MAIN = ["draft", "researched", "design_proposed", "design_approved", "tests_defined", "implementing",
        "locally_verified", "simplified", "independently_reviewed", "awaiting_push_approval", "draft_pr",
        "ci_verified", "awaiting_merge_approval", "merged", "released"]
PAUSES = {"blocked", "escalated"}
STATES = set(MAIN) | PAUSES | {"changes_requested", "cancelled"}
TERMINAL = {"released", "cancelled"}
TOKENS = {"design_approved", "risk_accepted", "push_approved", "merge_approved", "release_approved"}
# Entering these states needs the named approval entry first.
NEEDS = {"design_approved": "design_approved", "draft_pr": "push_approved", "merged": "merge_approved",
         "released": "release_approved"}
TASK_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


def allowed(src, dst, resume_to):
    """Whether src -> dst is a transition of the docs/05 state machine. resume_to is the main-line
    state a pause was entered from."""
    if src in TERMINAL:
        return False
    if dst in PAUSES or dst == "cancelled":
        return src not in PAUSES or dst == "cancelled"
    if src in PAUSES:
        return dst == resume_to
    if dst == "changes_requested":
        return src in MAIN and MAIN.index(src) > MAIN.index("implementing")
    if src == "changes_requested":
        return dst == "implementing"
    return src in MAIN and dst in MAIN and MAIN.index(dst) == MAIN.index(src) + 1


def problems(state, task_id):
    """Every way `state` (a parsed STATE.json) breaks the contract; empty when it is valid."""
    if not isinstance(state, dict):
        return ["STATE.json is not an object"]
    out = []
    if state.get("task") != task_id:
        out.append(f"task is {state.get('task')!r}, not the folder name {task_id!r}")
    approvals, history = state.get("approvals"), state.get("history")
    if not isinstance(approvals, list) or not isinstance(history, list) or not history:
        return out + ["approvals must be a list and history a non-empty list"]
    tokens = set()
    for n, a in enumerate(approvals):
        if not isinstance(a, dict) or a.get("token") not in TOKENS or not all(
                isinstance(a.get(k), str) and a[k].strip() for k in ("by", "at", "evidence")):
            out.append(f"approval {n} needs a known token and non-empty by, at and evidence")
        else:
            tokens.add(a["token"])
    current, main_state = None, None
    for n, step in enumerate(history):
        if not isinstance(step, dict) or not all(isinstance(step.get(k), str) for k in ("to", "at", "by")):
            out.append(f"history {n} needs to, at and by")
            return out
        src, dst = step.get("from"), step["to"]
        if src != current:
            out.append(f"history {n} starts from {src!r}, but the task was {current!r}")
        elif current is None and dst != "draft":
            out.append(f"history {n}: a task starts in draft, not {dst!r}")
        elif current is not None and (dst not in STATES or not allowed(current, dst, main_state)):
            out.append(f"history {n}: {current} -> {dst} is not an allowed transition")
        elif dst in NEEDS and NEEDS[dst] not in tokens:
            out.append(f"history {n}: entering {dst} needs a {NEEDS[dst]} approval entry")
        current = dst
        if dst in MAIN:
            main_state = dst
        elif dst == "changes_requested":
            main_state = "implementing"
    if state.get("state") != current:
        out.append(f"state is {state.get('state')!r}, but the history ends in {current!r}")
    return out


def design_approved(state, task_id):
    """True when the task may change files outside its dossier."""
    if problems(state, task_id) or state["state"] == "cancelled":
        return False
    reached = {step["to"] for step in state["history"]}
    return "design_approved" in reached and any(a["token"] == "design_approved" for a in state["approvals"])


def decide(event, root):
    """Return None to allow the call, or the reason to deny it."""
    tasks = root / "docs" / "tasks"
    if not tasks.is_dir():
        return None  # ponytail: no dossiers, no gate; adopting the workflow means adding docs/tasks
    tool_input = event.get("tool_input") or {}
    raw = tool_input.get("file_path") or tool_input.get("notebook_path")
    if not isinstance(raw, str) or not raw:
        return "the design gate could not find the file this call changes"
    target = (root / raw).resolve()
    if not target.is_relative_to(root):
        return None  # outside the project: the settings template's rules apply
    current = tasks / "CURRENT"
    task_id = current.read_text().strip() if current.is_file() else ""
    if not TASK_ID.match(task_id):
        return "no active task: docs/tasks/CURRENT must name the task (ADR-012)"
    dossier = (tasks / task_id).resolve()
    if target.is_relative_to(dossier):
        return None
    try:
        state = json.loads((dossier / "STATE.json").read_text())
    except (OSError, json.JSONDecodeError) as error:
        return f"{task_id}: STATE.json cannot be read ({error.__class__.__name__})"
    if design_approved(state, task_id):
        return None
    return (f"{task_id} has no design_approved record, so only docs/tasks/{task_id}/ may change "
            "(design gate, L2, ADR-012). A human records the approval in STATE.json.")


def main():
    event = json.load(sys.stdin)
    root = pathlib.Path(os.environ.get("CLAUDE_PROJECT_DIR") or event.get("cwd") or ".").resolve()
    reason = decide(event, root)
    if reason:
        print(reason, file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
