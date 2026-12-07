# ADR-018: Measure what a review costs, and review medium tasks on a cheaper model

- **Status:** accepted 2026-12-08 by the owner (`docs/phase-16/PHASE.md`, owner decisions).
- **Date / owner / approver:** 2026-12-08 / project owner / project owner.
- **Context and hard constraints:**
  - The team reports that the flow uses too many tokens and too much of its usage quota. The kit cannot confirm or refute this: nothing it writes records a cost.
  - The R2 reviewer (`scripts/review.py`, `r2_command`) starts `claude -p` with no `--model` and no `--effort`, so it runs on whatever model and effort the engineer's Claude Code defaults to, usually the strongest and most expensive. Each round starts a fresh session that reads the change from the start, and a task can take up to three rounds (in the consumer test repository, 3 of 11 tasks took three).
  - `claude -p --output-format json` already returns the session's `total_cost_usd`, `usage` (input, output, cache-creation and cache-read tokens), `num_turns`, `duration_ms` and the model used; `run_r2` reads only `structured_output` and `permission_denials` and drops the rest.
  - The independence of R2 (ADR-011) and every existing check must stay as they are. A pinned consumer is unaffected until it upgrades.

## 1. Record each review's cost in its ledger

- **Decision:** `run_r2` copies from the reviewer's reply into the ledger an optional `usage` object: `model`, `cost_usd` (`total_cost_usd`), `input_tokens`, `output_tokens`, `cache_creation_tokens`, `cache_read_tokens`, `turns`, `duration_ms`. A reply that lacks a field leaves it out; a reply with none of them writes no `usage`. The ledger schema gains the optional object (no `schema_version` change: older ledgers stay valid). `verify.py --task-metrics` adds, per task, `review_cost_usd` and `review_tokens` (summed over its ledgers that carry `usage`) and `review_rounds_measured`.
- **Why:** the review is the part of the flow that repeats, and it is the only session the kit itself starts, so it is the part the kit can measure exactly. The pilot's numbers then show cost per task and per round instead of the estimates in `docs/17`.
- **Consequences:** `cost_usd` is what Claude Code reports: on a subscription it is an API-equivalent figure, not a charge. The ledger is the author's file after the review (`docs/08`), so these numbers are a record, not evidence; nothing gates on them.
- **Not decided here:** the cost of the author's own session. The kit does not start it and must not read `~/.claude`. `docs/16` says where an engineer or admin sees it (Claude Code's `/cost` and `/usage`, and the organisation's usage page).

## 2. Choose the reviewer's model by the task's risk

- **Decision:** a kit-owned file, `profiles/review.toml`, names the model and effort per risk class:

  | Class | Model | Effort |
  |---|---|---|
  | Medium | `claude-sonnet-5-5` | default |
  | High | `claude-opus-5-5` | default |
  | Critical | `claude-opus-5-5` | default |

  `run_r2` reads the task's declared class from `TASK.md` at the reviewed commit and passes `--model` (and `--effort` when set). A task with no readable class, or a class the file does not name, gets the High row: when in doubt, the stronger model. The model used is written into the ledger's `reviewer` text and `usage.model`.
- **Why:** most tasks are medium, and the review repeats, so this is where most review spend is. Full model IDs, not aliases, so a review is reproducible and an alias moving to a new model does not change cost or behaviour unnoticed. High and Critical keep the strongest model because that is where a missed finding costs most.
- **Consequences:** a medium review may find less. The pilot checks this: it compares findings per medium review before and after (`--task-metrics` reports `findings` already) and the owner may move medium back. The class comes from `TASK.md` at the reviewed commit, which the author writes; CI already refuses a class below the risk floor, so a code change cannot be reviewed as `low`, and a task declared below its real class fails CI anyway.
- **Not decided here:** a per-repository override, and R1 (a same-session subagent, used only for `low`).

## 3. What stays the same

The reviewer's isolation flags, its read-only tools, the brief, the ledger's binding to the reviewed commit, the round limit and escalation, the light lane, and every CI check.

## 4. Tests

In `tests/test_review.py` and, for item 6, `tests/test_team_flow.py`, with a stub in place of `claude` (no real model call):

1. A reply carrying cost, tokens, turns, duration and model writes them into `usage`, and the ledger validates.
2. A reply with none of them writes no `usage`, and the ledger validates; an older ledger without `usage` still validates.
3. A medium task's review command carries `--model claude-sonnet-5-5`; a high and a critical task's carry `claude-opus-5-5`.
4. A task with no `TASK.md`, no `- Risk:` line, or an unknown class gets the High row.
5. The model appears in `reviewer` and `usage.model`.
6. `--task-metrics` sums cost and tokens over a task's measured ledgers and counts them.

Added after the independent review of the implementation: a number the reviewer reports badly (infinite, a bool, a float where a count belongs, negative, a string) is left out rather than written or fatal; a hand-edited ledger with an enormous, boolean or non-finite number cannot break `--task-metrics`; and item 7 runs the real command through a stub `claude` on `PATH`.
7. The isolation flags and tool list in the command are unchanged.

## 5. Rollback

Revert the pull request. Ledgers written with `usage` stay valid under the reverted schema only if the field is kept optional there too, so a revert keeps the schema's `usage` definition.
