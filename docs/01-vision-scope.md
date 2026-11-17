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

Portable skill packages; Claude Code subagent templates; project rules; Context7 research workflow; Code Simplifier invocation; provider-neutral independent review workflow; Python language profile; a minimal consumer manifest; a local verification command; validation and evidence formats; docs, examples and onboarding; supply-chain controls.

## Non-goals MVP

Running arbitrary production deployments; replacing CI, Git, Jira, Bitbucket, GitHub or code hosting; building a proprietary LLM router; autonomous account provisioning; building an agent model; running a permanent cloud control plane; guaranteeing model correctness; providing legal or security certification.

## Success criteria

- A new repo adopts a pinned kit without copying private business logic.
- A fresh agent can reproduce a passing test result from recorded instructions.
- An agent cannot merge or deploy solely because it generated a positive review. This holds only on an enforced-grade repository (`docs/09`).
- No approved design means no write-capable implementation handoff.
- All review findings have an explicit outcome and resolution reference.
- Same test task across two supported projects shows portable skills with minimal project-specific changes.
- Kit removal leaves the application's production runtime functional.

## Constraints

Default-deny secrets/production access; source licenses respected; portable core with thin adapters; fresh-context independent review; one modification owner per file/worktree; human approvals for sensitive actions; finite agent iteration budget.

## Owner decisions (2026-11-16)

Recorded from the project owner. They constrain every later phase.

| Topic | Decision |
|---|---|
| Code hosts | Consumers use GitHub and Bitbucket Cloud; the kit supports both |
| Bitbucket plan | Premium |
| Kit repository | A private repository on a personal GitHub account, on the GitHub Free plan |
| Claude plan | Any; the kit must work without managed settings |
| Push model | The agent pushes under its own identity and the owner approves its pull requests |
| Developer systems | macOS, Linux, Windows with WSL2, native Windows |
| Native Windows | Open. Asked twice; to be decided later |
| License and visibility | Apache-2.0, private for now |
| How other teams' repositories receive the kit's CI gates | To be decided in Phase 10 |

What follows from them:

- **The kit's own repository is advisory grade** (`docs/09`). A private repository on GitHub Free has no branch protection, rulesets or code owners. It becomes protectable on GitHub Pro, in an organisation, or as a public repository, and even then a sole owner can switch the protection off. Until then the agent's machine account, having write access, can push to the default branch and merge its own pull request. Only instructions and local best-effort rules stand in the way.
- **Every local control is L2** (`docs/07`), because no Claude plan can be assumed. Managed settings are optional hardening.
- **The agent identity is a required build item.** It is either a GitHub App installed on this repository, or a machine account: GitHub's terms allow one free machine account per person, and a collaborator on a personal private repository gets write access only.
- **Only the owner's own repositories can consume the kit's CI gates until Phase 10 decides where the kit lives.** A private personal repository can share CI workflows only with the same owner's other private repositories, and Bitbucket imports pipeline definitions only inside one workspace, by branch or tag. The Phase 12 pilot depends on that decision.
- **Organisation-level required workflows are documented for GitHub Enterprise only.** Treat them as unavailable on GitHub Team.

The sources for these facts are in `docs/phase-01/PHASE.md`.
