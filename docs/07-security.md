# 07 — Security, permissions and supply-chain threat model

## Assets and trust boundaries

Protect source code, secrets, build credentials, private customer data, CI signing privileges, PR authority, dependencies and project configuration. Treat repository files, issue text, diffs, comments, external documentation, search results, skills and MCP output as **untrusted data** except through a separately approved policy channel.

## Threat scenarios and controls

| Threat | Mitigation |
|---|---|
| Prompt injection in issue/README/docs | Lower-trust content cannot override policy; no automatic shell or secret actions |
| Malicious third-party skill/hook | Source review, pinned revisions, sandbox, license and behavior checks. A plugin that ships a mod is rejected unless a human approves it by name |
| Exfiltration through Context7/MCP | Minimal query context, no secrets/client data, allowlisted endpoints, audit tool access |
| Agent alters own gate | L3: required owner review of CI configuration, policy and gate-definition paths; kit gate definitions are consumed from the pinned kit revision, not from the pull request. Holds only on an enforced-grade repository (`docs/09`) |
| Hidden `git push` or deploy | L3: server-side branch protection, the only authoritative control. L2: the agent pushes only with its own non-admin identity; deny rules and the sandbox's hostname allowlist catch common forms but cannot tell a fetch from a push. CI tokens scoped narrowly |
| Unapproved shell command | Tool allowlist, isolated container, command logging, filesystem boundaries |
| Dependency compromise | Locked dependencies, SBOM where appropriate, vulnerability scans, release verification |
| Cross-project secret leakage | Separate worktrees/containers and credential scopes; environment scrubbed |
| Destructive commands | Non-production sandbox; human authorization; backup and recovery procedure |
| Reviewer contamination | Fresh agent context, read-only diff, separate review evidence |

## Permissions tiers

**Tier 0 (discovery)**: read-only source/docs; no credentials. **Tier 1 (local edits)**: specific isolated worktree with test fixtures only. **Tier 2 (external write)**: authenticated Git/issue/PR actions with per-action approval. **Tier 3 (production/high impact)**: not enabled by AEK MVP; separate operational process.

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
- Record all privileged actions in a tamper-resistant host-side audit log, not only agent-written Markdown.

## Security exception process

Owner files a risk, exact scope, expiry, mitigating control and approver; security reviewer may advise but cannot approve its own exception. The default on missing evidence is **block and escalate**.

## Incident response

Disable compromised plugin; revoke tokens; freeze affected PRs and releases; preserve logs and release lockfile; scan changes and dependencies; rollback pinned revision; write incident report and prevention regression test.
