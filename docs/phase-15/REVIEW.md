# Phase 15 — Review outcome

- **Approved commit:** `8a642fb`, approved by all three R3 reviewers (code, security, reliability) in round 4 on 2026-11-27.
- **Rule:** High risk, R3: independent code, security and reliability reviews by fresh-context, read-only reviewers; the owner approves the merge. A round with a finding above low is followed by fixes and a new round.
- **After the approved commit**, only records change: this file, the owner's two decisions in `PHASE.md`, and the matching status sentence in ADR-016 §5. No reviewed code, test or other text changes.
- **Merge condition:** the kit's own CI passes on the pull request.

## Rounds

| Round | Commit | Code | Security | Reliability | Findings that led to the next round |
|---|---|---|---|---|---|
| 1 | `a6393ca` | request changes | approve | request changes | High: the record hid that the withdrawn first version (`669e9de`) recorded the owner's approval in the same commit as its code. Medium: the accepted risk said, as a guarantee, that the panic and its evidence come before the CI stub's 20-minute cancel; the approved ADR text was edited after approval with no record |
| 2 | `1f6535b` | request changes | approve | approve | Medium: evidence needs the whole `go test ./...` run to finish within the job, not only the hung binary. Lows: the backup's clock counts from the binary's launch; the record's commit naming and tokens; no margin in the new test |
| 3 | `97941a6` | approve | approve | approve | Lows fixed because they were in the text put to the owner: the force-close triggers, the status line, the commit naming, the CHANGELOG's worst case |
| 4 | `8a642fb` | **approve** | **approve** | **approve** | None above low |

The owner approved the corrections and accepted the corrected exception at `8a642fb` (`PHASE.md`, owner decisions).

## Deferred findings (a follow-up phase)

| From | File | Note |
|---|---|---|
| Reliability r4 R01 | `PHASE.md`, ADR-016 §5 | When a leaked child holds the output pipe, the panic case's margin is about 3.5 minutes, not 5; the 2-minute worst case still covers it |
| Code r4 C01, Security r4 S02 | `PHASE.md`, ADR-016 §5 | The "before" margins list 10 and 8 but not 9, the old SIGQUIT case |
| Reliability r4 R02, Code r4 C03 | `CHANGELOG.md`, ADR-016 §5 | The CHANGELOG leaves out the 3.5-minute case; "catches SIGQUIT" should read "catches or ignores" |
| Reliability r4 R03 | `PHASE.md` | The leaked child is one that inherited the binary's stdout or stderr |
| Code r4 C02 | `tests/test_go_profile.py` | One comment line is 197 characters |
| Security r1 S03 | `profiles/risk-floor.toml` | The kit's own gate code (`scripts/*_profile.py`, `profiles/**`, `templates/ci/**`) is not on the risk floor, which rates this change medium |
| Reliability r1 R03 (first version's C04) | `scripts/go_profile.py` | The evidence of a timed-out package drops Go's panic line and stack dump |
| Reliability r1/r2 R04 | `scripts/go_profile.py` | The tests gate has no time limit of its own; a local agent's 10-minute tool call ends first |
| Reliability r1 R01 | `templates/ci/github-verify-go.yml` | The stub's time to reach `go test` is unmeasured; a cancelled job writes no partial evidence |
