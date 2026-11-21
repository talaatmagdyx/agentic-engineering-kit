# First consumer CI runs on GitHub (release gate O5, 2026-11-21)

A private consumer repository: the reference service (`examples/python-service`) with a `pyproject.toml` that has no dependencies, the kit installed at `6806a2a` with `--install`, grade `advisory` (written by the owner), and `AEK_KIT_TOKEN`, a fine-grained token with read-only Contents on the kit repository alone. Each pull request ran `templates/ci/github-verify.yml` unchanged. Expected outcomes were written in each pull request's description before its run. The failing pull requests were closed, not merged.

| Pull request | Change | Expected | Result |
|---|---|---|---|
| 1 | A README line, no task | Pass | Pass: grade advisory, risk floor low, no claims, no drifted copy, every Python profile gate passes, dependency audit `nothing_to_audit` |
| 2 | A line of code, no task | Fail at the risk floor | `FAIL risk floor medium (orders/domain.py: code); no task found` |
| 3 | "Order totals are now 2x faster." in the README, no task | Fail at the claim gate | `FAIL claims: '2x faster' need a task's CLAIMS.json, and no task was found` |
| 4 | An allow rule added to the copied `.claude/settings.json`, no task | Fail at the risk floor (a high path) | `FAIL risk floor high (.claude/settings.json: policy files); no task found` |
| 5, first run | The same claim on branch `T-1-claim`, task `T-1` declared low, no record | Fail at the claim gate | `FAIL claims: '2x faster' (the diff) not backed by docs/tasks/T-1/CLAIMS.json` |
| 5, second run | A `CLAIMS.json` entry measured at the branch's commit | Pass | Pass, every step |

The second run of pull request 5 passed with a record whose command and result say plainly that nothing was measured. That is the gate's known limit (`docs/hardening/claim-gate.md`): it makes a claim name its measurement, and the reviewer judges the measurement.

Not yet run on a host: a code change through the whole flow (a task with design approval and a review ledger), and the copied-settings drift check, which the risk floor reaches first unless a high task with approval and review is in place.
