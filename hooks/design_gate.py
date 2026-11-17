"""Design gate: a Claude Code PreToolUse hook for Edit, Write and NotebookEdit (ADR-012, FR-04).

Usage: python3 -I hooks/design_gate.py   (reads the hook's JSON on stdin)

Active only in a project that has `docs/tasks`. The active task is named in `docs/tasks/CURRENT`.
Before that task's `STATE.json` records `design_approved`, an edit is allowed only inside the
task's own dossier; any other edit inside the project is denied with exit code 2, and the gate
closes again once the task is merged. No call through these tools may change the approval entries
of any `STATE.json`. This is L2: `disableAllHooks`, a local settings file, `--bare` or a shell write
gets past it.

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
# A state that always returns to a fixed main-line state; a pause returns to the one it was entered from.
RESUME = {"changes_requested": "implementing"}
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
    if src in RESUME:
        return dst == RESUME[src]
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
        elif current is not None and not allowed(current, dst, main_state):
            out.append(f"history {n}: {current} -> {dst} is not an allowed transition")
        elif dst in NEEDS and NEEDS[dst] not in tokens:
            out.append(f"history {n}: entering {dst} needs a {NEEDS[dst]} approval entry")
        current = dst
        main_state = dst if dst in MAIN else RESUME.get(dst, main_state)
    if state.get("state") != current:
        out.append(f"state is {state.get('state')!r}, but the history ends in {current!r}")
    return out


OPEN = MAIN[MAIN.index("design_approved"):MAIN.index("merged")]


def design_approved(state, task_id):
    """True when the task may change files outside its dossier: from design_approved until merged,
    including a pause or changes_requested in that span."""
    if problems(state, task_id) or state["state"] == "cancelled":
        return False
    main_state = None
    for step in state["history"]:
        main_state = step["to"] if step["to"] in MAIN else RESUME.get(step["to"], main_state)
    # problems() already refused any step into design_approved without its approval entry.
    return main_state in OPEN


def inside(path, base):
    """Whether path is base or under it, judged by file identity, so a path spelled with other letter
    case or Unicode form on a case-insensitive file system is still recognised."""
    for p in (path, *path.parents):
        try:
            if os.path.samefile(p, base):
                return True
        except OSError:
            continue
    return False


def approvals_in(text):
    try:
        data = json.loads(text)
    except (TypeError, ValueError):
        return None
    return data.get("approvals") if isinstance(data, dict) else None


def changes_approvals(tool_input, target):
    """Whether this Edit or Write would change the approval entries of a STATE.json."""
    try:
        old = target.read_text()
    except (OSError, ValueError):
        old = ""
    if isinstance(tool_input.get("content"), str):
        new = tool_input["content"]
    else:
        a, b = tool_input.get("old_string"), tool_input.get("new_string")
        if not isinstance(a, str) or not isinstance(b, str):
            return False
        new = old.replace(a, b) if tool_input.get("replace_all") else old.replace(a, b, 1)
    after = approvals_in(new)
    return after is not None and after != (approvals_in(old) or [])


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
    if not inside(target, root):
        return None  # outside the project: the settings template's rules apply
    if target.name.casefold() == "state.json" and inside(target, tasks) and changes_approvals(tool_input, target):
        return "approval entries in STATE.json are written by a human, not through this tool (ADR-012)"
    current = tasks / "CURRENT"
    task_id = current.read_text().strip() if current.is_file() else ""
    if not TASK_ID.match(task_id):
        return "no active task: docs/tasks/CURRENT must name the task (ADR-012)"
    dossier = (tasks / task_id).resolve()
    if inside(target, dossier):
        return None
    try:
        state = json.loads((dossier / "STATE.json").read_text())
    except (OSError, json.JSONDecodeError) as error:
        return f"{task_id}: STATE.json cannot be read ({error.__class__.__name__})"
    if design_approved(state, task_id):
        return None
    return (f"{task_id} is not between design_approved and merged, so only docs/tasks/{task_id}/ may "
            "change (design gate, L2, ADR-012). A human records the approval in STATE.json.")


def main():
    event = json.load(sys.stdin)
    root = pathlib.Path(os.environ.get("CLAUDE_PROJECT_DIR") or event.get("cwd") or ".").resolve()
    reason = decide(event, root)
    if reason:
        print(reason, file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
