# Example consumer integration (design only)

`historical-v2` adopts pinned `agentic-engineering-kit` at **development time**. It has its own `AGENTS.md`, scoped architecture, profile and approvals, while Kit holds reusable skills/review policy. Runtime image and production deployment contain **no kit code**.

Illustrative adoption sequence:

1. Pin audited AEK release in consumer manifest.
2. Import validated skill registry and Claude adapter.
3. Add project-specific requirements: zero legacy changes, isolated canary, PostgreSQL truth, Restate orchestration, transactional outbox.
4. Run a disposable end-to-end agent task under permissions and CI gates.
5. Measure whether kit is useful; propose generalizable improvements upstream instead of copying app-specific logic into AEK.
