# Phase 15 — The Go tests gate passes its own timeout

- **Status:** approved 2026-11-27, then reopened by R3 round 1: the accepted risk overstated a guarantee, and its corrected text awaits the owner (below). Work happens on the branch `go-test-timeout`, and reaches `main` only through a pull request the owner merges.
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
| Design approval of this phase and its ADR-016 amendment | `design_approved` | owner (recorded by the agent from the owner's chat answer: "Yes", given to "Do you approve kit phase 15 as proposed at `d12bf11`, and accept its security exception, or leave it for now?") | 2026-11-27 | This file and the ADR-016 §5 amendment at commit `d12bf11` |
| Security exception for a High-risk change on an advisory repository (`docs/07`) | `risk_accepted` | owner (recorded by the agent from the same answer) | 2026-11-27 | The risk, scope, expiry and mitigating controls as proposed at commit `d12bf11`. SUPERSEDED in part: R3 round 1 found its last sentence of the risk overstated (below) |
| (pending) Acceptance of the corrected risk below, and of the ADR-016 §5 text as corrected after approval | `risk_accepted` | | | |

**The security exception, as accepted at `d12bf11`.** Kept verbatim. Its last sentence is what R3 round 1 found overstated:

> A hung test is stopped later: the test binary panics, with its stack dump, at 15 minutes instead of 10. The go command's backup kill comes at 16.5 minutes instead of 11. This applies per package, and `go test ./...` runs at most `-p` packages at once. Every repository that uses the Go profile is affected. Within the kit's CI stub, whose job limit is 20 minutes, the panic and its evidence still come before the job is cancelled.

**The corrected security exception (proposed after R3 round 1; scope, expiry and controls unchanged, plus a test):**

- **Risk.**
  - **How long a hung test runs.** It runs longer than before. The 15 minutes count from the moment the test binary starts its tests, `m.Run`; they do not count from the start of the job, or even of the binary.
    - The binary then panics, with its stack dump. That is at 15 minutes instead of 10.
    - The go command's backup sends SIGQUIT at 16.5 minutes instead of 11. It force-closes the binary up to 1.5 minutes later, so the worst case is about 18 minutes per binary, against 12 before.
    - A hang in `TestMain` before `m.Run` never panics, and only the backup stops it.
    - This applies per package, and `go test ./...` runs at most `-p` packages at once. Every repository that uses the Go profile is affected.
  - **What the stub's 20-minute job leaves.**
    - *Before:* about 10 minutes for everything before the hung binary's tests start: the checkouts, the setup, the earlier gates, the race build, the wait for a `-p` slot and any `TestMain` setup.
    - *After:* about 5 minutes, or about 2 if the binary ignores the panic and runs to the force-close.
    - *Unmeasured:* nobody has measured how long the stub takes to reach `go test`.
    - *When the budget runs out:* the job is cancelled with no evidence at all, since evidence is written after every gate. The cancelled required check does not pass, so this fails closed and loses only the diagnosis.
  - **What reaches the reader.** The panic's stack dump is not shown in the evidence yet: the gate drops it (the follow-up C04 below). The evidence records the package as failed with no failed test.
  - **Test code can opt out of the panic.** A `TestMain` can turn the panic off with `flag.Set("test.timeout", "0")`; it cannot change the go command's backup. That was already true before this phase.
- **Scope.** The files below.
- **Expiry.** When this phase closes.
- **Mitigating controls.**
  - an R3 review;
  - the existing test suite unchanged;
  - the CI stub's 20-minute job limit unchanged;
  - a new test that fails if the tests gate's worst case per binary (timeout plus twice the go command's wait delay) no longer fits inside the Go stub's `timeout-minutes`.

## Scope (one small deliverable)

The Go profile's tests gate becomes `go test -race -count=1 -timeout=15m -json ./...`.

## Explicit non-scope

- The Python profile, the CI stubs, and any other gate or its result rules.
- A per-repository timeout setting.
- A release tag.
- That the evidence of a timed-out package drops Go's "test timed out" panic line and its stack dump. test2json gives them to the running test, which never gets a `fail` event. This is older than this phase, and is a follow-up (finding C04 of the first version's review, R03 of round 1).
- Writing partial evidence when a job is cancelled, measuring the stub's time to reach `go test`, and adding the kit's own gate code (`scripts/*_profile.py`, `profiles/**`, `templates/ci/**`) to the risk floor, which rates this change medium today (R3 round 1, S03). Follow-ups.

## File/module ownership

- `scripts/go_profile.py` (the tests gate's argv)
- `tests/test_go_profile.py` (the expected command)
- `docs/06-engineering-standards.md`, `docs/decisions/ADR-016-go-language-profile.md` (an amendment, §5), `CHANGELOG.md`, this file

## Contracts changed

The tests gate's command, which evidence records as `command`, gains `-timeout=15m`. Evidence and ledger schemas are unchanged.

## Tests

`tests/test_go_profile.py` expects the new command, and checks that the gate's worst case per binary fits inside the Go stub's job limit. The whole existing suite must pass unchanged.

## Rollback / revert

Revert the phase's merge commit. No consumer pins it until a release.

## Review roles and risk class

High: a gate definition. R3: independent code, security and reliability reviews by fresh-context reviewers.

## Exit criteria

- Every test passes, and `verify.py` passes.
- The R3 reviews approve.
- The owner merges the pull request.
