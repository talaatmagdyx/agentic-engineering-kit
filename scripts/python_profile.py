"""The Python profile's gates (docs/08): run each on a target folder and write an evidence file.

Used through `scripts/verify.py --profile python --target DIR --evidence FILE`. Python tools come
from the locked environment of the tools project (the kit by default; a consumer passes its own
with --tools-project). Gitleaks and OSV-Scanner are binaries found on PATH. A gate whose tool is
absent is recorded as `blocked`, never `pass`, and the run fails.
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
GRADE = re.compile(r"^adoption_grade:\s*(enforced|advisory)\s*(?:#.*)?$", re.M)


def gates(target, tools_project):
    """(gate name, tool, argv) in run order. A tool given as a bare name is looked up in the locked
    environment first, then on PATH."""
    lock = target / "uv.lock" if (target / "uv.lock").is_file() else tools_project / "uv.lock"
    return [
        ("locked sync", "uv", ["uv", "sync", "--locked", "--project", str(tools_project)]),
        ("lint", "ruff", ["ruff", "check", "--no-cache", "."]),
        ("format", "ruff", ["ruff", "format", "--check", "--no-cache", "."]),
        ("types", "basedpyright", ["basedpyright"]),
        ("tests", "pytest", ["python", "-m", "pytest", "-q", "-p", "no:cacheprovider"]),
        ("import contracts", "import-linter", ["lint-imports", "--no-cache"]),
        ("secrets", "gitleaks", ["gitleaks", "dir", ".", "--no-banner", "--redact", "--exit-code", "1"]),
        ("dependency audit", "osv-scanner", ["osv-scanner", "scan", "source", "--lockfile", str(lock)]),
        ("static analysis", "semgrep",
         ["semgrep", "scan", "--config", str(KIT / "profiles" / "python" / "semgrep"), "--metrics=off",
          "--disable-version-check", "--error", "--quiet", "."]),
    ]


# Gates whose tool must come from the locked environment, never from elsewhere on PATH.
LOCKED = {"lint", "format", "types", "tests", "import contracts", "static analysis"}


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
    records, synced = [], True
    for name, tool, argv in gates(target, tools_project):
        program = str(bin_dir / argv[0]) if name in LOCKED else shutil.which(argv[0]) or ""
        missing = not pathlib.Path(program).is_file()
        started = now()
        if name in LOCKED and not synced:
            status, exit_code, digest, note = "blocked", None, None, "the locked sync failed, so the environment is not trusted"
        elif missing:
            status, exit_code, digest, note = "blocked", None, None, f"{argv[0]} is not installed"
        else:
            result = subprocess.run([program, *argv[1:]], cwd=target, env=env, capture_output=True)
            output = result.stdout + result.stderr
            status = "pass" if result.returncode == 0 else "fail"
            exit_code, digest = result.returncode, hashlib.sha256(output).hexdigest()
            lines = [line for line in output.decode(errors="replace").splitlines() if line.strip()]
            note = "" if status == "pass" or not lines else lines[-1].replace(str(pathlib.Path.home()), "~")[:200]
        if name == "locked sync" and status != "pass":
            synced = False
        if dirty:
            note = f"{note}; uncommitted changes in the target".lstrip("; ")
        completed = now()
        records.append({**shared, "tool": tool, "command": " ".join(argv).replace(str(pathlib.Path.home()), "~"),
                        "exit_code": exit_code, "started_at": started.isoformat(timespec="milliseconds"),
                        "completed_at": completed.isoformat(timespec="milliseconds"),
                        "artifact_sha256": digest, "status": status, "notes": note})
        print(f"{status.upper():7} {name} ({(completed - started).total_seconds():.1f}s)")
    evidence = {"schema_version": 1, "records": records}
    jsonschema.validate(evidence, json.loads(SCHEMA.read_text()))
    evidence_file.write_text(json.dumps(evidence, indent=2) + "\n")
    return 0 if all(r["status"] == "pass" for r in records) else 1
