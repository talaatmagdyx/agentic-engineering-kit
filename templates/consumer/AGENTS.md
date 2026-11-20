# Agent rules for this repository

This repository uses the Agentic Engineering Kit (AEK). Its revision is pinned in `aek.yaml`. Fill in the two lines marked TEAM, then keep this file under code-owner review.

- TEAM: kit checkout on a developer machine: `<path to a clone of the kit at the pinned revision>` (written `<kit>` below).
- TEAM: who approves designs, and who approves merges: `<names or team>`.

## The flow for every change that is more than documentation

Use the `aek:task-flow` skill; it names the skill and command for each step.

1. **Open a task.** Create `docs/tasks/<ID>/TASK.md` and `STATE.json` (see the `README.md` in `docs/tasks`), with the ticket key as `<ID>`. Work on a branch whose name contains the ID, for example `PROJ-12-add-login`.
2. **Research** version-sensitive APIs before designing (`aek:context7-research`); record sources in `docs/tasks/<ID>/RESEARCH.md`.
3. **Design** in `docs/tasks/<ID>/DESIGN.md`. Then stop: a human records `design_approved` in `STATE.json`. Never write an approval entry yourself.
4. **Implement test-first** (`aek:tdd-implementation`).
5. **Run the gates** and fix what fails: `uv run --locked --project <kit> python -I <kit>/scripts/verify.py --profile python --target . --task <ID> --evidence <file outside this repository>`.
6. **Simplify** only the code this task changed (`aek:code-simplification`), then run the gates again.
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
