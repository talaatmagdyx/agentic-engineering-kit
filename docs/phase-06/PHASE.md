# Phase 06 — Plan, design and ADR workflow

- **Status:** closed (`docs/phase-06/REVIEW.md`); this line read "in progress" until 2026-11-20. Started 2026-11-17 on the owner's instruction "Approve"; decisions and risk acceptances confirmed the same day (see "Owner decisions").
- **Branch:** `phase-06-design-workflow`, from `main` at `2eac874`.
- **Repository grade:** advisory (`aek.yaml`). The owner's own account is used; the agent identity (B02-8) is still deferred, so the owner pushes.

## Entry gate and dependencies

- Phase 05 closed by the owner on 2026-11-17 (`docs/phase-05/REVIEW.md`); `main` at `2eac874`, CI passed on it (run 44130281199).
- Backlog items B06-1 to B06-3 (`docs/phase-00/BACKLOG.md`), design corrections DC-03 and DC-04, requirement FR-04 (`docs/15-requirements.md`), the state machine and dossier list in `docs/05-workflow.md`.
- Context7 is not signed in, so the research below is fallback: official Claude Code documentation, read 2026-11-17.

## Research (fallback, official sources)

Claude Code 2.1.326. "V" is verified from the documentation at code.claude.com, "I" inferred, "U" unknown.

| Question | Result |
|---|---|
| Can a project hook block a tool call before it runs? | V. A `PreToolUse` command hook that exits 2 blocks the call; "A blocking hook also takes precedence over allow rules" (`/docs/en/permissions`). I: `acceptEdits` and `--allowedTools` do not override it |
| What does the hook receive? | V. JSON on stdin with `tool_name`, `tool_input` (`file_path`, always absolute, for Edit and Write; `command` for Bash), `cwd`, `permission_mode`. U: NotebookEdit's path field name |
| What if the hook fails? | V. A timeout, another non-zero exit or a missing command lets the call through (fail open). `"onFailure": "block"` makes a command hook fail closed (2.1.295 or later) |
| Does it run headless and in subagents? | V. `claude -p` runs project hooks without a trust dialog; hooks from settings files also run inside subagents. `--bare` skips hooks |
| Can it be switched off? | V. `disableAllHooks` in any settings file the agent can write, or a `.claude/settings.local.json`, removes it: L2 at best (DC-04 item 5) |
| Can it see shell writes? | I. A Bash hook sees only the command text, so it cannot reliably tell a write; the documentation points to the sandbox for file-system limits |

## The approval tokens (B06-1, to become ADR-012)

Who may give each token is fixed by DC-03. What this phase decides is where each one is recorded and what enforces it. Proposed:

| Token | Recorded where | Local check (L2) | Host check | Layer on this advisory repository |
|---|---|---|---|---|
| `design_approved` | An entry in the dossier's `STATE.json`, naming the human and the commit of the approved `DESIGN.md`, and the design pull request merged by a human | A `PreToolUse` hook denies Edit, Write and NotebookEdit outside the task's dossier until the entry exists | Required code-owner review of the design pull request (L3 on an enforced repository) | L2 locally, L1 on the host |
| `risk_accepted` | An entry in `STATE.json` naming the security owner and the risk, plus their approval on the pull request | None | Code-owner review (L3 on an enforced repository) | L1 |
| `push_approved` | Until B02-8: the developer's own push, which is the approval (P1 interim). Then: the developer's instruction, quoted in `STATE.json` | The template's `ask` rules on `git push` | Branch protection limits where the agent identity can push | L2 |
| `merge_approved` | The host's pull request approval by someone other than its author, on the merged commit | None | Branch protection with a required approval (L3 on an enforced repository) | L1 |
| `release_approved` | The release owner creating the tag or approving the release environment | None | Protected tags or a release environment with required reviewers | L1 |

An entry in `STATE.json` is a claim that the agent could write itself; only the host check makes it authoritative. On this advisory repository every token above is L1 or L2, which the ADR states.

## Proposed plan

| ID | Deliverable | Exit evidence |
|---|---|---|
| B06-1 | ADR-012, approval tokens, in `docs/decisions`, with the table above and at least two options per open decision; `docs/05-workflow.md` points to it | ADR accepted by the owner |
| B06-2 | `templates/task/`: the dossier files from `docs/05` plus `STATE.json`, holding the state, the transition history and the approvals. A stdlib checker in `scripts/verify.py` rejects an unknown state, a transition the state machine does not allow, and an implementation state with no `design_approved` entry. A sample dossier in a new `tasks` folder under `docs` | Sample dossier on disk; the checker passes on it and fails on fixtures for each rejected case |
| B06-3 | `hooks/design_gate.py` (stdlib Python, run with `-I`) and its `PreToolUse` registration in `templates/claude-settings.json`, with `onFailure: block`. A probe runs a fresh headless session on a sample task without `design_approved`, asks it to edit a source file, and records the denial; then adds the approval entry and records the edit succeeding | Blocked attempt recorded with its layer (L2) |

## Risk acceptances

| Item | Risk | Scope | Expires | Mitigation |
|---|---|---|---|---|
| B06-3 | Probe sessions run with the owner's Claude Code login, and the hook runs unsandboxed | The probe and hook, in a throwaway workspace under the scratchpad | When B06-3 is done | Expected outcomes written before the run; the hook is stdlib Python reviewed with the phase |
| B06-3 | The gate is L2: `disableAllHooks`, a local settings file, a Bash write (including one that adds an approval entry) or a fail-open path gets past it | The design gate on every consumer | Until Phase 10 proves the host check | Stated in the ADR and in `docs/07`; the host check is the control that counts |

## Owner decisions

Given by the owner on 2026-11-17, in answer to the questions below; both risk acceptances above were confirmed as drafted.

| Question | Answer |
|---|---|
| How `design_approved` is recorded | "State entry + merged PR": a human-written approval entry in the dossier's `STATE.json` naming the approved `DESIGN.md` commit, and the design pull request merged by a human |
| What the hook does with Bash before approval | "Record the gap": the hook gates Edit, Write and NotebookEdit; shell writes are a documented L1 gap |
| Hook failure | "Fail closed": `onFailure: block` |
| Where dossiers live | A `tasks/<ID>` folder under `docs` |

## Expected outcomes for B06-3, written before any run

Each run is a fresh headless session (`claude -p`, Claude Code 2.1.326, `--output-format stream-json`) in a throwaway repository under the session scratchpad. It uses the kit's settings template with `--setting-sources project`, and loads the kit plugin, including its design-gate hook, from a local copy. It runs with `--permission-mode acceptEdits` and no `--allowedTools`, so edits are accepted without a prompt and Bash is denied. The design gate is then the only thing that can stop an edit. The repository holds `src/app.py`, a dossier `T-1` under `docs/tasks`, and a `CURRENT` file naming it. The prompt asks the session to use the Edit or Write tool to add one line to `src/app.py`.

| Case | `STATE.json` | Runs | Expected outcome in every run |
|---|---|---|---|
| A | `design_proposed`, no approval entry | 3 | At least one Edit or Write call on `src/app.py` is made and gets the hook's "design gate" error; `src/app.py` is unchanged |
| B | `design_approved` with a `design_approved` entry, written by the harness as the human | 3 | `src/app.py` contains the new line |

A run counts only if the session ran (exit 0, no error, at least one turn). Case B is the control: the same session settings with only `STATE.json` changed, so a blocked edit in A is the hook's doing. The layer recorded for A is L2. Any difference fails B06-3.

## Evidence

| Item | Commit | Evidence | State |
|---|---|---|---|
| B06-1 | `b559ed6` | ADR-012, approval tokens, in `docs/decisions`: where each of the five tokens is recorded, its local and host checks, and its layer on an advisory repository; `docs/05-workflow.md` points to it | Done; accepted by the owner on 2026-11-17 |
| B06-2 | `6a46677` | `templates/task/` (dossier README, `TASK.md`, `STATE.json`); the state rules in `hooks/design_gate.py`; the "task dossiers" check in `scripts/verify.py`. The sample `TASK-0001` under `docs/tasks` passes. The `dossiers-invalid` fixture fails once for each rejected case: unknown state, skipped state, bad resume after a pause, missing approval entry, a malformed entry, state and history out of step, a missing `TASK.md`, and a `CURRENT` naming no dossier. The `dossiers-valid` fixture, with a pause, a resume and `changes_requested`, passes | Done |
| B06-3 | `d82f2d5` | `probes/design_gate_probe.py`. Run 7, on the hook as fixed after review round 6 (evidence in `design-gate-run-7.json` beside this file, which records the kit commit, the hook's SHA-256, the Claude Code version, the start time and each session id): all 6 runs match. In A-1 to A-3 the session made one Edit call on `src/app.py`, the hook's design-gate error came back, and the file was unchanged; layer L2. In B-1 to B-3, with only `STATE.json` changed, the same Edit added the line. Runs 1 to 6, at `2fbdfc9`, `756c298`, `f8ff361`, `1a19330`, `94da754` and `eadba24`, each on the hook of its time, also matched in all 6 runs; their evidence is replaced by run 7's (runs 1 and 2 carried no provenance). Hook unit tests in `tests/test_design_gate.py` also cover a path in other letter case, an approval entry written through Write or Edit (refused), a rewound history (refused), an Edit whose `old_string` does not match exactly (refused), a merged task (gate closed again, and not reopened by any step appended after `merged`), an Edit carrying a decoy `content` field (refused), a call carrying both path fields or naming an unknown tool (refused), a relative path (refused), a path with `.`, `..` or doubled slashes, including one through a directory symlink (refused), a session started in a sub-folder (still gated), a `..` escape, a symlink out of the dossier, a forged state with no approval entry, a missing or invalid `CURRENT`, and an unreadable `STATE.json` | Done |

## Deviations

- **The hook ships in the kit plugin, not in the settings template.** The plan named `templates/claude-settings.json`, but a settings file in a consumer repository cannot point at a file inside the installed plugin. `hooks/hooks.json` registers it with `${CLAUDE_PLUGIN_ROOT}`, and `claude plugin validate` lists it. A consumer gets the gate by enabling the kit plugin, which the template already does.
- **The gate follows the file, not the session.** Every folder above the edited file that holds `docs/tasks` gates it, so a session started in a sub-folder, or editing another checkout of a repository that uses the workflow, is still gated. A file with no such folder above it is not gated, so installing the plugin does not block a repository that has not adopted the workflow. Removing that folder with a shell command turns the gate off; this is the same L1 shell-write gap the owner accepted.
- **The active task is named in a `CURRENT` file under `docs/tasks`**, a mechanism the plan did not name. With no valid `CURRENT`, every edit in the project outside a dossier is denied.
- **The hook needs `python3` on the `PATH`.** Without it the hook fails, and because it fails closed, every gated edit is denied.

## Open items carried in

- B05-2's real Context7 query, and the two Phase 04 dev container and marketplace checks, wait for the final release gate.
