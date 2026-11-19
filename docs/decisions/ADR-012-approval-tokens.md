# ADR-012: Where each approval token is recorded, and what enforces it

- **Status:** accepted by the owner on 2026-11-17 at the Phase 06 exit gate ("Accept and merge"). The owner chose the open options on 2026-11-17 (`docs/phase-06/PHASE.md`, "Owner decisions").
- **Date / owner / approver:** 2026-11-17 / project owner / project owner.
- **Context and hard constraints:**
  - DC-03 fixes the five tokens and who may give each; `docs/05-workflow.md` left where they are recorded and what enforces them to Phase 06.
  - Anything the agent can write, it can forge: a file in the repository, a commit, a local ref. A record becomes authoritative only through a host check made by someone other than the agent (DC-04).
  - A `PreToolUse` hook blocks a tool call even when an allow rule or `acceptEdits` would let it through, but `disableAllHooks`, a local settings file or `--bare` removes it, and it sees only the text of a shell command (code.claude.com hooks and permissions documentation, read 2026-11-17).
  - This repository is advisory (`aek.yaml`); consumers may be enforced or advisory, on GitHub or Bitbucket Premium.
- **Decision drivers:** no token the agent can give itself; one record format that works on both hosts; say exactly which layer each check is.
- **Options considered:**
  1. Record every token only in the dossier's `STATE.json`.
  2. Record every token only on the host (pull request approvals, merges, tags).
  3. Record each token in `STATE.json` for the local gate, and require a matching host action where one exists.
- **Decision and why:** option 3. The local record lets a hook stop work early (L2); the host action is the only part that can be authoritative (L3 on an enforced repository).

  | Token | Recorded where | Local check (L2) | Host check | On an advisory repository |
  |---|---|---|---|---|
  | `design_approved` | An approval entry in `docs/tasks/<ID>/STATE.json` naming the human and the commit of the approved `DESIGN.md`, and the design pull request merged by a human | The design-gate hook denies Edit, Write and NotebookEdit outside the task's dossier until the entry exists, and again once the task is merged; through these tools a `STATE.json` keeps its approval entries and only grows its history, and a change the hook cannot simulate exactly is denied; it fails closed | Required code-owner review on the design pull request | L2 locally, L1 on the host |
  | `risk_accepted` | An approval entry in `STATE.json` naming the security owner and the risk, plus their approval on the pull request | None | Required code-owner review | L1 |
  | `push_approved` | Until the agent identity exists (B02-8), the developer's own push. Then the developer's instruction, quoted in an approval entry | The settings template's `ask` rules on `git push` | Branch protection limits where the agent identity can push | L2 |
  | `merge_approved` | The host's pull request approval by someone other than its author, on the merged commit | None | Branch protection with a required approval | L1 |
  | `release_approved` | The release owner creating the tag or approving the release environment | None | Protected tags, or a release environment with required reviewers | L1 |

  - Shell writes before `design_approved` are an L1 gap: the hook gates the edit tools only (owner decision). The host check catches them on an enforced repository.
  - An approval entry carries `token`, `by`, `at` and `evidence` (a commit, a pull request or a quoted instruction). A human writes it outside the agent's tools. The hook refuses an entry written through the edit tools (L2); one written with a shell command is not caught (L1). The host check is what makes it count.
- **Positive consequences:** work stops before implementation without depending on the host; the same record format serves GitHub and Bitbucket; every token's real strength is written down.
- **Negative consequences and new risks:**
  - The design gate is L2: `disableAllHooks`, `.claude/settings.local.json`, `--bare` or a shell write gets past it. A shell write can also add an approval entry, rewind a task's history to reopen the gate, or remove `docs/tasks`, which turns the gate off.
  - Once a task is approved, the agent can point `CURRENT` at another approved, unmerged task.
  - Amended 2026-11-20: the active task is the task folder the git branch is named after, and `CURRENT` only when no folder matches, so a team's branches do not conflict on one file. The agent can equally switch to a branch named after another approved, unmerged task. A new task's `TASK.md` and a `STATE.json` with no approval entry may be created through the tools.
  - History steps are claims the agent can append through its tools; only the approval entries are protected. A step into `design_approved`, `draft_pr`, `merged` or `released` still needs its approval entry, and nothing appended after `merged` reopens the gate.
  - On this advisory repository nothing on the host enforces any token.
  - A fail-closed hook that breaks stops all edits until it is fixed.
- **Data/contracts/migrations impact:** `STATE.json` is a new contract (B06-2): the state, the transition history and the approval entries. `docs/05-workflow.md` points here.
- **Failure and rollback plan:** a broken hook is removed from the settings by a human; the dossier and its record stay.
- **Tests/evidence required:** the `STATE.json` checker and its fixtures (B06-2); a blocked edit recorded with its layer, then the same edit allowed once the entry exists (B06-3); the host checks are proved in Phase 10 (B10-3).
- **Revisit trigger:** the agent identity exists (B02-8); the repository reaches the enforced grade; managed settings become available, which would make the hook harder to remove.
