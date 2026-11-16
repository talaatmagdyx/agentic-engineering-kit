# 11 — Developer operations, maintainability and observability

## Local-first operations

AEK should function without a long-running control plane. On-demand processes read immutable config, run preapproved tooling and emit evidence files. Do not send private source, trace contents or model prompts to external dashboards by default.

## Telemetry (optional, opt-in)

Instrument run IDs, phase, kit version, profile, tool category, durations, gate outcomes, reviewer rounds, interruptions and human escalations. Avoid collecting file contents, secrets, ticket descriptions and user identity as metric labels. Use OpenTelemetry with local collector/Grafana only where requested and approved; offline file-based metrics are acceptable.

## Health indicators

Adoption completion rate; deterministic gate pass rate; post-simplification regression rate; independent review findings per diff; escaped defects; average review cycles; percentage of unverified doc claims; unauthorized-action denial rate; false-positive and false-negative reviewer outcomes; total developer cycle time with human wait separated.

## Runbooks

**Docs provider outage:** stop version-critical SDK implementation or switch to pinned official docs with review; record fallback.

**Reviewer unavailable:** no self-approval; seek human reviewer or run approved alternative fresh-context model; mark gap.

**CI down:** hold PR/merge; never rely on local 'passed' status as substitute.

**Malicious skill detected:** quarantine pinned revision, revoke credentials, inspect logs and touched files, rotate secrets and rollback.

**Agent loop:** stop after configured round/budget; preserve task dossier; escalate with conflicting findings.

**Tool version drift:** reproduce in disposable repo, update compatibility matrix and fixtures, release a pinned patch.

## Maintenance cadence

Before each kit release: check upstream changes/license/security advisories, plugin compatibility, behavior fixtures, budget, docs and rollback. Monthly: check review effectiveness and gate bypass tests. Quarterly: revisit architectural assumptions based on actual project results.
