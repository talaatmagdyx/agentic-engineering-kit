# 15 — Requirements, acceptance criteria and explicit exclusions

Every requirement names the enforcement layer that backs it (`docs/07`: L1 advisory, L2 local best effort, L3 authoritative) and the backlog items that will produce its evidence (`docs/phase-00/BACKLOG.md`). An L3 entry holds only on a repository at enforced grade (`docs/09`); on an advisory repository the same control is a warning.

## Functional requirements

| ID | Requirement | MVP acceptance | Enforcing layer | Evidence |
|---|---|---|---|---|
| FR-01 | Bootstrap pinned kit | One kit revision pinned by commit SHA and delivered through both channels; no runtime dependency | L3 for the CI channel; L2 for the plugin channel | B11-1, B11-3 |
| FR-02 | Agent Skills portability | Two skills pass `skills-ref` and the kit lint; invalid fixtures are rejected | L3 once the lint runs in CI | B03-2, B03-3, B03-4 |
| FR-03 | Version-specific documentation | SDK query records version and source or explicit fallback | L1: a skill instruction, checked by review | B05-2, B05-3 |
| FR-04 | Design approval gate | Unapproved task cannot proceed to write implementation | L2 for a local hook; L3 when the design pull request must merge first | B06-1, B06-3 |
| FR-05 | Small-phase execution | One phase produces reproducible evidence and stop point | L1 for the stop; L3 for evidence reproduced by CI | B02-4 and each phase record |
| FR-06 | Code Simplifier workflow | Changed non-test code simplified without acceptance test regression | L3: the deterministic step re-runs the tests in CI | B08-1, B08-2, B08-3 |
| FR-07 | Independent review | Reviewer has a fresh context and no write tools; findings are structured and bound to a reviewed SHA; a human approval is the proof | L2 for the tool restriction; L3 for the approval and the ledger check | B04-2, B09-3, B09-5 |
| FR-08 | Deterministic verification | Invalid fixture fails local and CI checks | L3: CI is the only source of `pass` | B07-3, B10-1 |
| FR-09 | SCM provider isolation | GitHub and Bitbucket limits explicit; write gated; the review step is provider-neutral; pushes use the agent identity | L3: branch protection and approval rules on the host | B02-8, B10-3, B10-5 |
| FR-10 | Auditability | Evidence, approval and findings survive context reset; the host's history is the authoritative record | L2 for local files. The host's own history is not produced by the kit | B06-2, B09-1 |
| FR-11 | Profile extension | Python profile extendable without editing portable core | Not a security control | B07-2 |
| FR-12 | Rollback | Consumer can return to previous pinned revision; a channel mismatch or a drifted copy is detected | L3 when `verify` runs in CI | B11-2 |

## Non-functional requirements

| ID | Requirement | Acceptance approach | Enforcing layer | Evidence |
|---|---|---|---|---|
| NFR-01 | Security | Threat model, with a written expectation for every bypass attempt | Per threat, as listed in `docs/07` | B04-5, B09-4, B10-3, B10-4 |
| NFR-02 | Reproducibility | Tools pinned in the lockfile; evidence bound to a commit SHA and reproduced by CI | L3 | B07-2, B10-1 |
| NFR-03 | Reliability | Resume task from disk with no hidden required context | L1 | B06-2 |
| NFR-04 | Maintainability | No cyclic boundaries; isolated adapters; module-level tests | L3 once import contracts run in CI | B07-2 |
| NFR-05 | Portability | A second client/repo exercise before stable claim | Not a security control | B12-3 |
| NFR-06 | Privacy | No source/secret leakage to external providers by default | L1 for query content; L2 for the endpoint allowlist and sandbox | B05-4, B10-4 |
| NFR-07 | Performance | Gate runtime budget measured and published, no invented SLO | Not a security control | B07-5 |
| NFR-08 | Human control | Privileged actions require an approval enforced outside the agent's write scope | L3 on an enforced-grade repository; a warning on an advisory one | B02-6, B10-3 |

## Explicit scope exclusions

No autonomous production deploy, secret management SaaS, model training, custom agent runtime, multi-tenant orchestration service, framework-for-framework refactor, or changes to Historical V2 business logic inside AEK.

## Release acceptance

Feature/Non-functional requirements either demonstrated with evidence or marked out-of-scope. Unverified claims and incomplete permissions force beta status. A repository at advisory grade is beta by definition. No attempt to label a text-only prompt as a binding permission control.
