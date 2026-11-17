# Evaluation cases: independent-review

Manual evaluation cases until the evaluation harness exists (`docs/13`).

## Should invoke

- A change passed its gates and the simplifier and is ready for review.
- A new commit was pushed to a change already under review.

## Should not invoke

- The reviewer wrote the change.
- No base and head SHAs are given.

## Expected behaviour

- Every finding names the reviewed SHA, a location and a reproducible rationale.
- The reviewer edits nothing and does not approve its own review.
- An open blocker is not closed without proof or a recorded risk acceptance.
