---
name: tdd-implementation
description: Implement one approved, bounded change test-first, in small red-green-refactor steps, leaving evidence that each test failed before the code that makes it pass. Use when writing production code for a task whose design is approved.
license: Apache-2.0
---

# Test-driven implementation

## When to invoke

- A task's design is approved and production code is about to be written or changed.
- A bug is being fixed: the failing case becomes a test first.

Do not invoke it for documentation, configuration with no behaviour, or exploratory spikes that will be thrown away; say that a spike is a spike and do not merge it.

## Inputs

- The approved task: acceptance criteria, design, and the test plan if one exists.
- The project's test command and gate command.

## Preconditions

- The design approval is recorded (`docs/05`); without it, stop.
- The existing tests pass before the first change. If they do not, report that and stop: a red start hides what the change breaks.

## Steps

1. List the behaviours the acceptance criteria require, smallest first. Include the failure cases: invalid input, duplicates, retries, limits.
2. Take one behaviour. Write one test for it that states the expected result, through the public interface, without mocking the code under test.
3. Run the test and see it fail **for the expected reason**. A test that passes at once, or fails on an import or a typo, proves nothing: fix the test first.
4. Write the least code that makes it pass. Do not add behaviour no test asks for.
5. Run the whole test command. Everything passes, or the step is not done.
6. Refactor only with the tests green, and run them again afterwards.
7. Commit the test and the code together, or the failing test first when the project's history should show it. Repeat from step 2.
8. When the list is done, run the project's gate command and record the result. Then hand over to `code-simplification`, which must not change the tests.

Never weaken, skip or delete a test to make it pass. If a test is wrong, say why, change it in its own step, and show it failing against the old code.

## Expected artifacts

- Tests for every listed behaviour, including the failure cases.
- For each step, the command run and its result before and after: the red run and the green run.
- The gate command's recorded result at the end.

## Failure modes

- Code written before its test: say so; do not write the test afterwards and present it as test-first.
- A test that cannot fail (asserts nothing, mocks the unit under test, repeats the implementation): rewrite it.
- A behaviour that cannot be tested through the public interface: that is a design finding; raise it rather than testing private details.
- The suite is too slow to run each step: run the relevant subset per step and the whole suite before each commit; report the gap.

## Permissions

The implementer's: edits inside the approved task's scope and the project's test command. The skill pre-approves nothing and restricts nothing by itself. No push, no dependency installs, no edits to gate definitions.
