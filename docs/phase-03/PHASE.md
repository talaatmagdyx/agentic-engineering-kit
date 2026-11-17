# Phase 03 — Portable skills contract and validation

- **Status:** in progress. Started 2026-11-17 on the owner's instruction "Yes".
- **Branch:** `phase-03-skills`, from `main` at `482a0ea`.
- **Repository grade:** advisory (`aek.yaml`). The owner's own account is used; the agent identity is still deferred.

## Entry gate and dependencies

- Phase 02 closed by the owner on 2026-11-17 (`docs/phase-02/REVIEW.md`); `main` fast-forwarded to `482a0ea`, CI passed on it.
- Backlog items B03-1 to B03-4 (`docs/phase-00/BACKLOG.md`).

## Re-check of RESEARCH 7.8 and unknown U6 (B03-1)

Done on 2026-11-17 with `gh api` and the PyPI JSON API.

- `skills-ref` at the pinned commit `83021e2` is version 0.1.0, Apache-2.0, with dependencies `click>=8.0` and `strictyaml>=1.7.3` and one entry point, `skills-ref`.
- **U6 is answered: the PyPI package is not used.** PyPI's `skills-ref` 0.1.1 (uploaded 2026-01-10) names `github.com/anthropics/agentskills` as its repository, and that repository returns "Not Found". Its source cannot be traced, so the kit installs `skills-ref` from the git subdirectory at `83021e2` instead, and `uv.lock` pins the exact versions of its two dependencies.

## Contract the lint enforces

`docs/03` requires these as body headings; the lint checks them by exact name, at level two:

`## When to invoke`, `## Inputs`, `## Preconditions`, `## Steps`, `## Expected artifacts`, `## Failure modes`, `## Permissions`.

Frontmatter may use only the six standard keys: `name`, `description`, `license`, `compatibility`, `metadata`, `allowed-tools`. Fixtures live in `evals/` beside `SKILL.md`.

## Risk acceptances

Each entry is a `risk_accepted` approval under the security exception process (`docs/07`). It is L1: the agent can write this file and can reach the owner's credential, the interim reviewer loads the owner's user-level hooks and plugins, and the owner's approval is self-review of work the owner directed.

**All three entries were confirmed by the owner on 2026-11-17** (see the confirmation column for the exact words).

| Item | Risk | Scope | Expiry | Mitigating control | Owner confirmation |
|---|---|---|---|---|---|
| B03-1 | A new third-party package becomes part of the gate | Add `skills-ref` from the git subdirectory at `83021e2` to the dev group in `pyproject.toml`, `uv.lock`, and its entry in `third-party.lock.toml`; no other dependency | When B03-1 merges, or 2026-12-31 | Pinned by full commit SHA; dependencies pinned by `uv.lock`; runs only in CI or the sandbox; interim R3 review | Confirmed 2026-11-17: "Please start", given after the owner chose to edit the entries first and then left them unchanged; read by the agent as confirmation as drafted |
| B03-2 | The lint decides which skills are valid; a weak one passes broken skills | New skill checks in `scripts/verify.py`: run `skills-ref validate` on each skill, and the kit lint for headings and frontmatter keys | When B03-2 merges, or 2026-12-31 | Each check has a failing fixture; interim R3 review | Confirmed 2026-11-17: "Please start", given after the owner chose to edit the entries first and then left them unchanged; read by the agent as confirmation as drafted |
| B03-3 | Fixtures that do not fail for the stated reason would hide a broken check | Four invalid skill fixtures under `tests/fixtures/` and their tests | When B03-3 merges, or 2026-12-31 | Each test asserts the exact failure message; interim R3 review | Confirmed 2026-11-17: "Please start", given after the owner chose to edit the entries first and then left them unchanged; read by the agent as confirmation as drafted |

B03-4 changes two skills in `skills/`, which are kit content, not CI configuration, policy or gate definitions. It is Medium risk: no risk acceptance is needed, and it gets the interim R3 review (`docs/08`).

## Exit criteria

| Item | State |
|---|---|
| B03-1 | Re-check and U6 done; pin not started |
| B03-2 to B03-4 | Not started |
| Review | Not started |
| Human approval | Pending |
