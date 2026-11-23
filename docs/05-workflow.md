# 05 — Agentic software development lifecycle (ASDLC)

## Task state machine

`draft → researched → design_proposed → design_approved → tests_defined → implementing → locally_verified → simplified → independently_reviewed → awaiting_push_approval → draft_pr → ci_verified → awaiting_merge_approval → merged → released`.

Alternate paths: `blocked`, `changes_requested`, `escalated`, `cancelled`. Only humans/approved external policies can authorize `design_approved`, `risk_accepted`, `push_approved`, `merge_approved`, `release_approved`. An agent's statement is not an approval token.

A small change may declare `- Lane: light` in `TASK.md` (ADR-017). The states and approvals are the same; only the review rule in CI differs (`docs/08`).

| Approval | Authorises | Given by |
|---|---|---|
| `design_approved` | Start of implementation | Human design owner |
| `risk_accepted` | A security exception | Human security owner |
| `push_approved` | Branch push and Draft PR | The developer directing the agent |
| `merge_approved` | Merge | A human other than the pull request's author |
| `release_approved` | Release | Release owner |

Where each approval is recorded, and which enforcement layer backs it, is defined in `docs/decisions/ADR-012-approval-tokens.md`.

## Push model

The agent pushes feature branches under its own identity: non-admin, whose approval does not count, never the developer's account. The developer approves the agent's pull request. That approval proves a human reviewed the change. It is not a second pair of eyes, because the approver also directed the agent. Until the agent identity exists, the developer pushes.

Server-side protection of the default branch is the control that counts. It is authoritative only while no credential the agent can reach has admin or bypass rights, or an approval that counts on the repository. On a repository without branch protection, nothing on the host stops the agent identity pushing to the default branch or merging its own pull request; `merge_approved` is then L1.

## Exact work protocol

1. **Ticket intake**: define problem, use case, constraints, owning repo, immutable task ID, affected services and risk class.
2. **Evidence-based discovery**: inspect actual source, version and contracts; Context7 for version-sensitive APIs; report verified/inferred/unknown.
3. **Design options**: minimum two options for nontrivial architecture decisions; ADR, sequence/failure diagrams, cost, security, migration and rollback.
4. **Human design gate**: approved design artifact and diff scope signed by authorized reviewer; stop otherwise.
5. **Test plan**: unit/integration/contract/security/concurrency/property/perf as applicable; expected failure cases; test-first for deterministic behavior.
6. **Implement minimal slice**: one agent writes one isolated branch; no unapproved packages/services; small commits; adhere to profile.
7. **Local deterministic verification**: lint, format, type, tests, security and architecture gates; capture exact results.
8. **Code Simplifier**: focus on touched code; do not change behavior, contract, safety or benchmark-critical paths absent proof.
9. **Reverify**: rerun all impacted tests and benchmark if perf path changed; simplifier is not auto-approved.
10. **Independent review**: fresh context with ticket/design/diff/tests; reviewers generate actionable findings with severity, exact location and evidence.
11. **Finding reconciliation**: author fixes or disputes each finding with proof, then fresh reviewer checks; at most three cycles before human decision.
12. **Push approval and Draft PR**: explicit human authorization of the branch push; the agent identity pushes and opens a Draft PR; no agent auto-merge.
13. **CI gate and merge approval**: independent host runner on the pull request's head SHA; branch protection required for enforced grade; no agent-editable bypass flags; a human approves the merge.
14. **Operations**: rollout/rollback, SLO monitoring and post-release verification when separately approved.

## Required task dossier

- `TASK.md`: intent, acceptance criteria, risk, scope boundaries, dependencies.
- `RESEARCH.md`: cited facts, SDK versions, unknowns.
- `DESIGN.md` + ADR(s): options and chosen approach.
- `TEST_PLAN.md`: invariants, fixtures and commands.
- `EVIDENCE.json`: actual local/CI results and environment.
- `FINDINGS.json`: structured reviewer decisions.
- `HANDOFF.md`: resume instructions; no hidden context dependence.

## Risk classes

Low: docs or narrow internal refactor; Medium: new feature and API behavior; High: auth, tenancy, database schema, money, data loss, external publication, production infrastructure, CI configuration, policy files and gate definitions; Critical: destructive or cross-tenant operations. High/Critical require named architecture/security/reliability signoff and explicit rollback. On an advisory repository a High or Critical task runs only with a per-task `risk_accepted` record and R3 review (`docs/07`, security exception process). Agents may not reduce the risk level (L1); the CI floor stops it going lower where CI is a required check on an enforced-grade repository. CI sets a floor from the changed paths (`docs/08`).

## Definition of done

All acceptance tests demonstrated; current design and contracts recorded; no open blocker; required review completed; gate results bound to final SHA; user docs and runbook updated; no unauthorized edits; human approval satisfied.
