# Phase 08 — Review outcome

- **Rule for this phase:** at most three review rounds (owner decision, 2026-11-17, `docs/phase-08/PHASE.md`); every High or Medium finding is fixed; after round 3 each remaining finding is fixed or recorded here.
- **Final commit:** the commit that adds this file. The round 3 fixes in it were tested but not reviewed again, as the cap allows.
- **Simplifier pass:** folded into the code reviewer's brief.

## Rounds

| Round | Commit | Code and fidelity | Security | Findings that led to the next round |
|---|---|---|---|---|
| 1 | `558de9e` | request changes | request changes | High: an ignored `conftest.py` hid a failure; the revert restored unrelated work and deleted untracked files. Medium: hooks ran during `git worktree add`; a subfolder target's scope was repository-wide; a staged rename was lost; the task base was not checked; cases were untested |
| 2 | `bd54145` | request changes | request changes | High: `diff.external` or a textconv driver emptied the patch, so a behaviour change passed. Medium: filter drivers ran code; a failed `git apply` crashed with no evidence; submodule pointers passed unjudged |
| 3 | `afdcb36` | request changes | request changes | High: a retargeted symlink made the gate overwrite a file outside the repository and pass; a folder swapped for a symlink made it read and write outside. Medium: a file turned into a folder crashed a revert half done; case-colliding paths could write outside the temporary folder |

After round 3: the gate checks every `HEAD` path part by part before any read or write and refuses to judge `HEAD` with symlinks or case-colliding paths; three new tests cover the round 3 cases. 85 tests and every repository check pass, and the B08-1 run passes again.

## Deferred low-severity notes and known limits

| From | File | Note |
|---|---|---|
| Code r1, security r1 | `scripts/simplifier_parity.py` | The caller chooses `TASK_BASE`; an older ancestor widens the scope. It should come from the task dossier |
| Code r1 | `scripts/python_profile.py` | Redaction is plain prefix replacement and misses unresolved aliases such as `/tmp` and `/private/tmp` |
| Code r1 | `scripts/simplifier_parity.py` | Test-file names beyond the documented patterns are not recognised |
| Code r2 | `scripts/simplifier_parity.py` | The change list and the judged bytes are read at different moments; concurrent runs on one repository are not locked out |
| Code r3 | `scripts/simplifier_parity.py` | Staged content that differs from both `HEAD` and the working tree is not judged, and a revert's index reset discards it; an index-only change is not detected |
| Code r3 | `docs/08-quality-gates.md` | Raw-byte comparison flags every file under `core.autocrlf`, Git LFS or smudge filters (fails closed) |
| Code r3 | `scripts/simplifier_parity.py` | Every `HEAD` blob is held in memory and the repository is written out twice |
| Security r2 | `scripts/python_profile.py` | The plain profile's dirty check uses `git status`, which can run a repository's filter drivers; `docs/08` says to run untrusted repositories through this gate or in CI |

## Residual risks

1. The gate is L2 locally: the agent can skip it or edit after it. It is L3 only where CI re-runs it on an enforced-grade repository (Phase 10).
2. B08-1's real run used this session as the agent, which also wrote the fixture; it shows the mechanics, not how well another agent simplifies.
3. The round 3 fixes have tests but no fresh review.

## Exit decision

Under the owner's standing decision of 2026-11-17 ("Yes, merge each phase"), Phase 08 is merged to `main` after its review. Acknowledged deviations are listed in `docs/phase-08/PHASE.md`.
