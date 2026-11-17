"""Simplifier scope check and parity gate (ADR-010; B08-2, B08-3).

Used through `scripts/verify.py --simplifier-parity TASK_BASE --target DIR --evidence FILE`.

The task's implementation is committed at HEAD, and TASK_BASE is the commit it started from, an
ancestor of HEAD. The simplification is the uncommitted change to tracked files inside the target,
staged or not. The run:

1. refuses to judge (`blocked`) when TASK_BASE is not a proper ancestor of HEAD, when tracked files
   outside the target are changed, or when there is no simplification;
2. checks scope: the simplification may only modify files the task changed, never a test file, and
   may not add, delete, rename or change the type of a file; an untracked file in the target is refused;
3. runs the Python profile on HEAD and on HEAD with the simplification's diff applied, each in a clean
   temporary worktree, so ignored or untracked files in the developer's tree play no part;
4. passes only when the scope is clean and both runs pass every gate. Otherwise, if HEAD passed, the
   simplification is reverted: it is first saved as a stash, then every tracked path it changed is
   restored to HEAD. Nothing is ever deleted; an untracked file it added is left and named.

Every git command runs with hooks and fsmonitor off, so repository configuration cannot run code.
"""
import hashlib
import json
import pathlib
import re
import shutil
import subprocess
import tempfile

import jsonschema

import python_profile as profile

# A path is a test file when it sits under a tests/, test/ or testing/ folder or is named like one.
TEST_FILE = re.compile(r"(^|/)(tests?/|testing/|tests?\.py$|test_[^/]*\.py$|[^/]*_tests?\.py$|conftest\.py$)")
SAFE = ["-c", "core.hooksPath=/dev/null", "-c", "core.fsmonitor=false", "--literal-pathspecs"]


def git(repo, *args, check=True):
    return subprocess.run(["git", *SAFE, "-C", str(repo), *args], capture_output=True, text=True, check=check,
                          errors="surrogateescape").stdout


def git_bytes(repo, *args):
    return subprocess.run(["git", *SAFE, "-C", str(repo), *args], capture_output=True, check=True).stdout


def names(text):
    return [name for name in text.split("\0") if name]


def changes(repo, *pathspec):
    """(status letter, path) for every tracked change against HEAD, staged or not, renames split in two."""
    fields = names(git(repo, "diff", "--no-renames", "--name-status", "-z", "HEAD", "--", *pathspec))
    return list(zip(fields[0::2], fields[1::2]))


def scope_problems(changed_by_task, tracked, untracked):
    problems = [f"{path}: adds a file" for path in untracked]
    for status, path in tracked:
        if status != "M":
            problems.append(f"{path}: {'adds' if status == 'A' else 'deletes' if status == 'D' else 'changes the type of'} a file")
        elif path not in changed_by_task:
            problems.append(f"{path}: not changed by the task")
        if TEST_FILE.search(path):
            problems.append(f"{path}: a test file")
    return problems


def profile_records(target, tools_project, label):
    with tempfile.TemporaryDirectory() as tmp:
        evidence = pathlib.Path(tmp) / "evidence.json"
        profile.run(target, evidence, tools_project)
        records = json.loads(evidence.read_text())["records"]
    for record in records:
        record["notes"] = "; ".join(filter(None, [label, record["notes"]]))
    return records


def revert(repo, tracked):
    """Save the simplification as a stash, then restore every tracked path it changed to HEAD. A path
    that is not in HEAD is only unstaged, never deleted. Returns the stash commit."""
    saved = git(repo, "stash", "create", "aek simplifier parity: reverted simplification").strip()
    if saved:
        git(repo, "stash", "store", "-m", "aek simplifier parity: reverted simplification", saved)
    in_head = [p for _, p in tracked if subprocess.run(["git", *SAFE, "-C", str(repo), "cat-file", "-e", f"HEAD:{p}"],
                                                       capture_output=True).returncode == 0]
    if in_head:
        git(repo, "restore", "--source=HEAD", "--staged", "--worktree", "--", *in_head)
    new = [p for _, p in tracked if p not in in_head]
    if new:
        git(repo, "restore", "--staged", "--", *new)
    return saved


def record(shared, tool, command, status, summary, started):
    ran = status in ("pass", "fail")
    return {**shared, "tool": tool, "command": command, "exit_code": (0 if status == "pass" else 1) if ran else None,
            "started_at": started.isoformat(timespec="milliseconds"),
            "completed_at": profile.now().isoformat(timespec="milliseconds"),
            "artifact_sha256": hashlib.sha256(summary.encode()).hexdigest() if ran else None,
            "status": status, "notes": summary}


def run(target, task_base, evidence_file, tools_project=profile.KIT):
    target, tools_project = target.resolve(), tools_project.resolve()
    repo = pathlib.Path(git(target, "rev-parse", "--show-toplevel").strip())
    inner = target.relative_to(repo)
    scope_spec = str(inner) if str(inner) != "." else "."
    shared = profile.context(target, None)
    host = shutil.which("claude")
    version = subprocess.run([host, "--version"], capture_output=True, text=True).stdout.strip() if host else "absent"
    started = profile.now()

    head = git(repo, "rev-parse", "HEAD").strip()
    base = git(repo, "rev-parse", "--verify", "--end-of-options", f"{task_base}^{{commit}}", check=False).strip()
    is_ancestor = bool(base) and base != head and subprocess.run(
        ["git", *SAFE, "-C", str(repo), "merge-base", "--is-ancestor", base, head]).returncode == 0
    tracked = changes(repo, scope_spec)
    inside = {path for _, path in tracked}
    outside = sorted({path for _, path in changes(repo)} - inside)
    skip = {str(evidence_file.resolve().relative_to(repo))} if evidence_file.resolve().is_relative_to(repo) else set()
    untracked = [p for p in names(git(repo, "ls-files", "--others", "--exclude-standard", "-z", "--", scope_spec))
                 if p not in skip]

    blocked = ("the task base is not a commit before HEAD" if not is_ancestor else
               f"tracked files outside the target are changed: {', '.join(outside)}" if outside else
               "there is no simplification to check" if not tracked and not untracked else "")
    if blocked:
        note = f"{blocked}; agent host: Claude Code {version}"
        evidence = {"schema_version": 1, "records": [record(shared, "simplifier-parity", "simplifier parity",
                                                            "blocked", note, started)]}
        jsonschema.validate(evidence, json.loads(profile.SCHEMA.read_text()))
        evidence_file.write_text(json.dumps(evidence, indent=2) + "\n")
        print(f"BLOCKED simplifier parity: {note}")
        return 1

    changed_by_task = set(names(git(repo, "diff", "--name-only", "-z", base, head)))
    problems = scope_problems(changed_by_task, tracked, untracked)
    scope = record(shared, "simplifier-scope", f"simplifier scope against {base[:12]}", "fail" if problems else "pass",
                   "; ".join(problems) or f"{len(tracked)} files, all changed by the task and none a test", started)

    patch = git_bytes(repo, "diff", "--binary", "HEAD", "--", scope_spec)
    with tempfile.TemporaryDirectory() as tmp:
        trees = {label: pathlib.Path(tmp) / label for label in ("head", "simplified")}
        try:
            for tree in trees.values():
                git(repo, "worktree", "add", "--detach", "--quiet", str(tree), head)
            if patch:
                subprocess.run(["git", *SAFE, "-C", str(trees["simplified"]), "apply", "--binary", "-"],
                               input=patch, capture_output=True, check=True)
            before = profile_records(trees["head"] / inner, tools_project, "before simplification")
            after = profile_records(trees["simplified"] / inner, tools_project, "after simplification")
        finally:
            for tree in trees.values():
                git(repo, "worktree", "remove", "--force", "--force", str(tree), check=False)
            git(repo, "worktree", "prune", check=False)

    head_passed = all(r["status"] == "pass" for r in before)
    passed = not problems and head_passed and all(r["status"] == "pass" for r in after)
    parity_started = profile.now()
    if not head_passed:
        status, note = "blocked", "HEAD does not pass the profile, so the simplification is not judged and not reverted"
    elif passed:
        status, note = "pass", "the scope is clean and HEAD and the simplification both pass every gate"
    else:
        failed = sorted({r["tool"] for r in after if r["status"] != "pass"})
        saved = revert(repo, tracked)
        status = "fail"
        note = "reverted: " + ("; ".join(problems) if problems else f"gates no longer pass: {', '.join(failed)}")
        note += f"; saved as stash {saved[:12]}" if saved else ""
        note += f"; untracked files left in place: {', '.join(untracked)}" if untracked else ""
    note += f"; agent host: Claude Code {version}"
    parity = record(shared, "simplifier-parity", f"simplifier parity against {base[:12]}", status, note, parity_started)

    evidence = {"schema_version": 1, "records": [*before, scope, *after, parity]}
    jsonschema.validate(evidence, json.loads(profile.SCHEMA.read_text()))
    evidence_file.write_text(json.dumps(evidence, indent=2) + "\n")
    print(f"{status.upper():7} simplifier parity: {note}")
    return 0 if passed else 1
