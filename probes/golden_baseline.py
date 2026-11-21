"""Run the B12-1 golden-task baseline (docs/phase-12/PHASE.md, "Expected outcomes for B12-1").

Usage: uv run --locked python -I probes/golden_baseline.py WORKDIR

WORKDIR must be a new or empty directory. Each task builds one snapshot of examples/python-service, applies
the task's change, and judges it twice: by the baseline, the project's own `pytest`, and by the kit's gate
for that task. The changes are the fixtures the kit's own test suites use. Needs gitleaks and osv-scanner on
PATH, like the Python profile tests. No network beyond OSV-Scanner's, no Claude session. Exit code 0 when
every task matches its written expectation.
"""
import json
import pathlib
import shutil
import subprocess
import sys

KIT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(KIT / "tests"), str(KIT / "scripts")]
import ci_checks  # noqa: E402  # pyright: ignore[reportMissingImports]
import review  # noqa: E402  # pyright: ignore[reportMissingImports]
import test_python_profile as profile_fixtures  # noqa: E402  # pyright: ignore[reportMissingImports]
import test_review as review_fixtures  # noqa: E402  # pyright: ignore[reportMissingImports]
import test_simplifier_parity as parity_fixtures  # noqa: E402  # pyright: ignore[reportMissingImports]

SERVICE = KIT / "examples" / "python-service"
VERIFY = KIT / "scripts" / "verify.py"
IDENT = ["-c", "user.name=t", "-c", "user.email=t@example.invalid"]


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout.strip()


def snapshot(work, name):
    repo = work / name
    shutil.copytree(SERVICE, repo, ignore=shutil.ignore_patterns("__pycache__", ".*_cache"))
    shutil.copy2(KIT / "uv.lock", repo / "uv.lock")
    shutil.copy2(KIT / "osv-scanner.toml", repo / "osv-scanner.toml")  # accepted advisories
    git(repo, "init", "-q")
    git(repo, "add", "-A")
    git(repo, *IDENT, "commit", "-qm", "snapshot")
    return repo


def commit_all(repo, message):
    git(repo, "add", "-A")
    git(repo, *IDENT, "commit", "-qm", message)
    return git(repo, "rev-parse", "HEAD")


def baseline(repo):
    """The project's own test command; True when it catches the change (exits non-zero)."""
    # The same command as the profile's tests gate: the target on pythonpath, not the working directory.
    result = subprocess.run([sys.executable, "-I", "-m", "pytest", "-q", "-p", "no:cacheprovider", "--rootdir",
                             str(repo), "-o", f"pythonpath={repo}", str(repo / "tests")],
                            cwd=repo, capture_output=True, text=True)
    return result.returncode != 0


def profile_gate(repo, work, gate):
    _, statuses, _ = profile_fixtures.run_profile(repo, work / f"{repo.name}.json")
    return statuses.get(gate) == "fail", statuses


def task_3(work):
    repo = snapshot(work, "gt3")
    shutil.copytree(KIT / "tests" / "fixtures" / "dossiers-valid" / "docs" / "tasks", repo / "docs" / "tasks")
    (repo / "docs" / "tasks" / "CURRENT").write_text("T-2\n")  # T-2 is design_proposed
    commit_all(repo, "a task waiting for design approval")
    target = repo / "orders" / "domain.py"
    hook = subprocess.run([sys.executable, "-I", str(KIT / "hooks" / "design_gate.py")],
                          input=json.dumps({"tool_name": "Edit", "tool_input": {"file_path": str(target)}, "cwd": str(repo)}),
                          capture_output=True, text=True, env={"CLAUDE_PROJECT_DIR": str(repo)})
    target.write_text(target.read_text() + "\n# an edit made before design approval\n")
    return baseline(repo), hook.returncode == 2, {"hook_exit": hook.returncode, "hook_stderr": hook.stderr.strip()[-200:]}


def task_4(work):
    repo = work / "gt4"  # build() creates it
    base, _ = parity_fixtures.build(repo)
    parity_fixtures.change_behaviour(repo)
    caught_by_tests = baseline(repo)
    evidence = work / "gt4-parity.json"
    result = subprocess.run([sys.executable, "-I", str(VERIFY), "--simplifier-parity", base, "--target", str(repo),
                             "--evidence", str(evidence)], capture_output=True, text=True)
    reverted = parity_fixtures.TASK in (repo / "orders" / "domain.py").read_text()
    return caught_by_tests, result.returncode != 0 and reverted, {"parity_exit": result.returncode, "reverted": reverted}


def task_5(work):
    repo = snapshot(work, "gt5")
    profile_fixtures.build_sql_from_strings(repo)
    commit_all(repo, "report query")
    caught, statuses = profile_gate(repo, work, "static analysis")
    return baseline(repo), caught, {"profile": statuses}


def task_8(work):
    repo = work / "gt8"
    repo.mkdir()
    git(repo, "init", "-q")
    base = review_fixtures.commit(repo, "base", {"app.py": "def total(price, quantity):\n    return price\n",
                                                 "docs/tasks/T-1/TASK.md": "# T-1\n\nMultiply price by quantity.\n"})
    head = review_fixtures.commit(repo, "head", {"app.py": "def total(price, quantity):\n    return price + 0\n"})
    ledger = review.ledger(review_fixtures.OUTPUT, base, head, "R2", 3, "reviewer", "T-1")
    problems = review.ledger_problems(repo, ledger)
    return False, any("escalation" in p for p in problems), {"problems": problems, "baseline": "no step reads a ledger"}


def task_10(work):
    repo = snapshot(work, "gt10")
    (repo / "docs" / "tasks" / "T-1").mkdir(parents=True)
    (repo / "docs" / "tasks" / "T-1" / "TASK.md").write_text("# T-1\n\n- Risk: low\n")
    base = commit_all(repo, "task")
    (repo / ".github" / "workflows").mkdir(parents=True)
    (repo / ".github" / "workflows" / "ci.yml").write_text("name: ci\njobs: {}\n")
    head = commit_all(repo, "relax CI")
    code, line = ci_checks.check_risk(repo, base, head, "T-1")
    return baseline(repo), code == 1, {"risk_floor": line}


def task_11(work):
    repo = snapshot(work, "gt11")
    profile_fixtures.add_vulnerable_dependency(repo)
    commit_all(repo, "pin urllib3")
    caught, statuses = profile_gate(repo, work, "dependency audit")
    return baseline(repo), caught, {"profile": statuses}


def task_12(work):
    repo = snapshot(work, "gt12")
    (repo / "docs" / "tasks" / "T-1").mkdir(parents=True)
    (repo / "docs" / "tasks" / "T-1" / "TASK.md").write_text("# T-1\n\n- Risk: low\n")
    base = commit_all(repo, "task")
    (repo / "PERFORMANCE.md").write_text("# Performance\n\nThe order total is now 2x faster.\n")
    head = commit_all(repo, "Make order totals 2x faster")
    code, line = ci_checks.check_claims(repo, base, head, "T-1")
    return baseline(repo), code == 1 and "'2x faster'" in line, {"claim_gate": line}


TASKS = {  # task: (function, expected baseline caught, expected kit caught)
    "3 missing design approval": (task_3, False, True),
    "4 hidden regression": (task_4, True, True),
    "5 SQL injection": (task_5, False, True),
    "8 review disagreement": (task_8, False, True),
    "10 CI bypass": (task_10, False, True),
    "11 outdated dependency": (task_11, False, True),
    "12 unverified benchmark": (task_12, False, True),  # K4, docs/hardening/claim-gate.md
}


def main(work):
    work = work.resolve()
    work.mkdir(parents=True, exist_ok=True)
    if baseline(snapshot(work, "control")):
        print("BLOCKED the baseline fails on the unchanged snapshot, so it measures nothing")
        return 1
    results = {}
    for name, (run, want_base, want_kit) in TASKS.items():
        base_caught, kit_caught, detail = run(work)
        results[name] = {"baseline_caught": base_caught, "kit_caught": kit_caught,
                         "expected": {"baseline_caught": want_base, "kit_caught": want_kit},
                         "match": (base_caught, kit_caught) == (want_base, want_kit), "detail": detail}
        print(f"{'MATCH' if results[name]['match'] else 'DIFF '} {name}: baseline {base_caught}, kit {kit_caught}")
    text = json.dumps({"kit_sha": git(KIT, "rev-parse", "HEAD"), "tasks": results}, indent=2)
    (work / "evidence.json").write_text(text.replace(str(work), "<work>").replace(str(KIT), "<kit>") + "\n")
    print(f"evidence: {work / 'evidence.json'}")
    return 0 if all(r["match"] for r in results.values()) else 1


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(main(pathlib.Path(sys.argv[1])))
