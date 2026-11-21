# 02 — System architecture and extension contracts

## Architectural style

**Policy-as-code + Ports and Adapters.** Keep reusable contracts, policies, and templates separate from agent-client adapters. Never let a Claude-only API leak into portable skill content unless explicitly namespaced as an adapter.

```mermaid
flowchart TD
  E[Engineer / approved work item] --> P[Planner and Research]
  P --> D{Human design approval?}
  D -- No --> P
  D -- Yes --> I[Implementation Agent / isolated worktree]
  I --> T[Deterministic local gates]
  T --> S[Code Simplifier]
  S --> T2[Re-run impacted tests]
  T2 --> R[Fresh-context independent review]
  R --> F{Open findings?}
  F -- Yes --> I
  F -- No --> PA{Human push approval?}
  PA -- No --> X[Stop]
  PA -- Yes --> PR[Draft PR from the agent identity]
  PR --> C[Independent CI on the head SHA and branch protections]
  C --> H{Human merge approval?}
  H -- Yes --> M[Merge / governed release]
  H -- No --> X
```

## Logical components

| Component | Responsibility | Inbound contract | Outbound contract |
|---|---|---|---|
| Project bootstrap | Adopt a kit version | consumer repo + profile | manifest, policy, provenance |
| Skill registry | Portable skill catalog | `SKILL.md` | index + resolved skill references |
| Adapter: Claude | Translate workflow to Claude subagents/hooks | portable task/agent specs | `.claude/` artifacts |
| Context resolver | External docs verification | package/version + question | citation, version, access date, confidence |
| Task planner | Small-scoped plan | verified requirements | tasks, acceptance, risks, dependencies |
| Policy engine | Machine-checkable gate definitions | diff, metadata, evidence | pass/fail and reason codes |
| Verification runner | Execute approved scripts | profile + allowlisted commands | structured evidence |
| Review manager | New-context review/finding ledger | design, diff, tests | finding IDs and dispositions |
| CI adapter | Host-specific protected check | evidence + immutable commit SHA | provider-managed check status |
| Adoption manifest | Version pin and config | `aek.yaml` | resolved settings, provenance |

These are responsibilities, not ten programs. In the MVP most are host features or plain files:

| Component | MVP form |
|---|---|
| Project bootstrap | Pinned revision plus copied templates |
| Skill registry | The `skills/` directory |
| Adapter: Claude | Plugin manifest and agent files |
| Context resolver | Context7 MCP plus one skill |
| Task planner | A skill and a template |
| Policy engine | CI configuration |
| Verification runner | One `verify` entry point, extended per profile |
| Review manager | Reviewer roles, a brief renderer, the findings schema |
| CI adapter | One workflow template per host |
| Adoption manifest | A minimal `aek.yaml`: revision, profile, adoption grade |

The MVP builds only:

- two JSON Schemas, for evidence and findings;
- the `verify` entry point, whose checks include the lock file, the host version, template drift, the simplifier's scope and ledger consistency;
- one skill lint and one reviewer-brief renderer;
- CI templates for the chosen hosts;
- a settings template with deny fixtures;
- the plugin and marketplace manifests.

## Repository layout target

```text
agentic-engineering-kit/
  README.md  LICENSE  CHANGELOG.md  SECURITY.md  CONTRIBUTING.md
  AGENTS.md  CLAUDE.md  aek.yaml
  docs/ architecture/ decisions/ evaluations/
  skills/<skill>/SKILL.md
  agents/<role>.md
  profiles/python/            (go, ruby and typescript are planned, not built)
  templates/{requirements,design,adr,task,review,pr}/
  adapters/{claude,codex,github,bitbucket}/
  policies/{permissions,architecture,security,quality}/
  schemas/{task,evidence,finding,manifest}.json
  scripts/{verify,lint-skills}/
  .claude-plugin/{plugin.json,marketplace.json}
  tests/{contracts,integration,fixtures,golden-tasks}/
  examples/{python-service,consumer-project}/
```

The docs package contains illustrative artifacts, not the entire implemented structure.

`skills/` and `agents/` at the root follow the Claude Code plugin layout, so the same tree is both the portable core and the Claude delivery channel. A consumer pins one kit revision and receives it through a CI channel and a plugin channel (`docs/09`). The five role files live in `.claude/agents/`, and the plugin manifest lists them from there.

## Extension interfaces

**Skill**: folder with standards-compliant `SKILL.md`; callable through client discovery. Frontmatter uses only the six keys the Agent Skills standard defines. The required body headings are listed in `docs/03`, and evaluation fixtures live in `evals/` beside `SKILL.md`.

**Agent role**: bounded read/write tools and task purpose; no shared mutable workspace among parallel write agents.

**Language profile**: commands, artifacts, type-checking, test conventions and gate severity. Profiles are composable, overridable only through approved policy.

**SCM adapter**: returns immutable SHA, diff, PR metadata, review comments; push/write requires explicit approval; must support GitHub and Bitbucket separately.

**Evidence schema**: the field list in `docs/08` is the single source, implemented as `schemas/evidence.schema.json`; never credentials. Locally produced evidence is a claim until CI reproduces it (`docs/08`).

**Policy version**: the kit revision, a full commit SHA (`docs/09`), with optional project extensions. Mandatory rules are enforced by the code host only on an enforced-grade repository.

## Architectural decision records

ADR-001 to ADR-007 were checked against primary sources in Phase 00 (`docs/phase-00/RESEARCH.md`). ADR-008 to ADR-011 record the decisions that research led to; each has its own file in `docs/decisions/`. ADR-001 to ADR-007 are one-line decisions without files of their own; "accepted as provisional design" is the original wording and is treated as `accepted`.

| ADR | Decision | Status | Phase 00 outcome |
|---|---|---|---|
| 001 | Standalone repo, no application runtime dependency | accepted as provisional design | Confirmed |
| 002 | Portable skills standard, Claude-first adapter | proposed | Confirmed. The adapter is a plugin delivered at a pinned revision (ADR-009); the skill contract lives in the body |
| 003 | Deterministic gates separate from model reviewers | proposed | Confirmed and strengthened: CI is the only source of `pass` (`docs/08`) |
| 004 | Isolated worktrees, single-writer ownership | proposed | Confirmed with limits: a worktree starts from the default branch, shares saved approvals and is not a credential boundary |
| 005 | Pin external plugins and skills to audited revisions | proposed | Confirmed. The mechanism is corrected in `docs/03`, Pinning rules |
| 006 | Local-first MVP, no hosted orchestration | proposed | Confirmed. The tamper-resistant audit log moves post-MVP |
| 007 | SCM-specific write adapters; the GitHub review plugin is not presumed compatible with Bitbucket | proposed | Confirmed. The review step is provider-neutral and host enforcement is graded (ADR-008) |
| [008](decisions/ADR-008-enforcement-layers-and-adoption-grades.md) | Enforcement layers and adoption grades | accepted | New |
| [009](decisions/ADR-009-pinned-revision-two-channels.md) | One pinned kit revision, two delivery channels | accepted | New |
| [010](decisions/ADR-010-simplifier-engine.md) | The kit skill is the simplifier requirement | accepted | New |
| [011](decisions/ADR-011-review-independence.md) | Review independence levels; human approval is the proof | accepted | New |
| [012](decisions/ADR-012-approval-tokens.md) | Where each approval token is recorded, and what enforces it | accepted | Added after Phase 00 |
| [013](decisions/ADR-013-performance-reviewer-is-read-only.md) | The Performance Reviewer is read-only | proposed, pending owner approval | Added after Phase 00 |
| [014](decisions/ADR-014-kit-native-tdd-and-requirements-skills.md) | TDD and requirements skills are written in the kit | proposed, pending owner approval | Added after Phase 00 |
| [015](decisions/ADR-015-hardening-0.2.0-contracts.md) | Four contracts added in 0.2.0 | decisions 3 and 4 accepted 2026-11-21; 1 and 2 proposed | Added after Phase 00 |

## Key failure model

External doc unavailable → mark source unverified and hold API-critical changes (L1: a skill instruction); plugin absent → documented fallback, not silent skip; agent context lost → restore from repo task/evidence files; reviewer disagreement → bounded rounds then human; CI unavailable → merge is blocked on an enforced-grade repository; permission denied → stop instead of retrying with elevated privilege.
