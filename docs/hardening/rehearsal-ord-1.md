# Dress rehearsal: one task through the whole flow (2026-11-21)

Before the pilot, one real code change ran through every step in the consumer repository used for O5 (`docs/hardening/consumer-ci-run-1.md`), kit `6806a2a`. The agent's steps ran as headless Claude Code sessions inside that repository with the kit as a plugin, so the design gate and the Stop hook were live. The owner was the design approver and the merge approver.

| Step | Who | Outcome |
|---|---|---|
| Open the task ORD-1 (reject a blank order ID), research, design | Agent, 11 turns, $0.58 | `TASK.md`, `RESEARCH.md`, `DESIGN.md`, `STATE.json` at `design_proposed`; nothing outside the task folder; no permission denial |
| Approve the design | Owner, in an editor | `design_approved` entry naming the design's commit |
| Implement test-first, gates, simplify | Agent, 36 turns, $1.02 | Six new test cases failed first (one passed before the change, as the design expected), then 9 tests passed; every gate passed twice; nothing to simplify |
| Independent review, R2 round 1 | `verify.py --review-r2` | Approve at the implementation commit; two low findings, both the design's open questions; no permission denial |
| CI on the pull request | GitHub, `aek-verify` | Every step passed, including `task ORD-1: design approved and reviewed` and the risk floor `medium` |
| Merge | Owner | Merged |

## Rough edges found, and their fixes

1. **The agent declared a code change Low.** CI's floor for code is Medium, so the pull request would have failed. The engineer corrected it before approval. Fix: the `task-flow` skill and the starter `AGENTS.md` say a code change is Medium at least.
2. **No kit checkout at the pinned revision.** The engineer's kit clone was at a newer commit; the agent noticed and asked. Fix: `docs/16`, "A kit checkout at the pinned revision", and the skill stops before the gates when `<kit>` is at another revision.
3. **The sandbox blocked Semgrep.** It writes `~/.semgrep/semgrep.log`, which the kit's sandbox does not allow, so the static-analysis gate was `BLOCKED` until the agent pointed Semgrep's files elsewhere. Fix: the Python profile gives Semgrep a log and settings file in its own scratch folder; `tests/test_python_profile.py` makes `~/.semgrep` unwritable and expects a pass (it fails without the fix).
4. **The parity gate needs the implementation committed.** The engineer had told the agent not to commit, so the gate could not run. Fix: the skill and the starter `AGENTS.md` commit the implementation after the gates and give the parity command in the consumer's form.

Not changed: `STATE.json` stopped at `awaiting_push_approval`. The later steps need approval entries a person writes, and CI does not read them after the merge; a pilot's merge approver records them.

## Review of the fixes

An independent read-only review asked for changes in round 1 (two medium findings: an uncommitted `STATE.json` step counted as the simplification, and an unclear task base for the parity gate; five low) and approved in round 2. Its four remaining low items were fixed too: the parity gate leaves only the task's records (`.json`, `.md`, `CURRENT` under the root `docs/tasks/`) out of the simplification, so code there is still judged; the skill and the kit README no longer say the kit path lives in `AGENTS.md`; and a failed `git fetch` falls back to the existing remote branch.
