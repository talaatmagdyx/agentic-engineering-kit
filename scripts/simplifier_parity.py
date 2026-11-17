"""Simplifier scope check and parity gate (ADR-010; B08-2, B08-3).

Used through `scripts/verify.py --simplifier-parity TASK_BASE --target DIR --evidence FILE`.

The task's implementation is committed at HEAD; TASK_BASE is the commit it started from. The
simplification is the uncommitted change in the working tree. The run:

1. checks scope: the simplification may only modify files the task changed (TASK_BASE..HEAD), never a
   test file, and may not add, delete or rename a file;
2. runs the Python profile on HEAD as committed (in a temporary worktree) and on the working tree;
3. passes only when the scope is clean and both runs pass every gate. Otherwise, if HEAD itself passed,
   the simplification is reverted: every path it touched is restored to HEAD and every file it added is
   removed. If HEAD did not pass, nothing is judged (`blocked`) and nothing is reverted.

The evidence file holds the profile records of both runs, a scope record and a parity record, which
also names the agent host's version (ADR-010).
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

# A path is a test file when it sits under a tests/ or test/ folder or is named like one.
TEST_FILE = re.compile(r"(^|/)(tests?/|test_[^/]*\.py$|[^/]*_test\.py$|conftest\.py$)")


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True,
                          errors="surrogateescape").stdout


def task_files(repo, task_base):
    return {name for name in git(repo, "diff", "--name-only", "-z", task_base, "HEAD").split("\0") if name}


def simplification(repo):
    """(status, path) for every change in the working tree against HEAD, untracked files included."""
    fields, entries = git(repo, "status", "--porcelain=v1", "-z", "--untracked-files=all").split("\0"), []
    while fields:
        field = fields.pop(0)
        if not field:
            continue
        code, path = field[:2], field[3:]
        if "R" in code or "C" in code:
            fields.pop(0)  # the original name; the rename itself is refused below
        entries.append((code, path))
    return entries


def scope_problems(changed_by_task, entries):
    problems = []
    for code, path in entries:
        if code == "??" or "A" in code:
            problems.append(f"{path}: adds a file")
        elif "D" in code or "R" in code or "C" in code:
            problems.append(f"{path}: deletes, renames or copies a file")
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


def revert(repo, entries):
    """Restore every touched path to HEAD and remove every file the simplification added."""
    tracked = [path for code, path in entries if code != "??"]
    if tracked:
        git(repo, "restore", "--source=HEAD", "--staged", "--worktree", "--", *tracked)
    for code, path in entries:
        if code == "??" and (repo / path).is_file():
            (repo / path).unlink()


def record(shared, tool, command, ok, summary, started):
    digest = hashlib.sha256(summary.encode()).hexdigest()
    return {**shared, "tool": tool, "command": command, "exit_code": 0 if ok else 1,
            "started_at": started.isoformat(timespec="milliseconds"),
            "completed_at": profile.now().isoformat(timespec="milliseconds"),
            "artifact_sha256": digest, "status": "pass" if ok else "fail", "notes": summary}


def run(target, task_base, evidence_file, tools_project=profile.KIT):
    target, tools_project = target.resolve(), tools_project.resolve()
    repo = pathlib.Path(git(target, "rev-parse", "--show-toplevel").strip())
    inner = target.relative_to(repo)
    base = git(repo, "rev-parse", "--verify", f"{task_base}^{{commit}}").strip()
    shared = profile.context(target, None)
    host = shutil.which("claude")
    version = subprocess.run([host, "--version"], capture_output=True, text=True).stdout.strip() if host else "absent"
    started = profile.now()
    entries = simplification(repo)
    problems = scope_problems(task_files(repo, base), entries)
    scope = record(shared, "simplifier-scope", f"simplifier scope against {base[:12]}", not problems,
                   "; ".join(problems) or f"{len(entries)} files, all changed by the task and none a test", started)

    with tempfile.TemporaryDirectory() as tmp:
        worktree = pathlib.Path(tmp) / "head"
        git(repo, "worktree", "add", "--detach", "--quiet", str(worktree), "HEAD")
        try:
            before = profile_records(worktree / inner, tools_project, "before simplification")
        finally:
            git(repo, "worktree", "remove", "--force", str(worktree))
    after = profile_records(target, tools_project, "after simplification")

    head_passed = all(r["status"] == "pass" for r in before)
    passed = bool(entries) and not problems and head_passed and all(r["status"] == "pass" for r in after)
    parity_started = profile.now()
    if not entries:
        note = "there is no simplification to check"
    elif not head_passed:
        note = "HEAD does not pass the profile, so the simplification is not judged and not reverted"
    elif passed:
        note = "the scope is clean and HEAD and the simplification both pass every gate"
    else:
        revert(repo, entries)
        failed = sorted({r["tool"] for r in after if r["status"] != "pass"})
        note = "reverted: " + ("; ".join(problems) if problems else f"gates no longer pass: {', '.join(failed)}")
    note += f"; agent host: Claude Code {version}"
    parity = record(shared, "simplifier-parity", f"simplifier parity against {base[:12]}", passed, note, parity_started)
    if not entries or not head_passed:
        parity.update(status="blocked", exit_code=None, artifact_sha256=None)

    evidence = {"schema_version": 1, "records": [*before, scope, *after, parity]}
    jsonschema.validate(evidence, json.loads(profile.SCHEMA.read_text()))
    evidence_file.write_text(json.dumps(evidence, indent=2) + "\n")
    print(f"{parity['status'].upper():7} simplifier parity: {note}")
    return 0 if passed else 1
