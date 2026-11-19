# DESIGN — {task ID}: {short title}

## Problem

What is wrong or missing, for whom, and what is out of scope.

## Options

At least two for a decision that is not trivial, each with its cost and its risk.

## Decision

The option chosen and why. Link an ADR (`templates/ADR.md`) when the decision outlives this task.

## Files in scope

One pattern per line, in backticks. The review brief lists every changed path that matches none of them, so keep this honest and narrow; widen it through a design change, not after the fact.

- `src/example/*.py`
- `tests/test_example.py`

## Tests

The behaviour each acceptance criterion is checked by, and the failure cases.

## Risks and rollback

What could go wrong in production, how it would be noticed, and how the change is undone.
