# 10 — Small-phase implementation roadmap

**Rule:** Work on one phase at a time, each behind an explicit entry/exit gate. No calendar promises. Implement only the scope of the approved phase. A phase should be one reviewable PR wherever practical.

The git repository and a baseline commit exist before Phase 01, so every later claim can be bound to a commit SHA. The item-level backlog for each phase is `docs/phase-00/BACKLOG.md`.

| Phase | Scope (small deliverable) | Demonstration / exit evidence |
|---|---|---|
| **00** | Research, licenses, tools and existing solutions | Source/compatibility matrix, security decisions, no code changes |
| **01** | Product requirements, boundaries and threat model | Human-approved vision, acceptance criteria and ADRs |
| **02** | Repo foundation: license, docs lint, first `verify` entry point, CI on the kit's own repository, branch protection where its plan provides it, agent identity first, strict agent settings | Lintable docs, a CI run bound to a SHA, a direct push to the default branch rejected or the advisory grade declared |
| **03** | Portable skills schema + validation | Two valid skills and invalid fixtures rejected |
| **04** | Claude adapter and permissions | Roles load, deny-case fixtures pass in isolated repo |
| **05** | Context7 research skill | Versioned source ledger and offline fallback demonstrated |
| **06** | Plan/design/ADR workflow | One sample task blocked until design approval |
| **07** | Python profile and local deterministic gates | Intentional formatting/type/test failures block |
| **08** | Code Simplifier + parity gate | Behavior-preserving diff and retest evidence |
| **09** | Fresh-context independent review + finding ledger | Reviewer disagreement resolved or escalated; no self approval |
| **10** | Consumer-side CI host enforcement + security/supply-chain policy | Bypass simulations and secret-access tests, each against an expectation written down first |
| **11** | Consumer bootstrap + version pin + rollback | Disposable repo installs/removes kit safely |
| **12** | Historical V2 pilot + second reference task | Measured adoption, issues, evaluation, release proposal (now 0.2.0, `docs/hardening/RELEASE-PROPOSAL.md`) |

## Per-phase delivery template

- ID and hypothesis; user story and measurable outcome.
- Scope / explicit non-scope / changed files.
- Dependencies and approvals.
- Architectural alternatives (if needed) and contract changes.
- Tests written before or with implementation.
- Required machine checks and review domains.
- Failure/rollback behavior.
- Reproducible evidence, final SHA and human decision.

## MVP release gate

All 00–11 phases completed and independently verified; 12 provides beta pilot validation. Release may be called **beta** before second-project proof; do not advertise production-ready universal portability on a single pilot.

## Next release backlog (not MVP)

Go/Ruby/TypeScript profiles, distributed task scheduling, Jira/Confluence adapters, review trend dashboards, multi-repo dependency awareness, policy server, tamper-resistant audit log, signed provenance/SLSA-style evidence, remote secure execution, measured autonomous PR throughput. Each needs a separate ADR and risk review.
