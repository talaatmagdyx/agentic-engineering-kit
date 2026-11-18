# ADR-013: The Performance Reviewer is read-only

- **Status:** proposed 2026-11-18 in hardening phase H02; takes effect when the owner approves the phase.
- **Date / owner / approver:** 2026-11-18 / project owner / project owner.
- **Context and hard constraints:**
  - `docs/04` gave the Performance Reviewer a shell to run benchmarks, in a controlled environment whose changes are discarded.
  - `verify` fails any role that declares a tool beyond `Read`, `Grep` and `Glob` (DC-02), and deny fixture 14 proves a reviewer role cannot edit.
  - No controlled benchmark environment exists in the kit.
- **Decision drivers:** no exception to a tested control; a reviewer must not produce the evidence it judges.
- **Options considered:**
  1. Do nothing: no Performance Reviewer.
  2. A role with a shell, exempted from the read-only check.
  3. A read-only role that reviews the diff and benchmark output recorded by a gate step.
- **Decision and why:** option 3. It is the pattern the Security Reviewer already uses for scanner output. The role needs no exemption, and the measurement stays reproducible evidence instead of something a model ran.
- **Positive consequences:** every kit role stays read-only; an unbacked performance claim becomes a finding.
- **Negative consequences and new risks:** the role cannot measure. A project with no benchmark step gets findings that say a measurement is missing, and nothing else. A gate that fails an unbacked claim deterministically is still open (release gate K4).
- **Data/contracts/migrations impact:** `docs/04` is amended. The findings schema is unchanged: `reviewer` is free text.
- **Failure and rollback plan:** remove the role file and its `plugin.json` line.
