# Phase 14 — A light lane for small code changes

- **Status:** approved 2026-11-23 (both decisions below). Work happens on the branch `light-path` and reaches `main` only through a pull request the owner merges.
- **Requested by:** the owner, 2026-11-23: "apply this support if small change can have another light flow".
- **Note on the pilot:** the pilot is pinned at `v0.3.0-rc1`. This is a feature: it lands on `main` only, through a pull request the owner merges, and a pinned consumer is unaffected. ADR-017 revisits G9 before the pilot's data exists; the pilot should confirm or change its two limits.

## Owner decisions

Normally written by the owner in an editor. Here the owner told the agent to record them, and each entry says so.

| Decision | Token | By | At | Evidence |
|---|---|---|---|---|
| Design approval of ADR-017 and this phase | `design_approved` | owner (recorded by the agent from the owner's chat answer: "Approve, you record it") | 2026-11-23 | ADR-017 and this file at commit `3ec889a` |
| Risk acceptance: a medium review finding can merge unfixed on a light task | `risk_accepted` | owner (recorded by the agent from the same answer, given to "Do you approve this design and accept the risk") | 2026-11-23 | The risk as ADR-017 §1 and §2 state it: unfixed medium findings, and splitting a change to fit the limits |

## Scope (one small deliverable)

The light lane of ADR-017: the `- Lane: light` line, its two limits in `profiles/risk-floor.toml`, the CI rule, its tests and the documentation.

## Explicit non-scope

Any change to design approval, the gates, the risk floor's classes, R1/R2 levels, High tasks, the design-gate hook, or a release tag. Per-repository limits.

## File/module ownership

- `scripts/ci_checks.py` (the lane check and the review rule in `task_problems`; a count in `task_metrics`)
- `profiles/risk-floor.toml` (`[light]`)
- `tests/test_team_flow.py`
- `docs/05-workflow.md`, `docs/08-quality-gates.md`, `docs/18-pilot-quickstart.md`, `docs/RELEASE-GATE.md` (G9), `templates/consumer/tasks-README.md`, `skills/task-flow/SKILL.md`, `CHANGELOG.md`, this file, ADR-017

## Contracts changed

`TASK.md` gains an optional line, `- Lane: light`. `profiles/risk-floor.toml` gains a `[light]` table. Evidence and ledger schemas are unchanged. A task without the line is checked exactly as before.

## Tests (unit/integration/failure/security/performance)

ADR-017 §4, plus the whole existing suite, which must pass unchanged.

## Exit

All tests pass; `verify.py` passes; an independent review of the branch approves or the owner decides after round 3; the owner merges the pull request.
