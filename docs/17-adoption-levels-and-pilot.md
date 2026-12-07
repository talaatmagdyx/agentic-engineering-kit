# 17 — Adoption levels and the pilot

How to set the kit up for one engineer, for a team, and for a company, and how to run the pilot that shows whether it works for you. The kit is beta: no level here has been run by a real team yet (`docs/RELEASE-GATE.md`).

## Three levels

Each level adds to the one before. Start at the lowest level that fits, and move up only after the pilot at that level.

| | One engineer | Team (2–10) | Company |
|---|---|---|---|
| Install | `verify.py --install`, fill in `AGENTS.md` | The same, by one maintainer, in a pull request | The same per repository, from one pinned kit revision |
| Grade in `aek.yaml` | `advisory` | `advisory`, or `enforced` once the host rules below are set | `enforced` |
| Who approves a design | You, in an editor, before the agent codes | A second engineer or the tech lead | A named design approver per team |
| Who approves a merge | You. This is review, not a second pair of eyes | Anyone but the author | A code owner who is not the author |
| Host rules | None needed | Recommended: require the `verify` check and one approving review | Required: the rules `verify.py --grade-check` reads (approving review, code-owner review, approvals dismissed on push, `verify` required, no force push) |
| `CODEOWNERS` | Not needed | `templates/consumer/CODEOWNERS`, maintainers own CI, policy and gate files | The same, with real teams |
| Where the agent runs | Laptop, inside the sandbox | Laptop sandbox; the dev container (`templates/devcontainer/`) for work with hooks, MCP servers or plugins | The dev container or another isolated machine by default |
| MCP servers | None unless you add one deliberately | Only the servers a maintainer lists in the settings | An allowlist in managed settings, which no project or user file can override |
| Agent identity | Your account | Your account; say so in the pull request | A non-admin machine identity whose approval does not count |
| Numbers | Optional | `verify.py --task-metrics` each week | The same, reviewed per team |

What a level does not give you:

- **One engineer:** no independent human. The gates and the separate reviewer catch mistakes; nobody else reads the change.
- **Team on an advisory host:** nothing stops a merge. A red check is information, and the merge approver is the control.
- **Company:** the enforced grade has not been proven on any host yet. Prove it on one repository first.

## Decisions the owner makes before a team starts

Write each answer in the repository's `AGENTS.md`. The starter `AGENTS.md` that `--install` writes already answers 1 and 2 with the kit's defaults (a neutral `Agent-Assisted: yes` trailer and a second approver; no skipping design approval, but a short design for a small change). Change them there if your team decides otherwise.

1. **How agent-written commits are marked.** Some hosts mark them with the agent as author and the engineer as co-author. Decide whether your commits carry a marker, and where the record of an agent's session lives.
2. **Whether small, low-risk code changes may skip design approval.** The kit requires an approved design for every change beyond documentation. Published cases at large companies review small, well-specified changes only at the end. If you allow that, say which paths and sizes qualify; the kit does not implement it.
3. **Who holds each role** in `docs/16-team-runbook.md`.
4. **Which MCP servers are allowed**, if any.

## The pilot

Two engineers, one real repository, two weeks, at the team level above.

### Before day one

- One maintainer installs the kit and declares the grade.
- Both engineers run `verify.py --preflight` and one full gate run on the repository as it is. Fix what is blocked before any task starts.
- Agree the four decisions above.
- Agree a budget for agent sessions and reviews (`docs/18`, "Cost and time to expect": roughly $150–400 for two engineers over two weeks), and who watches it.
- Pin the pilot to one release (`aek_revision` at a tagged release, e.g. `v0.3.0-rc1`). During the two weeks the kit changes only by patch releases for problems the pilot itself finds.
- Give each engineer `docs/18`, the one-page quickstart.

### During

- Every code change goes through a task: branch named after the ticket, design approved by the other engineer, gates, review, pull request.
- Pick tasks of different kinds: a bug fix, a small feature, a dependency change (High risk), a refactor.
- Keep a shared note of every time the hook, a gate or CI stopped work, and whether it was right to.

### Numbers to collect

`verify.py --task-metrics --target <repo>` prints one record per task from the task folders: days from open to the latest state, review rounds, findings, and how often the task was blocked, sent back or escalated. Add by hand:

| Number | Why |
|---|---|
| Stops that were wrong (false alarms) | A control that cries wolf gets switched off |
| Defects found after merge that the flow missed | The reason for the whole kit |
| Minutes of human time per task: design approval, review, merge | The cost |
| Review cost and tokens per task and per round (`review_cost_usd`, `review_tokens` in `--task-metrics`; ADR-018) | Whether the review is where the money goes, and whether the Medium reviewer's cheaper model still finds real problems |
| Each engineer's own session cost (Claude Code's `/cost` and `/usage`, or the organisation's usage page) | The rest of the cost, which the kit cannot see |
| Tasks abandoned or done outside the flow | Where the flow does not fit |

### After

- Go: the false-alarm count is low enough that neither engineer wants a control removed, and no merged defect is one the flow should have caught.
- Fix first: anything that made an engineer work around the kit.
- Stop: the flow costs more human time than doing the work by hand, across task kinds.

No pass mark is set here. Thresholds come from your own first two weeks, not from this page.
