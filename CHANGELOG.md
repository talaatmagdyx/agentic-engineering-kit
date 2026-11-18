# Changelog

The kit has no release yet. Each entry is a completed phase; commit SHAs refer to this repository.

## 0.2.0 — proposed, not tagged (2026-11-18)

Hardening after the first consumer adoption. Audit and plan: `docs/hardening/K01-AUDIT.md`; evidence and what is not yet proven: `docs/hardening/RELEASE-PROPOSAL.md`. The kit stays beta. The plugin manifest is 0.5.0: its version only ever goes up, and it was 0.4.0.

- **Tools (H06):** the profile's `PATH` tools are pinned in `profiles/python/tools.toml`; another version is `blocked`. `verify.py --preflight` reports what is installed and installs nothing. A lock with no third-party package gets the status `nothing_to_audit` (release gate K2). The kit's tests that run the real scanners fail without them, saying what to install; a workstation may set `AEK_ALLOW_SKIP=1`.
- **Layout (H05):** the Python profile supports a `src` layout (release gate K1). A project with a package at its top level is treated as before; `sitecustomize` and `usercustomize` are now blocked as shadowing modules, and import-linter output with no contract count is `blocked`. New reference service `examples/python-service-src`.
- **Roles (H02):** read-only `reliability-reviewer` and `performance-reviewer` (ADR-013).
- **Skills (H03):** `tdd-implementation`, `requirements-analysis`, and `templates/REQUIREMENTS.md` (ADR-014).
- **CI (H04):** `verify.py --ci` is the one command both CI stubs run. New `templates/ci/bitbucket-pipelines.yml` and `--install --host bitbucket`. Not yet run on Bitbucket.
- **Adoption (H07):** a consumer may append exact host names to `sandbox.network.allowedDomains` in its copied settings, byte for byte otherwise the kit's copy; a host new to the base branch fails its own pull request once (release gate K5, ADR-015). A grade checklist in `docs/09`. The settings template also denies edits of `aek.copies.json`.
- **Hardening found in review:** the kit declares itself a uv workspace root; the CI stubs name the base branch by its full ref and no longer leave a token in the environment of the pull request's tests.
- **Probe:** the deny fixtures cover every reviewer role and a folder beside the repository, and write a summary.

**Migration.** A workstation whose Gitleaks or OSV-Scanner is not the pinned version is now `blocked`: run `--preflight`. A pull request that upgrades a consumer from a revision before 0.2.0 fails its own check once (the new stub calls `--ci`, which the old kit lacks) and needs human review; so does any later upgrade that moves a scanner pin (`docs/09`). A Bitbucket consumer cannot be rolled back below 0.2.0. Hosts added to the allowed domains must be removed before a rollback below 0.2.0. A top-level `sitecustomize.py` or `usercustomize.py` now blocks the import and test gates. Evidence files may carry the new status `nothing_to_audit`.

## Phases 03 to 12 (2026-11-17 to 2026-11-18)

Not itemised here; each phase's record and review outcome are in its folder under `docs/` (`PHASE.md` and `REVIEW.md`), and what they left open is in `docs/RELEASE-GATE.md`.

## Unreleased

### Phase 02 — Repository foundation (2026-11-17)

- Added `LICENSE` (Apache-2.0), `SECURITY.md`, `CONTRIBUTING.md` and this file.
- Added `scripts/verify.py` with seven checks, the `verify` CI workflow, `third-party.lock.toml`, `aek.yaml` (advisory grade) and strict agent settings.
- Approved by the owner on 2026-11-17 after seven independent review rounds. Approved commit `a124cdf`; exit record `docs/phase-02/REVIEW.md`. Agent identity (B02-8, B02-9) deferred.

### Phase 01 — Requirements, boundaries and threat model (2026-11-17)

- Applied the 20 approved design corrections to the specification; added ADR-008 to ADR-011.
- Approved by the owner on 2026-11-17 after six independent review rounds. Approved commit `b0038b1`; exit record `docs/phase-01/REVIEW.md`.

### Phase 00 — Research (2026-11-16)

- Findings report, design corrections and backlog in `docs/phase-00/`.

### Baseline (2026-11-16)

- Specification version 0.1.0-design, commit `d2ee533`.
