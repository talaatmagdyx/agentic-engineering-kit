# Phase 03 — Review outcome

- **Approved commit:** `5eab53b99b8604d1d5773d42d314c2d512941b91`, approved by both reviewers in round 5 on 2026-11-17.
- **Rule:** independent reviewers review until both approve the same commit (owner instruction, Phase 01). Ways for a pull request to fake the test gate without visibly editing a test count as low (owner decision, Phase 02).
- **This file** is added after approval and changes no reviewed file.

## Rounds

| Round | Commit | Code and fidelity | Security | Medium findings that led to the next round |
|---|---|---|---|---|
| 1 | `4bf0945` | request changes | request changes | `exclude-newer` limits only resolution, so a hand-edited `uv.lock` installed a newer package; headings inside code fences and comments satisfied the contract; `context7-research` wrote its ledger despite read-only permissions |
| 2 | `0a0acba` | request changes | request changes | The local check trusted the dates the lock records, so a forged date passed; undated files, direct-URL sources and moved git sources passed |
| 3 | `fd78b0a` | approve | request changes | A second package index in `pyproject.toml` supplied forged dates that both controls accepted |
| 4 | `60a6e8e` | approve | request changes | A `.python-version` containing uv's success sentence injected it into uv's warnings, so the CI step's text match passed a forged lock |
| 5 | `5eab53b` | **approve** | **approve** | None |

## Deferred low-severity notes

Recorded, not applied, so the approved commit stays final.

| From | File | Note |
|---|---|---|
| Code | `scripts/verify.py` | The file-host check ignores the URL scheme (`http://`, `file://`, `//`); CI's re-resolution catches the edit |
| Code | `docs/phase-03/PHASE.md` | The fence-and-comment ordering limit of the heading check is not recorded |
| Code | `tests/fixtures/lock-bad-sources` | A git source with no pin at all is no longer tested, only one at the wrong commit |
| Code | `docs/phase-03/PHASE.md` | "Adds another package index … fails the local check" holds only when the lock resolves a package from that index |
| Code | `.github/workflows/verify.yml` | A tracked `uv.lock` symlink sends uv's rewrite to its target, which `git diff -- uv.lock` does not see; the installed lock is still the fresh resolution |
| Code | `.github/workflows/verify.yml` | A deleted `uv.lock` is recreated untracked and the diff ignores it; the installed lock is still the fresh resolution |
| Security | `pyproject.toml`, `scripts/verify.py` | A `uv.toml` overrides `[tool.uv]`, including the cutoff, for both the re-resolution and the lock, and `verify` reads the cutoff from the lock; visible in the diff, and `PHASE.md` does not mention `uv.toml` |
| Security | `.github/workflows/verify.yml` | `verify`'s PyPI-only check runs after `uv sync` and the unit tests, so a lock from another index is installed and run before the job fails |

## Residual risks both reviewers named

1. Moving the cutoff later, in `pyproject.toml` and `uv.lock` or through `uv.toml`, passes every gate and is visible only in the diff.
2. Git sources have no upload date; only the full-SHA pin limits them.
3. The repository is advisory: a passing CI run proves nothing against a hostile pull request (accepted).
4. Both reviewers tested with uv 0.12.19; CI pins uv 0.13.8. If 0.13.8 writes the lock differently, a clean CI run fails rather than passes falsely. The first CI run after the push settles it.
5. The workflow has not run on GitHub runners at this commit.

## Exit decision

Given by the owner on 2026-11-17: "Commit and push then start". Read as approval of the Phase 03 exit and acknowledgement of the deviations put to the owner: the two-week rule and the lock checks beyond the B03-1 scope, four skills upgraded instead of two, twelve invalid fixtures instead of four, and the red intermediate commit `ffb94bb`. **Phase 03 is closed.** `phase-03-skills` was pushed on 2026-11-17; no pull request is open, so CI has not yet run at this commit.
