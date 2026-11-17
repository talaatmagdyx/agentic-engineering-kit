"""Deterministic checks for the kit repository.

Usage: uv run python scripts/verify.py [--root PATH]

Exit code 0 when every check passes, 1 when any check fails. A check that cannot run
(for example a missing tool) fails; it is never reported as passing.
"""
import argparse
import datetime
import pathlib
import re
import shutil
import subprocess
import sys
import tomllib

EXCLUDED_DIRS = {".git", ".venv", "node_modules", "fixtures"}
LINK = re.compile(r"\]\(([^)\s#]+)(?:#[^)]*)?\)")
DOC_REF = re.compile(r"`(docs/[A-Za-z0-9_./-]+)`")


def markdown_files(root):
    return sorted(
        p for p in root.rglob("*.md") if not EXCLUDED_DIRS.intersection(p.relative_to(root).parts)
    )


def check_lint(root, files):
    tool = shutil.which("pymarkdown")
    if tool is None:
        return ["pymarkdown is not installed; run `uv sync --locked`"]
    config = root / ".pymarkdown.json"
    args = [tool] + (["--config", str(config)] if config.exists() else []) + ["scan"]
    result = subprocess.run(args + [str(f) for f in files], capture_output=True, text=True)
    if result.returncode == 0:
        return []
    return result.stdout.splitlines() or result.stderr.splitlines() or ["pymarkdown failed"]


def check_links(root, files):
    failures = []
    for path in files:
        for target in LINK.findall(path.read_text()):
            if target.startswith(("http://", "https://", "mailto:")):
                continue
            if not (path.parent / target).exists():
                failures.append(f"{path.relative_to(root)}: broken link {target}")
    return failures


def check_doc_refs(root, files):
    failures = []
    for path in files:
        for ref in set(DOC_REF.findall(path.read_text())):
            # `docs/09` names docs/09-installation.md, so a reference may be a prefix.
            if not list(root.glob(ref + "*")):
                failures.append(f"{path.relative_to(root)}: dangling reference `{ref}`")
    return failures


LOCK_FILE = "third-party.lock.toml"
LOCK_FIELDS = {
    "name": str, "source_url": str, "pin_type": str, "pin": str, "license": str, "status": str,
    "scope": str, "ships_hooks": bool, "ships_mcp": bool, "ships_mods": bool,
    "min_host_version": str, "owner": str, "last_evaluated": datetime.date,
}
STATUSES = {"adopted", "approved-pilot", "pilot", "reference", "deferred", "rejected"}
PIN_FORMATS = {"git-sha": re.compile(r"[0-9a-f]{40}"), "sha256": re.compile(r"[0-9a-f]{64}")}


def check_lock(root, _files):
    path = root / LOCK_FILE
    if not path.exists():
        return [f"{LOCK_FILE} is missing"]
    try:
        lock = tomllib.loads(path.read_text())
    except tomllib.TOMLDecodeError as error:
        return [f"{LOCK_FILE}: {error}"]
    if lock.get("schema_version") != 1:
        return [f"{LOCK_FILE}: schema_version must be 1"]
    failures, seen = [], set()
    for index, entry in enumerate(lock.get("upstream", [])):
        label = entry.get("name", f"entry {index}")
        for field, kind in LOCK_FIELDS.items():
            if not isinstance(entry.get(field), kind):
                failures.append(f"{label}: {field} missing or not {kind.__name__}")
        if label in seen:
            failures.append(f"{label}: duplicate entry")
        seen.add(label)
        if entry.get("status") not in STATUSES:
            failures.append(f"{label}: unknown status {entry.get('status')!r}")
        pin_type, pin = entry.get("pin_type"), entry.get("pin", "")
        if pin_type == "hosted-service":
            if pin or not str(entry.get("endpoint", "")).startswith("https://"):
                failures.append(f"{label}: a hosted service has no pin and an https endpoint")
        elif pin_type in PIN_FORMATS:
            if not PIN_FORMATS[pin_type].fullmatch(pin):
                failures.append(f"{label}: pin is not a valid {pin_type}")
        else:
            failures.append(f"{label}: unknown pin_type {pin_type!r}")
    if not seen:
        failures.append(f"{LOCK_FILE}: no [[upstream]] entries")
    return failures


GRADE = re.compile(r"^adoption_grade:\s*(\S+)\s*(?:#.*)?$", re.M)


def check_grade(root, _files):
    # ponytail: one-key line parse; switch to a YAML parser when aek.yaml grows nested keys.
    path = root / "aek.yaml"
    if not path.exists():
        return ["aek.yaml is missing, so the adoption grade is undeclared"]
    grades = GRADE.findall(path.read_text())
    if len(grades) != 1 or grades[0] not in {"enforced", "advisory"}:
        return [f"aek.yaml: adoption_grade must be declared once as enforced or advisory, found {grades}"]
    return []


CHECKS = [
    ("markdown lint", check_lint),
    ("relative links", check_links),
    ("docs references", check_doc_refs),
    ("third-party lock", check_lock),
    ("adoption grade", check_grade),
]


def run(root):
    files = markdown_files(root)
    failed = False
    for name, check in CHECKS:
        failures = check(root, files)
        print(f"{'FAIL' if failures else 'PASS'} {name}")
        for line in failures:
            print(f"  {line}")
        failed = failed or bool(failures)
    return 1 if failed else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Deterministic checks for the kit repository.")
    parser.add_argument("--root", type=pathlib.Path, default=pathlib.Path(__file__).resolve().parent.parent)
    sys.exit(run(parser.parse_args().root.resolve()))
