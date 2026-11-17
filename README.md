# Agentic Engineering Kit (AEK)

> **Status:** Proposed specification, not a shipped product. **Version:** 0.1.0-design. **Updated:** 2026-11-17.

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

## Quick start (once implemented)

1. Audit toolchain and third-party skills; pin their revisions.
2. Select a language profile and pin one kit revision by commit SHA (`docs/09`).
3. Add `AGENTS.md`, `CLAUDE.md`, `aek.yaml`, and CI policies to your consumer repository.
4. Run `verify` for your profile when it is delivered.
5. Validate with a disposable pilot repository before relying on any automation.

**Important:** `verify` is a **proposed interface**, not an implemented command in this documentation package.
