# TASK-0001 — Sample: print a summary line from `scripts/verify.py`

A sample dossier for Phase 06 (B06-2, B06-3). It stays in `design_proposed` with no approval entry, so the design gate keeps implementation blocked. It is not meant to be implemented.

- State: design_proposed (see `STATE.json`)
- Owner: project owner
- Risk: low
- Repository / base SHA: this repository, `main` at `2eac874`
- Business value: one line saying how many checks passed makes CI logs easier to scan
- Problem and non-goals: `verify.py` prints one line per check and no total. Not in scope: changing any check or its exit code
- Verified facts and citations: `scripts/verify.py`, `run()` prints `PASS` or `FAIL` per check and returns 1 if any failed
- Acceptance criteria (testable): after the per-check lines, `verify.py` prints `N of M checks passed`; the exit code is unchanged
- Design/ADRs: `DESIGN.md`; no ADR needed
- Allowed files and tools: `scripts/verify.py`, `tests/test_verify.py`
- Forbidden changes: any check's logic, the workflow, the settings template
- Dependencies: none
- Approval evidence: none yet; `design_approved` is not recorded
- Implementation and tests: not started
- Reproduction commands: `uv run --locked python -I scripts/verify.py`
- Evidence files: none yet
- Open findings and disposition: none
- Next action: wait for design approval
