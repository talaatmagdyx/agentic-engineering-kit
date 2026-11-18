# 04 — Specialized agents and responsibility matrix

## Agent contract

Every agent definition includes: name, goal, trigger, allowed paths, allowed tools, explicit prohibited actions, input contract, output artifacts, maximum iteration/time budget, escalation policy, and evaluation tests. Agents are short-lived roles, not separate authorities.

The Architect and the Code, Architecture, Security, Reliability, Performance and SRE Reviewers are read-only: each declares `tools: Read, Grep, Glob` and nothing else. Prose such as "never edit source" is not a control. These roles return their deliverable as output and write nothing; the caller writes it to disk: the main session, or a script when the role runs as a separate process. The Researcher also needs the documentation tools and is not given edit tools. The Performance Reviewer runs nothing: a deterministic gate step runs the benchmarks and the reviewer reads their recorded output, as the Security Reviewer reads scanner output (ADR-013).

| Role | Primary job | Read/write policy | Deliverable |
|---|---|---|---|
| Orchestrator | Decompose work, track phase gates | metadata/read; may not bypass CI | plan, handoffs, status |
| Researcher | Validate facts and versioned docs | read-only/network allowlisted | source ledger, unknowns |
| Architect | Requirements, options, contracts, ADRs | read-only; returns drafts as output | design and tradeoffs |
| Implementer | Build one approved bounded task | isolated worktree; scoped edits | diff, tests, commit |
| QA/Test | Establish executable acceptance and failure tests | tests/fixtures; controlled code changes | reproducible proof |
| Simplifier | Remove incidental complexity, preserve behavior | newly changed files only | smaller diff and parity evidence |
| Code Reviewer | Bugs, correctness, maintainability | fresh read-only context | findings with line refs |
| Architecture Reviewer | Boundary and design checks | read-only | violations, justified exceptions |
| Security Reviewer | Threats, secrets, injection, SCM permissions | read-only; reads scanner output produced by the gate step | severity, reproduction, remediation |
| Reliability Reviewer | Idempotency, retries, crash behavior, data loss | read-only | failure matrix and findings |
| Performance Reviewer | Regressions and unbacked performance claims, judged against recorded benchmarks | read-only; reads benchmark output produced by the gate step | findings and the measurements that are missing |
| SRE Reviewer | Observability, deployment and rollback | read-only in MVP | runbook and readiness |

## Handoff protocol

Each handoff must include `task_id`, `base_sha`, `scope`, `approved_design`, `acceptance_criteria`, `commands`, `inputs`, `produced_artifacts`, `open_findings`, `blocked_actions`. Reviewer receives a **fresh context** and cannot use the implementer's self-justification as sole evidence. Read-only reviewers receive the diff and scanner outputs as file paths produced by the deterministic gate step; they execute nothing. The review level (R1, R2 or R3) follows the risk class; see `docs/08`.

## Concurrency

Parallelize independent read-only investigations. For parallel implementation, use separate worktrees/branches with non-overlapping file ownership; merge/rebase serially and rerun gates. Never let reviewers edit implementation branches. Each reviewer can run up to one pass per changed revision; new diff requires new review.

## Findings resolution

Status choices: `open`, `fixed`, `accepted_risk`, `disputed`, `not_applicable`, `escalated`. Every state change contains actor, rationale, evidence, revision. A blocker may not be marked `fixed` without objective proof, or `accepted_risk` without explicit human risk acceptance. The rule is L1; the human approval on the pull request is the control. After three unresolved review cycles, pause and escalate.

## Scope of autonomy

May autonomously read, plan, create local test files, run approved tests, and commit locally according to task policy. Must request human approval for push, PR creation where sensitive, external services, package installation with scripts, secrets, migrations, production data, deployment, merging and destructive commands. No permission escalation by creating helper scripts. An approved push uses the agent's own identity, never the developer's account (`docs/05`).

## Roles the kit ships

`architect`, `code-reviewer`, `security-reviewer`, `reliability-reviewer` and `performance-reviewer` are role files in `.claude/agents/`, delivered by the plugin. The other rows of the table are responsibilities of the main session or of a human, with no role file. The Architecture Reviewer's checklist is the `architecture-review` skill, run by the `architect` role.
