# 07 — Security, permissions and supply-chain threat model

## Assets and trust boundaries

Protect source code, secrets, build credentials, private customer data, CI signing privileges, PR authority, dependencies and project configuration. Treat repository files, issue text, diffs, comments, external documentation, search results, skills and MCP output as **untrusted data** except through a separately approved policy channel.

## Threat scenarios and controls

| Threat | Mitigation |
|---|---|
| Prompt injection in issue/README/docs | Lower-trust content cannot override policy; no automatic shell or secret actions |
| Malicious third-party skill/hook | Source review, pinned revisions, sandbox, license and behavior checks. A plugin that ships a mod is rejected unless a human approves it by name |
| Exfiltration through Context7/MCP | L1: minimal query context, no secrets or client data, output treated as untrusted. L2: allowlisted endpoints, audited tool access, containment asserted at the tool layer |
| Agent alters own gate | L3: required owner review of CI configuration, policy and gate-definition paths; kit gate definitions are consumed from the pinned kit revision, not from the pull request. Holds only on an enforced-grade repository (`docs/09`) |
| Hidden `git push` or deploy | L3: server-side branch protection, the only authoritative control. L2: the agent pushes only with its own non-admin identity; deny rules and the sandbox's hostname allowlist catch common forms but cannot tell a fetch from a push. CI tokens scoped narrowly |
| Unapproved shell command | L2: tool allowlist, the Tier 1 sandbox or dev container, command logging, filesystem boundaries |
| Dependency compromise | Locked dependencies, SBOM where appropriate, vulnerability scans, release verification |
| Cross-project secret leakage | Separate containers and credential scopes; environment scrubbed. A worktree alone separates files, not credentials |
| Destructive commands | Non-production sandbox; human authorization; backup and recovery procedure |
| Reviewer contamination | Fresh agent context, read-only diff, separate review evidence |

### Threats added by the Phase 00 research

Each has the layer that addresses it and the backlog fixture (`docs/phase-00/BACKLOG.md`) that will test it.

| Threat | Layer and control | Fixture |
|---|---|---|
| A plugin mod overrides deny rules or hook blocks | L2 only without managed settings: the lock audit rejects plugins that ship mods. Managed settings (L3) restore deny precedence | B04-5 |
| Gate definitions are edited inside the pull request | L3 on an enforced host: owner review of gate-definition paths; kit gate definitions come from the pinned revision | B10-3 |
| Confused deputy: unsandboxed hooks, MCP servers or mods use the developer's SCM identity | L3: branch protection, effective only if that identity has no admin or bypass rights. L2: the agent pushes with its own identity; a dev container holds none of the developer's credentials | B02-8, B04-7, B10-3 |
| A classifier replaces human confirmation | L2: the settings template disables auto mode and uses `ask` rules | B04-5 |
| Forged or stale review ledger | L3 on an enforced host: CI checks `reviewed_sha`. The human approval, not the ledger, is the proof | B09-5 |
| Headless reviewer run inside a hostile repository | L2: the reviewer runs with no project settings, hooks, MCP servers, environment or plugins | B09-4 |

## Permissions tiers

**Tier 0 (discovery)**: read-only source/docs; no credentials. **Tier 1 (local edits)**: specific isolated worktree with test fixtures only. **Tier 2 (external write)**: authenticated Git/issue/PR actions with per-action approval. **Tier 3 (production/high impact)**: not enabled by AEK MVP; separate operational process.

### Tier 1 isolation

Tier 1 has two forms.

- **Built-in sandbox (L2, shell commands only):** sandbox enabled, `failIfUnavailable: true`, `allowUnsandboxedCommands: false`, no `excludedCommands` beyond those a human lists, read denials for credential directories, and a network allowlist.
- **Dev container (whole-process boundary):** for work involving hooks, MCP servers or third-party plugins, which run outside the sandbox with the developer's full access. To be confirmed in Phase 04.

The settings template sets `permissions.disableAutoMode` and `permissions.disableBypassPermissionsMode` to `"disable"` and uses `ask` rules for sensitive actions, so a human rather than a classifier confirms. It carries `Edit` deny rules for the CI configuration and policy paths in `docs/09`. All of this is L2: a local settings file outranks the committed one and only managed settings lock these keys.

The sandbox does not cover WebFetch, MCP calls, or credentials held in environment variables or a keychain. A worktree separates files, not credentials.

Platforms: the sandbox exists on macOS, Linux and WSL2. It does not exist on native Windows, and how the kit treats native Windows is an open owner decision. Docker does not work inside the sandbox, so Docker-dependent tests run in CI.

## Enforcement layers

Every control in this kit names the layer that enforces it. Only L3 controls may be described as blocking.

| Layer | Mechanism | What it guarantees |
|---|---|---|
| L1 Advisory | `AGENTS.md`, `CLAUDE.md`, skills, role prompts | Nothing. It shapes behaviour |
| L2 Local, best effort | Permission rules, hooks, sandbox, role `tools` lists | Defense in depth. Shell rules match command text, hooks fail open on timeout, the sandbox covers shell commands only, a local settings file outranks the committed one, and without managed settings a plugin mod can approve what a deny rule refuses |
| L3 Authoritative | Branch protection and CI on the code host; organisation-managed agent settings | Holds against the agent, provided no credential the agent can reach has admin or bypass rights on the repository |

Evidence for each statement is in `docs/phase-00/RESEARCH.md`, section 5.

## Enforcement

- CLI agent permissions are defense-in-depth (L2), not the only isolation boundary.
- The Claude adapter requires Claude Code 2.1.324 or later; `verify` checks the version before any local control is trusted.
- Enforce CI checks on immutable commit SHA with branch protection and separate administrator rights. If any credential the agent can reach holds admin or bypass rights, the repository is advisory grade (`docs/09`).
- Hook restrictions may fail if tool entrypoints differ: test bypass attempts directly.
- Sensitive files, credentials and private databases are never passed into third-party tools by default.
- Pin plugin/skill versions; review scripts and transitive dependencies; deny untrusted install scripts.
- Restrict MCP endpoints and inspect their requested tool scopes; prefer account sign-in/OAuth where supported, never embedded API keys.
- The authoritative record of privileged actions is the code host's and CI provider's own history: pull request timeline, approvals, pipeline runs. Local logs written by hooks are best effort and agent-editable. A tamper-resistant host-side audit log is post-MVP.

## Security exception process

Owner files a risk, exact scope, expiry, mitigating control and approver; security reviewer may advise but cannot approve its own exception. The default on missing evidence is **block and escalate**.

## Incident response

Disable compromised plugin; revoke tokens; freeze affected PRs and releases; preserve logs and release lockfile; scan changes and dependencies; rollback pinned revision; write incident report and prevention regression test.
