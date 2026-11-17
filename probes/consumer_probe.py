"""Run the Phase 11 consumer probe (docs/phase-11/PHASE.md, "Expected outcomes").

Usage: python3 -I probes/consumer_probe.py WORKDIR R1 R2

WORKDIR must be a new or empty directory. R1 and R2 are kit commits, R1 the older. Builds a throwaway
consumer repository and runs P1 to P10 with this checkout's scripts/consumer.py; the CI template's base
step (P7, P9) is run with bash exactly as written at R2. No network, no Claude session. Exit code 0 when
every step matches its expectation.
"""
import json
import os
import pathlib
import re
import subprocess
import sys

KIT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KIT / "scripts"))
import consumer  # noqa: E402  # pyright: ignore[reportMissingImports]

SETTINGS, WORKFLOW = ".claude/settings.json", ".github/workflows/aek-verify.yml"
IDENT = ["-c", "user.name=probe", "-c", "user.email=probe@example.invalid", *consumer.NO_HOOKS]


def git(repo, *args):
    return subprocess.run(["git", *IDENT, "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout


def tests_pass(repo):
    return subprocess.run([sys.executable, "-I", "-m", "unittest", "discover", "-s", str(repo)], cwd=repo,
                          capture_output=True).returncode == 0


def base_step(r2):
    """The template's base step, as R2 ships it."""
    text = consumer.git_blob(KIT, r2, "templates/ci/github-verify.yml").decode()
    block = text.split("- name: Kit revision and task from the base branch", 1)[1].split("run: |\n", 1)[1]
    lines = []
    for line in block.splitlines():
        if line.strip() and not line.startswith(" " * 10):
            break
        lines.append(line[10:])
    return "\n".join(lines) + "\n"


def run_step(repo, script, work):
    out = work / "github-output"
    out.write_text("")
    env = {"PATH": os.environ["PATH"], "HOME": str(work), "BASE_REF": "main", "GITHUB_OUTPUT": str(out),
           "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1"}
    result = subprocess.run(["bash", "-e", "-c", script], cwd=repo, env=env, capture_output=True, text=True)
    return result.returncode, result.stderr.strip(), dict(line.split("=", 1) for line in out.read_text().split())


def main(work, r1, r2):
    work = work.resolve()
    work.mkdir(parents=True, exist_ok=True)
    r1, r2 = consumer.resolve(KIT, r1), consumer.resolve(KIT, r2)
    app = work / "app"
    app.mkdir()
    git(app, "init", "-q", "-b", "main")
    (app / "calc.py").write_text("def add(a, b):\n    return a + b\n")
    (app / "test_calc.py").write_text("import unittest\nimport calc\n\n\nclass T(unittest.TestCase):\n"
                                      "    def test_add(self):\n        self.assertEqual(calc.add(2, 3), 5)\n")
    git(app, "add", "-A")
    git(app, "commit", "-qm", "app")
    app_files = sorted(p.name for p in app.iterdir() if p.is_file())
    steps = {}

    def record(name, expected, observed, ok):
        steps[name] = {"expected": expected, "observed": observed, "match": bool(ok)}

    record("P1", "tests pass", tests_pass(app), tests_pass(app))

    (app / WORKFLOW).parent.mkdir(parents=True)
    (app / WORKFLOW).write_text("# the consumer's own workflow\n")
    code, lines = consumer.install(app, r1, "acme")
    ref = json.loads((app / SETTINGS).read_text())["extraKnownMarketplaces"]["aek"]["source"]["ref"]
    manifest = (app / "aek.yaml").read_text()
    record("P2", "settings ref R1; existing workflow untouched and reported; aek_revision R1, no grade", lines,
           code == 0 and ref == r1 and (app / WORKFLOW).read_text() == "# the consumer's own workflow\n"
           and f"REPORT  {WORKFLOW}: exists and is not a kit copy; skipped" in lines
           and f"aek_revision: {r1}" in manifest and not re.search(r"(?m)^adoption_grade:", manifest))

    code, lines = consumer.check(app)
    record("P3", "fail on the workflow only, the consumer's own file; channels agree on R1", lines,
           code == 1 and len(lines) == 1 and WORKFLOW in lines[0] and "the consumer's own" in lines[0])

    settings_before = (app / SETTINGS).read_bytes()
    (app / WORKFLOW).unlink()
    code, lines = consumer.install(app, r1)
    stamps = json.loads((app / "aek.copies.json").read_text())["copies"]
    check_code, check_lines = consumer.check(app)
    record("P4", "workflow written, stamped, checks out acme/...; settings unchanged; check passes",
           [lines, check_lines], code == 0 and WORKFLOW in stamps and (app / SETTINGS).read_bytes() == settings_before
           and "repository: acme/agentic-engineering-kit" in (app / WORKFLOW).read_text()
           and check_code == 0 and r1 in check_lines[0])

    (app / SETTINGS).write_bytes(settings_before.replace(r1.encode(), b"0" * 40))
    code, lines = consumer.check(app)
    record("P5", "fail: channels differ and settings drifted", lines,
           code == 1 and any("the channels differ" in x for x in lines) and any(f"{SETTINGS}: not the kit's copy" in x for x in lines))
    (app / SETTINGS).write_bytes(settings_before)

    git(app, "add", "-A")
    git(app, "commit", "-qm", "adopt the kit at R1")
    git(app, "checkout", "-q", "-b", "upgrade")
    workflow_r1 = (app / WORKFLOW).read_bytes()
    (app / WORKFLOW).write_bytes(workflow_r1 + b"# a local edit\n")
    code, lines = consumer.install(app, r2)
    check_code, check_lines = consumer.check(app)
    ref = json.loads((app / SETTINGS).read_text())["extraKnownMarketplaces"]["aek"]["source"]["ref"]
    first = code == 1 and f"REPORT  {WORKFLOW}: changed since it was copied; left for a human" in lines \
        and ref == r2 and f"aek_revision: {r2}" in (app / "aek.yaml").read_text() and check_code == 1
    (app / WORKFLOW).write_bytes(workflow_r1)
    code, lines2 = consumer.install(app, r2)
    check_code, check_lines2 = consumer.check(app)
    record("P6", "modified workflow reported and the check fails; restored, the upgrade passes with R2",
           [lines, check_lines, lines2, check_lines2], first and code == 0 and check_code == 0 and r2 in check_lines2[0])
    git(app, "add", "-A")
    git(app, "commit", "-qm", "upgrade the kit to R2")

    git(app, "update-ref", "refs/remotes/origin/main", "main")
    script = base_step(r2)
    code, err, outputs = run_step(app, script, work)
    record("P7", "the base step reads R1 from main", {"exit": code, "outputs": outputs, "stderr": err},
           code == 0 and outputs.get("revision") == r1)

    code, lines = consumer.install(app, r1)
    check_code, check_lines = consumer.check(app)
    record("P8", "rollback: everything back at R1, check passes", [lines, check_lines],
           code == 0 and check_code == 0 and r1 in check_lines[0]
           and (app / WORKFLOW).read_bytes() == workflow_r1 and (app / SETTINGS).read_bytes() == settings_before)

    fresh = work / "fresh"
    fresh.mkdir()
    git(fresh, "init", "-q", "-b", "main")
    (fresh / "calc.py").write_text("x = 1\n")
    git(fresh, "add", "-A")
    git(fresh, "commit", "-qm", "app")
    git(fresh, "update-ref", "refs/remotes/origin/main", "main")
    git(fresh, "checkout", "-q", "-b", "adopt")
    consumer.install(fresh, r2, "acme")
    git(fresh, "add", "-A")
    git(fresh, "commit", "-qm", "adopt")
    code, err, outputs = run_step(fresh, script, work)
    record("P9", "non-zero, 'first adoption needs human review'", {"exit": code, "stderr": err},
           code != 0 and "first adoption needs human review" in err and "revision" not in outputs)

    code, lines = consumer.uninstall(app)
    left = sorted(p.relative_to(app).as_posix() for p in app.rglob("*") if p.is_file() and ".git" not in p.parts
                  and "__pycache__" not in p.parts)
    record("P10", "kit files gone, application unchanged, tests pass", {"lines": lines, "left": left},
           code == 0 and left == app_files and tests_pass(app))

    evidence = {"r1": r1, "r2": r2, "steps": steps}
    (work / "evidence.json").write_text(json.dumps(evidence, indent=2).replace(str(work), "<work>") + "\n")
    for name, step in steps.items():
        print(f"{'MATCH' if step['match'] else 'DIFF '} {name}")
    print(f"evidence: {work / 'evidence.json'}")
    return 0 if all(s["match"] for s in steps.values()) else 1


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    sys.exit(main(pathlib.Path(sys.argv[1]), sys.argv[2], sys.argv[3]))
