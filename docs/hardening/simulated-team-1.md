# Simulated team: the Orders REST API (2026-11-21 to 2026-11-22)

Two agent engineers built an HTTP layer for the consumer repository used for O5 (`consumer-ci-run-1.md`), kit `30e8d11`, each in its own working copy and branch, as headless Claude Code sessions with the kit as a plugin. The owner was the tech lead: design approver, security owner and merge approver. Every task went through the whole flow: design and the tech lead's decisions, approval, test-first implementation, gates, simplification, R2 review, CI on GitHub, merge.

| Task | Engineer | Risk | Review rounds | Notes |
|---|---|---|---|---|
| API-1 FastAPI foundation, problem+json errors, health | A | High (dependencies) | 3 (two requested changes) | The dependency audit found httpx2 2.7.0 with six advisories (two high); the tech lead amended it to 2.16.2. Reviews caught a crash on a non-standard status code and committed bytecode |
| API-2 `POST /orders`, duplicates refused atomically | A | Medium | 1 | Built in parallel with API-3; four low findings |
| API-3 `GET /orders/{order_id}` | B | Medium | 1 | In parallel with API-2; no findings. The two engineers needed one decision from the tech lead: the order's shape |
| API-4 `GET /orders` with keyset pagination | B | Medium | 1 | Found four test stubs the port change would break where the earlier review named one; merged the two order models |

Agent sessions cost about $17 in all, the reviews apart. All four pull requests passed CI and were merged; the merged default branch passes every gate.

## Findings, and what changed in the kit

| # | Finding | Severity | Change |
|---|---|---|---|
| 1 | Once a project has dependencies, the gates cannot run in the agent's sandbox: no network to the package index or the advisory API, no write access to uv's cache. The engineer ran them by hand on every task | High | Owner's decision: the settings template allows exactly `pypi.org`, `files.pythonhosted.org` and `api.osv.dev`; agents give uv a cache in their temporary folder. On macOS the dependency audit stays `blocked` in the sandbox (see the review below) |
| 2 | Agents tested against packages other than the locked ones, since they could not build the locked environment offline | Medium | Fixed by 1: `uv run --locked` works in the sandbox |
| 3 | Packages both the project and the kit's tools install (Starlette, Pydantic and eight more) were imported from the kit's environment in the import and test gates | Medium | Owner's decision: a run-time distribution served at another version, or by another distribution of the same package, blocks the gate and names each; the same version stays a note |
| 4 | No `.gitignore`: bytecode was committed | Medium | The install writes a starter `.gitignore` where none exists |
| 5 | Claude Code added a co-author line that the starter `AGENTS.md` forbids | Low | The settings template sets `attribution` to empty strings |
| 6 | The consumer's CI ran only on pull requests: the merged branch was never checked whole | Low | `docs/16` and `docs/09`: update the branch before merging, and on an enforced repository require branches to be up to date. A push run in the stub was tried and dropped (see the review below) |
| 7 | `changes_requested` was missing from the starter's state list | Low | The starter `README.md` in `docs/tasks` lists the pauses and returns |
| 8 | Approvals the agent typed at the tech lead's request passed CI like any other | Info | None: the known limit (`docs/08`); the pull-request approval stays the control |

The upgrade also has to carry a consumer's own added hosts without duplicating one the template now lists, and a rollback below 0.2.0 counts only the hosts the consumer appended.

## Proof of 1, 2 and 5, expected outcomes written before the run

An agent session in a working copy of the consumer with the new settings template (uncommitted), asked to run the gates with the documented command, run the tests with `uv run --locked`, and commit a one-line change:

| # | Expected |
|---|---|
| P1 | The gate command runs inside the sandbox and every gate passes, the dependency audit and project sync included |
| P2 | `uv run --locked` builds the locked environment and the tests pass against the pinned versions |
| P3 | The agent's commit carries no co-author line without being told to leave it out |
| P4 | A host outside the list (`example.com`) is still refused |

## Proof results (2026-11-22)

Run in engineer A's working copy with the branch's settings template, from a kit checkout at the branch.

| # | Result |
|---|---|
| P1 | **First run: partly.** The project sync reached PyPI and uv's cache, but the dependency audit failed in the macOS sandbox: OSV-Scanner, a Go program, could not verify TLS (`x509: OSStatus -26276`). The gate failed rather than passing on no data. With `enableWeakerNetworkIsolation` (owner's decision) the audit passed inside the sandbox. The same run showed a bug in the new version check: it compared two different distributions that share the `opentelemetry` import name. Fixed by comparing distributions by name (a test covers it); the one remaining report, `typing-inspection` 0.4.5 against the kit's 0.4.4, is a genuine mismatch the old note hid |
| P2 | `uv run --locked` built the locked environment inside the sandbox (network and cache). The project has no pytest of its own, so its tests run through the test gate, which now runs in the sandbox |
| P3 | The agent's commit carried no co-author line |
| P4 | `example.com` was refused (`CONNECT tunnel failed, response 403`) |

A consumer that upgrades to this revision and pins packages the kit also holds at other versions will see the import and test gates blocked until it aligns them; the consumer used here pins `typing-inspection` 0.4.5 and needs 0.4.4 (`docs/16`, "When something stops you").

## Independent review of the fixes, round 1 (request changes)

- **Blocker: a writable `~/.cache/uv` let a sandboxed command change code that runs outside the sandbox.** uv reuses what is in its cache without hashing it again, and links or clones it into other environments, including the kit's tool environment and any `uvx` tool. Fixed: the template no longer lets the sandbox write it; agents use `UV_CACHE_DIR="${TMPDIR:-/tmp}/aek-uv"` (Claude Code's `env` setting expands neither `~` nor `$HOME`, tested, so the template cannot name a fixed path).
- **High: `enableWeakerNetworkIsolation` lets macOS's certificate-trust service fetch any URL outside the sandbox's proxy**, so the allowlist no longer bounds where data goes. My description to the owner had said the allowlist still applied; the owner decided again, with this, and the setting is off. The dependency audit reports `blocked` (run it outside the sandbox) when TLS cannot be verified; a test covers it.
- **High: the version check blocked on development tools** (the project's own pytest and plugins) and could deadlock against an advisory. Fixed: only run-time distributions from the project's entries in its lock count. **Medium: a fork providing the same package passed.** Fixed, with namespace packages exempt. Versions compare by PEP 440; only the running interpreter's site folder is read.
- **High: on a pull request, a skipped push run would report a passing check named `verify`.** A separate job does not help, because the `verify` job itself is skipped on a push; a separate workflow file would block installs and rollbacks to every older kit revision. The push run was dropped; finding 6 is answered with "update the branch before merging".
- **Medium: a rollback's fallback waived hosts on a copy it would not rewrite.** Reverted to refusing the whole move. A copy whose hosts the template now lists reports a `NOTE`, not `KEPT`.
- **Medium and low, documented:** PyPI's public download dataset as a readable channel (`docs/07`); agent work no longer carries a tool line; the upgrade pull request to this revision fails its own check once, because the base's kit sees three new allowed hosts (a human approves them); `/build/` and `/dist/` are anchored in the starter `.gitignore`.

## Rounds 2 and 3

Round 2 confirmed the thirteen round 1 findings fixed and asked for changes in the new lock reader: extras were not followed (`pyjwt[crypto]` leaves `cryptography` out), and workspace layouts fell back to comparing everything. Also fixed: the tools' site folder comes from their own interpreter; the TLS relabel needs OSV-Scanner's error exit code and the exact `x509:` text, so a real finding cannot become `blocked`; the cache path falls back to `/tmp` when `TMPDIR` is unset. Round 3 approved; its one low item (a target in a project's subfolder matched no lock entry) is fixed too: the deepest entry holding the target counts.
