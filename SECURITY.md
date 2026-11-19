# Security policy

The Agentic Engineering Kit is beta: its scripts, hook, skills and CI templates are built, and no version is released or supported yet (`docs/RELEASE-GATE.md`).

## Reporting a vulnerability

The repository is private. If you have access and find a security problem in the specification, the kit's scripts, or a third-party skill or plugin it pins:

1. Do not open a public issue, and do not include secrets, tokens or customer data in any report.
2. Contact the repository owner directly.
3. Describe the affected file, the commit SHA, and how the problem can be reproduced.

## Scope

- The kit's own controls are documented by enforcement layer in `docs/07-security.md`. A control labelled L1 or L2 is not a security boundary; a report that one can be bypassed is welcome but is expected behaviour unless the document claims otherwise.
- Problems in upstream tools (Claude Code, GitHub, Bitbucket, third-party skills) belong with those projects. Tell us as well if the kit pins or recommends the affected version.
