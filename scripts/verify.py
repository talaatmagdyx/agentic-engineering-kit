"""Deterministic checks for the kit repository.

Usage: uv run python -P scripts/verify.py [--root PATH]
       uv run python -P scripts/verify.py --profile python|go --target DIR --evidence FILE
       uv run python -P scripts/verify.py --simplifier-parity TASK_BASE --target DIR --evidence FILE
       uv run python -P scripts/verify.py --risk-floor BASE HEAD [--task ID] | --grade-check --base-ref REF
       uv run python -P scripts/verify.py --ci --profile python|go --base-ref REF --target DIR --evidence FILE
       uv run python -P scripts/verify.py --preflight [--profile go]

Exit code 0 when every check passes, 1 when any check fails. A check that cannot run
(for example a missing tool) fails; it is never reported as passing.
"""
import argparse
import datetime
import importlib.util
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tomllib
from urllib.parse import unquote

EXCLUDED_DIRS = {".git", ".venv", "node_modules", "fixtures"}
# Inline link: ](target) or ](<target with spaces>), optionally followed by a title.
INLINE_LINK = re.compile(r"\]\(\s*(<[^>\n]*>|[^)\s]+)(?:\s+(?:\"[^\"]*\"|'[^']*'|\([^)]*\)))?\s*\)")
# Reference definition: [label]: target
REFERENCE_LINK = re.compile(r"^ {0,3}\[[^\]\n]+\]:\s*(<[^>\n]*>|\S+)", re.M)
EXTERNAL = ("http://", "https://", "mailto:")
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


def link_targets(text):
    for raw in INLINE_LINK.findall(text) + REFERENCE_LINK.findall(text):
        target = raw[1:-1] if raw.startswith("<") else raw
        if target.startswith(EXTERNAL):
            continue
        target = unquote(target.split("#", 1)[0])
        if target:
            yield target


def check_links(root, files):
    failures = []
    base = root.resolve()
    for path in files:
        for target in link_targets(path.read_text()):
            resolved = (path.parent / target).resolve()
            if not resolved.is_relative_to(base):
                failures.append(f"{path.relative_to(root)}: link leaves the repository {target}")
            elif not resolved.exists():
                failures.append(f"{path.relative_to(root)}: broken link {target}")
    return failures


def check_doc_refs(root, files):
    failures = []
    for path in files:
        for ref in set(DOC_REF.findall(path.read_text())):
            # `docs/09` names docs/09-installation.md, so a reference may stop before the title.
            found = (root / ref).exists() or (root / f"{ref}.md").exists() or list(root.glob(f"{ref}-*"))
            if not found:
                failures.append(f"{path.relative_to(root)}: dangling reference `{ref}`")
    return failures


LOCK_FILE = "third-party.lock.toml"
LOCK_FIELDS = {
    "name": str, "source_url": str, "pin_type": str, "pin": str, "license": str, "status": str,
    "scope": str, "permissions": str, "ships_hooks": bool, "ships_mcp": bool, "ships_mods": bool,
    "min_host_version": str, "attribution": str, "evaluation_id": str, "reviewer": str,
    "owner": str, "last_evaluated": datetime.date,
}
OPTIONAL_FIELDS = {"endpoint"}
STATUSES = {"adopted", "approved-pilot", "pilot", "reference", "deferred", "rejected"}
PIN_FORMATS = {"git-sha": re.compile(r"[0-9a-f]{40}"), "sha256": re.compile(r"[0-9a-f]{64}")}


MAY_BE_EMPTY = {"pin", "min_host_version"}


def lock_entry_failures(entry):
    name = entry.get("name")
    label = name if isinstance(name, str) and name.strip() else "unnamed entry"
    failures = []
    for field, kind in LOCK_FIELDS.items():
        value = entry.get(field)
        # A TOML datetime is a datetime.date subclass; the field must be a plain date.
        if value is None or type(value) is not kind:
            failures.append(f"{label}: {field} missing or not {kind.__name__}")
        elif kind is str and field not in MAY_BE_EMPTY and not value.strip():
            failures.append(f"{label}: {field} is blank")
    for field in sorted(set(entry) - set(LOCK_FIELDS) - OPTIONAL_FIELDS):
        failures.append(f"{label}: unknown field {field}")
    status = entry.get("status")
    if not isinstance(status, str) or status not in STATUSES:
        failures.append(f"{label}: unknown status {status!r}")
    if entry.get("ships_mods") is True and status != "rejected":
        # docs/07 allows a by-name approval; the lock has no field for one yet, so any mod fails.
        failures.append(f"{label}: ships a mod, so its status must be rejected (no by-name approval is recorded)")
    pin_type, pin = entry.get("pin_type"), entry.get("pin", "")
    if not isinstance(pin_type, str):
        failures.append(f"{label}: unknown pin_type {pin_type!r}")
    elif pin_type == "hosted-service":
        if pin or not str(entry.get("endpoint", "")).startswith("https://"):
            failures.append(f"{label}: a hosted service has no pin and an https endpoint")
    elif pin_type in PIN_FORMATS:
        if not PIN_FORMATS[pin_type].fullmatch(str(pin)):
            failures.append(f"{label}: pin is not a valid {pin_type}")
        if "endpoint" in entry:
            failures.append(f"{label}: endpoint is only for hosted services")
        if pin_type == "git-sha" and entry.get("source_url") != f"https://github.com/{label}":
            failures.append(f"{label}: source_url must be https://github.com/{label}")
    else:
        failures.append(f"{label}: unknown pin_type {pin_type!r}")
    return failures


def check_lock(root, _files):
    path = root / LOCK_FILE
    if not path.exists():
        return [f"{LOCK_FILE} is missing"]
    try:
        lock = tomllib.loads(path.read_text())
    except tomllib.TOMLDecodeError as error:
        return [f"{LOCK_FILE}: {error}"]
    version = lock.get("schema_version")
    if type(version) is not int or version != 1:
        return [f"{LOCK_FILE}: schema_version must be 1"]
    entries = lock.get("upstream", [])
    if not isinstance(entries, list) or not entries:
        return [f"{LOCK_FILE}: no [[upstream]] entries"]
    failures, seen = [], set()
    for index, entry in enumerate(entries):
        if not isinstance(entry, dict):
            failures.append(f"{LOCK_FILE}: entry {index} is not a table")
            continue
        failures += lock_entry_failures(entry)
        name = entry.get("name")
        if isinstance(name, str):
            if name in seen:
                failures.append(f"{name}: duplicate entry")
            seen.add(name)
    return failures


GRADE = re.compile(r"^adoption_grade:\s*(\S+)\s*(?:#.*)?$", re.M)


def check_grade(root, _files):
    # ponytail: one-key line parse; switch to a YAML parser when aek.yaml grows nested keys.
    path = root / "aek.yaml"
    if not path.exists():
        return ["aek.yaml is missing, so the adoption grade is undeclared"]  # the kit's own repository
    grades = GRADE.findall(path.read_text())
    if len(grades) != 1 or grades[0] not in {"enforced", "advisory"}:
        return [f"aek.yaml: adoption_grade must be declared once as enforced or advisory, found {grades}"]
    return []


# Folders that Python puts on the import path in CI, and what each may contain. Anything else
# could shadow a module (a .py, a package folder, a .pyc or .so), so it is refused.
# ponytail: allowlist per folder; widen it when a new script or test helper is added.
IMPORT_PATH_ALLOWLIST = {
    "tests": (re.compile(r"test_\w+\.py"), {"fixtures", "__pycache__"}),
    "scripts": (re.compile(r"(verify|python_profile|go_profile|simplifier_parity|review|ci_checks|consumer)\.py"), {"__pycache__"}),
}


def check_import_paths(root, _files):
    failures = []
    for folder, (allowed_files, allowed_dirs) in IMPORT_PATH_ALLOWLIST.items():
        base = root / folder
        if not base.is_dir():
            continue
        for entry in sorted(base.iterdir()):
            ok = entry.name in allowed_dirs if entry.is_dir() else bool(allowed_files.fullmatch(entry.name))
            if not ok:
                failures.append(f"{folder}/{entry.name}: not allowed on the import path")
    return failures


# The one committed bytecode file allowed: the shadowing fixture, which is never imported.
BYTECODE_FIXTURES = {"tests/fixtures/shadowing/tests/tomllib.pyc"}


def check_tracked_bytecode(root, _files):
    # Python runs a cached .pyc from __pycache__ in place of its source, so committed bytecode
    # could replace a test or a check without any visible source change. Local caches are
    # untracked and therefore unaffected.
    result = subprocess.run(["git", "-C", str(root), "ls-files", "-z"], capture_output=True, text=True)
    if result.returncode != 0:
        return ["cannot list tracked files with git, so committed bytecode cannot be ruled out"]
    failures = []
    for name in sorted(filter(None, result.stdout.split("\0"))):
        if name in BYTECODE_FIXTURES:
            continue
        parts = pathlib.PurePosixPath(name).parts
        if "__pycache__" in parts or name.endswith((".pyc", ".pyo")):
            failures.append(f"{name}: committed bytecode is not allowed")
    return failures


STANDARD_SKILL_KEYS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
REQUIRED_SKILL_HEADINGS = [
    "When to invoke", "Inputs", "Preconditions", "Steps", "Expected artifacts", "Failure modes", "Permissions",
]
TOP_LEVEL_KEY = re.compile(r"^([A-Za-z0-9_-]+)\s*:", re.M)
FENCE_OPEN = re.compile(r"^ {0,3}(`{3,}|~{3,})")


def without_code_and_comments(text):
    """Drop fenced code blocks (CommonMark: indent up to three spaces; the closing fence uses the
    same character at least as many times) and HTML comments, including an unclosed one."""
    kept, fence = [], None
    for line in text.splitlines():
        if fence is None:
            opened = FENCE_OPEN.match(line)
            if opened:
                fence = opened.group(1)
            else:
                kept.append(line)
        elif re.fullmatch(rf" {{0,3}}{re.escape(fence[0])}{{{len(fence)},}}[ \t]*", line):
            fence = None
    return re.sub(r"<!--.*?(?:-->|\Z)", "", "\n".join(kept), flags=re.S)


def skill_lint_failures(skill_dir):
    """Kit contract on top of the Agent Skills standard (docs/03): standard keys and required headings."""
    label = f"skills/{skill_dir.name}"
    text = (skill_dir / "SKILL.md").read_text()
    if not text.startswith("---\n") or "\n---\n" not in text[4:]:
        return [f"{label}: SKILL.md has no frontmatter block"]
    frontmatter, body = text[4:].split("\n---\n", 1)
    failures = [f"{label}: non-standard frontmatter key {key}"
                for key in TOP_LEVEL_KEY.findall(frontmatter) if key not in STANDARD_SKILL_KEYS]
    visible = without_code_and_comments(body)
    headings = set(re.findall(r"^## (.+?)\s*$", visible, re.M))
    failures += [f"{label}: missing heading ## {h}" for h in REQUIRED_SKILL_HEADINGS if h not in headings]
    evals = skill_dir / "evals"
    if not evals.is_dir() or not any(p.suffix == ".md" and p.is_file() for p in evals.iterdir()):
        failures.append(f"{label}: evals/ has no Markdown case file")
    return failures


def check_skills(root, _files):
    skills = root / "skills"
    folders = sorted(p for p in skills.iterdir() if p.is_dir()) if skills.is_dir() else []
    if not folders:
        return ["skills/ has no skill folders"]
    tool = shutil.which("skills-ref")
    if tool is None:
        return ["skills-ref is not installed; run `uv sync --locked`"]
    failures = []
    for folder in folders:
        if not (folder / "SKILL.md").is_file():
            failures.append(f"skills/{folder.name}: SKILL.md is missing")
            continue
        result = subprocess.run([tool, "validate", folder.name], cwd=skills, capture_output=True, text=True)
        if result.returncode != 0:
            detail = " ".join((result.stdout + result.stderr).split())
            failures.append(f"skills/{folder.name}: skills-ref: {detail}")
        failures += skill_lint_failures(folder)
    return failures


READ_ONLY_TOOLS = {"Read", "Grep", "Glob"}


def check_roles(root, _files):
    """Every kit role is read-only and must say so with a `tools` list (DC-02); no field inherits every tool."""
    roles = sorted((root / ".claude" / "agents").glob("*.md"))
    if not roles:
        return [".claude/agents/ has no role files"]
    failures = []
    for role in roles:
        label = f".claude/agents/{role.name}"
        text = role.read_text()
        frontmatter = text[4:].split("\n---\n", 1)[0] if text.startswith("---\n") else ""
        match = re.search(r"^tools:[ \t]*(.*)$", frontmatter, re.M)
        tools = {t.strip() for t in match.group(1).split(",")} - {""} if match else set()
        if not tools:
            failures.append(f"{label}: no tools list, so the role inherits every tool")
        elif tools - READ_ONLY_TOOLS:
            failures.append(f"{label}: tools beyond {', '.join(sorted(READ_ONLY_TOOLS))}: "
                            f"{', '.join(sorted(tools - READ_ONLY_TOOLS))}")
    return failures


MIN_CLAUDE = (2, 1, 324)  # DC-04: older versions predate fixes the local controls rely on
# The repository root is both the plugin and its marketplace, so the kit's own CLAUDE.md sits at the plugin root.
# Claude Code does not load it from a plugin, which is intended; this one warning is expected, by exact text.
EXPECTED_WARNING = ("root", "CLAUDE.md at the plugin root is not loaded as project context. "
                            "To ship context with your plugin, use a skill (skills/<name>/SKILL.md) instead.")


def claude_version_failures(text):
    match = re.fullmatch(r"(\d+)\.(\d+)\.(\d+) \(Claude Code\)", text.strip())
    if not match:
        return [f"claude --version printed an unrecognised version: {text.strip()!r}"]
    found = tuple(int(part) for part in match.groups())
    if found < MIN_CLAUDE:
        return [f"Claude Code {'.'.join(map(str, found))} is older than the required {'.'.join(map(str, MIN_CLAUDE))}"]
    return []


def plugin_report_failures(report):
    """Read `claude plugin validate --json`: any error, or any warning except the expected one, fails.

    Plugin-directory findings concern Anthropic's listing catalog, not loading, and are not checked."""
    if not isinstance(report, dict) or report.get("success") is not True:
        return ["claude plugin validate did not report success"]
    results = [report.get("manifest")] + list(report.get("contents") or [])
    failures = []
    for result in results:
        if not isinstance(result, dict):
            failures.append("claude plugin validate returned an unreadable result")
            continue
        for error in result.get("errors") or []:
            failures.append(f"plugin validate error: {error}")
        for warning in result.get("warnings") or []:
            if (warning.get("path"), warning.get("message")) != EXPECTED_WARNING:
                failures.append(f"plugin validate warning: {warning.get('path')}: {warning.get('message')}")
    return failures


def check_claude(root, _files):
    tool = shutil.which("claude")
    if tool is None:
        return ["claude is not installed; install the pinned Claude Code version"]
    version = subprocess.run([tool, "--version"], capture_output=True, text=True)
    failures = claude_version_failures(version.stdout)
    result = subprocess.run([tool, "plugin", "validate", "--json", "."], cwd=root, capture_output=True, text=True)
    try:
        report = json.loads(result.stdout)
    except json.JSONDecodeError:
        return failures + [f"claude plugin validate printed no JSON (exit {result.returncode})"]
    return failures + plugin_report_failures(report)


PYPI, PYPI_FILES = "https://pypi.org/simple", "files.pythonhosted.org"
GIT_REV = re.compile(r"#([0-9a-f]{40})$")


def parse_utc(value):
    """An ISO 8601 time with an offset, as an aware datetime; None if it is not one."""
    try:
        moment = datetime.datetime.fromisoformat(value)
    except (TypeError, ValueError):
        return None
    return moment if moment.tzinfo is not None else None


def check_lock_cooldown(root, _files):
    """Check the dates and sources uv.lock records, against the exclude-newer cutoff.

    This reads what uv.lock says about itself, so a forged date passes it. CI also re-resolves
    the lock from PyPI and fails on any difference, which compares against PyPI's real dates.
    Git sources have no upload time; each must match its full-SHA pin in third-party.lock.toml.
    """
    path = root / "uv.lock"
    if not path.exists():
        return ["uv.lock is missing"]
    try:
        lock = tomllib.loads(path.read_text())
    except tomllib.TOMLDecodeError as error:
        return [f"uv.lock: {error}"]
    cutoff_text = lock.get("options", {}).get("exclude-newer")
    cutoff = parse_utc(cutoff_text)
    if cutoff is None:
        return [f"uv.lock: [options] exclude-newer is not an ISO 8601 time, found {cutoff_text!r}"]
    pins = {}
    pin_file = root / LOCK_FILE
    if pin_file.exists():
        for entry in tomllib.loads(pin_file.read_text()).get("upstream", []):
            if isinstance(entry, dict) and entry.get("pin_type") == "git-sha":
                pins[str(entry.get("source_url"))] = entry.get("pin")
    failures = []
    for package in lock.get("package", []):
        label = f"{package.get('name')} {package.get('version')}"
        source = package.get("source", {})
        files = ([package["sdist"]] if "sdist" in package else []) + package.get("wheels", [])
        if "registry" in source:
            if source["registry"] != PYPI:
                failures.append(f"{label}: registry {source['registry']} is not PyPI")
            hosts = {f.get("url", "").split("/")[2] if f.get("url", "").count("/") >= 3 else "" for f in files}
            if hosts - {PYPI_FILES}:
                failures.append(f"{label}: files not served from {PYPI_FILES}")
            times = [parse_utc(f.get("upload-time")) for f in files]
            if not files or None in times:
                failures.append(f"{label}: a registry file has no valid upload-time")
            late = [t for t in times if t is not None and t > cutoff]
            if late:
                failures.append(f"{label}: uploaded {max(late).isoformat()}, after {cutoff.isoformat()}")
        elif "git" in source:
            url = source["git"]
            repo = url.split("?")[0].split("#")[0].removesuffix(".git")
            rev = GIT_REV.search(url)
            if repo not in pins or not rev or rev.group(1) != pins[repo]:
                failures.append(f"{label}: git source does not match its pin in {LOCK_FILE}")
        elif source != {"virtual": "."}:
            failures.append(f"{label}: source {sorted(source)} is not allowed")
    return failures


def design_gate():
    """The state rules shared with the design-gate hook (hooks/design_gate.py)."""
    path = pathlib.Path(__file__).resolve().parent.parent / "hooks" / "design_gate.py"
    spec = importlib.util.spec_from_file_location("design_gate", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def check_dossiers(root, _files):
    tasks = root / "docs" / "tasks"
    if not tasks.is_dir():
        return []
    gate, failures = design_gate(), []
    for dossier in sorted(p for p in tasks.iterdir() if p.is_dir()):
        label = f"docs/tasks/{dossier.name}"
        missing = [name for name in ("TASK.md", "STATE.json") if not (dossier / name).is_file()]
        if missing:
            failures.append(f"{label}: missing {', '.join(missing)}")
            continue
        try:
            state = json.loads((dossier / "STATE.json").read_text())
        except json.JSONDecodeError as error:
            failures.append(f"{label}/STATE.json: not valid JSON ({error.msg})")
            continue
        failures += [f"{label}/STATE.json: {p}" for p in gate.problems(state, dossier.name)]
    current = tasks / "CURRENT"
    if current.is_file() and not (tasks / current.read_text().strip() / "STATE.json").is_file():
        failures.append("docs/tasks/CURRENT does not name a dossier")
    return failures


def check_ledgers(root, _files):
    """Every review ledger in a dossier must be one CI can accept (docs/08, B09-5)."""
    ledgers = sorted((root / "docs" / "tasks").glob("*/FINDINGS*.json"))
    if not ledgers:
        return []
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    import review  # pyright: ignore[reportMissingImports]
    failures = []
    for path in ledgers:
        try:
            written = json.loads(path.read_text())
            problems = review.ledger_problems(root, written)
            if isinstance(written, dict) and written.get("task_id") != path.parent.name:
                problems.append(f"task_id {written.get('task_id')!r} does not match its dossier {path.parent.name!r}")
        except ValueError as error:
            problems = [f"not JSON ({error})"]
        failures += [f"{path.relative_to(root)}: {p}" for p in problems]
    return failures


CHECKS = [
    ("markdown lint", check_lint),
    ("relative links", check_links),
    ("docs references", check_doc_refs),
    ("third-party lock", check_lock),
    ("adoption grade", check_grade),
    ("import path contents", check_import_paths),
    ("committed bytecode", check_tracked_bytecode),
    ("skills", check_skills),
    ("read-only roles", check_roles),
    ("claude version and plugin", check_claude),
    ("dependency age", check_lock_cooldown),
    ("task dossiers", check_dossiers),
    ("review ledgers", check_ledgers),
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


def profile_module(name):
    """The module of a language profile: python when none is named. An unknown name is refused, never run as python."""
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    if name == "go":
        import go_profile  # pyright: ignore[reportMissingImports]
        return go_profile
    if name in (None, "python"):
        import python_profile  # pyright: ignore[reportMissingImports]
        return python_profile
    raise ValueError(f"unknown profile {name!r}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Deterministic checks for the kit repository.")
    parser.add_argument("--root", type=pathlib.Path, default=pathlib.Path(__file__).resolve().parent.parent)
    parser.add_argument("--profile", choices=["python", "go"], help="run a language profile's gates instead of the repository checks")
    parser.add_argument("--target", type=pathlib.Path, help="with --profile: the folder the gates run on")
    parser.add_argument("--evidence", type=pathlib.Path, help="with --profile: where to write the evidence file")
    parser.add_argument("--tools-project", type=pathlib.Path, help="with --profile: the uv project whose lock pins the tools")
    parser.add_argument("--task", help="with --profile: the task dossier's ID")
    parser.add_argument("--simplifier-parity", metavar="TASK_BASE",
                        help="check the uncommitted simplification against the task that started at TASK_BASE")
    parser.add_argument("--review-brief", nargs=2, metavar=("BASE", "HEAD"), help="print the R2 reviewer's brief")
    parser.add_argument("--review-r2", nargs=2, metavar=("BASE", "HEAD"), help="run the R2 reviewer and write --ledger")
    parser.add_argument("--ledger", type=pathlib.Path, help="with --review-r2: where to write the ledger")
    parser.add_argument("--round", type=int, default=1, help="with --review-r2: the review round")
    parser.add_argument("--check-ledger", type=pathlib.Path, metavar="FILE", help="check a review ledger against --target")
    parser.add_argument("--risk-floor", nargs=2, metavar=("BASE", "HEAD"), help="check --task's declared risk against the paths changed")
    parser.add_argument("--report-only", action="store_true",
                        help="with --risk-floor: report the floor when no task is given instead of failing")
    parser.add_argument("--task-metrics", action="store_true", help="print one JSON record per task dossier in --target")
    parser.add_argument("--grade-check", action="store_true", help="check the adoption grade declared on --base-ref")
    parser.add_argument("--base-ref", help="with --grade-check: the base branch's ref, for example origin/main")
    parser.add_argument("--install", metavar="REV", help="install, upgrade or roll back --target to kit revision REV")
    parser.add_argument("--owner", help="with --install: the kit's GitHub owner, needed on the first install")
    parser.add_argument("--host", choices=["github", "bitbucket"],
                        help="with --install: the consumer's code host, which decides the CI stub; github when never given")
    parser.add_argument("--ci", action="store_true",
                        help="run every pull-request check in order: needs --profile, --base-ref, --target and --evidence")
    parser.add_argument("--consumer-check", action="store_true", help="check --target's channels and copied files")
    parser.add_argument("--uninstall", action="store_true", help="remove the kit's files from --target")
    parser.add_argument("--preflight", action="store_true",
                        help="report whether the profile's PATH tools are the pinned versions; installs nothing")
    args = parser.parse_args()

    def installed_profile(repo, flag):
        """The profile aek.yaml names for `repo` (python when it names none); exits when `flag` disagrees (ADR-016)."""
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
        import consumer  # pyright: ignore[reportMissingImports]
        declared, problem = consumer.manifest_profile(repo)
        if problem:
            sys.exit(f"FAIL    profile: {problem}")
        if flag and flag != declared:
            sys.exit(f"FAIL    profile: --profile {flag} disagrees with aek.yaml, which names {declared}")
        return declared

    if args.preflight:
        code, lines = profile_module(args.profile).preflight()
        print("\n".join(lines))
        sys.exit(code)
    if args.install or args.consumer_check or args.uninstall:
        if not args.target:
            parser.error("--install, --consumer-check and --uninstall need --target")
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
        import consumer  # pyright: ignore[reportMissingImports]
        target = args.target.resolve()
        if args.consumer_check and args.profile:
            installed_profile(target, args.profile)
        if args.install:
            code, lines = consumer.install(target, args.install, args.owner, host=args.host, profile=args.profile)
        else:
            code, lines = consumer.check(target) if args.consumer_check else consumer.uninstall(target)
        print("\n".join(lines))
        sys.exit(code)
    if args.ci:
        if not (args.profile and args.base_ref and args.target and args.evidence):
            parser.error("--ci needs --profile, --base-ref, --target and --evidence")
        profile = installed_profile(args.target.resolve(), args.profile)
        # The profile CI runs is the base branch's, read as the kit revision is: a pull request cannot pick another.
        import consumer  # pyright: ignore[reportMissingImports]
        base = subprocess.run(["git", *consumer.NO_HOOKS, "-C", str(args.target), "cat-file", "blob", f"{args.base_ref}:aek.yaml"],
                              capture_output=True)
        if base.returncode != 0:
            sys.exit(f"FAIL    profile: aek.yaml cannot be read on {args.base_ref}, so the profile CI must run is unknown "
                     "(a first adoption has no aek.yaml on its base and needs human review)")
        before, problem = consumer.profile_in(base.stdout.decode(errors="replace"))
        if problem:
            sys.exit(f"FAIL    profile: on {args.base_ref}, {problem}")
        if before != profile:
            sys.exit(f"FAIL    profile: the base branch's aek.yaml names {before} and the pull request's names {profile}; "
                     "changing a consumer's profile is a separate High upgrade task")
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
        import ci_checks  # pyright: ignore[reportMissingImports]
        sys.exit(ci_checks.run_ci(args.target.resolve(), args.base_ref, args.evidence, (args.tools_project or ci_checks.KIT).resolve(),
                                  profile))
    if args.task_metrics:
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
        import ci_checks  # pyright: ignore[reportMissingImports]
        for row in ci_checks.task_metrics((args.target or args.root).resolve()):
            print(json.dumps(row))
        sys.exit(0)
    if args.risk_floor or args.grade_check:
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
        import ci_checks  # pyright: ignore[reportMissingImports]
        repo = (args.target or args.root).resolve()
        if args.risk_floor:
            code, line = ci_checks.check_risk(repo, *args.risk_floor, args.task, report_only=args.report_only)
        elif not args.base_ref:
            parser.error("--grade-check needs --base-ref")
        else:
            code, line = ci_checks.check_grade(repo, args.base_ref)
        print(line)
        sys.exit(code)
    if args.review_brief or args.review_r2 or args.check_ledger:
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
        import review  # pyright: ignore[reportMissingImports]
        repo = (args.target or args.root).resolve()
        if args.review_brief:
            try:
                print(review.brief(repo, *args.review_brief, args.task))
            except ValueError as error:
                sys.exit(f"BLOCKED review brief: {error}")
            sys.exit(0)
        if args.review_r2:
            if not args.ledger:
                parser.error("--review-r2 needs --ledger")
            sys.exit(review.run_r2(repo, *args.review_r2, args.ledger, args.task, args.round))
        sys.exit(review.check_ledger(repo, args.check_ledger, args.base_ref))
    if args.simplifier_parity:
        if not args.target or not args.evidence:
            parser.error("--simplifier-parity needs --target and --evidence")
        top = subprocess.run(["git", "-C", str(args.target), "rev-parse", "--show-toplevel"], capture_output=True, text=True)
        profile = installed_profile(pathlib.Path(top.stdout.strip()) if top.returncode == 0 else args.target.resolve(), args.profile)
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
        import simplifier_parity  # pyright: ignore[reportMissingImports]
        sys.exit(simplifier_parity.run(args.target, args.simplifier_parity, args.evidence,
                                       args.tools_project or simplifier_parity.profile.KIT, profile))
    if args.profile:
        if not args.target or not args.evidence:
            parser.error("--profile needs --target and --evidence")
        module = profile_module(args.profile)
        sys.exit(module.run(args.target, args.evidence, args.tools_project or module.KIT, args.task))
    sys.exit(run(args.root.resolve()))
