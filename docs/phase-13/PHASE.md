# Phase 13 — A Go language profile

- **Status:** approved 2026-11-23 (both decisions below). Work happens on the branch `go-profile` and reaches `main` only through a pull request the owner merges (owner, 2026-11-23: "make sure you create new branch in kit not merge direct").
- **Requested by:** the owner, 2026-11-23: "add any thing in kit for any thing related to go to can use kit", so that LoopNook (Go) can adopt the kit.
- **Note on the pilot:** the pilot is pinned at `v0.3.0-rc1`, and the kickoff note limits kit changes to patch fixes during the pilot. This phase is a feature. It lands on `main` only; a pinned consumer is unaffected (ADR-016, constraints).

## Owner decisions

Written by the owner, in an editor. An agent writes no entry here.

| Decision | Token | By | At | Evidence |
|---|---|---|---|---|
| Design approval of ADR-016 and this phase | `design_approved` | founder (recorded by the agent from the founder's chat answer: "Approve all five") | 2026-11-23 | ADR-016 and this file at commit `9952dd8` |
| Security exception for a High-risk change on an advisory repository (`docs/07`) | `risk_accepted` | founder (recorded by the agent from the founder's chat answer: "accept both and make sure you create new branch in kit not merge direct") | 2026-11-23 | Risk: new gate definitions, CI and settings templates. Scope: the files below. Expiry: when this phase closes. Mitigating control: R3 review, Python tests unchanged |
| Scope amendment 1 (below) | `design_approved` | founder (recorded by the agent from the founder's chat answer: "Approve amendment (Recommended)") | 2026-11-23 | Amendment 1 in this file, as put to the owner before implementation started |
| Module downloads run outside the sandbox (ADR-016 §3 revised) | `design_approved` | founder (recorded by the agent from the founder's chat answer, 2026-11-24: "Downloads outside sandbox (Recommended)") | 2026-11-24 | R3 round 1 security finding: the Go hosts on the sandbox list are a channel to any host |
| Scope amendment 2 (below) | `design_approved` | founder (recorded by the agent from the founder's chat answer, 2026-11-24: "Approve amendment 2 (Recommended)") | 2026-11-24 | Amendment 2 in this file, as put to the owner after R3 round 1 |

## Entry gate and dependencies

Both decisions above recorded and committed. Phases 00–12 closed; 0.3.0-rc1 released.

## Scope (one small deliverable)

The `go` profile of ADR-016: its gates, its selection in `aek.yaml`, `--install --profile go` for GitHub, the risk-floor paths, a Go fixture and its tests, and the documentation.

## Explicit non-scope

golangci-lint, staticcheck, govulncheck; a Bitbucket stub for Go; any change to the Python profile's behaviour; a release tag.

## File/module ownership

- `profiles/go/tools.toml` (new)
- `scripts/go_profile.py` (new)
- `scripts/verify.py`, `scripts/consumer.py`, `scripts/simplifier_parity.py` (profile dispatch)
- `profiles/risk-floor.toml`
- `scripts/ci_checks.py` (amendment 1: `run_ci` takes the profile)
- `templates/ci/github-verify.yml`, `templates/claude-settings.json`
- `templates/ci/github-verify-go.yml`, `templates/claude-settings-go.json` (new; amendment 1)
- `docs/07-security.md`, `.github/workflows/verify.yml` (amendment 2)
- `examples/go-service/` (new)
- `tests/test_go_profile.py` (new), `tests/test_ci_templates.py`
- `docs/06-engineering-standards.md`, `docs/09-installation.md`, `docs/18-pilot-quickstart.md`, `CHANGELOG.md`, this file, ADR-016

## Amendment 1 (approved 2026-11-23, before implementation)

Found while preparing the implementation: `verify.py --ci` hands off to `ci_checks.run_ci()`, which always runs the Python profile, and `scripts/ci_checks.py` was not in scope.

- `ci_checks.run_ci` takes the profile and runs `go_profile.run` or `python_profile.run`; the Python path is unchanged.
- The Go stub and settings are two new template files, so the Python templates stay byte for byte as they are. `--install --profile go` creates a new `permissions.allow` list in the settings (the Python settings have none).
- `simplifier_parity.py` also treats `*_test.go` and `testdata/` as tests, which a simplification may not change.
- `--install REV --profile go` refuses a revision without the Go profile, and refuses an `aek.yaml` that already says `profile: python` (a profile change is a separate High upgrade task).

## Amendment 2 (approved 2026-11-24, after R3 round 1)

- **Module downloads leave the sandbox.** `proxy.golang.org` and `sum.golang.org` are not on the sandbox's network list, and `go mod download` moves from `allow` to `ask`, so it runs only after a prompt and outside the sandbox. The gates need no network once modules are cached. Reason: the module proxy fetches `<any host>/<path>?go-get=1` for an unknown module path, so either host on the list is a private channel to any host.
- `docs/07-security.md` records the Go profile's allow list (an allowed `go test` runs code), the `ask` rules for `-toolexec`, `-exec`, `-vettool` and `-overlay`, and that `go` and `gofmt` come from `PATH`.
- The kit's own CI (`.github/workflows/verify.yml`) installs a pinned Go and runs the Go profile on `examples/go-service`.
- The risk floor also names `go.work`, `go.work.sum` and `vendor/**`.
- The format gate leaves out `vendor/` and `testdata/`, which `go vet` and `go test` skip as well.
- Acknowledged deviations from ADR-016's text: `gofmt -l -d` (so a listed file exits non-zero), tests run last, the extra `blocked` cases, and an unknown profile name is refused.

## Contracts changed

`aek.yaml` gains `profile`. The GitHub stub's command line gains `--profile go` for Go consumers only. The Python stub, settings and evidence are unchanged.

## Tests (unit/integration/failure/security/performance)

ADR-016 §4, plus the whole existing suite (`uv run --locked pytest`), which must pass unchanged.

## Command and evidence list

`uv run --locked python -I scripts/verify.py` (the kit's own checks); `uv run --locked pytest`; `verify.py --profile go --target examples/go-service --evidence <file>`; a disposable consumer installed with `--install <sha> --profile go`, then `--consumer-check`.

## Rollback / revert

Revert the phase's merge commit. No consumer pins it until a release.

## Review roles and risk class

High (gate definitions, CI and settings templates). R3: independent code, security and reliability reviews by fresh-context reviewers.

## Exit criteria

Every test passes; a disposable Go consumer installs, passes `--consumer-check` and runs `--profile go` green; reviews approve; the owner approves the merge.

## Human decision before next phase

Merge, and whether to tag a release that includes the profile.

## Notes during implementation

Written by the implementing agent; none of these is an approval.

- **`actions/setup-go` pin.** Pinned to `b7ad1dad31e06c5925ef5d2fc7ad053ef454303e` (v7.0.0, released 2026-07-16), looked up with `git ls-remote https://github.com/actions/setup-go refs/tags/v7.0.0` and the GitHub API (a commit, not an annotated tag). v7.1.0 (2026-11-17) was skipped as too recent.
- **Run order.** The gates run format, vet, secrets, dependency audit, then tests: ADR-016's table lists tests third, but the tests run the target's code, so they come last, as in the Python profile.
- **`gofmt -l -d`, not `gofmt -l`.** `gofmt -l` exits 0 when it lists a file, and a `fail` record needs a non-zero exit; with `-d` gofmt exits 1 and shows the change. A listing with exit 0 is recorded `blocked`.
- **Added `blocked` cases, in the spirit of the ADR's rules:** no `_test.go` file blocks the tests; a nested `go.mod` (outside `testdata/` and `.`/`_` folders, which the go command skips) blocks vet and tests, because `./...` does not reach it; no `go.mod` blocks every gate except secrets.
- **`GOTOOLCHAIN=local`.** A `go.mod` that asks for a newer Go blocks vet and tests (it failed them before R3 round 1) instead of making the gate download and run another toolchain. CI's `actions/setup-go` installs the version `go.mod` names.
- **Python consumers, edge cases only.** An `aek.yaml` whose `profile:` line names something unknown, or names it twice, now fails `--consumer-check`, `--install`, `--ci` and `--simplifier-parity`; before, the line was not read. A consumer whose manifest says `profile: python` or nothing behaves as before, and the simplifier's new `testdata/` rule applies to every profile, as amendment 1 says.
- **Found before R3 round 1, acted on in amendment 2:** the `-exec` and `-toolexec` ask rules, `go.work`, `go.work.sum` and `vendor/` on the risk floor, and Go in the kit's own CI.

After R3 round 1 (amendment 2 and the review's in-scope findings):

- **The ask rules are written for Claude Code's matching as the kit reads it** (`*` is any text; an `ask` rule outranks `allow`), and `tests/test_go_profile.py` checks them with a matcher written to that reading. They were not tried in a live session. `Bash(*GOFLAGS=*)` is broader than the four flags: any command that sets `GOFLAGS` asks.
- **`go test -json`.** The tests gate adds `-json` to tell a run where no test ran from a pass; the evidence's command line says so, and the failure output shown is rebuilt from the JSON events.
- **The reference module moved to `go 1.26`**, so the kit's CI installs a current Go; the nested-module fixture in the tests still says `go 1.22`.
- **`vendor/` on the risk floor applies to every profile**: a Python repository's `vendor/` folder is now High too.
- **Environment messages are matched by text** (`ENVIRONMENT` in `scripts/go_profile.py`). A test of the code that prints one of them, a TLS error for example, would be recorded `blocked` instead of `fail`; either way the run fails. `-race requires cgo` was not seen here: on macOS the race detector runs without cgo, so only the message match is tested. The unwritable-cache test needs a non-root user.
- **`.golangci.toml` and `.golangci.json`** were added to the risk floor on the coordinator's list; ADR-016 §3 names only the YAML files.

After R3 round 2 ("Fix mediums, round 3"):

- **Module downloads.** Amendment 2 and ADR-016 §3 said a download "runs after a prompt, outside the sandbox". With `allowUnsandboxedCommands: false` an `ask` prompt does not take a command out of the sandbox, so the agent cannot download modules at all; a human runs `GOENV=off GOFLAGS= go mod download`. ADR-016 §3's wording is corrected; amendment 2's text, an approved record, is left as it was. The `go mod download` ask rule stays, as a speed bump.
- **Sandboxed Go caches, not verified.** Whether `go` inside the sandbox can read a module cache it may not write, and whether the default `GOCACHE` is writable there, was not tried; `docs/07` tells a sandboxed session to point `GOCACHE` at its temporary folder.
- **The tests gate reads `go test -json` events:** a test-level `fail` fails the gate whatever the exit code, a run counts as having tested something only when a test without subtests passed or failed, and the environment messages are matched only against the go command's own output (lines that are not events, and events of no test).

Deferred to a later task, at the owner's direction:

- Package folders whose names start with `_` (and `.`), and go.mod's `ignore` directive: the go command skips them, so their code is formatted but neither vetted nor tested.
- Vetting and testing for other platforms (the darwin vet, `GOOS`/`GOARCH` matrices).
- `*.syso` files on the risk floor (linked into the binary as they are).
- OSV-Scanner's audit of the Go standard library version.
- Per-gate wall-clock timeouts.
- A separate CI step for `go mod download`, with retry, before the gates.

After R3 round 3 ("please fix all and merge all once"):

- **Whose output is read.** The environment messages are matched only in lines that start like the go command's own messages (`go:`, `verifying`, `cannot find module`, `failed to initialize build cache`, each with what follows on the line), taken from stderr, stdout lines that are not JSON events, and build-output events. Package-level output from the test binary (a `TestMain`, an `init`, a `log.Fatal` before `m.Run`) is the code's, so such a package fails. The build-cache message has no `go:` prefix, so it is listed by its own start.
- **Per package.** A package with tests that concluded none (all skipped, or a `TestMain` that never calls `m.Run`) blocks the tests gate and is named, even when other packages ran tests. A package that fails with no failed test is named in the note.
- **Unreadable files.** An unreadable file in scope (`go.mod` among them) blocks the secrets gate, and an unreadable `go.mod` the dependency audit, with the evidence written. The file list for Gitleaks is read by the Python profile's helper, which is unchanged; the Go profile catches its error.
- **Download command.** The documented and blocked-note command is `GOENV=off GOWORK=off GOTOOLCHAIN=local GOFLAGS= go mod download`, after a review of the `go.mod` and `go.sum` diff. The `go mod download` ask rule is unchanged.
- **`toolchain go1.26.1`** was added to `examples/go-service/go.mod`; local runs with go1.26.1 and `GOTOOLCHAIN=local` pass, and the kit's CI now installs go1.26.1 exactly.
- **ADR-016 §1** still says the `go` and `toolchain` lines "pin" the toolchain; only §3 was open for wording changes. `docs/06`, `docs/07` and `profiles/go/tools.toml` now say the `go` line is a floor and a `toolchain` line pins CI's version.
