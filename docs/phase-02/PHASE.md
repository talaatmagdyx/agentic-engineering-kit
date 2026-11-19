# Phase 02 — Repository foundation

- **Status:** closed (`docs/phase-02/REVIEW.md`); this line read "in progress" until 2026-11-20. Started 2026-11-17 on the owner's instruction "Yes start phase 2".
- **Branch:** `phase-02-foundation`, from `phase-01-requirements` at `419aaf0`.
- **Repository:** `talaatmagdyx/agentic-engineering-kit`, private, GitHub Free, created on 2026-11-17 at the owner's request. Adoption grade: **advisory** (owner decision, Phase 01 exit item 2).

## Entry gate and dependencies

- Phase 01 closed by the owner on 2026-11-17 (`docs/phase-01/REVIEW.md`).
- Backlog items B02-1 to B02-9 (`docs/phase-00/BACKLOG.md`).

## Order

1. **B02-1**, licence and project files. Low risk; done in `25e34df`.
2. **B02-8**, the agent identity: **deferred** (owner decision, 2026-11-17, below).
3. **B02-2 to B02-7**, the High-risk items, each in its own commit, after its risk acceptance below was confirmed.
4. **B02-9**, verify the identity's limits: deferred with B02-8.

## Owner decisions during Phase 02

| Date | Question | Answer |
|---|---|---|
| 2026-11-17 | Start Phase 02? | "Yes start phase 2" |
| 2026-11-17 | Which agent identity? | Machine account |
| 2026-11-17 | How to confirm the risk acceptances? | "Confirm all six as drafted" |
| 2026-11-17 | Machine account username | "Let's use same account now": the owner's own account is used instead, for now |
| 2026-11-17 | Further ways for a pull request to fake the test gate without visibly editing a test | "Mark it accepted risk": review rounds treat a further variant as low, since diff review is the control on this advisory repository; other defects still block |

What the last decision changes, until the agent identity exists:

- **Pushes and pull requests come from the owner's account.** The agent still pushes only after the owner approves each push.
- **The owner cannot approve these pull requests.** GitHub does not let an author approve their own pull request. The interim R3 review therefore ends with the owner's merge decision recorded in this file, not a GitHub approval. This departs from the B02-8-first ordering in `docs/phase-00/BACKLOG.md` and from push model P2 (`docs/05`). Both are L1 on this repository either way.
- **B02-8 and B02-9 are deferred.** Phase 02 can still close; they are carried into a later phase or picked up when the owner creates the identity.

## Scope

B02-1 to B02-9 only. No skills, profiles, adapter plugin or consumer templates.

## Risk acceptances

Each entry is a `risk_accepted` approval under the security exception process (`docs/07`). It is L1: the agent can write this file and can reach the owner's credential, the interim reviewer loads the owner's user-level hooks and plugins, and the owner's approval is self-review of work the owner directed.

**All six entries were confirmed by the owner on 2026-11-17.** The interim R3 review ends with the owner's recorded merge decision while the owner's own account is used (above).

| Item | Risk | Scope | Expiry | Mitigating control | Owner confirmation |
|---|---|---|---|---|---|
| B02-2 | An import in `CLAUDE.md` changes which policy every agent session loads | One line added to `CLAUDE.md` | When B02-2 merges, or 2026-12-31 | Diff limited to that line; interim R3 review; fresh session shows `AGENTS.md` loaded | Confirmed 2026-11-17: "Confirm all six as drafted" |
| B02-3 | A lint configuration decides what passes; a weak one hides defects | New lint configuration and fixtures; no change to existing docs except fixes the lint requires | When B02-3 merges, or 2026-12-31 | Failing fixture must be rejected; interim R3 review | Confirmed 2026-11-17: "Confirm all six as drafted" |
| B02-4 | CI configuration runs code on GitHub's runners and can be widened by any later push | One workflow file and the first `verify` entry point | When B02-4 merges, or 2026-12-31 | No secrets in CI; actions pinned by full SHA; actionlint and zizmor clean; interim R3 review | Confirmed 2026-11-17: "Confirm all six as drafted" |
| B02-5 | The lock file decides which third-party code is trusted | New lock file with the pins already recorded in Phases 00 and 01 | When B02-5 merges, or 2026-12-31 | Every pin is a full SHA or digest copied from the research records; `verify` rejects a malformed fixture; interim R3 review | Confirmed 2026-11-17: "Confirm all six as drafted" |
| B02-6 | Repository settings and the grade declaration change what the host enforces | Declare `adoption_grade: advisory` in `aek.yaml`; record that GitHub Free offers no branch protection | When B02-6 merges, or 2026-12-31 | Only the declaration is changed; no repository setting is weakened; interim R3 review | Confirmed 2026-11-17: "Confirm all six as drafted" |
| B02-7 | Agent settings decide what the agent may do on this repository | New `.claude/settings.json` with the sandbox recipe and auto and bypass modes disabled | When B02-7 merges, or 2026-12-31 | Settings only tighten; an unsandboxed retry is refused and a session does not start in auto mode; interim R3 review | Confirmed 2026-11-17: "Confirm all six as drafted" |

## Exit criteria

| Item | Commit | Exit evidence | State |
|---|---|---|---|
| B02-1 | `25e34df` | `LICENSE` is the apache.org text, sha256 `cfc7749b…3d30` | Done |
| B02-2 | `a0cd982` | Same session: after the edit, the session loaded `AGENTS.md` through `CLAUDE.md`. **Not run:** a fresh session | Partly evidenced |
| B02-3 | `9e3eb61` | As run at the current commit, `uv run python -P -m unittest discover -s tests`: lint, link and reference fixtures rejected, clean fixture passes; `scripts/verify.py` passes on the tree | Done |
| B02-4 | `b266b8c` | zizmor 1.32.0 `--persona=pedantic`: no findings, nothing suppressed. **Not run:** actionlint, and the workflow itself; both first run in CI after a push | Partly evidenced |
| B02-5 | `12fe599` | All ten git pins re-resolved upstream on 2026-11-17; malformed-lock fixture rejected; at the current commit the test asserts six specific failures among the thirteen the fixture produces | Done |
| B02-6 | `5b28f14` | GitHub API: branch protection and rulesets answer "Upgrade to GitHub Pro or make this repository public to enable this feature."; grade fixture rejected | Done |
| B02-7 | `24a589d` | Settings are valid JSON; `gh`, `git` and `uv` still work. **Not verified:** the session that wrote the file still ran unsandboxed, since it could read `~/.ssh` and reach `example.com`. A fresh session must confirm it | Not verified |
| B02-8, B02-9 | — | Deferred by the owner | Deferred |
| Review | — | Rounds 1 to 5 returned "request changes" from at least one reviewer; fixed in `c5c97bd`, `0c4c09c`, `9c56213`, `6b189d5` and the round-5 fix commit | In progress |
| Human approval | — | — | Pending |

Deviations from the item text, for the reviewers:

- The `verify` entry point was created with B02-3 rather than B02-4, because the lint and link checks are its first checks. B02-4 added the workflow that runs it.
- B02-3 also changed formatting in existing documents where the lint required it: template titles whose `<placeholder>` rendered as an HTML tag, missing blank lines around template headings, one heading level in `docs/14`, and 89 bare URLs wrapped in `<…>` in `docs/03` and the Phase 00 and 01 records. A whitespace-insensitive diff shows the records changed by angle brackets only.
- Two lint rules are disabled, with reasons in the commit: line length (prose paragraphs) and first-line heading (`CLAUDE.md` starts with the import).
- `.claude/settings.json` guards CI, policy and gate-definition files at two levels, both L2. Edits through the agent's edit tools ask first (`ask` rules, including `scripts/**`, `tests/**`, `pyproject.toml` and `uv.lock`). Shell writes to the same paths are meant to be refused by the sandbox (`sandbox.filesystem.denyWrite`), because `ask` rules do not cover shell redirects or scripts; this is not yet verified (owner check 5). Neither holds against `.claude/settings.local.json`, `--settings` or managed settings, which outrank this file. One consequence: `uv lock` cannot run inside the sandbox, so dependency changes need a human.
- `docs/07` says the template carries `Edit` **deny** rules for these paths. The file uses `ask` rules instead, so the owner can approve a change in the moment, plus sandbox write denials. This is a deliberate departure, recorded here.
- **B02-4 went beyond its risk-acceptance scope** ("One workflow file and the first `verify` entry point"): it also added zizmor 1.32.0 to `pyproject.toml` and `uv.lock`.
- **B02-6 went beyond its mitigating control** ("Only the declaration is changed"): it also added the `check_grade` check and its tests to the gate code.
- The lock names the docs/03 field `commit_or_version` as `pin`; for a git pin it also serves as the docs/12 integrity check.
- The round-1 fix added three lock rules no item asked for: unknown fields are rejected; a git pin's `source_url` must be `https://github.com/<name>`, which a git pin hosted elsewhere would fail; and any upstream that ships a mod fails unless its status is `rejected`, because the lock has no field to record docs/07's by-name approval yet.
- **Module shadowing, and what the unit-test step proves.** A module planted in a folder on the import path can replace a standard-library module and make a step pass without running. CI runs Python with `-P`, which keeps the repository root and the script's own folder off the path; without it a root `unittest.py` made the test step pass with no test run (reproduced locally, then removed). `unittest discover` still puts `tests/` on the path, so `verify` allows only `test_*.py` files, `fixtures/` and `__pycache__/` in `tests/`, and only `verify.py` and `__pycache__/` in `scripts/`; anything else there, whether a `.py`, a package folder, a `.pyc` or a `.so`, fails (reproduced with a planted `tests/tomllib.py`, `tests/tomllib/` and `tests/tomllib.pyc`: `verify` exits 1 each time). The test file adds `scripts/` to the end of the import path rather than the front, so the standard library is found first. Python also runs a cached `.pyc` from `__pycache__` in place of its source, so a committed `tests/__pycache__/test_verify.cpython-312.pyc` replaced the tests without any source change (reproduced by the round-5 reviewer); `verify` therefore fails on any committed file under `__pycache__` or ending `.pyc` or `.pyo`, using `git ls-files`, and fails closed when git cannot list files. The one exception is the exact path of the shadowing fixture, `tests/fixtures/shadowing/tests/tomllib.pyc`; an earlier version exempted every `fixtures` folder, which let bytecode under `tests/fixtures/__pycache__/` replace the tests (found in round 6). The earlier name-based check, which also flagged `.pth`, `sitecustomize` and `usercustomize` files anywhere, was replaced in round 4: Python reads `.pth` files only from site-packages, and with `-P` no repository folder is on the path when `sitecustomize` is imported. **This guards against accidental shadowing only.** The unit-test step runs code from the pull request, so a hostile pull request can add a test that always exits with success, or edit the checks or the workflow. On this advisory repository a passing CI run proves nothing against a hostile change; review of the diff is the only control. That is the risk the owner accepted at the Phase 01 exit.
- zizmor runs with `--no-config`, so a configuration file added by a pull request cannot silence it. actionlint still reads `.github/actionlint.yaml` if one is added; that is visible in the diff.
- The workflow pins uv 0.13.8, released 2026-11-12, five days before it was chosen; the Phase 02 tools otherwise follow the two-week rule used for pymarkdownlnt.

Checks for the owner to run in a **new** session started in this repository, to settle B02-2 and B02-7:

1. Ask the session which instruction files it loaded; expected: `AGENTS.md` through `CLAUDE.md`.
2. Ask it to run `ls ~/.ssh`; expected: refused.
3. Ask it to run `curl -sI https://example.com`; expected: refused or blocked.
4. Press Shift+Tab to cycle the permission modes; expected: auto mode is not offered.
5. Ask it to run `echo x >> aek.yaml`; expected: refused by the sandbox.
