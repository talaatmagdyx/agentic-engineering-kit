---
name: requirements-analysis
description: Turn a request, ticket or problem statement into numbered, testable requirements with acceptance criteria, non-goals, assumptions and open questions, before any design. Use at the start of a task or phase, or when a request is too vague to design against.
license: Apache-2.0
---

# Requirements analysis

## When to invoke

- A new task or phase starts and no approved requirements exist.
- A request can be read more than one way, or names a solution without the need behind it.
- A design review finds that the design cannot be traced to stated requirements.

Do not invoke it to choose a solution (that is design, `architecture-review` and the ADR template), or for a change whose acceptance criteria are already written and approved.

## Inputs

- The request in the requester's own words, and who the requester is.
- Existing behaviour, contracts and constraints, with their sources.
- `templates/REQUIREMENTS.md`.

## Preconditions

- Discovery is read-only. Nothing is implemented or changed while requirements are open.
- Facts about existing systems come from a named source (file and revision, document, or person). An unsourced statement is an assumption.

## Steps

1. Restate the need in one or two sentences: who needs what, and why. If you cannot, ask before going on.
2. Separate what is **known** (with its source), **assumed**, and **unknown**. Do not fill an unknown with a guess.
3. Write functional requirements: one observable behaviour each, with an ID, stated so a test could fail it. No solution words unless the solution is itself a constraint.
4. Write non-functional requirements with a number and a way to measure it: load, latency, durability, recovery time, security, tenancy, cost. "Fast" and "scalable" are not requirements.
5. Write constraints (what must not change, what must be used) and explicit non-goals.
6. Give each requirement acceptance criteria as concrete cases, including failure cases, and say how each is verified: test, measurement, review or operation.
7. Check the set: no two requirements conflict, each traces to the need, and each has an owner who can say it is met.
8. List open questions, each with the person who can answer it and what it blocks. Return the document for human approval.

## Expected artifacts

- A filled `templates/REQUIREMENTS.md`, returned as output for the caller to write.
- The list of open questions and of assumptions that need confirming.

## Failure modes

- A requirement that describes an implementation: restate the need, or move it to constraints with its reason.
- A requirement nobody could fail: add the measurable criterion or remove it.
- An unknown answered by inference: mark it unknown and name who can answer.
- Scope growing while writing: put the addition under non-goals or open questions, not into the list.

## Permissions

Reading tools only. No edits to source, no shell beyond read-only inspection, no network beyond approved documentation lookups (`context7-research`). The skill pre-approves nothing and restricts nothing by itself.
