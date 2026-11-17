---
name: code-simplification
description: Reduce incidental complexity in recently changed code after its tests pass, preserving public behavior and all reliability and security invariants. Use after an implementation slice is green and before independent review.
license: Apache-2.0
---

# Behavior-preserving code simplification

## When to invoke

- An implementation slice is complete and its tests pass.
- The change is about to go to independent review.

Do not invoke it before tests pass, on code the task did not change, or on tests.

## Inputs

- The baseline commit SHA with passing tests, and the task's diff.
- The project's coding standards and language profile (`docs/06`).

## Preconditions

- The original tests passed on the baseline SHA, and the evidence is recorded.
- The list of files changed by the task is known.

## Steps

1. Save the baseline SHA and diff.
2. Restrict edits to non-test files changed by the current task.
3. Prefer clearer names, fewer redundant branches and less nesting. Do not introduce a generic framework.
4. Do not alter public API, SQL conflict semantics, transaction boundaries, error classification, retry and backoff, data ordering or authorization without new design approval.
5. Leave the simplification uncommitted and run the parity gate, which checks the scope, runs every gate on HEAD and on the simplification, and reverts the simplification if either the scope or a gate fails: `uv run --locked python -I scripts/verify.py --simplifier-parity <task base SHA> --target <project> --evidence <file>` (Python profile). Also run performance checks if a hot path changed.
6. If the gate reverts the simplification, report why; do not retry the same change.

## Expected artifacts

- The simplification diff, separate from the implementation diff.
- The parity gate's evidence file: the profile records for HEAD and for the simplification, the scope record, and the parity record with the agent host's version.

## Failure modes

- A behavior change: the parity gate fails; revert.
- An edit outside the task's files, to a test file, or that adds, deletes or renames a file: the parity gate's scope check rejects it and reverts the simplification.
- A host's bundled simplifier used as an accelerator changes behavior: the same parity gate applies, and the evidence records the host version (ADR-010).

## Permissions

Edit access to the task's changed non-test files only, and running the project's test and gate commands. No package installation, no push.
