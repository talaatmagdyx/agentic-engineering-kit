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
| CI adapter | Host-specific protected check | evidence + immutable commit SHA | signed/provider-managed check status |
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
  profiles/{python,go,ruby,typescript}/
  templates/{requirements,design,adr,task,review,pr}/
  adapters/{claude,codex,github,bitbucket}/
  policies/{permissions,architecture,security,quality}/
  schemas/{task,evidence,finding,manifest}.json
  scripts/{bootstrap,doctor,verify,lint-skills}/
  tests/{contracts,integration,fixtures,golden-tasks}/
  examples/{python-service,consumer-project}/
```

The docs package contains illustrative artifacts, not the entire implemented structure.

`skills/` and `agents/` at the root follow the Claude Code plugin layout, so the same tree is both the portable core and the Claude delivery channel. A consumer pins one kit revision and receives it through a CI channel and a plugin channel (`docs/09`). The three illustrative role files currently live in `.claude/agents/`; they move to `agents/` when the plugin is built in Phase 04.

## Extension interfaces

**Skill**: folder with standards-compliant `SKILL.md`; callable through client discovery. Frontmatter uses only the six keys the Agent Skills standard defines. Triggers, inputs, outputs, constraints and permissions are required headings in the body, and evaluation fixtures live in `evals/` beside `SKILL.md`.

**Agent role**: bounded read/write tools and task purpose; no shared mutable workspace among parallel write agents.

**Language profile**: commands, artifacts, type-checking, test conventions and gate severity. Profiles are composable, overridable only through approved policy.

**SCM adapter**: returns immutable SHA, diff, PR metadata, review comments; push/write requires explicit approval; must support GitHub and Bitbucket separately.

**Evidence schema**: the field list in `docs/08` is the single source; never credentials. Locally produced evidence is a claim until CI reproduces it (`docs/08`).

**Policy version**: immutable release ID, optional project extensions, enforced server-side for mandatory rules.

## Architectural decision records

- ADR-001: standalone repo and no application runtime dependency — accepted as provisional design.
- ADR-002: portable skills standard, Claude-first adapter — proposed.
- ADR-003: deterministic gate separation from model reviewers — proposed.
- ADR-004: isolated worktrees with single-writer ownership — proposed.
- ADR-005: pin external plugins/skills to audited revisions — proposed.
- ADR-006: local-first MVP, no hosted orchestration — proposed.
- ADR-007: SCM-specific write adapters; GitHub PR review plugin not presumed compatible with Bitbucket — proposed.

## Key failure model

External doc unavailable → mark source unverified and block API-critical changes; plugin absent → documented fallback, not silent skip; agent context lost → restore from repo task/evidence files; reviewer disagreement → bounded rounds then human; CI unavailable → cannot merge; permission denied → stop instead of retrying with elevated privilege.
