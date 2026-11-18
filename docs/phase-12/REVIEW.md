# Phase 12 — Review outcome

- **Approved commit:** `dacc237`, approved by both reviewers in round 3 on 2026-11-18.
- **Rule for this phase:** at most three review rounds (owner decision, 2026-11-17, `docs/phase-08/PHASE.md`).
- **This file** is added after approval and changes no reviewed file.
- **Simplifier pass:** folded into the code reviewer's brief.

## Rounds

| Round | Commit | Code and fidelity | Security | Findings that led to the next round |
|---|---|---|---|---|
| 1 | `8246e49` | request changes | request changes | Medium: the portability report claimed upgrade carried over though only install and the check ran; it cited a release list that did not exist; task 8's baseline was a fixed value counted as measured; the golden-task table named no enforcement layer and read as enforced stops; the report did not state the security effect of fixing P1 to P3 |
| 2 | `11ad065` | request changes | request changes | Medium (both reviewers): the release gate's acceptance paragraph overstated `docs/13`'s criteria and did not say the repository is advisory grade, so beta |
| 3 | `dacc237` | **approve** | **approve** | None |

**Reviewer re-runs.** In round 1 the code reviewer re-ran both probes at `8246e49`: the golden baseline gave seven of seven matches and the portability probe the same Q1 to Q3 table as recorded. They also confirmed the P1 to P3 diagnoses by hand (OSV-Scanner found 0 packages and exited 128; pytest passed without `-o pythonpath=<target>`; basedpyright reported `reportAny` on the planted line).

## Deferred low-severity notes

| From | File | Note |
|---|---|---|
| Security r3 | `docs/RELEASE-GATE.md` | The credential-read gap is not named: `denyRead` covers `~/.ssh`, `~/.aws`, `~/.config/gh` and `~/.gnupg` only; `~/.kube` and other credential stores, environment variables and a repository's `.env` stay readable (B10-4) |
| Security r3 | `docs/RELEASE-GATE.md` | "Each phase's judged run matched" is the author's judgement, not an evaluator's |
| Code r3 | `docs/RELEASE-GATE.md` | "Earlier runs … kept and marked not judged" is loose: Phase 05's earlier evidence was not kept, and Phase 09's run 3 was replaced; task 2 has a kit-side measurement only, so "no baseline-versus-kit measurement" is the exact wording |
| Code r1 | `probes/golden_baseline.py` | Tasks 8 and 10 call library functions, not the `--check-ledger` and `--risk-floor` flags (stated in PHASE.md); the control's result is not written to the evidence |
| Code r1 | `probes/portability_probe.py` | Q3's notes are not saved, so the `reportAny` diagnosis rests on the reviewer's re-run |
| Security r1 | both probes | Their git calls lack the hook and signing flags; the work directory is not checked to be empty; evidence redaction covers only the work and kit paths |
| Security r2 | `docs/RELEASE-GATE.md` K1, K2 | A `src/` fix must apply the shadowing block to every folder put on the path, and `src/` must resolve inside the target; K2 does not say how the new status counts in `verify` |

## Residual risks

1. The kit is beta: advisory grade, the enforced grade unproven on any host, interim R3 for Medium-risk work (`docs/RELEASE-GATE.md`).
2. The golden-task results are gates detecting fixtures locally, not enforced stops; four model-judged tasks are unmeasured.
3. The Python profile does not yet support a `src` layout or a dependency-free lock (K1, K2).

## Exit decision

Under the owner's standing decision of 2026-11-17 ("Yes, merge each phase") and "Apply all phases" (2026-11-18), Phase 12 is merged to `main` after its review. This is the last planned phase; what remains is in `docs/RELEASE-GATE.md`.
