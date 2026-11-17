# Phase 11 — Review outcome

- **Approved commit:** `15b9cf7`, approved by both reviewers in round 2 on 2026-11-18.
- **Rule for this phase:** at most three review rounds (owner decision, 2026-11-17, `docs/phase-08/PHASE.md`).
- **This file** is added after approval and changes no reviewed file.
- **Simplifier pass:** folded into the code reviewer's brief.

## Rounds

| Round | Commit | Code and fidelity | Security | Findings that led to the next round |
|---|---|---|---|---|
| 1 | `8eed886` | request changes | request changes | High: the rendered workflow checked out `KIT_acme/...`, because `OWNER/` was replaced inside `KIT_OWNER/`; `--uninstall` deleted any path `aek.copies.json` named, including `../` and absolute ones. Medium: `--consumer-check` trusted stamps the pull request controls |
| 2 | `15b9cf7` | **approve** | **approve** | None |

Probe runs: run 1 matched before the fixes; run 2, written up after round 1, showed one DIFF from a stale message test in the probe while the behaviour matched; run 3, the judged run, matched all ten steps, and the code reviewer's own run reproduced it byte for byte.

## Deferred low-severity notes

| From | File | Note |
|---|---|---|
| Code r2, security r2 | `scripts/consumer.py` | `render` replaces twice, so an owner ending in `OWNER` is rendered doubled; install and check agree, only the CI kit checkout breaks. Use one `re.sub` |
| Security r2 | `scripts/consumer.py`, `templates/ci/github-verify.yml` | The pull request chooses the owner in `aek.copies.json` and the revision in `aek.yaml`, so it can point the marketplace at a fork or pin an old or unreviewed kit commit; only code-owner review of those high-floor files stops it. Pass the expected owner from CI and require the revision to be an ancestor of the kit's main branch |
| Security r2 | `scripts/consumer.py` | `check` reads `aek.yaml` and the settings file before the symlink test; `install` has a check-then-write race |
| Code r2 | `scripts/consumer.py` | On an upgrade pull request the base revision's `render` renders the new revision's templates; a later placeholder change would fail every upgrade until a human steps in. `render` must stay backward compatible |
| Code r2 | `tests/test_consumer.py` | `kit_revisions()` picks the two newest template commits; pin `3153ca9` instead |
| Security r1 | `scripts/consumer.py` | The resolved revision is not checked to be 40 hex and `rev-parse` gets no `--end-of-options`; the owner carries over from the stamps file on a re-install |
| Code r1, security r1 | `scripts/consumer.py` | Uninstall deletes `aek.yaml` with any human lines in it, and drops the stamp of a kept copy |
| Code r1 | `scripts/consumer.py` | Install returns 0 when the settings file is skipped; a Phase 10 `kit_revision` line is not migrated; a corrupt stamps file is treated as empty |

## Residual risks

1. `--consumer-check` runs from a workflow the pull request controls; required code-owner review of `.github/**`, `.claude/**`, `aek.yaml` and `aek.copies.json` stays the control.
2. A consumer that edits a copied file, including adding package registries to `allowedDomains`, fails the check until a human resolves it.
3. The plugin channel is compared as data; the real marketplace install waits for the final release gate.
4. A rollback to a revision before this phase gets a CI template that reads the old `kit_revision` key.

## Exit decision

Under the owner's standing decision of 2026-11-17 ("Yes, merge each phase") and "Apply all phases" (2026-11-18), Phase 11 is merged to `main` after its review.
