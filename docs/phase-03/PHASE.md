# Phase 03 — Portable skills contract and validation

- **Status:** closed (`docs/phase-03/REVIEW.md`); this line read "in progress" until 2026-11-20. Started 2026-11-17 on the owner's instruction "Yes".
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
| B03-3 | Fixtures that do not fail for the stated reason would hide a broken check | Four invalid skill fixtures under `tests/fixtures/` and their tests | When B03-3 merges, or 2026-12-31 | Each test asserts the failure message: exactly for the kit lint, by its key phrase for `skills-ref`, whose wording is upstream's; interim R3 review | Confirmed 2026-11-17: "Please start", given after the owner chose to edit the entries first and then left them unchanged; read by the agent as confirmation as drafted |

B03-4 changes the skills in `skills/` (all four, by owner decision below), which are kit content, not CI configuration, policy or gate definitions. It is Medium risk: no risk acceptance is needed, and it gets the interim R3 review (`docs/08`).

## Owner decisions during Phase 03

| Date | Question | Answer |
|---|---|---|
| 2026-11-17 | Start Phase 03? | "Yes" |
| 2026-11-17 | How to confirm the risk acceptances? | "I'll edit them first", then "Please start" with the file unchanged; read as confirmation as drafted |
| 2026-11-17 | The skill check fails all four skills, but B03-4 upgrades two. What about the other two? | "Upgrade all four now" |

## Exit criteria

| Item | Commit | Exit evidence | State |
|---|---|---|---|
| B03-1 | `b28238b` | `skills-ref` 0.1.0 installed from `agentskills/agentskills` at `83021e2` (`uv.lock` records the commit); `uv run skills-ref validate` reports all four skills valid. U6 answered above | Done |
| B03-2 | `ffb94bb` | `scripts/verify.py` runs `skills-ref validate` and the kit lint on every skill; `PASS skills` on the tree | Done |
| B03-3 | `3b44333` | `uv run python -P -m unittest discover -s tests`: each invalid fixture fails for its stated reason, the clean skill fixture passes, a missing `skills/` fails; 24 tests OK | Done |
| B03-4 | `6ccf34c` | All four skills meet the contract and pass both validators | Done |
| Review | — | Rounds 1 to 4 returned "request changes" from at least one reviewer; fixed in `0a0acba`, `20dcef9`, `fd78b0a`, `60a6e8e` and the round-4 fix commit | In progress |
| Human approval | — | — | Pending |

Deviations from the item text, for the reviewers:

- **B03-1 also added a two-week rule to `pyproject.toml`** (`exclude-newer = "2026-11-03T00:00:00Z"`), because `skills-ref` pulled in `click` 8.5.1, uploaded eleven days earlier; the rule moved `click` to 8.5.0. `exclude-newer` limits only what `uv lock` resolves: a hand-edited `uv.lock` would still install a newer package (reproduced by the round-1 security reviewer). So two more checks were added. `verify` reads the dates and sources `uv.lock` records: it fails on a registry package uploaded after the cutoff or with no upload date, on a registry other than PyPI or files served from anywhere but `files.pythonhosted.org`, on any source other than PyPI, a pinned git repository or the project itself, and on a git source that differs from its full-SHA pin in `third-party.lock.toml`. Because those dates are what the lock claims about itself, a forged date passes this check (round-2 security reviewer). CI therefore also re-resolves the lock under the same cutoff (`uv lock --upgrade`) before installing anything from it, and fails if `git diff --exit-code -- uv.lock` shows any change. The result is judged by git, not by matching uv's output, because a repository file can inject text into uv's warnings (round-4 security reviewer). Because the local check admits only PyPI, that compares against PyPI's real dates. A pull request that adds another package index in `pyproject.toml` fails the local check (round-3 security reviewer). A pull request that moves the cutoff later in both `pyproject.toml` and `uv.lock` is visible only in the diff. Git sources have no upload date: the `skills-ref` commit `83021e2` is dated 2026-11-04, one day after the cutoff and thirteen days before it was pinned. The date must be moved forward deliberately. None of this was in the B03-1 risk-acceptance scope ("no other dependency"); it is put to the owner at the exit.
- `skills-ref` brought three new packages: `strictyaml` 1.7.3 (MIT, 2023-03-10), `python-dateutil` 4.0.0 (BSD-3-Clause, 2026-11-01) and `tzdata` 2026.6 (Apache-2.0, 2026-10-28), besides `click` 8.5.0 (BSD-3-Clause).
- **B03-4 upgraded four skills, not two**, by owner decision. `context7-research` and `independent-review` will be revisited in Phases 05 and 09.
- `context7-research` now also names `WebFetch` of official upstream documentation in its permissions, limited by `WebFetch` domain rules (L2); its steps already required it (round-2 security reviewer).
- The heading check does not model HTML blocks: a heading directly after `<div>` or inside `<pre>` still counts (round-3 reviewer, low).
- The heading check reads code fences by CommonMark's rules (up to three spaces of indent; a closing fence of the same character, at least as long) and drops HTML comments, including an unclosed one. Times in `uv.lock` are compared as dates, not as text, so a sub-second upload after the cutoff is caught.
- B03-3 has twelve invalid fixtures, not four: also no `evals/` folder, an `evals/` folder with only `.gitkeep`, headings hidden in a plain, nested, tilde or indented fence or an unclosed comment, and a required heading at level three. It also added a valid skill, a `uv.lock` and a too-new `uv.lock` fixture, and tests that the repository's own skills and lock pass.
- Commit `ffb94bb` (B03-2) fails one test on its own, because the clean fixture gets its skill only in `3b44333` (B03-3). Every later commit passes.
- The kit lint requires the headings by exact name at level two; `docs/03` lists them as prose. The exact names are in "Contract the lint enforces" above.
