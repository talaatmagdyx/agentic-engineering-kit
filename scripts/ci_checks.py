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
REVISION = re.compile(r"^kit_revision:\s*([0-9a-f]{40})\s*(?:#.*)?$", re.M)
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


def check_risk(repo, base, head, task_id=None, rules=None):
    names = git(repo, "diff-tree", "-r", "--name-only", "--no-renames", base, head)
    if names is None:
        return 1, f"BLOCKED risk floor: {base}..{head} is not a range of commits"
    floor, reasons = risk_floor([n for n in names.splitlines() if n], rules or floor_rules())
    note = f"risk floor {floor}" + (f" ({'; '.join(reasons[:5])})" if reasons else "")
    if not task_id:
        return 0, f"PASS    {note}; no task declared"
    task = git(repo, "cat-file", "blob", f"{head}:docs/tasks/{task_id}/TASK.md")
    declared = DECLARED.search(task or "")
    if not declared:
        return 1, f"FAIL    {note}; docs/tasks/{task_id}/TASK.md declares no risk class"
    if CLASSES.index(declared[1].lower()) < CLASSES.index(floor):
        return 1, f"FAIL    {note}; the task declares {declared[1].lower()}, lower than the floor"
    return 0, f"PASS    {note}; the task declares {declared[1].lower()}"


def rule_problems(rules):
    """What a GitHub default branch's rules lack for an enforced grade (docs/09): a pull request with a
    code owner's approval, a required status check, and no force push."""
    by_type = {r.get("type"): r.get("parameters") or {} for r in rules}
    problems = []
    review = by_type.get("pull_request")
    if review is None or (review.get("required_approving_review_count") or 0) < 1:
        problems.append("no rule requires an approving review")
    elif not review.get("require_code_owner_review"):
        problems.append("approvals do not require a code owner")
    if not (by_type.get("required_status_checks") or {}).get("required_status_checks"):
        problems.append("no rule requires a status check")
    if "non_fast_forward" not in by_type:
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
        return 1, f"FAIL    grade: aek.yaml on {base_ref} must declare adoption_grade once as enforced or advisory"
    revision = (REVISION.search(manifest) or [None, "none"])[1]
    if grades[0] == "advisory":
        return 0, f"PASS    grade advisory on {base_ref}, kit revision {revision}; the host enforces nothing (docs/09)"
    repository, branch = os.environ.get("GITHUB_REPOSITORY"), os.environ.get("AEK_DEFAULT_BRANCH", "main")
    if not repository:
        return 1, "FAIL    grade enforced, but the host's rules cannot be read here (GITHUB_REPOSITORY is unset)"
    rules = fetch_rules(repository, branch)
    if rules is None:
        return 1, f"FAIL    grade enforced, but the rules of {repository}@{branch} could not be read"
    problems = rule_problems(rules)
    if problems:
        return 1, f"FAIL    grade enforced, but {repository}@{branch}: {'; '.join(problems)}"
    return 0, f"PASS    grade enforced on {base_ref}, kit revision {revision}; the host's rules match"
