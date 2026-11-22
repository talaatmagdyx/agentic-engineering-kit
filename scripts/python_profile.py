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
    # A whole x.y.z: not part of a longer number, and not a pre-release such as 8.30.1-rc1.
    match = re.search(r"(?<![\w.])v?(\d+\.\d+\.\d+)(?![\w.-])", result.stdout + result.stderr)
    return match[1] if match else None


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


def governing_lock(target, lock_root):
    """The lock that governs the target: its own, or the nearest one above it inside its repository."""
    folders = [d for d in (target, *target.parents) if d == lock_root or lock_root in d.parents]
    return next((d / "uv.lock" for d in folders if (d / "uv.lock").is_file()), target / "uv.lock")


def runtime_distributions(lock, target):
    """The canonical names of the distributions the target needs at run time, from its uv.lock: the target's
    own entry (its source path relative to the lock's folder; else every workspace member), its
    `dependencies`, the packages their requested extras add, and everything those reach; no dependency group.
    An empty set when no entry is the target's (then nothing blocks, a note only); None when the lock cannot
    be read."""
    try:
        data = tomllib.loads(lock.read_text())
        packages = data["package"]
        here = target.resolve().relative_to(lock.parent.resolve()).as_posix() or "."
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None
    entries = {}
    for p in packages if isinstance(packages, list) else []:
        if isinstance(p, dict) and isinstance(p.get("name"), str):
            entries.setdefault(canonical(p["name"]), []).append(p)  # one entry per resolution fork

    def path(p):
        source = p.get("source") if isinstance(p.get("source"), dict) else {}
        return source.get("virtual") or source.get("editable")

    # The entry whose folder holds the target, the deepest one (a subfolder target is its project's).
    holders = [(len(path(p)), p) for ps in entries.values() for p in ps
               if isinstance(path(p), str) and (path(p) in (here, ".") or here.startswith(path(p).rstrip("/") + "/"))]
    deepest = max((n for n, _ in holders), default=None)
    roots = [p for n, p in holders if n == deepest]
    if not roots:
        members = {canonical(m) for m in (data.get("manifest") or {}).get("members") or [] if isinstance(m, str)}
        roots = [p for name in members for p in entries.get(name, [])]

    def requests(deps):
        return [(canonical(d["name"]), tuple(d.get("extra") or ())) for d in deps or []
                if isinstance(d, dict) and isinstance(d.get("name"), str)]

    found, seen, todo = set(), set(), [r for p in roots for r in requests(p.get("dependencies"))]
    while todo:
        name, extras = todo.pop()
        if (name, extras) in seen:
            continue
        seen.add((name, extras))
        found.add(name)
        for p in entries.get(name, []):
            todo += requests(p.get("dependencies"))
            optional = p.get("optional-dependencies") if isinstance(p.get("optional-dependencies"), dict) else {}
            for extra in extras:
                todo += requests(optional.get(extra))
    return found


def nothing_to_audit(lock, target):
    """Whether a uv.lock leaves the dependency audit nothing to do: it is the target's own lock, the
    `pyproject.toml` beside it has a `[project]` table and declares no dependency of any kind, and the lock
    names only the project itself. Anything unreadable or mistyped, a lock above the target, an empty lock,
    or a package that is not exactly the project (`virtual` or `editable` at ".") is not that."""
    if lock.parent != target:
        return False
    try:
        packages = tomllib.loads(lock.read_text()).get("package")
        project = tomllib.loads((lock.parent / "pyproject.toml").read_text())
        table = project["project"]
        # `dynamic` dependencies come from the build backend, so the file cannot say there are none.
        declared = [table.get("dependencies"), table.get("optional-dependencies"), project.get("dependency-groups"),
                    project.get("tool", {}).get("uv", {}).get("dev-dependencies"),
                    {"dependencies", "optional-dependencies"} & set(table.get("dynamic") or [])]
    except (OSError, ValueError, KeyError, AttributeError, TypeError):
        return False
    if any(declared) or not isinstance(packages, list) or not packages:
        return False
    return all(isinstance(p, dict) and p.get("source") in ({"virtual": "."}, {"editable": "."}) for p in packages)


def is_package(folder):
    try:
        return folder.is_dir() and not folder.is_symlink() and (folder / "__init__.py").is_file()
    except OSError:
        return False


def packages_in(folder):
    try:
        return sorted(entry.name for entry in folder.iterdir() if not entry.name.startswith(".") and is_package(entry))
    except OSError:
        return []


def import_root(target):
    """(folder, note). The folder the target's own packages are imported from: its `src/` when that is a real
    folder holding a package and the target has no package of its own at the top (other than `tests`);
    otherwise the target, as before `src/` was supported. A symlinked `src` is never followed. The note is
    set when both hold packages: the target stays the root, so a flat project is never changed, and the
    record says which was chosen."""
    src = target / "src"
    inner = [] if src.is_symlink() else packages_in(src)
    top = [name for name in packages_in(target) if name not in ("src", "tests")]
    if inner and not top:
        return src, ""
    if inner:
        return target, f"packages at the top ({', '.join(top)}) and in src/ ({', '.join(inner)}): imported from the top"
    return target, ""


def gates(target, tools_project, lock_root, files, sources, no_baseline, imports, project_env=None):
    """(gate name, tool, argv, locked, loads_target) in run order. A locked gate's program must come
    from the tools project's locked environment, never from elsewhere on PATH. A gate that loads
    modules from the target runs last and is refused when the target shadows an installed module."""
    # The lock that governs the target: its own, or the nearest one above it inside its repository.
    lock = governing_lock(target, lock_root)
    # A project with third-party dependencies gets them installed, exactly as its lock pins them, into an
    # environment outside the project built on the tools' interpreter, for the three gates that import the
    # project's code (`run` adds it after the tools' own packages). Wheels only (`--no-build`), and the
    # project itself is not installed, so no build backend runs: not the project's, not a dependency's.
    # The sync and the type check come after the secrets, audit and static-analysis gates all the same, so
    # nothing the pull request names is installed before those have run.
    # ponytail: the project must support the tools' Python version; per-project interpreters when one does not.
    needs_env = (project_env and lock.is_file() and (lock.parent / "pyproject.toml").is_file()
                 and lock.parent.resolve() not in (tools_project, KIT) and not nothing_to_audit(lock, target))
    project_sync = [("project sync", "uv", ["uv", "sync", "--locked", "--no-install-project", "--no-build", "--project", str(lock.parent),
                                            "--python", str(tools_project / ".venv" / "bin" / "python")], False, False)]
    listed = [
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
        # import-linter puts its working folder on the import path when it runs, so in a src layout it runs
        # from src/ with the target's configuration named. (PYTHONPATH would be read at interpreter start.)
        ("import contracts", "import-linter",
         ["lint-imports", "--no-cache", *([] if imports == target else ["--config", str(contracts_file(target))])], True, True),
        # The locked entry point, not `python -m pytest`, which would put the target first on the path.
        ("tests", "pytest",
         ["pytest", "-q", "-p", "no:cacheprovider", "--rootdir", str(target), "-o", f"pythonpath={imports}"], True, True),
    ]
    return listed[:3] + listed[4:7] + project_sync + listed[3:4] + listed[7:] if needs_env else listed


# Runs a locked tool's entry point with the project's packages added AFTER the tools' own, so a package
# the project pins (pytest itself, or anything the tools import) never replaces a pinned tool's module.
# -P keeps the working folder off the path, as the entry-point script does; -E makes the interpreter
# ignore PYTHONPATH, which the type checker's own helper process needs and this one must not read.
BOOT = ("import importlib, os, sys\n"
        "sys.path.extend(p for p in sys.argv[1].split(os.pathsep) if p)\n"
        "module, name = sys.argv[2].split(':')\n"
        "sys.argv = sys.argv[3:]\n"
        "sys.exit(getattr(importlib.import_module(module), name)())\n")
BOOTED = ("basedpyright", "import-linter", "pytest")
SCRIPT_ENTRY = re.compile(r"^from ([\w.]+) import (\w+)\s*$", re.M)


def entry_point(program):
    """`module:function` from a console script uv wrote (`from _pytest.config import _console_main`), or None."""
    try:
        found = SCRIPT_ENTRY.search(pathlib.Path(program).read_text(errors="replace"))
    except OSError:
        return None
    return f"{found[1]}:{found[2]}" if found else None


def top_names(sites):
    return {entry.name.split(".")[0] for site in sites for entry in pathlib.Path(site).iterdir()
            if not entry.name.endswith("-info") and entry.name != "__pycache__"}


def versions(sites):
    """{top-level import name: {distribution: version}} for the distributions installed in `sites`. Several
    distributions can share one import name (a namespace package such as `opentelemetry`)."""
    import importlib.metadata

    found = {}
    for dist in importlib.metadata.distributions(path=[str(s) for s in sites]):
        names = set((dist.read_text("top_level.txt") or "").split())
        names |= {f.parts[0].split(".")[0] for f in dist.files or [] if f.parts and not f.parts[0].endswith((".dist-info", ".data"))
                  and f.parts[0] not in ("..", "__pycache__")}
        if not names:  # no file list either: the distribution's own name, normalised as an import name
            names = {re.sub(r"[-.]+", "_", dist.metadata["Name"]).lower()}
        for name in names:
            if name and name != "__pycache__":
                found.setdefault(name, {})[canonical(dist.metadata["Name"])] = dist.version
    return found


def canonical(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def purelib(python):
    """The site-packages folder of the tools' interpreter (it may differ from the one running this), or None."""
    try:
        out = subprocess.run([str(python), "-I", "-c", "import sysconfig; print(sysconfig.get_path('purelib'))"],
                             capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return pathlib.Path(out.stdout.strip()) if out.returncode == 0 and out.stdout.strip() else None


def same_version(a, b):
    try:
        from packaging.version import Version

        return Version(a) == Version(b)
    except Exception:  # packaging absent, or a version it cannot parse: compare the strings
        return a == b


def differing(project_sites, tool_sites, names, runtime=None):
    """Each way a shared import name would be served by the kit's tools instead of the project's own
    distribution, for distributions the project needs at run time (`runtime`; all when None): the same
    distribution at another version, or another distribution providing the same regular package (a fork or a
    renamed build). Namespace packages, which several distributions share by design, compare by name only."""
    ours, theirs = versions(project_sites), versions(tool_sites)
    found = set()
    for name in names:
        mine, kits = ours.get(name, {}), theirs.get(name, {})
        for dist, version in mine.items():
            if runtime is not None and dist not in runtime:
                continue
            if dist in kits and not same_version(kits[dist], version):
                found.add(f"{dist} {version} (the kit has {kits[dist]})")
            elif dist not in kits and kits and not namespace(tool_sites, name):
                found.add(f"{dist} {version} (the kit imports {name} from {', '.join(sorted(kits))} instead)")
    return sorted(found)


def namespace(sites, name):
    """Whether `name` is a namespace package in `sites`: a folder without __init__.py, and no module file."""
    for site in sites:
        site = pathlib.Path(site)
        if (site / name / "__init__.py").exists() or any(site.glob(f"{name}.py")) or any(site.glob(f"{name}.*.so")):
            return False
    return any((pathlib.Path(site) / name).is_dir() for site in sites)


# The gates that import the project's code, and so need the project's own packages.
NEEDS_PROJECT = ("basedpyright", "import-linter", "pytest")


def tail(output, folders, limit=60):
    """The end of a tool's output for the terminal, with local paths replaced as in the evidence."""
    lines = [line for line in output.decode(errors="replace").splitlines() if line.strip()]
    hidden = [f"    | ... {len(lines) - limit} earlier lines not shown"] if len(lines) > limit else []
    # Each line is cut and prefixed: one JSON report is one line, and a prefixed line is never read by a CI
    # host as a log command (`::name::`) the pull request's tests printed.
    return "\n".join(hidden + [f"    | {redact(line, *folders)[:400]}" for line in lines[-limit:]])


def contracts_file(target):
    return target / (".importlinter" if (target / ".importlinter").is_file() else "pyproject.toml")


def shadowed(target, tools_project, imports):
    """Top-level names in the target that would be imported instead of an installed or standard-library
    module once the target is on the import path, for example a `pytest.py` or `typing_extensions.py`."""
    # Python imports these two by name at interpreter start from any folder already on the path.
    installed = set(sys.stdlib_module_names) | {"sitecustomize", "usercustomize"}
    for site in (tools_project / ".venv" / "lib").glob("python*/site-packages"):
        installed |= {entry.name.split(".")[0] for entry in site.iterdir() if not entry.name.endswith("-info")}
    # Every form Python imports a module from: source, bytecode with no source, extension modules, packages.
    suffixes = tuple(importlib.machinery.all_suffixes())
    # Every folder a gate puts on the import path: the target, and its `src/` in a src layout.
    # A folder without `__init__.py` is a namespace portion, which never wins over an installed regular
    # module, so a stray `venv/`, `site/` or `types/` folder shadows nothing.
    mine = {entry.name.split(".")[0] for folder in {target, imports} for entry in folder.iterdir()
            if entry.name.endswith(suffixes) or is_package(entry)}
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
    imports, layout_note = import_root(target)
    shadows = shadowed(target, tools_project, imports)
    top = git(target, "rev-parse", "--show-toplevel")
    records = []
    # ponytail: file lists go on the command line; switch to the tools' file-list options past a few thousand files.
    root = pathlib.Path(top) if top else target
    scratch = tempfile.TemporaryDirectory()
    no_baseline = str(pathlib.Path(scratch.name) / "baseline.json")
    # Semgrep writes a log and a settings file under ~/.semgrep, which the kit's sandbox does not let a
    # command write; keep both in this run's scratch folder (found in the ORD-1 rehearsal, docs/hardening).
    env |= {"SEMGREP_LOG_FILE": str(pathlib.Path(scratch.name) / "semgrep.log"),
            "SEMGREP_SETTINGS_FILE": str(pathlib.Path(scratch.name) / "semgrep-settings.yml")}
    project_env = pathlib.Path(scratch.name) / "project-env"
    synced = None  # the project sync's status, once it has run
    for name, tool, argv, locked, loads_target in gates(target, tools_project, root, files, sources, no_baseline, imports, project_env):
        program = str(bin_dir / argv[0]) if locked else shutil.which(argv[0]) or ""
        started = now()
        exit_code = digest = None
        shown_output = ""
        gate_env = env
        if name == "project sync":
            gate_env = {**env, "UV_PROJECT_ENVIRONMENT": str(project_env)}
        sites = [str(site) for site in (project_env / "lib").glob("python*/site-packages")] if synced == "pass" else []
        project_names = top_names(sites) if tool in NEEDS_PROJECT else set()
        # A startup module runs in every interpreter; a module named like the standard library's would be
        # imported by the type checker's helper, which reads PYTHONPATH, before the real one.
        startup = sorted(project_names & ({"sitecustomize", "usercustomize"} | set(sys.stdlib_module_names)))
        from_tools, run_argv, status_override = "", None, ""
        entry = entry_point(bin_dir / argv[0]) if tool in BOOTED and sites and not startup else None
        if entry:
            # The tools' interpreter runs the tool's own entry point, with the project's packages after the
            # tools' (BOOT). The type checker resolves imports through a helper interpreter it starts itself;
            # only that helper sees PYTHONPATH, and it imports nothing the project could have replaced.
            run_argv = [str(bin_dir / "python"), "-E", "-P", "-c", BOOT, os.pathsep.join(sites), entry, *argv]
            if tool == "basedpyright":
                gate_env = {**env, "PYTHONPATH": os.pathsep.join(sites)}
            tool_sites = [site for site in [purelib(bin_dir / "python")] if site and site.is_dir()]
            shared_names = sorted(project_names & top_names(tool_sites))
            # A shared package is imported from the tools' environment. At the same version that is harmless;
            # at another one the project's code would be judged against a version it does not ship.
            differ = differing(sites, tool_sites, shared_names, runtime_distributions(governing_lock(target, root), target))
            if differ and tool != "basedpyright":
                status_override = ("the project's run-time packages would be imported from the kit's tools instead, "
                                   f"at another version or from another distribution: {', '.join(differ[:8])}"
                                   + (" and more" if len(differ) > 8 else "")
                                   + ". Pin them to the kit's versions, or wait for a kit release that matches")
            elif shared_names and tool != "basedpyright":
                from_tools = (f"{len(shared_names)} packages came from the tools' environment, not the project's lock, "
                              f"so their versions may differ: {', '.join(shared_names[:12])}"
                              + (" and more" if len(shared_names) > 12 else ""))
        elif tool in BOOTED and sites and not startup:
            status_override = "the tool's entry point could not be read, so the project's packages cannot be added safely"
        if locked and records[0]["status"] != "pass":
            status, note = "blocked", "the locked sync failed, so the environment is not trusted"
        elif tool in NEEDS_PROJECT and synced not in (None, "pass"):
            status, note = "blocked", "the project's own dependencies could not be installed (project sync), so its code cannot be imported"
        elif startup:
            status, note = "blocked", (f"the project's dependencies install a top-level module named like a startup or "
                                       f"standard-library module: {', '.join(startup)}")
        elif status_override:
            status, note = "blocked", status_override
        elif locked and not sources:
            status, note = "blocked", "the target has no Python files, so there is nothing to check"
        elif tool == "basedpyright" and stubs:
            status, note = "blocked", f"stubs hide the code beside them from the type checker: {', '.join(stubs)}"
        elif loads_target and shadows:
            status, note = "blocked", f"the target shadows installed modules: {', '.join(shadows)}"
        elif tool == "osv-scanner" and not pathlib.Path(argv[-1]).is_file():
            status, note = "blocked", "no uv.lock at or above the target in its repository, so there is nothing to audit"
        elif tool == "osv-scanner" and nothing_to_audit(pathlib.Path(argv[-1]), target):
            status, note = "nothing_to_audit", "the project declares no dependency and the lock names only the project"
        elif tool == "gitleaks" and not streamed:
            status, note = "blocked", "the target has no files, so there is nothing to scan"
        elif not pathlib.Path(program).is_file():
            status, note = "blocked", f"{argv[0]} is not installed" + ("; run verify.py --preflight" if tool in PINS else "")
        elif not locked and (wrong := pin_problem(tool, program)):
            status, note = "blocked", wrong
        else:
            # Gitleaks reads the stream from a folder outside the target, so no target config applies.
            cwd = scratch.name if tool == "gitleaks" else imports if tool == "import-linter" else target
            result = subprocess.run(run_argv or [program, *argv[1:]], cwd=cwd, env=gate_env,
                                    capture_output=True, input=stream if tool == "gitleaks" else None)
            output = result.stdout + result.stderr
            status = "pass" if result.returncode == 0 else "fail"
            # The evidence keeps a hash and one line; whoever has to fix the failure needs the tool's own words.
            shown_output = "" if status == "pass" else tail(output, folders)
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
            elif tool == "import-linter" and status == "pass" and not contracts_checked(output):
                # No count in the output is not a pass either: code in the target could have ended the run.
                status, exit_code = "blocked", None
                note = ("import-linter found no contracts, so nothing was checked" if contracts_checked(output) == 0
                        else "import-linter did not report its contracts, so nothing is known to be checked")
            elif (tool == "osv-scanner" and result.returncode >= 127
                  and re.search(rb"tls: failed to verify certificate: x509:", output)):
                # No advisory data was read: not a finding about the project. In Claude Code's macOS sandbox Go
                # programs cannot verify TLS unless the sandbox is weakened, which the kit does not do (docs/07).
                status, exit_code = "blocked", None
                note = ("the advisory database could not be reached (TLS could not be verified, as in Claude Code's "
                        "macOS sandbox): run the dependency audit outside the sandbox; CI always runs it")
            elif status == "fail" and count is not None:
                note = f"{tool} found problems in {count} checked files; see its output"

        if loads_target and layout_note:
            note = "; ".join(filter(None, [note, layout_note]))
        if from_tools and exit_code is not None:
            note = "; ".join(filter(None, [note, from_tools]))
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
        if name == "project sync":
            synced = status
        if from_tools and status in OK:
            print(f"NOTE    {name}: {from_tools}")
        print(f"{status.upper():7} {name} ({(completed - started).total_seconds():.1f}s)"
              + (f": {note}" if note and status not in OK else ""))
        if shown_output:
            print(shown_output)
    scratch.cleanup()
    evidence = {"schema_version": 1, "records": records}
    jsonschema.validate(evidence, json.loads(SCHEMA.read_text()))
    evidence_file.write_text(json.dumps(evidence, indent=2) + "\n")
    return 0 if all(r["status"] in OK for r in records) else 1
