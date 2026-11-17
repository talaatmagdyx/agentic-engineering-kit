# Task dossier template

Copy this folder to `docs/tasks/<ID>/` in the consumer repository and write the ID into a `CURRENT` file in `docs/tasks` to make it the active task. The files are the dossier `docs/05-workflow.md` requires:

| File | Holds |
|---|---|
| `TASK.md` | Intent, acceptance criteria, risk, scope boundaries, dependencies |
| `RESEARCH.md` | Cited facts, SDK versions, unknowns (the research ledger, `templates/research-ledger.md`) |
| `DESIGN.md` | Options and the chosen approach, with its ADRs (`templates/ADR.md`) |
| `TEST_PLAN.md` | Invariants, fixtures and commands |
| `EVIDENCE.json` | Actual local and CI results and the environment |
| `FINDINGS.json` | Structured reviewer decisions |
| `HANDOFF.md` | Resume instructions, with no hidden context |
| `STATE.json` | The state, its transition history and the approval entries (ADR-012) |

Create each file when its step starts; only `TASK.md` and `STATE.json` must exist from the first state.

## `STATE.json`

- `state` is one of the states in `docs/05-workflow.md`, and equals the last `to` in `history`.
- `history` starts with `{"from": null, "to": "draft", ...}`; every later step starts from the previous `to` and is an allowed transition. A pause (`blocked`, `escalated`) resumes to the state it was entered from; `changes_requested` is entered from a state after `implementing` and before `merged`, and returns to `implementing`.
- `approvals` holds entries `{"token", "by", "at", "evidence"}`. Entering `design_approved`, `draft_pr`, `merged` or `released` needs the matching `design_approved`, `push_approved`, `merge_approved` or `release_approved` entry.
- **Only a human writes an approval entry**, in an editor, not through the agent: the design-gate hook refuses an Edit or Write that changes the approvals or rewrites earlier history (L2), though a shell write is not caught (L1). Through the agent's tools the history only grows. For `design_approved` the evidence names the commit of the approved `DESIGN.md`, and the design pull request is merged by a human, which is the host check (ADR-012).

`scripts/verify.py` checks every dossier against these rules, and the kit's design-gate hook (`hooks/design_gate.py`) uses the same rules to deny edits outside the active task's dossier until `design_approved` is recorded, and again once the task is merged.
