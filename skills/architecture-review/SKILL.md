---
name: architecture-review
description: Independently assess an approved design or code diff against architecture boundaries, invariants, simplicity, and operational failure modes. Use for a design review before approval, or for an architecture pass over a diff before merge.
license: Apache-2.0
---

# Architecture review

## When to invoke

- A design or ADR is proposed and needs review before the owner approves it.
- A diff changes module boundaries, contracts, transactions, concurrency or failure handling.

Do not invoke it for style-only changes or for a correctness-only bug review; use `independent-review` for those.

## Inputs

- The approved requirements and ADRs for the task.
- The base and head commit SHAs, and the diff between them.
- The source at the base SHA.

## Preconditions

- The review runs in a fresh context with reading tools only (`docs/04`).
- The base and head SHAs are fixed; a new commit needs a new review.

## Steps

1. Read the requirements, the ADRs and the diff. Do not edit anything.
2. Check dependency direction, pattern suitability (`docs/06`), state machines, transaction boundaries, idempotency, concurrency, multitenancy, cancellation, observability, performance assumptions, migration and rollback, and unnecessary abstractions.
3. For each demonstrable defect, record a finding with severity, exact location, failure case, evidence, an alternative and a test that would show it.
4. Record missing facts as unknown rather than guessing.

## Expected artifacts

- Findings in the `docs/08` finding format, returned as output for the caller to write to the ledger.
- A list of explicit non-findings and coverage gaps.

## Failure modes

- A styling-only blocker without policy support: drop it.
- A finding without a reproducible failure case: mark it as a question, not a defect.
- Context from the author's session leaking into the brief: the review is then not independent; say so.

## Permissions

Reading tools only: `Read`, `Grep`, `Glob`. No edits, no shell, no network. The skill pre-approves nothing and restricts nothing by itself; the role running it does (`docs/04`).
