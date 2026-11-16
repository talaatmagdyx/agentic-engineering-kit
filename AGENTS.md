# AEK contributor and agent rules

- Read `README.md`, relevant `docs/`, the task dossier and approved ADR before work.
- This repository is a **development-time kit**, not a runtime framework for consumer applications.
- Never execute implementation without recorded human design approval.
- Do not install unreviewed skills/plugins or send secrets/source to external MCP endpoints.
- Do not push, merge, deploy, change CI protections, or access production without explicit user approval.
- Every feature must have scoped acceptance tests and negative/security fixtures as applicable.
- Use Context7 for external version-sensitive APIs and verify against official sources.
- After implementation, Code Simplifier may edit only changed code; rerun tests.
- Independent reviewers are fresh-context and read-only. Track every finding.
- Gate outcomes must come from actual commands, not model confidence.
- If a tool/skill is unavailable, report it and use a documented approved alternative; never claim it ran.
- Stop after the approved phase and deliver evidence, decisions and next-phase proposal.
