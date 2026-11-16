# 15 — Requirements, acceptance criteria and explicit exclusions

## Functional requirements

| ID | Requirement | MVP acceptance |
|---|---|---|
| FR-01 | Bootstrap pinned kit | Manifest and provenance generated; no runtime dependency |
| FR-02 | Agent Skills portability | Two skills pass reference validation |
| FR-03 | Version-specific documentation | SDK query records version and source or explicit fallback |
| FR-04 | Design approval gate | Unapproved task cannot proceed to write implementation |
| FR-05 | Small-phase execution | One phase produces reproducible evidence and stop point |
| FR-06 | Code Simplifier workflow | Changed code simplified without acceptance test regression |
| FR-07 | Independent review | Reviewer fresh context; findings structured and linked to SHA |
| FR-08 | Deterministic verification | Invalid fixture fails local and CI checks |
| FR-09 | SCM provider isolation | GitHub/Bitbucket adapter limitations explicit; write gated |
| FR-10 | Auditability | Evidence, approval and findings survive context reset |
| FR-11 | Profile extension | Python profile extendable without editing portable core |
| FR-12 | Rollback | Consumer can return to previous pinned revision |

## Non-functional requirements

| ID | Requirement | Acceptance approach |
|---|---|---|
| NFR-01 | Security | Threat model and attempted bypass tests |
| NFR-02 | Reproducibility | Locked tools and evidence bound to commit SHA |
| NFR-03 | Reliability | Resume task from disk with no hidden required context |
| NFR-04 | Maintainability | No cyclic boundaries; isolated adapters; module-level tests |
| NFR-05 | Portability | A second client/repo exercise before stable claim |
| NFR-06 | Privacy | No source/secret leakage to external providers by default |
| NFR-07 | Performance | Gate runtime budget measured and published, no invented SLO |
| NFR-08 | Human control | Privileged actions require externally enforced approval |

## Explicit scope exclusions

No autonomous production deploy, secret management SaaS, model training, custom agent runtime, multi-tenant orchestration service, framework-for-framework refactor, or changes to Historical V2 business logic inside AEK.

## Release acceptance

Feature/Non-functional requirements either demonstrated with evidence or marked out-of-scope. Unverified claims and incomplete permissions force beta status. No attempt to label a text-only prompt as a binding permission control.
