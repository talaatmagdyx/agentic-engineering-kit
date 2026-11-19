---
name: task-flow
description: Run one change through the kit's governed flow in order - open a task, research, design, wait for human design approval, implement test-first, run the gates, simplify, independent review, then ask before pushing. Use at the start of any change that is more than documentation in a repository that has docs/tasks or aek.yaml, and whenever unsure which step comes next.
license: Apache-2.0
---

# Task flow

## When to invoke

- A new requirement, ticket or bug is about to become a code change.
- Work resumes on a task and the next step is unclear.
- The design gate refused an edit.

Do not invoke it for a documentation-only change, or in a repository with neither `docs/tasks` nor `aek.yaml`.

## Inputs

- The requirement and its ticket key, used as the task ID.
- The repository's `AGENTS.md`, which names the kit checkout (`<kit>`) and the approvers.
- The `README.md` in `docs/tasks`, which holds the `STATE.json` starter and the approval format.

## Preconditions

- The branch name contains the task ID as a whole word (`PROJ-12-add-login`). The branch names the active task.
- `<kit>` is a clone of the kit at the revision in `aek.yaml`. If it is missing, say so and stop before step 5.

## Steps

Do the steps in order. After each one, append the step to `history` in `docs/tasks/<ID>/STATE.json` and set `state`. Never write an entry in `approvals`.

1. **Open the task** (`draft`): create `docs/tasks/<ID>/TASK.md` (goal, testable acceptance criteria, `- Risk: <class>` on its own line) and `STATE.json`. Changing CI, policy or tool configuration files makes the task High.
2. **Research** (`researched`): for version-sensitive APIs use the `context7-research` skill; write `docs/tasks/<ID>/RESEARCH.md`.
3. **Design** (`design_proposed`): write `docs/tasks/<ID>/DESIGN.md` with the options, the choice and a `## Files in scope` section: one pattern in backticks per list line. The review brief lists every changed path outside it. Use `requirements-analysis` and `architecture-review` where they apply.
4. **Stop for approval.** Tell the human the design is ready. Continue only when `STATE.json` holds a `design_approved` approval they wrote. Until then only the task folder can be edited.
5. **Implement test-first** (`tests_defined`, `implementing`): the `tdd-implementation` skill.
6. **Gates** (`locally_verified`): run `uv run --locked --project <kit> python -I <kit>/scripts/verify.py --profile python --target . --task <ID> --evidence <file outside the repository>`. A `FAIL` or `BLOCKED` line is not a pass: read the tool's output printed under it, fix, run again.
7. **Simplify** (`simplified`): the `code-simplification` skill on this task's changed code only, then the gates again.
8. **Independent review** (`independently_reviewed`): the `independent-review` skill with a fresh read-only reviewer that sees the task, the design and the diff. Write the ledger to `docs/tasks/<ID>/FINDINGS-<level>-<round>.json`. Fix every blocker and high finding, commit, and review again as the next round. After round 3 without approval, stop: a human decides and records an `escalation` in the ledger.
9. **Ask before pushing** (`awaiting_push_approval`): show the evidence and the ledger and ask. Push and open a draft pull request only on a yes. A human approves the merge.

## Expected artifacts

- `docs/tasks/<ID>/`: `TASK.md`, `STATE.json`, `RESEARCH.md` where needed, `DESIGN.md`, one `FINDINGS-*.json` per review round.
- The gate evidence file, outside the repository.

## Failure modes

- The design gate refuses an edit: the task is not approved, or the branch does not name it. Do not write the file another way; go back to step 1 or 4.
- A gate is `BLOCKED` because a tool is missing: report it; never claim the gate ran.
- CI says the ledger is stale: something other than the ledger, evidence or `STATE.json` changed after the review. Run another review round.
- The change needs a file outside the approved design's scope: stop and ask for a design change.

## Permissions

Edits inside the task folder before approval; the files in the approved design's scope after it. Running the gate command. No push, merge, package installation or approval entry without a human's explicit yes.
