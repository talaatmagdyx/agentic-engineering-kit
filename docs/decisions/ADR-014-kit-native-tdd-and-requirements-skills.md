# ADR-014: TDD and requirements skills are written in the kit

- **Status:** proposed 2026-11-18 in hardening phase H03; takes effect when the owner approves the phase.
- **Date / owner / approver:** 2026-11-18 / project owner / project owner.
- **Context and hard constraints:**
  - `docs/03` reserves `tdd-implementation` and `requirements-analysis`, lists three upstream test-first skills as pilot candidates, and asks the first release to reference upstream skills instead of writing copies.
  - The pilot comparing those upstreams needs the owner to approve their downloads (release gate O8), which has not happened.
  - A consumer has started work and has no test-first or requirements skill.
- **Decision drivers:** unblock consumers; one skill per capability; skills that can name the kit's own gates.
- **Options considered:**
  1. Do nothing until the pilot runs.
  2. Vendor one upstream folder at its pinned SHA.
  3. Write short kit-native skills.
- **Decision and why:** option 3. Each skill is about a page and copies no upstream text. A kit skill can point at the design approval, the gate command and the simplifier's rule that tests stay unchanged; an upstream skill cannot. Nothing is downloaded or installed.
- **Positive consequences:** both reserved names exist; no new third-party code or licence.
- **Negative consequences and new risks:** the kit maintains two more skills. They have manual eval cases only, like the other skills. Whether an upstream skill does better is still unmeasured: the upstream entries stay in the lock as candidates, and the pilot (O8) can replace a kit skill later.
- **Data/contracts/migrations impact:** `templates/REQUIREMENTS.md` is new; it uses the ID and verification columns of `docs/15`.
- **Failure and rollback plan:** delete the skill folders and the template.
