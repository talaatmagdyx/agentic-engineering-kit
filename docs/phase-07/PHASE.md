# Phase 07 — Python profile and local deterministic gates

- **Status:** in progress. Started 2026-11-17 on the owner's instruction "please merge and start phase 07"; decisions and risk acceptances confirmed the same day (see "Owner decisions").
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

## Open items carried in

- B05-2's real Context7 query, and the two Phase 04 dev container and marketplace checks, wait for the final release gate.
