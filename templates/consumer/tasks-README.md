# Tasks

One folder per task: `docs/tasks/<ID>/`, where `<ID>` is the ticket key (letters, digits, `.`, `_`, `-`). The folder's presence switches the kit's design gate on for this repository.

## Opening a task

1. Create a branch whose name contains the ID as a whole word: `PROJ-12-add-login` for the task folder `PROJ-12`. The branch names the active task, so engineers on separate branches never collide. Do not commit a `CURRENT` file here in a team repository: it is a fallback for working without branches, and every branch would conflict on it.
2. Create `docs/tasks/<ID>/TASK.md` with the goal, the acceptance criteria and one line `- Risk: low` (or `medium`, `high`, `critical`). A small change may also declare `- Lane: light` (ADR-017): CI accepts it for a change with a risk floor of medium or lower of at most 25 changed lines in at most 3 files; documentation and up to 200 added test lines are not counted, removed test lines are. Its review then blocks only on a blocker or high finding that is not fixed. Lower findings are printed and stay in the ledger. Design approval, tests, gates and the R2 review are unchanged.
3. Create `docs/tasks/<ID>/STATE.json`:

```json
{
  "task": "<ID>",
  "state": "draft",
  "history": [{"from": null, "to": "draft", "at": "2026-01-31", "by": "<your name>"}],
  "approvals": []
}
```

Until the design is approved, the agent can edit only files inside the task's folder. The design names its files under a `## Files in scope` heading, one pattern in backticks per list line; the review brief lists every changed path that matches none.

## Approving a design (a human, in an editor)

Add the entry to `approvals`, add the step to `history`, and set `state`:

```json
"approvals": [{"token": "design_approved", "by": "<approver>", "at": "2026-01-31", "evidence": "DESIGN.md at commit <sha>"}]
```

```json
{"from": "design_proposed", "to": "design_approved", "at": "2026-01-31", "by": "<approver>"}
```

The states, in order: `draft`, `researched`, `design_proposed`, `design_approved`, `tests_defined`, `implementing`, `locally_verified`, `simplified`, `independently_reviewed`, `awaiting_push_approval`, `draft_pr`, `ci_verified`, `awaiting_merge_approval`, `merged`, `released`. Pauses and returns: `blocked` and `escalated` resume to the state they were entered from; `changes_requested` is entered after a review asks for changes (from a state after `implementing`) and returns to `implementing`; `cancelled` ends a task.

## What CI checks for a task

For a pull request that changes more than documentation, CI fails unless the task's `STATE.json` is valid, records a design approval, and its latest review ledger (`FINDINGS*.json`) approves or carries a human `escalation`. After a review, only the task's ledgers, evidence and `STATE.json` may change; any other change needs a new review round. Merge the base branch in rather than rebasing after a review, or the ledger no longer points at a commit on the branch.
