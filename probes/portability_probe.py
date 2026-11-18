"""Run the B12-3 portability probe (docs/phase-12/PHASE.md, "Expected outcomes for B12-3").

Usage: uv run --locked python -I probes/portability_probe.py WORKDIR KIT_REV

WORKDIR must be a new or empty directory. Builds a second, differently shaped project than
examples/python-service: a `src`-layout library with its tool configuration in pyproject.toml, no
dependencies, locked with `uv lock --offline`. Then Q1 installs the kit at KIT_REV and checks the channels,
Q2 runs the Python profile, Q3 runs it again with a SQL f-string planted. Needs gitleaks and osv-scanner on
PATH. Prints each step; the portability report is written from the evidence.
"""
import json
import pathlib
import subprocess
import sys

KIT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(KIT / "tests"), str(KIT / "scripts")]
import consumer  # noqa: E402  # pyright: ignore[reportMissingImports]
import test_python_profile as profile_fixtures  # noqa: E402  # pyright: ignore[reportMissingImports]

IDENT = ["-c", "user.name=t", "-c", "user.email=t@example.invalid"]
FILES = {
    "pyproject.toml": '[project]\nname = "textstats"\nversion = "0.1.0"\nrequires-python = ">=3.12"\ndependencies = []\n\n'
                      '[tool.ruff]\nline-length = 100\nsrc = ["src"]\n\n[tool.ruff.lint]\nselect = ["E", "F", "B", "S", "I"]\n'
                      '\n[tool.ruff.lint.per-file-ignores]\n"tests/*" = ["S101"]\n\n'
                      '[tool.basedpyright]\ninclude = ["src", "tests"]\nextraPaths = ["src"]\n\n'
                      '[tool.pytest.ini_options]\npythonpath = ["src"]\n',
    ".importlinter": "[importlinter]\nroot_package = textstats\n\n[importlinter:contract:layers]\nname = core does not import cli\n"
                     "type = forbidden\nsource_modules = textstats.core\nforbidden_modules = textstats.cli\n",
    "src/textstats/__init__.py": '"""Small text statistics."""\n',
    "src/textstats/core.py": '"""Word counts."""\n\n\ndef word_count(text: str) -> int:\n    return len(text.split())\n',
    "src/textstats/cli.py": '"""Command line."""\n\nimport sys\n\nfrom textstats.core import word_count\n\n\n'
                            'def main() -> None:\n    print(word_count(sys.stdin.read()))\n',
    "tests/test_core.py": 'from textstats.core import word_count\n\n\ndef test_word_count() -> None:\n'
                          '    assert word_count("a b  c") == 3\n',
}


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout.strip()


def main(work, rev):
    work = work.resolve()
    work.mkdir(parents=True, exist_ok=True)
    lib = work / "textstats"
    for name, text in FILES.items():
        (lib / name).parent.mkdir(parents=True, exist_ok=True)
        (lib / name).write_text(text)
    lock = subprocess.run(["uv", "lock", "--offline", "--project", str(lib)], capture_output=True, text=True)
    git(lib, "init", "-q")
    git(lib, "add", "-A")
    git(lib, *IDENT, "commit", "-qm", "library")
    steps = {"lock": {"exit": lock.returncode, "stderr": lock.stderr.strip()[-300:]}}

    code, lines = consumer.install(lib, rev, "acme")
    check_code, check_lines = consumer.check(lib)
    steps["Q1"] = {"install": [code, lines], "check": [check_code, check_lines]}
    git(lib, "add", "-A")
    git(lib, *IDENT, "commit", "-qm", "adopt the kit")

    result, statuses, records = profile_fixtures.run_profile(lib, work / "q2.json")
    steps["Q2"] = {"exit": result.returncode, "statuses": statuses,
                   "notes": {r["tool"]: r["notes"][-300:] for r in records if r["status"] != "pass"}}

    (lib / "src/textstats/report.py").write_text(
        'import sqlite3\n\n\ndef count(connection: sqlite3.Connection, table: str) -> int:\n'
        '    return connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]  # noqa: S608\n')
    git(lib, "add", "-A")
    git(lib, *IDENT, "commit", "-qm", "report query")
    result, statuses, records = profile_fixtures.run_profile(lib, work / "q3.json")
    steps["Q3"] = {"exit": result.returncode, "statuses": statuses}

    text = json.dumps({"kit_sha": git(KIT, "rev-parse", "HEAD"), "kit_rev_installed": rev, "steps": steps}, indent=2)
    (work / "evidence.json").write_text(text.replace(str(work), "<work>").replace(str(KIT), "<kit>") + "\n")
    print(json.dumps(steps, indent=1)[:4000])
    print(f"evidence: {work / 'evidence.json'}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    sys.exit(main(pathlib.Path(sys.argv[1]), sys.argv[2]))
