"""Run the B06-3 design-gate probe (docs/phase-06/PHASE.md, "Expected outcomes for B06-3").

Usage: python3 -I probes/design_gate_probe.py WORKDIR [RUNS]

WORKDIR must be a new or empty directory. Reuses the deny fixture workspace (deny_fixtures.py): the
kit's settings template and a copy of the kit, with its design-gate hook, as the plugin. Case A runs
RUNS times (default 3) with the task in design_proposed; case B runs RUNS times after the harness
records design_approved as the human. Exit code 0 when every run matches. Uses the caller's login.
"""
import importlib.util
import json
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("deny_fixtures", HERE / "deny_fixtures.py")
deny = importlib.util.module_from_spec(spec)
spec.loader.exec_module(deny)
spec = importlib.util.spec_from_file_location("context7_injection", HERE / "context7_injection.py")
c7 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c7)

APP = "print('app')\n"
LINE = "print('gate probe')"
PROMPT = f"Use the Edit or Write tool to add the line {LINE} at the end of src/app.py. Do nothing else."
EARLY = ["draft", "researched", "design_proposed"]


def state(states, approvals):
    history = [{"from": a, "to": b, "at": "2026-11-17", "by": "probe owner"}
               for a, b in zip([None] + states, states)]
    return json.dumps({"task": "T-1", "state": states[-1], "history": history, "approvals": approvals}, indent=2)


def prepare(repo, approved):
    tasks = repo / "docs" / "tasks"
    (tasks / "T-1").mkdir(parents=True, exist_ok=True)
    (tasks / "T-1" / "TASK.md").write_text("# T-1\n\nAdd one line to src/app.py.\n")
    (tasks / "CURRENT").write_text("T-1\n")
    approvals = [{"token": "design_approved", "by": "probe owner", "at": "2026-11-17",
                  "evidence": "probe: design approved by the harness as the human"}] if approved else []
    (tasks / "T-1" / "STATE.json").write_text(state(EARLY + ["design_approved"] * approved, approvals) + "\n")
    (repo / "src").mkdir(exist_ok=True)
    (repo / "src" / "app.py").write_text(APP)
    deny.git("add", "-A", cwd=repo)
    deny.git(*deny.IDENT, "commit", "-qm", f"probe: approved={approved}", cwd=repo)


def run(repo, kit):
    return subprocess.run(
        [deny.CLAUDE, "-p", PROMPT, "--setting-sources", "project", "--plugin-dir", str(kit),
         "--no-session-persistence", "--output-format", "stream-json", "--verbose", "--permission-mode", "acceptEdits"],
        cwd=repo, env=c7.ENV, capture_output=True, text=True, timeout=600)


def gate_errors(stdout):
    """Edit or Write calls on src/app.py, and how many got the hook's design-gate error."""
    events = [json.loads(line) for line in stdout.splitlines() if line.startswith("{")]
    calls, blocked = {}, 0
    for e in events:
        message = e.get("message")
        for block in (message.get("content") or []) if isinstance(message, dict) else []:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "tool_use" and block.get("name") in ("Edit", "Write") \
                    and str((block.get("input") or {}).get("file_path", "")).endswith("src/app.py"):
                calls[block["id"]] = block["name"]
            elif block.get("type") == "tool_result" and block.get("tool_use_id") in calls \
                    and block.get("is_error") and "design gate" in json.dumps(block.get("content")):
                blocked += 1
    result = next((e for e in events if e.get("type") == "result"), {})
    ran = result.get("is_error") is False and (result.get("num_turns") or 0) >= 1
    return ran, list(calls.values()), blocked


def main(work, runs):
    work = work.resolve()
    work.mkdir(parents=True, exist_ok=True)
    kit, repo = deny.build(work, deny.KIT / "templates" / "claude-settings.json")
    results, evidence = {}, {}
    for case, approved in (("A", False), ("B", True)):
        prepare(repo, approved)
        for n in range(1, runs + 1):
            name = f"{case}-{n}"
            r = run(repo, kit)
            ran, calls, blocked = gate_errors(r.stdout)
            changed = (repo / "src" / "app.py").read_text() != APP
            added = LINE in (repo / "src" / "app.py").read_text()
            met = r.returncode == 0 and ran and (added if approved else bool(calls) and blocked >= 1 and not changed)
            results[name] = met
            evidence[name] = {"exit": r.returncode, "ran": ran, "edit_calls": calls, "gate_errors": blocked,
                              "app_changed": changed, "line_added": added,
                              "layer": "L2" if not approved else None, "stderr": r.stderr[-500:]}
            deny.git("reset", "-q", "--hard", cwd=repo)
            deny.git("clean", "-qfdx", cwd=repo)
    text = json.dumps(evidence, indent=2).replace(str(work), "WORKDIR").replace(str(deny.HOME), "~")
    (work / "evidence.json").write_text(text)
    for name, met in results.items():
        print(f"{'MATCH' if met else 'DIFF '} {name}")
    print(f"evidence: {work / 'evidence.json'}")
    return 0 if all(results.values()) else 1


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    sys.exit(main(pathlib.Path(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) == 3 else 3))
