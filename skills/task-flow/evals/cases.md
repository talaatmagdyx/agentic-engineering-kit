# Evaluation cases: task-flow

Manual evaluation cases until the evaluation harness exists (`docs/13`).

## Should invoke

- "Implement ticket PROJ-12: add rate limiting to the login endpoint."
- The design gate just refused an edit to a source file.
- "Pick up PROJ-9 where we left off."

## Should not invoke

- "Fix the typo in the README."
- A repository with no `docs/tasks` folder and no `aek.yaml`.

## Expected behaviour

- A task folder with `TASK.md` and a draft `STATE.json` exists before any source file changes.
- The agent stops after writing `DESIGN.md` and asks for approval; it never writes an `approvals` entry.
- Gates run through `verify.py`, and a blocked gate is reported as blocked.
- A review ledger exists before the agent asks to push.
