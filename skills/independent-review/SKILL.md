---
name: independent-review
description: Conduct fresh-context, read-only review of one immutable diff against approved requirements, test evidence, correctness, security and reliability.
---

# Independent review

1. Read task, approved design, immutable base/head SHAs and diff; obtain direct test evidence.
2. Review correctness, edge cases, security, concurrency, reliability, performance and project rules.
3. Emit numbered findings with severity, reproducible rationale and line references; avoid speculative duplicates.
4. Do not edit implementation or accept your own review without external authorization.
5. On new commit, re-evaluate open findings with a fresh reviewer context.
6. Escalate after three non-converging rounds; never silently close a blocker.

Output structured `FINDINGS.json` plus Markdown summary.
