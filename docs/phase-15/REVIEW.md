# Phase 15 — Review outcome

- **Approved commit:** `2bae20f`, approved by all three R3 reviewers (code, security, reliability) in round 5 on 2026-11-28. Round 4 approved `8a642fb`; the owner then asked for its deferred lows to be fixed, and round 5 reviewed that delta.
- **Rule:** High risk, R3: independent code, security and reliability reviews by fresh-context, read-only reviewers; the owner approves the merge. A round with a finding above low is followed by fixes and a new round.
- **After the approved commit**, only records and wording change: this file, the status lines in `PHASE.md` and ADR-016 §5, and round 5's low findings below (the heading of the corrected exception, which rows the status line names, the second "Please fix all" told apart from the first, and "after the binary exits" in ADR-016 §5). No code or test changes.
- **Merge condition:** the kit's own CI passes on the pull request.

## Rounds

| Round | Commit | Code | Security | Reliability | Findings that led to the next round |
|---|---|---|---|---|---|
| 1 | `a6393ca` | request changes | approve | request changes | High: the record hid that the withdrawn first version (`669e9de`) recorded the owner's approval in the same commit as its code. Medium: the accepted risk said, as a guarantee, that the panic and its evidence come before the CI stub's 20-minute cancel; the approved ADR text was edited after approval with no record |
| 2 | `1f6535b` | request changes | approve | approve | Medium: evidence needs the whole `go test ./...` run to finish within the job, not only the hung binary. Lows: the backup's clock counts from the binary's launch; the record's commit naming and tokens; no margin in the new test |
| 3 | `97941a6` | approve | approve | approve | Lows fixed because they were in the text put to the owner: the force-close triggers, the status line, the commit naming, the CHANGELOG's worst case |
| 4 | `8a642fb` | approve | approve | approve | None above low; the owner asked for the lows to be fixed |
| 5 | `2bae20f` | **approve** | **approve** | **approve** | None above low; the lows were fixed in the next commit |

The owner approved the corrections and accepted the corrected exception at `8a642fb` (`PHASE.md`, owner decisions). The owner approved the round 5 fixes and accepted the edited margins at `6ac7424`, which adds only wording fixes to `2bae20f` (`PHASE.md`, owner decisions).

## Deferred findings (a follow-up phase)

| From | File | Note |
|---|---|---|
| Security r1 S03 | `profiles/risk-floor.toml` | The kit's own gate code (`scripts/*_profile.py`, `profiles/**`, `templates/ci/**`) is not on the risk floor, which rates this change medium |
| Reliability r1 R03 (first version's C04) | `scripts/go_profile.py` | The evidence of a timed-out package drops Go's panic line and stack dump |
| Reliability r1/r2 R04 | `scripts/go_profile.py` | The tests gate has no time limit of its own; a local agent's 10-minute tool call ends first |
| Reliability r1 R01 | `templates/ci/github-verify-go.yml` | The stub's time to reach `go test` is unmeasured; a cancelled job writes no partial evidence |
