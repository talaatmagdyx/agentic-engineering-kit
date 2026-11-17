# Phase 02 — Repository foundation

- **Status:** in progress. Started 2026-11-17 on the owner's instruction "Yes start phase 2".
- **Branch:** `phase-02-foundation`, from `phase-01-requirements` at `419aaf0`.
- **Repository:** `talaatmagdyx/agentic-engineering-kit`, private, GitHub Free, created on 2026-11-17 at the owner's request. Adoption grade: **advisory** (owner decision, Phase 01 exit item 2).

## Entry gate and dependencies

- Phase 01 closed by the owner on 2026-11-17 (`docs/phase-01/REVIEW.md`).
- Backlog items B02-1 to B02-9 (`docs/phase-00/BACKLOG.md`).

## Order

1. **B02-1**, licence and project files. Low risk; done in `25e34df`.
2. **B02-8**, the agent identity: a machine account (owner decision, 2026-11-17). The owner creates it; nothing High-risk starts before it exists.
3. **B02-2 to B02-7**, the High-risk items, each on its own branch and pull request, each after its risk acceptance below is confirmed.
4. **B02-9**, verify the identity's limits after B02-6. On GitHub Free this records that they cannot be shown.

## Scope

B02-1 to B02-9 only. No skills, profiles, adapter plugin or consumer templates.

## Risk acceptances

Each entry is a `risk_accepted` approval under the security exception process (`docs/07`). It is L1: the agent can write this file and can reach the owner's credential, the interim reviewer loads the owner's user-level hooks and plugins, and the owner's approval is self-review of work the owner directed.

**All six entries were confirmed by the owner on 2026-11-17.** A task still starts only after the agent identity (B02-8) exists.

| Item | Risk | Scope | Expiry | Mitigating control | Owner confirmation |
|---|---|---|---|---|---|
| B02-2 | An import in `CLAUDE.md` changes which policy every agent session loads | One line added to `CLAUDE.md` | When B02-2 merges, or 2026-12-31 | Diff limited to that line; interim R3 review; fresh session shows `AGENTS.md` loaded | Confirmed 2026-11-17: "Confirm all six as drafted" |
| B02-3 | A lint configuration decides what passes; a weak one hides defects | New lint configuration and fixtures; no change to existing docs except fixes the lint requires | When B02-3 merges, or 2026-12-31 | Failing fixture must be rejected; interim R3 review | Confirmed 2026-11-17: "Confirm all six as drafted" |
| B02-4 | CI configuration runs code on GitHub's runners and can be widened by any later push | One workflow file and the first `verify` entry point | When B02-4 merges, or 2026-12-31 | No secrets in CI; actions pinned by full SHA; actionlint and zizmor clean; interim R3 review | Confirmed 2026-11-17: "Confirm all six as drafted" |
| B02-5 | The lock file decides which third-party code is trusted | New lock file with the pins already recorded in Phases 00 and 01 | When B02-5 merges, or 2026-12-31 | Every pin is a full SHA or digest copied from the research records; `verify` rejects a malformed fixture; interim R3 review | Confirmed 2026-11-17: "Confirm all six as drafted" |
| B02-6 | Repository settings and the grade declaration change what the host enforces | Declare `adoption_grade: advisory` in `aek.yaml`; record that GitHub Free offers no branch protection | When B02-6 merges, or 2026-12-31 | Only the declaration is changed; no repository setting is weakened; interim R3 review | Confirmed 2026-11-17: "Confirm all six as drafted" |
| B02-7 | Agent settings decide what the agent may do on this repository | New `.claude/settings.json` with the sandbox recipe and auto and bypass modes disabled | When B02-7 merges, or 2026-12-31 | Settings only tighten; an unsandboxed retry is refused and a session does not start in auto mode; interim R3 review | Confirmed 2026-11-17: "Confirm all six as drafted" |

## Exit criteria

| Item | State |
|---|---|
| B02-1 | Done, `25e34df` |
| B02-2 to B02-9 | Not started |
| Review | Not started |
| Human approval | Pending |
