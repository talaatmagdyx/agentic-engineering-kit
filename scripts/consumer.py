"""Consumer install, upgrade, rollback and uninstall (docs/09 "Adoption model", ADR-009; B11-1 to B11-4).

    verify.py --install REV [--owner OWNER] [--host github|bitbucket] [--profile python|go] --target DIR
                                                           install, upgrade or roll back to REV
    verify.py --consumer-check --target DIR                channels agree and no copy has drifted
    verify.py --uninstall --target DIR                     remove the kit's files, keep modified copies

Templates are read from the kit's git objects at REV, never its working tree, so a copy is exactly what
that revision ships. Each copy is stamped in `aek.copies.json` with the revision, the template and the
SHA-256 of what was written. A file that exists and is not a stamped copy is skipped; a stamped copy the
consumer has changed is reported and left for a human. `aek.yaml` gets `aek_revision` and `profile`; the
adoption grade is a human attestation and is never written here. A consumer whose `aek.yaml` names no profile is
`python`. The `go` profile (ADR-016) has its own GitHub stub and settings templates and no Bitbucket stub; the
profile is fixed at the first install, and changing it is a separate upgrade task.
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
# Starter files the consumer owns from the first install on: written once where absent, never stamped,
# upgraded or removed. `docs/tasks/` is what switches the design gate on (hooks/design_gate.py).
STARTERS = {"AGENTS.md": "templates/consumer/AGENTS.md", "CLAUDE.md": "templates/consumer/CLAUDE.md",
            "docs/tasks/README.md": "templates/consumer/tasks-README.md", ".gitignore": "templates/consumer/gitignore"}
KNOWN = {**SETTINGS, **{rel: template for host in CI.values() for rel, template in host.items()}}
# The go profile's own templates, for the same paths (ADR-016). It has no Bitbucket stub.
GO = {".claude/settings.json": "templates/claude-settings-go.json", ".github/workflows/aek-verify.yml": "templates/ci/github-verify-go.yml"}
PROFILES = ("python", "go")
PROFILE = re.compile(r"^profile:.*$", re.M)  # every profile line, read or not
# One profile line: a plain, single- or double-quoted name, an optional comment, and a CR from a CRLF file.
PROFILE_VALUE = re.compile(r"profile:[ \t]*(?:\"([\w-]+)\"|'([\w-]+)'|([\w-]+))[ \t]*(?:#.*)?\r?")


def copies(host, profile="python"):
    if profile not in PROFILES:
        raise ValueError(f"unknown profile {profile!r}")
    wanted = {**SETTINGS, **CI[host]}
    return {rel: GO[rel] for rel in wanted} if profile == "go" else wanted


def profile_in(text):
    """(profile, problem) from an aek.yaml's text: python when it names none; a problem when a profile line cannot
    be read, or names a profile more than once or one the kit does not have."""
    lines = PROFILE.findall(text)
    if not lines:
        return "python", None
    read = [PROFILE_VALUE.fullmatch(line) for line in lines]
    found = [next(filter(None, m.groups())) if m else line.strip() for m, line in zip(read, lines)]
    if len(lines) > 1 or not all(read) or found[0] not in PROFILES:
        return "python", f"{MANIFEST} must name the profile once as {' or '.join(PROFILES)}, found {found}"
    return found[0], None


def manifest_profile(target):
    """(profile, problem) for the consumer's aek.yaml (`profile_in`); python when there is none."""
    try:
        text = (target / MANIFEST).read_bytes().decode(errors="replace")
    except OSError:
        text = ""
    return profile_in(text)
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


def is_ancestor(kit, older, newer):
    return subprocess.run(["git", *NO_HOOKS, "-C", str(kit), "merge-base", "--is-ancestor", older, newer],
                          capture_output=True).returncode == 0


def released_commit(kit, rev):
    """Whether `rev` is on the kit's main branch, as the checkout knows it (CI's fetches it as origin/main)."""
    refs = ("refs/remotes/origin/main", "refs/heads/main")
    return any(resolve(kit, ref) and is_ancestor(kit, rev, ref) for ref in refs)


def render(text, rev, owner):
    # KIT_OWNER first: OWNER/... is a substring of it.
    return (text.replace("KIT_REVISION_FULL_40_CHARACTER_SHA", rev)
                .replace("KIT_OWNER/agentic-engineering-kit", f"{owner}/agentic-engineering-kit")
                .replace("OWNER/agentic-engineering-kit", f"{owner}/agentic-engineering-kit"))


# One exact host name: labels of letters, digits and inner hyphens, at least two, the last starting with a
# letter. That refuses every numeric address form, 0x7f.0x1 included. No wildcard: a registry is named host by host.
DOMAIN = re.compile(r"(?=.{1,253}$)[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?(\.[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?)*\.[a-z]([a-z0-9-]{0,61}[a-z0-9])?")


def with_domains(rendered, added):
    """The kit's settings copy with `added` appended to the sandbox's allowed domains, in the one byte form
    a consumer's copy must then have: the kit's own formatting."""
    settings = json.loads(rendered)
    # A host the kit's own template now lists is not carried twice (an upgrade to a template that added it).
    base = settings["sandbox"]["network"]["allowedDomains"]
    settings["sandbox"]["network"]["allowedDomains"] += [d for d in added if d not in base]
    return (json.dumps(settings, indent=2) + "\n").encode()


def added_domains(found, expected):
    """The one edit a consumer may make to its copied settings (docs/09, ADR-015): exact host names appended
    to the sandbox's `allowedDomains`, for its package registries. Returns them when the copy is byte for byte
    the kit's copy with only those names appended, else None. The comparison is of bytes, so a retyped value,
    a duplicate key or any other difference is refused."""
    try:
        domains = json.loads(found)["sandbox"]["network"]["allowedDomains"]
        base = json.loads(expected)["sandbox"]["network"]["allowedDomains"]
    except (ValueError, KeyError, TypeError):
        return None
    if not isinstance(domains, list) or domains[:len(base)] != base:
        return None
    added = domains[len(base):]
    if not added or not all(isinstance(d, str) and DOMAIN.fullmatch(d) for d in added) or len(set(added)) != len(added):
        return None
    return added if found == with_domains(expected, added) else None


def allowed_domains(data):
    """Every string in a settings file's sandbox `allowedDomains`, read leniently: [] when there is none."""
    try:
        found = json.loads(data)["sandbox"]["network"]["allowedDomains"]
    except (ValueError, KeyError, TypeError):
        return []
    return [d for d in found if isinstance(d, str)] if isinstance(found, list) else []


def copy_owner(data):
    """The kit owner a settings copy was rendered for, read from the copy itself, or None. The stamps'
    owner is not used for this: it is rewritten by an install that left the copy alone."""
    try:
        owner = json.loads(data)["extraKnownMarketplaces"]["aek"]["source"]["repo"].split("/")[0]
    except (ValueError, KeyError, TypeError, AttributeError):
        return None
    return owner if OWNER.fullmatch(owner) else None


def carries_domains(kit, rev):
    """Whether the kit at `rev` accepts added domains; an older kit's check fails any changed copy."""
    return b"def added_domains(" in (git_blob(kit, rev, "scripts/consumer.py") or b"")


def unsafe(target, rel):
    """A symlink anywhere on the way would let a copy or a removal land outside the target."""
    path = target
    for part in pathlib.PurePosixPath(rel).parts:
        path = path / part
        if path.is_symlink():
            return f"{rel}: {path.relative_to(target)} is a symlink"
    return None


def load_stamps(target):
    """The consumer's stamps, kept only where they name one of KNOWN with a well-formed stamp: the file is
    the consumer's to edit, so it never decides which paths are touched."""
    try:
        data = json.loads((target / STAMPS).read_text())
    except (OSError, ValueError):
        data = {}
    data = data if isinstance(data, dict) else {}
    copies = data.get("copies") if isinstance(data.get("copies"), dict) else {}
    owner = data.get("owner") if isinstance(data.get("owner"), str) and OWNER.fullmatch(data["owner"]) else None
    # Stamps written before hosts existed name none; anything but a known host name is read as none.
    host = data["host"] if isinstance(data.get("host"), str) and data["host"] in CI else "github"
    return {"owner": owner, "host": host,
            "copies": {rel: s for rel, s in copies.items() if rel in KNOWN and isinstance(s, dict)
                                       and isinstance(s.get("copy_sha256"), str) and SHA.fullmatch(s["copy_sha256"])
                                       and isinstance(s.get("revision"), str) and FULL.fullmatch(s["revision"])}}


def write_manifest(target, rev, profile="python"):
    path = target / MANIFEST
    if not path.exists():
        path.write_text(f"aek_revision: {rev}\nprofile: {profile}\n"
                        "# adoption_grade: enforced | advisory, declared by a human (docs/09), never by the agent\n")
        return f"{MANIFEST}: written"
    text = path.read_text()
    new = REVISION.sub(f"aek_revision: {rev}", text) if REVISION.search(text) else f"aek_revision: {rev}\n{text}"
    if profile != "python" and not PROFILE.search(new):  # a python manifest is left as it was
        new = REVISION.sub(lambda found: f"{found[0]}\nprofile: {profile}", new, count=1)
    path.write_text(new)
    return f"{MANIFEST}: aek_revision set"


def install(target, rev, owner=None, kit=KIT, host=None, profile=None):
    """(code, lines). Install, upgrade or roll back: the same move to one revision."""
    full = resolve(kit, rev)
    if not full:
        return 1, [f"BLOCKED {rev} is not a commit of the kit"]
    if host is not None and host not in CI:
        return 1, [f"BLOCKED --host must be one of {', '.join(CI)}"]
    if profile is not None and profile not in PROFILES:
        return 1, [f"BLOCKED --profile must be one of {', '.join(PROFILES)}"]
    stamps = load_stamps(target)
    if host and stamps["copies"] and host != stamps["host"]:
        return 1, [f"BLOCKED the consumer is installed for {stamps['host']}; uninstall before installing for {host}"]
    stamps["host"] = host or stamps["host"]
    declared, problem = manifest_profile(target)
    if problem:
        return 1, [f"BLOCKED {problem}"]
    named = bool((target / MANIFEST).is_file() and PROFILE.search((target / MANIFEST).read_text()))
    installed = named or stamps["copies"] or (target / MANIFEST).is_file() and REVISION.search((target / MANIFEST).read_text())
    if profile and installed and profile != declared:
        return 1, [f"BLOCKED {MANIFEST} says profile: {declared}; changing a consumer's profile is a separate upgrade "
                   "task (uninstall, then install with the new profile); nothing was changed"]
    profile = profile or declared
    if profile == "go" and stamps["host"] != "github":
        return 1, ["BLOCKED the go profile has no Bitbucket stub (ADR-016): install it for GitHub; nothing was changed"]
    if profile == "go" and git_blob(kit, full, "scripts/go_profile.py") is None:
        return 1, [f"BLOCKED the kit at {full[:12]} has no go profile; nothing was changed"]
    wanted = copies(stamps["host"], profile)
    recorded = stamps.get("owner")  # the owner the existing copies were rendered with
    owner = owner or recorded
    if not owner or not OWNER.fullmatch(owner):
        return 1, ["BLOCKED --owner is needed on the first install (the kit's GitHub owner)"]
    blocked = [p for p in (unsafe(target, rel) for rel in [*wanted, STAMPS, MANIFEST]) if p]
    if blocked:
        return 1, [f"BLOCKED {b}" for b in blocked]
    # Every template is read before anything is written, so a revision that lacks one changes nothing.
    sources = {rel: git_blob(kit, full, template) for rel, template in wanted.items()}
    missing = [f"BLOCKED {rel}: {wanted[rel]} is not in the kit at {full[:12]}; nothing was changed"
               for rel, source in sources.items() if source is None]
    if missing:
        return 1, missing
    # So is every copy's own added domains, against the copy it was made from: a kit that does not accept
    # them refuses the whole move.
    carried, plain, was_for = {}, set(), {}
    for rel, template in wanted.items():
        path, stamp = target / rel, stamps["copies"].get(rel)
        old = git_blob(kit, stamp["revision"], template) if stamp and rel in SETTINGS and path.is_file() else None
        if old is not None:
            was_for[rel] = copy_owner(path.read_bytes()) or recorded or owner
            made_from = render(old.decode(), stamp["revision"], was_for[rel]).encode()
            carried[rel] = added_domains(path.read_bytes(), made_from)
            if path.read_bytes() == made_from:
                plain.add(rel)  # the consumer took its added domains out again: the kit's copy, whatever the stamp's hash
    # A kit that accepts no added domain refuses the whole move while the settings file allows any host its
    # own copy does not. A copy that verifies against the kit template its stamp names counts only the hosts
    # the consumer appended (the move rewrites it); any other copy is read as it is and is not rewritten, so
    # a missing or changed stamp hides nothing.
    refused = []
    if not carries_domains(kit, full):
        for rel in SETTINGS:
            kept = set(allowed_domains(render(sources[rel].decode(), full, owner).encode()))
            if rel in plain:
                extra = []  # exactly the kit's copy it was made from: the move rewrites it, hosts and all
            elif carried.get(rel) is not None:
                # The kit's copy plus appended hosts: only those the consumer appended count. The kit's own
                # hosts (a newer template's) go with the rewrite.
                extra = sorted(set(carried[rel]) - kept)
            else:
                # Read as it is: a copy that does not verify against its stamp is not rewritten by the move, so
                # every host the older kit would not accept must go first, the newer kit's own included.
                extra = sorted(set(allowed_domains((target / rel).read_bytes() if (target / rel).is_file() else b"")) - kept)
            if extra:
                refused.append(f"REPORT  {rel}: allows {', '.join(extra)}, which the kit at {full[:12]} does not accept; "
                               "remove them first; nothing was changed")
    if refused:
        return 1, refused
    lines, code = [], 0
    for rel, template in wanted.items():
        source = sources[rel]
        new = render(source.decode(), full, owner).encode()
        path, stamp = target / rel, stamps["copies"].get(rel)
        if stamp and path.exists():
            # The consumer's own allowed domains are carried to the new copy on every install, judged from
            # the file itself against the copy it was made from; any other change is a human's.
            added = carried.get(rel)
            if added:
                listed = set(allowed_domains(new))
                new = with_domains(new, added)
                kept = [d for d in added if d not in listed]
                lines.append(f"KEPT    {rel}: the consumer's allowed domains {', '.join(kept)}" if kept else
                             f"NOTE    {rel}: the kit's copy now lists the consumer's allowed domains {', '.join(added)}")
            elif rel not in plain and sha256(path.read_bytes()) != stamp["copy_sha256"]:
                lines.append(f"REPORT  {rel}: changed since it was copied; left for a human")
                code = 1
                continue
        # A file with no stamp that is already exactly the kit's copy is adopted: an install that was
        # interrupted before the stamps were written.
        if not stamp and path.exists() and path.read_bytes() != new:
            lines.append(f"REPORT  {rel}: exists and is not a kit copy; skipped")
            if rel in SETTINGS:  # without it the Claude channel names no revision, so the consumer check fails
                lines.append(f"        the kit owns {rel}: move your own rules to .claude/settings.local.json, "
                             "remove the file and install again")
                code = 1
            continue
        if was_for.get(rel, owner) != owner:
            lines.append(f"RESET   {rel}: was rendered for {was_for[rel]}, now for {owner}")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(new)
        stamps["copies"][rel] = {"revision": full, "template": template, "template_sha256": sha256(source),
                                 "copy_sha256": sha256(new)}
        lines.append(f"WROTE   {rel} at {full[:12]}")
    stamps["owner"] = owner
    (target / STAMPS).write_text(json.dumps(stamps, indent=2, sort_keys=True) + "\n")
    lines.append(f"WROTE   {write_manifest(target, full, profile)}")
    for rel, template in STARTERS.items():
        source = git_blob(kit, full, template)  # absent from an older kit: nothing to write
        if source is not None and not (target / rel).exists() and not unsafe(target, rel):
            (target / rel).parent.mkdir(parents=True, exist_ok=True)
            (target / rel).write_bytes(source)
            lines.append(f"WROTE   {rel}: a starter that is yours to edit")
    return code, lines


def check(target, kit=KIT):
    """(code, lines): both channels name one revision, and each copy is byte for byte what the kit's
    template renders at that revision, or that copy with host names appended to the sandbox's allowed domains
    (`added_domains`). The stamps are not trusted: only their owner and host are used. A changed owner changes
    the expected copies, and the CI stub of a host other than the recorded one must not exist, so neither can
    take a file out of the check. `run_ci` also compares the host and the added domains with the base branch."""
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
    profile, problem = manifest_profile(target)
    problems += [problem] if problem else []
    if profile == "go" and stamps["host"] != "github":
        problems.append(f"the go profile has no Bitbucket stub (ADR-016), but {STAMPS} records {stamps['host']}")
        profile = None
    for rel, template in (copies(stamps["host"], profile) if profile else {}).items():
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
    for rel in KNOWN.keys() - copies(stamps["host"]).keys():
        if (target / rel).exists() or (target / rel).is_symlink():
            problems.append(f"{rel}: the CI stub of another host is present, but the consumer is recorded as {stamps['host']}")
    if problems:
        return 1, [f"FAIL    consumer: {p}" for p in problems]
    return 0, [f"PASS    consumer: both channels name {revision}; no copy has drifted"] + [f"NOTE    consumer: {n}" for n in notes]


def base_problems(target, base_ref, kit=KIT):
    """What a pull request may not change about the consumer without a human (docs/09), judged against the
    base branch: the recorded host, and the sandbox's allowed domains. A domain the consumer adds fails its
    own pull request once, like a first adoption, so a green build never widens the sandbox on the
    consumer's word. A domain the kit's own settings template lists at the revision the pull request pins
    does not, when that revision is a released kit commit (on the kit's main) and descends from the base's:
    it went through the kit's own review, and the upgrade that brings it is a High task (docs/16)."""
    def at_base(rel):
        result = subprocess.run(["git", *NO_HOOKS, "-C", str(target), "cat-file", "blob", f"{base_ref}:{rel}"], capture_output=True)
        return result.stdout if result.returncode == 0 else None

    domains = allowed_domains
    if at_base(MANIFEST) is None:
        return []  # a first adoption: there is no base to compare with, and the grade check has already failed it
    problems = []
    # On an adopted base a missing or unreadable file allows nothing and names no host.
    try:
        before = json.loads(at_base(STAMPS) or b"{}").get("host")
    except (ValueError, AttributeError):
        before = None
    before = before if isinstance(before, str) and before in CI else "github"
    if load_stamps(target)["host"] != before:
        problems.append(f"{STAMPS}: the host changed from {before}; that needs an uninstall and a human")
    settings, rel = at_base(".claude/settings.json") or b"{}", ".claude/settings.json"
    if (target / rel).is_file():
        try:
            pinned = REVISION.findall((target / MANIFEST).read_text())
        except OSError:
            pinned = []
        before_rev = REVISION.findall((at_base(MANIFEST) or b"").decode(errors="replace"))
        rev = resolve(kit, pinned[0]) if len(pinned) == 1 else None
        # Waived only for a released kit commit (on the kit's main) that does not go back from the base's:
        # a commit on another kit branch, or a downgrade that restores a host the kit later removed, waives nothing.
        released = bool(rev and released_commit(kit, rev) and len(before_rev) == 1
                        and resolve(kit, before_rev[0]) and is_ancestor(kit, before_rev[0], rev))
        template = git_blob(kit, rev, copies("github", manifest_profile(target)[0])[rel]) if released else None
        kit_hosts = set(domains(template)) if template else set()
        new = sorted(set(domains((target / rel).read_bytes())) - set(domains(settings)) - kit_hosts)
        if new:
            problems.append(f"{rel}: allowed domains not on {base_ref}: {', '.join(new)}; a human approves them, "
                            "and this pull request fails its own check once")
    return problems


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
    if (target / STAMPS).exists():
        (target / STAMPS).unlink()
        lines.append(f"REMOVED {STAMPS}")
    manifest = target / MANIFEST
    if manifest.exists():
        # Only the lines the install wrote go; the grade a human declared, and anything else, stays.
        kept = [line for line in manifest.read_text().splitlines()
                if not re.match(r"aek_revision:|profile:|# adoption_grade: enforced \| advisory, declared by a human", line)]
        if any(line.strip() for line in kept):
            manifest.write_text("\n".join(kept) + "\n")
            lines.append(f"KEPT    {MANIFEST}: the lines the install did not write")
        else:
            manifest.unlink()
            lines.append(f"REMOVED {MANIFEST}")
    return code, lines
