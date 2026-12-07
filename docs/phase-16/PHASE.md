# Phase 16 — Review cost and model

- **Status:** approved 2026-12-08 (both decisions below). Work happens on the branch `review-cost` and reaches `main` only through a pull request the owner merges.
- **Requested by:** the owner, 2026-12-08, after team feedback that the flow uses many tokens and much quota: "Measure, then cheaper reviewer".
- **Note on the pilot:** the pilot is pinned at `v0.3.0-rc1`. This lands on `main` through a pull request the owner merges; a pinned consumer sees it only after an upgrade.

## Owner decisions

| Decision | Token | By | At | Evidence |
|---|---|---|---|---|
| Design approval of ADR-018 and this phase | `design_approved` | owner (recorded by the agent from the owner's chat answer: "Approve, you record it") | 2026-12-08 | ADR-018 and this file at commit `b9feea5` |
| Risk acceptance: medium tasks are reviewed by a cheaper model that may find less | `risk_accepted` | owner (recorded by the agent from the same answer, given to "Do you approve this design and accept the risk") | 2026-12-08 | The risk as ADR-018 §2 states it |

## Scope (one small deliverable)

ADR-018: the ledger's optional `usage`, the cost and token totals in `--task-metrics`, `profiles/review.toml` and the model choice in `run_r2`, their tests and the documentation.

## Explicit non-scope

Measuring the author's own session; changing R1, the brief, the reviewer's isolation, the round limit or any CI check; reviewing only the delta in later rounds; skipping the simplify step; a release tag.

## File/module ownership

- `scripts/review.py`, `scripts/ci_checks.py` (`task_metrics`)
- `schemas/findings.schema.json`
- `profiles/review.toml` (new)
- `tests/test_review.py`, `tests/test_ci_checks.py`
- `docs/08-quality-gates.md`, `docs/16-team-runbook.md`, `docs/17-adoption-levels-and-pilot.md`, `CHANGELOG.md`, this file, ADR-018

## Contracts changed

The ledger gains an optional `usage` object. `--task-metrics` rows gain three fields. The reviewer's command gains `--model` (and `--effort` when set). Older ledgers stay valid.

## Tests

ADR-018 §4, plus the whole existing suite, which must pass unchanged.

## Exit

All tests pass; `verify.py` passes; an independent review of the branch approves or the owner decides after round 3; the owner merges the pull request.
