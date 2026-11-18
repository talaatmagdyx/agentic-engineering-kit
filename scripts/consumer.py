"""Consumer install, upgrade, rollback and uninstall (docs/09 "Adoption model", ADR-009; B11-1 to B11-4).

    verify.py --install REV [--owner OWNER] [--host github|bitbucket] --target DIR   install, upgrade or roll back to REV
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
SETTINGS = {".claude/settings.json": "templates/claude-settings.json"}
# The CI stub differs by code host; everything it runs is the same `verify.py --ci` (docs/09).
CI = {"github": {".github/workflows/aek-verify.yml": "templates/ci/github-verify.yml"},
      "bitbucket": {"bitbucket-pipelines.yml": "templates/ci/bitbucket-pipelines.yml"}}
COPIES = {**SETTINGS, **CI["github"]}  # the copies of a consumer with no recorded host
KNOWN = {**SETTINGS, **{rel: template for host in CI.values() for rel, template in host.items()}}


def copies(host):
    return {**SETTINGS, **CI[host]}
STAMPS, MANIFEST = "aek.copies.json", "aek.yaml"
OWNER, SHA, FULL = re.compile(r"[A-Za-z0-9-]+"), re.compile(r"[0-9a-f]{64}"), re.compile(r"[0-9a-f]{40}")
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
    # KIT_OWNER first: OWNER/... is a substring of it.
    return (text.replace("KIT_REVISION_FULL_40_CHARACTER_SHA", rev)
                .replace("KIT_OWNER/agentic-engineering-kit", f"{owner}/agentic-engineering-kit")
                .replace("OWNER/agentic-engineering-kit", f"{owner}/agentic-engineering-kit"))


DOMAIN = re.compile(r"(\*\.)?[a-z0-9-]+(\.[a-z0-9-]+)+")


def added_domains(found, expected):
    """The one edit a consumer may make to its copied settings (docs/09): more entries in the sandbox's
    `allowedDomains`, for its package registries. Returns the added host names when that is the only
    difference from the kit's copy, else None. A bare wildcard or anything that is not a host name is refused."""
    try:
        mine, kit = json.loads(found), json.loads(expected)
        domains, base = mine["sandbox"]["network"]["allowedDomains"], kit["sandbox"]["network"]["allowedDomains"]
    except (ValueError, KeyError, TypeError):
        return None
    if not isinstance(domains, list) or domains[:len(base)] != base:
        return None
    added = domains[len(base):]
    if not all(isinstance(d, str) and DOMAIN.fullmatch(d) for d in added) or len(set(added)) != len(added):
        return None
    mine["sandbox"]["network"]["allowedDomains"] = base
    return added if mine == kit else None


def with_domains(rendered, added):
    settings = json.loads(rendered)
    settings["sandbox"]["network"]["allowedDomains"] += added
    return (json.dumps(settings, indent=2) + "\n").encode()


def unsafe(target, rel):
    """A symlink anywhere on the way would let a copy or a removal land outside the target."""
    path = target
    for part in pathlib.PurePosixPath(rel).parts:
        path = path / part
        if path.is_symlink():
            return f"{rel}: {path.relative_to(target)} is a symlink"
    return None


def load_stamps(target):
    """The consumer's stamps, kept only where they name one of COPIES with a well-formed stamp: the file is
    the consumer's to edit, so it never decides which paths are touched."""
    try:
        data = json.loads((target / STAMPS).read_text())
    except (OSError, ValueError):
        data = {}
    data = data if isinstance(data, dict) else {}
    copies = data.get("copies") if isinstance(data.get("copies"), dict) else {}
    owner = data.get("owner") if isinstance(data.get("owner"), str) and OWNER.fullmatch(data["owner"]) else None
    host = data.get("host") if data.get("host") in CI else "github"  # stamps written before hosts existed name none
    return {"owner": owner, "host": host,
            "copies": {rel: s for rel, s in copies.items() if rel in KNOWN and isinstance(s, dict)
                                       and isinstance(s.get("copy_sha256"), str) and SHA.fullmatch(s["copy_sha256"])
                                       and isinstance(s.get("revision"), str) and FULL.fullmatch(s["revision"])}}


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


def install(target, rev, owner=None, kit=KIT, host=None):
    """(code, lines). Install, upgrade or roll back: the same move to one revision."""
    full = resolve(kit, rev)
    if not full:
        return 1, [f"BLOCKED {rev} is not a commit of the kit"]
    if host is not None and host not in CI:
        return 1, [f"BLOCKED --host must be one of {', '.join(CI)}"]
    stamps = load_stamps(target)
    if host and stamps["copies"] and host != stamps["host"]:
        return 1, [f"BLOCKED the consumer is installed for {stamps['host']}; uninstall before installing for {host}"]
    stamps["host"] = host or stamps["host"]
    wanted = copies(stamps["host"])
    owner = owner or stamps.get("owner")
    if not owner or not OWNER.fullmatch(owner):
        return 1, ["BLOCKED --owner is needed on the first install (the kit's GitHub owner)"]
    blocked = [p for p in (unsafe(target, rel) for rel in [*wanted, STAMPS, MANIFEST]) if p]
    if blocked:
        return 1, [f"BLOCKED {b}" for b in blocked]
    lines, code = [], 0
    for rel, template in wanted.items():
        source = git_blob(kit, full, template)
        if source is None:
            lines.append(f"BLOCKED {rel}: {template} is not in the kit at {full[:12]}")
            code = 1
            continue
        new = render(source.decode(), full, owner).encode()
        path, stamp = target / rel, stamps["copies"].get(rel)
        if stamp and path.exists() and sha256(path.read_bytes()) != stamp["copy_sha256"]:
            # The consumer's own allowed domains are carried to the new copy; any other change is a human's.
            old = git_blob(kit, stamp["revision"], template) if rel in SETTINGS else None
            added = added_domains(path.read_bytes(), render(old.decode(), stamp["revision"], owner)) if old else None
            if not added:
                lines.append(f"REPORT  {rel}: changed since it was copied; left for a human")
                code = 1
                continue
            new = with_domains(new, added)
            lines.append(f"KEPT    {rel}: the consumer's allowed domains {', '.join(added)}")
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


def check(target, kit=KIT):
    """(code, lines): both channels name one revision, and each copy is byte for byte what the kit's
    template renders at that revision. The stamps are not trusted here: only their owner is used, and a
    changed owner changes the expected copies too, so it shows in review of `aek.copies.json`."""
    problems, notes = [], []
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
    stamps = load_stamps(target)
    owner = stamps["owner"]
    if not owner:
        problems.append(f"{STAMPS} names no owner")
    for rel, template in copies(stamps["host"]).items():
        path, source = target / rel, git_blob(kit, revision, template) if revision else None
        if unsafe(target, rel) or not path.is_file():
            problems.append(f"{rel}: missing or not a plain file")
        elif revision and source is None:
            problems.append(f"{rel}: {template} at {revision[:12]} is not in this kit checkout")
        elif owner and source is not None and path.read_bytes() != (kit_copy := render(source.decode(), revision, owner).encode()):
            added = added_domains(path.read_bytes(), kit_copy) if rel in SETTINGS else None
            if added:
                notes.append(f"{rel} allows the consumer's own domains: {', '.join(added)}")
            else:
                problems.append(f"{rel}: not the kit's copy at {revision[:12]} (changed, or the consumer's own)")
    if problems:
        return 1, [f"FAIL    consumer: {p}" for p in problems]
    return 0, [f"PASS    consumer: both channels name {revision}; no copy has drifted"] + [f"NOTE    consumer: {n}" for n in notes]


def uninstall(target):
    """(code, lines): the kit's files go; a copy the consumer changed stays and is reported."""
    blocked = [p for p in (unsafe(target, rel) for rel in [*KNOWN, STAMPS, MANIFEST]) if p]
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
