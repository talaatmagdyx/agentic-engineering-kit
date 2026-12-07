"""CI host checks (docs/08, docs/09; B10-1, B10-2).

    verify.py --risk-floor BASE HEAD [--task ID] --target DIR
    verify.py --grade-check --base-ref REF --target DIR

The risk floor is the lowest class the changed paths allow, from the code-owned `profiles/risk-floor.toml`
of the kit revision in use; a task whose declared risk is lower fails. The grade check reads `aek.yaml` from
the base ref, never from the pull request, fails when no grade is declared, and, for a declared enforced
grade on GitHub, fails when the default branch's rules lack what that grade needs.
"""
import fnmatch
import importlib.util
import json
import math
import os
import pathlib
import re
import subprocess
import tomllib

KIT = pathlib.Path(__file__).resolve().parent.parent
CLASSES = ["low", "medium", "high", "critical"]
NO_HOOKS = ["-c", "core.hooksPath=/dev/null", "-c", "core.fsmonitor=false"]
GRADE = re.compile(r"^adoption_grade:\s*(\S+)\s*(?:#.*)?$", re.M)
REVISION = re.compile(r"^aek_revision:\s*\"?([0-9a-f]{40})\"?\s*(?:#.*)?$", re.M)
# The class must end the line, so the unfilled template line `low | medium | high | critical` declares nothing.
DECLARED = re.compile(r"^- Risk:\s*(low|medium|high|critical)\s*$", re.M | re.I)
LANE = re.compile(r"^- Lane:\s*light\s*$", re.M | re.I)
SERIOUS = ("blocker", "high")  # the severities that block a light task (ADR-017)
DOSSIER = re.compile(r"^docs/tasks/([^/]+)/")
DONE = ("merged", "released", "cancelled")
# A measured claim: a number and a comparison (docs/hardening/claim-gate.md). Words alone are not matched, and
# "N times" never counts with "more", so "retry 3 times more" is not a claim.
_NUM = r"\d+(?:[.,]\d+)?"
_UNIT = r"(?:x|×|%|percent)(?!\w)"
_SPEED = r"faster|slower|quicker|speed-?ups?"
_SIZE = r"less|smaller|larger|fewer|lower|higher|cheaper"
CLAIM = re.compile(
    rf"\b{_NUM} ?(?:{_UNIT}[ -]+(?:{_SPEED}|{_SIZE}|more|reductions?|improvements?|increases?|decreases?)"
    rf"|times (?:{_SPEED}|{_SIZE}))\b"
    rf"|\b(?:speed-?up|reduction|improvement|increase|decrease) of {_NUM} ?{_UNIT}"
    rf"|\b(?:cut|cuts|cutting|reduc(?:e|es|ed|ing)|improv(?:e|es|ed|ing)|lower(?:s|ed|ing)?|sped up"
    rf"|speed(?:s|ing)? up)(?: [\w-]+){{0,6}} by {_NUM} ?{_UNIT}",
    re.IGNORECASE)


def git(repo, *args, errors="strict"):
    result = subprocess.run(["git", *NO_HOOKS, "-C", str(repo), *args], capture_output=True, text=True, errors=errors)
    return result.stdout if result.returncode == 0 else None


def gate_rules():
    """The task and state rules shared with the design-gate hook (hooks/design_gate.py)."""
    spec = importlib.util.spec_from_file_location("design_gate", KIT / "hooks" / "design_gate.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def changed_paths(repo, base, head):
    """Paths the pull request changes: from the merge base, so a branch behind its base is not charged with
    the base's own newer commits. NUL-separated, so git never quotes a non-ASCII name. None when the two
    are not commits."""
    start = (git(repo, "merge-base", base, head) or "").strip() or base
    names = git(repo, "diff-tree", "-r", "-z", "--name-only", "--no-renames", start, head)
    return None if names is None else [n for n in names.split("\0") if n]


def head_task(repo):
    """The pull request's task: the task folder its branch is named after, else `docs/tasks/CURRENT` at
    HEAD, else None. CI checks out a detached commit, so the host's branch variable comes first."""
    branch = (os.environ.get("AEK_HEAD_BRANCH") or os.environ.get("GITHUB_HEAD_REF") or os.environ.get("BITBUCKET_BRANCH")
              or (git(repo, "symbolic-ref", "--short", "-q", "HEAD") or "").strip())
    folders = (git(repo, "ls-tree", "-d", "--name-only", "HEAD", "docs/tasks/") or "").splitlines()
    gate = gate_rules()
    named = gate.task_from_branch(branch, [f.rsplit("/", 1)[-1] for f in folders])
    current = "".join((git(repo, "cat-file", "blob", "HEAD:docs/tasks/CURRENT") or "").split())
    return named or (current if gate.TASK_ID.match(current) else None)


def finished(repo, rev, task_id):
    try:
        return json.loads(git(repo, "cat-file", "blob", f"{rev}:docs/tasks/{task_id}/STATE.json") or "")["state"] in DONE
    except (ValueError, KeyError, TypeError, RecursionError):
        return False


def floor_rules(kit=KIT):
    return tomllib.loads((kit / "profiles" / "risk-floor.toml").read_text())["floor"]


def risk_floor(paths, rules):
    """(class, [reasons]) for a set of changed paths: the highest class any path reaches."""
    worst, reasons = "low", []
    for path in paths:
        matched = [r for r in rules if any(fnmatch.fnmatchcase(path, pattern) for pattern in r["paths"])]
        level = max((r["class"] for r in matched), key=CLASSES.index) if matched else "medium"
        if CLASSES.index(level) > CLASSES.index(worst):
            worst, reasons = level, []
        if level == worst and worst != "low":
            reasons.append(f"{path}: {next((r['reason'] for r in matched if r['class'] == level), 'code')}")
    return worst, reasons


def declared_class(repo, rev, task_id):
    found = DECLARED.search(git(repo, "cat-file", "blob", f"{rev}:docs/tasks/{task_id}/TASK.md") or "")
    return found[1].lower() if found else None


def light_limits(kit=KIT):
    return tomllib.loads((kit / "profiles" / "risk-floor.toml").read_text())["light"]


def is_light(repo, rev, task_id):
    return bool(LANE.search(git(repo, "cat-file", "blob", f"{rev}:docs/tasks/{task_id}/TASK.md") or ""))


def light_problems(repo, base, head, task_id, rules=None, limits=None):
    """Why this pull request may not use the light lane (ADR-017 §2); empty when it may. Everything is
    computed from the diff against the merge base: nobody decides that a change is small."""
    rules, limits = rules or floor_rules(), limits or light_limits()
    names = changed_paths(repo, base, head)
    if names is None:
        return [f"the light lane cannot be checked: {base}..{head} is not a range of commits"]
    problems = []
    floor, reasons = risk_floor(names, rules)
    if CLASSES.index(floor) > CLASSES.index("medium"):
        problems.append(f"the light lane is for changes with a risk floor of medium or lower; this one is {floor} "
                        f"({'; '.join(reasons[:3])})")
    declared = declared_class(repo, head, task_id)
    if declared and CLASSES.index(declared) > CLASSES.index("medium"):
        problems.append(f"the light lane is not for a task that declares {declared}")
    # Counted here, from one numstat of the whole range: a changed file's name is never handed back to git
    # as a pathspec (`:!big.py` would exclude big.py, `:(x)` would fail the command), and a failed command
    # is a problem, not zero lines.
    start = (git(repo, "merge-base", base, head) or "").strip() or base
    stat = git(repo, "diff", "--numstat", "-z", "--no-renames", "--no-textconv", "--no-ext-diff", start, head)
    if stat is None:
        return [f"the light lane cannot be checked: the changes in {base}..{head} could not be measured"]
    matches = lambda name, patterns: any(fnmatch.fnmatchcase(name, pattern) for pattern in patterns)  # noqa: E731
    lines, test_added, files, binary = 0, 0, [], []
    for record in stat.split("\0"):
        added, _, rest = record.partition("\t")
        deleted, _, name = rest.partition("\t")
        if not name or matches(name, limits["documentation"]):
            continue
        if added == "-":
            binary.append(name)
        elif matches(name, limits["tests"]):
            # A new test line is free up to its own cap, so the lane never discourages a test; a removed
            # one is a changed line like any other, and a file only named like a test cannot hide much.
            test_added += int(added)
            lines += int(deleted)
        else:
            lines += int(added) + int(deleted)
            files.append(name)
    if binary:
        problems.append(f"the light lane cannot measure a binary file: {', '.join(binary[:3])}")
    if lines > limits["max_lines"]:
        problems.append(f"the light lane allows {limits['max_lines']} changed lines (documentation and added test lines "
                        f"not counted); this changes {lines} lines")
    if len(files) > limits["max_files"]:
        problems.append(f"the light lane allows {limits['max_files']} changed files outside tests and documentation; "
                        f"this changes {len(files)} files")
    if test_added > limits["max_test_lines"]:
        problems.append(f"the light lane allows {limits['max_test_lines']} added test lines; this adds {test_added} test lines")
    return [f"{problem}: remove `- Lane: light` from TASK.md" for problem in problems]


def check_risk(repo, base, head, task_id=None, rules=None, report_only=False):
    """The task's class at HEAD must reach the path floor and the class the base already declared for it:
    a pull request can raise its own task's class, never lower it. With no task, a floor above low fails
    unless `report_only` (the kit's own CI, which has phases, not task dossiers)."""
    names = changed_paths(repo, base, head)
    if names is None:
        return 1, (f"BLOCKED risk floor: {base}..{head} is not a range of commits "
                   "(in a shallow clone, fetch the base branch's history first)")
    floor, reasons = risk_floor(names, rules or floor_rules())
    note = f"risk floor {floor}" + (f" ({'; '.join(reasons[:5])})" if reasons else "")
    if not task_id:
        if floor == "low" or report_only:
            return 0, f"PASS    {note}; no task declared" + (" (report only)" if report_only else "")
        return 1, (f"FAIL    {note}; no task found, which a floor above low needs: name the branch after its "
                   "task folder (T-12-add-login for docs/tasks/T-12) or write docs/tasks/CURRENT")
    declared = declared_class(repo, head, task_id)
    if not declared:
        return 1, (f"FAIL    {note}; docs/tasks/{task_id}/TASK.md declares no risk class: "
                   "write one of `- Risk: low`, `medium`, `high` or `critical` on a line of its own")
    # A pull request cannot drop a class the base declared by renaming its task: every dossier it touches
    # counts, and so does the base's CURRENT task while that task is unfinished. A finished task's class
    # says nothing about the next task.
    base_task = "".join((git(repo, "cat-file", "blob", f"{base}:docs/tasks/CURRENT") or "").split())
    # Recording that another task finished (its STATE.json alone) is bookkeeping, not work on that task.
    touched = {found[1] for found in map(DOSSIER.match, names) if found}
    touched = {name for name in touched if name == task_id or finished(repo, base, name) is False
               and {n for n in names if n.startswith(f"docs/tasks/{name}/")} != {f"docs/tasks/{name}/STATE.json"}}
    for name in sorted({task_id, *touched} | ({base_task} if base_task and not finished(repo, base, base_task) else set())):
        before = declared_class(repo, base, name)
        if before and CLASSES.index(before) > CLASSES.index(floor):
            floor, note = before, f"{note}; the base declares {before} for {name}"
    if CLASSES.index(declared) < CLASSES.index(floor):
        return 1, f"FAIL    {note}; the task declares {declared}, lower than {floor}"
    return 0, f"PASS    {note}; the task declares {declared}"


def _plain(text):
    """NFKC, no format characters (zero-width, soft hyphen), lower case, single spaces."""
    import unicodedata

    text = "".join(ch for ch in unicodedata.normalize("NFKC", text) if unicodedata.category(ch) != "Cf")
    return " ".join(text.lower().split())


def claims_in(text):
    """The normalised claims in one unit of text (a paragraph, or a run of added lines): a claim may wrap."""
    return {m[0] for m in CLAIM.finditer(_plain(text))}


def check_claims(repo, base, head, task_id=None):
    """Every measured claim the pull request adds, in its commit messages or its diff, needs an entry in its
    task's CLAIMS.json naming the command, the result and a commit of the branch it was measured at (release
    gate K4). A claim the diff also removes is a moved or edited line, not a new claim. The record is the
    author's word, like EVIDENCE.json: this makes a claim name its measurement, and the reviewer judges it."""
    start = (git(repo, "merge-base", base, head) or "").strip()
    if not start:
        return 1, f"BLOCKED claims: {base} and {head} have no merge base (fetch the base branch's full history)"
    record = f"docs/tasks/{task_id}/CLAIMS.json" if task_id else None
    exclude = [f":(exclude){record}"] if record else []
    # --text and --no-textconv: a .gitattributes in the pull request cannot turn a file into "binary" or
    # route it through a filter. The indicators keep an added line that starts with "++" apart from a header.
    diff = git(repo, "diff", "-U0", "--no-color", "--no-ext-diff", "--text", "--no-textconv", "--no-renames",
               "--output-indicator-new=>", "--output-indicator-old=<", start, head, "--", ".", *exclude, errors="replace")
    messages = git(repo, "log", "--format=%B", f"{start}..{head}", errors="replace")
    if diff is None or messages is None:
        return 1, f"BLOCKED claims: git could not read {start}..{head}"
    lines = diff.splitlines()
    # Not a new claim: an added line identical to a removed one anywhere (a moved paragraph), or a claim the
    # same file also loses (an edited line). A claim removed from one file never cancels one added to another.
    # Consecutive added lines are read together, so a claim may wrap; files and hunks are never joined.
    moved = {_plain(line[1:]) for line in lines if line[:1] == "<"}
    files = []  # per file: [added runs, removed runs]
    for line in lines:
        if line.startswith("diff --git "):
            files.append(([], []))
        mark = line[:1]
        if files and mark in ("<", ">") and not (mark == ">" and _plain(line[1:]) in moved):
            runs = files[-1][mark == "<"]
            if previous == mark and runs:
                runs[-1] += "\n" + line[1:]
            else:
                runs.append(line[1:])
        previous = mark if mark in ("<", ">") and files else None
    found = {}
    for paragraph in re.split(r"\n\s*\n", messages):
        found |= dict.fromkeys(claims_in(paragraph), "a commit message")
    for added, lost in files:
        lost = set().union(*map(claims_in, lost))
        for run in added:
            for claim in claims_in(run) - lost:
                found.setdefault(claim, "the diff")
    if not found:
        return 0, "PASS    claims: none in this change"
    if not task_id:
        return 1, f"FAIL    claims: {', '.join(map(repr, sorted(found)))} need a task's CLAIMS.json, and no task was found"
    try:
        entries = json.loads(git(repo, "cat-file", "blob", f"{head}:{record}", errors="replace") or "")["claims"]
        entries = [e for e in entries if isinstance(e, dict)]
    except (ValueError, KeyError, TypeError, RecursionError):
        entries = []

    def backs(entry, claim):
        sha = entry.get("measured_at")
        sha = sha.lower() if isinstance(sha, str) else ""
        return (isinstance(entry.get("text"), str)
                and re.search(rf"(?<![\w.,]){re.escape(claim)}(?!\w)", _plain(entry["text"])) is not None
                and all(isinstance(entry.get(k), str) and entry[k].strip() for k in ("command", "result"))
                and re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", sha) is not None
                # A commit of this branch: in HEAD's history and not already in the base's.
                and git(repo, "merge-base", "--is-ancestor", sha, head) is not None
                and git(repo, "merge-base", "--is-ancestor", sha, start) is None)

    missing = [f"{claim!r} ({where})" for claim, where in sorted(found.items()) if not any(backs(e, claim) for e in entries)]
    if missing:
        return 1, (f"FAIL    claims: {'; '.join(missing)} not backed by {record}: each needs an entry whose text holds "
                   "the claim, with a command, a result and measured_at, a commit of this branch (docs/hardening/claim-gate.md)")
    return 0, f"PASS    claims: {len(found)} backed by {record}"


def rule_problems(rules, check="verify"):
    """What a GitHub branch's rules lack for an enforced grade (docs/09): a pull request with a code owner's
    approval that a later push dismisses, the `check` status required, and no force push. Rules of one type
    from several rulesets all apply, so each requirement may come from any of them. Bypass actors are not
    in this API's answer, so they are not checked."""
    def params(kind):
        return [r.get("parameters") or {} for r in rules if r.get("type") == kind]
    reviews = params("pull_request")
    problems = []
    if not any((p.get("required_approving_review_count") or 0) >= 1 for p in reviews):
        problems.append("no rule requires an approving review")
    if not any(p.get("require_code_owner_review") for p in reviews):
        problems.append("approvals do not require a code owner")
    if not any(p.get("dismiss_stale_reviews_on_push") for p in reviews):
        problems.append("a push after approval does not dismiss it")
    contexts = {c.get("context") for p in params("required_status_checks") for c in p.get("required_status_checks") or []}
    if check not in contexts:
        problems.append(f"no rule requires the {check} status check")
    if not params("non_fast_forward"):
        problems.append("force pushes are not blocked")
    return problems


def github_rules(repository, branch):
    result = subprocess.run(["gh", "api", f"repos/{repository}/rules/branches/{branch}"], capture_output=True, text=True)
    return json.loads(result.stdout) if result.returncode == 0 else None


def check_grade(repo, base_ref, fetch_rules=github_rules):
    manifest = git(repo, "cat-file", "blob", f"{base_ref}:aek.yaml")
    if manifest is None:
        return 1, f"FAIL    grade: aek.yaml is missing on {base_ref}, so the grade is undeclared"
    grades = GRADE.findall(manifest)
    if len(grades) != 1 or grades[0] not in ("enforced", "advisory"):
        return 1, (f"FAIL    grade: aek.yaml on {base_ref} must declare adoption_grade once as enforced or advisory. "
                   "A human decides it with the checklist in docs/09 (Deciding the grade); the agent never writes it")
    revision = (REVISION.search(manifest) or [None, "none"])[1]
    if grades[0] == "advisory":
        return 0, f"PASS    grade advisory on {base_ref}, kit revision {revision}; the host enforces nothing (docs/09)"
    repository, branch = os.environ.get("GITHUB_REPOSITORY"), os.environ.get("AEK_BRANCH")
    if not repository or not branch:
        return 1, ("FAIL    grade enforced, but the host's rules cannot be read here (GITHUB_REPOSITORY or AEK_BRANCH is unset). "
                   "Only GitHub's rules can be read; on any other host declare advisory (docs/09)")
    rules = fetch_rules(repository, branch)
    if rules is None:
        return 1, f"FAIL    grade enforced, but the rules of {repository}@{branch} could not be read"
    problems = rule_problems(rules, os.environ.get("AEK_CHECK", "verify"))
    if problems:
        return 1, f"FAIL    grade enforced, but {repository}@{branch}: {'; '.join(problems)}"
    return 0, f"PASS    grade enforced on {base_ref}, kit revision {revision}; the host's rules match"


def task_problems(repo, task, base_ref):
    """Why a pull request that changes more than documentation must not pass for this task (docs/05, docs/08):
    its STATE.json breaks the state rules, its design was never approved, or its latest review round neither
    approves nor carries a human escalation. Only this task's ledgers are read: another task's ledger is
    that task's business. Prints each ledger's result."""
    import review  # pyright: ignore[reportMissingImports]

    dossier = repo / "docs" / "tasks" / task
    try:
        state = json.loads((dossier / "STATE.json").read_text())
    except (OSError, ValueError, RecursionError) as error:
        return [f"docs/tasks/{task}/STATE.json cannot be read ({error.__class__.__name__})"]
    gate = gate_rules()
    broken = gate.problems(state, task)
    if broken:
        return [f"docs/tasks/{task}/STATE.json: {problem}" for problem in broken]
    problems = light_problems(repo, base_ref, "HEAD", task) if is_light(repo, "HEAD", task) else []
    light = is_light(repo, "HEAD", task) and not problems
    # The same rule as the design gate: approved and not yet merged or cancelled. A finished task's old
    # approval does not cover new work on a branch named after it.
    if not any(step["to"] == "design_approved" for step in state["history"]):
        problems.append(f"{task} has no recorded design approval: a human adds a design_approved entry to "
                        "STATE.json before code changes (docs/05)")
    elif not gate.design_approved(state, task):
        problems.append(f"{task} is {state['state']}: its design approval does not cover new changes; open a new task")
    # Through the tools a task's history only grows (the design gate); here the same holds against the base,
    # so a branch cannot reopen a finished task by deleting its later steps.
    try:
        before = json.loads(git(repo, "cat-file", "blob", f"{base_ref}:docs/tasks/{task}/STATE.json") or "null")
    except (ValueError, RecursionError):
        before = None
    if isinstance(before, dict) and isinstance(before.get("history"), list) \
            and state["history"][:len(before["history"])] != before["history"]:
        problems.append(f"docs/tasks/{task}/STATE.json: this change rewrites history the base already holds; it may only add steps")
    found = {}
    for ledger in sorted(dossier.glob("FINDINGS*.json")):
        try:
            number = json.loads(ledger.read_text())["round"]
        except (OSError, ValueError, KeyError, TypeError, RecursionError):
            number = None
        # A whole number only: 1.0 is valid JSON for the schema's integer, and must not escape being latest.
        found[ledger] = number if type(number) is int else None
    numbers = [n for n in found.values() if n is not None]
    top = max(numbers, default=None)
    if len(numbers) != len(set(numbers)):
        problems.append("two ledgers claim the same review round")
    rounds, unreadable = [], False
    for ledger, number in found.items():
        if number is None:
            problems.append(f"{ledger.name}: its round is not a whole number, so it cannot be ordered")
            unreadable = True
            continue
        # Only the latest round must still describe the code as it is; the fix that followed an earlier
        # round is expected to have changed files since, and a rebase may have dropped its commit.
        if review.check_ledger(repo, ledger, base_ref, fresh=number == top):
            problems.append(f"{ledger.name} is not a ledger CI can accept")
            unreadable = True
        else:
            rounds.append(json.loads(ledger.read_text()))
    if not rounds and not unreadable:
        problems.append(f"{task} has no review ledger (docs/tasks/{task}/FINDINGS*.json): run the independent review (docs/08)")
    elif rounds and not unreadable:
        latest = max(rounds, key=lambda written: written["round"])
        if latest["verdict"] != "approve" and "escalation" not in latest:
            # ADR-017: on a light task a round that requests changes blocks only when it names a blocker or
            # high finding, or names nothing. The finding's disposition is not read: a ledger may change
            # after its review, so "fixed" or "disputed" is the author's word, and a real fix changes code,
            # which makes this ledger stale and brings a new round. A task that claims the lane without
            # fitting it is judged as any other.
            serious = [f["finding_id"] for f in latest["findings"] if f["severity"] in SERIOUS]
            if not light:
                problems.append(f"review round {latest['round']} requests changes: fix the findings and review again")
            elif serious:
                problems.append(f"review round {latest['round']} has blocker or high findings, which block a light task "
                                f"too: {', '.join(serious)}; fix them and review again")
            elif not latest["findings"]:
                problems.append(f"review round {latest['round']} requests changes without naming a finding: review again")
            else:
                for f in latest["findings"]:
                    print(f"NOTE    task {task}: light lane, {f['severity']} finding {f['finding_id']} "
                          f"({f['file']}): {f['assertion'][:120]}")
        # R1 is a subagent of the author's own session; from medium up the review is a separate process
        # (R2). R3's human half is the approval on the pull request, which no ledger can show (docs/08).
        declared = declared_class(repo, "HEAD", task) or "medium"
        if latest["level"] == "R1" and declared != "low":
            problems.append(f"the latest review is R1, and a {declared} task needs R2 or higher (docs/08, Review levels)")
    return problems


def task_metrics(repo):
    """One record per task dossier, for a pilot's numbers (docs/17): how long the task took, how often it
    was stopped, how many review rounds it needed and what they found. Read from the dossiers alone, so the
    dates are the ones people and the agent wrote."""
    import datetime

    import review  # pyright: ignore[reportMissingImports]

    rows = []
    for dossier in sorted(p for p in (repo / "docs" / "tasks").glob("*") if p.is_dir()):
        try:
            state = json.loads((dossier / "STATE.json").read_text())
            history = state["history"]
            days = (datetime.date.fromisoformat(history[-1]["at"][:10]) - datetime.date.fromisoformat(history[0]["at"][:10])).days
        except (OSError, ValueError, KeyError, TypeError, IndexError, RecursionError):
            rows.append({"task": dossier.name, "problem": "STATE.json cannot be read"})
            continue
        findings, rounds, cost, tokens, measured = [], 0, 0.0, 0, 0
        for ledger in sorted(dossier.glob("FINDINGS*.json")):
            try:
                written = json.loads(ledger.read_text())
                findings += written["findings"]
                rounds += 1
            except (OSError, ValueError, KeyError, TypeError, RecursionError):
                continue
            spent = written.get("usage") if isinstance(written, dict) else None
            if isinstance(spent, dict) and spent:  # ADR-018: what each review cost, where the ledger records it
                # The ledger is the author's file: only usable numbers count, so a hand edit cannot break the metrics.
                measured += 1
                cost += review.measure(spent.get("cost_usd")) or 0
                tokens += sum(review.measure(spent.get(k), int) or 0 for k in ("input_tokens", "output_tokens",
                                                                               "cache_creation_tokens", "cache_read_tokens"))
        steps = [step.get("to") for step in history if isinstance(step, dict)]
        rows.append({"task": dossier.name, "state": state.get("state"),
                     "risk": (DECLARED.search((dossier / "TASK.md").read_text(errors="replace")) or [None, None])[1] if (dossier / "TASK.md").is_file() else None,
                     "lane": "light" if (dossier / "TASK.md").is_file() and LANE.search((dossier / "TASK.md").read_text(errors="replace")) else None,
                     "days": days, "review_rounds": rounds, "findings": len(findings),
                     "review_cost_usd": round(cost, 4) if measured and math.isfinite(cost) else None, "review_tokens": tokens if measured else None,
                     "review_rounds_measured": measured,
                     "findings_open": sum(1 for f in findings if isinstance(f, dict) and f.get("disposition") == "open"),
                     "blocked": steps.count("blocked"), "changes_requested": steps.count("changes_requested"),
                     "escalated": steps.count("escalated")})
    return rows


def run_ci(repo, base_ref, evidence, tools_project, profile="python"):
    """The one sequence every CI host runs on a pull request (docs/08, docs/09), stopping at the first failure:
    the grade and the risk floor against the base branch, the task's design approval and review ledgers
    when the change is more than documentation, a record behind each measured claim, the consumer's channels and copies, then the
    language profile (`python`, or `go` for a Go consumer, ADR-016).
    The profile runs the pull request's tests, which can alter anything after them, so it is last."""
    import consumer  # pyright: ignore[reportMissingImports]
    if profile == "go":
        import go_profile as language  # pyright: ignore[reportMissingImports]
    elif profile == "python":
        import python_profile as language  # pyright: ignore[reportMissingImports]
    else:
        raise ValueError(f"unknown profile {profile!r}")

    code, line = check_grade(repo, base_ref)
    print(line)
    if code:
        return code
    task = head_task(repo)
    code, line = check_risk(repo, base_ref, "HEAD", task)
    print(line)
    if code:
        return code
    if task and risk_floor(changed_paths(repo, base_ref, "HEAD") or [], floor_rules())[0] != "low":
        problems = task_problems(repo, task, base_ref)
        print("\n".join([f"FAIL    task {task}: {problem}" for problem in problems]
                        or [f"PASS    task {task}: design approved and reviewed"]))
        if problems:
            return 1
    code, line = check_claims(repo, base_ref, "HEAD", task)
    print(line)
    if code:
        return code
    code, lines = consumer.check(repo)
    lines += [f"FAIL    consumer: {problem}" for problem in consumer.base_problems(repo, base_ref)]
    print("\n".join(lines))
    if code or any(line.startswith("FAIL") for line in lines):
        return 1
    # The profile runs the pull request's tests: no token the earlier steps used stays in their environment.
    for name in ("GH_TOKEN", "GITHUB_TOKEN", "AEK_KIT_TOKEN"):
        os.environ.pop(name, None)
    return language.run(repo, evidence, tools_project, task)
