"""Design gate: a Claude Code PreToolUse hook for Edit, Write, NotebookEdit and MCP tools that look like
file writers (ADR-012, FR-04).

Usage: python3 -I hooks/design_gate.py   (reads the hook's JSON on stdin)

Active for any file that has a `docs/tasks` folder in a folder above it, wherever the session was
started. The active task is the task folder the current git branch is named after (for example branch
`T-12-add-login` for `docs/tasks/T-12`), so engineers on separate branches never share a pointer; with no
such branch it is the task named in `docs/tasks/CURRENT`. A new task's `TASK.md` and draft `STATE.json`
may always be created.
Before that task's `STATE.json` records `design_approved`, an edit is allowed only inside the
task's own dossier; any other edit inside the project is denied with exit code 2, and the gate
closes again once the task is merged. Through these tools a `STATE.json` keeps its approval
entries unchanged and its history only grows. An MCP tool is judged by its name and its path-like
arguments, which is a guess: one that writes under another name or takes its path another way is not
seen. This is L2: `disableAllHooks`, a local settings file, `--bare` or a shell write
gets past it.

The state rules here are also used by `scripts/verify.py` to check every dossier.
"""
import json
import os
import pathlib
import re
import subprocess
import sys
import urllib.parse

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


def task_from_branch(branch, names):
    """The task a branch is named after: the longest task-folder name that stands in the branch name as a
    whole word (`T-12` in `feature/T-12-add-login`, not in `T-123`), or None."""
    hits = [n for n in names if TASK_ID.match(n)
            and re.search(rf"(?<![A-Za-z0-9]){re.escape(n)}(?![A-Za-z0-9])", branch or "")]
    return max(hits, key=lambda name: (len(name), name)) if hits else None  # one answer whatever the listing order


def active_task(tasks):
    """The active task's ID for the checkout that holds `tasks` (docs/tasks), or "" when there is none."""
    try:
        result = subprocess.run(["git", "-C", str(tasks), "symbolic-ref", "--short", "-q", "HEAD"],
                                capture_output=True, text=True, timeout=10)
        branch = result.stdout.strip() if result.returncode == 0 else ""
        names = [entry.name for entry in tasks.iterdir() if entry.is_dir()]
    except (OSError, subprocess.SubprocessError):
        branch, names = "", []
    current = tasks / "CURRENT"
    try:
        named = current.read_text().strip() if current.is_file() else ""
    except (OSError, ValueError):
        named = ""
    return task_from_branch(branch, names) or named


def opens_task(target, tasks):
    """Whether target is the TASK.md or STATE.json of a task folder that has no STATE.json yet: how a task
    is opened. A new STATE.json has already been checked to carry no approval entry."""
    try:
        return (target.name in ("TASK.md", "STATE.json") and bool(TASK_ID.match(target.parent.name))
                and os.path.samefile(target.parent.parent, tasks) and not (target.parent / "STATE.json").exists()
                and not target.exists())  # creating, never replacing: a TASK.md someone wrote stays theirs
    except OSError:
        return False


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
        return src in MAIN and MAIN.index("implementing") < MAIN.index(src) < MAIN.index("merged")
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
        if not isinstance(a, dict) or not isinstance(a.get("token"), str) or a["token"] not in TOKENS or not all(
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
    if any(step["to"] == "merged" for step in state["history"]):
        return False  # once merged, no later step reopens the gate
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


def parsed_record(text):
    """(approvals, history) from STATE.json text, or None when it is not a readable record."""
    try:
        data = json.loads(text)
    except (TypeError, ValueError, RecursionError):
        return None
    if not isinstance(data, dict) or not isinstance(data.get("approvals"), list) \
            or not isinstance(data.get("history"), list):
        return None
    return data["approvals"], data["history"]


# The input field that names the file each gated tool changes; a call carrying both is refused.
PATH_FIELD = {"Edit": "file_path", "Write": "file_path", "NotebookEdit": "notebook_path"}
PATH_FIELDS = set(PATH_FIELD.values())
WRITE_FIELDS = {"file_path", "content"}
EDIT_FIELDS = {"file_path", "old_string", "new_string", "replace_all"}


def state_edit_problem(tool_name, tool_input, target):
    """Why an Edit or Write of a STATE.json is refused, or None. Through these tools the approval
    entries never change and the history only grows; anything the hook cannot simulate exactly is
    refused."""
    new_file = not target.exists()
    try:
        old = "" if new_file else target.read_text()
    except (OSError, ValueError):
        return "STATE.json cannot be read, so a human repairs it"
    a, b = tool_input.get("old_string"), tool_input.get("new_string")
    if tool_name == "Write" and set(tool_input) <= WRITE_FIELDS and isinstance(tool_input.get("content"), str):
        new = tool_input["content"]
    elif tool_name == "Edit" and set(tool_input) <= EDIT_FIELDS and isinstance(a, str) and isinstance(b, str) and a:
        count = old.count(a)
        if count == 0 or (count > 1 and not tool_input.get("replace_all")):
            return "old_string must match STATE.json exactly, once unless replace_all is set"
        if "$" in b:
            return "new_string for STATE.json must not contain `$`, which a replace could expand"
        new = old.replace(a, b)
    else:
        return "a STATE.json change must be a plain Write (content) or Edit (old_string, new_string)"
    after, before = parsed_record(new), ([], []) if new_file else parsed_record(old)
    if after is None:
        return "the new STATE.json must be valid JSON with approvals and history lists"
    if before is None:
        return "STATE.json is not a readable record, so a human repairs it"
    if after[0] != before[0]:
        return "approval entries in STATE.json are written by a human, not through this tool (ADR-012)"
    if after[1][:len(before[1])] != before[1]:
        return "STATE.json history only grows: earlier steps cannot be changed or removed"
    return None


# An MCP tool is gated when the part of its name after the server reads like a write, for each argument
# that reads like a path. ponytail: a name-and-key guess; an allowlist of MCP servers is the real control.
MCP_WRITES = re.compile(r"write|edit|creat|replac|patch|append|insert|delet|remov|renam|move|updat|save", re.I)
# Keys that always name a file, compared without case, `_` or `-`; and keys that name one only when the
# value looks like a path (`to` is also a chat channel, `target` a database table).
MCP_PATH_KEYS = {"path", "paths", "filepath", "filepaths", "file", "files", "filename", "notebookpath",
                 "relativepath", "uri", "newpath", "oldpath", "destination", "dest"}
MCP_MAYBE_KEYS = {"to", "from", "source", "target", "src", "dst"}


def looks_like_path(text):
    return text.startswith(("/", "./", "../", "~", "file:")) or "/" in text


def mcp_paths(value, key=None, depth=0):
    """Every string under a path-like key, in lists and nested objects too."""
    if depth > 8:
        return
    if isinstance(value, dict):
        for k, v in value.items():
            yield from mcp_paths(v, re.sub(r"[-_]", "", str(k)).lower(), depth + 1)
    elif isinstance(value, list):
        for item in value:
            yield from mcp_paths(item, key, depth + 1)
    elif isinstance(value, str) and value and (key in MCP_PATH_KEYS or key in MCP_MAYBE_KEYS and looks_like_path(value)):
        yield value


def decide_mcp(event):
    tool_input, name = event.get("tool_input") or {}, str(event.get("tool_name"))
    if not isinstance(tool_input, dict) or not MCP_WRITES.search(name.split("__", 2)[-1]):
        return None
    for raw in mcp_paths(tool_input):
        if raw.startswith("file:"):
            raw = urllib.parse.unquote(urllib.parse.urlparse(raw).path)
        target = pathlib.Path(os.path.join(str(event.get("cwd") or "/"), os.path.expanduser(raw))).resolve()
        for root in target.parents:
            if (root / "docs" / "tasks").is_dir():
                reason = gate(name, tool_input, target, root)
                if reason:
                    return reason
    return None


def decide(event):
    """Return None to allow the call, or the reason to deny it."""
    if str(event.get("tool_name")).startswith("mcp__"):
        return decide_mcp(event)
    tool_input = event.get("tool_input") or {}
    key = PATH_FIELD.get(event.get("tool_name"))
    raw = tool_input.get(key) if key else None
    if not isinstance(raw, str) or not raw or len(PATH_FIELDS & set(tool_input)) != 1:
        return "the design gate could not tell which file this call changes"
    if not os.path.isabs(raw) or os.path.normpath(raw) != raw:
        # The tool would resolve a relative path against the session's folder, which the hook cannot
        # know, and may tidy `..` by text where the file system follows a symlink first.
        return "the design gate needs an absolute file path with no `.`, `..` or doubled slashes"
    target = pathlib.Path(raw).resolve()
    # Every folder above the file that holds docs/tasks gates it, wherever the session was started.
    # ponytail: no docs/tasks above the file, no gate; adopting the workflow means adding docs/tasks.
    for root in target.parents:
        if (root / "docs" / "tasks").is_dir():
            reason = gate(event.get("tool_name"), tool_input, target, root)
            if reason:
                return reason
    return None


def gate(tool_name, tool_input, target, root):
    """The decision for one project root that holds docs/tasks and contains target."""
    tasks = root / "docs" / "tasks"
    if target.name.casefold() == "state.json" and inside(target, tasks):
        problem = state_edit_problem(tool_name, tool_input, target)
        if problem:
            return problem
    if opens_task(target, tasks):
        return None
    task_id = active_task(tasks)
    if not TASK_ID.match(task_id):
        return ("no active task: name the branch after its task folder (for example T-12-add-login for "
                "docs/tasks/T-12) or write the ID in docs/tasks/CURRENT. A new task starts with "
                "docs/tasks/<ID>/TASK.md and STATE.json (ADR-012)")
    dossier = (tasks / task_id).resolve()
    if inside(target, dossier):
        return None
    try:
        state = json.loads((dossier / "STATE.json").read_text())
    except (OSError, ValueError, RecursionError) as error:
        return (f"{task_id}: docs/tasks/{task_id}/STATE.json cannot be read ({error.__class__.__name__}); "
                "create it from the kit's templates/task/STATE.json")
    if design_approved(state, task_id):
        return None
    return (f"{task_id} is not between design_approved and merged, so only docs/tasks/{task_id}/ may "
            "change (design gate, L2, ADR-012). A human records the approval in STATE.json.")


def main():
    try:
        reason = decide(json.load(sys.stdin))
    except Exception as error:  # a crash must deny, whatever the Claude Code version does with exit 1
        reason = f"the design gate failed ({error.__class__.__name__}), so the edit is refused"
    if reason:
        print(reason, file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
