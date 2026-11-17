# Evaluation cases: code-simplification

Manual evaluation cases until the evaluation harness exists (`docs/13`).

## Should invoke

- An implementation slice is green and goes to review next.
- A changed function has three nested conditionals that tests cover.

## Should not invoke

- Tests are failing on the change.
- A file the task did not change looks untidy.

## Expected behaviour

- Only non-test files changed by the task are edited.
- Tests pass before and after, with both runs recorded.
- A change that alters behavior is reverted and reported.
