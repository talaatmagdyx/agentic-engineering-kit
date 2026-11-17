# Phase 07 — Python profile and local deterministic gates

- **Status:** closed by the owner on 2026-11-17 (`docs/phase-07/REVIEW.md`). Was in progress. Started 2026-11-17 on the owner's instruction "please merge and start phase 07"; decisions and risk acceptances confirmed the same day (see "Owner decisions").
- **Branch:** `phase-07-python-profile`, from `main` at `6a9a3d2`.
- **Repository grade:** advisory (`aek.yaml`). The owner's own account is used; the agent identity (B02-8) is still deferred, so the owner pushes.

## Entry gate and dependencies

- Phase 06 closed by the owner on 2026-11-17 (`docs/phase-06/REVIEW.md`); `main` at `6a9a3d2`, CI passed on it (run 44145259429).
- Backlog items B07-1 to B07-5 (`docs/phase-00/BACKLOG.md`), design corrections DC-06, DC-16 and DC-20, requirements FR-08, NFR-02, NFR-04 and NFR-07 (`docs/15-requirements.md`), the evidence format in `docs/08-quality-gates.md`.
- Context7 is not signed in, so the research below is fallback: PyPI's JSON API, the npm registry, and each project's own repository and documentation, read 2026-11-17.

## Research re-check (B07-2, RESEARCH 9)

The lock's two-week rule (`exclude-newer = 2026-11-03`) decides the pin, not the newest release. "V" is verified from the source, "I" inferred.

| Tool | Pin (uploaded) | Newest | Licence | Distribution and caveats |
|---|---|---|---|---|
| Ruff | 0.17.3 (2026-10-27) | 0.17.5 | MIT | PyPI wheels. V |
| pytest | 9.2.0 (2026-10-27) | same | MIT | PyPI. V |
| import-linter | 2.15 (2026-09-04) | 2.16 | BSD-2-Clause | PyPI. `lint-imports` exits 1 on a broken contract; the root package must be importable. V |
| Semgrep | 1.183.0 (2026-10-29) | 1.185.0 | LGPL-2.1-or-later | PyPI wheels for macOS arm64 and Linux; none for Intel macOS. Exit 1 on findings only with `--error`; `--metrics=off` and `--disable-version-check` stop its two network calls (V each; "no request at all" is I) |
| Pyright | 1.1.414 (2026-09-09) | same | MIT | The official package is npm-only. The PyPI `pyright` wrapper is third-party and, on first run, fetches the npm package, and Node if absent, from the network, outside `uv.lock`. V |
| basedpyright | 1.40.2 (2026-10-04) | same | MIT | A Pyright fork on PyPI. The wheel carries the compiled checker and depends on `nodejs-wheel-binaries`, so both are in `uv.lock` and nothing is fetched at check time (I for "nothing fetched") |
| Gitleaks | 8.30.1 (2026-03-21) | same | MIT | GitHub release tarballs with a checksums file; not on PyPI. `gitleaks dir` and `gitleaks git`; exit 1 for a leak and for an error alike. V |
| OSV-Scanner | 2.7.0 (2026-10-12) | 2.7.1 | Apache-2.0 | GitHub release binaries with `SHA256SUMS` and SLSA provenance; not on PyPI. `osv-scanner scan source --lockfile uv.lock`; exit 1 on a vulnerability, 127 and above on errors. Online by default: it sends package names and versions to osv.dev. `--offline` uses a database downloaded beforehand. V |

**U5 resolved:** Hypothesis is MPL-2.0 and Testcontainers is Apache-2.0, each from its own repository and PyPI metadata. Neither is used in this phase.

Changes against RESEARCH 9: four pins move back under the two-week rule (Ruff, import-linter, Semgrep, OSV-Scanner); the PyPI `pyright` wrapper is not lockfile-complete or offline, which DC-16's "Pyright, pinned" did not anticipate.

## Proposed plan

The gates run against a small reference service under `examples/python-service` (a pure domain function, a port, an adapter), since the kit's own code has no layers to check. Kit-owned gate definitions live in a `profiles/python` folder.

| ID | Deliverable | Exit evidence |
|---|---|---|
| B07-1 | `schemas/evidence.schema.json` with the `docs/08` field list as the single source, and `docs/02` pointing to it. A pinned `jsonschema` validates every evidence file `verify` writes | Schema validates a real run |
| B07-2 | `scripts/verify.py --profile python --target DIR --evidence FILE`: locked sync, Ruff check and format, the type checker, pytest, import-linter, Gitleaks, OSV-Scanner on `uv.lock`, Semgrep with the kit's own local rules. One evidence record per gate. CI installs Gitleaks and OSV-Scanner by pinned checksum, as it does actionlint | Evidence file for a passing run on the reference service |
| B07-3 | One failing copy of the reference service per gate: format, type, test, import contract, secret, vulnerable dependency. The secret is generated at test time, never committed; the vulnerable dependency is a fixture lock naming `urllib3==1.24.1`, never installed | Each fails locally and in CI, for its own gate only |
| B07-4 | A gate whose tool is absent records `blocked`, and the run fails | Fixture run with a tool removed from `PATH` |
| B07-5 | Each record carries start and end times; the phase record publishes the measured runtime per gate, locally and in CI | Timing in the evidence file |

## Risk acceptances

| Item | Risk | Scope | Expires | Mitigation |
|---|---|---|---|---|
| B07-2 | Seven third-party tools run on this machine and in CI | The pins above, recorded in `third-party.lock.toml`; PyPI tools through `uv.lock`, binaries by SHA-256 | When a pin changes | Two-week rule; exact pins; CI re-resolves the lock; no install scripts |
| B07-2 | OSV-Scanner online sends the lock's package names and versions to osv.dev | `uv.lock` of the kit and the reference service: public PyPI packages only | Until the offline database is adopted | No source code is sent; recorded in the lock entry |
| B07-2 | Two binaries are downloaded to this machine: `osv-scanner_darwin_arm64` v2.7.0 (55.3 MB) from `github.com/google/osv-scanner`, checked against its `SHA256SUMS`; Gitleaks 8.30.1 is already installed | The session scratchpad, not a system path | When B07 is done | Checksum verified before first run |
| B07-3 | Fixtures hold a secret-shaped string and a vulnerable dependency name | Test fixtures only | Permanent | The secret is generated at test time; the dependency is never installed |

## Owner decisions

Given by the owner on 2026-11-17, in answer to the questions below; the risk acceptances above were confirmed as drafted.

| Question | Answer |
|---|---|
| Type checker | "basedpyright": the Pyright fork pinned in `uv.lock`, run in Pyright's standard mode. This deviates from DC-16's "keep Pyright" |
| How OSV-Scanner runs | "Online": it queries osv.dev each run and sends package names and versions only |
| Download of `osv-scanner_darwin_arm64` v2.7.0 (55.3 MB) to the session scratchpad | "Yes, download it", verified against the release's `SHA256SUMS` before it runs |

## Evidence

| Item | Commit | Evidence | State |
|---|---|---|---|
| B07-1 | `2003d6c` | `schemas/evidence.schema.json` implements the `docs/08` field list, the five statuses, and three rules: `pass` needs exit code 0 and an output hash; `fail` needs a non-zero exit code; `blocked` and `not_run` have no exit code. The runner validates every file it writes. The three real runs below are valid, and `tests/test_python_profile.py` rejects twelve kinds of bad record | Done |
| B07-2 | `a6de751` | `scripts/python_profile.py`, run through `scripts/verify.py --profile python`. Three local runs on `examples/python-service` at `a6de751`, after the round 9 review fixes, (`evidence-local-run-1.json` to `-3.json` beside this file): all nine gates `pass`, clean tree, grade advisory. CI runs the same command and prints its evidence | Done; CI run 44170424440 on `main` at `0c0fb2f` passed |
| B07-3 | `a6de751` | Seven broken copies of the reference service, built at test time: format, type, test, import contract, secret, vulnerable dependency, and SQL built from strings. Each fails its own gate and passes the other eight. Three more copies plant a `pytest.py`, a `typing_extensions.py` or a compiled `typing_extensions.pyc` beside a broken test or contract; the import-contract and test gates are then `blocked`. Two more hide SQL built from strings in `node_modules/` and in a file over 1 MB; Semgrep still fails it, and basedpyright's skipped `node_modules` file blocks the types gate. Two more add a stub beside `orders/domain.py` (types `blocked`) and a file named like a Ruff option beside a lint error (lint `fail`). Two more hide a type error in a basedpyright baseline (types `fail`) and empty the import contracts (`blocked`). One plants a secret under `venv/lib/`, which `gitleaks dir` skips, one after a leading NUL byte, and one behind a file that starts like a zip and sorts first; the secrets gate fails on all three. One more completes a tar header whose name begins with the fixed first line, so Gitleaks still reads the stream as an archive; the scanned-bytes check makes the gate `blocked`. One plants a `.venv/bin/python` that would leave a marker if run; no gate runs it, and no fixture leaves a marker. One run inside a real git repository, with the lock one folder up, an ignored file, a deleted tracked file and a file whose name begins with a space, names the parent lock and fails only the types gate, on that file. The planted secret does not appear in the evidence | Done; CI run 44170424440 on `main` at `0c0fb2f` passed |
| B07-4 | `a6de751` | With Gitleaks and OSV-Scanner off `PATH`, their two gates are `blocked` with no exit code and the run exits 1. With a tools project that cannot sync, the sync is `fail` and the six gates that need its environment are `blocked`. A target with no Python files and no lock has every gate but the sync and the secrets scan `blocked` | Done |
| B07-5 | `a6de751` | Every record has start and end times. Measured locally and in CI below | Done; CI timing below |

### Gate runtime (B07-5)

Three runs on the reference service (six small files), macOS arm64, warm caches. Median and range in seconds, to two decimals, from the evidence files' own times.

| Gate | Median | Range |
|---|---|---|
| Locked sync | 0.05 | 0.04 to 0.05 |
| Lint | 0.03 | 0.02 to 0.05 |
| Format | 0.02 | 0.02 to 0.02 |
| Types | 0.78 | 0.71 to 0.93 |
| Secrets | 0.04 | 0.04 to 0.08 |
| Dependency audit | 0.67 | 0.60 to 0.82 |
| Static analysis | 3.21 | 3.09 to 3.75 |
| Import contracts | 0.27 | 0.25 to 0.28 |
| Tests | 0.51 | 0.49 to 0.55 |
| **Total** | **5.46** | 5.38 to 6.52 |

In CI (run 44170424440, `ubuntu-24.04`, at `0c0fb2f`), one run of the profile on the reference service took, in seconds: locked sync 0.0, lint 0.0, format 0.0, types 1.4, secrets 0.5, dependency audit 0.4, static analysis 3.0, import contracts 0.3, tests 0.6; about 6 in all. In the same run the 72 unit tests, which include every broken fixture failing its own gate, passed in 139 s, with one skipped: the letter-case path test from Phase 06, which needs a case-insensitive file system.

These are floors for a tiny target, not a budget: Semgrep's start-up is most of the total, and the type check, tests and audit grow with the code and the lock. No SLO is set (NFR-07).

## Deviations

- **basedpyright replaces Pyright** (owner decision), against DC-16's "keep Pyright".
- **Semgrep's own dependency pins are overridden.** OSV-Scanner found six advisories in the kit's lock, all in packages Semgrep 1.183.0 pins exactly (`mcp==1.29.0`, four GHSA entries; `opentelemetry-api~=1.37.0`, two). Semgrep 1.185.0 pins the same. `pyproject.toml` overrides them to `mcp` 1.30.0 and OpenTelemetry 1.45.2, the fixed releases; the audit is then clean. Semgrep does not support this combination. What the kit uses, `semgrep scan` with local rules, runs and is tested on it; Semgrep's MCP server and telemetry are not used and not tested. `mcp` 2.x breaks Semgrep, so the override stays below 2.
- **Semgrep's launcher runs whichever `pysemgrep` is first on `PATH`.** On this machine that was a global 1.147.0, not the locked 1.183.0. The runner puts the locked environment first on `PATH`.
- **The dependency audit reads the lock that governs the target**: its own `uv.lock`, or the nearest one above it inside its repository. For the reference service that is the kit's lock, which is what its three evidence runs audited. A target with no lock at or above it is `blocked`.
- **The lock was re-resolved after the merge.** CI's first run on `main`, at `9c11171`, failed its lock check: a fresh resolution under the same cutoff picks `protobuf` 7.36.2 and `wrapt` 2.5.2, where the Phase 07 lock had kept 6.33.6 and 1.17.3. `0c0fb2f` locks the fresh resolution; the three local evidence runs above were made with the older lock, in which neither package is a tool the gates run.
- **The tools live in the kit's lock, not a lock of the reference service.** The service has no dependencies of its own; a consumer passes `--tools-project` to use its own lock. DC-16's "pin every tool in the consumer lockfile" is therefore shown for the kit as consumer, not for a separate project.
- **The reference service has no API endpoint**, which its earlier README sketch listed; the gates do not need one.
- **A seventh fixture was added** beyond the backlog's six: SQL built from strings, for the Semgrep gate.
- **The secret and the vulnerable lock are generated at test time**, not committed, so the repository holds no secret-shaped string and no lock naming a vulnerable package.
- **Gitleaks is not version-checked locally.** CI pins 8.30.1 by checksum; locally the runner uses whatever `gitleaks` and `osv-scanner` are on `PATH`.
- **The import-contract and test gates run last**, and are `blocked` when a top-level name in the target shadows a standard-library or installed module. Review rounds 1 and 2 showed that a `pytest.py`, `typing_extensions.py`, `pdb.py` or `sniffio.py` in the target replaced a module the tool imports and made a failing gate pass. Imported target code can still exit with success by itself, so `docs/08` and `docs/07` say that a `pass` from these two gates means nothing on untrusted code.
- **In-scope files are named to the tools**, after review round 3 showed that code only in `node_modules/`, `build/`, `dist/` or a hidden folder, or in a file of 1 MB or more, was skipped by a tool's defaults while the gate recorded `pass`. basedpyright and Semgrep must report checking every in-scope file, or the gate is `blocked`. basedpyright still skips `node_modules` and hidden folders, so code there blocks the types gate. Gitleaks' path allowlist no longer applies (round 7). The large-file fixture also fails without `--max-target-bytes=0`, because Semgrep scans a large file that is named to it; the file-count check is what guards it.
- **Stubs are in scope, and each file is named as `./name`**, after review round 4 showed that a `.pyi` beside a module hid its type errors, and that a tracked file named like an option (`--config=lint.ignore=["ALL"]#.py`) switched every lint rule off. A stub beside an in-scope module of the same name blocks the types gate; `.pyi` files and `typings/` are listed as gate definitions.
- **Three more ways to check nothing were closed in review round 5**: a `.basedpyright/baseline.json` in the target hid every type error it listed (the types gate now uses a kit-owned empty baseline); an `.importlinter` with no contracts passed (now `blocked`); and a file whose name begins with a space dropped out of scope (the file listing no longer strips names).
- **Gitleaks is fed the files on stdin** after review round 7 showed that `gitleaks dir` skips a committed secret under `venv/lib/`, one of several paths on its default allowlist. Run from a folder outside the target, it also no longer reads the target's `.gitleaks.toml`. Round 8 showed that skipping files with a NUL byte as binary hid a secret in a `.env` file, so every regular file is streamed whole. Round 9 showed that a file starting with a zip header, sorted first, made Gitleaks read the whole stream as an archive and scan nothing; the stream now starts with a fixed text line, and the gate is `blocked` when Gitleaks reports scanning fewer bytes than it was given.
- **basedpyright is given the locked interpreter** after review round 6 showed that it ran a `.venv/bin/python` it found in the target, which is target code running during the types gate, before the later gates.
- **The shadowing check covers every form Python imports**: `.py`, bytecode with no source, extension modules and packages (round 3 found a `typing_extensions.pyc`).
- **A target's own configuration can weaken a gate** (`.gitleaks.toml`, `osv-scanner.toml`, `conftest.py`, pytest settings files and others), and so can inline suppression comments. The files are listed as gate definitions in `docs/09`; nothing in the runner stops them.
- **A target path containing a quote fails the tests gate**, because pytest splits its `pythonpath` setting like a shell line. It fails closed.
- **`artifact_sha256` is the hash of the gate's output**, which is not stored; it shows two runs printed the same thing, nothing more.

## Open items carried in

- B05-2's real Context7 query, and the two Phase 04 dev container and marketplace checks, wait for the final release gate.
