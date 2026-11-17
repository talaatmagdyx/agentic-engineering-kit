"""The Python profile's gates (docs/08): run each on a target folder and write an evidence file.

Used through `scripts/verify.py --profile python --target DIR --evidence FILE`. Python tools come
from the locked environment of the tools project (the kit by default; a consumer passes its own
with --tools-project). Gitleaks and OSV-Scanner are binaries found on PATH. A gate whose tool is
absent is recorded as `blocked`, never `pass`, and the run fails. So is a gate with nothing to check:
a target with no Python files, or no `uv.lock` at or above it.
"""
import datetime
import hashlib
import json
import os
import pathlib
import platform
import re
import shutil
import subprocess

import jsonschema

KIT = pathlib.Path(__file__).resolve().parent.parent
SCHEMA = KIT / "schemas" / "evidence.schema.json"
# As GRADE in verify.py, which this module cannot import: verify.py runs as __main__ and loads this lazily.
GRADE = re.compile(r"^adoption_grade:\s*(enforced|advisory)\s*(?:#.*)?$", re.M)
HOME = str(pathlib.Path.home())


def gates(target, tools_project):
    """(gate name, tool, argv, locked) in run order. A locked gate's program must come from the tools
    project's locked environment, never from elsewhere on PATH."""
    # The lock that governs the target: its own, or the nearest one above it. Never another project's.
    lock = next((d / "uv.lock" for d in (target, *target.parents) if (d / "uv.lock").is_file()), target / "uv.lock")
    return [
        ("locked sync", "uv", ["uv", "sync", "--locked", "--project", str(tools_project)], False),
        ("lint", "ruff", ["ruff", "check", "--no-cache", "."], True),
        ("format", "ruff", ["ruff", "format", "--check", "--no-cache", "."], True),
        ("types", "basedpyright", ["basedpyright"], True),
        ("import contracts", "import-linter", ["lint-imports", "--no-cache"], True),
        ("secrets", "gitleaks", ["gitleaks", "dir", ".", "--no-banner", "--redact", "--exit-code", "1"], False),
        ("dependency audit", "osv-scanner", ["osv-scanner", "scan", "source", "--lockfile", str(lock)], False),
        ("static analysis", "semgrep",
         ["semgrep", "scan", "--config", str(KIT / "profiles" / "python" / "semgrep"), "--metrics=off",
          "--disable-version-check", "--error", "--quiet", "."], True),
        # Last, because tests run the target's own code, which could tamper with a later gate's tool.
        # The locked entry point, not `python -m pytest`: -m would put the target first on the import
        # path, where a `pytest.py` replaces pytest. The target is added once pytest is running.
        ("tests", "pytest",
         ["pytest", "-q", "-p", "no:cacheprovider", "--rootdir", str(target), "-o", f"pythonpath={target}"], True),
    ]


def redact(text):
    return text.replace(HOME, "~")


def now():
    return datetime.datetime.now(datetime.timezone.utc)


def git(target, *args):
    result = subprocess.run(["git", "-C", str(target), *args], capture_output=True, text=True)
    return result.stdout.strip() if result.returncode == 0 else None


def context(target, task_id):
    """The fields every record of one run shares."""
    top = git(target, "rev-parse", "--show-toplevel")
    grade_file = pathlib.Path(top) / "aek.yaml" if top else target / "aek.yaml"
    grades = GRADE.findall(grade_file.read_text()) if grade_file.is_file() else []
    uv = subprocess.run(["uv", "--version"], capture_output=True, text=True).stdout.strip() if shutil.which("uv") else "uv absent"
    return {
        "schema_version": 1,
        "task_id": task_id,
        "repo": pathlib.Path(top).name if top else target.name,
        "commit_sha": git(target, "rev-parse", "HEAD"),
        "runner": "ci" if os.environ.get("CI") else "local",
        "environment": f"{platform.system()} {platform.machine()}; Python {platform.python_version()}; {uv}",
        "adoption_grade": grades[0] if len(grades) == 1 else "undeclared",
        "profile": "python",
    }


def run(target, evidence_file, tools_project=KIT, task_id=None):
    target, tools_project = target.resolve(), tools_project.resolve()
    bin_dir = tools_project / ".venv" / "bin"
    # The locked environment goes first on PATH: Semgrep's launcher runs whichever `pysemgrep` it finds there.
    env = {**os.environ, "PATH": f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}",
           "SEMGREP_ENABLE_VERSION_CHECK": "0", "PYTHONDONTWRITEBYTECODE": "1"}
    shared = context(target, task_id)
    dirty = bool(git(target, "status", "--porcelain", "--", "."))
    has_python = any(".venv" not in path.parts for path in target.rglob("*.py"))
    records = []
    for name, tool, argv, locked in gates(target, tools_project):
        program = str(bin_dir / argv[0]) if locked else shutil.which(argv[0]) or ""
        started = now()
        exit_code = digest = None
        if locked and records[0]["status"] != "pass":
            status, note = "blocked", "the locked sync failed, so the environment is not trusted"
        elif locked and not has_python:
            status, note = "blocked", "the target has no Python files, so there is nothing to check"
        elif tool == "osv-scanner" and not pathlib.Path(argv[-1]).is_file():
            status, note = "blocked", "no uv.lock at or above the target, so there is nothing to audit"
        elif not pathlib.Path(program).is_file():
            status, note = "blocked", f"{argv[0]} is not installed"
        else:
            result = subprocess.run([program, *argv[1:]], cwd=target, env=env, capture_output=True)
            output = result.stdout + result.stderr
            status = "pass" if result.returncode == 0 else "fail"
            exit_code, digest = result.returncode, hashlib.sha256(output).hexdigest()
            lines = [line for line in output.decode(errors="replace").splitlines() if line.strip()]
            note = "" if status == "pass" or not lines else redact(lines[-1])[:200]
        if dirty:
            note = "; ".join(filter(None, [note, "uncommitted changes in the target"]))
        completed = now()
        records.append({**shared, "tool": tool, "command": redact(" ".join(argv)),
                        "exit_code": exit_code, "started_at": started.isoformat(timespec="milliseconds"),
                        "completed_at": completed.isoformat(timespec="milliseconds"),
                        "artifact_sha256": digest, "status": status, "notes": note})
        print(f"{status.upper():7} {name} ({(completed - started).total_seconds():.1f}s)")
    evidence = {"schema_version": 1, "records": records}
    jsonschema.validate(evidence, json.loads(SCHEMA.read_text()))
    evidence_file.write_text(json.dumps(evidence, indent=2) + "\n")
    return 0 if all(r["status"] == "pass" for r in records) else 1
