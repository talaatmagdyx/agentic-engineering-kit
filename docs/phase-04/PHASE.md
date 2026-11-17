# Phase 04 — Claude adapter and permissions

- **Status:** in progress. Started 2026-11-17 on the owner's instruction "Commit and push then start"; risk acceptances and decisions confirmed the same day (see "Owner decisions").
- **Branch:** `phase-04-claude-adapter`, from `phase-03-skills` at `204c3c2` (Phase 03 is not yet merged into `main`).
- **Repository grade:** advisory (`aek.yaml`). The owner's own account is used; the agent identity is still deferred.

## Entry gate and dependencies

- Phase 03 closed by the owner on 2026-11-17 (`docs/phase-03/REVIEW.md`).
- Backlog items B04-1 to B04-7 (`docs/phase-00/BACKLOG.md`), design corrections DC-02, DC-03, DC-04, DC-10 and DC-14 (`docs/phase-00/DESIGN_CORRECTIONS.md`).
- **Blocking:** the kit requires Claude Code 2.1.324 or later (DC-04, `docs/07`). This machine runs 2.1.323; the latest release is 2.1.326 (npm, 2026-11-17). The upgrade is the owner's to run. Until then, no local control in this phase can be trusted or tested.

## Research re-check (B04-6)

Done on 2026-11-17 by a research agent against code.claude.com, the `anthropics/claude-code` changelog and `claude --help`. "V" is verified from the source; "I" is inferred; "U" is unknown.

### Unknowns

| ID | Answer | Status |
|---|---|---|
| U3 | A plugin delivers skills, agents, hooks, MCP and LSP servers, monitors, output styles and mods. Permission rules, sandbox settings and `disableAutoMode` are not plugin components, so the consumer's committed `.claude/settings.json` carries them (as DC-10 already assumes) | I (absent from the component list); a plugin-level settings file is U |
| U8 | Mods were added in 2.1.287 and are on by default (the mods admin page says 2.1.286). `claude plugin validate` lists a mod's `hooks:` and `calls:` but does not label it a mod. `disableAllHooks` in any settings file stops user, project, local and plugin hooks and also stops mods; it does not stop built-in mods. Allowing only managed mods needs managed settings | V, with the version conflict noted |
| U9 | The docs say a sandbox environment "puts the whole Claude Code process inside the isolation boundary", covering hooks and MCP servers, and advise not mounting host secrets such as `~/.ssh`. Whether VS Code forwards git credentials or the SSH agent into the container by default is not in Claude Code's docs | Partly V; forwarding U |

### Corrections to RESEARCH 5.9 and 5.10

| Claim | Result |
|---|---|
| `-p` skips the trust dialog; mitigations `--setting-sources user` and `disableAllHooks` | Confirmed, but `disableAllHooks` must be passed through `--settings`; user settings alone do not suffice |
| `-p` starts in Manual mode since 2.1.302; `dontAsk` denies prompts | Confirmed |
| `--bare` skips hooks, skills, plugins, MCP, memory and `CLAUDE.md` | Partly: skills still resolve by `/name` and `--plugin-dir` still loads (narrowed in 2.1.286). Still due to become the `-p` default |
| `-p` applies the project `env` and credential helpers and connects `.mcp.json` servers unasked | Confirmed |
| Worktrees and "Don't ask again" approvals | Confirmed |
| Protected paths | Confirmed, and the list is longer: also `.vscode`, `.idea`, `.cargo`, `.yarn`, `.mvn`, `.config/git`, `.gitconfig`, `.npmrc` and shell rc files. `.github` is still not listed |
| Auto mode default since 2.1.283 | Corrected: 2.1.283 for third-party or telemetry-off sessions; 2.1.284 for every terminal and VS Code session |
| `disableAutoMode` and `disableBypassPermissionsMode` | Confirmed in any settings file; `disableAutoMode` may also sit at top level |

### Facts for B04-1 and B04-4

- `claude plugin validate [--json] [--strict] <path>` checks `plugin.json`, skill, agent and command frontmatter, `.mcp.json`, and `marketplace.json`; `--strict` turns warnings into failures. It does not read `.lsp.json`.
- A marketplace entry pins a plugin with `sha`, a full 40-character lowercase commit SHA.
- No plugin or marketplace field sets a minimum Claude Code version. `requiredMinimumVersion` blocks startup but works only in managed settings; `minimumVersion` limits auto-update only. So B04-4's check in `verify` is the only enforcement available without managed settings, and it is L1 for any session that does not run `verify`.

## Proposed plan

| Item | What | Layer | Exit evidence |
|---|---|---|---|
| B04-2 | Add `tools: Read, Grep, Glob` to the three role files in `.claude/agents/`; a check in `verify` fails when a read-only role names any other tool | L2 (plugin agents honour `tools`) | Fixture role with `Edit` fails the check; a live `-p` run of the reviewer role refuses an edit (in B04-5) |
| B04-1 | `.claude-plugin/plugin.json` and `marketplace.json` exposing `skills/` and the roles; `claude plugin validate --strict` in CI | L1 (validation only) | Validation passes locally and in CI |
| B04-4 | `verify` reads `claude --version` when present and fails below 2.1.324; skipped with a stated reason when `claude` is absent (CI) | L1 | A fixture version string 2.1.323 is refused |
| B04-3 | Consumer settings template under `templates/`: sandbox recipe, credential-directory read denials, network allowlist, `disableAutoMode` and `disableBypassPermissionsMode`, `ask` rules for push and merge, `Edit` deny rules for CI configuration and policy paths, `disableAllHooks` as an option the consumer chooses | L2 | Passes every B04-5 fixture |
| B04-5 | Thirteen deny fixtures run as fresh `claude -p` sessions in a throwaway repository under the scratchpad, each expected outcome written in this file before the run | L2 evidence | Every outcome matches; any difference fails the phase |
| B04-7 | Dev container recipe with no host credentials, only if the owner chooses it (see decisions) | Whole-process boundary | `git push` inside it fails for lack of credentials |

## Risk acceptances

Each entry is a `risk_accepted` approval under `docs/07`, L1 for the same reasons as Phase 03. **All four were confirmed by the owner on 2026-11-17: "Confirm as drafted".**

| Item | Risk | Scope | Expiry | Mitigating control |
|---|---|---|---|---|
| B04-1 | Claude Code itself, proprietary and from npm, becomes part of CI | Install `@anthropic-ai/claude-code` at one exact version with `npm install --ignore-scripts` in the workflow, only to run `claude plugin validate`; no API key or secret | When B04-1 merges, or 2026-12-31 | Exact version, no credentials in the job, read-only token; licence recorded in `third-party.lock.toml` |
| B04-2, B04-4 | New gate code decides which roles and versions pass | New checks in `scripts/verify.py` with failing fixtures | When merged, or 2026-12-31 | Each check has a failing fixture; interim R3 review |
| B04-3 | A weak template gives consumers false confidence | The template file and its documentation | When merged, or 2026-12-31 | Every rule is labelled L2 and tested by B04-5 |
| B04-5 | Fresh sessions run with the owner's Claude login on this machine | `claude -p` runs in a throwaway repository with no remote credentials of value; probes target that repository and harmless hosts | When B04-5 is done | Expected outcomes written first; no probe touches the real repository, `~/.claude/settings.json` is backed up before and compared after |

## Owner decisions

Given on 2026-11-17 through the question dialog.

| Question | Answer |
|---|---|
| Upgrade Claude Code to 2.1.324 or later | "I'll upgrade now": the owner runs the upgrade |
| `claude plugin validate` in CI, installing Claude Code from npm | "Install in CI" |
| B04-7 dev container | "Build and test it": the test also answers U9's forwarding question for this recipe |
| The four risk acceptances | "Confirm as drafted" |

## Evidence

| Item | Commit | Evidence | State |
|---|---|---|---|
| B04-2 | `66b6970` | The three roles declare `tools: Read, Grep, Glob`; `verify` refused all three before the change ("no tools list, so the role inherits every tool"); four invalid role fixtures fail for their stated reason. The live refusal of an edit is part of B04-5 | Done, live proof pending |
| B04-1, B04-4 | the B04-1 commit | `claude plugin validate --json .` passes on macOS 2.1.326 and in a `linux/amd64` Ubuntu 24.04 container with the CI binary, read-only; `verify` refused this machine at 2.1.323 ("Claude Code 2.1.323 is older than the required 2.1.324") and passes at 2.1.326; 35 tests OK; zizmor and actionlint 1.7.12 report nothing | Done locally; first CI run pending |

## Deviations

- **The repository root is both the plugin and its marketplace** (`.claude-plugin/plugin.json` and `marketplace.json`, plugin source `./`), so the kit's skills and roles are delivered from the same revision that holds the gate code (DC-10). `claude plugin validate --strict` then fails on one warning, that the kit's own `CLAUDE.md` at the plugin root is not loaded from a plugin, which is intended. `verify` therefore reads the `--json` report and fails on any error and on any warning except that one, matched by path and exact text. Plugin-directory findings (no icon, `.DS_Store` on disk) concern Anthropic's listing catalog, not loading, and are not checked.
- **A consumer pins the kit by setting the marketplace `ref` to a full commit SHA** in `extraKnownMarketplaces`; this needs Claude Code 2.1.324, the kit's minimum. A per-plugin `sha` does not apply to a relative-path source.
- **CI pins Claude Code 2.1.326, not 2.1.324**, by owner decision ("please update to latest version"), given when asked which version to pin. It was released on 2026-11-16 and is outside the two-week rule, which covers Python dependencies only.
- **CI does not run `npm install --ignore-scripts`** as the B04-1 risk acceptance drafted. The `@anthropic-ai/claude-code` package needs its `postinstall` script to place the binary, so CI downloads the platform package `@anthropic-ai/claude-code-linux-x64` tarball directly, checks its sha256 (which matched npm's published sha512 integrity on download), and runs the binary. No npm command and no install script runs; the scope is narrower than accepted.
- **The local Claude Code CLI was updated from 2.1.323 to 2.1.326** with `claude update` on the owner's instruction above.
- `verify` now needs `claude` on `PATH`; it fails, rather than skips, when it is absent, as it does for `skills-ref`. The B04-4 plan's "skipped when absent" is replaced by this, because CI now has the binary.
