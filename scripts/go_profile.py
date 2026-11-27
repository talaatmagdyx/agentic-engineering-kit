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
# The fixed starts of the go command's own messages. Only these lines are read for ENVIRONMENT: a compiler or vet
# diagnostic (`path.go:N:M: ...`) or a test's output can say anything.
GO_MESSAGES = ("go: ", "verifying ", "cannot find module", "failed to initialize build cache")
DOWNLOAD = ("a human first reviews `git diff <base> -- go.mod go.sum` (and any nested go.mod), because a module path "
            "in go.mod is fetched from whatever host it names, then runs `GOENV=off GOWORK=off GOTOOLCHAIN=local GOFLAGS= "
            "go mod download` in their own terminal (with GOPRIVATE or GOPROXY set as environment variables first for "
            "private modules), so the module cache the gates read is filled; or the gates run in CI")
# Output that says the environment stopped the gate, not the code: the gate is blocked, with what to do.
ENVIRONMENT = [
    (r"requires go >= \S+ \(running go \S+; GOTOOLCHAIN=local\)",
     "this Go is older than go.mod needs, and the gates do not fetch another (GOTOOLCHAIN=local): install the version go.mod names"),
    (r"-race requires cgo", "the race detector needs cgo: install a C compiler, or run with CGO_ENABLED=1"),
    (r"dial tcp|proxyconnect|x509: certificate|module lookup disabled|GOPROXY=off|no such host|TLS handshake timeout"
     r"|403 Forbidden|connect: operation not permitted",
     f"a module could not be downloaded (no network, as in the agent's sandbox): {DOWNLOAD}"),
    (r"failed to initialize build cache|could not create module cache"
     r"|(?:cache|go-build|GOCACHE|pkg/mod)\S*.*: (?:permission denied|read-only file system|operation not permitted)",
     "the Go build or module cache cannot be written: point GOCACHE and GOMODCACHE at a folder the gates may write"),
]


def go_messages(text):
    """The lines of `text` that are the go command's own messages (GO_MESSAGES)."""
    return "\n".join(line for line in text.splitlines() if line.startswith(GO_MESSAGES))


def environment_problem(text):
    """What in the environment stopped a go command, from its own messages in `text` (ENVIRONMENT), or None.
    Never given a test's output: a test may print anything."""
    messages = go_messages(text)
    return next((why for pattern, why in ENVIRONMENT if re.search(pattern, messages)), None)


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


class TestReport:
    """What `go test -json` reported. `own` is what the go command printed itself: lines that are not JSON events
    and build output (package-level output from the test binary, a TestMain for one, is the code's). `shown` is the
    output of what failed and the build output. `failed` names the failed tests and `failed_packages` the failed
    packages. `ran` says whether a test with no subtests passed or failed; `idle` names the packages that have
    tests but concluded none (all skipped, or a TestMain that never ran them)."""

    def __init__(self, stdout):
        events, own = [], []
        # Events end with "\n" only: str.splitlines would also split a test's output at U+0085 and others.
        for raw in stdout.split(b"\n"):
            line = raw.decode(errors="replace")
            try:
                event = json.loads(line)
            except ValueError:
                event = None
            if isinstance(event, dict):
                events.append(event)
            elif line:
                own.append(line + "\n")
        final = {}
        for event in events:
            if event.get("Action") in ("pass", "fail", "skip"):
                final[(event.get("Package"), event.get("Test"))] = event["Action"]
        tests = {key for key in final if key[1]}
        # Every "/"-prefix of a name is a parent: t.Run("a/b", ...) is TestSuite/a/b under TestSuite.
        parents = {(pkg, "/".join(test.split("/")[:i])) for pkg, test in tests for i in range(1, test.count("/") + 1)}
        leaves = [(pkg, final[(pkg, test)]) for pkg, test in tests - parents]
        self.failed = sorted(test for (pkg, test), action in final.items() if test and action == "fail")
        self.failed_packages = sorted(pkg for (pkg, test), action in final.items() if not test and action == "fail")
        self.ran = any(action in ("pass", "fail") for _, action in leaves)
        concluded = {pkg for pkg, action in leaves if action in ("pass", "fail")}
        self.idle = sorted(pkg for (pkg, test), action in final.items() if not test and action == "pass" and pkg not in concluded)
        failing = {key for key, action in final.items() if action == "fail"}
        shown = []
        for event in events:
            text = event.get("Output") if isinstance(event.get("Output"), str) else ""
            if event.get("Action") == "build-output":
                own.append(text)
            if ((event.get("Package"), event.get("Test")) in failing or event.get("Action") == "build-output"
                    or not event.get("Test") and (event.get("Package"), None) in failing):
                shown.append(text)
        self.own = "".join(own)
        self.shown = ("".join(own if not events else []) + "".join(shown)).encode()


def gates(target, files):
    """(gate name, tool, argv) in run order. The tests run the target's code, so they come last."""
    return [
        # -d as well as -l: gofmt -l exits 0 when it lists a file; with -d it exits 1 and shows the change.
        ("format", "gofmt", ["gofmt", "-l", "-d", *files]),
        ("vet", "go", ["go", "vet", "./..."]),
        ("secrets", "gitleaks", ["gitleaks", "stdin", "--no-banner", "--no-color", "--redact", "--exit-code", "1"]),
        ("dependency audit", "osv-scanner", ["osv-scanner", "scan", "source", "--lockfile", str(target / "go.mod")]),
        # -timeout: GOFLAGS is cleared, so without it go test's 10-minute default per package would apply. The binary
        # panics 15m after m.Run; the go command's backup, counted from the binary's launch, stops it by about 18m. A
        # test checks that leaves 2 minutes in the Go stub's 20-minute job (phase 15, ADR-016 §5).
        ("tests", "go", ["go", "test", "-race", "-count=1", "-timeout=15m", "-json", "./..."]),
    ]


def execute(program, argv, tool, cwd, env, stream):
    """(exit code, output, shown, own, report): gofmt in batches (the first non-zero exit code; a negative one, a
    batch stopped by a signal, is kept as negative), `go test -json` read back (`TestReport`), any other tool once.
    `own` is the output the tool printed itself, which is all of it except a test's."""
    if tool == "gofmt":
        codes, output = [], b""
        for batch in batches(argv[3:]):
            result = subprocess.run([program, *argv[1:3], *batch], cwd=cwd, env=env, capture_output=True)
            codes.append(result.returncode)
            output += result.stdout + result.stderr
        code = min(codes) if any(c < 0 for c in codes) else next((c for c in codes if c), 0)
        return code, output, output, output.decode(errors="replace"), None
    result = subprocess.run([program, *argv[1:]], cwd=cwd, env=env, capture_output=True,
                            input=stream if tool == "gitleaks" else None)
    output = result.stdout + result.stderr
    if argv[1:2] == ["test"]:
        report = TestReport(result.stdout)
        stderr = result.stderr.decode(errors="replace")
        return result.returncode, output, report.shown + result.stderr, report.own + stderr, report
    return result.returncode, output, output, output.decode(errors="replace"), None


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
    unreadable = None
    try:
        if has_mod:
            (target / "go.mod").read_bytes()
    except OSError as error:
        unreadable = error.strerror or str(error)
    try:
        stream, streamed, unscannable = *base.text_in_scope(target), None
    except OSError as error:  # a file in scope that cannot be read: nothing is known to be scanned
        stream, streamed, unscannable = b"", 0, f"{error.strerror or error}: {pathlib.Path(error.filename or '').name}"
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
        if tool in ("go", "gofmt") and shutil.which("go") and not version:
            status, note = "blocked", "go did not report its GOVERSION and GOROOT (`go env` failed), so no go gate runs"
        elif tool != "gitleaks" and not has_mod:
            status, note = "blocked", "the target has no go.mod, so it is not a Go module and there is nothing to check"
        elif tool == "gofmt" and not files:
            status, note = "blocked", "the target has no Go files outside vendor/ and testdata/, so there is nothing to format"
        elif tool == "go" and not every_go:
            status, note = "blocked", "the target has no Go files, so there is nothing to check"
        elif tool == "go" and nested:
            status, note = "blocked", f"./... does not reach nested modules, so their code would go unchecked: {', '.join(nested)}"
        elif name == "tests" and not tests:
            status, note = "blocked", "the target has no _test.go file, so there is nothing to test"
        elif tool == "osv-scanner" and unreadable:
            status, note = "blocked", f"go.mod cannot be read, so there is nothing known to audit: {unreadable}"
        elif tool == "osv-scanner" and nothing_to_audit(target / "go.mod"):
            status, note = "nothing_to_audit", "go.mod names no requirement, so there is no module to look up"
        elif tool == "gitleaks" and unscannable:
            status, note = "blocked", f"a file in scope cannot be read, so it cannot be scanned: {unscannable}"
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
                code, output, text, own, report = execute(program, argv, tool, scratch.name if tool == "gitleaks" else target,
                                                          env, stream)
            except OSError as error:
                code = output = text = own = report = None
                status, note = "blocked", f"{argv[0]} could not be started: {error.strerror or error}"
        if ran and output is not None:
            # A failed test fails the gate whatever the exit code: a TestMain can exit 0 after one.
            failed = bool(report and report.failed)
            status = "pass" if code == 0 and not failed else "fail"
            shown_output = "" if status == "pass" else base.tail(text, folders)
            exit_code, digest = (code or 1) if failed else code, hashlib.sha256(output).hexdigest()
            lines = [line for line in text.decode(errors="replace").splitlines() if line.strip()]
            note = "" if status == "pass" or not lines else base.redact(lines[-1], *folders)[:200]
            if failed:
                note = f"failed: {', '.join(report.failed[:12])}" + (" and more" if len(report.failed) > 12 else "")
                note += " (go exited 0)" if code == 0 else ""
            elif report and report.failed_packages and status == "fail":
                note = f"failed: package {', '.join(report.failed_packages[:12])}, with no failed test"
            # Judged on the go command's own output only, never on a test's, and never over a test that failed.
            problem = environment_problem(own) if tool == "go" and not failed else None
            if tool == "gofmt" and code < 0:
                status, exit_code = "blocked", None
                note = f"a gofmt batch was stopped by signal {-code}, so not every file is known to be checked"
            elif tool == "gofmt" and status == "pass" and output.strip():
                status, exit_code = "blocked", None
                note = "gofmt listed files to reformat but exited 0, so the result cannot be recorded"
                shown_output = base.tail(text, folders)
            elif tool == "go" and not failed and "matched no packages" in go_messages(own):
                status, exit_code = "blocked", None
                note = "./... matched no packages, so the go command checked nothing"
            elif problem and status == "fail":
                status, exit_code, note = "blocked", None, f"{problem}; {note}"
            elif name == "tests" and status == "pass" and (not report.ran or report.idle):
                status, exit_code = "blocked", None
                note = (f"no test ran in {', '.join(report.idle[:12])}: its tests were all skipped, or never run (a TestMain "
                        "that does not call m.Run)" if report.idle and report.ran else
                        "no test ran: every test was skipped, or left out by build constraints such as //go:build tags")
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
