---
name: architecture-review
description: Independently assess an approved design or code diff against architecture boundaries, invariants, simplicity, and operational failure modes.
---

# Architecture review

## Preconditions

Read approved requirements, ADRs, source at base SHA, and the scoped diff. Stay read-only.

## Evaluate

Dependency direction, appropriate design patterns, state machines, transaction boundaries, idempotency, concurrency, multitenancy, cancellation, observability, performance assumptions, upgrade/migration/rollback, maintainability and unnecessary abstractions.

## Output

A finding for each demonstrable defect with severity, exact source location, failure case, evidence, alternative and test. Avoid styling-only blockers without policy support. Flag missing facts as unknown; do not rewrite implementation.
