# Phase 06 — Review outcome

- **Approved commit:** `68ac123813cf046c4d3fa4277ea8172adf292294`, approved by both reviewers in round 7 on 2026-11-17.
- **Rule:** independent reviewers review until both approve the same commit (owner instruction, Phase 01). Ways for a pull request to fake the test gate without visibly editing a test count as low (owner decision, Phase 02).
- **This file** is added after approval and changes no reviewed file.
- **Simplifier pass:** `6a79e41`, before round 1. It changed only `hooks/design_gate.py` and `probes/design_gate_probe.py`.

## Rounds

| Round | Commit | Code and fidelity | Security | Findings that led to the next round |
|---|---|---|---|---|
| 1 | `6a79e41` | request changes | request changes | High: on macOS a path in other letter case was treated as outside the project and allowed. Medium: the agent could write its own approval entry into `STATE.json` with an allowed edit; a merged or released task left the gate open |
| 2 | `2cb1e56` | request changes | request changes | An Edit whose `old_string` did not match exactly was treated as no change; rewriting a merged task's history reopened the gate; the probe evidence carried nothing tying it to a commit |
| 3 | `6f04d43` | request changes | request changes | Appending `merged -> changes_requested` reopened the gate; the hook told Write from Edit by the input's fields, not the tool's name |
| 4 | `8f77511` | request changes | request changes | A NotebookEdit carrying both path fields passed on the decoy; a relative path was resolved against the project root, not the session's folder |
| 5 | `b2d8ad1` | approve | request changes | The gate looked for `docs/tasks` only under the session's project folder, so a session started in a sub-folder, or editing another checkout, was ungated |
| 6 | `08c8b1b` | approve | request changes | High: a path through a directory symlink followed by `..` named one file to the hook and another by text |
| 7 | `68ac123` | **approve** | **approve** | None |

Every round was about the design-gate hook (B06-3). It ended stricter than first built: the gate follows the edited file's parent folders, not the session; paths must be absolute and in normal form; through the edit tools a `STATE.json` keeps its approval entries and only grows its history; and the gate is open only from `design_approved` up to `merged`. The probe was rerun after each change to the hook; run 7's evidence is the one committed.

Several findings rested on how Claude Code's own tools treat unusual input (extra fields, curly quotes, `..` in paths). The reviewers do not run `claude`, so those parts are unverified; each was closed in the hook regardless.

## Deferred low-severity notes

Recorded, not applied, so the approved commit stays final.

| From | File | Note |
|---|---|---|
| Code r1 | `hooks/design_gate.py` | A pause entered from `changes_requested` resumes to `implementing`, where the dossier README says a pause resumes to the state it was entered from |
| Code r1, security r1, r7 | `hooks/design_gate.py` | A dossier folder that is itself a symlink, a hard link already inside the dossier, or a symlink already in the repository is judged by where it points, not where it sits; the edit tools cannot create one |
| Code r1 | `tests/fixtures/dossiers-invalid` | No fixture for a first step other than draft, a `from` mismatch, a `task` differing from the folder, a missing `STATE.json`, invalid JSON, a step out of a terminal state, or `draft_pr` without `push_approved` |
| Code r1, security r1 | `scripts/verify.py`, `hooks/design_gate.py` | A non-UTF-8 `STATE.json` or an unhashable `token` raises instead of reporting; in the hook this fails closed |
| Code r1 | `hooks/design_gate.py` | An approval's `evidence` is any non-empty string; it is not checked to be a commit |
| Security r1 | `hooks/hooks.json` | Only Edit, Write and NotebookEdit are matched; another edit-capable tool, such as an MCP file server, is not gated |
| Security r1, code r1 | `docs/phase-06/PHASE.md` | This repository has `docs/tasks` and no `CURRENT`, so with the plugin enabled here every gated edit is denied; the deviation does not name the kit repository |
| Security r2, code r5 | `hooks/design_gate.py` | Duplicate JSON keys: the hook and the checker both keep the last one, so they agree, but a reader of the first is misled |
| Security r3 | `hooks/design_gate.py` | The `STATE.json` name check uses `casefold`, not file identity |
| Code r3, security r3 | `docs/phase-06/design-gate-run-7.json` | Session ids are stored under `session`, and link to local transcripts |
| Code r4 | `hooks/design_gate.py` | The hook accepts an appended history step that `problems()` rejects; the gate then stays closed |
| Code r4 | `probes/design_gate_probe.py` | Case B's oracle requires the added line but not zero gate errors |
| Code r4, r5 | `hooks/design_gate.py` | `read_text` translates CRLF; `replace_all` is tested for truthiness, so the string `"false"` counts as true |
| Code r5 | `docs/phase-06/PHASE.md` | The B06-2 evidence omits the `REOPEN` fixture and calls the `UNKNOWN` case an unknown state where the checker reports a disallowed transition; the research table still marks NotebookEdit's path field unknown; "until the entry exists" omits the history step |
| Code r5 | `templates/task/README.md` | A `CURRENT` naming a dossier folder that does not exist denies even writes inside it; a human creates the folder first |
| Code r6 | `scripts/verify.py` | The `CURRENT` check does not apply the hook's `TASK_ID` rule |
| Code r6 | `probes/design_gate_probe.py` | `kit_commit` is recorded without checking for uncommitted changes |
| Code r6 | `docs/phase-06/PHASE.md` | The proposed-plan table keeps its pre-decision wording |
| Code r7 | `tests/test_design_gate.py` | A test named "..._are_resolved" now tests refusal; `run_hook` still sets `CLAUDE_PROJECT_DIR`, which the hook no longer reads |
| Code r7 | `docs/phase-06/PHASE.md` | Without a valid `CURRENT`, edits inside dossiers are denied too, not only those outside |
| Security r7 | `hooks/design_gate.py` | A backslash in a path is judged as a literal character, which is right on POSIX only if the tool does the same |

## Residual risks both reviewers named

1. The design gate is L2. `disableAllHooks`, a local settings file, `--bare` or a shell write gets past it; a shell write can add an approval entry, rewind history or remove `docs/tasks`.
2. On this advisory repository nothing on the host enforces any approval token; the host checks are proved in Phase 10.
3. Once a task is approved, the agent can point `CURRENT` at another approved, unmerged task, and history steps other than approvals are claims the agent can append.
4. The hook fails closed only through `onFailure: block`, which needs Claude Code 2.1.295 or later; it also needs `python3`.
5. CI has not run at any Phase 06 commit.

## Exit decision

Given by the owner on 2026-11-17: "Accept and merge", in answer to whether ADR-012 is accepted, the Phase 06 exit is approved with its deviations, and the branch is pushed and merged. **Phase 06 is closed** and ADR-012 is accepted, which is B06-1's exit evidence. Acknowledged deviations: the hook ships in the kit plugin, not the settings template; the active task is named in a `CURRENT` file under `docs/tasks`; the gate applies to any file with a `docs/tasks` folder above it and to nothing else; the hook needs `python3`; the gate is L2 and nothing on this advisory repository's host enforces any token; with the plugin enabled in this repository, edits outside a dossier are denied because it has no `CURRENT`. The ADR's status line was changed after the approved commit to record this acceptance. `main` is fast-forwarded to this branch.
