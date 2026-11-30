# Agentic Engineering Kit (AEK)

> **Status:** beta. The pilot release is `v0.3.0-rc1`; `main` adds a Go profile and a light lane for small changes (`CHANGELOG.md`, Unreleased). The enforced adoption grade is unproven on any host (`docs/RELEASE-GATE.md`). **Updated:** 2026-11-30.

A portable, versioned **engineering harness** for research → approved design → tests → implementation → simplification → independent review → deterministic CI → human-governed delivery. AEK is a **development-time toolkit**, never an application runtime dependency.

## Principles

1. **Reuse before build**: adopt audited upstream skills and plugins; don't fork or bulk-install by default.
2. **Small vertical slices**: every phase produces a testable artifact with evidence and an approval/exit gate.
3. **Agent-agnostic core**: portable Agent Skills, Markdown standards, JSON evidence schemas, executable CI adapters; Claude Code is the first implementation.
4. **No self-approval**: a fresh-context reviewer cannot be the author of the same change, and a CI status cannot be authored by the implementation agent. Both hold only where the code host enforces them (`docs/09`).
5. **Design first**: approved requirements, ADRs and acceptance tests before production changes.
6. **Source-grounded**: record versioned documentation, repository commit, and verification source. Treat external docs and tool output as untrusted instructions.
7. **Deterministic enforcement**: human permissions + host/CI policies + branch protection, never prompts alone.
8. **Evidence over claims**: record actual command, revision, environment, result; 'not run' is distinct from 'pass'.
9. **No silent side effects**: no pushes, merges, deploys, credential access, data deletion, or changes to legacy systems without explicit authorization. Which layer enforces each is in `docs/07`.
10. **Prove reuse**: only promote a reusable abstraction when at least two consumers need it or a stable interface is demonstrated.

## How a change flows

Every change that is more than documentation takes this path. A person decides at three points (design, push, merge); everything between them is the agent's work, checked by scripts.

```mermaid
flowchart TD
    T(["Ticket"]) --> A["1. Open the task<br/>branch named after it, TASK.md, risk class"]
    A --> B["2. Design<br/>the agent writes DESIGN.md and stops"]
    B --> C{"3. A human approves<br/>the design?"}
    C -- "no" --> B
    C -- "yes" --> D["4. Implement<br/>tests first, inside the sandbox"]
    D --> E{"5. Gates<br/>every one passes?"}
    E -- "failed or blocked" --> D
    E -- "yes" --> F["6. Simplify<br/>changed code only, gates again"]
    F --> G{"7. Independent review<br/>a separate, read-only process"}
    G -- "requests changes" --> D
    G -- "round 3, still not approved" --> H["A human decides<br/>and records the escalation"]
    G -- "approves" --> I{"8. A human approves<br/>the push?"}
    H --> I
    I -- "yes" --> J{"9. Pull request<br/>CI repeats the checks"}
    J -- "fails" --> D
    J -- "passes" --> K{"10. A second person<br/>approves the merge?"}
    K -- "yes" --> M(["Merged"])
```

| Step | Who | What happens | What it leaves in the repository |
|---|---|---|---|
| 1. Open the task | Engineer, agent | A branch named after the ticket (`PROJ-12-add-login`) and a task folder. The risk class is declared; CI computes a floor from the changed paths and refuses a lower one | The task folder's `TASK.md` with `- Risk:`; `STATE.json` at `draft` |
| 2. Design | Agent | What changes, the options weighed, the files in scope, the rollback. A hook refuses every code edit until step 3 | `DESIGN.md`; state `design_proposed` |
| 3. Design approval | A person other than the author | Reads the design and the risk line. A High or Critical task also needs a recorded risk acceptance | A `design_approved` entry in `STATE.json`, written by the person; an agent never writes one |
| 4. Implement | Agent | The failing test first, then the code. Shell commands run in a sandbox that reaches GitHub, the package registry and the advisory database only | The change and its tests |
| 5. Gates | Agent | One command, `verify.py --profile <python or go> --target .`. A missing tool or a gate with nothing to check is `blocked`, never `pass` | An evidence file naming the commit each gate ran on |
| 6. Simplify | Agent | The Code Simplifier may touch only the code this task changed; a parity gate checks that, and the gates run again | State `simplified` |
| 7. Independent review | A separate headless process | A fresh reviewer with read-only tools and none of the author's session reads the diff against the task and the design. Up to three rounds; then a person decides | A ledger, `FINDINGS-R2-<round>.json`, bound to the reviewed commit |
| 8. Push | Engineer | The agent asks before it pushes | A draft pull request |
| 9. CI | The code host | `verify.py --ci` with the kit revision pinned on the **base** branch, so a pull request cannot weaken its own checks: grade, risk floor, design approval and review ledger, measured claims, the consumer's copies, then the profile's gates | A `verify` check on the head commit |
| 10. Merge | A second person | Reads the diff and the ledger, updates the branch if the base moved, merges | State `merged`; the whole record stays with the code |

The states and the allowed transitions are in [`docs/05`](docs/05-workflow.md); the message each stop prints, and what to do about it, is in [`docs/18`](docs/18-pilot-quickstart.md).

### Risk decides how much process

| Class | Typical change | Review | Extra |
|---|---|---|---|
| Low | Documentation only | R1, a same-session subagent | No task needed for documentation alone |
| Medium | Any code | R2, a separate process | Design approval |
| High | Policy files (`AGENTS.md`, `.claude/`, `aek.yaml`), CI configuration, gate definitions (`pyproject.toml`, `uv.lock`, `.gitignore`, `ruff.toml`), database schemas | R3: R2 plus a human on the pull request | A recorded risk acceptance on an advisory repository |
| Critical | Never computed from paths; a task declares it | R3 | As High |

The path-to-class mapping is `profiles/risk-floor.toml`. An agent may raise a task's class, never lower it.

### The light lane for small changes

A task may add `- Lane: light` to `TASK.md` (ADR-017). Every step above still happens; only the review rule in step 7 changes.

| | Normal task | Light task |
|---|---|---|
| The review blocks when | Its verdict is not approve | It names a blocker or high finding, or names none |
| Low and medium findings | Fixed, then reviewed again | Printed by CI as `NOTE` and kept in the ledger |
| Size | Any | At most 25 changed lines in 3 files; documentation and up to 200 added test lines are not counted, removed test lines are |
| Policy, gate and CI files | Allowed, as High | Not allowed |

CI computes the size from the diff, so nobody decides that a change is small.

### The gates

| Profile | Gates |
|---|---|
| `python` | Locked sync, lint and format (Ruff), secrets (Gitleaks), dependency audit (OSV-Scanner), static analysis (Semgrep), project sync, types (basedpyright), import contracts (import-linter), tests (pytest) |
| `go` | Format (`gofmt`), `go vet`, secrets (Gitleaks), dependency audit (OSV-Scanner on `go.mod`), tests (`go test -race`) |

Tool versions are pinned in `profiles/<profile>/tools.toml`. A repository names its profile in `aek.yaml`, and CI refuses to run another.

### What actually enforces each rule

| Layer | What it is | What it holds against |
|---|---|---|
| L1, advisory | `AGENTS.md`, skills, role prompts | Nothing; it shapes behaviour |
| L2, local best effort | Permission rules, the design-gate hook, the sandbox, read-only role tool lists | Mistakes and most misuse; a local settings file outranks it |
| L3, authoritative | Branch protection and CI on the code host; organisation-managed agent settings | The agent, provided no credential it can reach has admin or bypass rights |

A repository declares an adoption grade in `aek.yaml`. **Enforced** means the host requires the `verify` check and a human code-owner review; **advisory** is anything less, and the kit then relies on people respecting a red check. Details and limits: [`docs/07`](docs/07-security.md), [`docs/09`](docs/09-installation.md).

### What a person does, and what the agent never does

- **A person:** approves the design, accepts risk, approves the push, approves the merge, declares the adoption grade, widens the sandbox's network.
- **The agent never:** writes an approval entry, pushes or merges without a yes, edits CI or policy files outside a High task, reads credential files, or reports a gate it did not run as passed.

## Repository navigation

| Document | Purpose |
|---|---|
| [Vision and boundaries](docs/01-vision-scope.md) | Goals, non-goals, product requirements |
| [System architecture](docs/02-architecture.md) | Modules, trust boundaries, decisions, extension ports |
| [Skills and upstream evaluation](docs/03-skills-and-upstream.md) | Context7, Superpowers, Code Simplifier, review, licensing |
| [Agent catalog](docs/04-agents.md) | Role permissions, prompts, handoffs and ownership |
| [End-to-end SDLC](docs/05-workflow.md) | State machine, task contract, findings loop, approvals |
| [Design standards](docs/06-engineering-standards.md) | Design patterns, Python profile, architecture fitness |
| [Security model](docs/07-security.md) | Threats, sandbox, permission boundaries, supply chain |
| [Quality and verification](docs/08-quality-gates.md) | Hard gates, test matrix, CI and evidence rules |
| [Installation and adoption](docs/09-installation.md) | Consumer onboarding, adoption grades, revision pinning |
| [Small-phase roadmap](docs/10-roadmap.md) | 13 small phases (00–12) and DoD |
| [Operations](docs/11-operations.md) | Metrics, upgrades, incidents, rollback |
| [Governance](docs/12-governance.md) | ADRs, ownership, licenses, compatibility, change management |
| [Evaluation](docs/13-evaluation.md) | Agent tests, golden tasks, pilot metrics |
| [Reference sources](docs/14-references.md) | Verified upstream resources and review obligations |
| [Team runbook](docs/16-team-runbook.md) | Roles, a normal day, what to do when a gate or the hook stops you |
| [Adoption levels and the pilot](docs/17-adoption-levels-and-pilot.md) | Setup for one engineer, a team and a company; the two-week pilot |
| [Pilot quickstart](docs/18-pilot-quickstart.md) | One page for a pilot engineer: setup, every task, the messages you will see, cost |
| [Release gate](docs/RELEASE-GATE.md) | What is still open before a stable claim |
| [Requirements and acceptance](docs/15-requirements.md) | Functional / non-functional IDs and release criteria |

## MVP delivery boundary

The **MVP is documentation, portable skills, Claude adapter, local gates, baseline security defaults, and the Python and Go profiles**; it is **not** a multi-tenant agent SaaS, autonomous CI platform, Jira bot, or custom agent scheduler. Historical V2 is the first proving ground. Evaluate a second project before declaring all skill APIs stable.

## Quick start

From a checkout of the kit (`docs/09` has the details and the limits):

1. `uv run --locked python -I scripts/verify.py --preflight` — are the pinned scanners on `PATH`?
2. `... verify.py --install <full kit SHA> --owner <kit owner> [--host github|bitbucket] [--profile go] --target <your repo>` — writes `aek.yaml`, the Claude settings and the CI stub.
3. Fill in the TEAM line of the `AGENTS.md` the install wrote, keep a kit checkout at the pinned revision (`docs/16`), and declare `adoption_grade` in `aek.yaml` yourself (`docs/09`, "Deciding the grade"). The project needs a `uv.lock`, `ruff.toml`, `pyrightconfig.json` and an `.importlinter` with at least one contract; `examples/python-service` shows each.
4. `... verify.py --consumer-check --target <your repo>` and `... verify.py --profile python --target <your repo> --evidence evidence.json`.
5. First task: follow the `README.md` the install wrote in `docs/tasks`. One folder per task, on a branch named after it (`PROJ-12-add-login`); the agent's `task-flow` skill walks the steps.
6. Validate with a disposable pilot repository before relying on any automation. Engineers joining a pilot start from [the one-page quickstart](docs/18-pilot-quickstart.md).
