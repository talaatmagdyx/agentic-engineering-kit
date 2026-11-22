# Agentic Engineering Kit (AEK)

> **Status:** beta. Phases 00 to 12 and the 0.2.0 hardening phases are built; the enforced adoption grade is unproven on any host (`docs/RELEASE-GATE.md`). **Version:** 0.2.0 (proposed, untagged). **Updated:** 2026-11-18.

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

The **MVP is documentation, portable skills, Claude adapter, local gates, baseline security defaults, and a Python profile**; it is **not** a multi-tenant agent SaaS, autonomous CI platform, Jira bot, or custom agent scheduler. Historical V2 is the first proving ground. Evaluate a second project before declaring all skill APIs stable.

## Example target execution

```text
Ticket → discovery (read-only) → verified design + ADR → HUMAN DESIGN APPROVAL
  → worktree + TDD → implementation → local gate → Code Simplifier
  → tests again → independent code/security/reliability reviews
  → finding reconciliation (max 3 rounds) → HUMAN PUSH APPROVAL
  → Draft PR → separate CI gate on the head SHA → HUMAN MERGE APPROVAL
  → branch protection → release approval
```

## Quick start

From a checkout of the kit (`docs/09` has the details and the limits):

1. `uv run --locked python -I scripts/verify.py --preflight` — are the pinned scanners on `PATH`?
2. `... verify.py --install <full kit SHA> --owner <kit owner> [--host github|bitbucket] --target <your repo>` — writes `aek.yaml`, the Claude settings and the CI stub.
3. Fill in the TEAM line of the `AGENTS.md` the install wrote, keep a kit checkout at the pinned revision (`docs/16`), and declare `adoption_grade` in `aek.yaml` yourself (`docs/09`, "Deciding the grade"). The project needs a `uv.lock`, `ruff.toml`, `pyrightconfig.json` and an `.importlinter` with at least one contract; `examples/python-service` shows each.
4. `... verify.py --consumer-check --target <your repo>` and `... verify.py --profile python --target <your repo> --evidence evidence.json`.
5. First task: follow the `README.md` the install wrote in `docs/tasks`. One folder per task, on a branch named after it (`PROJ-12-add-login`); the agent's `task-flow` skill walks the steps.
6. Validate with a disposable pilot repository before relying on any automation. Engineers joining a pilot start from [the one-page quickstart](docs/18-pilot-quickstart.md).
