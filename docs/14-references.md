# 14 — Upstream references and verification record

Researched 2026-11-16. Treat versions, installation commands and supported clients as changeable; recheck official docs at implementation time.

- [Agent Skills specification](https://github.com/agentskills/agentskills/blob/main/docs/specification.mdx) — skill directory/frontmatter and progressive disclosure.
- [Claude Code customization guide](https://claude.com/resources/articles/steering-claude-code-skills-hooks-rules-subagents-and-more) — when to use instructions, skills, hooks and subagents.
- [Claude Code settings](https://code.claude.com/docs/en/settings) — actual permission/configuration precedence and schema.
- [Context7 project](https://github.com/upstash/context7) — documented MCP/CLI options and warnings about community-contributed docs.
- [Anthropic Code Simplifier](https://claude.com/plugins/code-simplifier) — behavior-preserving code refinement.
- [Anthropic Code Review](https://claude.com/plugins/code-review) — PR review workflow and GitHub-oriented integration.
- [Superpowers](https://github.com/obra/superpowers) — composable engineering method and TDD/debugging skills.
- [Trail of Bits Skills](https://github.com/trailofbits/skills) — security auditing, differential review and testing skills.
- [Anthropic Skills](https://github.com/anthropics/skills) — official skill examples.
- [Sentry Skills](https://github.com/getsentry/skills) — optional engineering/review practices.
- [Karpathy guidelines](https://github.com/multica-ai/andrej-karpathy-skills) — one text-only skill of coding guidelines. Added 2026-11-17.
- [Matt Pocock skills](https://github.com/mattpocock/skills) — engineering and productivity skills. Added 2026-11-17.
- [Ponytail](https://github.com/DietrichGebert/ponytail) — minimalism behaviour mode delivered through hooks. Added 2026-11-17.
- [Everything Claude Code](https://github.com/affaan-m/ECC) — large skill and hook collection; selected skills only. Added 2026-11-17.

## Important limits

Documentation availability != product correctness or security certification. Context7 is not a trusted policy source. Plugins may be host-specific; don't claim official Bitbucket PR integration for a GitHub-oriented reviewer. CI and branch rules require real provider configuration; instruction prompts do not enforce permissions. What was installed and run is recorded phase by phase under `docs/phase-*`; nothing here implies more than those records show.
