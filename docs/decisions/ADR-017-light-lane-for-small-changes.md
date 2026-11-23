# ADR-017: A light lane for small code changes

- **Status:** accepted 2026-11-23 by the owner (`docs/phase-14/PHASE.md`, owner decisions).
- **Date / owner / approver:** 2026-11-23 / project owner / project owner.
- **Context and hard constraints:**
  - G9 (`docs/RELEASE-GATE.md`) decided "no skip": no change to code skips design approval, and a small change may have a short design. It also said to revisit with data on time to merge for small tasks.
  - The data so far, from 11 tasks in the consumer test repository: 3 needed three review rounds and 1 needed two. In GIT-1 (one line) round 1 requested changes with two medium and two low findings and no high one; the fixes changed evidence files, not the line.
  - Today CI blocks a task whose latest review round does not approve (`scripts/ci_checks.py`, `task_problems`), whatever the severity of its findings.
  - No existing check may be weakened for a change that is not small, and policy files, gate definitions, CI configuration and schemas stay High on the full path.
  - The pilot is pinned at `v0.3.0-rc1`; a consumer pins a full SHA, so this changes nothing for a pinned consumer.

## 1. What the light lane changes

- **Decision:** a task may declare `- Lane: light` in `TASK.md`. For such a task CI blocks on the review only when the latest round has an open finding of severity `high` or `blocker` (or when there is no ledger at all). A round that requests changes with only `low` and `medium` findings passes; CI prints each open finding as a `NOTE`, and the ledger keeps them.
- **Unchanged for a light task:** a human records `design_approved` before code changes (the design may be a few lines, as today); tests first; every gate; the risk class and its floor (code stays `medium`, so the review is still R2, a separate process); the ledger must be schema-valid, bound to the reviewed commit and not stale; the merge approval.
- **Why:** the cost seen was the review loop on findings that did not concern the change's correctness, not the approval or the gates. Removing the loop for low and medium findings keeps every automated check and every human decision.
- **Consequences:** a medium finding on a light task can merge unfixed. It is visible in the ledger, in CI's output and in `--task-metrics`.

## 2. What counts as small

- **Decision:** CI accepts `- Lane: light` only when the pull request, against its base:
  1. has a risk floor of `medium` or lower (no policy file, gate definition, CI configuration or schema), and a declared class no higher than `medium`;
  2. changes at most **25 lines** (added plus deleted) in at most **3 files**, counting neither tests (`tests/**`, `test_*.py`, `*_test.py`, `*_test.go`), nor documentation (the floor's `low` paths), nor the task's own folder.
  Otherwise CI fails with the reason and "remove `- Lane: light`". The two numbers live in `profiles/risk-floor.toml` (`[light]`, `max_lines`, `max_files`), which is kit-owned.
- **Why:** both conditions are computed from the diff, so neither the agent nor the author decides whether a change is small. Tests are not counted so that the lane never discourages a test.
- **Consequences:** a change can be split to fit. Each part still needs its own design approval, gates, review and merge approval, and `--task-metrics` reports how many tasks used the lane.
- **Not decided here:** per-repository thresholds or extra High paths (a consumer cannot yet add its own floor rules).

## 3. What stays out

- A lane with no design approval, or with approval given at merge time. It would let an agent write code before a human agrees to it, which is the kit's first rule (`docs/05`).
- R1 (a same-session subagent) for code. R2 costs minutes and no human time.
- Any change to High tasks. TEAM-1 (three rounds, a policy file, a high finding) would not have been lighter, by design.

## 4. Tests

In `tests/test_ci_checks.py`, each with a throwaway repository:

1. A light task under both limits whose latest round requests changes with medium and low findings: passes, and the output names the open findings.
2. The same with one high finding: fails.
3. A light task with no ledger: fails.
4. A light task over `max_lines`, and one over `max_files`: each fails with the reason.
5. A light task touching a High path: fails.
6. Tests, documentation and the task folder are not counted toward the limits.
7. A task without the line behaves exactly as today (the existing tests, unchanged).
8. A stale or unbound ledger still fails on a light task.

## 5. Rollback

Revert the pull request. A consumer that pinned a revision with the lane and declared it on open tasks removes the line from those tasks.
