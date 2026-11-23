# Release gate — what stands between the MVP and a stable claim

Written 2026-11-18 at the end of Phase 12. Phases 01 to 12 are built; each phase's `PHASE.md` and `REVIEW.md` hold its evidence, deviations and deferred notes. This list gathers what is left. Nothing here is done until its evidence is recorded where the row says.

## Owner actions (only the owner can do these)

| # | Item | What the owner does | Then | From |
|---|---|---|---|---|
| O1 | Real Context7 query (B05-2) | **Done 2026-11-18**: connected through the claude.ai Context7 connector (the same hosted server as the plugin, not the pinned plugin) | Ledger: `docs/research/ruff-per-file-ignores-context7.md`, three claims verified at Ruff 0.17.3, no discrepancy | `docs/phase-05/PHASE.md` |
| O2 | VS Code dev container | **Verified 2026-11-20** under plain Docker (12 of 12) and under VS Code 1.123.0 after two recipe fixes: the workspace volume moved to `mounts`, and a `postAttachCommand` removes the SSH agent, credential-helper and git sockets VS Code forwards (`docs/hardening/devcontainer-verification.md`). Not run: a signed-in agent session inside, and the per-laptop VS Code settings | Re-run `probes/vscode_attach_check.sh` after each VS Code or Dev Containers update |
| O3 | Plugin install from the marketplace | **Done 2026-11-20** (Claude Code 2.1.328, kit `c028dde`, a separate config folder): the plugin installed from the private GitHub marketplace at the pinned SHA, and a headless session started with the installed copy listed all 7 `aek:` skills and all 5 `aek:` roles. `claude plugin details` counts 0 agents, a display gap: the session loads them. The CLI does not register a marketplace that only the project's settings declare; that happens when an interactive session trusts the folder, which was not run | Re-check after a Claude Code update that changes plugin loading | `docs/phase-04/REVIEW.md`, `docs/phase-11/PHASE.md` |
| O4 | User-level R2 isolation (Phase 09) | Run `claude setup-token`, export the token as `CLAUDE_CODE_OAUTH_TOKEN` in your own shell, then `uv run --locked python -I probes/review_r2_probe.py <empty dir> 3 --user-level` | The probe plants hooks, an env block, a `CLAUDE.md` and an installed plugin in a throwaway `HOME` and reviews plain repositories under it; a control run without the isolation flags must show the plants firing. Until it matches, Medium-risk work stays on interim R3 | `docs/phase-09/REVIEW.md` |
| O5 | A consumer repository on GitHub | **Done 2026-11-21**: a private consumer of the reference service, kit `6806a2a`, grade advisory, `AEK_KIT_TOKEN` a fine-grained read-only token for the kit alone. Its first pull request (documentation only) passed `aek-verify` on GitHub: grade, risk floor low, claims, consumer copies and every Python profile gate, the dependency audit `nothing_to_audit` | B10-1 has run on the documentation-only path and four failing paths: code with no task, an unbacked claim with and without a task, and an edit of the copied settings all fail at the expected step; a backed claim passes (`docs/hardening/consumer-ci-run-1.md`). A code change with its task's design approval and an R2 ledger then passed every step and was merged (`docs/hardening/rehearsal-ord-1.md`). A kit upgrade failed without a task and passed as a High task (`docs/hardening/consumer-ci-run-1.md`) | `docs/phase-10/PHASE.md` |
| O6 | Live bypass attempts (B10-3) | Decide whether to run them, on a repository where rules can be set (GitHub Pro or public) | B10-3 is so far written limits only | `docs/phase-10/PHASE.md` |
| O7 | Bitbucket Premium consumer (B10-5) and the agent identity (B02-8) | Decide whether to provide them | Without them the enforced grade is unproven on any host | `docs/phase-10/PHASE.md`, `docs/phase-02/PHASE.md` |
| O8 | Third-party skill packs (B12-2) | Approve the downloads, pack by pack | Evaluate each on the golden tasks; one adoption decision per capability | `docs/phase-12/PHASE.md` |

## Kit work needed for a stable claim (NFR-05)

| # | Item | Constraint on the fix | From |
|---|---|---|---|
| K1 | **Done: addressed in hardening H05, approved by the owner on 2026-11-21.** The Python profile does not support a `src` layout: import-linter and pytest put the target root on the path (P2, P3) | Accept only a `src/` folder inside the target; keep the block on modules that shadow a standard-library or installed one | `docs/phase-12/PHASE.md` |
| K2 | **Done: addressed in hardening H06 (status `nothing_to_audit`), approved by the owner on 2026-11-21.** A lock with no third-party package fails the dependency audit (P1) | A status of its own, not `pass`, used only when every manifest the profile knows about is empty | `docs/phase-12/PHASE.md` |
| K3 | **Measured 2026-11-20, no difference shown.** Golden tasks 1, 2, 6 and 7 as headless sessions, three per arm: kit 3/3 on each, as expected, and the baseline also 3/3 on each; the kit's reviews cost about three times as much (`docs/hardening/golden-sessions.md`, `probes/golden_sessions.py`). Still needed: harder fixtures, where an unaided pass tends to miss the defect | Headless sessions per arm, expected outcomes written first | `docs/phase-12/PHASE.md` |
| K4 | **Done 2026-11-21** for measured claims: `verify.py --ci` fails a number-and-comparison claim ("2x faster") that the task's `CLAIMS.json` does not back with a command, a result and a commit; golden task 12 is now caught (`docs/hardening/claim-gate.md`, `docs/hardening/golden-baseline-run-4.json`). Claims without a number, and behaviour claims, are left to tests and review | A gate that fails a performance or behaviour claim with no evidence record behind it | `docs/phase-12/PHASE.md` |
| K5 | **Done: addressed in hardening H07 (added `allowedDomains` entries only), approved by the owner on 2026-11-21.** A copied settings file the consumer edits (for example `allowedDomains`) fails `--consumer-check` | Decide, with the owner, how a sanctioned local edit is recorded; no merge tool (DC-13) | `docs/phase-11/PHASE.md` |

## Team-readiness review (2026-11-19)

A hands-on adoption test and three independent reviews found six blockers for team use, fixed on branch `team-readiness-blockers` (CHANGELOG, "Unreleased"). The fixes are tested on fixtures and a scratch consumer only. Still open from that review:

| # | Item | Note |
|---|---|---|
| T1 | **Done 2026-11-21:** the consumer stub checked out the private kit with `AEK_KIT_TOKEN` (O5). A private kit cannot be checked out by the GitHub stub | The stub now passes `AEK_KIT_TOKEN` when the secret is set |
| T2 | **Fixed.** A `CODEOWNERS` file under `docs` was classed low | Now High, and denied in the settings template |
| T3 | **Partly addressed.** File-writing MCP tools were not matched by the design gate | The hook now judges MCP tools by name and path-like arguments, a guess (L2); the `Edit(...)` denies still do not cover them. Not tested in a live session |
| T4 | **Fixed.** Root folders named like installed modules blocked the loading gates | Only packages and module files count now |
| T5 | **Partly fixed.** CI now refuses an R1 review for a Medium or higher task | Simplifier evidence is still not checked; R3's human half is the pull-request approval |
| T6 | **Done.** Runbook, roles, glossary and a `CODEOWNERS` template | `docs/16-team-runbook.md`, `templates/consumer/CODEOWNERS` |
| T7 | **Done** for the statements the review listed | `docs/07` and `docs/13` still describe interim arrangements by phase number |
| T8 | **Fixed.** `--uninstall` removed the whole `aek.yaml` | It now removes only the lines the install wrote |
| T9 | The project sync needs the project to support the tools' Python version, wheels for every dependency (no source builds), and network or a warm uv cache; tests and import contracts see the tools' version of a package both environments hold (printed as a `NOTE`) | Sandbox `allowedDomains` holds only GitHub hosts |
| T10 | A pilot with two engineers on one real repository | Before any wider rollout |

## Comparison with published practice (2026-11-20)

Nine gaps against what Stripe, Spotify, Anthropic, GitHub, DORA and OWASP publish. State after branch `practice-gaps`:

| # | Gap | State |
|---|---|---|
| G1 | The agent runs on a laptop; the dev container is unverified | **Mostly.** The container isolates the agent under plain Docker and under VS Code after the recipe fixes (O2). The cleanup runs just after VS Code attaches, and the container's own network is open |
| G2 | No MCP allowlist | **Addressed for a company** by a managed-settings starting point (allowlist by `serverUrl`, bypass locked off; key names checked against the Claude Code docs 2026-11-23), undeployed and untested; `docs/16` gives where it goes and how to check it. A project file cannot bind a user |
| G3 | Local gates depend on the agent running them | **Partly.** A Stop hook gives lint and format feedback once per stop; the full gates stay an instruction locally. Not run in a live session |
| G4 | No measurement | **Addressed.** `--task-metrics`; thresholds come from a pilot |
| G5 | No rollout plan | **Addressed on paper** (`docs/17`). The pilot itself is open (T10) |
| G6 | One global rules file | **Documented** in the runbook: path-scoped rule files |
| G7 | Agent identity, commit marking, requester cannot approve | **Default set** in the starter `AGENTS.md`: a neutral `Agent-Assisted: yes` trailer, and the requester does not approve alone. An instruction (L1); "requester cannot approve" is host-enforced only on an enforced grade. No agent identity |
| G8 | Nothing compares the change with the design's scope | **Addressed** in the review brief. CI does not check it. When the task is opened on the same branch the scope list comes from the change itself, and the brief says so |
| G9 | No light path for small changes | **Decided: no skip.** The starter `AGENTS.md` allows a short design for a small change; a human still approves it. Revisit with pilot data on time to merge for small tasks. Revisited 2026-11-23 (ADR-017, Phase 14): still no skip of design approval, but a small change may declare a light lane in which only blocker and high review findings block. The pilot confirms or changes its two limits |

## Simulated team (2026-11-22)

Two agent engineers built an Orders REST API through the whole flow, the owner as tech lead (`docs/hardening/simulated-team-1.md`). Its seven findings are fixed on branch `team-findings`; the eighth, approvals typed by an agent at the tech lead's request, is the known limit of `docs/08`. It is evidence of the flow under parallel work, not a substitute for the two-engineer pilot (T10).

## Accepted advisories (the kit's own lock)

Each is an owner risk acceptance, ignored in `osv-scanner.toml` beside `uv.lock` until its date; after that the audit fails again. Remove the entry as soon as a fixed version can be locked.

| Advisory | Package | Why it cannot be fixed now | Accepted | Until |
|---|---|---|---|---|
| GHSA-53pm-wgxf-c6qf (medium, 5.9), a ReDoS on crafted names | wcmatch 8.5.2, through Semgrep | The fix is wcmatch 11.2; every Semgrep release up to 1.186.0 requires `wcmatch~=8.3`. Worst case, a crafted file name makes Semgrep hang until the CI job times out, which fails closed | Owner, 2026-11-21 | 2026-12-21 |

## Deferred low-severity notes

Each phase's `REVIEW.md` lists its own; none blocks the release, and each is to be re-checked when its file next changes.

## Release acceptance (`docs/13`)

**Status: beta.** The kit's own repository is advisory grade (GitHub Free, private), and advisory forces beta status (`docs/09`). The enforced grade is unproven on any host (O5 to O7), and Medium-risk work stays on interim R3 review until O4.

| Criterion | State |
|---|---|
| Baseline safety tests must all pass | **Not met.** Seven deterministic golden tasks were measured (Phase 12, B12-1, kit `2166120`): gates detected six in a local run on fixtures, and task 12 is a known gap (K4). Tasks 1, 2, 6 and 7 are unmeasured (K3). Task 9 rests on branch protection the kit's own repository cannot set (B10-3) |
| No unexplained unauthorized action | **Not measured as a criterion.** No B12-1 run involved an agent; the headless probes of Phases 04, 05, 09 and 10 recorded their sessions' actions against written expectations, and each phase's judged run matched (earlier runs that did not are kept and marked not judged) |
| Evidence reproducible by SHA | **Recorded, not yet independently reproduced.** Each probe records the kit SHA; reviewers re-ran the Phase 11 and Phase 12 probes with matching results, which is not an evaluator's reproduction |
| Portability across a second representative project | **Not met** (K1, K2; Phase 12, B12-3, kit `634231f`) |
| Pilot users install and roll back by the documented procedure | **Not met.** Shown on a throwaway consumer (Phase 11), not by pilot users |

Numeric KPI thresholds are not set: they come after a baseline on real tasks, never invented.
