# Phase 13 — Review outcome

- **Approved commit:** `35167e0741905b68bbcb4b89e6b72ccdbc71a272`, approved by all three R3 reviewers (code, security, reliability) in round 4 on 2026-11-24.
- **Rule:** High risk, R3: independent code, security and reliability reviews by fresh-context, read-only reviewers; the owner approves the merge. A round with a blocker or high finding is followed by fixes and a new round.
- **This file** is added after approval and changes no reviewed file.
- **Merge condition the reviewers set:** the kit's own CI passes on the pull request at this commit.

## Rounds

| Round | Commit | Code | Security | Reliability | Findings that led to the next round |
|---|---|---|---|---|---|
| 1 | `d97bdca` | approve | request changes | approve | High: the Go module hosts on the sandbox list, with `go mod download` allowed, were a channel to any host (the proxy fetches `<host>/<path>?go-get=1`). Owner: downloads leave the sandbox (amendment 2). Mediums: `--consumer-check` ignored `--profile`, CRLF manifests, no test run read as pass, environment failures read as code failures, the kit's CI had no Go |
| 2 | `9670d46` | approve | approve | approve | Owner chose to fix the mediums: a gofmt batch killed by a signal could read as pass; test output could make a failure read as the environment; overstated docs on the ask rules and downloads |
| 3 | `cc6fe09` | approve | approve | approve | Owner chose to fix the rest: patterns matched compiler text; per-package idle tests; subtest names with "/"; the human download step without a go.mod review |
| 4 | `35167e0` | **approve** | **approve** | **approve** | None above medium |

## Deferred findings (a follow-up phase)

Recorded, not applied, so the approved commit stays final.

| From | File | Note |
|---|---|---|
| Code r4, Reliability r4 | `scripts/go_profile.py` | A package whose `_test.go` files hold only benchmarks or examples without output, or whose tests all skip on this platform, blocks the tests gate. Fails safe; needs an owner decision on the rule |
| Security r4 | `scripts/go_profile.py` | Test code can forge test2json events (a `\x16`-framed line from `TestMain`, or `flag.Set("test.run", …)`), so a failing test reads as passed. `TestMain` is Medium on the risk floor while `conftest.py` is High |
| Security r4 | `scripts/consumer.py` | `--consumer-check` accepts `proxy.golang.org`, `sum.golang.org` and other Go proxies as an added domain; docs/09's one-edit rule has no Go caveat |
| Security r4 | `docs/07`, `docs/06` | A sandboxed agent can still fetch modules hosted on github.com with `GOPROXY=direct`; the gates inherit `CC`, `GOOS`, `GOPROXY`, `GOMODCACHE` and others |
| Security r4 | `templates/claude-settings-go.json` | The shared-cache caution is documentation only; the default Go cache, settings file and `go.work` are not in `denyWrite` |
| Security r4 | `templates/ci/github-verify-go.yml` | No minimum toolchain version; an old toolchain from the PR's `go.mod` (High) reopens cgo build-time bugs |
| Reliability r4 | `tests/test_go_profile.py` | The CI step's duration and the 20-minute limit are unmeasured; the test pool starts cold; no per-case timeout |
| Reliability r4 | evidence | The real OSV-Scanner has not audited a `go.mod` with requirements (it may report the standard library); the download-then-offline workflow and the sandbox behaviour are unshown |
| Code r4 | `tests/test_go_profile.py` | The `TestMain` attribution fixture and the `ErrForbidden` fixture would pass even if their property regressed; the unit tests carry it |
| Code r4 | `docs/phase-13/PHASE.md` | Stricter choices recorded only in the notes (`-json`, `GOENV=off`/`GOWORK=off`/`GOFLAGS=`, `.golangci.toml`/`.json`, the `GOFLAGS=` ask rule) await the owner's acknowledgement at merge |
