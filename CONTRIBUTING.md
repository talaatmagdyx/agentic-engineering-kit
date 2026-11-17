# Contributing

Read `AGENTS.md` first. It is the policy for people and agents alike.

## How a change is made

This is the target process. While the owner's own account is used instead of a separate agent identity, steps 5 and 7 differ: pushes and pull requests come from the owner's account, and the owner's recorded merge decision replaces the pull-request approval (see the current phase record under `docs/`).

1. **One phase at a time.** Work only inside the phase the owner has approved (`docs/10-roadmap.md`, items in `docs/phase-00/BACKLOG.md`).
2. **Design first.** A nontrivial change needs an approved design or ADR (`templates/ADR.md`, `docs/decisions/`).
3. **One branch per change.** Small commits with plain messages. No attribution trailers.
4. **Risk class.** Changes to CI configuration, policy files or gate definitions are High risk (`docs/05-workflow.md`). On this repository, which is at advisory grade, a High-risk change needs the owner's `risk_accepted` entry in the current phase record before work starts (`docs/07-security.md`, security exception process).
5. **Review.** Fresh-context reviewers examine the exact commit until both approve it. The owner's approval of the pull request is the proof of human review.
6. **Evidence.** Record the commands actually run and their results. "Not run" is never reported as "pass".
7. **Push and merge.** The agent pushes only with its own identity and only with the owner's approval. Merging needs the owner.

## Licence

Contributions are accepted under the Apache License 2.0 (`LICENSE`). Do not copy third-party text into the repository unless its licence allows it; text under CC BY-SA, such as Trail of Bits skills, is never copied (`docs/03-skills-and-upstream.md`).
