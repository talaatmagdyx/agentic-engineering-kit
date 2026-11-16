# 09 — Installing, configuring and adopting AEK

## Before install

Confirm local Claude Code / selected agent version, approved platform (GitHub or Bitbucket), Git, supported runtime, permission model, chosen language profile and CI provider. Verify official installation instructions at use time; plugin commands and hook schemas can change. Evaluate all external code and licenses. The Claude adapter requires Claude Code 2.1.324 or later.

## Host capability and adoption grade

What a code host can enforce depends on its plan. Check this before adopting.

| Capability | GitHub Team | GitHub Enterprise Cloud | Bitbucket Cloud Standard | Bitbucket Cloud Premium |
|---|---|---|---|---|
| Block merge on a failed required check | Yes | Yes | No, warning only | Yes |
| Bind the check to a specific source | Yes | Yes | No | Via a required custom merge check |
| Author's own approval excluded | Yes | Yes | Yes | Yes |
| Protect CI configuration from edits inside the pull request | Code-owner review; push rules | Also organisation-level required workflows | No | Workspace dynamic pipelines |

Every repository declares one **adoption grade** in a code-owned file. A human declares it; the agent never writes it.

- **Enforced:** the host blocks merges, protects all three path groups below, and no credential the agent can reach has admin or bypass rights.
- **Advisory:** anything less. Advisory forces beta status, bars High and Critical tasks and is recorded in evidence. Nothing on an advisory host enforces these consequences; they are L1 (`docs/07`).
- An undeclared grade blocks.

A repository's grade is that of its weakest path group:

- **CI configuration:** `.github/**`, `bitbucket-pipelines.yml`.
- **Policy:** `.claude/**`, `.mcp.json`, `AGENTS.md`, `CLAUDE.md`, `CODEOWNERS`, `aek.yaml`.
- **Gate definitions:** tool configuration files, rule and ignore files, the lock manifest.

On GitHub all three are protected by required human code-owner review. On Bitbucket Premium, workspace dynamic pipelines cover the pipeline definition and a required custom merge check covers the other two. Phase 10 proves each mechanism before a repository is declared enforced.

## Recommended adoption modes

1. **Pinned release + bootstrap** (preferred long-term): consume a signed versioned artifact or locked repository revision and render thin configuration files in the consumer.
2. **Git submodule/subtree** (pilot fallback): works offline and pins commit but adds sync friction.
3. **Copy templates** (small MVP only): requires provenance file and update-check script; do not silently overwrite consumer files.
4. **Claude plugin** (later): ship platform adapter once manifests and compatibility tests are validated.

## Consumer manifest (proposed, not implemented)

```yaml
aek_version: "0.1.0"
profile: python
scm: bitbucket
design_approval_required: true
protected_paths:
  - "infra/production/**"
  - ".bitbucket-pipelines.yml"
quality:
  require_independent_review: true
  simplify_after_implementation: true
  max_review_rounds: 3
  required: [lint, types, unit, integration, security, architecture]
context7:
  policy: version_sensitive_external_apis
  fallback: official_pinned_docs
```

## Claude Code adapter

- Root `CLAUDE.md` begins with the import `@AGENTS.md` and then holds concise always-on rules and references, not an encyclopedia. Without the import Claude Code reads `CLAUDE.md` alone and the policy in `AGENTS.md` is not loaded. Keep the file under 200 lines.
- `.claude/skills/<name>/SKILL.md` holds targeted, progressively loaded reusable tasks.
- `.claude/agents/<role>.md` defines bounded roles and prohibited actions.
- `.claude/settings.json` configures the host's supported tool permissions and hooks **after checking the installed version's schema**.
- Context7: install by the officially documented MCP or CLI+Skill mode; verify connectivity and privacy. Use a nonsecret example query.
- Code Simplifier: the kit's `code-simplification` skill, optionally accelerated by the bundled `/simplify`; run only on changed non-test code after tests pass. The Anthropic `code-simplifier` plugin is not enabled.
- Code Review: the kit's tool-restricted reviewer roles on every host. They read a diff file produced by the gate step and return findings, which the caller writes to the ledger. The bundled `/code-review` and the Anthropic Code Review plugin are optional extras, never the gate.

## Consumer repository initialization

```text
consumer-repo/
  AGENTS.md             # policy references and project-specific constraints
  CLAUDE.md             # minimal Claude adapter
  aek.yaml              # pinned kit version/profile
  docs/architecture/    # approved project design and ADRs
  .claude/              # installed adapter/skills (generated or linked)
  .ci/ or host pipeline # independent enforcement owned by maintainers
```

## Setup verification checklist

- Resolve exact kit/upstream versions and digests.
- Check every permission and hook in a disposable repository.
- Verify docs query returns library/version/source.
- Verify a bad lint fixture causes local and CI failure.
- Verify unsafe read/write, push, bypass and secret access against the layer meant to stop each (`docs/07`), writing the expected outcome down first.
- Verify independent reviewer sees diff and generates machine-readable output.
- Verify a failed review cannot be silently marked approved.
- Ensure uninstall removes development tooling without affecting app runtime.

## Upgrade/rollback

Stage upgrades in a pilot repo; run golden tasks and security bypass fixtures; record migration notes and backward compatibility; pin a previous tag for rollback. Don't silently auto-upgrade plugins or rewrite consumer policy files.
