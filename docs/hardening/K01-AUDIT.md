# K01 — Hardening audit and plan for a proposed v0.2.0

- **Date:** 2026-11-18. **Kit revision audited:** `2250e4217bbcfa4d948f878b4760b04a534ab125` (`main`, clean, equal to `origin/main`).
- **Consumer used as compatibility test:** `historical-engine`, pinned to the same revision, uncommitted bootstrap. It was read and copied, never modified.
- **Status:** audit only. No kit code, skill, role or template was changed. This file is the one addition and is uncommitted.
- **Stops at:** the approval gate at the end of this document.

## 1. Summary

Nine gaps were reported. Verified against the code:

| # | Reported gap | Verdict | Short reason |
|---|---|---|---|
| 1 | Reliability Reviewer missing | **Confirmed** | Specified in `docs/04`, no role file |
| 2 | Performance Reviewer missing | **Confirmed, with a design conflict** | Specified with a shell; `verify` requires every role to be read-only |
| 3 | TDD skill missing | **Confirmed; deliberately deferred** | Upstream candidates listed, evaluation waits on owner action O8 |
| 4 | Requirements skill and template missing | **Confirmed** | Name reserved in `docs/03`; nothing built |
| 5 | Bitbucket CI adapter missing | **Confirmed; deliberately deferred** | B10-5 deferred; installer and grade check are GitHub-only |
| 6 | Python `src/` layout unsupported | **Confirmed** | Already recorded as release-gate K1 with evidence |
| 7 | OSV-Scanner integration incomplete locally | **Confirmed, and wider than reported** | No preflight, no version check, and the kit's own tests fail without it |
| 8 | Adoption-grade criteria unclear | **Partly confirmed** | Criteria are written; verification exists for GitHub only and cannot run before a host exists |
| 9 | Permission and sandbox tests not executable | **Mostly not a gap** | A 15-fixture executable probe exists; it has not been run on a consumer and is not wired to evidence |

Found during the audit, not in the report:

| # | Finding | Severity |
|---|---|---|
| A1 | Hardening phase names `K01`–`K07` collide with the open release-gate items `K1`–`K5` in `docs/RELEASE-GATE.md`, which mean different things | Medium (confusion in evidence and reviews) |
| A2 | Version identity is inconsistent: `pyproject.toml` says `0.1.0`, the plugin says `0.4.0`, the README says `0.1.0-design` and "not a shipped product", and `CHANGELOG.md` stops at Phase 02 | Medium (blocks a meaningful "v0.2.0") |
| A3 | Release-gate K5 will hit `historical-engine` as soon as it needs a package registry: editing `allowedDomains` in the copied settings fails `--consumer-check` | High for the consumer |
| A4 | Release-gate K2 (empty lock fails the audit) was worked around in the consumer by pinning `pytest`; the kit still has no status for it | Low |
| A5 | Local tools are taken from `PATH` with no version check: CI pins OSV-Scanner 2.7.0 by checksum, Homebrew currently ships 2.7.1 | Medium (local and CI results can differ) |

**Recommendation: GO for K02–K07 as planned below, after four owner decisions (section 9).** No finding requires redesigning the kit. Every change fits an existing extension point.

## 2. Evidence

Commands ran from the kit checkout on macOS arm64, Python 3.12.2, uv 0.13.8, Claude Code 2.1.326.

| ID | Command | Result |
|---|---|---|
| E1 | `uv run --locked python -I scripts/verify.py` | 13 of 13 checks PASS |
| E2 | `uv run --locked python -P -m unittest discover -s tests` (the CI command) | **16 tests fail** (9 in `test_python_profile`, 7 in `test_simplifier_parity`). Sampled cause: `dependency audit` is `blocked` where the test expects `pass`, because `osv-scanner` is not on `PATH` |
| E3 | `command -v osv-scanner` | Not found. `gitleaks` 8.30.1 is present and happens to equal the CI pin |
| E4 | `brew info osv-scanner` | Stable is 2.7.1; CI pins 2.7.0 |
| E5 | `verify.py --consumer-check --target historical-engine` | PASS |
| E6 | `verify.py --profile python --target historical-engine` | 8 PASS, `dependency audit` BLOCKED ("osv-scanner is not installed"); run fails |
| E7 | On a scratch copy of the consumer: reinstall at the same revision, roll back to `07d2d36`, check, reinstall at `2250e42`; compare SHA-256 of every file before and after | Every step succeeded; the tree is byte-identical after the round trip; `AGENTS.md`, `CLAUDE.md` and all project files untouched |
| E8 | On the scratch copy: add `pypi.org` to `allowedDomains`, then `--consumer-check` | FAIL: "not the kit's copy" (K5 reproduced) |
| E9 | `ls .claude/agents skills templates templates/ci` | Roles: `architect`, `code-reviewer`, `security-reviewer`. Skills: `context7-research`, `architecture-review`, `code-simplification`, `independent-review`. CI templates: `github-verify.yml` only |
| E10 | `grep -rni bitbucket scripts templates probes tests/*.py` | Two lines, both deny rules in `templates/claude-settings.json`. No adapter code |
| E11 | `docs/phase-12/portability-run-1.json` | A `src`-layout project: `import contracts` and `tests` fail ("Could not find package … in your Python path"); an empty lock fails the audit |
| E12 | `docs/phase-04/deny-fixtures-run-6.json`, `docs/phase-04/PHASE.md` lines 108–122 | 15 permission and sandbox fixtures, recorded run exists |

Not run in K01: the deny-fixture probe (it starts headless Claude sessions on the owner's login and probes the home folder; needs approval), any CI, any Bitbucket pipeline, any Context7 query (no version-sensitive API was changed; each later phase names its own queries).

## 3. Gap by gap

### Gap 1 and 2 — Reliability and Performance Reviewers

- `docs/04-agents.md` lists both roles. `.claude/agents/` holds three files, and `.claude-plugin/plugin.json` lists those three.
- `independent-review/SKILL.md` already asks one reviewer to cover "security, concurrency, reliability, performance". So today these are covered thinly by a generalist, with no dedicated checklist or deliverable.
- **Conflict for Performance:** `docs/04` gives the Performance Reviewer a shell ("runs benchmarks … changes are discarded"). `verify.py` `check_roles` fails any role that does not declare exactly `tools: Read, Grep, Glob`, and deny fixture 14 proves that restriction. A role with a shell would weaken a tested control.
- **Reusable solution:** follow the Security Reviewer pattern, which "reads scanner output produced by the gate step". The Performance Reviewer stays read-only and reviews benchmark evidence produced by a deterministic step. No new enforcement, no exception to `check_roles`.
- **Extension point:** a new `.md` under `.claude/agents/` plus one line in `plugin.json`. `findings.schema.json` takes `reviewer` as free text, so the ledger needs no schema change.

### Gap 3 — TDD skill

- `docs/03` reserves the name `tdd-implementation` and lists three upstream candidates (Superpowers `test-driven-development`, Matt Pocock `tdd`, ECC `tdd-workflow`), pinned in `third-party.lock.toml` with status below `adopted`. The Phase 12 pilot that would compare them needs owner action O8 (approve downloads), which is open.
- `docs/03` also says the first release should reference upstream skills "instead of writing copies".
- So this is an **owner decision**, not an engineering unknown: vendor one upstream folder at its pinned SHA (MIT, attribution) after the pilot, or write a short kit-native skill.
- **Recommendation:** kit-native, about one page, because the kit already owns what makes TDD checkable here: the simplifier-parity gate proves tests were not edited during simplification, and the evidence schema records test runs. An upstream skill brings its own orchestration vocabulary and cannot reference those gates. Record the decision as an ADR and mark the three upstream entries `reference`.

### Gap 4 — Requirements skill and template

- `docs/03` reserves `requirements-analysis`. `templates/` has `SYSTEM_DESIGN.md` (with a "Requirements and non-goals" heading) and `task/TASK.md`, and no requirements template.
- `docs/15-requirements.md` is the kit's own requirements document and already has a working format: IDs (`FR-nn`, `NFR-nn`), a statement, an enforcement layer and a trace. **Reuse that format** for the template instead of inventing one.

### Gap 5 — Bitbucket CI adapter

- `scripts/consumer.py` `COPIES` is a fixed two-entry map: Claude settings and the GitHub workflow. The installer always writes `.github/workflows/aek-verify.yml`. A Bitbucket consumer gets a GitHub file and no pipeline.
- `scripts/ci_checks.py` `check_grade` reads `GITHUB_REPOSITORY` and calls `gh api`. It already takes `fetch_rules` as a parameter, which is the seam for another host.
- `templates/ci/github-verify.yml` inlines five `verify.py` calls and the tool downloads. A second adapter that repeats them would drift.
- Host limits already written in `docs/09` and `docs/phase-10`: on Bitbucket the pipeline file comes from the pull request's source branch; below Premium, merge checks only warn; pipeline sharing pins to a branch or tag, not a SHA. So **a Bitbucket consumer is advisory grade** unless Premium controls are proven, and the adapter must say so rather than imply enforcement.
- The kit lives on GitHub. A Bitbucket pipeline must clone it with a read-only credential, which puts a secret in the pipeline (GitHub's template uses none).

### Gap 6 — `src/` layout

- `scripts/python_profile.py` `gates()` runs `lint-imports` with the target as the working directory and `pytest … -o pythonpath=<target>`. `shadowed()` inspects only the target's top level. A package under `src/` is not importable (E11).
- `historical-engine` was bootstrapped flat because of this, and passes. Flat consumers must keep producing identical gate results.
- The release gate already constrains the fix: accept only a `src/` folder inside the target, and keep the shadowing block for every folder put on the path.

### Gap 7 — OSV-Scanner on the workstation

- The profile finds `osv-scanner` and `gitleaks` with `shutil.which`. If absent: status `blocked`, note "osv-scanner is not installed". That is correct fail-closed behavior, but there is no install guidance, no preflight, and no version check (A5).
- CI installs both by pinned URL and SHA-256, Linux x64 only, inline in the workflow. There is no single place that names the pins.
- The kit's own unit tests assume the binaries exist and fail without a clear message (E2). A contributor on a fresh machine sees 16 red tests.

### Gap 8 — Adoption grade

- Criteria exist and are specific (`docs/09`, ADR-008): enforced needs blocked merges, stale-approval dismissal, protection of three path groups, code-owner approvals and no admin credential in the agent's reach.
- Verification exists for **GitHub** (`rule_problems` checks reviews, code owners, stale dismissal, the required check, force-push). Bypass actors are not visible to that API and are not checked; this is stated in the code.
- What is unclear in practice, as the consumer adoption showed:
  1. Before a repository has a host, nothing can be verified, yet `verify` reports only "undeclared". There is no "what do I do now" output.
  2. There is no checklist a human can tick to decide the grade; the criteria are prose across two documents.
  3. On Bitbucket there is no verification at all.
  4. The per-workstation credential condition ("no credential the agent can reach has admin rights") has no check and no recorded attestation.

### Gap 9 — Permission and sandbox validation

- `probes/deny_fixtures.py` is executable and takes a consumer's settings file as its second argument. Its 15 fixtures cover push (four forms and evasions), CI and policy edits, credential reads, unsandboxed retry, start modes, planted instructions, network egress, user-settings edits and reviewer-role edits. `probes/secret_access_probe.py` adds secret access.
- Real gaps:
  1. It has **not been run against `historical-engine`'s copied settings**.
  2. Its output is its own JSON, not the evidence schema, and `verify` has no entry point for it.
  3. No fixture writes to a **sibling directory outside the repository**, which is exactly the consumer's "legacy repositories are read-only" requirement.
  4. It cannot run in CI (it needs an interactive Claude login); that limit should be stated where the gate list is.

## 4. Architecture and extension points

The kit's shape supports all seven phases without new mechanisms:

| Need | Existing seam | Change |
|---|---|---|
| New review roles | `.claude/agents/*.md` + `plugin.json`; `check_roles` enforces read-only | Two files, two manifest lines |
| New skills | `skills/<name>/SKILL.md` + `evals/cases.md`; `check_skills` + `skills-ref` | Two folders |
| New templates | `templates/*.md` | One file |
| Second CI host | `consumer.COPIES`; `check_grade(fetch_rules=…)` | Make the CI copy depend on a recorded host; add one template |
| Shared CI steps | `verify.py` is the single entry point | One `--ci` mode that runs the existing checks in the existing order |
| Layout support | `python_profile.gates()` and `shadowed()` | Compute import roots once; use them in both |
| Tool pins and preflight | Pins inline in two workflow files | One pins file read by CI templates' generator text and by a preflight |
| Permission evidence | `probes/deny_fixtures.py` | Evidence-schema output; one new fixture |

### Proposed design decisions (each needs an ADR in its phase)

1. **Performance Reviewer is read-only** and reviews benchmark evidence; benchmark execution is a gate step, not a role. Amends `docs/04`.
2. **TDD skill is kit-native** (`tdd-implementation`); upstream TDD skills become `reference`.
3. **CI host is recorded at install** (`--host github|bitbucket`, stored in `aek.copies.json`, default `github`). An existing consumer with no recorded host is treated as `github`, so nothing changes for it.
4. **One shared CI sequence**: `verify.py --ci --base-ref REF`. Both host templates reduce to: fetch base manifest, check out the kit at the pinned SHA, install tools, call `--ci`. `docs/09` deferred a wider command line "until two consumers need it"; two hosts is that trigger, and this is one flag, not a new CLI.
5. **Layout is detected, not configured**: if `<target>/src` is a directory, it is the import root; otherwise the target is. No new manifest key.
6. **Tool pins live in one file** (`profiles/python/tools.toml`: name, version, per-platform URL and SHA-256). `verify.py --preflight` reports found-versus-pinned and prints the install command; it never installs.
7. **A version mismatch of a PATH tool is `blocked`**, same as absence. This is stricter than today, so it ships with the preflight that explains it.

Explicitly not proposed: an orchestrator, a plugin system for hosts, a settings merge tool, automatic tool installation, new hooks.

## 5. Phased plan

Naming: to avoid collision A1, phases are written `H02`–`H07` in kit records (one folder per phase under the hardening docs folder), mapping one-to-one to the requested K02–K07. Every phase uses the kit workflow: task dossier → design (ADR where listed) → **owner design approval** → tests first → implementation → `verify` + unit tests → code simplification → tests again → independent review → **owner approval**. Risk class comes from `profiles/risk-floor.toml`.

Common to every phase:

- **Backward-compatibility test:** `--consumer-check` and `--profile python` on an unmodified copy of `historical-engine` give the same statuses as E5 and E6 (or better), and the E7 round trip stays byte-identical.
- **Evidence:** command, kit SHA, environment, result, in that phase's folder.
- **Definition of Done:** acceptance criteria met with recorded evidence; `verify` and all unit tests pass; reviews recorded with every finding dispositioned; owner approval recorded; nothing pushed without approval.

### H02 (K02) — Reliability and Performance Reviewers

- **Scope:** `reliability-reviewer.md`, `performance-reviewer.md`, both `tools: Read, Grep, Glob`; `plugin.json`; `docs/04` and `docs/08` amendments; ADR for decision 1. **Non-goals:** a benchmark runner, any role with a shell, changes to review levels.
- **Depends on:** nothing.
- **Deliverables:** two role files with input contract, checklist and output format matching `findings.schema.json`; eval cases for each.
- **Tests:** unit — `check_roles` passes with five roles and fails a planted role with extra tools. Integration — deny fixture 14 extended to both new roles (they cannot edit). Golden — task 7 (duplicate side effect) expects a reliability finding; a planted unbounded-query diff with a benchmark record expects a performance finding.
- **Security / compatibility:** no role gains tools; the plugin still loads at the old consumer pin; ledger schema unchanged.
- **Acceptance:** both roles load as `aek:reliability-reviewer` and `aek:performance-reviewer`; both produce schema-valid findings on their fixtures; fixture 14 holds for both.
- **Reviews:** code, architecture, security. Risk: high by path (`.claude/**`).

### H03 (K03) — TDD and Requirements skills

- **Scope:** `skills/tdd-implementation`, `skills/requirements-analysis`, `templates/REQUIREMENTS.md` (format of `docs/15`), ADR for decision 2, lock status updates. **Non-goals:** vendoring upstream text, hooks that force test-first, a requirements tool.
- **Depends on:** owner decision 9.2.
- **Deliverables:** two skills with the standard headings and `evals/cases.md` (positive, negative, false-trigger); the template; `docs/03` and `docs/05` references.
- **Tests:** unit — `check_skills` and `skills-ref validate` pass; lint for required headings. Integration — headless golden task: implement a small function with the TDD skill; expect a failing-test commit or run before the passing one in the evidence. Requirements: given a vague ticket, expect IDs, acceptance criteria and explicit unknowns.
- **Security / compatibility:** skills declare no `allowed-tools` beyond what they need; no license text copied from CC BY-SA sources; existing skill names unchanged.
- **Acceptance:** both skills validate; eval cases recorded with outcomes written first; template used once on a real task (H04's own requirements).
- **Reviews:** code, security (prompt-injection and licence). Risk: medium.

### H04 (K04) — Bitbucket Pipelines adapter

- **Scope:** `verify.py --ci`; `templates/ci/bitbucket-pipelines.yml`; `--host` at install with a recorded host; GitHub template reduced to call `--ci`; `docs/09` host table and limits; ADRs for decisions 3 and 4. **Non-goals:** proving the enforced grade on Bitbucket (needs Premium, O7), dynamic pipelines, a Bitbucket grade API check, any other host.
- **Depends on:** H06 for the pins file if tool downloads are to be single-sourced (otherwise sequence H06 first). Context7 / official docs for: Bitbucket pull-request variables (destination branch), clone depth, image pinning by digest, secured variables in pull-request pipelines.
- **Deliverables:** the template; `--ci`; installer change; tests; a recorded run on a real Bitbucket repository (needs owner action 9.3).
- **Tests:** unit — `--ci` runs the five checks in order and stops on the first failure; install with `--host bitbucket` writes only the Bitbucket file; install with no host on an existing GitHub consumer changes nothing but the revision. Integration — `--ci` on a fixture repository gives the same results as the five separate calls. Parity — both templates call the same single command (asserted by a test that parses both files).
- **Security / compatibility:** the kit checkout credential is read-only and scoped to the kit repository; pull-request pipelines from forks get no secret; the image and every download are pinned by digest or SHA-256; the template states that the pipeline file is pull-request-controlled and the grade is advisory. Existing GitHub consumers: unmodified workflow copies are replaced by the installer as today; modified ones are reported, never overwritten.
- **Acceptance:** one green and one deliberately red pipeline run on Bitbucket, recorded; GitHub template still passes `zizmor` and `actionlint`; `historical-engine` copy upgrades cleanly with and without `--host bitbucket`.
- **Reviews:** code, architecture, security, reliability. Risk: high (CI configuration).

### H05 (K05) — Flat and `src/` layouts

- **Scope:** import-root detection in `python_profile.py`; `shadowed()` over every import root; `examples/` gains a `src`-layout twin of the reference service; closes release-gate K1. **Non-goals:** namespace packages across several roots, monorepo multi-package targets, configurable roots.
- **Depends on:** nothing.
- **Tests:** unit — root detection for flat, `src/`, both present, `src` as a symlink (refused), `src` resolving outside the target (refused). Integration — all nine gates pass on the `src` example; the planted-violation fixtures (lint, type, import contract, failing test, shadowing module under `src/`) each fail their gate. Regression — the flat example's evidence statuses and file counts are unchanged.
- **Security / compatibility:** the shadowing block applies under `src/`; file-count checks still compare against in-scope files; flat consumers see no change (the common backward-compatibility test).
- **Acceptance:** `portability_probe.py` Q2 passes for the `src` project; flat regression identical.
- **Reviews:** code, security. Risk: medium by path, treated as high because it changes what the gates load.

### H06 (K06) — Tool preflight and permission negative tests

- **Scope:** `profiles/python/tools.toml`; `verify.py --preflight`; version check for PATH tools; a clear skip-or-fail rule for kit unit tests that need the binaries (fail in CI, skip with reason locally); the empty-lock status (release-gate K2); deny-fixture probe writes evidence-schema records and gains one fixture: write to a sibling directory outside the repository; documented procedure to run the probe on a consumer. **Non-goals:** installing tools automatically, running the probe in CI, new sandbox mechanisms.
- **Depends on:** nothing. Context7 / official docs for: OSV-Scanner v2 CLI and exit codes, release asset names per platform.
- **Tests:** unit — preflight with tool absent, wrong version, right version; pins file schema; empty-lock status is its own value and never `pass`. Integration — profile run with a fake `osv-scanner` of the wrong version is `blocked`. Negative — the full deny-fixture set, 16 fixtures, run on the template and on `historical-engine`'s copied settings (needs owner approval 9.4; uses the owner's Claude login).
- **Security / compatibility:** preflight prints commands and never executes downloads; a mismatch is `blocked`, never `pass`; expected outcomes for the new fixture are written before its run. Compatibility risk: a workstation that passed with an unpinned tool will now be `blocked` until it matches (migration note).
- **Acceptance:** on a machine without OSV-Scanner, preflight names the tool, the pinned version and the install command, and unit tests report skips, not failures; with the pinned tool, all nine gates pass on `historical-engine` (closing its Phase 00 blocker); the 16-fixture run is recorded for both settings files.
- **Reviews:** code, security, reliability. Risk: high (gate definitions).

### H07 (K07) — Adoption grade, consumer validation, release proposal

- **Scope:** one adoption-grade checklist document a human can tick, per host, with what `verify` checks and what it cannot; `--grade-check` prints the missing items when undeclared or when no host exists; a recorded workstation attestation format; resolve K5 with the owner (how a sanctioned settings edit is recorded); reconcile versions (A2): one version in `pyproject.toml`, `plugin.json`, README and CHANGELOG; CHANGELOG entries for Phases 03–12 and H02–H07; upgrade a **copy** of `historical-engine` to the candidate SHA and record the result; release proposal. **Non-goals:** tagging, publishing, changing the real consumer, claiming a stable release.
- **Depends on:** H02–H06.
- **Tests:** unit — grade output for undeclared, advisory, enforced-without-host, enforced-with-rules. Integration — install, upgrade, rollback, uninstall on the consumer copy, byte comparison of every project-owned file. Golden — full golden-baseline and portability probes at the candidate SHA.
- **Security / compatibility:** the agent still never writes the grade; the K5 mechanism cannot be used to weaken a deny rule (only named, additive fields such as `allowedDomains`, if that is the owner's choice).
- **Acceptance:** section 7 criteria all recorded.
- **Reviews:** code, architecture, security, reliability, performance (the new roles review the release diff). Risk: high.

### Order and size

`H06 → H05 → H02 → H03 → H04 → H07`. H06 first because it removes the red local test run that would otherwise sit under every later phase's evidence, and gives H04 its pins file. H05 and H02 are independent and small. H04 is the largest and has an external dependency. Rough size: H02 small, H03 small, H05 small-to-medium, H06 medium, H04 medium-to-large, H07 medium.

## 6. Breaking-change risks and migration

| Change | Who is affected | Risk | Migration |
|---|---|---|---|
| GitHub workflow template rewritten to call `--ci` | Consumers with an unmodified copy | Low: the installer replaces stamped, unmodified copies | Upgrade pull request shows the new file; it is checked by the old revision's gates, as `docs/09` describes |
| Same | Consumers who edited the workflow | None automatically; the installer reports and leaves it | Human merges by hand |
| `--host` recorded in `aek.copies.json` | Existing consumers | None: missing host means `github` | None |
| PATH tool version mismatch becomes `blocked` | Workstations with a different OSV-Scanner or Gitleaks | Medium: a previously passing local run fails | Run `--preflight`, install the pinned version; CI is unaffected |
| `src/` detection | A flat consumer that happens to have an unrelated top-level `src/` folder | Medium: its import root would move | Detect only when `src/` contains a Python package and the target root does not; otherwise report the ambiguity as `blocked` with a clear note |
| Two new roles in the plugin | All consumers on upgrade | Low: additive | None |
| Version reconciliation | Anything reading the plugin version | Low | State the mapping in the CHANGELOG |
| Performance Reviewer read-only | `docs/04` readers | Low: no implementation depended on the shell | ADR records the amendment |

`historical-engine` stays on `2250e42` throughout. Its upgrade is a separate, approved step after the release proposal.

## 7. Proposed release acceptance criteria (v0.2.0 candidate)

All recorded with command, SHA and result:

1. `verify` passes and every unit test passes on Linux CI; on a workstation without the external binaries, tests skip with a reason and `--preflight` explains what to install.
2. Five read-only roles and six skills validate; each new one has recorded eval outcomes.
3. The same `--ci` command is the only gate step in both host templates; one recorded passing and one recorded failing run on GitHub and on Bitbucket.
4. All nine profile gates pass on the flat reference service, the `src` reference service, and an unmodified copy of `historical-engine`.
5. Flat-layout evidence for the reference service is status-identical to the pre-change run.
6. The 16 deny fixtures match their written expectations on the template and on the consumer's copied settings.
7. Install, upgrade from `2250e42`, rollback to `2250e42` and uninstall on the consumer copy leave every project-owned file byte-identical.
8. No check, deny rule, approval gate or fail-closed status is removed or relaxed; a reviewer confirms this against the full diff `2250e42..candidate`.
9. Independent code, architecture, security, reliability and performance reviews recorded, every finding dispositioned, at most three rounds per phase.
10. One version string everywhere; CHANGELOG complete; release-gate K1, K2 and K5 closed or explicitly carried.
11. The release is labelled **beta**: the enforced grade remains unproven on any host (O5–O7), and that is stated.

## 8. Prioritized backlog

| Priority | Item | Phase |
|---|---|---|
| P0 | Tool preflight, pins file, unit tests that do not fail on a missing binary | H06 |
| P0 | Run the deny fixtures on the consumer's settings; add the sibling-directory fixture | H06 |
| P0 | K5: sanctioned edit of copied settings (`allowedDomains`) | H07, decision needed early |
| P1 | `src/` layout (K1) | H05 |
| P1 | Reliability and Performance Reviewers | H02 |
| P1 | TDD and Requirements skills, requirements template | H03 |
| P1 | Bitbucket adapter and shared `--ci` | H04 |
| P2 | Adoption-grade checklist and clearer `--grade-check` output | H07 |
| P2 | Version and CHANGELOG reconciliation (A2) | H07 |
| P2 | Empty-lock status (K2) | H06 |
| P3 | Golden-task baselines (K3), unbacked-claim gate (K4) | Not in v0.2.0; carried in the release gate |

## 9. Owner decisions needed before H02–H07 start

1. **Phase naming:** accept `H02`–`H07` in kit records to avoid the `K1`–`K5` collision, or rename the release-gate items.
2. **TDD skill:** kit-native (recommended) or vendor one upstream folder after the O8 pilot.
3. **Bitbucket:** provide a Bitbucket repository and a read-only credential for the kit checkout for H04's recorded runs, and confirm the adapter ships as advisory-grade.
4. **Deny-fixture run:** approve running the probe with your Claude login against the template and `historical-engine`'s settings (it probes your home folder, fixtures 6 and 13).
5. **K5 direction:** which fields of the copied settings a consumer may change, and where that is recorded.
6. **Order:** accept `H06 → H05 → H02 → H03 → H04 → H07`.

## 10. Approval gate

K01 is complete. Nothing in K02–K07 has been started. No push, merge, tag or release has been made.
