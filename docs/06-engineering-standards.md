# 06 — Software architecture, design patterns, maintainability

## Core rule

Choose the simplest design that satisfies requirements, failure cases and change boundaries. **Patterns are tools, not quotas.** An agent proposing a pattern must state the problem, alternatives, tradeoff and test proving the boundary.

## Required principles

- **Explicit domain boundaries**: business rules do not import infrastructure frameworks.
- **Dependency inversion**: application depends on narrowly defined ports, implementations sit in adapters.
- **Single responsibility** for modules; cohesion over giant god services.
- **Composition over inheritance**, especially for behavior variations.
- **SOLID** pragmatically; **KISS/YAGNI** prevent speculative frameworks; **DRY** only after semantic duplication demonstrated.
- **Typed contracts**, validation at trust boundaries, explicit error taxonomy, timeouts and cancellation semantics.
- **Testable pure logic**, deterministic fixtures, dependency injection at composition root.
- **Observability as a contract**: bounded cardinality and no sensitive payload logging.
- **Performance-aware**: measure rather than guess; preserve benchmark baselines when changing hot paths.

## Pattern selection guide

| Problem | Candidate | Anti-pattern to avoid |
|---|---|---|
| External SDK/provider variation | Adapter + Strategy | Provider conditionals scattered across business services |
| Durable multi-step execution | Workflow/state machine | Implicit transitions in ad hoc booleans |
| Database transaction boundary | Unit of Work | Independent commits across linked business writes |
| Domain persistence contract | Repository | Generic repository per table without actual benefit |
| Reliable DB → broker events | Transactional Outbox | Commit followed by untracked best-effort publish |
| Stable external integration contract | Anti-corruption layer | Coupling domain models to vendor JSON |
| Multiple input sources | Ports + protocol interface | Framework types in domain |
| Repeated cross-cutting behavior | Decorator/middleware | Reimplement retries in every service |

Never impose a Repository or Factory when one clear query function suffices. Avoid generic `BaseService`, reflection-heavy registries, magic decorators and premature microservices.

## Architecture fitness tests

- Domain imports no adapter, network, SDK or storage modules.
- Application imports ports, never concrete implementations outside composition roots.
- No cyclic dependencies.
- All public contracts validated at boundaries.
- All external side effects have timeout/error classification, idempotency policy and tracing.
- All multitenant DB accesses validate identity and routing independently of payload-supplied names.

## Language profiles

**Python:** Python 3.12+, `uv` lock, Ruff format/lint, Pyright (or approved equivalent) on a supported Node LTS, pytest, Hypothesis, Testcontainers where applicable, import-linter contracts for architecture boundaries, OSV-Scanner on `uv.lock` for dependency audit, Gitleaks for secrets; async cancellation and pool ownership verified. Python tools are pinned in the consumer's lockfile and uv's `required-version` is set. Semgrep is a Python package and is locked with them. Tools that are not Python packages, such as Gitleaks and OSV-Scanner, are pinned by version and by the `sha256` of their release archive (`docs/03`), and `verify` checks both. CI runs `uv sync --locked`. Prefer `Protocol` for small ports, dataclasses/Pydantic only where they earn their complexity. One SQL transaction owns one business atomicity boundary. Tests that need Docker, including Testcontainers, run in CI: Docker does not work inside the agent's sandbox.

**Go** (built, ADR-016): `gofmt -l -d` on every `.go` file in scope outside `vendor/` and `testdata/` (which the go command skips too), `go vet ./...`, `go test -race -count=1 -timeout=15m -json ./...`, Gitleaks for secrets and OSV-Scanner on `go.mod` for dependency audit, with the same evidence and the same rules as Python: a missing tool, nothing to check (no test that ran, no package matched) or an environment that stopped the gate (a Go older than `go.mod` needs, no cgo for the race detector, no network for a module, an unwritable cache) is `blocked`. The consumer's `go.mod` decides the Go toolchain: its `go` line is a floor, and a `toolchain` line pins the version CI installs; the gates run the `go` on `PATH` and the `gofmt` of its `GOROOT` with `GOTOOLCHAIN=local`, `GOENV=off`, `GOWORK=off` and `GOFLAGS` cleared, so neither `go.mod` nor the environment can make them fetch another toolchain or change their flags, and record `GOVERSION` and `GOROOT`. golangci-lint, staticcheck and govulncheck are not part of it yet: each needs its own owner decision. Prefer table tests and context propagation.

The two profiles below are planned, not built: a repository whose language has no profile has its code gates blocked.

**Ruby/Rails:** RuboCop, RSpec/Minitest, Brakeman, Bundler audit, service-specific test/contracts. Avoid importing Python conventions as rules.

**TypeScript:** ESLint, typecheck, test runner, dependency checks. Run Code Simplifier with stack-aware guidance.

Design review must check pattern suitability, not merely whether patterns appear.
