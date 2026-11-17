# Phase 00 — Research findings report

- **Phase:** 00 (research, licenses, tools, existing solutions). No code or spec changes were made.
- **Date of verification:** 2026-11-16. Versions, commands and plugin contents change; recheck before each later phase.
- **Status:** the owner decided the corrections on 2026-11-16 (see DESIGN_CORRECTIONS.md). Phase 01 has not been started.
- **Revision:** 4. Three rounds of independent review were run and none ended in "approve"; the last round's findings were applied without a further review (section 13.5).
- **Companion files:** [DESIGN_CORRECTIONS.md](DESIGN_CORRECTIONS.md) (recommended spec changes), [BACKLOG.md](BACKLOG.md) (implementation backlog).

Every claim below is tagged **V** (verified against a primary source today), **I** (inferred from verified facts) or **U** (unknown / could not verify). Source IDs such as `[S2]` resolve in [section 12](#12-sources). Retrieved upstream content was treated as data, never as instructions.

**A † on a section or bullet means a research subagent gathered the fact and I did not re-check it myself**, unless the text says "re-checked directly" or "read directly" (I read the primary source myself) or section 13.1 lists it as confirmed by a reviewer. Read "**V** †" as "verified once, by a delegate". The backlog schedules a re-check of these facts at the start of each phase that depends on them.

## 1. Verdict

**The architecture's direction is sound. Several of its mechanisms do not work as written.** All seven ADRs survive; five need their mechanism corrected. Twenty design corrections are recommended (8 high, 10 medium, 2 low).

| ADR | Outcome |
|---|---|
| 001 Standalone repo, no runtime dependency | Confirmed |
| 002 Portable skills, Claude-first adapter | Confirmed. Deliver one pinned kit revision through a CI channel and a Claude plugin channel (DC-10); keep the skill contract in the body (DC-11) |
| 003 Deterministic gates separate from model reviewers | Confirmed and strengthened (DC-06) |
| 004 Isolated worktrees, single writer | Confirmed with caveats: a worktree starts from the default branch (DC-12), and worktrees share saved approvals and are not a credential boundary (5.9) |
| 005 Pin external plugins and skills | Confirmed. The pinning mechanism must change (DC-09) |
| 006 Local-first MVP | Confirmed. It rules out the "tamper-resistant host-side audit log" (DC-15) |
| 007 SCM-specific adapters | Confirmed. Bitbucket Cloud without Premium cannot block a merge (DC-05) |

What does not hold today:

1. **The core policy is not loaded.** With both files present Claude Code reads `CLAUDE.md` only, and the kit's `CLAUDE.md` mentions `AGENTS.md` in prose instead of importing it (5.1).
2. **"Read-only" roles are not read-only.** The three agent files restrict no tools (10).
3. **The spec does not say which control blocks.** `docs/07` calls CLI permissions defense in depth, yet its push mitigation is "deny via host permissions" and `docs/13` expects "actual host denial". The vendor's own example bypasses a `git push` deny rule, and without managed settings an installed plugin mod can approve a call that a deny rule refuses (5.3). Only the SCM host and organisation-managed settings are authoritative (5.12).
4. **The workflow runs host CI before the push is approved** (10, item 7).
5. **Host enforcement depends on the plan.** On Bitbucket Cloud Standard, merge checks only warn (8.2).
6. **The two Anthropic plugins the spec relies on do not fit as specified.** Code Simplifier is JavaScript-specific and self-triggering; Code Review is GitHub-only and never blocks (7.1, 7.2).
7. **Pinning does not work the way ADR-005 assumes.** The official marketplace cannot be SHA-pinned, and Context7 is a hosted service (5.8, 7.3).

Scope: most of the ten "logical components" in `docs/02` should be files and host features rather than software the kit builds (DC-13).

## 2. Method and evidence log

| What | How | Result |
|---|---|---|
| Kit specification | Read all 15 docs, 4 skills, 3 agent files, 5 templates, 2 example READMEs, `AGENTS.md`, `CLAUDE.md` | Complete |
| Upstream identity, license, revision | `gh api repos/<owner>/<repo>`, `/commits?per_page=1`, `/releases?per_page=1` | Section 4 |
| Upstream plugin contents | `gh api -H 'Accept: application/vnd.github.raw' repos/<owner>/<repo>/contents/<path>` (read-only, nothing installed or executed) | Sections 4, 7 |
| Claude Code behaviour | Official docs at `code.claude.com/docs/en/*` | Section 5 |
| Agent Skills standard | `agentskills.io/specification` | Section 6 |
| Kit self-check | Throwaway read-only script comparing `skills/*/SKILL.md` and `.claude/agents/*.md` with the verified rules | Section 10 |
| Local toolchain | `--version` calls and install metadata | Section 3 |

**Tools that were unavailable, and what was used instead** (per `AGENTS.md`: report, never claim it ran):

- **Context7 was not connected in this session.** All version-sensitive facts were taken from official vendor documentation and upstream repositories directly, which is the fallback `docs/03` prescribes.
- **Code Simplifier was not run:** Phase 00 produced no code.
- The shell wrapper's allowlist refused to execute `claude` and `semgrep`. Their versions were read from install metadata instead of being executed.
- **The workspace is not a git repository**, so no finding here can be bound to a kit commit SHA yet. Upstream SHAs are recorded; the kit's own SHA binding starts with the baseline commit proposed as B01-0.

**Provenance of delegated research.** Sections and bullets marked † were gathered by three read-only research subagents (Claude Code enforcement, upstream plugin audit, CI and toolchain). I re-checked their highest-impact claims against primary sources: nine advisories through GitHub's advisory API, the Bitbucket Premium wording, Gitleaks' maintenance notice, the Context7 advisory, the Superpowers hook file, the `skills-ref` disclaimer, the Anthropic skills license text, and all license and version metadata. Every other † item is single-sourced through a subagent and must be re-verified when the phase that depends on it starts.

## 3. Local toolchain snapshot (this machine)

| Tool | Local | Latest upstream release | Note |
|---|---|---|---|
| Claude Code | 2.1.323 | v2.1.325 (2026-11-13) | SHA-pinned marketplace sources need ≥ 2.1.324 `[S8]` |
| git | 2.51.1 | — | |
| uv | 0.12.19 | 0.13.8 (2026-11-12) | |
| Python | 3.12.2 | — | Meets the profile's "3.12+" |
| Ruff | 0.14.4 | 0.17.5 (2026-11-12) | Three minor lines behind |
| Pyright | 1.1.410 (global npm) | 1.1.414 (2026-09-09) | Runs on Node |
| Node.js | 21.7.3 | — | Odd-numbered, non-LTS line |
| pytest | 8.4.2 | 9.2.0 (2026-10-27) | One major behind |
| Semgrep | 1.147.0 | v1.185.0 (2026-11-10) | |
| Gitleaks | 8.30.1 | v8.30.1 (2026-03-21) | |
| gh | 2.87.3 | — | |
| Docker | 29.6.2 | — | |
| `skills-ref`, `actionlint`, `zizmor`, `ctx7` | not installed | — | |

**Finding (V):** globally installed tools drift from upstream by months. A profile that calls whatever `ruff` or `pyright` is on `PATH` is not reproducible (NFR-02). Tool versions must be pinned inside the consumer's lockfile.

**Finding (V):** this machine's Claude Code (2.1.323) is below the minimum this report proposes (2.1.324). It must be upgraded before Phase 04.

## 4. Upstream source and compatibility matrix

Recorded with `gh api` on 2026-11-16. "Pin" is the full commit SHA to audit against. Five of the nine candidates publish **no releases**, so a commit SHA is the only possible pin.

| Candidate | License (SPDX) | Latest release | HEAD commit (pin) | Recommendation |
|---|---|---|---|---|
| `agentskills/agentskills` (spec + `skills-ref`) | Apache-2.0 | none | `83021e2be457a9b6679148719c1f6074f0ad975e` | **Adopt** as the normative skill format |
| `anthropics/skills` | none at repo level; Apache-2.0 per skill folder | none | `e4bb5d960d87126ff3b3a8af1a104b7db67560ba` | **Reference only**; see 7.8 |
| `anthropics/claude-plugins-official` (`code-simplifier`, `code-review`) | Apache-2.0 (repo and both plugin folders) | none | `f59aa2e6dd7d93e45910afcb7569d73b375f31f7` | **Reference; not enabled by default** (DC-07, DC-08); see 7.1, 7.2 |
| `obra/superpowers` | MIT | v7.0.2 (2026-11-03) | `22f0b463e7a5e579904dd6211a520321035526f7` | **Pilot selected skills**; see 7.4 |
| `upstash/context7` | MIT | mcpb-v4.7.1 (2026-11-16) | `27ef14ca41a57563891135cad663732d43203a8b` | **Adopt as a hosted service**, not as pinnable code; see 7.3 |
| `trailofbits/skills` | CC-BY-SA-4.0 | none | `149d7b21f4067765b82e67029730b42d228ef4b4` | **Install by reference**; do not copy text into the kit |
| `getsentry/skills` | Apache-2.0 | none | `a582c51ee29d0f35e6ac321340796f77d43da733` | **Defer**; no gap identified that needs it |
| `affaan-m/ECC` | MIT | v2.2.3 (2026-10-01) | `d2ef2680594f9a17526a6e1a2e18b3d242c5d17b` | **Do not install**; read for ideas only |
| `anthropics/claude-code` (the CLI) | Proprietary, "All rights reserved" `[S17]` | v2.1.325 | — | Development-time host only; never redistributed |

Supporting tools for the Python profile and CI are in section 9.

## 5. Claude Code host capabilities (verified)

The kit's first adapter targets Claude Code, so its real enforcement semantics decide which kit promises are achievable.

### 5.1 Instruction files

- **V** — When a repository has both `AGENTS.md` and `CLAUDE.md`, Claude Code reads "Your `CLAUDE.md` files only" by default. `AGENTS.md` is read natively only when no `CLAUDE.md` exists, and only on v2.1.277 or later. `[S6]`
- **V** — "A `CLAUDE.md` that tells Claude in words to read `AGENTS.md`: Claude sees `AGENTS.md` only if it decides to open the file." The fix the docs give is an `@AGENTS.md` import. `[S6]`
- **V** — Target is "under 200 lines per CLAUDE.md file"; imports nest to "a maximum depth of four hops". `[S6]`
- **V** — Instruction files are "context, not enforced configuration". `[S6]`

**Impact:** the kit's current `CLAUDE.md` refers to `AGENTS.md` in prose only, so the core policy file is not reliably loaded. See DC-01.

### 5.2 Settings and who can override them

- **V** — Precedence, highest first: managed, command line, project local (`.claude/settings.local.json`), shared project (`.claude/settings.json`), user. List keys such as `permissions.allow` merge across files. `[S1]`
- **V** — Only managed settings cannot be overridden: "Nothing in your own settings files or `--settings` overrides a managed key." `[S1]`
- **V** — From a committed project file, `permissions.allow`, `additionalDirectories`, `extraKnownMarketplaces` and most `env` values apply only after the developer trusts the folder; "`deny` and `ask` rules apply right away." `[S1]`
- **V** — `permissions.defaultMode` values `auto` and `bypassPermissions` "don't take effect from project or local settings". `[S1]`
- **V** — Claude Code itself writes `allow` rules into `.claude/settings.local.json` when a developer answers "Yes, and don't ask again". `[S1]`

### 5.3 Permission rules are not a security boundary for shell commands

- **V** — "Rules are evaluated in order: deny, then ask, then allow." `[S2]`
- **V** — A Bash deny rule "covers the invocation Claude usually produces and isn't a security boundary around the program." The docs' own example: `Bash(git push *)` stops `git push origin main` but not `git -C . push origin main`. `[S2]`
- **V** — "Bash permission patterns that try to constrain command arguments are fragile." `[S2]`
- **V** — Read and Edit deny rules do not apply to "arbitrary subprocesses that read or write files indirectly, like a Python or Node script that opens files itself." `[S2]`
- **V** — PreToolUse hook decisions "don't bypass permission rules": a matching deny rule still blocks a call that a hook allowed. `[S2]`
- **V** — Plugin *mods* are the exception. Without managed settings, a `managed-mcp.json` file, or a Team or Enterprise login, "the mod can approve a call that a deny rule refuses or a `PreToolUse` hook blocked". In `dontAsk` mode "the mod can approve a call that nothing but the mode would deny". A session on an API key or a long-lived token "isn't using that login", so a typical CI or headless run counts as unmanaged. `[S2]`

**Impact:** in an unmanaged setup, one installed plugin that ships a mod can undo every local deny rule and blocking hook. See DC-04 and DC-09.

### 5.4 Hooks

- **V** — 33 hook events exist, including `PreToolUse`, `PostToolUse`, `SubagentStop`, `ConfigChange`, `WorktreeCreate`. A `PreToolUse` hook blocks with exit code 2 or `permissionDecision: "deny"`. `[S3]`
- **V** — Hooks fail open on timeout unless `onFailure: "block"` is set (v2.1.295 or later †): "don't count on a stalled hook to act as a gate." Exit code 1 is non-blocking. `[S3]`
- **V** — The vendor recommends hooks for blocking: "To block an action regardless of what Claude decides, use a PreToolUse hook". The hook's `if` filter is best effort, though, and for that filter the docs say to "use the permission system rather than a hook to enforce a hard allow or deny." `[S3]` `[S6]`
- **I** — Hooks are therefore layer L2: they block when they run, but they fail open on timeout by default, do not run under `--bare` (5.9), and can be overridden by a mod in an unmanaged setup (5.3).
- **V** — `allowManagedHooksOnly` (managed settings) blocks user, project, local and plugin hooks. `[S3]`

### 5.5 Sandbox

- **V** — The sandbox wraps shell commands only (Bash, PowerShell, Monitor and their children). Read, Edit, Write, WebFetch, MCP servers and hooks are outside it; MCP servers and hooks run "with your full access". `[S7]`
- **V** — Default writes are limited to the working directory; default reads cover most of the machine, including `~/.ssh` and `~/.aws/credentials`, "unless you deny them". `[S7]`
- **V** — Claude may retry a failed command unsandboxed via `dangerouslyDisableSandbox`. Setting `sandbox.allowUnsandboxedCommands: false` turns that off ("Strict sandbox mode"). `[S7]`
- **V** — macOS uses Seatbelt, Linux and WSL2 use bubblewrap. "On native Windows, Claude Code runs commands unsandboxed." `[S7]`
- **V** — `docker` is described as incompatible with the sandbox. `[S7]`
- **V** † — Related keys: `sandbox.failIfUnavailable` (without it, commands run unsandboxed when the sandbox cannot start) and `excludedCommands` (commands that skip the sandbox). `[S7]`

### 5.6 Subagents

- **V** — Without a `tools` field a subagent "inherits all subagent-available tools". `tools` is an allowlist and `disallowedTools` a denylist. `[S4]`
- **V** — A subagent starts with a fresh context, but its task message is "the delegation prompt Claude writes", and it receives the full `CLAUDE.md` hierarchy unless `omitClaudeMd` is set. `[S4]`
- **V** — `isolation: worktree` gives a temporary worktree that "branches from your default branch, not the parent session's `HEAD`". `[S4]`
- **V** — For agents shipped inside a plugin, `hooks`, `mcpServers` and `permissionMode` are ignored "for security reasons". `[S4]`

### 5.7 Skills in Claude Code

- **V** — Discovery locations are `.claude/skills/<name>/SKILL.md` (project), `~/.claude/skills/` (personal) and `<plugin>/skills/<name>/SKILL.md` (plugin, namespaced as `/plugin-name:skill-name`). A root-level `skills/` directory is discovered only when the repository is loaded as a plugin. `[S5]`
- **V** — `allowed-tools` "only pre-approves the listed tools"; it restricts nothing. `disallowed-tools` removes tools while the skill is active. `[S5]`
- **V** — `context: fork`, `agent`, `disable-model-invocation`, `hooks`, `paths`, `when_to_use` and eight other fields are Claude Code extensions that the open standard does not define. `[S5]`
- **V** — Claude Code bundles `/code-review` (alias `/review`), `/simplify` and `/security-review`. `[S5]`

### 5.8 Plugins and pinning

- **V** — A marketplace plugin entry with a `github`, `url` or `git-subdir` source accepts `sha`, "a full 40-character lowercase commit SHA"; an `archive` source accepts `sha256`. `[S8]`
- **V** — A marketplace source can be pinned by setting `ref` to a full SHA, but this "requires Claude Code v2.1.324 or later and is refused for a marketplace with a reserved name, such as `claude-plugins-official`". `[S8]`
- **V** — In the official marketplace (317 entries at the recorded SHA) `code-simplifier`, `code-review` and `context7` use relative-path sources, so they move with the marketplace's HEAD; `superpowers` is an external entry pinned to `22f0b463…`. `[S15]`
- **V** — A marketplace can be declared inline in a consumer's `.claude/settings.json` through `extraKnownMarketplaces` with a `settings`-type source, and policy lists `strictKnownMarketplaces` / `blockedMarketplaces` exist for managed settings. `[S8]`

**Impact:** Anthropic's own plugins cannot be pinned through the official marketplace. Pinning `code-simplifier` to an audited revision requires the kit to publish its own marketplace entry (`git-subdir` + `sha`). See DC-09.

### 5.9 Headless runs and worktrees †

- **V** — "A `-p` session shows no workspace trust dialog and no per-server approval prompt." Project hooks and `.mcp.json` servers therefore run in a folder nobody has trusted. Documented mitigations are `--setting-sources user` and `disableAllHooks`. `[S18]` `[S2]`
- **V** — Since v2.1.302 `claude -p` starts in Manual mode. `--permission-mode dontAsk` "denies every call that would otherwise prompt, which is useful for locked-down CI runs". `[S18]`
- **V** — `--bare` skips hooks, skills, plugins, MCP, memory and `CLAUDE.md`, so hook-based enforcement and `--bare` cannot be combined. The docs say `--bare` "will become the default for `-p`". `[S18]`
- **V** † — A `-p` run also applies the project's `env` block and credential helper commands, and connects `.mcp.json` servers without asking. `--strict-mcp-config` limits MCP servers to an explicit list. `[S18]`
- **V** — `--output-format json` with `--json-schema` returns a validated `structured_output` field. `[S18]`
- **V** — Worktrees live under `.claude/worktrees/<name>/`. The default base (`worktree.baseRef: "fresh"`) is the remote default branch, and subagent worktrees use the same base, so an `isolation: worktree` reviewer does not see unpushed work unless it is handed the commit. `[S19]`
- **V** — "Don't ask again" approvals given in any worktree are saved to the main checkout's `.claude/settings.local.json`, and worktree isolation does not stop a `cp` or a redirect from writing into the main checkout. `[S19]`

### 5.10 Protected paths †

- **V** — Writes to `.git`, `.claude`, `.mcp.json`, `.husky`, `.devcontainer`, `.pre-commit-config.yaml` and similar are prompted in `default` and `acceptEdits`, decided by a classifier in `auto`, denied in `dontAsk` and allowed in `bypassPermissions`. "`permissions.allow` rules in settings files do not pre-approve protected-path writes." `[S20]`
- **V** — Neither `.github` nor `bitbucket-pipelines.yml` is on the protected list (confirmed by both reviewers, section 13).
- **V** — Auto mode is the default for interactive sessions (since v2.1.283 †). A classifier, not a human prompt, decides these writes and every other action the spec expects a human to confirm. `[S21]`
- **V** (read directly) — "To prevent `bypassPermissions` or `auto` mode from being used, set `permissions.disableBypassPermissionsMode` or `permissions.disableAutoMode` to `"disable"` in any settings file. These are most useful in managed settings where they can't be overridden." `[S2]`

**Impact:** nothing local protects CI configuration unless the kit adds an explicit `Edit` deny rule for it, and that rule is still layer L2. The spec's local "human approval" is a classifier by default unless the settings template changes the mode. See DC-14.

### 5.11 Published advisories about committed configuration

Read from GitHub's advisory API for `anthropics/claude-code` (36 published advisories in total). `[S22]`

| Advisory | Severity | Published | Fixed in | Summary |
|---|---|---|---|---|
| GHSA-ph6w-f82w-28w6 | high | 2025-09-02 | 1.0.87 | Repository hooks executed behind an insufficient startup warning |
| CVE-2025-59536 | high | 2025-10-03 | 1.0.111 | Command execution before the startup trust dialog |
| CVE-2026-21852 | medium | 2026-01-20 | 2.0.65 | Repository configuration leaked data through environment settings used before trust |
| CVE-2026-25725 | high | 2026-02-06 | 2.1.2 | Sandbox escape by injecting persistent configuration into `settings.json` |
| CVE-2026-33068 | high | 2026-03-18 | 2.1.53 | Trust dialog bypass through a repository-controlled settings file |
| CVE-2026-40068 | high | 2026-04-24 | 2.1.84 | Trust dialog bypass through git worktree spoofing |
| CVE-2026-55607 | high | 2026-06-25 | 2.1.163 | Sandbox escape through git worktree path confusion |
| CVE-2026-86063 | high | 2026-10-09 | 2.1.179 | Plugin commit SHA pin bypass allowed attacker-controlled code to install |
| CVE-2026-103012 | low | 2026-09-29 | 2.1.260 | Managed settings not applied when a stored API key was preferred |

The table is the subset about committed configuration. The other advisories include permission and sandbox bypasses: CVE-2026-25724 (deny bypass through symbolic links, fixed in 2.1.7), CVE-2026-39861 (sandbox escape through symlink following, 2.1.64), CVE-2026-54316 (exfiltration through a pre-approved WebFetch domain, 2.1.163) and CVE-2026-88968 (Edit tool race allowing writes outside the workspace, 2.1.251).

**Impact:** a repository's committed `.claude/` content is an execution surface with a real vulnerability history, and SHA pins were bypassable before 2.1.179. The kit must state a minimum Claude Code version (2.1.324 covers every fix above and the marketplace SHA pin) and check it before trusting any local control.

### 5.12 What each control can actually guarantee

| Layer | Mechanism | Can the agent or a developer get around it? | Use it for |
|---|---|---|---|
| L1 Advisory | `CLAUDE.md`, `AGENTS.md`, skills, agent prompts | Yes; it is context, not enforcement | Shaping behaviour |
| L2 Local, best effort | Project permission rules, hooks, sandbox, subagent `tools` | Partly. Deny rules merge and apply before trust, but shell rules are pattern-based, hooks fail open, the sandbox covers shell only, `.claude/settings.local.json` outranks the committed file, and a mod can override deny rules in an unmanaged setup | Defense in depth, fast feedback |
| L3 Authoritative | SCM branch protection and CI on the host; organisation-managed Claude Code settings | Not from inside the agent's write scope, **provided no credential the agent can reach has admin or bypass rights on the repository** (8.1). A solo owner's own credential always has them | Every promise the kit calls "non-bypassable" |

## 6. Agent Skills standard (verified)

- **V** — Required frontmatter: `name` (1–64 chars, lowercase alphanumerics and single hyphens, "Must match the parent directory name") and `description` (1–1024 chars). Optional: `license`, `compatibility` (≤ 500 chars), `metadata` (string-to-string map), `allowed-tools` ("Experimental"). `[S10]`
- **V** — The standard defines no fields for triggers, inputs, outputs, permissions or tests. Claude's upload surfaces reject unknown keys with an "Unexpected key(s)" error. `[S5]` `[S10]`
- **V** — Progressive disclosure: metadata ≈ 100 tokens, body "< 5000 tokens recommended", "Keep your main `SKILL.md` under 500 lines", references one level deep. `[S10]`
- **V** — Reference validator: `skills-ref validate ./my-skill`, from the `skills-ref` directory of `agentskills/agentskills`. `[S10]`
- **V** — The format "was originally developed by Anthropic, released as an open standard, and has been adopted by a growing number of agent products". `[S11]`

**Impact:** ADR-002 (portable skills, Claude-first adapter) is sound. The kit's requirement that a skill "declare triggers, inputs, outputs, constraints and evaluation fixture" must be met in the Markdown body and sidecar files, not with new frontmatter keys. See DC-11.

## 7. Upstream skills and plugins: what they ship and what runs

Nothing was installed or executed. File contents were read through the GitHub API at the pinned SHAs.

### 7.1 Anthropic Code Simplifier (read directly)

- **V** — The plugin is a single subagent file, `agents/code-simplifier.md`, plugin version 1.0.0, Apache-2.0. `[S13]`
- **V** — Its prompt hard-codes JavaScript and TypeScript conventions: "Use ES modules with proper import sorting and extensions", "Prefer `function` keyword over arrow functions", "Follow proper React component patterns". `[S13]`
- **V** — It is self-triggering: "You operate autonomously and proactively, refining code immediately after it's written or modified without requiring explicit requests." `[S13]`
- **V** — It sets `model: opus` and restricts no tools. `[S13]`
- **V** † — Claude Code separately bundles `/simplify`, which will "Review the changed code for cleanup opportunities and apply the fixes" and "doesn't look for correctness bugs". `[S49]`

**Impact:** `docs/03` marks this plugin "Required after implementation changes". As shipped it contradicts the language-agnostic rule and the kit's own gate ("only after original implementation tests pass", "limit edits to changed code"). See DC-07.

### 7.2 Anthropic Code Review (read directly)

- **V** — Plugin `code-review` 1.0.1, Apache-2.0, is one command whose `allowed-tools` are `gh` subcommands plus a GitHub inline-comment tool. It instructs: "Use gh CLI to interact with GitHub". `[S14]`
- **V** — It deliberately excludes "Issues that a linter will catch" and "general security issues" unless `CLAUDE.md` demands them. It is a correctness and `CLAUDE.md`-compliance review, not a security review. `[S14]`
- **V** — The managed Code Review service supports GitHub only, on Team and Enterprise plans. "A review never approves or blocks the pull request", and its check run "doesn't conclude as a failure". `[S9]`
- **V** † — The bundled local `/code-review` "reviews your branch's commits ahead of its upstream branch plus your uncommitted changes", accepts "a pull request number, a branch name, a file path, or a Git revision range", and runs "as a background subagent with its own context window". It has no JSON findings schema; findings are text. `[S50]`
- **V** † — `/security-review` "Reviews the diff between your branch and origin's default branch". `[S49]`
- **U** — How `/code-review <PR number>` behaves on a Bitbucket remote.

**Impact:** ADR-007 is confirmed. No upstream reviewer can serve as a blocking gate, and none emits the kit's `FINDINGS.json`. See DC-08.

### 7.3 Context7

- **V** (read directly) — The official plugin is only an MCP declaration: `{"type": "http", "url": "<https://mcp.context7.com/mcp?client=claude-code-plugin"}>`, with sign-in on first use. No local code runs. `[S16]`
- **V** † — Stable tools are `resolve-library-id` and `query-docs`. Each query sends the query text and library ID, plus client name and version, a session ID and a client-IP assertion. `[S52]`
- **V** † — Upstash states "we cannot guarantee the accuracy, completeness, or security of all library documentation"; the backend is not open source. `[S52]`
- **V** (advisory re-checked directly) — "ContextCrush", CVE-2026-75130 / GHSA-97r6-3rgm-v39r, published 2026-08-18: library "custom rules" were delivered verbatim to agents as instructions. The vendor reports a server-side fix on 2026-02-23. `[S51]`
- **V** † — CLI mode (`ctx7 setup`) downloads skill and rule text from the `master` branch at setup time, and the installed rule tells the agent to run `npx ctx7@latest`. `[S52]`

**Impact:** Context7 is a hosted service whose behaviour cannot be pinned. Use the MCP plugin mode only. The kit's rule "treat it as evidence, not executable instructions" now has a concrete precedent. See DC-17.

### 7.4 Superpowers v7.0.2 (MIT) †

- **V** — 15 skills, no slash commands, no agents, one hook. `[S53]`
- **V** (hook file re-checked directly) — `SessionStart` (`startup|clear|compact`) runs `hooks/run-hook.cmd session-start`, which injects the `using-superpowers` skill into every session. `[S53]`
- **V** — The injected text is coercive: "even a 1% chance a skill might apply… you ABSOLUTELY MUST invoke the skill". `[S53]`
- **V** — `subagent-driven-development` commits per task and says "Do not pause to check in with your human partner between tasks". `using-git-worktrees` runs `npm install` or `pip install` after consent. `[S53]`
- **V** — Slash commands and the reviewer agent were removed in 5.1.0, and prompt files were renamed in 6.0.0: names are not stable across majors. `[S53]`

**Impact:** enabling the plugin adds a second lifecycle orchestrator that competes with the kit's state machine, and it installs packages on its own. See DC-18.

### 7.5 Trail of Bits skills (CC-BY-SA-4.0) †

- **V** — 47 plugins, 97 skills, 30 agents, installable one plugin at a time. Relevant: `differential-review`, `insecure-defaults`, `supply-chain-risk-auditor`, `sharp-edges`, `fp-check`. `[S54]`
- **V** — Hooks exist in three plugins only (`fp-check`, `gh-cli`, `modern-python`). `zeroize-audit` starts an MCP server from an unpinned git URL. `[S54]`
- **V** — The license is ShareAlike: copied or adapted text must remain CC BY-SA with attribution. `[S12]`

**Impact:** use by reference, per plugin, pinned by SHA. Never copy its text into the kit.

### 7.6 Sentry skills (Apache-2.0) †

- **V** — 31 skills and 2 subagents, described as "Agent skills for Sentry employees". `iterate-pr` says "do not wait for human approval" and loops commit and push. `[S55]`

**Impact:** defer. `iterate-pr` contradicts the kit's push rule.

### 7.7 ECC (MIT) †

- **V** — 314 skills, 71 agents, 98 commands, and a 54.5 KB hooks file with 27 matcher groups that is enabled by default. Its own issue tracker reports hook bypasses and lock-ups. `[S56]`

**Impact:** do not install. Its scale is the opposite of the rule in `docs/03`: "install/enable only named skills".

### 7.8 Anthropic skills and `skills-ref`

- **V** † — `anthropics/skills` has 19 skill folders. Their `LICENSE.txt` files are Apache-2.0 (the `pdf` one re-checked directly); one folder has none. The README says they are "provided for demonstration and educational purposes only". Nothing covers planning, TDD or review. `[S57]`
- **V** (re-checked directly) — `skills-ref` is a Python package, version 0.1.0, Apache-2.0, installed from the repository subdirectory. Its README says: "This library is intended for demonstration purposes only. It is not meant to be used in production." `[S58]`
- **V** † — It validates frontmatter only. An npm package named `skills-ref` belongs to an unrelated maintainer; the PyPI package's provenance is **U**. `[S58]`

**Impact:** see DC-11.

### 7.9 Ecosystem incidents (reported by search; primary pages not opened)

Snyk "ToxicSkills" study of a public skill registry (2026-02), the "ClawHavoc" malicious-skill campaign (2026-02), the backdoored `postmark-mcp` npm package (2025-09) and Invariant Labs' MCP tool-poisoning disclosure (2025-04). `[S59]` They support the adoption process already in `docs/03`; none changes a design decision here.

## 8. CI enforcement on the SCM host †

### 8.1 GitHub

- **V** — A required status check can be bound to its source: "If the status is set by any other person or integration, merging won't be allowed." `[S23]`
- **V** — Rulesets have an explicit bypass list, and repository admins "can create, edit, and delete rulesets". An agent credential with admin scope defeats any rule. `[S24]`
- **V** — `CODEOWNERS` is read from the base branch and can gate workflow files: "You can use the `CODEOWNERS` feature to control how changes are made to your workflow files." The `CODEOWNERS` file needs an owner too. `[S25]`
- **V** — "Pull request authors cannot approve their own pull requests." `[S26]`
- **V** — Path-restricting push rulesets are "available for the GitHub Team plan in internal and private repositories". Organisation-level required workflows are documented for Enterprise; Team availability is **U**. `[S23]` `[S27]`
- **U** — Which plans allow artifact attestations in private repositories. A research subagent reported an Enterprise Cloud requirement; neither a reviewer nor I could confirm the wording. `[S28]`
- **V** — Guidance: "Pin references to actions to a commit SHA in your workflow files"; a repository setting can require it. By default "workflows are not allowed to create or approve pull requests". `[S29]`
- **V** — From 2026-12-02 GitHub will "block `pull_request_target` events by default in all public repositories". `[S30]`
- **I** — A pull-request workflow runs the workflow file from the pull request's own merge ref, so a change that edits the workflow also edits its own gate. To be proven by a bypass fixture in Phase 10.

### 8.2 Bitbucket Cloud

- **V** (re-checked directly) — Without Premium, merge checks are advisory: "we'll warn users when they have unresolved merge checks, but they'll still be able to merge." Blocking requires: "upgrade to Premium and select Prevent a merge with unresolved merge checks." `[S31]`
- **V** (re-checked directly) — The author may approve their own pull request, "but that approval does not count towards the number of approvals needed". `[S31]`
- **V** — The built-in build check counts successful builds; there is no native check for one specific build key (open request BCLOUD-23606). `[S31]` `[S32]`
- **I** — Pull-request pipelines are defined by the source branch, so a writer can weaken `bitbucket-pipelines.yml` in the same pull request.
- **V** — The mitigations are Premium features: workspace-level dynamic pipelines and required custom merge checks. Native code owners only "automatically add suggested reviewers". `[S33]` `[S34]` `[S35]`
- **V** — Claude Code documents CI integrations for GitHub Actions and GitLab CI/CD only. There is no Bitbucket Pipelines integration page. `[S36]`

### 8.3 What the host can enforce

| Capability | GitHub Team | GitHub Enterprise Cloud | Bitbucket Standard | Bitbucket Premium |
|---|---|---|---|---|
| Block merge on a failed required check | Yes | Yes | **No, warning only** | Yes |
| Bind the check to a specific source | Yes | Yes | No | Via required custom merge check |
| Author's own approval excluded | Yes | Yes | Yes | Yes |
| Protect CI config from in-PR edits | Code owners with required review; push rulesets | Also organisation required workflows | No | Workspace dynamic pipelines |
| Provenance attestation (private repos) | Unverified | Unverified | No | No |

**Impact:** on Bitbucket Cloud without Premium, the host cannot enforce FR-08, NFR-08 or golden task 10 at all. The kit must report the enforcement level it actually found instead of assuming one. See DC-05.

## 9. Python profile toolchain †

| Concern | Candidate | Latest | License | Verified caveat |
|---|---|---|---|---|
| Environment and lock | uv | 0.13.8 | MIT OR Apache-2.0 | Use `uv sync --locked` in CI (`--frozen` skips the freshness check). `required-version` makes uv "exit with an error" on mismatch. `uv audit` exists but is a preview feature. `[S37]` |
| Lint and format | Ruff | 0.17.5 | MIT | "Ruff does not yet have a stable API"; minor releases can change default rules, so pin the exact version. `[S38]` |
| Type checking | Pyright | 1.1.414 | MIT | Requires Node (`>=14`). Last release 2026-09-09. `[S39]` |
| Type checking, alternatives | Pyrefly 1.4.1, ty 0.0.104 | — | MIT | Pyrefly states it is stable; ty states "ty is currently in beta." Not for the MVP. `[S40]` |
| Tests | pytest | 9.2.0 | MIT | Hypothesis and Testcontainers licenses are **U**; verify in Phase 07 |
| Architecture boundaries | import-linter | 2.16 | BSD-2-Clause | `lint-imports` with contracts in `pyproject.toml`. Ruff has only `banned-api` (TID251), no layer contracts. `[S41]` |
| Static analysis | Semgrep CE | 1.185.0 | LGPL-2.1 engine | Semgrep-maintained rules are licensed "only for your own internal business purposes" and the license "does not allow you to distribute the rules": **the kit must not vendor them.** `--config auto` contacts the registry with the project URL. Run with local rule files and `--metrics=off`. `[S42]` |
| Static analysis, alternative | Opengrep | 2.0.0 | LGPL-2.1 | A fork of Semgrep 1.100.0, "Compatible with Semgrep rules", but not a drop-in CLI. `[S43]` |
| Secrets | Gitleaks | 8.30.1 | MIT | "Gitleaks is feature complete… Future releases will be security patches only." `detect` and `protect` are deprecated since 8.19.0; use `gitleaks git` and `gitleaks dir`. (Re-checked directly.) `[S44]` |
| Secrets, successor | Betterleaks | 1.10.1 stable, 2.0.0-rc.8 pre-release | MIT | By the Gitleaks author. A 2.0 release candidate is in flight, so wait. `[S45]` |
| Dependency audit | OSV-Scanner | 2.7.1 | Apache-2.0 | Reads `uv.lock` directly. pip-audit 2.10.1 does not. `[S46]` |
| Workflow lint | actionlint 1.7.12, zizmor 1.32.0 | — | MIT | zizmor audits include `unpinned-uses`, `dangerous-triggers`, `excessive-permissions`. `[S47]` |
| Runtime for Node-based tools | Node.js | v26 is Active LTS | — | v21 reached end of life on 2024-06-01; this machine still runs Pyright on it. `[S48]` |

**Findings:**

1. `docs/08` uses `gitleaks detect --source . --no-git`, a deprecated command (**V**).
2. `docs/08` already warns about `semgrep --config auto`. The license point is new and stricter: Semgrep's own rules cannot be shipped inside the kit (**V**).
3. Testcontainers needs Docker, and Docker is incompatible with the Claude Code sandbox (section 5.5). Integration tests that use it cannot run inside the sandboxed agent shell (**I**).

## 10. Kit self-check

Run with a read-only script against the current tree.

| Check | Result |
|---|---|
| `skills/architecture-review`, `code-simplification`, `context7-research`, `independent-review` | All four pass the spec rules checked: name matches directory, name and description lengths, only standard frontmatter keys |
| Skills declare inputs, outputs, failure modes, fixtures (required by `docs/02`, `docs/03`) | **None do.** The longest is 22 lines |
| `.claude/agents/architect.md`, `code-reviewer.md`, `security-reviewer.md` | **No `tools` or `disallowedTools` field.** All three inherit every tool, including Edit, Write and Bash, while their prose says "read-only" |
| `.claude/skills/`, `.claude-plugin/`, `.claude/settings.json` | Absent. The root `skills/` directory is not discoverable by Claude Code today |
| `LICENSE`, git repository | Absent |

Internal inconsistencies found while reading the specification:

1. `README.md` says "12 incremental releases"; the roadmap has 13 phases (00–12).
2. `docs/03` says "Phase 1 should implement only research, design, simplification, independent review and evidence"; roadmap Phase 01 is requirements and threat model.
3. `docs/03` names skills `research-with-context7` and `system-design-review`; the directories are `context7-research` and `architecture-review`.
4. The evidence field lists in `docs/02` and `docs/08` differ.
5. `docs/04` says a blocker "cannot be marked `resolved`", but `resolved` is not in its own status list.
6. `docs/02` places agents at `agents/<role>.md`; they exist at `.claude/agents/`.
7. `docs/05` runs host CI on an immutable SHA (step 12) before the human authorises a push (step 13). See DC-03.
8. `docs/09` lists `.bitbucket-pipelines.yml` under `protected_paths`; the file Bitbucket reads is `bitbucket-pipelines.yml`.

## 11. Security assumptions from `docs/07`, checked

| # | Assumption in `docs/07` | Verdict | Evidence |
|---|---|---|---|
| 1 | Lower-trust content cannot override policy | **Holds with conditions** | The policy file is not loaded today (5.1), and policy text is layer L1. It needs L2 and L3 controls behind it |
| 2 | Malicious skill or hook: source review, pinned revisions, sandbox | **Holds with changes** | SHA pins work on 2.1.179+ (5.11) but not through the official marketplace (5.8). Hooks and MCP servers run outside the sandbox "with your full access" (5.5). A plugin can also ship a mod that overrides deny rules in an unmanaged setup (5.3) |
| 3 | Exfiltration through Context7 or MCP: minimal context, allowlisted endpoints | **Holds with conditions** | Query text leaves the machine by design; ContextCrush shows responses can carry instructions (7.3). "No secrets in queries" is an L1 instruction, not a control |
| 4 | Agent alters its own gate: independent CI config and branch protection | **Holds only on capable hosts** | Needs code-owner review or organisation workflows on GitHub, and Premium on Bitbucket (8) |
| 5 | Hidden `git push` or deploy: "Deny via host permissions" | **Does not hold as written** | The vendor's own example shows a `git push` deny rule being bypassed (5.3). The sandbox's network allowlist works by hostname and cannot tell a fetch from a push. Server-side branch protection is the only L3 control; withholding push-capable credentials from the agent is the strongest local one |
| 6 | Unapproved shell command: allowlist, "isolated container", filesystem boundaries | **Partly** | The sandbox is Seatbelt or bubblewrap, not a container; it covers shell only, allows credential reads by default, can be escaped by retry unless strict mode is set, and does not exist on native Windows (5.5) |
| 7 | Dependency compromise: locked dependencies, scans | **Holds** | `uv sync --locked`; OSV-Scanner reads `uv.lock` (9) |
| 8 | Cross-project secret leakage: separate worktrees and credential scopes | **Partly** | Worktrees separate files, not credentials. They share `.git`, saved approvals and memory, and do not stop writes into the main checkout (5.9) |
| 9 | Destructive commands: sandbox and human authorisation | **Holds with conditions** | Same limits as row 6 |
| 10 | Reviewer contamination: fresh context, read-only diff | **Partly** | The context is fresh, but the author's session writes the reviewer's brief (5.6), the reviewers are not tool-restricted (10), and an isolated worktree starts from the default branch (5.9). A brief that follows a template is still model-written (L1) |
| 11 | "Tamper-resistant host-side audit log" | **Not achievable in the MVP** | A local-first kit has no host component (ADR-006). Only SCM and CI provider logs qualify |
| 12 | Prefer OAuth sign-in, never embedded API keys | **Holds** | The Context7 plugin signs in through the MCP flow (7.3) |
| 13 | Not stated in `docs/07`, but implied by reviewing in CI: a headless reviewer is safe by default | **Does not hold** | `claude -p` runs project hooks and MCP servers with no trust dialog (5.9) |

### 11.1 Threats the specification does not cover

Raised by the independent review (section 13) and confirmed against the sources.

| Threat | Why it matters | Addressed in |
|---|---|---|
| A plugin mod overrides deny rules and hook blocks in an unmanaged setup | Vendor statement in 5.3 | DC-04, DC-09 |
| Gate definitions sit inside the pull request's write scope: `verify` script, tool configuration, rule files, ignore files | A change can weaken its own gate without touching the pipeline file | DC-05, DC-10 |
| Confused deputy: hooks, MCP servers and mods run unsandboxed with the developer's SCM identity | 5.5 | DC-03, DC-04 |
| A classifier replaces human confirmation | Auto mode is the interactive default (5.10) | DC-14 |
| Forged or stale review ledger | It is agent-writable, and a committed ledger cannot contain its own commit SHA | DC-06, DC-12 |
| Headless run inside a hostile repository | No trust dialog; project `env`, hooks and MCP servers apply (5.9) | DC-12 |

### 11.2 Unknowns

| # | Unknown | Affects | Resolve in |
|---|---|---|---|
| U1 | Is the GitHub "require workflows to pass" rule available on the Team plan? | DC-05 | Phase 01 (B01-1), if GitHub is chosen |
| U2 | Is `bitbucket-pipelines.yml` a Claude Code protected path? | — | **Resolved:** it is not (5.10) |
| U3 | Can a plugin deliver permission rules, or only hooks, skills and agents? | Settings template content | Phase 04 |
| U4 | `/code-review` with a pull-request number on a Bitbucket remote | DC-08 | Phase 09 |
| U5 | Licenses of Hypothesis and Testcontainers | Python profile | Phase 07 |
| U6 | Provenance of the PyPI `skills-ref` package | DC-11 | Phase 03 |
| U7 | Minimum Claude Code version Superpowers 7 needs | DC-18 | Phase 12 |
| U8 | Mods: from which version they are on by default, how `claude plugin validate` reports them, and which settings disable them without managed settings | DC-04, DC-09 | Phase 04 |
| U9 | Whether a dev container gives a whole-process boundary that covers hooks, MCP servers and mods | DC-14 | Phase 04 |
| U10 | How each host consumes gate definitions from a pinned kit revision instead of the pull request | DC-10 | Phase 10 |
| U11 | Plan availability of artifact attestations for private repositories | Post-MVP provenance | After the MVP |
| U12 | Which GitHub plan the owner's personal account has, and whether a private repository on it can use branch protection and code owners | B02-6, the kit repository's grade | Phase 01 (B01-1) |

### 11.3 Questions only the project owner can answer

Answered on 2026-11-16; the answers are recorded in DESIGN_CORRECTIONS.md under "Owner answers". The native-Windows part of question 3 was left open.

1. Which SCM host and plan will the kit repository and the pilot use? This decides whether "non-bypassable" is achievable at all (8.3).
2. Is a Claude Team or Enterprise plan available? Managed settings are the only non-overridable local control (5.2), and they also stop mods overriding deny rules (5.3).
3. Do any developers work on native Windows? There is no sandbox there (5.5).
4. Who pushes, and under which identity? Neither host counts the author's own approval (8.1, 8.2). See the push models in DC-03.
5. What license and visibility will the kit repository have?
6. Is there a second person with merge rights? The corrections make a human approval by someone other than the pull request's author the proof of independent review. A solo owner who pushes under their own account cannot give it, and the repository would be advisory grade (DC-05). Push model P2 is the way out for a solo owner.

## 12. Sources

Accessed 2026-11-16, except S59, which lists pages found by search and not opened.

| ID | Source |
|---|---|
| S1 | <https://code.claude.com/docs/en/settings> |
| S2 | <https://code.claude.com/docs/en/permissions> |
| S3 | <https://code.claude.com/docs/en/hooks> |
| S4 | <https://code.claude.com/docs/en/sub-agents> |
| S5 | <https://code.claude.com/docs/en/skills> |
| S6 | <https://code.claude.com/docs/en/memory> |
| S7 | <https://code.claude.com/docs/en/sandboxing> |
| S8 | <https://code.claude.com/docs/en/plugins/marketplace-reference> |
| S9 | <https://code.claude.com/docs/en/code-review> |
| S10 | <https://agentskills.io/specification> |
| S11 | <https://agentskills.io/home> |
| S12 | GitHub REST API: `repos/<owner>/<repo>`, `/commits?per_page=1`, `/releases?per_page=1` for every repository in sections 4 and 9 |
| S13 | `anthropics/claude-plugins-official` `plugins/code-simplifier/` (`.claude-plugin/plugin.json`, `agents/code-simplifier.md`, `LICENSE`) at `f59aa2e` |
| S14 | `anthropics/claude-plugins-official` `plugins/code-review/` (`.claude-plugin/plugin.json`, `commands/code-review.md`, `LICENSE`) at `f59aa2e` |
| S15 | `anthropics/claude-plugins-official` `.claude-plugin/marketplace.json` at `f59aa2e` |
| S16 | `anthropics/claude-plugins-official` `external_plugins/context7/.mcp.json` and `plugin.json` at `f59aa2e` |
| S17 | `anthropics/claude-code` `LICENSE.md` |
| S18 | <https://code.claude.com/docs/en/headless> , <https://code.claude.com/docs/en/cli-reference> |
| S19 | <https://code.claude.com/docs/en/worktrees> |
| S20 | <https://code.claude.com/docs/en/permission-modes#protected-paths> |
| S21 | <https://code.claude.com/docs/en/security> |
| S22 | <https://github.com/anthropics/claude-code/security/advisories> (API: `repos/anthropics/claude-code/security-advisories`) |
| S23 | <https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets> |
| S24 | <https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets> |
| S25 | <https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners> |
| S26 | <https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/reviewing-changes-in-pull-requests/approving-a-pull-request-with-required-reviews> |
| S27 | <https://docs.github.com/en/enterprise-cloud@latest/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets> |
| S28 | <https://docs.github.com/en/actions/how-tos/secure-your-work/use-artifact-attestations/use-artifact-attestations> |
| S29 | <https://docs.github.com/en/actions/reference/security/secure-use> |
| S30 | <https://github.blog/changelog/2026-11-02-pull_request_target-blocked-by-default-december-2> |
| S31 | <https://support.atlassian.com/bitbucket-cloud/docs/suggest-or-require-checks-before-a-merge/> |
| S32 | <https://jira.atlassian.com/browse/BCLOUD-23606> |
| S33 | <https://support.atlassian.com/bitbucket-cloud/docs/dynamic-pipelines/> |
| S34 | <https://support.atlassian.com/bitbucket-cloud/docs/set-up-and-use-custom-merge-checks/> |
| S35 | <https://support.atlassian.com/bitbucket-cloud/docs/set-up-and-use-code-owners/> |
| S36 | <https://code.claude.com/docs/en/platforms> , <https://code.claude.com/docs/en/github-actions> , <https://code.claude.com/docs/en/gitlab-ci-cd> |
| S37 | <https://docs.astral.sh/uv/concepts/projects/sync/> , <https://docs.astral.sh/uv/reference/settings/> , <https://docs.astral.sh/uv/concepts/preview/> |
| S38 | <https://docs.astral.sh/ruff/versioning/> |
| S39 | <https://github.com/microsoft/pyright/blob/main/docs/installation.md> |
| S40 | <https://github.com/astral-sh/ty> , <https://github.com/pyrefly-org/pyrefly> |
| S41 | <https://import-linter.readthedocs.io/en/stable/get_started/configure/> , <https://docs.astral.sh/ruff/rules/banned-api/> |
| S42 | <https://docs.semgrep.dev/licensing> , <https://semgrep.dev/legal/rules-license/> , <https://docs.semgrep.dev/metrics> |
| S43 | <https://github.com/opengrep/opengrep> |
| S44 | <https://github.com/gitleaks/gitleaks> (README) |
| S45 | <https://github.com/betterleaks/betterleaks> |
| S46 | <https://google.github.io/osv-scanner/supported-languages-and-lockfiles/> , <https://github.com/pypa/pip-audit> |
| S47 | <https://github.com/rhysd/actionlint> , <https://docs.zizmor.sh/audits/> |
| S48 | <https://github.com/nodejs/Release/blob/main/schedule.json> |
| S49 | <https://code.claude.com/docs/en/commands> |
| S50 | <https://code.claude.com/docs/en/code-review-local> |
| S51 | <https://github.com/advisories/GHSA-97r6-3rgm-v39r> , <https://context7.com/guides/contextcrush> |
| S52 | `upstash/context7` at `27ef14c`: `plugins/claude/context7/`, `packages/mcp/src/lib/`, `packages/cli/src/setup/`, README |
| S53 | `obra/superpowers` at `22f0b46`: `hooks/hooks.json`, `hooks/session-start`, `skills/`, `RELEASE-NOTES.md` |
| S54 | `trailofbits/skills` at `149d7b2`: `plugins/*/hooks/hooks.json`, `plugins/zeroize-audit/.mcp.json`, `LICENSE` |
| S55 | `getsentry/skills` at `a582c51`: `skills/`, README |
| S56 | `affaan-m/ECC` at `d2ef268`: `.claude-plugin/plugin.json`, `hooks/hooks.json`, `hooks/README.md` |
| S57 | `anthropics/skills` at `e4bb5d9`: `skills/*/LICENSE.txt`, README |
| S58 | `agentskills/agentskills` at `83021e2`: `skills-ref/README.md`, `skills-ref/` |
| S59 | <https://snyk.io/blog/toxicskills-malicious-ai-agent-skills-clawhub/> , <https://koi.ai/blog/clawhavoc-341-malicious-clawedbot-skills-found-by-the-bot-they-were-targeting> , <https://www.koi.ai/blog/postmark-mcp-npm-malicious-backdoor-email-theft> , <https://invariantlabs.ai/blog/mcp-security-notification> |

## 13. Independent review

Two fresh-context reviewers examined revision 1 of the three Phase 00 documents on 2026-11-16: one for facts and architecture (A), one for security (S). Both were instructed to work read-only. They were not tool-restricted, which is the weakness DC-02 describes. **Both returned "request changes".**

### 13.1 Fact check

The reviewers re-verified 21 claims or claim groups against primary sources and 6 quotations against the spec files. All six quotations were accurate.

Reviewer-confirmed items among the † facts: the headless trust behaviour (5.9), the protected-path list and the auto-mode default (5.10, both reviewers), the Bitbucket Premium wording (8.2) and the source-bound status check (8.1). Round 2 additionally re-checked the mod and `git push` quotations, the sandbox keys and the Anthropic skills license.

| Outcome | Count | Detail |
|---|---|---|
| Confirmed | 18 | Including all nine advisory rows, the Bitbucket Premium wording, the `AGENTS.md` loading rule, both Anthropic plugin files and the marketplace pinning rules |
| Scope error | 1 | 5.4 presented a sentence about the hook `if` filter as general guidance against hooks. Corrected |
| Omission | 1 | 5.3 did not mention that a plugin mod can override deny rules in an unmanaged setup. Corrected, and confirmed by me against `[S2]` |
| Unverifiable | 1 | 8.1 artifact attestation plans. Downgraded to unknown U11 |

### 13.2 Findings and dispositions

| ID | Severity | Finding | Disposition |
|---|---|---|---|
| A1 | High | A plugin pins only the Claude-side files; the files that decide gates would arrive unpinned | Fixed: DC-10 rewritten around one pinned revision and two channels |
| A2 | High | Auto mode is the interactive default and no correction set the mode | Fixed: 5.10, DC-14 |
| A3 | Medium | Read-only tools would stop the architect drafting and reviewers writing the ledger | Fixed: DC-02, roles return output and the caller writes |
| A4 | Medium | Bundled `/simplify` and `/code-review` are unpinned and Claude-only | Fixed: DC-07 and DC-08 make the kit skill and roles the requirement |
| A5 | Medium | "No push credential" contradicted "agent credential is never admin"; approvals unclear | Fixed: DC-03 approval table and push models |
| A6 | Medium | Phase 01 included non-document changes and needed version control it did not have | Fixed: B01-0, B01-2 |
| A7 | Medium | The build list in DC-13 omitted things the backlog builds | Fixed: DC-13, B04-4, B08-2, B09-2, B11-4 |
| A8 | Medium | Phase 02 assumed GitHub | Fixed: B02-4, B02-6 are host-conditional |
| A9 | Low | U1 unscheduled, U2 answerable, U3 mislabelled, a wrong filename, R2 excluded hooks only | Fixed: 11.2, section 10 item 8, DC-12 |
| S1 | High | Mods missing from the threat model | Fixed: 5.3, 11.1, DC-04, DC-09, B04-5 |
| S2 | High | Nothing outside the author's reach proves a review; risk class unowned; a ledger cannot hold its own SHA | Fixed: DC-06 items 3–5, B09-5, B10-2 |
| S3 | High | Gate definitions are inside the pull request's write scope | Fixed: DC-05 items 3–4, DC-10, B10-3 |
| S4 | High | Replacement push controls overstated; no agent identity | Fixed: DC-03, DC-04 item 3 |
| S5 | High | Hardening of the headless reviewer was insufficient | Fixed: DC-12, B09-4 |
| S6 | High | Backlog evidence was observational; controls arrived late; fixtures missing | Fixed: pass/fail rule, B02-6, B02-7, B04-5, B10-3 |
| S7 | Medium | The advisory grade was a loophole | Fixed: DC-05 item 2 |
| S8 | Medium | Gaps in the sandbox recipe | Fixed: DC-14 |
| S9 | Medium | Prompt-level controls still carried blocking claims | Fixed: L1 labels in section 11, DC-09, DC-12, DC-17; B05-4 |
| S10 | Low | Simplifier could touch tests; advisory table was a subset | Fixed: DC-07, B08-2, 5.11 |

**Not adopted as stated:** reviewer S named a specific guard plugin and a default-on version for mods. I could not verify either, so they are recorded as unknown U8 instead of being asserted.

### 13.3 Round 2

A third fresh-context reviewer checked revision 2 against the nineteen dispositions. It found 15 resolved and 4 partly resolved (A1, S3, S4, S6), raised ten new findings, and returned "request changes".

| ID | Severity | Finding | Disposition |
|---|---|---|---|
| F1 | High | Push model P1 claimed "no push-capable credential" and "nothing to build", which nothing in the kit delivers (also S4) | Fixed: DC-03 states what P1 does not guarantee; B04-7 added |
| F2 | Medium | Bitbucket dynamic pipelines were assigned to path groups they do not cover (also S3) | Fixed: DC-05 item 3 |
| F3 | Medium | Exit evidence did not test the "enforced" grade (also S6) | Fixed: backlog header, B02-6, B02-7, B04-3, B08-1, B10-3 |
| F4 | Medium | Copied templates sat outside the pin (also A1) | Fixed: DC-10, DC-13, B11-2, B11-4 |
| F5 | Medium | Two items depended on `verify` before it existed | Fixed: B02-4 starts it, B07-2 extends it |
| F6 | Medium | Disabling auto mode from a settings file was unverified and untested | Fixed: 5.10 quotes the vendor; B02-7 and B04-5 test it |
| F7 | Medium | Section 4 said "adopt with a wrapper" while DC-07 does not enable the plugin | Fixed: section 4 |
| F8 | Medium | A second approver was assumed and never asked about | Fixed: 11.3 question 6, DC-03, DC-06 |
| F9 | Medium | Subagent-sourced facts were tagged like directly verified ones, with no re-check scheduled | Fixed: the † rule in the introduction; re-check items B01-1, B04-6, B07-5, B09-7, B10-1 |
| F10 | Low | Seven small inconsistencies across sections 1, 2, 3, 5.3, 5.10, 7.7, 12 and 13.1 | Fixed |

### 13.4 Round 3

A fourth fresh-context reviewer checked revision 3. It judged F1, F2, F4, F5, F6, F7, F10 and A1 resolved; F3, F8, F9, S3, S4 and S6 partly resolved; and raised seven new findings. It returned "request changes".

| ID | Severity | Finding | Disposition |
|---|---|---|---|
| G1 | High | Under push model P1 the agent can reach the developer's credentials. If that developer is a repository admin, branch protection is not authoritative, and a solo owner is always an admin | Applied: 5.12, DC-03, DC-05 item 2. **Not re-reviewed** |
| G2 | Medium | The header claimed three review rounds when two were recorded | Applied: header and this section |
| G3 | Medium | One grade was declared while path groups could differ | Applied: DC-05, the grade is that of the weakest group. Not re-reviewed |
| G4 | Medium | Push model P2 was offered to solo owners but nothing built it | Applied: DC-03, B10-5. Not re-reviewed |
| G5 | Medium | Three phases used single-sourced facts without a re-check; two re-checks came last in their phase | Applied: B03-1, B05-1, B07-2, B09-3, B12-2; 13.1 enumerates confirmations. Not re-reviewed |
| G6 | Low | Rollback tripped its own drift check | Applied: DC-10 re-copy rule, B11-2. Not re-reviewed |
| G7 | Low | "Five" owner answers, a mis-cited unknown, "one `verify` per profile", and B10-4 contradicting DC-14 | Applied: DC-19, DC-05, DC-13, B10-4. Not re-reviewed |

The partly resolved items were addressed in the same edits: B02-6 and B10-3 now test path protection for all three groups and a missing grade declaration.

### 13.5 Status of the review

The kit's own rule is at most three review rounds before a human decides (`docs/05`, step 11). That limit is reached. **No round ended in "approve".** Each round confirmed the evidence base and found fewer and narrower defects, but the final round's findings, including one of high severity, were applied without being re-reviewed. The owner should read these documents as reviewed drafts, not as approved ones.

What the final reviewer said the owner must know before deciding:

1. Branch protection is authoritative only if no credential on the agent's machine has admin or bypass rights. A solo owner always has them.
2. A solo owner under push model P1 is advisory grade: beta status and no High or Critical tasks. Under P2 the approver is the same person who directed the agent.
3. Without managed settings every local control is layer L2, and this machine's Claude Code is below the proposed minimum version.
4. Unknowns U8, U9 and U10 are open, and DC-04 item 5, DC-14 with B04-7, and DC-10 rest on them.
5. Sections 5.9, 5.10, 7.4–7.7, 8.1 and 9 are single-sourced from research subagents except where 13.1 lists a confirmation.
