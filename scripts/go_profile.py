"""The Go profile's gates (ADR-016): run each on a target folder and write an evidence file.

Used through `scripts/verify.py --profile go --target DIR --evidence FILE`. The Go toolchain (`go`, `gofmt`),
Gitleaks and OSV-Scanner are found on PATH; Gitleaks and OSV-Scanner must be the versions pinned in
`profiles/go/tools.toml`. The evidence and the rules are the Python profile's: a gate whose tool is absent is
`blocked`, never `pass`, and so is a gate with nothing to check (no go.mod, no Go file, no test file, or code in
a nested module that `./...` would not reach); the run fails unless every gate passes. A go.mod that names no
requirement leaves the dependency audit `nothing_to_audit`, which passes.

In scope are the `.go` files git tracks or would track in the target (all of them outside git), each named to
gofmt as `./name`, so no default exclusion can leave a file unformatted and no name is read as an option.
The gates run with GOTOOLCHAIN=local: a go.mod can ask for a newer Go, and then the gate fails, but it cannot
make the gate download and run another toolchain. The test gate runs the target's code, so it runs last.
"""
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import tempfile
import tomllib

import jsonschema

import python_profile as base

KIT, SCHEMA, OK = base.KIT, base.SCHEMA, base.OK
PINS = {t["name"]: t for t in tomllib.loads((KIT / "profiles" / "go" / "tools.toml").read_text())["tool"]}
REQUIRE = re.compile(r"^\s*require\b", re.M)


def pin_problem(tool, program):
    """Why a PATH tool is not the pinned one, or None. A tool with no pin (go, gofmt) is not checked."""
    pin = PINS.get(tool)
    if not pin:
        return None
    found = base.found_version(program, pin)
    if found != pin["version"]:
        return f"{tool} is {found or 'an unknown version'}, not the pinned {pin['version']}; run verify.py --preflight --profile go"
    return None


def preflight():
    """(code, lines): each pinned PATH tool, the version found and where to get the pinned one. Installs nothing."""
    lines, code = [], 0
    for name, pin in PINS.items():
        program = shutil.which(name)
        problem = f"{name} is not installed" if not program else pin_problem(name, program)
        if problem:
            code = 1
            lines.append(f"BLOCKED {problem.split(';')[0]}")
            lines.append(f"        install {name} {pin['version']} from {pin['releases']} and put it on PATH")
        else:
            lines.append(f"PASS    {name} {pin['version']}")
    return code, lines


def nothing_to_audit(go_mod):
    """Whether a go.mod names no requirement, so OSV-Scanner has no module to look up."""
    text = re.sub(r"//.*", "", go_mod.read_text(errors="replace"))
    return not REQUIRE.search(text)


def in_scope(target, pattern):
    """The target's files matching `pattern` (`*.go`, `go.mod`), as `./`-prefixed paths: what git tracks or would
    track, or every file outside git."""
    listed = subprocess.run(["git", *base.NO_HOOKS, "-C", str(target), "ls-files", "-z", "--cached", "--others",
                             "--exclude-standard", "--", pattern, f"**/{pattern}"], capture_output=True, text=True,
                            errors="surrogateescape")
    if listed.returncode == 0:
        names = {name for name in listed.stdout.split("\0") if name and (target / name).is_file()}
    else:
        names = {str(p.relative_to(target)) for p in target.rglob(pattern) if ".git" not in p.relative_to(target).parts}
    return sorted(f"./{name}" for name in names)


def go_version(env):
    """The Go version the gates run with, for the evidence; run outside the target, whose go.mod cannot change it."""
    if not shutil.which("go"):
        return "go absent"
    with tempfile.TemporaryDirectory() as tmp:
        out = subprocess.run(["go", "env", "GOVERSION"], cwd=tmp, env=env, capture_output=True, text=True)
    return out.stdout.strip() or "go version unknown"


def gates(target, files):
    """(gate name, tool, argv) in run order. The tests run the target's code, so they come last."""
    return [
        # -d as well as -l: gofmt -l exits 0 when it lists a file; with -d it exits 1 and shows the change.
        ("format", "gofmt", ["gofmt", "-l", "-d", *files]),
        ("vet", "go", ["go", "vet", "./..."]),
        ("secrets", "gitleaks", ["gitleaks", "stdin", "--no-banner", "--no-color", "--redact", "--exit-code", "1"]),
        ("dependency audit", "osv-scanner", ["osv-scanner", "scan", "source", "--lockfile", str(target / "go.mod")]),
        ("tests", "go", ["go", "test", "-race", "-count=1", "./..."]),
    ]


def run(target, evidence_file, tools_project=KIT, task_id=None):
    """Run the gates on `target` and write the evidence. `tools_project` is accepted for the profile interface;
    the Go profile installs nothing from it."""
    target = target.resolve()
    env = {**os.environ, "GOTOOLCHAIN": "local"}
    shared = {**base.context(target, task_id), "profile": "go"}
    shared["environment"] += f"; {go_version(env)}"
    dirty = bool(base.git(target, "status", "--porcelain", "--", "."))
    files = in_scope(target, "*.go")
    tests = [name for name in files if name.endswith("_test.go")]
    # The go command itself skips testdata/ and folders named with a leading `.` or `_`, so a go.mod there hides nothing.
    nested = [name for name in in_scope(target, "go.mod") if name != "./go.mod"
              and not any(part == "testdata" or part[0] in "._" for part in pathlib.PurePosixPath(name[2:]).parts[:-1])]
    has_mod = (target / "go.mod").is_file()
    stream, streamed = base.text_in_scope(target)
    scratch = tempfile.TemporaryDirectory()
    folders = [(target, "<target>"), (KIT, "<kit>"), (pathlib.Path(tempfile.gettempdir()).resolve(), "<tmp>")]
    records = []
    for name, tool, argv in gates(target, files):
        program = shutil.which(argv[0]) or ""
        started = base.now()
        exit_code = digest = None
        shown_output = ""
        if tool != "gitleaks" and not has_mod:
            status, note = "blocked", "the target has no go.mod, so it is not a Go module and there is nothing to check"
        elif tool in ("gofmt", "go") and not files:
            status, note = "blocked", "the target has no Go files, so there is nothing to check"
        elif tool == "go" and nested:
            status, note = "blocked", f"./... does not reach nested modules, so their code would go unchecked: {', '.join(nested)}"
        elif name == "tests" and not tests:
            status, note = "blocked", "the target has no _test.go file, so there is nothing to test"
        elif tool == "osv-scanner" and nothing_to_audit(target / "go.mod"):
            status, note = "nothing_to_audit", "go.mod names no requirement, so there is no module to look up"
        elif tool == "gitleaks" and not streamed:
            status, note = "blocked", "the target has no files, so there is nothing to scan"
        elif not program:
            status, note = "blocked", f"{argv[0]} is not installed" + ("; run verify.py --preflight --profile go" if tool in PINS else "")
        elif wrong := pin_problem(tool, program):
            status, note = "blocked", wrong
        else:
            # Gitleaks reads the stream from a folder outside the target, so no target config applies.
            result = subprocess.run([program, *argv[1:]], cwd=scratch.name if tool == "gitleaks" else target, env=env,
                                    capture_output=True, input=stream if tool == "gitleaks" else None)
            output = result.stdout + result.stderr
            status = "pass" if result.returncode == 0 else "fail"
            shown_output = "" if status == "pass" else base.tail(output, folders)
            exit_code, digest = result.returncode, hashlib.sha256(output).hexdigest()
            lines = [line for line in output.decode(errors="replace").splitlines() if line.strip()]
            note = "" if status == "pass" or not lines else base.redact(lines[-1], *folders)[:200]
            if tool == "gofmt" and status == "pass" and result.stdout.strip():
                status, exit_code = "blocked", None
                note = "gofmt listed files to reformat but exited 0, so the result cannot be recorded"
                shown_output = base.tail(output, folders)
            elif tool == "gitleaks" and int((base.SCANNED.search(output) or [0, b"0"])[1]) < len(stream):
                status, exit_code = "blocked", None
                note = f"gitleaks scanned less than the {len(stream)} bytes it was given (exit {result.returncode})"
            elif (tool == "osv-scanner" and result.returncode >= 127
                  and re.search(rb"tls: failed to verify certificate: x509:", output)):
                status, exit_code = "blocked", None
                note = ("the advisory database could not be reached (TLS could not be verified, as in Claude Code's "
                        "macOS sandbox): run the dependency audit outside the sandbox; CI always runs it")
        if dirty:
            note = "; ".join(filter(None, [note, "uncommitted changes in the target"]))
        completed = base.now()
        listed = [arg for arg in argv if arg in files]
        shown = [arg for arg in argv if arg not in files] + ([f"<{len(listed)} files>"] if listed else [])
        shown += [f"< <{streamed} files>"] if tool == "gitleaks" else []
        records.append({**shared, "tool": tool, "command": base.redact(" ".join(shown), *folders),
                        "exit_code": exit_code, "started_at": started.isoformat(timespec="milliseconds"),
                        "completed_at": completed.isoformat(timespec="milliseconds"),
                        "artifact_sha256": digest, "status": status, "notes": note})
        print(f"{status.upper():7} {name} ({(completed - started).total_seconds():.1f}s)"
              + (f": {note}" if note and status not in OK else ""))
        if shown_output:
            print(shown_output)
    scratch.cleanup()
    evidence = {"schema_version": 1, "records": records}
    jsonschema.validate(evidence, json.loads(SCHEMA.read_text()))
    evidence_file.write_text(json.dumps(evidence, indent=2) + "\n")
    return 0 if all(r["status"] in OK for r in records) else 1
