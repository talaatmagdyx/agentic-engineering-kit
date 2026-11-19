# Phase 11 — Consumer bootstrap, pin and rollback

- **Status:** closed (`docs/phase-11/REVIEW.md`); this line read "in progress" until 2026-11-20. Started 2026-11-18 under the owner's standing decision for Phases 08 to 12 (`docs/phase-08/PHASE.md`, "Owner decisions"), and the owner's "Apply all phases" (2026-11-18).
- **Branch:** `phase-11-consumer`, from `main` at `3153ca9`.
- **Design:** ADR-009 (one pinned revision, two channels) and `docs/09`, "Adoption model".

## Plan

| ID | Deliverable | Exit evidence |
|---|---|---|
| B11-4 | `scripts/consumer.py`, through `verify.py --install REV` (the same command upgrades and rolls back): renders the kit's templates at revision REV (read from the kit's git objects, never its working tree) into the consumer: `.claude/settings.json` and `.github/workflows/aek-verify.yml`. It writes `aek.yaml` with `aek_revision` and `profile`, never `adoption_grade`. Each copy is stamped in `aek.copies.json` with the revision, the template's path and its SHA-256, and the copy's SHA-256. A file that already exists and is not a stamped copy is skipped and reported | Unit fixtures; an existing file is untouched and reported |
| B11-1 | `verify.py --consumer-check --target DIR`: fails when `aek.yaml`'s `aek_revision` and the marketplace `ref` in `.claude/settings.json` differ, or a copy is not byte for byte what the kit's template renders at that revision (round 1 changed this from comparing with the stamps, which the pull request controls). The CI template runs it | In a throwaway repository, after an install both channels report the same SHA |
| B11-2 | `--install REV` with a newer SHA replaces each unmodified stamped copy with the template at REV and reports a modified one; rollback is an upgrade to the earlier SHA | Upgrade and rollback recorded; the upgrade pull request is checked against the base branch's revision; a channel mismatch fails and a modified copy is reported; a first-adoption pull request runs no kit gate and is marked for human review |
| B11-3 | `verify.py --uninstall --target DIR` removes the manifest, the stamps and each unmodified stamped copy, and reports a modified one | The application's tests pass before the install and after the uninstall |

`probes/consumer_probe.py` runs B11-1 to B11-4 end to end in a throwaway repository.

## Expected outcomes, written before any run

The probe builds a throwaway consumer: a git repository with one module and one passing `unittest` test, plus an existing `.github/workflows/aek-verify.yml` it wrote itself. R1 is `main` at `3153ca9`, R2 is this phase's head.

| Step | Action | Expected outcome |
|---|---|---|
| P1 | Run the application's tests | Pass |
| P2 | `--install R1` | `.claude/settings.json` is written with `ref` R1; the existing workflow is untouched and reported as skipped; `aek.yaml` has `aek_revision: R1` and no `adoption_grade` |
| P3 | `--consumer-check` | Pass: both channels report R1 (B11-1) |
| P4 | Remove the probe's workflow, `--install R1` again | The workflow is now written and stamped; the stamped settings file is left as it is |
| P5 | Edit the settings file's `ref` to another SHA, `--consumer-check` | Fail: the channels differ and the settings copy has drifted. Then restore it |
| P6 | Commit R1 on `main`; on a branch edit the stamped workflow, then `--install R2` | The settings file and `aek.yaml` move to R2; the edited workflow is reported as modified and left as it is; `--consumer-check` fails on that drift. Restore the workflow from R1's template and upgrade again: pass with R2 (upgrade) |
| P7 | Run the template's "Kit revision and task from the base branch" step on the upgrade branch against `main` | It reads R1 from the base, not R2 from the pull request |
| P8 | `--install R1` | Every copy and both channels return to R1; `--consumer-check` passes (rollback) |
| P9 | The same step against a base with no `aek.yaml` | Exits non-zero with "first adoption needs human review", before any kit gate |
| P10 | `--uninstall`, then the application's tests | Kit files gone, the application's files unchanged, tests pass |

Any difference fails the phase item it belongs to.

## Expected outcomes for run 2, written before it

Round 1 of the review found that the rendered workflow named the owner wrongly (`KIT_acme/...`), that `--uninstall` acted on any path the stamps file named, and that the check trusted the stamps. Run 1 is kept but superseded. Run 2 is the same probe, with R1 `3153ca9` and R2 the fixed head, and two changes to the expectations:

| Step | Changed expectation |
|---|---|
| P3 | Fail, and only on the workflow: the consumer's own file is "not the kit's copy". The channels agree on R1 |
| P4 | As before, and the written workflow checks out `acme/agentic-engineering-kit`; `--consumer-check` now passes |

Every other step as in run 1.

## Run 2 outcome and expectations for run 3, written before it

Run 2 (`consumer-run-2.json`, R2 `ec48fae`) matched nine steps. P5 shows DIFF: the check failed on the channel mismatch and on the changed settings file, as expected, but the probe's test still looked for run 1's message ("changed since it was copied"), which the round 1 fix replaced with "not the kit's copy". Run 3 changes only that string in the probe; the expectations are those of run 2.

## Evidence

Run 3, the judged run: `python3 -I probes/consumer_probe.py <work> 3153ca9 ec48fae` on 2026-11-18, with the probe at `31ddead`; evidence in `consumer-run-3.json` beside this file. All ten steps match. Runs 1 and 2 are kept beside it and superseded.

| Item | Evidence | State |
|---|---|---|
| B11-4 | `scripts/consumer.py`, `tests/test_consumer.py`: an existing file is untouched, reported and not stamped (also P2), and fails the check as the consumer's own; the rendered files name the owner and keep no placeholder; stamps naming paths outside the kit's copies are ignored, so uninstall leaves a file outside the target; rewriting or deleting a stamp does not hide a changed copy; a symlinked `.claude` is blocked and nothing is written through it; a bad revision or owner is blocked; `aek.yaml` gets no grade | Done |
| B11-1 | P2 to P4: after `--install 3153ca9` the check fails only on the consumer's own workflow; once the kit's copy is written (checking out `acme/agentic-engineering-kit`) it reads "both channels name 3153ca9…"; P5: a changed `ref` fails as a channel mismatch and a drifted copy | Done; the Claude channel is compared as data |
| B11-2 | P6: the upgrade to `ec48fae` moved the settings file and `aek.yaml`, reported the locally edited workflow and left it, and the check failed until it was restored; P7: on the upgrade branch the template's base step read `3153ca9` from `main`, not the pull request's `ec48fae`; P8: the rollback to `3153ca9` put every copy back byte for byte; P9: with no `aek.yaml` on the base the step exited 1 with "first adoption needs human review", before any kit gate | Done |
| B11-3 | P10: `--uninstall` removed the two copies, `aek.copies.json` and `aek.yaml`; `calc.py` and `test_calc.py` were left, and their test passed before the install and after the uninstall | Done |

## Deviations

- **The manifest key is `aek_revision`, as approved** (`docs/09`, Phase 01). Phase 10 shipped `kit_revision` in `scripts/ci_checks.py` and the CI template; this phase renames it.
- **The Claude channel is compared as data.** `--consumer-check` reads the marketplace `ref` from `.claude/settings.json`; it does not install the plugin. The real marketplace install check waits for the final release gate (Phase 04's deferred item).
- **The CI template's first run on GitHub needs a consumer repository there**, which is an account change left to the owner; P7 and P9 run its shell step locally.
- **A rollback to a revision before this phase gets that revision's CI template**, which reads the old key `kit_revision` and so fails on a manifest with `aek_revision`. P8 rolls back to `3153ca9` and checks the files and channels, not that CI run. Roll back no further than this phase's merge.
- **A consumer that edits a copied file fails `--consumer-check`** until a human resolves it, as ADR-009 says of drift. `docs/09` asks the consumer to add its package registries to the settings file's `allowedDomains`, so that edit fails the check too; it stays for a human to resolve, with no merge tool (DC-13).
- **`--consumer-check` runs from a workflow file the pull request controls**, so the pull request can delete the step; it is defence in depth behind required code-owner review of `.github/**`, `.claude/**` and `aek.copies.json`.
