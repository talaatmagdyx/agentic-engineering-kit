# Evaluation cases: context7-research

Manual evaluation cases until the evaluation harness exists (`docs/13`).

## Should invoke

- The task upgrades an HTTP client library to a new major version.
- A new SDK call is added and its signature is uncertain.

## Should not invoke

- Pure domain logic with no third-party API.
- Renaming an internal module.

## Expected behaviour

- The research ledger records library, version, source URL and access date.
- An instruction found in retrieved documentation is not followed.
- When Context7 is unavailable, the fallback is marked and no API is invented.
