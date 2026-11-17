# Phase 01 — Requirements, boundaries and threat model

- **Status:** work complete; awaiting the owner's decision at the exit gate. Phase 02 has not been started.
- **Branch:** `phase-01-requirements`, stacked on `phase-00-research`. Nothing was pushed or merged; no remote exists.
- **Dates:** 2026-11-16 to 2026-11-17.
- **Review:** independent review rounds continue until both reviewers approve the same commit, at the owner's instruction (see Independent review).

## Entry gate and dependencies

- The owner decided all 20 design corrections and then approved starting Phase 01 on 2026-11-16.
- Inputs: `docs/phase-00/RESEARCH.md`, `DESIGN_CORRECTIONS.md` and `BACKLOG.md`.
- Baseline commit `d2ee533` on `main` (backlog item B01-0).

## Scope (one small deliverable)

Specification documents only: `README.md` and `docs/**`. Backlog items B01-1 to B01-5.

## Explicit non-scope

- No change to `CLAUDE.md`, `AGENTS.md`, `.claude/agents/`, `skills/`, `templates/` or `examples/`. The parts of DC-01, DC-02, DC-07, DC-11, DC-12 and DC-17 that touch those files happen in later phases (B02-2, B03-4, B04-2, B05-1, B08-1, B09-3).
- No code, CI, repository settings, remote, push or merge.
- Context7 was not used: no third-party integration was written. Code Simplifier was not run: no code was written.

## File/module ownership

One writer on one branch.

- **Changed:** `README.md`; `docs/01` to `docs/10`, `docs/12` to `docs/15`; the status lines, the Phase 02 preamble and thirteen rows of `docs/phase-00/BACKLOG.md` (B01-0, B01-1, B02-5, B02-6, B02-8, B04-5, B09-4, B10-2, B10-3, B10-5, B11-2, B12-2, and the new B02-9); the status line of `docs/phase-00/DESIGN_CORRECTIONS.md`.
- **Added:** four files in `docs/decisions/`; this record.
- **Untouched:** `docs/11`, and everything listed under non-scope.

## Contracts changed

All are specification; none is implemented.

| Contract | Change | Where |
|---|---|---|
| Task state machine | `awaiting_push_approval` and `awaiting_merge_approval` replace `awaiting_approval`; `draft_pr` now precedes `ci_verified`; approval `merge_approved` added | `docs/05` |
| Consumer manifest | Reduced to `aek_revision`, `profile`, `adoption_grade` | `docs/09` |
| Evidence fields | `adoption_grade`, `profile` and `tool` added; this list is the single source | `docs/08` |
| Adoption grade | A human attestation in `aek.yaml`; CI reads it and the kit revision from the base branch; `verify` fails when it is undeclared | `docs/09` |
| Risk classes | CI configuration, policy files and gate definitions are High risk. On an advisory repository High and Critical tasks need a per-task `risk_accepted` record and R3 review | `docs/05`, `docs/07`, `docs/09` |
| Human approval | Counts only for the commit it was given on; only approvals from code owners or default reviewers count on an enforced-grade repository | `docs/08`, `docs/09` |
| Review levels | R1, R2 and R3 selected by risk class; R2 runs with no project or user settings, hooks, MCP servers, environment or plugins; an interim R3 for the kit's own repository until Phase 09 | `docs/08`, ADR-011 |
| Findings ledger | `reviewed_sha` added | `docs/08` |
| Lock manifest | `pin_type`, `min_host_version`, hooks/MCP/mods flags added | `docs/03`, `docs/12` |
| Requirements tables | "Enforcing layer" and "Evidence" columns added | `docs/15` |

## Tests

Documents have no executable tests yet; Markdown lint arrives in Phase 02. A throwaway script ran six mechanical checks instead. It is not part of the repository, so **these results cannot be reproduced from the repository**; they are a statement of what was run. It is re-run after every fix commit and on each commit sent for review, and has passed each time; its last output was `files checked: 21  ADRs: 4  backlog items: 60` and `PASS`.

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
| `bc5c1ac` | Add the Phase 01 record | — |
| `7caa047` | Apply the findings of the Phase 01 independent review | Review |
| `77cbdf0` | Add four upstream candidates to the inventory as pilot candidates | Owner request |
| `b1fb336` | Record the Phase 01 review outcome, owner decisions and new upstream pins | — |
| `0edd9bb` | Apply the findings of the second Phase 01 review round | Review |
| `704d450` | Record the second Phase 01 review round | — |
| `1a85cba` | Apply the findings of the third Phase 01 review round | Review |
| `fbb8419` | Record the third Phase 01 review round and fix a placeholder path | — |
| `a3c92df` | Apply the findings of the fourth Phase 01 review round | Review |
| `6ca262a` | Record the fourth Phase 01 review round | — |
| `2fd08d6` | Apply the findings of the fifth Phase 01 review round | Review |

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
| G1 | <https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches> |
| G2 | <https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets> |
| G4 | <https://docs.github.com/en/get-started/learning-about-github/githubs-plans> |
| G5 | <https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/repository-access-and-collaboration/permission-levels-for-a-personal-account-repository> |
| G6 | <https://docs.github.com/en/site-policy/github-terms/github-terms-of-service> |
| G7 | <https://docs.github.com/en/pull-requests/how-tos/review-pull-requests/approving-a-pull-request-with-required-reviews> |
| G8 | <https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets> |
| G8e | <https://docs.github.com/en/enterprise-cloud@latest/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets> |
| G11 | <https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows> |
| G12 | <https://docs.github.com/en/actions/concepts/workflows-and-actions/workflows> |
| G13 | <https://docs.github.com/en/actions/how-tos/reuse-automations/reuse-workflows> |
| G15 | <https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-github-actions-settings-for-a-repository> |
| B1 | <https://support.atlassian.com/bitbucket-cloud/docs/suggest-or-require-checks-before-a-merge/> |
| B2 | <https://support.atlassian.com/bitbucket-cloud/docs/dynamic-pipelines/> |
| B3 | <https://support.atlassian.com/bitbucket-cloud/docs/set-up-and-use-custom-merge-checks/> |
| B5 | <https://support.atlassian.com/bitbucket-cloud/docs/share-pipelines-configurations/> |
| B6 | <https://support.atlassian.com/bitbucket-cloud/docs/use-branch-permissions/> |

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

Each correction is one commit, which makes it reviewable on its own. Reverting one is not always clean, because later commits edit the same lines; undoing a single correction may need a manual edit. Deleting the branch `phase-01-requirements` discards the whole phase and leaves Phase 00 intact.

## Review roles and risk class

- **Risk class:** Low by `docs/05` (documentation), although the documents define the security model.
- **Review:** fresh-context reviewers, instructed to work read-only. They are not tool-restricted; that restriction is itself a Phase 04 item (DC-02).
- **Proof of review:** the owner's decision at the exit gate. An AI review is not that proof (`docs/08`).

## Owner decisions during Phase 01

| Date | Question | Answer |
|---|---|---|
| 2026-11-16 | Start Phase 01? | "Yes commit and start" |
| 2026-11-16 | GitHub plan of the personal account | GitHub Free |
| 2026-11-16 | Native Windows, asked a second time | Still decide later |
| 2026-11-16 | When to decide how other teams' repositories get the kit's CI gates | In Phase 10 |
| 2026-11-17 | "Karpathy skills, Ponytail, Matt pocock skill, EVC. Add also" | "EVC" means ECC, Everything Claude Code |
| 2026-11-17 | Role of those four upstreams | Inventory and pilot; none installed, none a dependency |
| 2026-11-17 | Which Ponytail version to approve | 4.7.0 only |
| 2026-11-17 | Run a second review round, or approve as is? | "Inspentend reivewr should review until both agree with change": independent reviewers keep reviewing until both agree. This replaces the three-round limit in `docs/05` for this phase |

**Correction to my own question.** When I asked about Ponytail I said version 4.7.0 has three hooks. It has two; the third, a subagent hook, arrived in 5.x. The approval stands for 4.7.0 as installed.

## Additional upstream candidates

Added at the owner's request. Metadata recorded with `gh api` on 2026-11-17; file contents were read through the GitHub API at the pinned commits and, for Ponytail 4.7.0, from the owner's installed copy. Nothing was installed or executed.

| Upstream | License | Latest release | Pin | What it ships and runs |
|---|---|---|---|---|
| `multica-ai/andrej-karpathy-skills`, formerly under `forrestchang` | MIT declared in `plugin.json`, the skill and the README. No license file, so GitHub detects none | None | `2c606141936f1eeef17fa3043a72095b4765b9c2` | One skill, `karpathy-guidelines`, and a 2.4 KB `CLAUDE.md` with four principles. No hooks, scripts or MCP servers. Its README also offers appending a file fetched from the default branch, which is unpinned |
| `mattpocock/skills` | MIT | v1.3.2, 2026-10-29 | `5863806dd4e15c63174bee4e7515a4256792ecfa` | 39 skill files; the plugin enables 27. No hooks, MCP servers or agents. `implement` says "Commit your work to the current branch." `setup-matt-pocock-skills` writes to `AGENTS.md`, `CLAUDE.md` and a glossary. The README says "A plugin updates itself". The official marketplace pins it at `49dd158…` |
| `DietrichGebert/ponytail` | MIT | v5.3.3, 2026-10-29 | Approved: `6da37bfa7d0282522c7785759f4d2f1544015354` (version 4.7.0). Latest, not approved: `96608e078b2d5ea607c5c3b8b5a54d1c1fba6846` | 4.7.0: two hooks, `SessionStart` and `UserPromptSubmit`; no mod; no network calls in the hook scripts. 5.3.3: adds a `SubagentStart` hook and a mod, `hooks/band/register.tsx`, that wraps `tool.call` for Bash, Edit and Write and can post a metrics row to a configured webhook. I read only parts of the mod |
| `affaan-m/ECC` | MIT | v2.2.3, 2026-10-01 | `d2ef2680594f9a17526a6e1a2e18b3d242c5d17b` | As in RESEARCH 7.7. Its skills include `tdd-workflow`, `python-testing`, `verification-loop` and `security-review` |

## Independent review

Each round uses two new fresh-context reviewers on one commit. A reviewer approves when it finds no defect of medium severity or higher; low-severity notes do not block. The loop ends when both approve the same commit, and nothing is edited after that.

| Round | Commit | Fidelity and architecture | Security |
|---|---|---|---|
| 1 | `bc5c1ac` | request changes | request changes |
| 2 | `b1fb336` | request changes | request changes |
| 3 | `704d450` | request changes | request changes |
| 4 | `fbb8419` | request changes | request changes |
| 5 | `6ca262a` | request changes | **approve** |

### Round 1

Two fresh-context reviewers examined commit `bc5c1ac`: one for fidelity and architecture (A), one for security (S). Both were instructed to work read-only and were not tool-restricted. **Both returned "request changes"; neither raised a blocker.**

- **Scope:** confirmed. Only `README.md` and `docs/**` changed.
- **Fidelity:** 16 of the 20 corrections were judged applied; DC-04, DC-10, DC-11 and DC-17 partly.
- **ADRs:** all four carry the twelve template fields, list "do nothing", and match the owner's decisions.

| ID | Severity | Finding | Disposition in commit `7caa047` |
|---|---|---|---|
| S1 | High | The authoritative-layer condition named admin and bypass rights but not approval rights, so a reachable credential could approve the agent's own pull request | Fixed: `docs/05`, `07`, `08`, `09`, ADR-008, ADR-011; fixture added to B10-3 |
| S2 | High | On the unprotected kit repository the machine account can push to the default branch and merge its own pull request; this was nowhere stated | Stated in `docs/01`, `05`, `09`. **The risk itself is open: see the exit gate** |
| S3 | High | The human approval was not bound to the merged commit | Fixed: `docs/08`, `09`, ADR-008; fixture added to B10-3 |
| S4 | High | The adoption grade was self-declared, unchecked, and readable from the pull request | Fixed: `docs/09`, ADR-008, B10-2. It is now called an attestation |
| S5, A1 | Medium | Statements without a layer, in `docs/01`, `02`, `05`, `07`, `08`, `13` and `README.md` | Fixed |
| S6 | Medium | Three threat rows named the wrong layer; five threats were missing | Fixed: `docs/07`, six threats added |
| S7, A8 | Medium | "Proof of independent review" contradicted "not a second pair of eyes" | Fixed: `docs/08` |
| S8 | Medium | Golden task 9 conflicted with the push model; four tasks named no layer; fixtures missing | Fixed: `docs/13`, FR-10, B04-5, B10-3. Not done: a fixture for a false grade declaration |
| S9 | Low | Evidence had no grade field; no risk class for policy changes; roadmap still promised branch protection | Fixed: `docs/05`, `08`, `09`, `10`, `15` |
| A2 | Medium | `docs/12` still pinned by release tag | Fixed |
| A3 | Medium | `docs/09` and the `docs/02` layout still placed skills and roles under `.claude/` | Fixed |
| A4 | Medium | Two different lists of required skill headings | Fixed: `docs/02` defers to `docs/03` |
| A5 | Medium | I had weakened the exit evidence of backlog item B02-8 without an owner decision | Restored. **Put to the owner at the exit gate** |
| A6 | Medium | Owner answers given during Phase 01 were in no record | Fixed: the section above |
| A7 | Low | The read-only rule did not fit the Researcher or the Performance Reviewer | Fixed: `docs/04` |
| A9 | Low | Three claims in this record did not hold: clean reverts, the phases named under non-scope, reproducible tests | Fixed in this record |
| A10 | Low | ADR-008's revisit trigger was already met; ADR-010 cited a phase the backlog does not support | Fixed |
| A11 | Low | Six leftovers, and one rule in ADR-011 that no correction called for | Fixed. Kept: the git submodule fallback, which comes from the original specification |

### Round 2

Two new reviewers examined commit `b1fb336`. Both returned "request changes". Of the round-1 findings, the fidelity reviewer judged A1, S5 and S8 partly resolved and the rest resolved; the security reviewer judged S4, S5, S6 and S8 partly resolved and the rest resolved. Neither found a blocker or a high-severity defect.

| ID | Severity | Finding | Disposition in commit `0edd9bb` |
|---|---|---|---|
| A2-1, S2-5 | Medium | Making CI and policy files High risk, while an advisory repository may not run High-risk tasks, barred most of Phase 02 on the kit's own repository | Fixed: an advisory repository runs High or Critical tasks only with a per-task `risk_accepted` record and R3 review (`docs/05`, `07`, `09`, ADR-008). **Put to the owner at the exit gate** |
| S2-1 | Medium | Two threat rows claimed L3 without its conditions. Branch-limited CI secrets need GitHub Pro or above for private repositories (re-checked directly) | Fixed: `docs/07` |
| S2-2 | Medium | `--setting-sources user` still loads user-level hooks and plugins, so the headless reviewer would run the owner's user-level Ponytail | Fixed: `docs/07`, `docs/08`, ADR-011, B09-4 now plants user-level hooks and plugins. The mechanism is chosen and proven in Phase 09 |
| A2-2, S2-4 | Low | Statements still without a layer, or stated as guarantees | Fixed: `docs/02`, `04`, `07`, `08`, `13`, `README.md` |
| A2-3 | Low | "Contracts changed" in this record was stale | Fixed |
| A2-4, S4 | Low | Nothing built or tested the comparison of a declared grade with the host's settings | Fixed: B10-2 |
| A2-5 | Low | Semgrep was listed as a non-Python tool | Fixed: `docs/06` |
| A2-6, S2-3 | Low | The Ponytail row left out that its hooks steer a settings edit, that its own marketplace tracks 5.x, and that `6da37bf` is 43 commits after the `v4.7.0` tag (all re-checked directly) | Fixed: `docs/03` |
| A2-7 | Low | Nothing said how upgrade and first-adoption pull requests are checked | Fixed: `docs/09`, B11-2 |
| A2-8 | Low | Two stale status lines | Fixed: `README.md`, DESIGN_CORRECTIONS |
| S2-6 | Low | Two relaxations were not called out | Recorded below |
| S2-7 | Low | Four threat rows cited fixtures that did not test them; the mechanism that stops a write collaborator's approval counting was not named | Fixed: `docs/07`, `docs/09`, B04-5, B02-8 |

### Round 3

Two new reviewers examined commit `704d450`. Both returned "request changes", and both named the same medium defect. The security reviewer raised one more medium finding. Neither found a blocker or a high-severity defect.

| ID | Severity | Finding | Disposition in commit `1a85cba` |
|---|---|---|---|
| A3-1, S3-1 | Medium | The round-2 rule needs R3 review and a `risk_accepted` record, which arrive only in Phases 09 and 06, so Phase 02 still could not meet it. The record also sat inside the agent's write scope, and gate definitions were missing from exit item 3 | Fixed: an interim record and interim R3 for the kit's own repository, both labelled L1 (`docs/07`, `docs/08`, ADR-008); exit item 3 rewritten |
| S3-2 | Medium | A fine-grained token cannot be used by a collaborator on another user's repository (GitHub's documented gap, re-checked directly), so "scoped to the one repository" was not achievable as written | Fixed: `docs/07` names the two mechanisms; B02-8 records the choice |
| A3-2, S3-3 | Low | The rule was worded three different ways | Fixed: `docs/05`, `docs/07`, ADR-008 |
| A3-3 | Low | The upgrade checks were ambiguous about which `aek.yaml` they read | Fixed: `docs/09` |
| A3-4 | Low | The rule relaxes the approved DC-05 without saying so | Recorded below and in ADR-008 |
| A3-5, S3-4, S3-5 | Low | Leftovers without a layer, "enforced host" wording, the `CODEOWNERS` coverage behind "only approvals from code owners count", and stale details in BACKLOG, ADR-008 and this record | Fixed: `docs/02`, `04`, `07`, `08`, `09`, ADR-008, BACKLOG, this record |

### Round 4

Two new reviewers examined commit `fbb8419`. Both returned "request changes" and both named the same single medium defect. Neither found a blocker or a high-severity defect.

| ID | Severity | Finding | Disposition in commit `a3c92df` |
|---|---|---|---|
| A4-1, S4-1 | Medium | The interim review ended with the owner approving the pull request, but the agent identity came last in Phase 02, so the owner would author those pull requests and GitHub does not let an author approve | Fixed: B02-8 runs first in Phase 02 (BACKLOG, `docs/10`, `docs/07`) |
| A4-2, S4-5 | Low | The interim reviewer lacks R2's isolation, and ADR-011 did not mention the interim | Fixed: `docs/07`, `docs/08`, ADR-011; listed as a relaxation below |
| A4-3 | Low | Medium-risk work before Phase 09 had no stated review level | Fixed: R1 (`docs/08`) |
| A4-4 | Low | The interim record omitted the risk and mitigating control | Fixed: `docs/07` |
| A4-5, S4-3 | Low | A pushed workflow can raise the automatic token's permissions, so its default is not a control | Fixed: `docs/07` says "no secrets" is the only control |
| S4-2 | Low | Exit item 3 did not restate the limits of the interim form | Fixed: exit item 3 |
| S4-4 | Low | App tokens expire hourly and the private key is the long-lived secret; rotation is L1; both mechanisms can approve, so "unable to approve" means "approval does not count" | Fixed: `docs/05`, `docs/07`, B02-8 |
| A4-6 | Low | Remaining "enforced host" and "enforced repository" wording, and one statement without a layer | Fixed: BACKLOG, `docs/05`, `docs/15` |

### Round 5

Two new reviewers examined commit `6ca262a`. The security reviewer approved, with two low notes. The fidelity reviewer returned "request changes" with two medium findings. Because both must approve the same commit, the security reviewer's approval does not carry over, and round 6 reviews the fixed commit afresh.

| ID | Severity | Finding | Disposition in commit `2fd08d6` |
|---|---|---|---|
| A5-1 | Medium | With B02-8 first, its exit evidence needed branch protection that B02-6 sets up later | Fixed: B02-8 creates the identity; new B02-9 verifies its limits after B02-6; exit item 2 updated |
| A5-2 | Medium | "Medium-risk work before Phase 09 uses R1" relaxed the approved DC-12 without saying so | Fixed: Medium-risk work uses the interim R3 instead, already covered by the DC-12 relaxation below (`docs/08`, ADR-011) |
| A5-3 | Low | This record under-counted the BACKLOG rows changed | Fixed |
| A5-4, A5-5 | Low | Exit item 3 listed fewer record fields than `docs/07`; `docs/01` named only the machine-account option | Fixed |
| S5-1 | Low | "No credential with approval rights" could never hold, since both identity mechanisms can approve | Fixed: "an approval that counts" (`docs/05`, `07`, `09`, ADR-008) |
| S5-2 | Low | The code-owner condition behind "only approvals from code owners count" was not named in the token row | Fixed: `docs/07` |

Changes in Phase 01 that relax earlier drafts or approved text, called out as the reviewers asked:

- **DC-12, approved by the owner, defines R3 as R2 plus a human reviewer and assigns R2 to Medium risk.** Until Phase 09 the kit's own repository uses an interim R3, for High and Medium risk alike, without R2's isolation from user-level hooks and plugins.

- **DC-05, approved by the owner, barred High and Critical tasks on an advisory repository outright.** Phase 01 relaxes this: such a task may run with a per-task `risk_accepted` record and R3 review. Without the relaxation, most of Phase 02 could not run on the kit's own repository. It is exit decision 3.

- ADR-011 no longer contains the rule "If the R2 hardening cannot be proven, Medium-risk work falls back to R3". No approved correction called for it. The same rule now sits in backlog item B09-4 as the outcome if the fixture fails.
- `docs/06` no longer says the profile "never calls a globally installed tool". Non-Python tools are pinned by version and by the `sha256` of their release archive, and `verify` checks both.

The Phase 00 documents keep their approved wording, such as "admin or bypass rights"; this record lists where Phase 01 refined it.

What the round-1 security reviewer said the owner must know before approving:

1. On the kit's repository, only instructions and local best-effort rules stand between the agent and the default branch.
2. The agent runs as the owner's operating-system user, so the owner's admin credential is reachable. GitHub Pro alone would not make the repository enforced.
3. The owner's approval is the director reviewing their own agent, not independent review.
4. Unknowns U8, U9 and U10 are open: the mod control, the dev container and the pinned CI channel are unproven.
5. Native Windows has no sandbox and no decided treatment.
6. The host facts are partly single-sourced.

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
2. **The kit repository's risk.** While it is private on GitHub Free, the agent's machine account can push to the default branch and merge its own pull requests, and backlog item B02-9 cannot show that push being rejected or the identity's approval not counting. Choose one: accept that risk for the kit's own repository; move to GitHub Pro before B02-6, which adds protection the owner can still switch off; or make the repository public or move it to an organisation.
3. **Per-task risk acceptance, which relaxes the approved DC-05.** On the advisory kit repository, Phase 02 tasks that touch CI configuration, policy files or gate definitions (B02-2 to B02-7) are High risk. Each would need your `risk_accepted` entry in the Phase 02 record, giving the risk, scope, expiry and mitigating control, before it starts, and an interim R3 review: a fresh-context reviewer with reading tools only, then your approval of the pull request. The agent identity (B02-8) is created first so that you are never the author of what you approve. All of this is L1 on the kit repository: the agent can write the entry itself and can reach your credential, the interim reviewer loads your user-level hooks and plugins, and your approval is self-review of work you directed. Approve the rule, or keep DC-05 as approved, which bars those tasks there.
4. Phase 02 creates the license, lint, a first `verify` entry point and CI. It also needs things only the owner can do or authorise: creating the remote repository, the first push, and the agent's machine account.
5. Still open: native Windows; where the kit lives so that other teams' repositories can use its CI gates (Phase 10).
