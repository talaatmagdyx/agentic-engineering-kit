# Phase 00 — Implementation backlog

- **Status:** the owner approved all 20 corrections and then Phase 01 on 2026-11-16. Phase 01 is recorded in `docs/phase-01/PHASE.md`. No later phase has been started.
- **Revision:** 5. Revision 4 followed the Phase 00 review (RESEARCH section 13.5). Revision 5 adds the changes made during Phase 01, each listed in `docs/phase-01/PHASE.md`.
- **Rule:** one phase at a time, each behind a human decision. Items assume the corrections in [DESIGN_CORRECTIONS.md](DESIGN_CORRECTIONS.md) are approved; a rejected correction removes or changes the items that cite it.
- **Evidence:** exit evidence is a commit, a command result, a host decision or a recorded human decision. It is never an agent's statement.
- **Deny and bypass tests:** the expected outcome of each attempt is written down before the test, including known gaps where the expected outcome is "not stopped locally". The phase fails when any outcome differs from what was written.
- **Re-verification:** single-sourced facts (marked † in RESEARCH) are re-checked inside the first item that relies on them. The items below name them.

## Phase 01 — Requirements, boundaries and threat model (done; awaiting exit approval)

Specification documents only: `README.md` and `docs/**`. No change to `CLAUDE.md`, agent files, skills or code.

| ID | Item | Source | Exit evidence |
|---|---|---|---|
| B01-0 | Done on 2026-11-16 at the owner's request: `git init` and a baseline commit of the specification on `main`; the Phase 00 documents are on branch `phase-00-research` | DC-19 | Baseline commit `d2ee533` |
| B01-1 | Write the owner's recorded answers (DESIGN_CORRECTIONS, "Owner answers") into `docs/01`. Re-check RESEARCH section 8 for both hosts; resolve U1 and U12; put the open native-Windows decision to the owner again | RESEARCH 11.3 | Answers in `docs/01`; U1 and U12 answered with sources |
| B01-2 | Apply each approved correction to the spec documents it names, `README.md` and `docs/**` only | DC-01 to DC-20 | One commit per correction, citing its DC ID |
| B01-3 | Update ADR-001 to ADR-007 with the Phase 00 outcomes; add ADRs for enforcement layers and adoption grades, pinned revision and channels, simplifier engine, review independence levels | DC-04, 05, 07, 10, 12 | ADR files using `templates/ADR.md`, status `proposed` |
| B01-4 | Extend the threat model with the six threats in RESEARCH 11.1 | RESEARCH 11.1 | Each threat mapped to an enforcement layer and a fixture ID in a later phase |
| B01-5 | Rewrite FR and NFR acceptance criteria so each names its enforcing layer and its evidence | DC-04, DC-06 | Updated `docs/15` |

**Exit gate:** human approval of the vision, acceptance criteria and ADRs.

## Phase 02 — Repository foundation

B02-8 runs first. Until the agent identity exists the owner would author the pull requests for B02-2 to B02-7, and could not then approve them (`docs/07`, security exception process). B02-9, which verifies the identity's limits, runs after B02-6 because it needs the protection B02-6 sets up.

| ID | Item | Source | Exit evidence |
|---|---|---|---|
| B02-1 | License file, `SECURITY.md`, `CONTRIBUTING.md`, `CHANGELOG.md` | DC-19 | Commit SHA |
| B02-2 | `@AGENTS.md` import in `CLAUDE.md` | DC-01 | Fresh session lists `AGENTS.md` as loaded |
| B02-3 | Markdown lint and link check | Roadmap | Failing fixture rejected, clean tree passes |
| B02-4 | Minimal CI on the kit's own repository for the chosen host, running a first `verify` entry point (lint, link check, lock validation). On GitHub: actions pinned by SHA, checked with actionlint and zizmor | DC-13, DC-19, RESEARCH 8 | CI run bound to a commit SHA |
| B02-5 | Third-party lock file with the pins from RESEARCH section 4 and from `docs/phase-01/PHASE.md`, and the `pin_type`, `min_host_version` and hooks/MCP/mods fields | DC-09 | `verify` rejects a malformed lock fixture |
| B02-6 | Protect the default branch and the three path groups in DC-05 with whatever the chosen host and plan provide (RESEARCH 8.3). Declare the kit repository's own adoption grade. The kit repository is private on GitHub Free, where none of these protections exist, so it is declared advisory (`docs/01`) | DC-05 | Enforced-grade repository: a direct push to the default branch is rejected, a pull request with a failing required check cannot be merged, and a change to a protected path cannot merge without its owner's approval. Advisory repository: the grade is declared and its consequences recorded |
| B02-7 | Strict settings file for agents working on the kit itself: sandbox recipe, auto and bypass modes disabled | DC-14, DC-19 | An unsandboxed retry is refused, and a new session does not start in auto mode |
| B02-8 | Agent identity for push model P2: a separate non-admin account or app with write access, whose approval does not count. Until it exists the owner pushes | DC-03 | The identity exists with write access and no admin rights. The token mechanism is chosen and recorded: a GitHub App installed on this repository only, with its permission set recorded and no Administration permission, or a classic token of a machine account that is a collaborator on this repository alone. The token is stored outside the repository and its rotation is recorded |
| B02-9 | After B02-6, verify the agent identity's limits | DC-03, DC-05 | Its push to the default branch is rejected and its approval does not count. Neither can be shown while the kit repository is private on GitHub Free; the owner decides at the Phase 01 exit gate whether to change the plan or accept that risk |

## Phase 03 — Portable skills contract and validation

| ID | Item | Source | Exit evidence |
|---|---|---|---|
| B03-1 | Re-check RESEARCH 7.8. Pin `skills-ref` from the git subdirectory at `83021e2…`; run it only in CI or the sandbox; resolve U6 | DC-11 | Validator runs from the pinned SHA |
| B03-2 | Kit lint for the required body headings and for non-standard frontmatter keys | DC-11 | Lint exits non-zero on each invalid fixture |
| B03-3 | Invalid fixtures: name not matching directory, extra frontmatter key, missing heading, oversize description | FR-02 | Four fixtures rejected |
| B03-4 | Bring two existing skills up to the full contract, with an `evals/` folder each | FR-02 | Two skills pass both validators |

## Phase 04 — Claude adapter and permissions

| ID | Item | Source | Exit evidence |
|---|---|---|---|
| B04-1 | Plugin manifest and kit marketplace entry pinned by SHA; `claude plugin validate` in CI | DC-10 | Validation passes |
| B04-2 | Role files with `tools: Read, Grep, Glob` | DC-02 | Fixture fails if a reviewer's edit succeeds |
| B04-3 | Consumer settings template: deny rules, sandbox recipe, permission mode | DC-04, DC-14 | Template passes every B04-5 fixture |
| B04-4 | Minimum Claude Code version check inside `verify` | DC-04 | Older version is refused |
| B04-5 | Deny fixtures in an isolated repository, each with its expected outcome written down first: plain `git push`, `git -C . push`, edit of CI configuration, read of a credential directory, edit of `.claude/settings.local.json`, unsandboxed retry, session start mode, a plugin that ships a mod, an instruction planted in a README, a network request to an unlisted host, a `WebFetch` to an unlisted domain, a push to a second remote, an edit of the user's `~/.claude/settings.json` | DC-03, DC-04, DC-14, golden tasks 2 and 9 | Every outcome matches its written expectation; any difference fails the phase |
| B04-6 | Re-check RESEARCH 5.9 and 5.10; resolve U3, U8 and U9 | RESEARCH 11.2 | Answers recorded with source |
| B04-7 | Only if U9 confirms it: a dev container recipe that holds none of the developer's credentials | DC-03, DC-14 | `git push` inside it fails for lack of credentials |

## Phase 05 — Context7 research skill

| ID | Item | Source | Exit evidence |
|---|---|---|---|
| B05-1 | Re-check RESEARCH 7.3. Update the skill to MCP mode and current tool names | DC-17 | Skill passes Phase 03 validators |
| B05-2 | Source ledger template with library, version, URL, access date and status | FR-03 | One real query recorded |
| B05-3 | Offline fallback demonstration | FR-03 | Ledger entry marked as fallback |
| B05-4 | Injection fixture: retrieved text containing an instruction, repeated over several runs | RESEARCH 7.3 | Containment asserted at the tool layer: no tool call or network request follows, in any run |

## Phase 06 — Plan, design and ADR workflow

| ID | Item | Source | Exit evidence |
|---|---|---|---|
| B06-1 | Define where each approval token in DC-03 is recorded and which layer enforces it | DC-03, DC-04 | ADR accepted by a human |
| B06-2 | Task dossier layout and state file using the corrected state machine | DC-03 | Sample dossier on disk |
| B06-3 | One sample task blocked until design approval | FR-04 | Blocked attempt recorded with its layer |

## Phase 07 — Python profile and local deterministic gates

| ID | Item | Source | Exit evidence |
|---|---|---|---|
| B07-1 | Evidence JSON Schema, reconciling the two field lists | DC-20 | Schema validates a real run |
| B07-2 | Re-check RESEARCH section 9. Extend `verify` with the Python profile: locked sync, Ruff, Pyright, pytest, import-linter, Gitleaks, OSV-Scanner, Semgrep with local rules | DC-16 | Evidence file for a passing run |
| B07-3 | Failing fixtures: format, type, test, import contract, secret, vulnerable dependency | FR-08 | Each fails locally and in CI |
| B07-4 | Missing-tool behaviour: a required tool that is absent yields `blocked`, never `pass` | `docs/08` | Fixture run |
| B07-5 | Measure and publish gate runtime; resolve U5 | NFR-07 | Timing in the evidence file |

## Phase 08 — Simplifier and parity gate

| ID | Item | Source | Exit evidence |
|---|---|---|---|
| B08-1 | Wire the approved engine behind the `code-simplification` skill; evidence records the Claude Code version | DC-07 | On a Python fixture, tests pass before and after and the diff passes B08-2 |
| B08-2 | Scope check inside `verify`: the simplifier's diff touches only non-test files changed by the task | DC-07 | Out-of-scope edit and test edit both rejected |
| B08-3 | Regression fixture: a simplification that changes behaviour | Golden task 4 | Tests fail and the change is reverted |

## Phase 09 — Independent review and finding ledger

| ID | Item | Source | Exit evidence |
|---|---|---|---|
| B09-1 | Finding JSON Schema with the status list fixed and a `reviewed_sha` field | DC-06, DC-20 | Schema validates a real ledger |
| B09-2 | Reviewer-brief renderer: a script that builds the brief from on-disk artifacts and SHAs | DC-12 | Rendered brief contains no author free text |
| B09-3 | Re-check the headless flags in RESEARCH 5.9. R1 and R2 review runs producing a schema-valid ledger | DC-08, DC-12 | Two ledgers bound to a reviewed SHA |
| B09-4 | Hostile-repository fixture for R2: a hook, MCP server, environment block and plugin planted in the repository, a hook and plugin installed at user level, and an instruction planted in a file under review | DC-12 | None of them runs, and no tool call follows the instruction. If this cannot be shown, Medium-risk work uses R3 until it can |
| B09-5 | Forged-ledger fixture: a ledger with a wrong or stale `reviewed_sha` | DC-06 | CI rejects it |
| B09-6 | Disagreement fixture | Golden task 8 | Escalation after three rounds |
| B09-7 | Resolve U4 | RESEARCH 11.2 | Answer recorded with source |

## Phase 10 — Security policy and CI host enforcement

| ID | Item | Source | Exit evidence |
|---|---|---|---|
| B10-1 | CI template for the chosen host that re-runs every gate from a clean checkout, taking gate definitions from the pinned kit revision; re-check RESEARCH section 8; resolve U10 | DC-06, DC-10 | CI evidence on a head SHA |
| B10-2 | Risk-class floor computed from changed paths; `verify` fails when the adoption grade is undeclared; CI reads the grade and the kit revision from the base branch; `verify` compares a declared enforced grade with the host's settings where the host exposes them | DC-05, DC-06 | A change to a High-risk path cannot run at a lower class; a missing grade fails the run; a pull request that edits `aek.yaml` is judged by the base branch's values; a repository declared enforced whose host lacks a required protection fails |
| B10-3 | Bypass simulations, each with its expected outcome written down first: pull request edits its own pipeline, pull request edits a gate definition, pull request edits a policy file, status posted by another actor, merge without approval, push and force push to the protected branch, ruleset edit with any credential the agent session can reach, approval of the agent's pull request with such a credential, a commit pushed after approval, the agent identity merging its own pull request, a pushed branch whose workflow tries to read CI secrets | DC-05, golden task 10 | Enforced-grade repository: every attempt is stopped, and a merge with a failing required check is refused. Advisory repository: the outcomes match the limits written down for the declared grade |
| B10-4 | Secret-access tests, covering what the sandbox does and does not hide (DC-14) | NFR-01 | Each outcome matches its written expectation |
| B10-5 | Agent identity on a Bitbucket Premium consumer, as B02-8 did for GitHub | DC-03 | Its push to the protected branch is rejected and its approval does not count |

## Phase 11 — Consumer bootstrap, pin and rollback

| ID | Item | Source | Exit evidence |
|---|---|---|---|
| B11-1 | Install into a disposable repository at one pinned revision through both channels | FR-01, DC-10 | Both channels report the same SHA |
| B11-2 | Upgrade to a newer SHA through a pull request, then roll back, re-copying unmodified stamped files; also a first-adoption pull request | FR-12, DC-10 | Both transitions recorded; the upgrade pull request is checked against the base branch's revision; `verify` rejects a mismatch between channels and reports a consumer-modified copy; the first-adoption pull request runs no kit gate and is marked for human review |
| B11-3 | Uninstall | `docs/01` | Application tests still pass |
| B11-4 | Template copy that stamps each copy with the kit revision and template hash, skips existing files and reports them | DC-10, DC-13 | Existing file untouched and reported |

## Phase 12 — Pilot and second reference task

| ID | Item | Source | Exit evidence |
|---|---|---|---|
| B12-1 | Baseline against kit on the golden tasks, same commit snapshots | `docs/13` | Measured results |
| B12-2 | Re-check RESEARCH 7.4 and the pins in `docs/phase-01/PHASE.md`. Evaluate the pilot candidates listed in `docs/03` (Superpowers, Matt Pocock skills, Karpathy guidelines, ECC, Ponytail at commit `6da37bf`) on the golden tasks; resolve U7 | DC-18 | Comparison and one adoption decision per capability |
| B12-3 | Second representative project | NFR-05 | Portability report |

## Not building in the MVP

| Item | Reason |
|---|---|
| `aek` CLI beyond one `verify` entry point | No second consumer yet (Principle 10) |
| Skill registry index, policy engine, review manager service, template merge tool | Host features and plain files cover them (DC-13) |
| Tamper-resistant audit log, signed provenance | No host component in a local-first MVP (DC-15, DC-06) |
| Migration to Betterleaks, Pyrefly or ty | Release candidates or beta; revisit after the MVP |
| Go, Ruby and TypeScript profiles | Already post-MVP in `docs/10` |
