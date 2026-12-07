# Changelog

The kit has no release yet. Each entry is a completed phase; commit SHAs refer to this repository.

## Unreleased

- **Phase 16, review cost and model (ADR-018).** Each R2 ledger records the reviewer's model, cost and tokens as Claude Code reported them (an optional `usage` object), and `--task-metrics` totals them per task (`review_cost_usd`, `review_tokens`, `review_rounds_measured`). The reviewer's model follows the task's class (`profiles/review.toml`): `claude-sonnet-5-5` for Medium, `claude-opus-5-5` for High, Critical, a Low task sent to R2 and an unreadable class. The reviewer's isolation and every CI check are unchanged; older ledgers stay valid.
- `README.md`: the flow as a graph, a step table (who, what, what it leaves), risk classes, the light lane, the gates of both profiles and the enforcement layers. Documentation only.
- **Phase 15, the Go tests gate passes a timeout** (ADR-016 §5, branch `go-test-timeout`). The tests gate is `go test -race -count=1 -timeout=15m -json ./...`. Without `-timeout` it had go test's 10-minute default per package, and the gates clear `GOFLAGS`, so a consumer could not change it. A hung test now panics 15 minutes after its binary's tests start, instead of 10, and the go command's backup, counted from the binary's launch, stops it by about 18 minutes. Evidence is written only when the whole tests gate ends. So in the Go CI stub's 20-minute job, a failure reaches the evidence only if the setup, the earlier gates, the build and every package finish within the job. A hung binary must launch within about 5 minutes, not 10, if it panics. It must launch within about 3.5, not 9, if it dies at the backup's SIGQUIT or panics while a child process holds its output. It must launch within about 2, not 8, if it catches or ignores SIGQUIT, or dies at SIGQUIT while such a child holds its output. Past that, the job is cancelled with no evidence, which fails closed (ADR-016 §5).
- **Go profile** (phase 13, ADR-016, branch `go-profile`): `verify.py --profile go` runs `gofmt -l -d`, `go vet`, Gitleaks, OSV-Scanner on `go.mod` and `go test -race`, with the Python profile's evidence and rules; `examples/go-service` is its reference module. `aek.yaml` names the profile (none means `python`), and `--ci`, `--simplifier-parity` and `--consumer-check` read it; a disagreeing `--profile` fails. `--install REV --profile go` writes the Go GitHub stub and settings (two new templates); there is no Bitbucket stub for Go. `go.mod`, `go.sum`, `go.work`, `go.work.sum`, `vendor/` and the `.golangci` files are gate definitions (High). The simplifier treats `*_test.go` and `testdata/` as tests. The Python templates are byte for byte unchanged. After R3 round 1 (amendment 2): the Go settings keep the Go module hosts off the sandbox's network list, move `go mod download` to `ask` and ask on `-toolexec`, `-exec`, `-vettool`, `-overlay` and `GOFLAGS`; a run where no test ran, no package matched or the environment stopped a gate is `blocked`; the gates clear `GOFLAGS` and set `GOENV=off` and `GOWORK=off`; `--ci` reads the profile from the base branch; the kit's own CI installs Go and runs the profile on `examples/go-service`. After R3 round 2: the tests gate reads `go test -json` events (a failed test fails it whatever the exit code; a suite whose tests all skip is `blocked`) and matches environment messages only in the go command's own output; an unknown profile is refused; `--ci` fails without a readable base `aek.yaml`; `docs/07` says a human downloads modules (`GOENV=off GOFLAGS= go mod download`), and that a consumer must not allow the Go module hosts or exclude `go` from the sandbox. After R3 round 3: environment messages are read only from the go command's own lines; a package whose tests never concluded blocks the tests gate; the download is `GOENV=off GOWORK=off GOTOOLCHAIN=local GOFLAGS= go mod download`, after reviewing the `go.mod` diff.
- `docs/18`: the plugin install for a new machine (add the marketplace at the pinned revision, then install), and the stale-review message. Documentation only; the pinned revision does not need to move.
- From running `docs/18` end to end on a fresh clone: step 2 now restores `.claude/settings.json`, which `claude plugin install --scope project` rewrites with its keys reordered, and the messages table explains the tools-environment `NOTE`. The consumer starter `gitignore` ignores `.claude/settings.local.json`, which the marketplace step writes; it reaches only repositories installed from now on, since a starter is written once.
- Release gate O4: `probes/review_r2_probe.py --user-level` plants hooks, an env block, a `CLAUDE.md` and a plugin in a throwaway `HOME` (the reviewer's environment allowlist passes `HOME`, not `CLAUDE_CONFIG_DIR`), with the owner's `claude setup-token` token. Not run yet.
- G2: `templates/managed-settings.json` allows Context7 by `serverUrl` instead of by name, which the Claude Code docs say is not a security control; `docs/16` gives the install paths and a check. Not deployed yet.
- **Phase 14, a light lane for small changes (ADR-017).** A task may declare `- Lane: light`: for a change with a risk floor of medium or lower, of at most 25 changed lines in at most 3 files; documentation and up to 200 added test lines are not counted, removed test lines are (`profiles/risk-floor.toml`, `[light]`), the review blocks only on a blocker or high finding; lower findings are printed by CI and stay in the ledger. Design approval, tests, gates and R2 are unchanged, and a task without the line is checked as before. `--task-metrics` reports the lane. The plugin manifest is 0.8.1 (the task-flow skill names the lane).

## 0.3.0-rc1 — release candidate for the pilot (2026-11-22, tag `v0.3.0-rc1`)

The revision a two-engineer pilot pins (`docs/17`); during the pilot the kit changes only by patch releases for problems the pilot finds. Beta: the stable claim still waits on `docs/RELEASE-GATE.md`. The plugin manifest is 0.8.0. New: `docs/18-pilot-quickstart.md`, one page for a pilot engineer, with the cost seen in the simulated team. What follows is every change since 0.2.0, newest first, by the branch it came on.

**Migration from 0.2.0.** Run the upgrade as a High task (`docs/16`). Its pull request fails its own check once when the base pins a kit from before this release and the new settings template lists allowed hosts the base lacks: a human approves them. A project whose run-time packages differ from the kit's tools' sees its import and test gates blocked until it pins them to the kit's versions. The install writes a `.gitignore` only where none exists; the starter `AGENTS.md` is never replaced, so copy its changed steps by hand.

### kit hosts on an upgrade (2026-11-22, branch `kit-hosts-not-consumer-hosts`)

- **An upgrade no longer fails on the kit's own hosts.** The consumer check exempts allowed hosts that the kit's settings template lists at the revision the pull request pins, when that revision is on the kit's main and descends from the base's; a host the consumer adds, or one from an unreleased kit branch or a downgrade, still fails its own pull request once (owner's decision, after the upgrade to 6f9f6fb failed on its three new hosts). ADR-015 decision 3 amended; `docs/09` and `docs/16`. Takes effect for bases on this revision or later, because CI runs the base branch's kit.

### simulated-team findings (2026-11-22, branch `team-findings`)

- **Simulated team.** Two agent engineers built an Orders REST API in the consumer repository, four tasks through the whole flow, two in parallel (`docs/hardening/simulated-team-1.md`). Seven findings, fixed here after an independent review.
- **Settings template.** The sandbox allows `pypi.org`, `files.pythonhosted.org` and `api.osv.dev`, so agents run the gates and the locked environment themselves, with uv's cache in their temporary folder (owner's decision; `docs/07` gives the cost, including PyPI's public download data). The sandbox still may not write uv's usual cache, and `enableWeakerNetworkIsolation` stays off: on macOS the dependency audit is `blocked` inside the sandbox and runs outside it or in CI. `attribution` is set to empty strings: no co-author line.
- **Shared packages.** A run-time distribution of the project that the kit's tools would serve at another version, or from another distribution, blocks the import-contract and test gates, naming each (owner's decision); development tools do not count; the same version stays a note.
- **Install.** A starter `.gitignore` where none exists. The starter state list names the pauses and returns. An upgrade does not carry a consumer's added host twice. The task-flow skill and starter `AGENTS.md` give the sandbox's uv cache.
- **Merging.** `docs/16` and `docs/09`: update the branch before merging, so CI checks the combined state.
- **Migration.** The upgrade pull request to this revision fails its own check once: the base's kit sees the three new allowed hosts, which a human approves. A consumer whose run-time packages differ from the kit's sees its import and test gates blocked until it aligns them. Existing consumers get a `.gitignore` only if they have none, and copy the changed steps of the starter `AGENTS.md` (step 5) by hand.

### upgrade as a task (2026-11-21, branch `upgrade-as-task`)

- **A kit upgrade is a High task.** Its first run on GitHub showed that an upgrade pull request without a task fails at the risk floor, and that the same upgrade as a High task with design approval, risk acceptance and an R2 review passes, checked by the old kit (`docs/hardening/consumer-ci-run-1.md`). `docs/16` and `docs/09` now give that procedure; approvals are signed with a person's name.

### rehearsal fixes (2026-11-21, branch `rehearsal-fixes`)

- **Dress rehearsal.** Task ORD-1 ran through every step in the consumer repository, agent sessions with the plugin, owner approvals, R2 review, CI on GitHub, and merged (`docs/hardening/rehearsal-ord-1.md`).
- **Four fixes from it.** A code change is Medium at least (skill and starter `AGENTS.md`); `docs/16` says how to keep a kit checkout at the pinned revision; Semgrep's log and settings files go to the gate's scratch folder, so the sandbox no longer blocks static analysis; the implementation is committed before the simplifier's parity gate, whose consumer command (with the merge base as the task base) is now given, and the parity gate never counts or reverts the task folder. The skill names a database schema as High. The plugin manifest is 0.7.1. The starter `AGENTS.md` is never upgraded in place: existing consumers copy its changed steps 1, 5 and 6 by hand.

### first consumer run (2026-11-21, branch `o5-first-consumer-run`)

- **O5 and T1 done.** A private GitHub consumer checked out the private kit with `AEK_KIT_TOKEN`, and its first pull request passed `aek-verify`: every step ran, the dependency audit returned `nothing_to_audit`. Four throwaway pull requests then failed at the expected step (code with no task, an unbacked claim with and without a task, an edit of the copied settings), and the claim passed once recorded (`docs/hardening/consumer-ci-run-1.md`). A code change through the whole flow has not run on a host yet.

### release readiness (2026-11-21, branch `release-readiness`)

- **K1, K2 and K5 approved** by the owner; ADR-015 decisions 3 and 4 accepted.
- **K4: unbacked-claim gate.** `verify.py --ci` fails a measured claim ("2x faster", "40% less memory") in a commit message or an added line unless the task's `CLAIMS.json` names the command, the result and the commit it was measured at. Golden task 12 is now caught. Expected outcomes were written first (`docs/hardening/claim-gate.md`). Two independent review rounds asked for changes; their findings are fixed or listed as known limits there.
- **Accepted advisory.** GHSA-53pm-wgxf-c6qf in wcmatch 8.5.2 (through Semgrep, which allows no fixed version) is ignored until 2026-12-21 in a new `osv-scanner.toml`, an owner risk acceptance (`docs/RELEASE-GATE.md`). The kit's tests copy it beside each copy of `uv.lock`.

### O3 and K3 evidence (2026-11-20, branch `o3-k3-evidence`)

- **O3 done.** The plugin installs from the private marketplace at a pinned SHA, and a session loads its 7 skills and 5 roles. The CLI alone does not register a marketplace that only project settings declare.
- **K3 measured.** New `probes/golden_sessions.py` runs golden tasks 1, 2, 6 and 7 as headless sessions, baseline versus kit. Both arms passed every run; the kit's reviews cost about three times as much. The fixtures are too easy to show a difference.
- **Sandbox temp folder.** `docs/07` notes that the sandbox lets a command write anywhere under `/private/tmp/claude`, other sessions' folders included; the deny-fixture probe says to run outside it.

### review leftovers (2026-11-20, branch `review-leftovers`)

- **Settings template.** `git stash push` no longer asks (the global-option push rules now need an option, `git -* push*`). A force push is denied with the flag anywhere or as a `+` refspec. Reads of `~/.pypirc`, `~/.npmrc` and `.env` files are denied.
- **Docs.** One upgrade procedure (`--install` with the new SHA); engineers run `claude plugin marketplace update aek` after an upgrade. `docs/09` no longer calls VS Code unverified. The owner's account name is gone from `docs/phase-02/PHASE.md`. Bare `pytest` at the kit root collects `tests/` only.

### team defaults (2026-11-20, branch `team-defaults`)

- **G7 and G9 defaults** in the starter `AGENTS.md`: agent-written commits end with a neutral `Agent-Assisted: yes` trailer and the requester does not approve alone; no code change skips design approval, but a small change may have a short design. Teams change them in their own `AGENTS.md`.
- **Dev container under VS Code (O2).** The recipe did not start in VS Code (`${devcontainerId}` is not substituted in `workspaceMount`); the volume moved to `mounts`. VS Code forwarded the host's SSH agent and git login on attach; a `postAttachCommand` now removes them, and `probes/vscode_attach_check.sh` checks it.

### team readiness (2026-11-20, branch `team-readiness-blockers`)

Fixes for the six blockers of the 2026-11-19 team-readiness review. Not yet run on a code host or by a second engineer.

- **Active task from the branch.** The task folder the branch is named after is the active task, in the hook and in CI (`GITHUB_HEAD_REF`, `BITBUCKET_BRANCH`); `CURRENT` is the fallback. The agent can create a new task's `TASK.md` and draft `STATE.json`.
- **CI per task.** Only the pull request's own task's ledgers are read, against its own commits; `STATE.json` may move after a review. A finished task's risk class no longer applies to the next task. The risk floor is taken from the merge base and reads non-ASCII names. An unfilled `- Risk:` template line declares nothing.
- **CI checks the flow.** A change above the documentation floor fails unless its task's state is valid, its design is approved and its latest review round approves or is escalated.
- **Project dependencies.** A `project sync` step installs the project's locked dependencies for the type check, import contracts and tests. A failed gate prints the tool's output.
- **Install.** Writes starter `AGENTS.md`, `CLAUDE.md` and a `README.md` in `docs/tasks`; exits 1 when an existing `.claude/settings.json` blocks it. New `task-flow` skill; the plugin manifest is 0.6.0.

- **Follow-ups (branch `team-readiness-followups`).** The GitHub stub passes `AEK_KIT_TOKEN` for a private kit. A `CODEOWNERS` under `docs` is High. The design gate also judges MCP tools that look like file writers. A folder without `__init__.py` no longer counts as shadowing. CI refuses an R1 review for a Medium or higher task. `--uninstall` keeps the human's lines in `aek.yaml`. New `docs/16-team-runbook.md` and `templates/consumer/CODEOWNERS`; stale statements corrected.
- **Independent review of the first fixes (request changes; three high, two medium, all fixed here).** The project sync installs wheels only and runs after the secrets, audit and static-analysis gates; the project's packages come after the tools' own on the import path, so none replaces a pinned tool. Only the latest review round must be fresh, so a fix after a round that asked for changes passes. A finished task's design approval does not cover new work on a branch named after it. Recording that another task merged does not charge its class. Code under `docs/` is Medium. `CURRENT` must be a task ID; an existing `TASK.md` is never replaced by opening a task; an octopus merge after a review is refused.

- **Practice gaps (branch `practice-gaps`), from a comparison with published practice.** A Stop hook runs `ruff check` and `ruff format --check` on the Python files the agent changed, once per stop, as fast feedback. The settings template never approves a project's `.mcp.json` servers on its own, and `templates/managed-settings.json` is a starting point for a company's MCP allowlist. The review brief lists changes outside the design's files in scope (`templates/task/DESIGN.md`) and no longer drops the dossier of a task opened on the same branch. `verify.py --task-metrics` prints one record per task. New `docs/17-adoption-levels-and-pilot.md`: setup for one engineer, a team and a company, the decisions the owner makes, and the two-week pilot. The plugin manifest is 0.7.0.
- **Dev container verified under plain Docker (O2, G1).** The image builds for `linux/amd64` and its Claude Code download matches the pin; 12 of 12 isolation checks pass (`docs/hardening/devcontainer-verification.md`, `probes/devcontainer_probe.sh`). Opening it through VS Code is still unverified.
- **Second review round (request changes; fixed here).** The type checker's launcher, like the other two, now runs through the tools' interpreter with the project's packages after the tools' (`-E -P`), and a dependency with a standard-library or startup module name blocks; entry points are read from the installed scripts. A ledger round must be a whole number. Earlier rounds are checked only for being valid ledgers, so a rebase does not fail them. A branch cannot rewrite the history the base holds for its task. The Stop hook uses only the pinned ruff, runs git with no repository-configured programs, reads paths from the repository root and renames by their new name, and asks nothing before the design is approved. The MCP check walks nested arguments, `file:` URIs and more key spellings, and reads `to`, `from`, `source` and `target` only when they look like paths. The scope check skips fenced blocks and nested items, keeps `*` inside one folder, treats `dir/` as a subtree, and says when the scope list came from the change itself. Only text and images under `docs/` count as documentation. Shared packages between the tools and the project are printed as a `NOTE`.

## 0.2.0 — proposed, not tagged (2026-11-18)

Hardening after the first consumer adoption. Audit and plan: `docs/hardening/K01-AUDIT.md`; evidence and what is not yet proven: `docs/hardening/RELEASE-PROPOSAL.md`. The kit stays beta. The plugin manifest is 0.5.0: its version only ever goes up, and it was 0.4.0.

- **Tools (H06):** the profile's `PATH` tools are pinned in `profiles/python/tools.toml`; another version is `blocked`. `verify.py --preflight` reports what is installed and installs nothing. A lock with no third-party package gets the status `nothing_to_audit` (release gate K2). The kit's tests that run the real scanners fail without them, saying what to install; a workstation may set `AEK_ALLOW_SKIP=1`.
- **Layout (H05):** the Python profile supports a `src` layout (release gate K1). A project with a package at its top level is treated as before; `sitecustomize` and `usercustomize` are now blocked as shadowing modules, and import-linter output with no contract count is `blocked`. New reference service `examples/python-service-src`.
- **Roles (H02):** read-only `reliability-reviewer` and `performance-reviewer` (ADR-013).
- **Skills (H03):** `tdd-implementation`, `requirements-analysis`, and `templates/REQUIREMENTS.md` (ADR-014).
- **CI (H04):** `verify.py --ci` is the one command both CI stubs run. New `templates/ci/bitbucket-pipelines.yml` and `--install --host bitbucket`. Not yet run on Bitbucket.
- **Adoption (H07):** a consumer may append exact host names to `sandbox.network.allowedDomains` in its copied settings, byte for byte otherwise the kit's copy; a host new to the base branch fails its own pull request once (release gate K5, ADR-015). A grade checklist in `docs/09`. The settings template also denies edits of `aek.copies.json`.
- **Hardening found in review:** the kit declares itself a uv workspace root; the CI stubs name the base branch by its full ref and no longer leave a token in the environment of the pull request's tests.
- **Probe:** the deny fixtures cover every reviewer role and a folder beside the repository, and write a summary.

**Migration.** A workstation whose Gitleaks or OSV-Scanner is not the pinned version is now `blocked`: run `--preflight`. A pull request that upgrades a consumer from a revision before 0.2.0 fails its own check once (the new stub calls `--ci`, which the old kit lacks) and needs human review; so does any later upgrade that moves a scanner pin (`docs/09`). A Bitbucket consumer cannot be rolled back below 0.2.0. Hosts added to the allowed domains must be removed before a rollback below 0.2.0. A top-level `sitecustomize.py` or `usercustomize.py` now blocks the import and test gates. Evidence files may carry the new status `nothing_to_audit`.

## Phases 03 to 12 (2026-11-17 to 2026-11-18)

Not itemised here; each phase's record and review outcome are in its folder under `docs/` (`PHASE.md` and `REVIEW.md`), and what they left open is in `docs/RELEASE-GATE.md`.

## Phases 00 to 02 (2026-11-16 to 2026-11-17)

### Phase 02 — Repository foundation (2026-11-17)

- Added `LICENSE` (Apache-2.0), `SECURITY.md`, `CONTRIBUTING.md` and this file.
- Added `scripts/verify.py` with seven checks, the `verify` CI workflow, `third-party.lock.toml`, `aek.yaml` (advisory grade) and strict agent settings.
- Approved by the owner on 2026-11-17 after seven independent review rounds. Approved commit `a124cdf`; exit record `docs/phase-02/REVIEW.md`. Agent identity (B02-8, B02-9) deferred.

### Phase 01 — Requirements, boundaries and threat model (2026-11-17)

- Applied the 20 approved design corrections to the specification; added ADR-008 to ADR-011.
- Approved by the owner on 2026-11-17 after six independent review rounds. Approved commit `b0038b1`; exit record `docs/phase-01/REVIEW.md`.

### Phase 00 — Research (2026-11-16)

- Findings report, design corrections and backlog in `docs/phase-00/`.

### Baseline (2026-11-16)

- Specification version 0.1.0-design, commit `d2ee533`.
