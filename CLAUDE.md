@AGENTS.md

# Claude Code adapter for AEK

Treat `AGENTS.md` as the core engineering policy and consult relevant docs on demand. Use `docs/05-workflow.md` for state transitions and `docs/08-quality-gates.md` for evidence. Start in read-only discovery. Prefer relevant portable `skills/` instructions; do not load all docs/skills simultaneously. Use Context7 for version-sensitive SDK work, scoped Code Simplifier after changes, and fresh read-only agents for independent review. Never self-approve, bypass CI, or push/deploy without explicit authorization. If approved scope is exhausted, stop and return evidence rather than proceeding automatically.
