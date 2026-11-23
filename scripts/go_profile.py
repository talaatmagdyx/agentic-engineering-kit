"""The Go profile's gates (ADR-016): run each on a target folder and write an evidence file.

Used through `scripts/verify.py --profile go --target DIR --evidence FILE`. `go` is found on PATH and `gofmt` is
the one in that Go's GOROOT; Gitleaks and OSV-Scanner are found on PATH and must be the versions pinned in
`profiles/go/tools.toml`. The evidence and the rules are the Python profile's: a gate whose tool is absent or
cannot start is `blocked`, never `pass`, and so is a gate with nothing to check (no go.mod, no Go file, no test
file, no test that ran, no package `./...` matches, or code in a nested module `./...` would not reach) and a gate
stopped by its environment rather than by the code (a Go older than go.mod needs, no cgo for the race detector, no
network for a module, a cache it cannot write). The run fails unless every gate passes. A go.mod that names no
requirement leaves the dependency audit `nothing_to_audit`, which passes.

In scope are the `.go` files git tracks or would track in the target (all of them outside git). Those outside
vendor/ and testdata/, which the go command skips as well, are named to gofmt as `./name`, in batches that stay
under any argument limit, so no default exclusion can leave a file unformatted and no name is read as an option.
The gates run with GOTOOLCHAIN=local, GOENV=off, GOWORK=off and GOFLAGS cleared: neither go.mod nor the
environment nor a Go settings file can make a gate download another toolchain, read a workspace or change its
flags. The test gate runs the target's code, so it runs last.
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
GO_ENV = {"GOTOOLCHAIN": "local", "GOENV": "off", "GOWORK": "off", "GOFLAGS": ""}
# Bytes of file names per gofmt call: far below ARG_MAX on Linux and macOS, with the environment beside it.
ARGV_BYTES = 100_000
SKIPPED = ("vendor", "testdata")  # folders the go command does not build, and the format gate leaves out
# Output that says the environment stopped the gate, not the code: the gate is blocked, with what to do.
ENVIRONMENT = [
    (r"requires go >= \S+ \(running go \S+; GOTOOLCHAIN=local\)",
     "this Go is older than go.mod needs, and the gates do not fetch another (GOTOOLCHAIN=local): install the version go.mod names"),
    (r"-race requires cgo", "the race detector needs cgo: install a C compiler, or run with CGO_ENABLED=1"),
    (r"dial tcp|x509:|module lookup disabled|GOPROXY=off|no such host|TLS handshake timeout",
     "a module could not be downloaded (no network, as in the agent's sandbox): download the modules outside the sandbox "
     "(`go mod download`, after a prompt) or in CI, then run the gates again"),
    (r"failed to initialize build cache|could not create module cache|(?:go-build|GOCACHE|pkg/mod)\S*: (?:permission denied|read-only file system)",
     "the Go build or module cache cannot be written: point GOCACHE and GOMODCACHE at a folder the gates may write"),
]


def environment_problem(text):
    """What in the environment stopped a go command, from its output (ENVIRONMENT), or None."""
    return next((why for pattern, why in ENVIRONMENT if re.search(pattern, text)), None)


def pin_problem(tool, program):
    """Why a PATH tool is not the pinned one, or None. A tool with no pin (go, gofmt) is not checked."""
    pin = PINS.get(tool)
    if not pin:
        return None
    found = base.found_version(program, pin)
    if found != pin["version"]:
        return f"{tool} is {found or 'an unknown version'}, not the pinned {pin['version']}; run verify.py --preflight --profile go"
    return None


def toolchain(env):
    """(GOVERSION, GOROOT) of the `go` on PATH, or (None, None). Asked from a folder outside the target, whose go.mod
    cannot change the answer."""
    if not shutil.which("go"):
        return None, None
    with tempfile.TemporaryDirectory() as tmp:
        try:
            out = subprocess.run(["go", "env", "GOVERSION", "GOROOT"], cwd=tmp, env=env, capture_output=True, text=True, timeout=60)
        except (OSError, subprocess.TimeoutExpired):
            return None, None
    found = out.stdout.split("\n")
    return (found[0].strip(), found[1].strip()) if out.returncode == 0 and len(found) >= 2 and found[0].strip() else (None, None)


def preflight():
    """(code, lines): each pinned PATH tool, the version found and where to get the pinned one, then the Go
    toolchain the gates would use. Installs nothing."""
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
    version, root = toolchain({**os.environ, **GO_ENV})
    if not shutil.which("go"):
        code = 1
        lines += ["BLOCKED go is not installed", "        install the Go version the repository's go.mod names and put it on PATH"]
    elif not version:
        code = 1
        lines.append("BLOCKED go is on PATH but did not report its version and GOROOT")
    else:
        lines.append(f"PASS    go {version} (GOROOT={root})")
        gofmt = pathlib.Path(root) / "bin" / "gofmt"
        if gofmt.is_file() and os.access(gofmt, os.X_OK):
            lines.append(f"PASS    gofmt {gofmt}")
        else:
            code = 1
            lines.append(f"BLOCKED gofmt is not in {root}/bin")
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


def outside_skipped(names):
    return [name for name in names if not set(pathlib.PurePosixPath(name[2:]).parts[:-1]) & set(SKIPPED)]


def batches(names, limit=ARGV_BYTES):
    """`names` in order, split so that no batch's names take more than `limit` bytes on a command line."""
    found, size = [[]], 0
    for name in names:
        cost = len(os.fsencode(name)) + 1
        if found[-1] and size + cost > limit:
            found.append([])
            size = 0
        found[-1].append(name)
        size += cost
    return found if found[0] else []


def test_report(stdout):
    """(text, ran) from `go test -json`: the output a person would have seen, and whether any test passed or failed.
    A line that is not a JSON event (a build message) is kept as it is."""
    text, ran = [], False
    for line in stdout.decode(errors="replace").splitlines(keepends=True):
        try:
            event = json.loads(line)
        except ValueError:
            event = None
        if not isinstance(event, dict):
            text.append(line)
            continue
        text.append(event.get("Output") or "" if isinstance(event.get("Output"), str) else "")
        ran = ran or (bool(event.get("Test")) and event.get("Action") in ("pass", "fail"))
    return "".join(text).encode(), ran


def gates(target, files):
    """(gate name, tool, argv) in run order. The tests run the target's code, so they come last."""
    return [
        # -d as well as -l: gofmt -l exits 0 when it lists a file; with -d it exits 1 and shows the change.
        ("format", "gofmt", ["gofmt", "-l", "-d", *files]),
        ("vet", "go", ["go", "vet", "./..."]),
        ("secrets", "gitleaks", ["gitleaks", "stdin", "--no-banner", "--no-color", "--redact", "--exit-code", "1"]),
        ("dependency audit", "osv-scanner", ["osv-scanner", "scan", "source", "--lockfile", str(target / "go.mod")]),
        ("tests", "go", ["go", "test", "-race", "-count=1", "-json", "./..."]),
    ]


def execute(program, argv, tool, cwd, env, stream):
    """(exit code, output, text): gofmt in batches, `go test -json` read back into text, any other tool once."""
    if tool == "gofmt":
        codes, output = [], b""
        for batch in batches(argv[3:]):
            result = subprocess.run([program, *argv[1:3], *batch], cwd=cwd, env=env, capture_output=True)
            codes.append(result.returncode)
            output += result.stdout + result.stderr
        return max(codes, default=0), output, output
    result = subprocess.run([program, *argv[1:]], cwd=cwd, env=env, capture_output=True,
                            input=stream if tool == "gitleaks" else None)
    output = result.stdout + result.stderr
    if argv[1:2] == ["test"]:
        text, _ = test_report(result.stdout)
        return result.returncode, output, text + result.stderr
    return result.returncode, output, output


def run(target, evidence_file, tools_project=KIT, task_id=None):
    """Run the gates on `target` and write the evidence. `tools_project` is accepted for the profile interface;
    the Go profile installs nothing from it."""
    target = target.resolve()
    env = {**os.environ, **GO_ENV}
    version, goroot = toolchain(env)
    go_note = f"GOVERSION={version}, GOROOT={goroot}"
    shared = {**base.context(target, task_id), "profile": "go"}
    shared["environment"] += f"; {version or 'go absent'}"
    dirty = bool(base.git(target, "status", "--porcelain", "--", "."))
    every_go = in_scope(target, "*.go")
    files = outside_skipped(every_go)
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
        gofmt = pathlib.Path(goroot) / "bin" / "gofmt" if goroot else None
        program = (str(gofmt) if gofmt and gofmt.is_file() else "") if tool == "gofmt" else shutil.which(argv[0]) or ""
        started = base.now()
        exit_code = digest = None
        shown_output = ""
        ran = False
        if tool != "gitleaks" and not has_mod:
            status, note = "blocked", "the target has no go.mod, so it is not a Go module and there is nothing to check"
        elif tool == "gofmt" and not files:
            status, note = "blocked", "the target has no Go files outside vendor/ and testdata/, so there is nothing to format"
        elif tool == "go" and not every_go:
            status, note = "blocked", "the target has no Go files, so there is nothing to check"
        elif tool == "go" and nested:
            status, note = "blocked", f"./... does not reach nested modules, so their code would go unchecked: {', '.join(nested)}"
        elif name == "tests" and not tests:
            status, note = "blocked", "the target has no _test.go file, so there is nothing to test"
        elif tool == "osv-scanner" and nothing_to_audit(target / "go.mod"):
            status, note = "nothing_to_audit", "go.mod names no requirement, so there is no module to look up"
        elif tool == "gitleaks" and not streamed:
            status, note = "blocked", "the target has no files, so there is nothing to scan"
        elif tool == "gofmt" and not program:
            status, note = "blocked", ("go is not installed, so the gofmt of its GOROOT cannot be found" if not shutil.which("go")
                                       else "go did not report its GOROOT, so gofmt cannot be found" if not goroot
                                       else f"gofmt is not in {goroot}/bin")
        elif not program:
            status, note = "blocked", f"{argv[0]} is not installed" + ("; run verify.py --preflight --profile go" if tool in PINS else "")
        elif wrong := pin_problem(tool, program):
            status, note = "blocked", wrong
        else:
            ran = True
            try:
                # Gitleaks reads the stream from a folder outside the target, so no target config applies.
                code, output, text = execute(program, argv, tool, scratch.name if tool == "gitleaks" else target, env, stream)
            except OSError as error:
                code = output = text = None
                status, note = "blocked", f"{argv[0]} could not be started: {error.strerror or error}"
        if ran and output is not None:
            status = "pass" if code == 0 else "fail"
            shown_output = "" if status == "pass" else base.tail(text, folders)
            exit_code, digest = code, hashlib.sha256(output).hexdigest()
            lines = [line for line in text.decode(errors="replace").splitlines() if line.strip()]
            note = "" if status == "pass" or not lines else base.redact(lines[-1], *folders)[:200]
            plain = text.decode(errors="replace")
            problem = environment_problem(plain) if tool == "go" else None
            if tool == "gofmt" and status == "pass" and output.strip():
                status, exit_code = "blocked", None
                note = "gofmt listed files to reformat but exited 0, so the result cannot be recorded"
                shown_output = base.tail(text, folders)
            elif tool == "go" and "matched no packages" in plain:
                status, exit_code = "blocked", None
                note = "./... matched no packages, so the go command checked nothing"
            elif problem and status == "fail":
                status, exit_code, note = "blocked", None, f"{problem}; {note}"
            elif name == "tests" and status == "pass" and not test_report(output)[1]:
                status, exit_code = "blocked", None
                note = "no test ran: every test was skipped, or left out by build constraints such as //go:build tags"
            elif tool == "gitleaks" and int((base.SCANNED.search(output) or [0, b"0"])[1]) < len(stream):
                status, exit_code = "blocked", None
                note = f"gitleaks scanned less than the {len(stream)} bytes it was given (exit {code})"
            elif (tool == "osv-scanner" and code >= 127
                  and re.search(rb"tls: failed to verify certificate: x509:", output)):
                status, exit_code = "blocked", None
                note = ("the advisory database could not be reached (TLS could not be verified, as in Claude Code's "
                        "macOS sandbox): run the dependency audit outside the sandbox; CI always runs it")
        if ran and tool in ("go", "gofmt"):
            note = "; ".join(filter(None, [note, base.redact(go_note, *folders)]))
        if dirty:
            note = "; ".join(filter(None, [note, "uncommitted changes in the target"]))
        completed = base.now()
        in_files = set(files)
        listed = [arg for arg in argv if arg in in_files]
        shown = [arg for arg in argv if arg not in in_files] +([f"<{len(listed)} files>"] if listed else [])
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
