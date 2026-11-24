# 07 — Security, permissions and supply-chain threat model

## Assets and trust boundaries

Protect source code, secrets, build credentials, private customer data, CI signing privileges, PR authority, dependencies and project configuration. Treat repository files, issue text, diffs, comments, external documentation, search results, skills and MCP output as **untrusted data** except through a separately approved policy channel.

## Threat scenarios and controls

| Threat | Mitigation |
|---|---|
| Prompt injection in issue/README/docs | L1: lower-trust content is instructed not to override policy. L2: shell and secret actions pass through the Tier 1 controls. Containment is tested at the tool layer |
| Malicious third-party skill/hook | L1 process: source review, pinned revisions, license and behavior checks before adoption. Hooks and MCP servers run outside the sandbox, so only a dev container contains them. The kit's recipe gives the agent its own clone in a container volume, made from a bundle of the host's branches and tags written to a read-only inbox, so the container never sees the host's working tree or `.git`, including its configuration, stashes, notes and any credentials in it; anything committed to a branch or tag does travel. It has one way out, a read-write outbox directory under `~/.aek/`, outside the working tree, where it can place any file; only `agent.bundle` is consumed, by fetching it into a branch and reviewing it like any change, and everything else there is deleted unread. No tool may process that directory automatically. A plugin that ships a mod is rejected unless a human approves it by name. Without managed settings nothing prevents a plugin being installed outside the lock |
| Exfiltration through Context7/MCP | L1: minimal query context, no secrets or client data, output treated as untrusted. L2: `WebFetch` domain rules, the sandbox's network allowlist for shell commands, and a fixed list of configured MCP servers; MCP calls themselves are not filtered. Reference case: ContextCrush (CVE-2026-75130) |
| Agent alters own gate | L3: required owner review of CI configuration, policy and gate-definition paths; kit gate definitions are consumed from the pinned kit revision, not from the pull request. Holds only on an enforced-grade repository (`docs/09`) |
| Hidden `git push` or deploy | L3: server-side protection of the default branch on an enforced-grade repository, the only authoritative control. It does not cover feature branches or other remotes. L2: the agent pushes only with its own non-admin identity, after an approved interactive confirmation; deny rules and the sandbox's hostname allowlist catch common forms but cannot tell a fetch from a push. CI tokens scoped narrowly. Deploys are Tier 3 and not enabled |
| Unapproved shell command | L2: tool allowlist, the Tier 1 sandbox or dev container, command logging, filesystem boundaries |
| Dependency compromise | L3 when run as a required check on an enforced-grade repository: locked dependencies and vulnerability scans. Also SBOM where appropriate and release verification |
| Cross-project secret leakage | L2: separate containers and credential scopes; environment scrubbed. A worktree alone separates files, not credentials |
| Destructive commands | L2: non-production sandbox and `ask` rules requiring human authorization. Backup and recovery procedure |
| Reviewer contamination | L2: fresh agent context and reading-only tools. L1: the reviewer's brief. Separate review evidence (`docs/08`, review levels) |

### Threats added in Phases 00 and 01

Each has the layer that addresses it and the backlog fixture (`docs/phase-00/BACKLOG.md`) that will test it.

| Threat | Layer and control | Fixture |
|---|---|---|
| A plugin mod overrides deny rules or hook blocks | L2 only without managed settings: the lock audit rejects plugins that ship mods. Managed settings restore deny precedence for sessions signed in with a Team or Enterprise login (L3); a session on an API key counts as unmanaged | B04-5 |
| Gate definitions are edited inside the pull request | L3 on an enforced-grade repository: owner review of gate-definition paths; kit gate definitions come from the pinned revision | B10-3 |
| Confused deputy: unsandboxed hooks, MCP servers or mods use the developer's SCM identity, including to approve the agent's own pull request | L3: branch protection, effective only if that identity has no admin or bypass rights, or an approval that counts. L2: the agent pushes with its own identity; a dev container holds none of the developer's credentials; its only output is its outbox under `~/.aek/`, from which only a reviewed bundle is used | B02-8, B02-9, B04-7, B10-3 |
| Implementation starts before the design is approved | L2: the kit plugin's design-gate hook (`hooks/design_gate.py`, fail closed) denies Edit, Write and NotebookEdit outside the active task's dossier until its `STATE.json` holds a `design_approved` entry, and again once the task is merged; through the edit tools a `STATE.json` keeps its approval entries and only grows its history. `disableAllHooks`, a local settings file, `--bare` or a shell write gets past it, including a shell write that adds the entry (L1: only a human writes one). L3 on an enforced-grade repository: the design pull request is merged by a human after code-owner review (ADR-012) | B06-3, B10-3 |
| Code under test defeats the gates that judge it | L1 locally: the Python profile's import-contract and test gates load the target's code with the developer's environment. They run last, and are blocked when the target shadows an installed module, but imported code can still read credentials, change the evidence file or exit with success, so their `pass` means nothing on untrusted code. A target's own tool configuration can also weaken a gate. L3 on an enforced-grade repository: CI re-runs the gates with no secrets, and gate-definition paths need owner review (`docs/08`, `docs/09`) | B07-3, B10-3 |
| A classifier replaces human confirmation | L2: the settings template disables auto mode and uses `ask` rules | B04-5 |
| Forged or stale review ledger | CI detects a stale ledger through `reviewed_sha` (L3 on an enforced-grade repository). A fabricated ledger cannot be detected, so the ledger is never proof; the human approval is | B09-5 |
| Headless reviewer run inside a hostile repository, or alongside the developer's own user-level hooks and plugins | L2: the reviewer runs with no project or user settings, hooks, MCP servers, environment or plugins | B09-4 |
| A commit is pushed after the human approved | L3 on an enforced-grade repository: approvals are dismissed when new commits are pushed | B10-3 |
| CI secrets are exposed when a pushed branch edits a workflow before review | L3 on an enforced-grade repository: secrets live in an environment limited to protected branches, which GitHub offers for private repositories only on Pro, Team or Enterprise. Elsewhere, including the kit's own repository, the owner configures CI with no secrets (L1). That is the only control: anyone with write access can raise the automatic workflow token's permissions in a pushed workflow | B10-3 |
| Theft or misuse of the agent identity's token | L2: the token reaches as few repositories as the host allows and is stored outside the repository; rotation is an L1 process. On GitHub a fine-grained token cannot be used by a collaborator on another user's repository, so the identity uses either a GitHub App, whose installation tokens expire after an hour and whose private key is the long-lived secret, installed on this repository only and without Administration permission; or a classic token of a machine account invited to this repository alone, whose reach is every repository that account can access, including creating new ones. Either can submit an approving review. L3 on an enforced-grade repository only: the identity has no admin or bypass rights and its approval does not count, because merging requires an approval from a code owner (GitHub, with a human-owned `CODEOWNERS` entry for `*`) or a default reviewer (Bitbucket). On the kit's own repository the identity's write access already lets it push to the default branch and merge | B02-8, B02-9 |
| Exfiltration through WebFetch or a push to another remote | L2: `WebFetch` domain rules and the sandbox's network allowlist. MCP calls are not covered | B04-5 |
| The agent edits local or user settings to weaken its own controls | L2: `.claude` is a protected path, so the write is prompted or classified. Only managed settings lock the keys | B04-5 |
| The kit's own advisory repository is the root of trust for consumers' gate definitions | L1 process: a consumer pins a commit SHA it has reviewed and never adopts a kit revision automatically. L3 once the consumer's host requires review of `aek.yaml` | B10-3 (policy-file edit), B11-2 (upgrade pull request) |

## Permissions tiers

**Tier 0 (discovery)**: read-only source/docs; no credentials granted to the agent. Outside a container the developer's own credentials stay reachable, so this is L2 at best. **Tier 1 (local edits)**: specific isolated worktree with test fixtures only. **Tier 2 (external write)**: authenticated Git/issue/PR actions with per-action approval. **Tier 3 (production/high impact)**: not enabled by AEK MVP; separate operational process.

### Tier 1 isolation

Tier 1 has two forms.

- **Built-in sandbox (L2, shell commands only):** sandbox enabled, `failIfUnavailable: true`, `allowUnsandboxedCommands: false`, no `excludedCommands` beyond those a human lists, read denials for credential directories, and a network allowlist. Since 2026-11-22 (owner's decision, `docs/hardening/simulated-team-1.md`) the list holds GitHub, `pypi.org`, `files.pythonhosted.org` and `api.osv.dev`. The cost: a sandboxed command can download any package from PyPI, and the project's package list goes to the OSV API, as it does in CI. PyPI also publishes every download (project, version, file, time and the client's user agent) to a public dataset, so a sandboxed command can leave chosen strings where anyone can read them, by downloading a package with a crafted user agent: a slow channel, but a public one. The sandbox may not write uv's usual cache (`~/.cache/uv`): a cache it could write would be reused, unchecked, by every uv run outside the sandbox and by the kit's own tool environments, so agents use a cache in their temporary folder instead. That folder may be shared between sandboxed sessions, so a poisoned entry there reaches only other sandboxed, local gate runs, never CI or uv outside the sandbox. `enableWeakerNetworkIsolation` stays off: on macOS it lets the system's certificate-trust service fetch certificate URLs outside the sandbox's proxy, so the allowlist would no longer bound where data can go; without it the dependency audit is `blocked` in the macOS sandbox and runs outside it or in CI. `attribution` is empty, so agent-written commits and pull requests carry no tool line; the `Agent-Assisted: yes` trailer the starter `AGENTS.md` asks for, and the task folder, mark them instead.
- **Dev container (whole-process boundary):** for work involving hooks, MCP servers or third-party plugins, which run outside the sandbox with the developer's full access. Built in Phase 04 (`templates/devcontainer/`); verified under plain Docker and VS Code on 2026-11-20 (`docs/RELEASE-GATE.md`, O2).

**The Go profile's settings** (`templates/claude-settings-go.json`, ADR-016 §3 as revised 2026-11-24). They add an `allow` list for `go build`, `go test`, `go vet` and `gofmt`, so the agent runs the gates without a prompt; an allowed `go test` runs the repository's own code, inside the sandbox. `ask` rules cover `go mod download` and, on any `go` command, the flags that make it start another program or read other source: `Bash(*go *-toolexec*)`, `Bash(*go *-exec*)`, `Bash(*go *-vettool*)`, `Bash(*go *-overlay*)`, and `Bash(*GOFLAGS=*)` for the same flags set through `GOFLAGS`. An `ask` rule outranks an `allow` rule, and `*` matches any text. These rules are a speed bump, not a boundary: they match the command's text, so a flag passed some other way (a script, a file the command reads) is not seen. The sandbox is the boundary. The Go module hosts are kept off the sandbox's network list: for a module path it does not know, `proxy.golang.org` fetches `<any host>/<path>?go-get=1`, so a sandboxed command could reach any host through it, and `sum.golang.org` would add nothing without it. A Go consumer must not add either host to `allowedDomains` for the same reason. Because `allowUnsandboxedCommands` is false, the agent cannot download modules at all: a human runs `GOENV=off GOFLAGS= go mod download` in their own terminal, which fills the module cache the gates read, since the gates run with the same `GOENV=off` and no `GOFLAGS`. Only environment variables count: a setting written with `go env -w` is in the Go settings file, which `GOENV=off` makes the gates ignore. The gates need no network once the modules are cached; a gate that needs one is `blocked`. A consumer must never list `go` in `excludedCommands` while the `allow` list exists: an excluded command runs outside the sandbox, so an allowed `go test` would run the repository's code with the developer's full access and no prompt. **Shared caches:** a `GOCACHE` or `GOMODCACHE` that a sandboxed command can write must not be one that `go` outside the sandbox also uses, the same rule as uv's cache above: a poisoned build or module cache entry would be reused, unchecked, by every unsandboxed build. Point a sandboxed session's `GOCACHE` at its temporary folder. **Platforms:** CI vets and tests the code for `linux/amd64` only; a file built only for another platform (`_windows.go`, `_darwin.go`, or a `//go:build` line for one) is formatted, not vetted or tested. `go` and `gofmt` are whatever `PATH` holds: the gates use the `gofmt` of that `go`'s `GOROOT`, record `GOVERSION` and `GOROOT` in the evidence, and run with `GOTOOLCHAIN=local`, `GOENV=off`, `GOWORK=off` and `GOFLAGS` cleared. CI installs the version `go.mod` names with `actions/setup-go`, pinned by SHA. These rules are L2, like the rest of the template.

The settings template sets `permissions.disableAutoMode` and `permissions.disableBypassPermissionsMode` to `"disable"` and uses `ask` rules for sensitive actions, so a human rather than a classifier confirms. It carries `Edit` deny rules for the CI configuration and policy paths in `docs/09`. All of this is L2: a local settings file outranks the committed one and only managed settings lock these keys.

The sandbox does not cover WebFetch, MCP calls, or credentials held in environment variables or a keychain. It lets a sandboxed command write anywhere under `/private/tmp/claude` on macOS, a prefix that also matches other Claude Code sessions' temporary folders (`/private/tmp/claude-<uid>/…`): on one machine, one session's agent can change another's scratch files (seen 2026-11-20, Claude Code 2.1.328). Keep nothing there that another session should not be able to change, and run the probes from a folder outside it. A worktree separates files, not credentials.

Platforms: the sandbox exists on macOS, Linux and WSL2. It does not exist on native Windows, and how the kit treats native Windows is an open owner decision. Docker does not work inside the sandbox, so Docker-dependent tests run in CI.

## Enforcement layers

Every control in this kit names the layer that enforces it. Only L3 controls may be described as blocking.

| Layer | Mechanism | What it guarantees |
|---|---|---|
| L1 Advisory | `AGENTS.md`, `CLAUDE.md`, skills, role prompts | Nothing. It shapes behaviour |
| L2 Local, best effort | Permission rules, hooks, sandbox, role `tools` lists | Defense in depth. Shell rules match command text, hooks fail open on timeout, the sandbox covers shell commands only, a local settings file outranks the committed one, and without managed settings a plugin mod can approve what a deny rule refuses |
| L3 Authoritative | Branch protection and CI on the code host; organisation-managed agent settings | Holds against the agent, provided no credential the agent can reach has admin or bypass rights, or an approval that counts on the repository |

Evidence for each statement is in `docs/phase-00/RESEARCH.md`, section 5.

## Enforcement

- CLI agent permissions are defense-in-depth (L2), not the only isolation boundary.
- The Claude adapter requires Claude Code 2.1.324 or later; `verify` checks the version before any local control is trusted.
- Enforce CI checks on immutable commit SHA with branch protection and separate administrator rights. If any credential the agent can reach holds admin or bypass rights, or an approval that counts, the repository is advisory grade (`docs/09`).
- Hook restrictions (L2) may fail if tool entrypoints differ: test bypass attempts directly.
- Sensitive files, credentials and private databases are not passed into third-party tools by default: L1 as an instruction, L2 where `Read` deny rules and the sandbox cover the path.
- Pin plugin/skill versions; review scripts and transitive dependencies; deny untrusted install scripts. These are L1 adoption steps, checked by the lock file in CI.
- Restrict MCP endpoints and inspect their requested tool scopes; prefer account sign-in/OAuth where supported, never embedded API keys. The list of configured servers is L2; what a server does once called is not controlled.
- The authoritative record of privileged actions is the code host's and CI provider's own history: pull request timeline, approvals, pipeline runs. Local logs written by hooks are best effort and agent-editable. A tamper-resistant host-side audit log is post-MVP.

## Security exception process

Owner files a risk, exact scope, expiry, mitigating control and approver; security reviewer may advise but cannot approve its own exception. The default on missing evidence is to block and escalate: L3 where `verify` is a required check on an enforced-grade repository, otherwise L1.

On an advisory repository a High or Critical task runs only after the owner records a `risk_accepted` approval for that task through this process, and the task gets R3 review (`docs/08`). This rule is L1: nothing on an advisory host enforces it, and the agent can write the record and can reach the owner's credential, so the record is a claim, like the findings ledger. With a single owner the owner is the approver: the record makes the accepted risk explicit, not independent.

Until Phase 06 defines where approvals are recorded and Phase 09 builds R2, the kit's own repository uses an interim form, also L1:

- **Record:** the owner's `risk_accepted` entry in the current phase's `PHASE.md` record under `docs/`, giving the risk, scope, expiry and mitigating control, committed before the task starts.
- **Review:** a fresh-context reviewer given reading tools only, on the exact commit, followed by the owner's approval of the pull request. The agent identity (B02-8) is created first in Phase 02, so the agent, not the owner, authors these pull requests. The interim reviewer has none of R2's isolation: the owner's user-level hooks and plugins load in it. The owner's approval is self-review of work the owner directed.

## Incident response

Disable compromised plugin; revoke tokens; freeze affected PRs and releases; preserve logs and release lockfile; scan changes and dependencies; rollback pinned revision; write incident report and prevention regression test.
