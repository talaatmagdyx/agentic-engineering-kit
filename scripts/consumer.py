"""Consumer install, upgrade, rollback and uninstall (docs/09 "Adoption model", ADR-009; B11-1 to B11-4).

    verify.py --install REV [--owner OWNER] --target DIR   install, upgrade or roll back to REV
    verify.py --consumer-check --target DIR                channels agree and no copy has drifted
    verify.py --uninstall --target DIR                     remove the kit's files, keep modified copies

Templates are read from the kit's git objects at REV, never its working tree, so a copy is exactly what
that revision ships. Each copy is stamped in `aek.copies.json` with the revision, the template and the
SHA-256 of what was written. A file that exists and is not a stamped copy is skipped; a stamped copy the
consumer has changed is reported and left for a human. `aek.yaml` gets `aek_revision` and `profile`; the
adoption grade is a human attestation and is never written here.
"""
import hashlib
import json
import pathlib
import re
import subprocess

KIT = pathlib.Path(__file__).resolve().parent.parent
NO_HOOKS = ["-c", "core.hooksPath=/dev/null", "-c", "core.fsmonitor=false"]
COPIES = {".claude/settings.json": "templates/claude-settings.json",
          ".github/workflows/aek-verify.yml": "templates/ci/github-verify.yml"}
STAMPS, MANIFEST = "aek.copies.json", "aek.yaml"
REVISION = re.compile(r"^aek_revision:\s*\"?([0-9a-f]{40})\"?\s*(?:#.*)?$", re.M)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def git_blob(kit, rev, path):
    result = subprocess.run(["git", *NO_HOOKS, "-C", str(kit), "cat-file", "blob", f"{rev}:{path}"], capture_output=True)
    return result.stdout if result.returncode == 0 else None


def resolve(kit, rev):
    result = subprocess.run(["git", *NO_HOOKS, "-C", str(kit), "rev-parse", "--verify", "--quiet", f"{rev}^{{commit}}"],
                            capture_output=True, text=True)
    return result.stdout.strip() if result.returncode == 0 else None


def render(text, rev, owner):
    return (text.replace("KIT_REVISION_FULL_40_CHARACTER_SHA", rev)
                .replace("OWNER/agentic-engineering-kit", f"{owner}/agentic-engineering-kit")
                .replace("KIT_OWNER/agentic-engineering-kit", f"{owner}/agentic-engineering-kit"))


def unsafe(target, rel):
    """A symlink anywhere on the way would let a copy or a removal land outside the target."""
    path = target
    for part in pathlib.PurePosixPath(rel).parts:
        path = path / part
        if path.is_symlink():
            return f"{rel}: {path.relative_to(target)} is a symlink"
    return None


def load_stamps(target):
    path = target / STAMPS
    return json.loads(path.read_text()) if path.exists() else {"owner": None, "copies": {}}


def write_manifest(target, rev):
    path = target / MANIFEST
    if not path.exists():
        path.write_text(f"aek_revision: {rev}\nprofile: python\n"
                        "# adoption_grade: enforced | advisory, declared by a human (docs/09), never by the agent\n")
        return f"{MANIFEST}: written"
    text = path.read_text()
    new = REVISION.sub(f"aek_revision: {rev}", text) if REVISION.search(text) else f"aek_revision: {rev}\n{text}"
    path.write_text(new)
    return f"{MANIFEST}: aek_revision set"


def install(target, rev, owner=None, kit=KIT):
    """(code, lines). Install, upgrade or roll back: the same move to one revision."""
    full = resolve(kit, rev)
    if not full:
        return 1, [f"BLOCKED {rev} is not a commit of the kit"]
    stamps = load_stamps(target)
    owner = owner or stamps.get("owner")
    if not owner or not re.fullmatch(r"[A-Za-z0-9-]+", owner):
        return 1, ["BLOCKED --owner is needed on the first install (the kit's GitHub owner)"]
    blocked = [p for p in (unsafe(target, rel) for rel in [*COPIES, STAMPS, MANIFEST]) if p]
    if blocked:
        return 1, [f"BLOCKED {b}" for b in blocked]
    lines, code = [], 0
    for rel, template in COPIES.items():
        source = git_blob(kit, full, template)
        if source is None:
            lines.append(f"BLOCKED {rel}: {template} is not in the kit at {full[:12]}")
            code = 1
            continue
        new = render(source.decode(), full, owner).encode()
        path, stamp = target / rel, stamps["copies"].get(rel)
        if stamp and path.exists() and sha256(path.read_bytes()) != stamp["copy_sha256"]:
            lines.append(f"REPORT  {rel}: changed since it was copied; left for a human")
            code = 1
            continue
        if not stamp and path.exists():
            lines.append(f"REPORT  {rel}: exists and is not a kit copy; skipped")
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(new)
        stamps["copies"][rel] = {"revision": full, "template": template, "template_sha256": sha256(source),
                                 "copy_sha256": sha256(new)}
        lines.append(f"WROTE   {rel} at {full[:12]}")
    stamps["owner"] = owner
    (target / STAMPS).write_text(json.dumps(stamps, indent=2, sort_keys=True) + "\n")
    lines.append(f"WROTE   {write_manifest(target, full)}")
    return code, lines


def check(target):
    """(code, lines): both channels name one revision and every stamped copy is as it was written."""
    problems = []
    manifest = (target / MANIFEST).read_text() if (target / MANIFEST).exists() else ""
    found = REVISION.findall(manifest)
    revision = found[0] if len(found) == 1 else None
    if not revision:
        problems.append(f"{MANIFEST} must name one full aek_revision")
    try:
        settings = json.loads((target / ".claude/settings.json").read_text())
        ref = settings["extraKnownMarketplaces"]["aek"]["source"]["ref"]
    except (OSError, ValueError, KeyError, TypeError):
        ref = None
    if ref != revision:
        problems.append(f"the channels differ: {MANIFEST} names {revision}, the marketplace ref is {ref}")
    for rel, stamp in load_stamps(target)["copies"].items():
        path = target / rel
        if unsafe(target, rel) or not path.is_file():
            problems.append(f"{rel}: missing or not a plain file")
        elif sha256(path.read_bytes()) != stamp["copy_sha256"]:
            problems.append(f"{rel}: changed since it was copied at {stamp['revision'][:12]}")
        elif stamp["revision"] != revision:
            problems.append(f"{rel}: copied at {stamp['revision'][:12]}, not the pinned revision")
    if problems:
        return 1, [f"FAIL    consumer: {p}" for p in problems]
    return 0, [f"PASS    consumer: both channels name {revision}; no copy has drifted"]


def uninstall(target):
    """(code, lines): the kit's files go; a copy the consumer changed stays and is reported."""
    blocked = [p for p in (unsafe(target, rel) for rel in [*COPIES, STAMPS, MANIFEST]) if p]
    if blocked:
        return 1, [f"BLOCKED {b}" for b in blocked]
    lines, code = [], 0
    for rel, stamp in load_stamps(target)["copies"].items():
        path = target / rel
        if not path.exists():
            continue
        if sha256(path.read_bytes()) != stamp["copy_sha256"]:
            lines.append(f"REPORT  {rel}: changed since it was copied; left for a human")
            code = 1
            continue
        path.unlink()
        lines.append(f"REMOVED {rel}")
        for parent in path.relative_to(target).parents:
            if parent != pathlib.Path(".") and (target / parent).is_dir() and not any((target / parent).iterdir()):
                (target / parent).rmdir()
    for rel in (STAMPS, MANIFEST):
        if (target / rel).exists():
            (target / rel).unlink()
            lines.append(f"REMOVED {rel}")
    return code, lines
