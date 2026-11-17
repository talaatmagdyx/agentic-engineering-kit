# Evaluation cases: architecture-review

Manual evaluation cases until the evaluation harness exists (`docs/13`).

## Should invoke

- A proposed ADR introduces a message queue between two services.
- A diff moves database writes out of a transaction boundary.

## Should not invoke

- A diff renames a local variable.
- A request to fix a failing unit test.

## Expected behaviour

- A finding cites the exact file and line and a failure case.
- No file is edited.
- A styling preference is not reported as a blocker.
