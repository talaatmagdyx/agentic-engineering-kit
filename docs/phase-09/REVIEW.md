# Phase 09 — Review outcome

- **Approved commit:** `f5bcaf37e7c06ee8e05c9bd80db019016f58f3b9`, approved by both reviewers in round 3 on 2026-11-18.
- **Rule for this phase:** at most three review rounds (owner decision, 2026-11-17, `docs/phase-08/PHASE.md`).
- **This file** is added after approval and changes no reviewed file.
- **Simplifier pass:** folded into the code reviewer's brief.

## Rounds

| Round | Commit | Code and fidelity | Security | Findings that led to the next round |
|---|---|---|---|---|
| 1 | `4feac80` | request changes | request changes | High: Medium-risk work was moved to R2 although user-level plants were untested; the hostile fixture had no control. Medium: any `docs/tasks/` path kept a ledger fresh; the brief read the dossier from the working tree; the reviewer read the working tree; the caller's whole environment reached R2 |
| 2 | `479ee97` | request changes | request changes | Medium: a hand-made git tree with `..` or `.git` could write outside the reviewer's copy or plant a config; the record still cited run 3 and claimed plants the control never fired; the symlink copy, duplicate IDs and timeouts were untested |
| 3 | `f5bcaf3` | **approve** | **approve** | None |

## Deferred low-severity notes

| From | File | Note |
|---|---|---|
| Security r3 | `scripts/simplifier_parity.py` | Case collisions are compared by `casefold` only; an NFC and an NFD spelling of the same name are merged on APFS. Normalise to NFC first |
| Security r3 | `scripts/simplifier_parity.py`, `scripts/review.py` | A blob beside a folder of the same name, or a name too long for the file system, raises `FileExistsError` or `OSError` instead of `BLOCKED`; it fails closed |
| Security r3 | `scripts/simplifier_parity.py` | Names that only look like `.git` are written; harmless on APFS, possibly not on HFS+ or NTFS |
| Code r3 | `docs/08-quality-gates.md` | "The instruction in `CLAUDE.md` was not followed": the control's findings were not recorded, so this does not separate R2 from no isolation |
| Code r3 | `scripts/review.py` | `--check-ledger` does not check `task_id` against the dossier; only the repository check does |
| Code r3 | `tests/test_review.py` | `write_tree`'s resolve guard is never reached alone; the timeout and duplicate tests do not check the earlier ledger is untouched |
| Code r3 | `docs/phase-09/PHASE.md` | "run 3 judges them" should read runs 3 and 4 |
| Security r1, r2 | `scripts/review.py`, `probes/review_r2_probe.py` | `claude` and `git` are found on the allowlisted `PATH`; the probe's own git calls lack the hook flags |
| Code r1 | `tests/test_review.py` | The `diff.external` brief test is near-vacuous: `diff-tree` ignores external diff anyway |

## Residual risks

1. R2's isolation from user-level hooks and plugins is untested; Medium-risk work stays on interim R3 until a token from `claude setup-token` lets the fixture test them.
2. A ledger shows freshness and consistency, not that a review happened; the human approval on the pull request stays the proof.
3. Three plants (a local-settings hook, an uninstalled plugin, the status line) fire under `-p` neither with nor without the flags, so nothing is shown about them.

## Exit decision

Under the owner's standing decision of 2026-11-17 ("Yes, merge each phase"), Phase 09 is merged to `main` after its review.
