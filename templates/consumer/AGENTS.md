# Agent rules for this repository

This repository uses the Agentic Engineering Kit (AEK). Its revision is pinned in `aek.yaml`. Fill in the line marked TEAM, then keep this file under code-owner review.

- `<kit>` below is the engineer's kit checkout at the revision in `aek.yaml` (the kit's `docs/16`, "A kit checkout at the pinned revision"). It differs per machine, so the engineer gives its path when starting a task; do not write it here.
- TEAM: who approves designs, and who approves merges: `<names or team>`.

## The flow for every change that is more than documentation

Use the `aek:task-flow` skill; it names the skill and command for each step.

1. **Open a task.** Create `docs/tasks/<ID>/TASK.md` and `STATE.json` (see the `README.md` in `docs/tasks`), with the ticket key as `<ID>`. A change to code is `- Risk: medium` at least: CI fails a code change declared `low`. Work on a branch whose name contains the ID, for example `PROJ-12-add-login`.
2. **Research** version-sensitive APIs before designing (`aek:context7-research`); record sources in `docs/tasks/<ID>/RESEARCH.md`.
3. **Design** in `docs/tasks/<ID>/DESIGN.md`. Then stop: a human records `design_approved` in `STATE.json`. Never write an approval entry yourself.
4. **Implement test-first** (`aek:tdd-implementation`).
5. **Run the gates** and fix what fails: `uv run --locked --project <kit> python -I <kit>/scripts/verify.py --profile python --target . --task <ID> --evidence <file outside this repository>`. Then record `locally_verified` in `STATE.json` and commit it with the implementation. Inside Claude Code's sandbox, put `UV_CACHE_DIR="${TMPDIR:-/tmp}/aek-uv"` before each `uv` command (the gates, `uv run --locked`): the sandbox may not write uv's usual cache. On macOS the dependency audit reports `blocked` there (Go tools cannot verify TLS in the sandbox); the engineer runs it outside, and CI always does.
6. **Simplify** only the code this task changed (`aek:code-simplification`), uncommitted, and run the parity gate after `git fetch`: `uv run --locked --project <kit> python -I <kit>/scripts/verify.py --simplifier-parity "$(git merge-base origin/<default branch> HEAD)" --target . --evidence <file outside this repository>`. If the fetch fails, the existing `origin/<default branch>` is enough. Commit what it keeps.
7. **Independent review** by a fresh read-only reviewer (`aek:independent-review`); the ledger goes to `docs/tasks/<ID>/FINDINGS-<level>-<round>.json`. Fix every blocker and high finding and review again; after round 3 without approval, stop and ask a human.
8. **Ask before pushing.** A human approves the push and the merge. Never merge your own pull request.

## Team decisions (kit defaults; change them here if your team decides otherwise)

- **Marking agent-written commits:** end each commit you write with the trailer `Agent-Assisted: yes`. Add no co-author line and no tool or model name. The task folder (`STATE.json`, the design, the review ledgers) is the record of the work.
- **Who approves:** the engineer who ran the agent does not approve its pull request alone; a second person approves the merge.
- **Small changes:** no change to code skips design approval. For a small change, `DESIGN.md` may be a few lines: what changes, which files, which test proves it. A human still records `design_approved`.

## Always

- Record each state step in `STATE.json` as it happens; the history only grows.
- Gate results come from the commands above, never from your own judgment. If a tool is missing, say so; never report a gate as passed that did not run.
- Do not edit `.github/`, `.claude/`, `aek.yaml`, `aek.copies.json`, `CODEOWNERS`, this file or `CLAUDE.md`.
- Do not install skills, plugins or MCP servers, and do not send source or secrets to external services.
- `pyproject.toml`, `uv.lock`, `conftest.py` and tool configuration are gate definitions: changing them makes the task High risk, so say so before you do.
