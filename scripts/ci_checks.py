"""CI host checks (docs/08, docs/09; B10-1, B10-2).

    verify.py --risk-floor BASE HEAD [--task ID] --target DIR
    verify.py --grade-check --base-ref REF --target DIR

The risk floor is the lowest class the changed paths allow, from the code-owned `profiles/risk-floor.toml`
of the kit revision in use; a task whose declared risk is lower fails. The grade check reads `aek.yaml` from
the base ref, never from the pull request, fails when no grade is declared, and, for a declared enforced
grade on GitHub, fails when the default branch's rules lack what that grade needs.
"""
import fnmatch
import json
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
DECLARED = re.compile(r"^- Risk:\s*(low|medium|high|critical)\b", re.M | re.I)


def git(repo, *args):
    result = subprocess.run(["git", *NO_HOOKS, "-C", str(repo), *args], capture_output=True, text=True)
    return result.stdout if result.returncode == 0 else None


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


def check_risk(repo, base, head, task_id=None, rules=None, report_only=False):
    """The task's class at HEAD must reach the path floor and the class the base already declared for it:
    a pull request can raise its own task's class, never lower it. With no task, a floor above low fails
    unless `report_only` (the kit's own CI, which has phases, not task dossiers)."""
    names = git(repo, "diff-tree", "-r", "--name-only", "--no-renames", base, head)
    if names is None:
        return 1, f"BLOCKED risk floor: {base}..{head} is not a range of commits"
    floor, reasons = risk_floor([n for n in names.splitlines() if n], rules or floor_rules())
    note = f"risk floor {floor}" + (f" ({'; '.join(reasons[:5])})" if reasons else "")
    if not task_id:
        if floor == "low" or report_only:
            return 0, f"PASS    {note}; no task declared" + (" (report only)" if report_only else "")
        return 1, f"FAIL    {note}; no task declared (docs/tasks/CURRENT), which a floor above low needs"
    declared = declared_class(repo, head, task_id)
    if not declared:
        return 1, f"FAIL    {note}; docs/tasks/{task_id}/TASK.md declares no risk class"
    # The base's own current task counts too, so renaming the task cannot drop the class the base declared.
    base_task = "".join((git(repo, "cat-file", "blob", f"{base}:docs/tasks/CURRENT") or "").split())
    for name in {task_id, base_task} - {""}:
        before = declared_class(repo, base, name)
        if before and CLASSES.index(before) > CLASSES.index(floor):
            floor, note = before, f"{note}; the base declares {before} for {name}"
    if CLASSES.index(declared) < CLASSES.index(floor):
        return 1, f"FAIL    {note}; the task declares {declared}, lower than {floor}"
    return 0, f"PASS    {note}; the task declares {declared}"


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


def run_ci(repo, base_ref, evidence, tools_project):
    """The one sequence every CI host runs on a pull request (docs/08, docs/09), stopping at the first failure:
    the grade and the risk floor against the base branch, every review ledger, the consumer's channels and
    copies, then the Python profile. The profile runs the pull request's tests, which can alter anything
    after them, so it is last."""
    import consumer  # pyright: ignore[reportMissingImports]
    import python_profile  # pyright: ignore[reportMissingImports]
    import review  # pyright: ignore[reportMissingImports]

    code, line = check_grade(repo, base_ref)
    print(line)
    if code:
        return code
    task = "".join((git(repo, "cat-file", "blob", "HEAD:docs/tasks/CURRENT") or "").split()) or None
    code, line = check_risk(repo, base_ref, "HEAD", task)
    print(line)
    if code:
        return code
    for ledger in sorted((repo / "docs" / "tasks").glob("*/FINDINGS*.json")):
        if review.check_ledger(repo, ledger):
            return 1
    code, lines = consumer.check(repo)
    lines += [f"FAIL    consumer: {problem}" for problem in consumer.base_problems(repo, base_ref)]
    print("\n".join(lines))
    if code or any(line.startswith("FAIL") for line in lines):
        return 1
    # The profile runs the pull request's tests: no token the earlier steps used stays in their environment.
    for name in ("GH_TOKEN", "GITHUB_TOKEN", "AEK_KIT_TOKEN"):
        os.environ.pop(name, None)
    return python_profile.run(repo, evidence, tools_project, task)
