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
- The repository's `AGENTS.md`, which names the approvers, and the path of the engineer's kit checkout (`<kit>`), which the engineer gives when starting the task.
- The `README.md` in `docs/tasks`, which holds the `STATE.json` starter and the approval format.

## Preconditions

- The branch name contains the task ID as a whole word (`PROJ-12-add-login`). The branch names the active task.
- `<kit>` is a clone of the kit at the revision in `aek.yaml` (`docs/16`, "A kit checkout at the pinned revision"). If it is missing or at another revision, say so and stop before step 6.

## Steps

Do the steps in order. After each one, append the step to `history` in `docs/tasks/<ID>/STATE.json` and set `state`. Never write an entry in `approvals`.

1. **Open the task** (`draft`): create `docs/tasks/<ID>/TASK.md` (goal, testable acceptance criteria, `- Risk: <class>` on its own line, and `- Lane: light` only when the engineer asks for it and the change will stay within the lane's limits: at most 25 changed lines in at most 3 files; documentation and up to 200 added test lines are not counted, removed test lines are; no policy or gate file) and `STATE.json`. Any change to code is Medium at least, because CI's risk floor puts code there and fails a task declared below it; only a change to documentation alone is Low. Changing CI, policy or tool configuration files or a database schema makes the task High.
2. **Research** (`researched`): for version-sensitive APIs use the `context7-research` skill; write `docs/tasks/<ID>/RESEARCH.md`.
3. **Design** (`design_proposed`): write `docs/tasks/<ID>/DESIGN.md` with the options, the choice and a `## Files in scope` section: one pattern in backticks per list line. The review brief lists every changed path outside it. Use `requirements-analysis` and `architecture-review` where they apply.
4. **Stop for approval.** Tell the human the design is ready. Continue only when `STATE.json` holds a `design_approved` approval they wrote. Until then only the task folder can be edited.
5. **Implement test-first** (`tests_defined`, `implementing`): the `tdd-implementation` skill.
6. **Gates** (`locally_verified`): run `uv run --locked --project <kit> python -I <kit>/scripts/verify.py --profile python --target . --task <ID> --evidence <file outside the repository>`. A `FAIL` or `BLOCKED` line is not a pass: read the tool's output printed under it, fix, run again. When they pass, record `locally_verified` and commit it with the implementation and its tests: that commit is the simplifier's baseline. Inside Claude Code's sandbox, put `UV_CACHE_DIR="${TMPDIR:-/tmp}/aek-uv"` before each `uv` command (the gates, `uv run --locked`): the sandbox may not write uv's usual cache. On macOS the dependency audit reports `blocked` there (Go tools cannot verify TLS in the sandbox); the engineer runs it outside, and CI always does.
7. **Simplify** (`simplified`): the `code-simplification` skill on this task's changed code only. Leave the simplification uncommitted and run the parity gate, after `git fetch`, with the merge base as the task base: `uv run --locked --project <kit> python -I <kit>/scripts/verify.py --simplifier-parity "$(git merge-base origin/<default branch> HEAD)" --target . --evidence <file outside the repository>`. If the fetch fails (a private origin the sandbox cannot authenticate to), the existing `origin/<default branch>` still gives a correct base. The task's records are never part of the simplification. The gate keeps the simplification only if every gate still passes; then record `simplified` and commit. With nothing to simplify, say so and record the step.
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
