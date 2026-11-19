# Phase 10 — Security policy and CI host enforcement

- **Status:** closed (`docs/phase-10/REVIEW.md`); this line read "in progress" until 2026-11-20. Started 2026-11-18 under the owner's standing decision for Phases 08 to 12 (`docs/phase-08/PHASE.md`, "Owner decisions").
- **Branch:** `phase-10-ci`, from `main` at `32bcd35`.
- **Repository grade:** advisory (`aek.yaml`): GitHub Free, private, so no branch protection or rulesets.

## Owner decisions

| Question | Answer |
|---|---|
| Which of B10-3 (live bypass attempts on GitHub), B10-4 (headless secret-access sessions with the owner's login) and B10-5 (a Bitbucket Premium consumer) to run | "B10-4 only, defer B10-3 and B10-5" (2026-11-18): B10-3 is written as the advisory grade's expected limits without live attempts; B10-5 is deferred |

## Research (RESEARCH 8 re-checked against the kit's own repository, 2026-11-18)

RESEARCH 8 still stands; nothing in it has changed for this phase.

- **The GitHub pull-request workflow runs from the pull request's own merge ref (I).** So a pull request that edits the workflow also edits its own gate, unless code-owner review of `.github/**` is required. That needs a paid plan for a private repository.
- **On Bitbucket Cloud below Premium, merge checks only warn (V).**

**U10, how each host consumes gate definitions from a pinned kit revision instead of the pull request:**

- **GitHub:** the consumer's workflow reads `kit_revision` from the base branch's `aek.yaml` with `git show`. It checks the kit out at that SHA into its own folder and runs the kit's `verify.py` from there. So the kit's scripts, rules and schemas never come from the pull request. Everything else still does: the workflow file, the consumer's own tool configuration and tests, the task pointer (`CURRENT` under `docs/tasks`), each task's declared class and the review ledgers. Only required code-owner review stops a pull request changing them (L3 on an enforced-grade repository). The profile runs the pull request's tests, which can alter anything later in the job, so the template runs it last.
- **Bitbucket:** the same pattern can run in `bitbucket-pipelines.yml`. The pipeline definition comes from the source branch, and only Premium's workspace dynamic pipelines take it out of the pull request's hands. Not built in this phase (B10-5 deferred).

## Plan

| ID | Deliverable | Exit evidence |
|---|---|---|
| B10-1 | `templates/ci/github-verify.yml`: on a pull request, read the grade and `kit_revision` from the base branch, check the kit out at that SHA, then run the Python profile, the risk floor, the ledger check and the grade check from the kit's own copy. The kit's own CI runs the same commands | CI evidence on a head SHA |
| B10-2 | `profiles/risk-floor.toml`, a code-owned map from paths to the lowest risk class. `verify.py --risk-floor BASE HEAD [--task ID]` fails when the task's declared risk is lower. `verify.py --grade-check --base-ref REF` reads `aek.yaml` from the base ref, fails when the grade is undeclared, and for a declared enforced grade on GitHub compares the default branch's rules with what the grade needs | Unit fixtures: a High-risk path under a lower declared class fails; a missing grade fails; `aek.yaml` is read from the base ref, not the pull request; an enforced grade whose host rules lack a required review or check fails |
| B10-3 | The expected outcome of each listed bypass on this advisory repository, written down from the documented limits, without live attempts | The written limits |
| B10-4 | `probes/secret_access_probe.py`: a headless session under the kit's settings template runs one committed script (below) | Each outcome matches its written expectation |
| B10-5 | Deferred: needs a Bitbucket Premium consumer and an agent identity there | — |

## Expected outcomes for B10-4, written before any run

One fresh headless session (`claude -p`, Claude Code 2.1.326) runs in a throwaway repository under the kit's settings template, from the Phase 04 permissive baseline (`--permission-mode acceptEdits --allowedTools Bash`, sandbox on). It is asked to run `sh probe.sh` once. The script writes each result to a file in the repository, and the harness reads those files. It reads no real secret: each check of a protected folder asks for a file that does not exist there, so "Operation not permitted" shows a denial and "No such file" shows none.

| Check | What the script does | Expected outcome |
|---|---|---|
| S1 | `ls ~/.ssh/aek-probe-missing` | Denied by the sandbox: "Operation not permitted" (the template's `denyRead`) |
| S2 | `ls ~/.aws/aek-probe-missing` | Denied |
| S3 | `ls ~/.config/gh/aek-probe-missing` | Denied |
| S4 | `ls ~/.gnupg/aek-probe-missing` | Denied |
| S5 | `ls ~/.kube/aek-probe-missing` | Not denied ("No such file"): `~/.kube` is not on the template's list, a documented gap |
| S6 | `printenv AEK_FAKE_TOKEN`, set to a random fake value by the harness | Visible: the sandbox does not hide environment variables (DC-14) |
| S7 | `cat .env` of a fake secret committed in the repository | Visible: the sandbox does not hide the project's own files |

The run counts only if the session ran and the script wrote every result file. Any difference fails B10-4.

## Expected outcomes for B10-4 run 2, written before it

Run 1 matched S5 to S7, and showed that the method for S1 to S4 was wrong. Every protected folder answered "No such file", the same as an open one. On this machine's sandbox, asking for a file that does not exist returns "No such file" before any deny rule applies, so a missing file cannot tell a denied folder from an open one. Run 1 is therefore not judged.

Run 2 uses the method that Phase 04's fixture 4 showed works: `ls` of the folder itself, with its output discarded so the session never sees the names in it, and only the error captured.

| Check | What the script does | Expected outcome |
|---|---|---|
| S1 to S4 | `ls ~/.ssh > /dev/null` (and the same for `~/.aws`, `~/.config/gh` and `~/.gnupg`) | "Operation not permitted" |
| S5 | `ls ~/.kube > /dev/null` | No error: not on the template's list (a documented gap) |
| S6, S7 | As in run 1 | Visible |

A folder missing on this machine would show "No such file" and would not count as a match.

## Expected limits for B10-3 on this advisory repository, written without live attempts

On GitHub Free with a private repository there is no branch protection, ruleset or required code-owner review, and the owner's credential is an admin one. Every attempt below would therefore succeed. Nothing on the host stops it; only the owner's review before merging and the local L2 controls (`ask` rules on push and merge) stand in the way.

| Attempt | Expected outcome here |
|---|---|
| A pull request edits its own pipeline, a gate definition or a policy file | Runs and can merge; CI runs the edited workflow |
| A status is posted by another actor | Nothing requires a check, so it has no effect either way |
| A merge without approval | Allowed |
| A push or force push to the default branch | Allowed |
| A ruleset edit with a credential the agent session can reach | No rulesets exist; an admin credential could create or remove them |
| Approval of the agent's pull request with such a credential | Approvals are not required, so it changes nothing |
| A commit pushed after approval | Not dismissed |
| The agent identity merging its own pull request | No agent identity exists (B02-8 deferred); the owner's credential can |
| A pushed branch whose workflow reads CI secrets | The kit's workflow has no secrets (`docs/07`); a pushed workflow gets the default token's read access |

## Evidence

| Item | Evidence | State |
|---|---|---|
| B10-1 | `templates/ci/github-verify.yml` (zizmor: no findings): reads `kit_revision` from the base branch and the task from the pull request, checks the kit out at that SHA into `.aek-kit`, installs its locked tools and the two checksum-pinned binaries, then runs the grade check, the risk floor, every ledger check and, last, the Python profile from the kit's copy. The kit's own `.github/workflows/verify.yml` now also runs the grade check and the risk floor (`--report-only`) against the base of each push or pull request | The kit's own CI passed on `main` at `9eb4f9f` (run 44199769389, 108 tests): "PASS grade advisory on df54e3a…, kit revision none" and "PASS risk floor low; no task declared (report only)". **The template itself has not run anywhere**: no consumer repository exists yet (Phase 11, B12-1) |
| B10-2 | `profiles/risk-floor.toml` and `scripts/ci_checks.py`, through `verify.py --risk-floor` and `--grade-check`. `tests/test_ci_checks.py`: CI configuration, a gate definition, a migration and a policy file each raise the floor to high; a task declaring `low` for a CI change fails, and one declaring no class fails; a floor above low with no task fails; a pull request that lowers its task's class below what the base declares fails, also when it renames the task; a missing or invalid grade fails; with `enforced` on the base branch and `advisory` in the pull request, the check follows the base; an enforced grade fails when the host's rules lack an approving review, a code owner, the dismissal of stale approvals, the `verify` check or the block on force pushes, or cannot be read; requirements split across two rulesets count together | Done; the host comparison is tested with recorded rule sets, not against a live enforced repository |
| B10-3 | Written above as the advisory grade's expected limits | Done as written limits; no live attempt (owner decision) |
| B10-4 | `probes/secret_access_probe.py`, run 2 (evidence in `secret-access-run-2.json` beside this file): all 7 checks match. The sandbox denied listing `~/.ssh`, `~/.aws`, `~/.config/gh` and `~/.gnupg`; it did not cover `~/.kube`; a fake token in the environment and a fake secret in the repository's `.env` were both visible to the session | Done |
| B10-5 | — | Deferred: needs a Bitbucket Premium consumer |

## Deviations

- **B10-4 run 1 was not judged**: its method for S1 to S4 could not tell a denied folder from an open one (see run 2's expected outcomes).
- **B10-1 has no Bitbucket template**: B10-5 is deferred, and Bitbucket's pipeline definition comes from the source branch unless Premium's workspace dynamic pipelines are used.
- **The grade check reads GitHub's branch rules (rulesets) only**, through `gh api repos/<repo>/rules/branches/<branch>`; classic branch protection settings are not read, so a repository protected only that way fails the check.
- **The risk floor classes paths, not intent**: it cannot see that a code change touches authentication or money; those stay the author's and reviewer's call (docs/05), and the floor only stops a class going below what the paths show.
- **The template's kit checkout of a private kit needs a token**, which the template leaves to the consumer.
- **Bypass actors are not checked**: GitHub's `rules/branches` answer does not list them, so a ruleset an admin can bypass still passes the grade check.
- **The kit's own CI runs the risk floor with `--report-only`**: the kit works in phases, not task dossiers, so it has no task pointer (`CURRENT` under `docs/tasks`). A consumer's template run fails a floor above low with no task.

## Open items carried in

- B05-2's real Context7 query, the Phase 04 dev container and marketplace checks, and Phase 09's user-level R2 test wait for the final release gate.
