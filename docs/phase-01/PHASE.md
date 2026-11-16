# Phase 01 — Requirements, boundaries and threat model

- **Status:** work complete; awaiting the owner's decision at the exit gate. Phase 02 has not been started.
- **Branch:** `phase-01-requirements`, stacked on `phase-00-research`. Nothing was pushed or merged; no remote exists.
- **Date:** 2026-11-16.

## Entry gate and dependencies

- The owner decided all 20 design corrections and then approved starting Phase 01 on 2026-11-16.
- Inputs: `docs/phase-00/RESEARCH.md`, `DESIGN_CORRECTIONS.md` and `BACKLOG.md`.
- Baseline commit `d2ee533` on `main` (backlog item B01-0).

## Scope (one small deliverable)

Specification documents only: `README.md` and `docs/**`. Backlog items B01-1 to B01-5.

## Explicit non-scope

- No change to `CLAUDE.md`, `AGENTS.md`, `.claude/agents/`, `skills/`, `templates/` or `examples/`. The parts of DC-01, DC-02, DC-07, DC-11 and DC-17 that touch those files happen in Phases 02 to 05.
- No code, CI, repository settings, remote, push or merge.
- Context7 was not used: no third-party integration was written. Code Simplifier was not run: no code was written.

## File/module ownership

One writer on one branch.

- **Changed:** `README.md`; `docs/01` to `docs/10`, `docs/12`, `docs/13`, `docs/15`; two rows of `docs/phase-00/BACKLOG.md`.
- **Added:** four files in `docs/decisions/`; this record.
- **Untouched:** `docs/11`, `docs/14`, and everything listed under non-scope.

## Contracts changed

All are specification; none is implemented.

| Contract | Change | Where |
|---|---|---|
| Task state machine | `awaiting_push_approval` and `awaiting_merge_approval` replace `awaiting_approval`; `draft_pr` now precedes `ci_verified`; approval `merge_approved` added | `docs/05` |
| Consumer manifest | Reduced to `aek_revision`, `profile`, `adoption_grade` | `docs/09` |
| Evidence fields | `profile` and `tool` added; this list is the single source | `docs/08` |
| Findings ledger | `reviewed_sha` added | `docs/08` |
| Lock manifest | `pin_type`, `min_host_version`, hooks/MCP/mods flags added | `docs/03`, `docs/12` |
| Requirements tables | "Enforcing layer" and "Evidence" columns added | `docs/15` |

## Tests

Documents have no executable tests yet; Markdown lint arrives in Phase 02. A throwaway script ran six mechanical checks instead. It is not part of the repository.

| Check | Result |
|---|---|
| Wording removed by the corrections is absent from the specification (18 phrases) | Pass |
| Relative Markdown links resolve | Pass |
| Backticked `docs/…` references exist | Pass |
| Each ADR file carries the twelve template fields | Pass |
| Exactly one commit per correction; no attribution text in history | Pass |
| Backlog IDs cited by the specification exist | Pass |

## Command and evidence list

`git log --reverse --format='%h %s' phase-00-research..HEAD`, up to the commit before this record:

| Commit | Subject | Backlog |
|---|---|---|
| `3ce7cd3` | Require the AGENTS.md import in the adapter file (DC-01) | B01-2 |
| `4556c1a` | Make read-only roles tool-restricted in the agent contract (DC-02) | B01-2 |
| `bc4587c` | Reorder the workflow so push approval precedes host CI (DC-03) | B01-2 |
| `b63513b` | Name the enforcement layer behind every control (DC-04) | B01-2 |
| `d06f067` | Make host enforcement plan-dependent with adoption grades (DC-05) | B01-2 |
| `073f390` | Treat local evidence as a claim until CI reproduces it (DC-06) | B01-2 |
| `6390f68` | Make the kit skill the simplifier requirement (DC-07) | B01-2 |
| `154e6d1` | Make the review step provider-neutral (DC-08) | B01-2 |
| `0abaf10` | Correct the pinning model for upstream skills and plugins (DC-09) | B01-2 |
| `efe16dd` | Pin one kit revision and deliver it through two channels (DC-10) | B01-2 |
| `474d65d` | Keep the skill contract in the body and name the validator (DC-11) | B01-2 |
| `fa61982` | Define review independence levels (DC-12) | B01-2 |
| `4140452` | State that the components are responsibilities and list what the MVP builds (DC-13) | B01-2 |
| `45eec48` | State the sandbox's limits and set the permission mode (DC-14) | B01-2 |
| `49a839d` | Re-scope the audit log to code-host and CI history (DC-15) | B01-2 |
| `f5aaa05` | Correct the Python profile toolchain (DC-16) | B01-2 |
| `afd6f04` | Use Context7 in MCP mode only (DC-17) | B01-2 |
| `a78e43f` | Set the stance on third-party method skills (DC-18) | B01-2 |
| `2ec52ab` | Resequence the roadmap: version control first, CI from Phase 02 (DC-19) | B01-2 |
| `167b08e` | Fix documentation inconsistencies found in Phase 00 (DC-20) | B01-2 |
| `5a02780` | Add ADR-008 to ADR-011 and record Phase 00 outcomes on ADR-001 to ADR-007 | B01-3 |
| `4e2d2d0` | Extend the threat model with six threats from the Phase 00 research | B01-4 |
| `13c6db6` | Name the enforcing layer and evidence for every requirement | B01-5 |
| `2cb29cf` | Record the owner's decisions and their consequences in the vision document | B01-1 |

## Re-verification of code-host facts

Backlog item B01-1 required re-checking the single-sourced host facts from Phase 00. A research subagent did so on 2026-11-16 from the hosts' official documentation. Items marked "re-checked directly" I confirmed myself against the cited page; the rest are single-sourced through the subagent.

### GitHub personal account

| Fact | Source |
|---|---|
| GitHub Free gives "unlimited private repositories with a limited feature set". GitHub Pro adds "Protected branches", "Code owners" and "Required pull request reviewers" in private repositories. (Re-checked directly.) | G4 |
| Rulesets are available in private repositories on Pro, Team and Enterprise Cloud, not on Free | G2 |
| "In a private repository, repository owners can only grant write access to collaborators." | G5 |
| A personal-account repository has "a single owner who has full control of the repository", and bypass lists exist only when "the repository belongs to an organization" | G5, G1 |
| "You may maintain no more than one free machine account in addition to your free Personal Account." | G6 |
| "Pull request authors cannot approve their own pull requests." The owner's approval of a pull request authored by the agent identity counts | G7 |

### GitHub, general

| Fact | Source |
|---|---|
| A required status check can name its source: "If the status is set by any other person or integration, merging won't be allowed." | G8 |
| "Each workflow run will use the version of the workflow that is present in the associated commit SHA or Git ref of the event." For `pull_request` that is the merge commit, so a pull request can change the workflow that checks it. This confirms an inference in RESEARCH 8.1 | G11, G12 |
| A reusable workflow can be called at a commit SHA. For a private repository on a personal account, only "Workflows in other repositories that are owned by the same user" may use it, and "Access is allowed only from private repositories." (Re-checked directly.) | G13, G15 |
| Push rulesets that restrict file paths are for Team and Enterprise, in private and internal repositories | G2 |
| "Require workflows to pass before merging" appears only in the Enterprise versions of the rulesets page | G8, G8e |

### Bitbucket Cloud Premium

| Fact | Source |
|---|---|
| Blocking merge checks need Premium; an author's own approval does not count | B1 |
| "Dynamic pipelines is a Premium feature." A workspace-level dynamic pipeline "will run for every single pipeline execution that occurs in that workspace" and is configured by a workspace admin | B2 |
| "`required` custom merge checks are only available on premium plans" | B3 |
| Pipeline configuration sharing is a Premium feature, works only inside one workspace, and pins to a branch or tag: "In the future, we may add support for pinning to specific commits" | B5 |
| Branch permissions are allow-lists: "Only specific people or groups have write access" | B6 |

### Sources

| ID | URL |
|---|---|
| G1 | https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches |
| G2 | https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets |
| G4 | https://docs.github.com/en/get-started/learning-about-github/githubs-plans |
| G5 | https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/repository-access-and-collaboration/permission-levels-for-a-personal-account-repository |
| G6 | https://docs.github.com/en/site-policy/github-terms/github-terms-of-service |
| G7 | https://docs.github.com/en/pull-requests/how-tos/review-pull-requests/approving-a-pull-request-with-required-reviews |
| G8 | https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets |
| G8e | https://docs.github.com/en/enterprise-cloud@latest/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets |
| G11 | https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows |
| G12 | https://docs.github.com/en/actions/concepts/workflows-and-actions/workflows |
| G13 | https://docs.github.com/en/actions/how-tos/reuse-automations/reuse-workflows |
| G15 | https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-github-actions-settings-for-a-repository |
| B1 | https://support.atlassian.com/bitbucket-cloud/docs/suggest-or-require-checks-before-a-merge/ |
| B2 | https://support.atlassian.com/bitbucket-cloud/docs/dynamic-pipelines/ |
| B3 | https://support.atlassian.com/bitbucket-cloud/docs/set-up-and-use-custom-merge-checks/ |
| B5 | https://support.atlassian.com/bitbucket-cloud/docs/share-pipelines-configurations/ |
| B6 | https://support.atlassian.com/bitbucket-cloud/docs/use-branch-permissions/ |

## Unknowns

Numbers continue from `docs/phase-00/RESEARCH.md`, section 11.2.

| # | Status after Phase 01 |
|---|---|
| U1 | **Answered as far as the documentation allows.** The required-workflows rule is documented for Enterprise only, so it is treated as unavailable on GitHub Team. No page states this outright |
| U12 | **Answered.** The owner's account is on GitHub Free, where a private repository has no branch protection, rulesets or code owners |
| U10 | **Narrowed, not resolved.** GitHub can pin a reusable workflow to a commit SHA, but a private personal repository shares only with the same owner's private repositories. Bitbucket shares only inside one workspace and only by branch or tag. The owner deferred the decision to Phase 10 |
| U13 (new) | Which branch's `bitbucket-pipelines.yml` a pull-request pipeline runs. Phase 00 inferred the source branch; no official sentence was found. Resolve in Phase 10 |
| U3 to U9, U11 | Unchanged |

## Rollback / revert

Each correction is one commit, so a single correction is undone with `git revert <commit>`. Deleting the branch `phase-01-requirements` discards the whole phase and leaves Phase 00 intact.

## Review roles and risk class

- **Risk class:** Low by `docs/05` (documentation), although the documents define the security model.
- **Review:** fresh-context reviewers, instructed to work read-only. They are not tool-restricted; that restriction is itself a Phase 04 item (DC-02).
- **Proof of review:** the owner's decision at the exit gate. An AI review is not that proof (`docs/08`).

<!-- REVIEW -->

## Exit criteria

Roadmap: "Human-approved vision, acceptance criteria and ADRs".

| Item | State |
|---|---|
| B01-0 Baseline commit | Done |
| B01-1 Owner answers in `docs/01`; U1 and U12 answered | Done. Native Windows was put to the owner again and remains open |
| B01-2 Corrections applied, one commit each | Done for `README.md` and `docs/**` |
| B01-3 ADRs | Done; four new ADRs are `proposed` |
| B01-4 Threat model | Done |
| B01-5 Requirements | Done |
| Human approval | **Pending** |

## Human decision before next phase

1. Approve or reject the vision with the recorded owner decisions (`docs/01`), the acceptance criteria (`docs/15`), and ADR-008 to ADR-011.
2. Phase 02 creates the license, lint, a first `verify` entry point and CI. It also needs things only the owner can do or authorise: creating the remote repository, the first push, and the agent's machine account.
3. Still open: native Windows; where the kit lives so that other teams' repositories can use its CI gates (Phase 10).
