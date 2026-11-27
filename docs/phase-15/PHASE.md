# Phase 15 — The Go tests gate passes its own timeout

- **Status:** approved 2026-11-27 (the owner decisions below). Work happens on the branch `go-test-timeout`, and reaches `main` only through a pull request the owner merges.
- **Requested by:** the owner, 2026-11-27, in the chat answer "Please fix all".
  - **What happened.** LoopNook's verify failed twice at 601 s with no failing test. The tests gate runs `go test -race -count=1 -json ./...` with `GOFLAGS` cleared and no `-timeout`. The go command therefore passes `-test.timeout=10m0s` to each test binary, and the binary panics at 10 minutes. The go command's own kill is only a backup, at 11 minutes.
  - **The two halves.** LoopNook moved a slow test out of its largest package (its LN-029), which is its half. This phase is the kit's.
- **Proposal history:** a first version, with `-timeout=30m`, was reviewed before any decision was recorded. Its reviews found two problems:
  - the kit's Go CI stub ends the job at 20 minutes, before a 30-minute timeout, so a hung test would end as a cancelled job with no evidence;
  - the stated bound was wrong: the backup kill for 30 minutes is at 33.

  This version takes 15 minutes. The first version was taken off the branch before any decision was recorded; it is kept as a patch.

## Owner decisions

Normally written by the owner in an editor. When the owner answers in chat, the agent records the answer, verbatim, in a separate commit after this proposal.

| Decision | Token | By | At | Evidence |
|---|---|---|---|---|
| Design approval of this phase and its ADR-016 amendment | `design_approved` | owner (recorded by the agent from the owner's chat answer: "Yes", given to "Do you approve kit phase 15 as proposed at `d12bf11`, and accept its security exception, or leave it for now?") | 2026-11-27 | This file and the ADR-016 §5 amendment at commit `d12bf11` |
| Security exception for a High-risk change on an advisory repository (`docs/07`) | `risk_accepted` | owner (recorded by the agent from the same answer) | 2026-11-27 | The risk, scope, expiry and mitigating controls exactly as proposed below, at commit `d12bf11` |

**The security exception, as proposed and accepted:**

- **Risk.** A hung test is stopped later: the test binary panics, with its stack dump, at 15 minutes instead of 10. The go command's backup kill comes at 16.5 minutes instead of 11. This applies per package, and `go test ./...` runs at most `-p` packages at once. Every repository that uses the Go profile is affected. Within the kit's CI stub, whose job limit is 20 minutes, the panic and its evidence still come before the job is cancelled.
- **Scope.** The files below.
- **Expiry.** When this phase closes.
- **Mitigating controls.**
  - an R3 review;
  - the existing test suite unchanged;
  - the CI stub's 20-minute job limit unchanged.

## Scope (one small deliverable)

The Go profile's tests gate becomes `go test -race -count=1 -timeout=15m -json ./...`.

## Explicit non-scope

- The Python profile, the CI stubs, and any other gate or its result rules.
- A per-repository timeout setting.
- A release tag.
- That the evidence of a timed-out package drops Go's "test timed out" panic line. This is older than this phase, and is a follow-up (finding C04 of the first version's review).

## File/module ownership

- `scripts/go_profile.py` (the tests gate's argv)
- `tests/test_go_profile.py` (the expected command)
- `docs/06-engineering-standards.md`, `docs/decisions/ADR-016-go-language-profile.md` (an amendment, §5), `CHANGELOG.md`, this file

## Contracts changed

The tests gate's command, which evidence records as `command`, gains `-timeout=15m`. Evidence and ledger schemas are unchanged.

## Tests

`tests/test_go_profile.py` expects the new command. The whole existing suite must pass unchanged.

## Rollback / revert

Revert the phase's merge commit. No consumer pins it until a release.

## Review roles and risk class

High: a gate definition. R3: independent code, security and reliability reviews by fresh-context reviewers.

## Exit criteria

- Every test passes, and `verify.py` passes.
- The R3 reviews approve.
- The owner merges the pull request.
