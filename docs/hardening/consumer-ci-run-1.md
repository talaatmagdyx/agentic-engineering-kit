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

## Kit upgrade (2026-11-21)

The consumer upgraded from `6806a2a` to `30e8d11` with `--install`; only the revision strings in `aek.yaml`, `aek.copies.json` and the marketplace entry moved, because the templates were identical.

| Pull request | Change | Expected | Result |
|---|---|---|---|
| 7 | The upgrade alone, no task | Fail at the risk floor | `FAIL risk floor high (.claude/settings.json, aek.copies.json, aek.yaml: policy files); no task found`. Closed |
| 8 | The same upgrade as task `KIT-30e8d11`, Risk high, design approved and risk accepted by the owner, gates run with a kit checkout at the new revision, R2 round 1 approves | Pass, checked by the old kit | Pass, every step (`risk floor high … the task declares high`, `design approved and reviewed`). Merged |

The R2 reviewer's medium finding: both approvals were signed with the role "owner", so nothing shows which person wrote them. `docs/16` now asks for a person's name. The upgrade procedure in `docs/16` and `docs/09` follows pull request 8.

## Second kit upgrade (2026-11-22)

The consumer upgraded from `30e8d11` to `6f9f6fb` as task `KIT-6f9f6fb` (High), with `typing-inspection` pinned to the kit's 0.4.4. The design predicted the CI result before the run, and it matched: every step passed, then `FAIL consumer: .claude/settings.json: allowed domains not on refs/remotes/origin/main: api.osv.dev, files.pythonhosted.org, pypi.org`. The owner approved the hosts (recorded on the pull request) and it merged; the gates passed locally with a kit checkout at `6f9f6fb`, because CI stops at the first failure. The owner then chose to exempt the kit's own hosts from that check (CHANGELOG, "kit hosts on an upgrade").
