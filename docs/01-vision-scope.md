# 01 — Product vision, users and scope

## Problem

AI coding workflows are inconsistent across repositories. Their instructions are duplicated, reviews are not independent, test claims lack evidence, permissions are too broad, and tools are installed without supply-chain review. Every team reinvents prompts and review workflows, creating drift and avoidable incidents.

## Vision

**Any engineer can bootstrap a repository with a secure, verifiable, reusable agentic SDLC in minutes**, while retaining architectural control and human authority over significant changes.

## Users and jobs to be done

- **Backend engineers**: move an approved ticket to a tested, reviewable change with less repetitive work.
- **Tech leads / architects**: ensure architecture discussions, ADRs and contract compatibility precede implementation.
- **Security / SRE**: have deterministic prevention and auditable proofs, not just model-generated assertions.
- **Agent authors**: package and evaluate reusable skills, independent of consumer projects.
- **Repo maintainers**: version, audit, update, and roll back AEK without coupling it to the application runtime.

## In-scope MVP

Portable skill packages; Claude Code subagent templates; project rules; Context7 research workflow; Code Simplifier invocation; independent PR review workflow with Git/Bitbucket fallback; Python language profile; configuration schema; a local verification command; validation and evidence formats; docs, examples and onboarding; supply-chain controls.

## Non-goals MVP

Running arbitrary production deployments; replacing CI, Git, Jira, Bitbucket, GitHub or code hosting; building a proprietary LLM router; autonomous account provisioning; building an agent model; running a permanent cloud control plane; guaranteeing model correctness; providing legal or security certification.

## Success criteria

- A new repo adopts a pinned kit without copying private business logic.
- A fresh agent can reproduce a passing test result from recorded instructions.
- An agent cannot merge or deploy solely because it generated a positive review.
- No approved design means no write-capable implementation handoff.
- All review findings have an explicit outcome and resolution reference.
- Same test task across two supported projects shows portable skills with minimal project-specific changes.
- Kit removal leaves the application's production runtime functional.

## Constraints

Default-deny secrets/production access; source licenses respected; portable core with thin adapters; fresh-context independent review; one modification owner per file/worktree; human approvals for sensitive actions; finite agent iteration budget.
