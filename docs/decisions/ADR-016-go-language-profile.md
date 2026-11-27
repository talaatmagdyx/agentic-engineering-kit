# ADR-016: A Go language profile

- **Status:** accepted 2026-11-23 by the owner (`docs/phase-13/PHASE.md`, owner decisions).
- **Date / owner / approver:** 2026-11-23 / project owner / project owner.
- **Context and hard constraints:**
  - The first Go consumer (LoopNook, a Go 1.26 command-line tool) cannot use the kit's gates: `verify.py --profile` accepts only `python`, and `--install` writes a Python CI stub and Python tool permissions.
  - `docs/06` already names the Go standard: gofmt, go vet, golangci-lint when approved, `go test -race`.
  - No existing check may be weakened, and Python consumers must keep working byte for byte: their `aek.yaml`, stub and settings stay as they are.
  - The kit is pinned at `v0.3.0-rc1` for the pilot. A consumer pins a full SHA, so a profile added on `main` changes nothing for a pinned consumer.

## 1. The profile and its gates

- **Decision:** a second profile, `go`, in `profiles/go/` and `scripts/go_profile.py`, with the same evidence schema and the same rules as Python: a missing tool is `blocked`, a gate with nothing to check is `blocked`, never `pass`; the run fails unless every gate passes.

| Gate | Command (from `PATH`) | Fails when |
|---|---|---|
| format | `gofmt -l <every tracked .go file>` | any file is listed |
| vet | `go vet ./...` | non-zero exit |
| test | `go test -race -count=1 -timeout=15m -json ./...` (`-json` since phase 13's round 2, `-timeout` since §5) | a failed test in the `-json` events whatever the exit code, or a non-zero exit (a failing test, a detected data race, a timeout) |
| secrets | Gitleaks, as the Python profile | a finding |
| dependency audit | OSV-Scanner on `go.mod` / `go.sum` | an advisory; `nothing_to_audit` when `go.mod` names no requirement |

- **Why:** the gates are the ones `docs/06` already lists, run through one profile interface. Every file is named explicitly to `gofmt`, so no default exclusion can leave code unchecked (the same reason the Python profile names its files).
- **Consequences:** Gitleaks and OSV-Scanner keep one pin each, now in `profiles/go/tools.toml` too; `tests/test_ci_templates.py` checks both pin files agree. The Go toolchain itself is not pinned: the consumer's `go.mod` `go` and `toolchain` lines pin it, and the gate records the version it ran.
- **Not decided here:** golangci-lint, staticcheck and govulncheck. Each is a separate pinned tool and a separate owner decision.

## 2. Choosing the profile

- **Decision:** `aek.yaml` gains `profile: python | go`, written at `--install --profile go`. A consumer without the line is `python`, so every existing consumer is unchanged. `--ci`, `--simplifier-parity` and `--consumer-check` read the profile from `aek.yaml`; a `--profile` flag that disagrees with it fails.
- **Why:** the profile is a property of the repository, not of one command line, and CI must not be able to run a different profile than the one installed.
- **Consequences:** changing a consumer's profile is a kit upgrade task (High), like any `aek.yaml` change.

## 3. What `--install --profile go` writes

- **CI stub:** the GitHub stub runs exactly `verify.py --ci --profile go …`, after `actions/setup-go` pinned by commit SHA and reading the version from `go.mod`. A Bitbucket stub for Go is **out of scope**: `--install --profile go --host bitbucket` refuses with a message.
- **Claude settings:** the permission allow-list adds `go build`, `go test`, `go vet` and `gofmt`, and removes nothing; `go mod download` is an `ask` rule, and so are `-toolexec`, `-exec`, `-vettool` and `-overlay` on any `go` command. The sandbox's network list does **not** add the Go module hosts (revised 2026-11-24, `docs/phase-13/PHASE.md` amendment 2): the module proxy fetches any host for an unknown module path, so it would be a channel out of the sandbox. The agent cannot download modules from the Go proxy (unsandboxed commands are not allowed), so a human reviews `git diff <base> -- go.mod go.sum` and runs `GOENV=off GOWORK=off GOTOOLCHAIN=local GOFLAGS= go mod download` in their own terminal (wording corrected in R3 rounds 3 and 4, `docs/07`); the gates need no network once modules are cached.
- **Risk floor** (`profiles/risk-floor.toml`): `go.mod`, `go.sum`, `go.work`, `go.work.sum`, `vendor/**`, `.golangci.yml` and `.golangci.yaml` become gate definitions (High), as `pyproject.toml` and `uv.lock` are.

## 4. Tests

A Go fixture, `examples/go-service`, and `tests/test_go_profile.py`: the fixture passes; one negative fixture per gate fails it (an unformatted file, a vet error, a failing test, a data race, a planted secret); no `go.mod` → `blocked`; `go` missing from `PATH` → `blocked`; the evidence validates against the schema. The existing Python tests run unchanged and must still pass.

## 5. Amendment (phase 15, `docs/phase-15/PHASE.md`): the tests gate's timeout

The owner approved this section at commit `d12bf11`. The agent edited it after approval: `a6393ca` replaced one consequence without saying so. `1f6535b`, `97941a6` and the commit after R3 round 3 corrected it. The owner approved the corrected text at `8a642fb`; see the phase record. At the owner's request, the commit after `0491a72` fixes low review findings in the hung binary's margin. R3 round 5 approved it at `2bae20f`, and the owner approved the text at `6ac7424`.

- **Context.**
  - The gates clear `GOFLAGS`, so a consumer cannot pass `-timeout`, and `go test`'s default applies. The go command passes `-test.timeout=10m0s` to each test binary, which panics with a stack dump 10 minutes after its tests start (`m.Run`). The go command's backup counts from the binary's launch instead. It sends SIGQUIT at the timeout plus a tenth of it (at least one minute), which is 11 minutes. It force-closes the binary a tenth of the timeout later, which is 12.
  - LoopNook's largest package, end-to-end tests under the race detector, grew past 10 minutes. Its verify failed with no failing test.
- **Decision.** The tests gate passes `-timeout=15m`.
- **Consequences.**
  - **A healthy package that takes 10 to 15 minutes** passes when run locally. In the stub it must also start and finish within the 20-minute job, as below.
  - **A hung test.** It panics 15 minutes after `m.Run`, instead of 10. The backup, counted from the binary's launch, sends SIGQUIT at 16.5 minutes and force-closes at about 18, instead of 11 and 12. A hang in `TestMain` before `m.Run`, or a `TestMain` setup longer than 1.5 minutes, is stopped by the backup's SIGQUIT, which also prints a stack dump.
  - **The stub's 20-minute job.**
    - *Evidence is written only after the whole tests gate ends.* So a failure reaches the evidence only if the setup, the earlier gates, the race build and every package all finish within the job.
    - *The hung binary's margin.* It must launch within about 5 minutes of the job's start if it panics, and within about 3.5 if it dies at the backup's SIGQUIT (its alarm off, or stuck). A child process that inherited its stdout or stderr can keep the output pipe open after the binary exits; the go command then force-closes the pipe 1.5 minutes after the exit or the SIGQUIT, whichever is first. So a panic with such a child allows about 3.5 minutes too. It must launch within about 2 if it runs to the force-close at 18 minutes, which happens only when it catches or ignores SIGQUIT, or dies at SIGQUIT with such a child. Before this phase the margins were about 10, 9 and 8 minutes for the panic, the SIGQUIT and the force-close.
    - *Past that,* the job is cancelled with no evidence. A cancelled required check does not pass.
    - *A test checks* that the worst case per binary leaves 2 minutes inside the stub's limit.
  - **A package that needs more than 15 minutes** still fails. Raising the stub's limit would be a change to a CI template, a separate decision.
