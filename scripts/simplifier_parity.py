"""Simplifier scope check and parity gate (ADR-010; B08-2, B08-3).

Used through `scripts/verify.py --simplifier-parity TASK_BASE --target DIR --evidence FILE`.

The task's implementation is committed at HEAD, and TASK_BASE is the commit it started from, an
ancestor of HEAD. The simplification is how the files inside the target differ, byte for byte, from
HEAD. The run:

1. refuses to judge (`blocked`) when TASK_BASE is not a proper ancestor of HEAD, when a tracked file
   outside the target differs from HEAD, or when there is no simplification;
2. refuses to judge a repository with submodules, whose contents are not in its object store, or one
   where a symlink, a case collision or a file standing where a folder should be (or the reverse) could
   send a read or a write outside the repository or leave a revert half done;
3. checks scope: the simplification may only modify files the task changed, never a test file, and
   may not add, delete or change the type or mode of a file;
4. runs the language profile (Python, or Go for a Go consumer) on HEAD's files and on HEAD's files with the simplification's files laid
   over them, each written from git's object store into a fresh temporary folder;
5. passes only when the scope is clean and both runs pass every gate. Otherwise, if HEAD passed, the
   simplification is reverted: each changed file is first saved as a git blob, then HEAD's bytes are
   written back and its index entry reset. Nothing is deleted; an added file is left and named.

The repository's own git configuration plays no part in what is judged: no checkout, diff, patch,
stash, filter, diff driver or hook is used. Files are compared and restored from raw bytes.
"""
import hashlib
import json
import os
import pathlib
import re
import shutil
import stat
import subprocess
import tempfile

import jsonschema

import python_profile as profile

# A path is a test file when it sits under a tests/, test/, testing/ or Go testdata/ folder or is named like one.
TEST_FILE = re.compile(r"(^|/)(tests?/|testing/|testdata/|tests?\.py$|test_[^/]*\.py$|[^/]*_tests?\.py$|conftest\.py$"
                       r"|[^/]*_test\.go$)")
SAFE = [*profile.NO_HOOKS, "--literal-pathspecs"]


def git(repo, *args, check=True):
    """A git command's output as text."""
    result = subprocess.run(["git", *SAFE, "-C", str(repo), *args], capture_output=True, check=check)
    return result.stdout.decode(errors="surrogateescape")


def git_data(repo, *args, data):
    """A git command fed `data` on stdin; its output as bytes."""
    return subprocess.run(["git", *SAFE, "-C", str(repo), *args], capture_output=True, check=True, input=data).stdout


def names(text):
    return [name for name in text.split("\0") if name]


def head_tree(repo, rev="HEAD"):
    """({path: (mode, object id)} for every file in `rev`, [submodule paths]), from the object store."""
    entries, submodules = {}, []
    for line in names(git(repo, "ls-tree", "-r", "-z", "--full-tree", rev)):
        meta, path = line.split("\t", 1)
        mode, kind, oid = meta.split()
        if kind == "blob":
            entries[path] = (mode, oid)
        else:
            submodules.append(path)
    return entries, submodules


def blobs(repo, oids):
    """{object id: bytes}, read in one `cat-file --batch` call, which applies no filter."""
    out = git_data(repo, "cat-file", "--batch", data="".join(f"{oid}\n" for oid in oids).encode())
    contents, at = {}, 0
    for oid in oids:
        header_end = out.index(b"\n", at)
        size = int(out[at:header_end].split()[2])
        contents[oid] = out[header_end + 1:header_end + 1 + size]
        at = header_end + 1 + size + 1
    return contents


def blob_id(data, algorithm):
    digest = hashlib.new(algorithm)
    digest.update(b"blob %d\0" % len(data))
    digest.update(data)
    return digest.hexdigest()


def mode_of(path):
    if path.is_symlink():
        return "120000"
    return "100755" if os.stat(path).st_mode & stat.S_IXUSR else "100644"


def raw_bytes(path):
    return os.readlink(path).encode(errors="surrogateescape") if path.is_symlink() else path.read_bytes()


def bad_tree_paths(head):
    """Why a tree's paths cannot be written safely, or None: git does not check tree entry names unless
    fsck runs, so a hand-made tree can hold `..`, `.git` or an empty part, or two names that differ only in
    letter case, which a case-insensitive file system would merge."""
    seen = {}
    for path in head:
        parts = path.split("/")
        if path.startswith("/") or any(part in ("", ".", "..") or part.casefold() == ".git" for part in parts):
            return f"a path in the tree cannot be written safely: {path!r}"
        for depth in range(1, len(parts) + 1):
            name = "/".join(parts[:depth])
            if seen.setdefault(name.casefold(), name) != name:
                return f"the tree has paths that differ only in letter case: {seen[name.casefold()]}, {name}"
    return None


def unsafe_paths(repo, head):
    """Why the working tree cannot be read or restored safely, or None. Every HEAD path is checked part by
    part: a symlink anywhere could send a read or a write outside the repository, and a file where a folder
    should be, or the reverse, could not be restored. HEAD itself may hold no symlink and no two paths that
    differ only in letter case, which the trees written from it would merge."""
    links = sorted(p for p, (mode, _) in head.items() if mode == "120000")
    if links:
        return f"HEAD has symlinks: {', '.join(links[:5])}"
    problem = bad_tree_paths(head)
    if problem:
        return problem
    for path in head:
        parts = path.split("/")
        for depth in range(1, len(parts) + 1):
            here = repo.joinpath(*parts[:depth])
            if here.is_symlink():
                return f"{'/'.join(parts[:depth])} is a symlink in the working tree"
            if depth < len(parts) and here.exists() and not here.is_dir():
                return f"{'/'.join(parts[:depth])} is a file where HEAD has a folder"
            if depth == len(parts) and here.is_dir():
                return f"{path} is a folder where HEAD has a file"
            if not here.exists():
                break
    return None


def differences(repo, head, algorithm, paths):
    """(status, path) for each HEAD path, among `paths`, that the working tree no longer matches."""
    found = []
    for path in paths:
        mode, oid = head[path]
        here = repo / path
        if not here.is_symlink() and not here.is_file():
            found.append(("D", path))
        elif mode_of(here) != mode:
            found.append(("T", path))
        elif blob_id(raw_bytes(here), algorithm) != oid:
            found.append(("M", path))
    return found


def write_tree(folder, head, contents):
    """HEAD's files, written from the object store into `folder`, then made a fresh git repository so the
    profile finds its root there. The new repository has no hooks, config or history of its own."""
    problem = bad_tree_paths(head)
    if problem:
        raise ValueError(problem)
    root = folder.resolve()
    for path, (mode, oid) in head.items():
        dest = folder / path
        if not (root / path).resolve().is_relative_to(root):
            raise ValueError(f"a path in the tree leaves the folder it is written to: {path!r}")
        dest.parent.mkdir(parents=True, exist_ok=True)
        if mode == "120000":
            os.symlink(contents[oid].decode(errors="surrogateescape"), dest)
        else:
            dest.write_bytes(contents[oid])
            if mode == "100755":
                dest.chmod(0o755)
    subprocess.run(["git", *SAFE, "init", "-q", "--template=", str(folder)], check=True, capture_output=True)


def scope_problems(changed_by_task, tracked, added):
    problems = [f"{path}: adds a file" for path in added]
    for status, path in tracked:
        if status != "M":
            problems.append(f"{path}: {'deletes' if status == 'D' else 'changes the type or mode of'} a file")
        elif path not in changed_by_task:
            problems.append(f"{path}: not changed by the task")
        if TEST_FILE.search(path):
            problems.append(f"{path}: a test file")
    return problems


def profile_records(target, tools_project, label, language=profile):
    with tempfile.TemporaryDirectory() as tmp:
        evidence = pathlib.Path(tmp) / "evidence.json"
        language.run(target, evidence, tools_project)
        records = json.loads(evidence.read_text())["records"]
    for record in records:
        record["notes"] = "; ".join(filter(None, [label, record["notes"]]))
    return records


def revert(repo, head, contents, tracked, staged_new):
    """Save each changed file as a blob, write HEAD's bytes back and reset its index entry; unstage files
    HEAD does not have. Nothing is deleted. Returns 'path=blob' for each saved file."""
    saved = []
    for _, path in tracked:
        here = repo / path
        if here.is_symlink() or here.is_file():
            oid = git_data(repo, "hash-object", "-w", "--no-filters", "--stdin", data=raw_bytes(here)).decode().strip()
            saved.append(f"{path}={oid[:12]}")
            here.unlink()
        mode, head_oid = head[path]
        here.parent.mkdir(parents=True, exist_ok=True)
        if mode == "120000":
            os.symlink(contents[head_oid].decode(errors="surrogateescape"), here)
        else:
            here.write_bytes(contents[head_oid])
            here.chmod(0o755 if mode == "100755" else 0o644)
    index = "".join(f"{head[p][0]} {head[p][1]}\t{p}\0" for _, p in tracked)
    if index:
        git_data(repo, "update-index", "-z", "--index-info", data=index.encode(errors="surrogateescape"))
    if staged_new:
        git(repo, "update-index", "--force-remove", "--", *staged_new)
    return saved


def record(shared, tool, command, status, summary, started):
    ran = status in ("pass", "fail")
    return {**shared, "tool": tool, "command": command, "exit_code": (0 if status == "pass" else 1) if ran else None,
            "started_at": started.isoformat(timespec="milliseconds"),
            "completed_at": profile.now().isoformat(timespec="milliseconds"),
            "artifact_sha256": hashlib.sha256(summary.encode()).hexdigest() if ran else None,
            "status": status, "notes": summary}


def write_evidence(evidence_file, records):
    evidence = {"schema_version": 1, "records": records}
    jsonschema.validate(evidence, json.loads(profile.SCHEMA.read_text()))
    evidence_file.write_text(json.dumps(evidence, indent=2) + "\n")


def run(target, task_base, evidence_file, tools_project=profile.KIT, profile_name="python"):
    if profile_name == "go":
        import go_profile as language  # pyright: ignore[reportMissingImports]
    elif profile_name == "python":
        language = profile
    else:
        raise ValueError(f"unknown profile {profile_name!r}")
    target, tools_project = target.resolve(), tools_project.resolve()
    repo = pathlib.Path(git(target, "rev-parse", "--show-toplevel").strip())
    inner = target.relative_to(repo)
    prefix = "" if str(inner) == "." else f"{inner.as_posix()}/"
    shared = {**profile.context(target, None), "profile": profile_name}
    host = shutil.which("claude")
    version = subprocess.run([host, "--version"], capture_output=True, text=True).stdout.strip() if host else "absent"
    started = profile.now()

    head_sha = git(repo, "rev-parse", "HEAD").strip()
    base = git(repo, "rev-parse", "--verify", "--end-of-options", f"{task_base}^{{commit}}", check=False).strip()
    is_ancestor = bool(base) and base != head_sha and subprocess.run(
        ["git", *SAFE, "-C", str(repo), "merge-base", "--is-ancestor", base, head_sha]).returncode == 0
    algorithm = git(repo, "rev-parse", "--show-object-format").strip() or "sha1"
    head, submodules = head_tree(repo)
    unsafe = unsafe_paths(repo, head)
    tracked = [] if unsafe else differences(repo, head, algorithm, [p for p in head if p.startswith(prefix)])
    outside = [] if unsafe else differences(repo, head, algorithm, [p for p in head if not p.startswith(prefix)])
    skip = {evidence_file.resolve().relative_to(repo).as_posix()} if evidence_file.resolve().is_relative_to(repo) else set()
    listed = set(names(git(repo, "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", prefix or ".")))
    staged_new = sorted(p for p in listed if p not in head and (repo / p).exists() and p not in skip
                        and p in set(names(git(repo, "ls-files", "-z", "--cached", "--", prefix or "."))))
    added = sorted(p for p in listed if p not in head and p not in skip)
    # The task's records (STATE.json, ledgers, notes; docs/tasks at the repository root, as in CI) are not
    # code: they are neither part of the simplification nor reverted with it. Code under docs/tasks still is.
    def record_file(path):
        return path.startswith("docs/tasks/") and (path.endswith((".json", ".md")) or path == "docs/tasks/CURRENT")

    tracked = [(s, p) for s, p in tracked if not record_file(p)]
    outside = [(s, p) for s, p in outside if not record_file(p)]
    added = [p for p in added if not record_file(p)]
    staged_new = [p for p in staged_new if not record_file(p)]

    blocked = ("the task base is not a commit before HEAD" if not is_ancestor else
               f"the repository has submodules, whose contents the gate cannot judge: {', '.join(submodules)}"
               if submodules else
               f"the working tree cannot be judged safely: {unsafe}" if unsafe else
               f"tracked files outside the target differ from HEAD: {', '.join(p for _, p in outside)}" if outside else
               "there is no simplification to check" if not tracked and not added else "")
    if blocked:
        note = f"{blocked}; agent host: Claude Code {version}"
        write_evidence(evidence_file, [record(shared, "simplifier-parity", "simplifier parity", "blocked", note, started)])
        print(f"BLOCKED simplifier parity: {note}")
        return 1

    changed_by_task = set(names(git(repo, "diff-tree", "-r", "-z", "--name-only", "--no-commit-id", base, head_sha)))
    problems = scope_problems(changed_by_task, tracked, added)
    scope = record(shared, "simplifier-scope", f"simplifier scope against {base[:12]}", "fail" if problems else "pass",
                   "; ".join(problems) or f"{len(tracked)} files, all changed by the task and none a test", started)

    contents = blobs(repo, sorted({oid for _, oid in head.values()}))
    with tempfile.TemporaryDirectory() as tmp:
        trees = {label: pathlib.Path(tmp) / label for label in ("head", "simplified")}
        for tree in trees.values():
            write_tree(tree, head, contents)
        for status, path in tracked:
            if status == "M":
                (trees["simplified"] / path).write_bytes((repo / path).read_bytes())
        before = profile_records(trees["head"] / inner, tools_project, "before simplification", language)
        after = profile_records(trees["simplified"] / inner, tools_project, "after simplification", language)

    head_passed = all(r["status"] in profile.OK for r in before)
    passed = not problems and head_passed and all(r["status"] in profile.OK for r in after)
    parity_started = profile.now()
    if not head_passed:
        status, note = "blocked", "HEAD does not pass the profile, so the simplification is not judged and not reverted"
    elif passed:
        status, note = "pass", "the scope is clean and HEAD and the simplification both pass every gate"
    else:
        failed = sorted({r["tool"] for r in after if r["status"] not in profile.OK})
        saved = revert(repo, head, contents, tracked, staged_new)
        status = "fail"
        note = "reverted: " + ("; ".join(problems) if problems else f"gates no longer pass: {', '.join(failed)}")
        note += f"; saved as blobs: {', '.join(saved)}" if saved else ""
        note += f"; added files left in place: {', '.join(added)}" if added else ""
    note += f"; agent host: Claude Code {version}"
    parity = record(shared, "simplifier-parity", f"simplifier parity against {base[:12]}", status, note, parity_started)
    write_evidence(evidence_file, [*before, scope, *after, parity])
    print(f"{status.upper():7} simplifier parity: {note}")
    return 0 if passed else 1
