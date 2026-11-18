"""The Python profile's gates (docs/08): run each on a target folder and write an evidence file.

Used through `scripts/verify.py --profile python --target DIR --evidence FILE`. Python tools come
from the locked environment of the tools project (the kit by default; a consumer passes its own
with --tools-project). Gitleaks and OSV-Scanner are binaries found on PATH. A gate whose tool is
absent is recorded as `blocked`, never `pass`, and the run fails. So is a gate with nothing to check
(a target with no Python files, or no `uv.lock` at or above it), and a gate whose tool reports checking
fewer files than are in scope.

In scope are the Python sources and stubs git tracks or would track in the target (all of them outside
git). They are named explicitly, each as `./name`, to Ruff, basedpyright and Semgrep (sources only), so
the tools' own default excludes (`build/`, `node_modules/`, hidden folders, large files) cannot leave
code unchecked.
"""
import datetime
import hashlib
import importlib.machinery
import json
import os
import pathlib
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib

import jsonschema

KIT = pathlib.Path(__file__).resolve().parent.parent
SCHEMA = KIT / "schemas" / "evidence.schema.json"
# As GRADE in verify.py, which this module cannot import: verify.py runs as __main__ and loads this lazily.
GRADE = re.compile(r"^adoption_grade:\s*(enforced|advisory)\s*(?:#.*)?$", re.M)
HOME = str(pathlib.Path.home())
STREAM_HEAD = b"aek secrets stream\n"
# Every git command runs with hooks and fsmonitor off. That does not cover filter drivers in a
# repository's own config, which `git status` can run: on an untrusted repository, run the profile
# through the simplifier parity gate or in CI, whose copies have no repository config.
NO_HOOKS = ["-c", "core.hooksPath=/dev/null", "-c", "core.fsmonitor=false"]
SCANNED = re.compile(rb"scanned ~(\d+) bytes")
PINS = {t["name"]: t for t in tomllib.loads((KIT / "profiles" / "python" / "tools.toml").read_text())["tool"]}
# A run passes when every gate has one of these. `nothing_to_audit` is the dependency audit of a lock that
# names no third-party package: OSV-Scanner exits with an error on such a lock, and there is nothing to find.
OK = ("pass", "nothing_to_audit")


def found_version(program, pin):
    """The first x.y.z a PATH tool prints for its version command, or None."""
    try:
        result = subprocess.run([program, *pin["version_args"]], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return None
    match = re.search(r"\d+\.\d+\.\d+", result.stdout + result.stderr)
    return match[0] if match else None


def pin_problem(tool, program):
    """Why a PATH tool is not the pinned one, or None. A tool with no pin is not checked."""
    pin = PINS.get(tool)
    if not pin:
        return None
    found = found_version(program, pin)
    if found != pin["version"]:
        return f"{tool} is {found or 'an unknown version'}, not the pinned {pin['version']}; run verify.py --preflight"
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


def third_party_packages(lock):
    """How many packages a uv.lock names besides the project's own (virtual or editable) ones, or None if unreadable."""
    try:
        packages = tomllib.loads(lock.read_text()).get("package", [])
    except (OSError, ValueError):
        return None
    return sum(1 for p in packages if not {"virtual", "editable"} & set(p.get("source", {})))


def import_root(target):
    """The folder the target's own packages are imported from: its `src/` when that is a real folder holding
    Python files and the target has no package or module of its own at the top; otherwise the target, as
    before `src/` was supported. A symlinked `src` is never followed."""
    src = target / "src"
    flat = any((entry / "__init__.py").is_file() if entry.is_dir() else entry.suffix == ".py" and entry.name != "conftest.py"
               for entry in target.iterdir() if entry.name not in ("src", "tests") and not entry.name.startswith("."))
    if flat or src.is_symlink() or not src.is_dir() or not any(src.rglob("*.py")):
        return target
    return src


def gates(target, tools_project, lock_root, files, sources, no_baseline):
    """(gate name, tool, argv, locked, loads_target) in run order. A locked gate's program must come
    from the tools project's locked environment, never from elsewhere on PATH. A gate that loads
    modules from the target runs last and is refused when the target shadows an installed module."""
    # The lock that governs the target: its own, or the nearest one above it inside its repository.
    folders = [d for d in (target, *target.parents) if d == lock_root or lock_root in d.parents]
    lock = next((d / "uv.lock" for d in folders if (d / "uv.lock").is_file()), target / "uv.lock")
    return [
        ("locked sync", "uv", ["uv", "sync", "--locked", "--project", str(tools_project)], False, False),
        ("lint", "ruff", ["ruff", "check", "--no-cache", "--no-force-exclude", *files], True, False),
        ("format", "ruff", ["ruff", "format", "--check", "--no-cache", "--no-force-exclude", *files], True, False),
        # A baseline file the target cannot write: the target's own .basedpyright/baseline.json would hide errors.
        # The locked interpreter, so basedpyright never runs a `.venv/bin/python` it finds in the target.
        ("types", "basedpyright", ["basedpyright", "--outputjson", "--pythonpath", str(tools_project / ".venv" / "bin" / "python"),
                                   "--baselinefile", no_baseline, *files], True, False),
        # Fed every regular file in scope on stdin, from a folder outside the target: `gitleaks dir` would skip
        # paths on its default allowlist (venv/lib/, site-packages/, vendor/, node_modules/ and more) and read
        # the target's own .gitleaks.toml.
        ("secrets", "gitleaks", ["gitleaks", "stdin", "--no-banner", "--no-color", "--redact", "--exit-code", "1"],
         False, False),
        ("dependency audit", "osv-scanner", ["osv-scanner", "scan", "source", "--lockfile", str(lock)], False, False),
        ("static analysis", "semgrep",
         ["semgrep", "scan", "--config", str(KIT / "profiles" / "python" / "semgrep"), "--metrics=off",
          "--disable-version-check", "--error", "--quiet", "--max-target-bytes=0", "--json", *sources], True, False),
        # The last two put the target on the import path, so its code can run inside the tool. They come
        # after every other gate, so that code cannot tamper with a tool that has yet to run.
        ("import contracts", "import-linter", ["lint-imports", "--no-cache"], True, True),
        # The locked entry point, not `python -m pytest`, which would put the target first on the path.
        ("tests", "pytest",
         ["pytest", "-q", "-p", "no:cacheprovider", "--rootdir", str(target), "-o", f"pythonpath={import_root(target)}"], True, True),
    ]


def shadowed(target, tools_project):
    """Top-level names in the target that would be imported instead of an installed or standard-library
    module once the target is on the import path, for example a `pytest.py` or `typing_extensions.py`."""
    installed = set(sys.stdlib_module_names)
    for site in (tools_project / ".venv" / "lib").glob("python*/site-packages"):
        installed |= {entry.name.split(".")[0] for entry in site.iterdir() if not entry.name.endswith("-info")}
    # Every form Python imports a module from: source, bytecode with no source, extension modules, packages.
    suffixes = tuple(importlib.machinery.all_suffixes())
    # Every folder a gate puts on the import path: the target, and its `src/` in a src layout.
    mine = {entry.name.split(".")[0] for folder in {target, import_root(target)} for entry in folder.iterdir()
            if entry.name.endswith(suffixes) or entry.is_dir()}
    return sorted((mine & installed) - {"__pycache__", ""})


def in_scope(target):
    """The target's Python sources and stubs, as `./`-prefixed paths so no name can be read as an option:
    what git tracks or would track, or every file outside git."""
    # Not through git(), which strips: a name may begin or end with a space.
    listed = subprocess.run(["git", *NO_HOOKS, "-C", str(target), "ls-files", "-z", "--cached", "--others",
                             "--exclude-standard", "--", "*.py", "*.pyi"], capture_output=True, text=True,
                            errors="surrogateescape")
    if listed.returncode == 0:
        names = {name for name in listed.stdout.split("\0") if name and (target / name).is_file()}
    else:
        names = {str(p.relative_to(target)) for suffix in ("*.py", "*.pyi") for p in target.rglob(suffix)
                 if ".venv" not in p.parts}
    return sorted(f"./{name}" for name in names)


def text_in_scope(target):
    """Every regular file git tracks or would track in the target (every file outside git, but `.venv` and
    `.git`), joined into one stream, and how many files went into it. Nothing is skipped as binary: a NUL
    byte would otherwise hide a secret in a text file, and Gitleaks reads NUL bytes in its input."""
    listed = subprocess.run(["git", *NO_HOOKS, "-C", str(target), "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                            capture_output=True, text=True, errors="surrogateescape")
    if listed.returncode == 0:
        paths = [target / name for name in listed.stdout.split("\0") if name]
    else:
        paths = [p for p in target.rglob("*") if not {".venv", ".git"} & set(p.relative_to(target).parts)]
    # ponytail: one stream in memory; stream it in chunks if targets grow to hundreds of megabytes.
    texts = [p.read_bytes() for p in sorted(paths) if p.is_file() and not p.is_symlink()]
    # A fixed text line first: Gitleaks reads a stream that starts with an archive's magic bytes as that
    # archive, and then scans nothing.
    return STREAM_HEAD + b"\n".join(texts), len(texts)


def stubbed(files):
    """Sources hidden by a stub beside them: the type checker reads the `.pyi`, not the code."""
    return sorted(name for name in files if name.endswith(".py") and f"{name}i" in files)


def checked(tool, output):
    """How many files a JSON-reporting tool says it checked, or None when it does not say."""
    try:
        report = json.loads(output)
    except ValueError:
        return None
    if tool == "basedpyright":
        return report.get("summary", {}).get("filesAnalyzed")
    if tool == "semgrep":
        return len(report.get("paths", {}).get("scanned", []))
    return None


def contracts_checked(output):
    """How many contracts lint-imports reports keeping or breaking, or None when it does not say."""
    found = re.search(rb"Contracts: (\d+) kept, (\d+) broken", output)
    return int(found[1]) + int(found[2]) if found else None


def redact(text, *named):
    """Replace the run's own folders, then the home folder, so the evidence names no local path or user."""
    for path, label in sorted(((str(p), label) for p, label in named), key=lambda item: -len(item[0])):
        text = text.replace(path, label)
    return text.replace(HOME, "~")


def now():
    return datetime.datetime.now(datetime.timezone.utc)


def git(target, *args):
    result = subprocess.run(["git", *NO_HOOKS, "-C", str(target), *args], capture_output=True, text=True)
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
    files = in_scope(target)
    stream, streamed = text_in_scope(target)
    # Longest first; on a tie the earlier wins, so the kit is named `<kit>` when it is also the tools project.
    folders = [(target, "<target>"), (KIT, "<kit>"), (tools_project, "<tools>"),
               (pathlib.Path(tempfile.gettempdir()).resolve(), "<tmp>")]
    sources = [name for name in files if name.endswith(".py")]
    stubs = stubbed(files)
    shadows = shadowed(target, tools_project)
    top = git(target, "rev-parse", "--show-toplevel")
    records = []
    # ponytail: file lists go on the command line; switch to the tools' file-list options past a few thousand files.
    root = pathlib.Path(top) if top else target
    scratch = tempfile.TemporaryDirectory()
    no_baseline = str(pathlib.Path(scratch.name) / "baseline.json")
    for name, tool, argv, locked, loads_target in gates(target, tools_project, root, files, sources, no_baseline):
        program = str(bin_dir / argv[0]) if locked else shutil.which(argv[0]) or ""
        started = now()
        exit_code = digest = None
        if locked and records[0]["status"] != "pass":
            status, note = "blocked", "the locked sync failed, so the environment is not trusted"
        elif locked and not sources:
            status, note = "blocked", "the target has no Python files, so there is nothing to check"
        elif tool == "basedpyright" and stubs:
            status, note = "blocked", f"stubs hide the code beside them from the type checker: {', '.join(stubs)}"
        elif loads_target and shadows:
            status, note = "blocked", f"the target shadows installed modules: {', '.join(shadows)}"
        elif tool == "osv-scanner" and not pathlib.Path(argv[-1]).is_file():
            status, note = "blocked", "no uv.lock at or above the target in its repository, so there is nothing to audit"
        elif tool == "osv-scanner" and third_party_packages(pathlib.Path(argv[-1])) == 0:
            status, note = "nothing_to_audit", "the lock names no third-party package"
        elif tool == "gitleaks" and not streamed:
            status, note = "blocked", "the target has no files, so there is nothing to scan"
        elif not pathlib.Path(program).is_file():
            status, note = "blocked", f"{argv[0]} is not installed" + ("; run verify.py --preflight" if tool in PINS else "")
        elif not locked and pin_problem(tool, program):
            status, note = "blocked", pin_problem(tool, program)
        else:
            # Gitleaks reads the stream from a folder outside the target, so no target config applies.
            # import-linter imports the target's packages from the working folder; in a src layout they are in src/.
            gate_env = {**env, "PYTHONPATH": str(import_root(target))} if tool == "import-linter" else env
            result = subprocess.run([program, *argv[1:]], cwd=scratch.name if tool == "gitleaks" else target, env=gate_env,
                                    capture_output=True, input=stream if tool == "gitleaks" else None)
            output = result.stdout + result.stderr
            status = "pass" if result.returncode == 0 else "fail"
            exit_code, digest = result.returncode, hashlib.sha256(output).hexdigest()
            lines = [line for line in output.decode(errors="replace").splitlines() if line.strip()]
            note = "" if status == "pass" or not lines else redact(lines[-1], *folders)[:200]
            count = checked(tool, result.stdout)
            expected = len(files) if tool == "basedpyright" else len(sources)
            if tool in ("basedpyright", "semgrep") and count != expected:
                status, exit_code = "blocked", None
                note = f"{tool} checked {count} of {expected} files in scope (exit {result.returncode})"
            elif tool == "gitleaks" and int((SCANNED.search(output) or [0, b"0"])[1]) < len(stream):
                status, exit_code = "blocked", None
                note = f"gitleaks scanned less than the {len(stream)} bytes it was given (exit {result.returncode})"
            elif tool == "import-linter" and status == "pass" and contracts_checked(output) == 0:
                status, exit_code = "blocked", None
                note = "import-linter found no contracts, so nothing was checked"
            elif status == "fail" and count is not None:
                note = f"{tool} found problems in {count} checked files; see its output"

        if dirty:
            note = "; ".join(filter(None, [note, "uncommitted changes in the target"]))
        completed = now()
        listed = [arg for arg in argv if arg in files]
        shown = [("<kit-owned empty baseline>" if arg == no_baseline else arg) for arg in argv if arg not in files]
        shown += [f"<{len(listed)} files>"] if listed else []
        shown += [f"< <{streamed} files>"] if tool == "gitleaks" else []
        records.append({**shared, "tool": tool, "command": redact(" ".join(shown), *folders),
                        "exit_code": exit_code, "started_at": started.isoformat(timespec="milliseconds"),
                        "completed_at": completed.isoformat(timespec="milliseconds"),
                        "artifact_sha256": digest, "status": status, "notes": note})
        print(f"{status.upper():7} {name} ({(completed - started).total_seconds():.1f}s)")
    scratch.cleanup()
    evidence = {"schema_version": 1, "records": records}
    jsonschema.validate(evidence, json.loads(SCHEMA.read_text()))
    evidence_file.write_text(json.dumps(evidence, indent=2) + "\n")
    return 0 if all(r["status"] in OK for r in records) else 1
