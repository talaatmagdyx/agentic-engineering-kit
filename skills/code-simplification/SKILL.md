---
name: code-simplification
description: Reduce incidental complexity in recently changed code after passing tests, preserving public behavior and all reliability/security invariants.
---

# Behavior-preserving code simplification

1. Confirm original tests passed and save the baseline SHA/diff.
2. Restrict work to files changed by the current task.
3. Prefer meaningful names, removal of redundant branches and less nesting; do not introduce a generic framework.
4. Do not alter public API, SQL conflict semantics, transaction boundaries, error classification, retry/backoff, data ordering or authorization without new design approval.
5. Rerun all relevant tests/type/security/architecture gates, and performance checks if hot paths changed.
6. Return precise diff and before/after evidence. If regressions appear, revert simplification and report it.
