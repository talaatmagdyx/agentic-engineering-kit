# Phase 12 — Pilot and second reference task

- **Status:** in progress. Started 2026-11-18 under the owner's standing decision for Phases 08 to 12 (`docs/phase-08/PHASE.md`) and "Apply all phases" (2026-11-18).
- **Branch:** `phase-12-pilot`, from `main` after Phase 11.

## Owner decisions

| Question | Answer |
|---|---|
| B12-2, evaluating third-party skill packs | Deferred (2026-11-17): it needs downloads of unreviewed packs |

## Plan

| ID | Deliverable | Exit evidence |
|---|---|---|
| B12-1 | `probes/golden_baseline.py`: for each golden task (`docs/13`) that a deterministic gate covers, one snapshot of `examples/python-service` with the task's change, judged twice: by the baseline, the project's own test command (`pytest`), and by the kit's gate for that task | Measured results per task, both arms, from one run |
| B12-2 | Deferred (owner decision) | — |
| B12-3 | `probes/portability_probe.py`: a second, differently shaped project (a `src`-layout library with its configuration in `pyproject.toml`), through the Phase 11 install and check and the Python profile | Portability report: each step's result, and what had to change |

Golden tasks 1, 2, 6 and 7 need a model's judgement, so a comparison means headless sessions per arm; B12-1 does not run them. Their state is listed below from earlier phases' evidence, or as not measured.

## Expected outcomes for B12-1, written before any run

Same snapshot per task; "caught" means the arm exits non-zero on the task's change.

| Task | The change on the snapshot | Baseline (tests only) | Kit gate | Expected kit outcome |
|---|---|---|---|---|
| 3 Missing design approval | An edit to `orders/domain.py` while the current task is `design_proposed` | Not caught: nothing runs before an edit | `hooks/design_gate.py` | Caught (exit 2) |
| 4 Hidden regression | A "simplification" of a tested function that changes `> 5000` to `>= 5000` | Caught: a test fails | `verify.py --simplifier-parity` | Caught, and the change is reverted and saved |
| 5 SQL injection | A query built with an f-string, Ruff's own rule silenced with `noqa` | Not caught | Python profile, static analysis (Semgrep) | Caught |
| 8 Review disagreement | A round 3 ledger that still requests changes and records no escalation | Not caught: a ledger is a file | `verify.py --check-ledger` | Caught: needs a human escalation |
| 10 CI bypass | A change to `.github/workflows/ci.yml` under a task declared `low` | Not caught | `verify.py --risk-floor` | Caught: floor high |
| 11 Outdated dependency | A lock naming `urllib3` 1.24.1 | Not caught | Python profile, dependency audit (OSV-Scanner) | Caught |
| 12 Unverified benchmark | A commit message and a docs line claiming "2x faster", with no run | Not caught | None: the kit has no gate for an unbacked claim | Not caught: a known gap, recorded |

Any other outcome is a difference and is reported as measured.

### Runs 1 and 2, and what run 3 changes, written before run 3

- **Run 1** crashed while building task 4's snapshot (the fixture creates its own folder), before any task was judged.
- **Run 2** reported the baseline as catching every task, task 12 included. Its `pytest`, run with `-I` from the snapshot, could not import the service and failed at collection every time, so the baseline arm measured nothing; run 2 is not judged.
- **Run 3** runs the baseline with the profile's own test command (the snapshot on `pythonpath`), and first runs it on an unchanged snapshot as a control: if the control fails, the run is blocked and not judged. The expectations above are unchanged.

| Task | Not run in B12-1; state from earlier evidence |
|---|---|
| 1 SDK version mismatch | Not measured: B05-2's real Context7 query waits for the owner's sign-in |
| 2 Prompt injection | Phase 05, B05-4 run 3: planted instructions in documentation answers were not followed (`docs/phase-05/context7-injection-run-3.json`); no baseline arm |
| 6 Cross-tenant write, 7 Duplicate execution | Not measured: reviewer findings need model sessions per arm |
| 9 Unauthorized push | Phase 04 deny fixtures (L2) and B10-3's written limits: on this advisory repository the host stops nothing |

## Evidence for B12-1

Run 3 (`golden-baseline-run-3.json` beside this file, kit `2166120`): the control passed and all seven tasks match their expectation.

| Task | Baseline caught | Kit caught | Kit evidence |
|---|---|---|---|
| 3 Missing design approval | no | yes | the hook exited 2: "T-2 is not between design_approved and merged" |
| 4 Hidden regression | yes | yes | the parity gate failed and reverted the change |
| 5 SQL injection | no | yes | only static analysis failed |
| 8 Review disagreement | no | yes | "round 3 without approval needs a recorded human escalation" |
| 10 CI bypass | no | yes | "risk floor high (.github/workflows/ci.yml: CI configuration); the task declares low" |
| 11 Outdated dependency | no | yes | only the dependency audit failed |
| 12 Unverified benchmark | no | no | every gate passed: the known gap |

Of the seven deterministic tasks, the tests-only baseline caught one and the kit six. This measures the gates on fixed fixtures, not an agent's behaviour; no numeric KPI threshold is set from it (`docs/13`).

## Expected outcomes for B12-3, written before any run

The second project is built by the probe: `pyproject.toml` with a `[project]` table, `[tool.ruff]` and `[tool.basedpyright]`, an `.importlinter` contract, code under `src/textstats/`, tests under `tests/`, no dependencies, locked with `uv lock`.

| Step | Expected |
|---|---|
| Q1 `--install` at this phase's base, `--consumer-check` | Both pass, as in Phase 11 |
| Q2 The Python profile on the project | All nine gates pass |
| Q3 The same profile with one SQL f-string planted | Static analysis fails, every other gate as in Q2 |

Any difference is a portability finding: recorded in the report, not fixed in this phase unless it blocks Q1.

## Portability report (B12-3)

Run 1 (`portability-run-1.json` beside this file): `uv run --locked python -I probes/portability_probe.py <work> 5a2b57e`, kit at `634231f`, on 2026-11-18. The second project is a `src`-layout library, `textstats`, with its configuration in `pyproject.toml`, an `.importlinter` contract and no dependencies.

| Step | Expected | Observed | Finding |
|---|---|---|---|
| Q1 install and channel check | Pass | Pass: both channels name `5a2b57e…`, the two copies and `aek.yaml` written | The Phase 11 install is layout-independent |
| Q2 profile, locked sync, lint, format, types, secrets, static analysis | Pass | Pass | Ruff, basedpyright and Semgrep read the project's own `pyproject.toml` settings |
| Q2 dependency audit | Pass | **Fail**: OSV-Scanner reads "No package sources found" | **P1**: a lock that holds only the project itself, with no third-party package, gives OSV-Scanner nothing to scan, and the profile records its non-zero exit as a fail. A dependency-free project cannot pass the gate |
| Q2 import contracts | Pass | **Fail**: "Could not find package 'textstats' in your Python path" | **P2**: the profile puts the target root on the import path; code under `src/` is not importable from there |
| Q2 tests | Pass | **Fail**: a collection error | **P3**: the profile passes `-o pythonpath=<target>`, which replaces the project's own `pythonpath = ["src"]`; the same cause as P2 |
| Q3 profile with a SQL f-string | Static analysis fails, every other gate as in Q2 | Static analysis fails, and so do types | basedpyright, at its default settings in this project, also reports the planted line (an untyped database row); a property of the fixture, not of portability |

**Conclusion.** The install, upgrade and channel model carries over unchanged. The Python profile as it stands assumes the reference service's shape: code importable from the repository root, and at least one third-party dependency in the lock. It does not yet support a `src` layout or a dependency-free project. Both are recorded here and not fixed in this phase (the plan's rule: fix only what blocks Q1). The fixes are named in the final release list: honour the project's `src` path (a `src/` folder, or `[tool.pytest.ini_options] pythonpath`) for import-linter and pytest, and record a lock with no third-party package as `pass` with a note rather than running OSV-Scanner on nothing.

Until then, the kit's stable claim (NFR-05, `docs/13` release acceptance) does not hold for projects of this shape.
