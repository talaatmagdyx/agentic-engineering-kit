# Phase 15 — The Go tests gate passes its own timeout

- **Status:** approved 2026-11-27, then reopened by R3 round 1. The accepted risk overstated a guarantee, and the approved text misstated the first version's history. The owner approved the corrected design text and accepted the corrected exception at `8a642fb` (the third and fourth rows below). After the pull request was opened, the owner asked for the low findings deferred in `REVIEW.md` to be fixed (the fifth row). R3 round 5 approved the fixes, in this file, ADR-016 §5, the CHANGELOG and a test comment, at `2bae20f`, and the owner approved them and accepted the edited margins at `6ac7424` (the last two rows). Work happens on the branch `go-test-timeout`, and reaches `main` only through a pull request the owner merges.
- **Requested by:** the owner, 2026-11-27, in the chat answer "Please fix all".
  - **What happened.** LoopNook's verify failed twice at 601 s with no failing test. The tests gate runs `go test -race -count=1 -json ./...` with `GOFLAGS` cleared and no `-timeout`. The go command therefore passes `-test.timeout=10m0s` to each test binary, and the binary panics at 10 minutes. The go command's own kill is only a backup, at 11 minutes.
  - **The two halves.** LoopNook moved a slow test out of its largest package (its LN-029), which is its half. This phase is the kit's.
- **Proposal history.**
  - **The first version, `-timeout=30m`** (commit `669e9de`, kept as the local branch `go-test-timeout-v1-saved`, never pushed). It recorded `design_approved` and `risk_accepted` from the owner's chat answer "Yes" in the same commit as its implementation. That broke CONTRIBUTING's rule that decisions are committed before work starts.
  - **Its reviews found two more problems:**
    - the kit's Go CI stub ends the job at 20 minutes, before a 30-minute timeout, so a hung test would end as a cancelled job with no evidence;
    - the stated bound was wrong: the go command's backup signal for 30 minutes is at 33.
  - **What happened to it.** It was withdrawn and its decisions are SUPERSEDED: the owner's "Yes" to it was never used for this version. It was taken off the branch, which was rebuilt from `aa5ea50`.
  - **This version** takes 15 minutes: proposal `7a138e7` and `d12bf11`, decisions `60afb75`, implementation `a6393ca`.

## Owner decisions

Normally written by the owner in an editor. When the owner answers in chat, the agent records the answer, verbatim, in a separate commit after this proposal.

| Decision | Token | By | At | Evidence |
|---|---|---|---|---|
| Design approval of this phase and its ADR-016 amendment | `design_approved` | owner (recorded by the agent from the owner's chat answer: "Yes", given to "Do you approve kit phase 15 as proposed at `d12bf11`, and accept its security exception, or leave it for now?") | 2026-11-27 | This file and the ADR-016 §5 amendment at commit `d12bf11`. SUPERSEDED in part: the approved text overstated the same guarantee in §5's Decision line, and misstated the first version's history. It said no decision had been recorded for the first version, and that the first version was never committed and was kept as a patch. In fact it was commit `669e9de`, kept as a local branch. The agent edited this text after approval: `a6393ca`, the implementation, repeated these misstatements and replaced one approved §5 consequence without saying so; `1f6535b`, `97941a6` and the commit after R3 round 3 corrected it |
| Security exception for a High-risk change on an advisory repository (`docs/07`) | `risk_accepted` | owner (recorded by the agent from the same answer) | 2026-11-27 | The risk, scope, expiry and mitigating controls as proposed at commit `d12bf11`. SUPERSEDED in part: R3 round 1 found its last sentence of the risk overstated (below) |
| Approval of the corrections made after approval: the proposal history above, and the ADR-016 §5 text as of the commit put to the owner | `design_approved` | owner (recorded by the agent from the owner's chat answer: "Approve", given to "Do you approve these corrections and accept the corrected risk at `8a642fb`? On yes, I record your answer in the kit record, then push `go-test-timeout` and open a pull request for you to merge. Or we leave it for now.") | 2026-11-27 | This file and ADR-016 §5 at commit `8a642fb` |
| Acceptance of the corrected security exception below. It includes a new mitigating test that is already committed, in `1f6535b`, ahead of this acceptance; it only adds a check | `risk_accepted` | owner (recorded by the agent from the same answer) | 2026-11-27 | The corrected risk, scope, expiry and mitigating controls below, at commit `8a642fb` |
| Instruction to fix the low findings that `REVIEW.md` deferred, after the pull request was opened. Not an approval of the resulting text | request | owner (recorded by the agent from the owner's chat answer: "Please fix all", a second answer with these words, given after the pull request was opened and the agent said the review record lists the low findings left for later) | 2026-11-27 | The fixes are in the commit that adds this row: the margins when a leaked child holds the output pipe, the old SIGQUIT margin, "catches or ignores", what a leaked child is, the plural "misstatements", and a long test comment. The four larger follow-ups stay out of scope |
| Approval of the round 5 fixes: this file, ADR-016 §5, the CHANGELOG and the test comment as of the commit put to the owner | `design_approved` | owner (recorded by the agent from the owner's chat answer: "Yes", given to "Do you approve the corrected margin text at `6ac7424`? If yes, I'll record your answer and push the branch, which updates pull request #21 for you to merge. Or we can leave it for now.") | 2026-11-28 | This file and ADR-016 §5 at commit `6ac7424` |
| Acceptance of the corrected security exception with its edited hung-binary margins; scope, expiry and mitigating controls unchanged | `risk_accepted` | owner (recorded by the agent from the same answer) | 2026-11-28 | The corrected risk below, at commit `6ac7424` |

**The security exception, as accepted at `d12bf11`.** Kept verbatim. Its last sentence is what R3 round 1 found overstated:

> A hung test is stopped later: the test binary panics, with its stack dump, at 15 minutes instead of 10. The go command's backup kill comes at 16.5 minutes instead of 11. This applies per package, and `go test ./...` runs at most `-p` packages at once. Every repository that uses the Go profile is affected. Within the kit's CI stub, whose job limit is 20 minutes, the panic and its evidence still come before the job is cancelled.

**The corrected security exception (proposed after R3 round 1, accepted at `8a642fb`; scope, expiry and controls unchanged, plus a test). Its hung-binary margins below were edited after that acceptance, at the owner's request, and the owner accepted them at `6ac7424`:**

- **Risk.**
  - **How long a hung test runs.** It runs longer than before, and two clocks stop it.
    - *The binary's own panic,* with its stack dump: 15 minutes after the binary starts its tests (`m.Run`), instead of 10. A hang in `TestMain` before `m.Run` never panics.
    - *The go command's backup,* counted from the binary's launch, before package init and `TestMain`. It sends SIGQUIT at 16.5 minutes instead of 11, and force-closes the binary 1.5 minutes later. The worst case is therefore about 18 minutes per binary, against 12 before.
    - *Which one ends the test:* when `TestMain` takes more than 1.5 minutes before `m.Run`, the backup's SIGQUIT comes first and the panic never does. Go still prints a stack dump on SIGQUIT, and the result is the same failure.
    - This applies per package, and `go test ./...` runs at most `-p` packages at once. Every repository that uses the Go profile is affected.
  - **What the stub's 20-minute job leaves.**
    - *What the budget covers.* Evidence is written only after the whole tests gate ends, and `go test ./...` ends only when every package has finished. So a hung test's failure reaches the evidence only if, within the 20 minutes, these all finish:
      - the checkouts, the setup and the earlier gates;
      - the race build;
      - every package, the hung one included.
    - *For the hung binary:* it must launch within about 5 minutes of the job's start if it panics. A binary whose alarm is off, or that is stuck, dies at the backup's SIGQUIT (16.5 minutes): Go's default SIGQUIT handler dumps the stacks and exits. That case allows about 3.5 minutes.
    - *A leaked child* is a child process the test started that inherited the binary's stdout or stderr; a leaked subprocess in an end-to-end test is the likely case. It keeps the output pipe open after the binary exits. The go command force-closes the pipe 1.5 minutes after the binary exits or after the SIGQUIT, whichever is first. So a panic with a leaked child also allows about 3.5 minutes.
    - *The force-close at 18 minutes* is reached only when the binary catches or ignores SIGQUIT, or dies at SIGQUIT with a leaked child. That case allows about 2 minutes.
    - *Before this phase,* the margins were about 10, 9 and 8 minutes for the panic, the SIGQUIT and the force-close.
    - *Packages that run alongside it or after it,* in other `-p` slots, must also finish by the job's end.
    - *A slow but healthy package* that now passes locally in 10 to 15 minutes has the same limit in the stub: it must start and finish within the job. Before this phase it failed at 10 minutes, with evidence.
    - *Unmeasured:* nobody has measured how long the stub takes to reach `go test`.
    - *When the job runs out of time:* it is cancelled with no evidence at all. A cancelled required check does not pass, so this fails closed and loses only the diagnosis.
  - **What reaches the reader.** The panic's stack dump is not shown in the evidence yet: the gate drops it (the follow-up from the first version's review, C04, below). The evidence records the package as failed with no failed test.
  - **Test code can opt out of the panic.** A `TestMain` can turn the panic off with `flag.Set("test.timeout", "0")`; it cannot change the go command's backup. That was already true before this phase.
- **Scope.** The files below.
- **Expiry.** When this phase closes.
- **Mitigating controls.**
  - an R3 review;
  - the existing test suite unchanged;
  - the CI stub's 20-minute job limit unchanged;
  - a new test, already committed in `1f6535b` and tightened after R3 round 2, that fails unless the tests gate's worst case per binary leaves a 2-minute margin inside the Go stub's `timeout-minutes`. The worst case is the timeout plus twice the go command's wait delay. The test guards the per-binary bound only, not the whole job.

## Scope (one small deliverable)

The Go profile's tests gate becomes `go test -race -count=1 -timeout=15m -json ./...`.

## Explicit non-scope

- The Python profile, the CI stubs, and any other gate or its result rules.
- A per-repository timeout setting.
- A release tag.
- That the evidence of a timed-out package drops Go's "test timed out" panic line and its stack dump. test2json gives them to the running test, which never gets a `fail` event. This is older than this phase, and is a follow-up (the first version's review, finding C04; this version's round 1, R03).
- Writing partial evidence when a job is cancelled, measuring the stub's time to reach `go test`, and adding the kit's own gate code (`scripts/*_profile.py`, `profiles/**`, `templates/ci/**`) to the risk floor, which rates this change medium today (R3 round 1, S03). Follow-ups.
- A wall-clock limit for the tests gate itself. A local agent's tool call stops at 10 minutes, so a hung test run locally ends as a killed command, not as `fail` with evidence (R3 round 1 R04, round 2 R04). Follow-up.

## File/module ownership

- `scripts/go_profile.py` (the tests gate's argv)
- `tests/test_go_profile.py` (the expected command)
- `docs/06-engineering-standards.md`, `docs/decisions/ADR-016-go-language-profile.md` (an amendment, §5), `CHANGELOG.md`, this file

## Contracts changed

The tests gate's command, which evidence records as `command`, gains `-timeout=15m`. Evidence and ledger schemas are unchanged.

## Tests

`tests/test_go_profile.py` expects the new command, and checks that the gate's worst case per binary leaves a 2-minute margin inside the Go stub's job limit. The whole existing suite must pass unchanged.

## Rollback / revert

Revert the phase's merge commit. No consumer pins it until a release.

## Review roles and risk class

High: a gate definition. R3: independent code, security and reliability reviews by fresh-context reviewers.

## Exit criteria

- Every test passes, and `verify.py` passes.
- The R3 reviews approve.
- The owner merges the pull request.
