# 05 — Agentic software development lifecycle (ASDLC)

## Task state machine

`draft → researched → design_proposed → design_approved → tests_defined → implementing → locally_verified → simplified → independently_reviewed → ci_verified → awaiting_approval → draft_pr → merged → released`.

Alternate paths: `blocked`, `changes_requested`, `escalated`, `cancelled`. Only humans/approved external policies can authorize `design_approved`, `risk_accepted`, `push_approved`, `release_approved`. An agent's statement is not an approval token.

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
12. **CI gate**: independent host runner on immutable commit SHA; branch protection required; no agent-editable bypass flags.
13. **Approval and PR**: explicit human push and PR authorization; Draft PR first; no agent auto-merge by default.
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

Low: docs or narrow internal refactor; Medium: new feature and API behavior; High: auth, tenancy, database schema, money, data loss, external publication, production infrastructure; Critical: destructive or cross-tenant operations. High/Critical require named architecture/security/reliability signoff and explicit rollback. Risk level never reduced automatically by agents.

## Definition of done

All acceptance tests demonstrated; current design and contracts recorded; no open blocker; required review completed; gate results bound to final SHA; user docs and runbook updated; no unauthorized edits; human approval satisfied.
