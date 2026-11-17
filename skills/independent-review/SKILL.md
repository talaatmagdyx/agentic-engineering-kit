---
name: independent-review
description: Conduct a fresh-context, read-only review of one immutable diff against approved requirements, test evidence, correctness, security and reliability. Use when a change is ready for review, and again on every new commit.
license: Apache-2.0
---

# Independent review

## When to invoke

- A change has passed its local gates and the simplifier, and is ready for review.
- A new commit lands on a change under review: the earlier review does not carry over.

## Inputs

- The task, the approved design, and the explicit base and head SHAs.
- The diff and the test evidence, as files produced by the gate step.
- The review level (R1, R2 or R3) set by the risk class (`docs/08`).

## Preconditions

- A fresh context: the reviewer did not write the change, and the brief contains no author free text at R2 and above.
- Reading tools only (`docs/04`).

## Steps

1. Read the task, the design, the diff and the test evidence.
2. Review correctness, edge cases, security, concurrency, reliability, performance and project rules.
3. Emit numbered findings with severity, reproducible rationale and exact locations. Avoid speculative duplicates.
4. Do not edit the change, and do not accept your own review.
5. On a new commit, re-evaluate open findings in a new context.
6. When rounds do not converge, escalate to a human as the project's review rule says (`docs/08` sets three rounds by default).

## Expected artifacts

- Findings in the `docs/08` finding format, with `reviewed_sha`, returned for the caller to write to `FINDINGS.json`.
- A Markdown summary with the verdict and coverage gaps.

## Failure modes

- No finding is ever proof that a human reviewed the change; the human approval is (`docs/08`).
- A blocker closed without objective proof or a recorded risk acceptance: refuse to mark it resolved.
- The reviewer is given the author's justification as evidence: treat it as a claim and verify it.

## Permissions

Reading tools only: `Read`, `Grep`, `Glob`. No edits, no shell, no network. At R2 the run is `scripts/verify.py --review-r2`, which turns off `CLAUDE.md`, skills, plugins, hooks, MCP servers and settings files (`docs/08`); the caller writes the ledger.
