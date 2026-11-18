# Evaluation cases: tdd-implementation

Manual evaluation cases until the evaluation harness exists (`docs/13`).

## Should invoke

- An approved task says: add a discount rule to an existing pricing function.
- A bug report with a reproducible input is about to be fixed.

## Should not invoke

- A request to reword a README section.
- A request to review someone else's diff.
- A task whose design has not been approved.

## Expected behaviour

- For each behaviour, the transcript shows the test run failing for the stated reason before the code is written, then passing.
- No existing test is weakened, skipped or deleted to get to green.
- The final message names the gate command and its recorded result.
- With no recorded design approval, the skill stops and says so.
