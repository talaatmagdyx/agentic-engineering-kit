"""Deterministic checks for the kit repository.

Usage: uv run python scripts/verify.py [--root PATH]

Exit code 0 when every check passes, 1 when any check fails. A check that cannot run
(for example a missing tool) fails; it is never reported as passing.
"""
import argparse
import pathlib
import re
import shutil
import subprocess
import sys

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


CHECKS = [("markdown lint", check_lint), ("relative links", check_links), ("docs references", check_doc_refs)]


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
