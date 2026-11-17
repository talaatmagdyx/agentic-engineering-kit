# ADR-008: Enforcement layers and adoption grades

- **Status:** accepted by the owner on 2026-11-17 at the Phase 01 exit gate. The underlying corrections (DC-04, DC-05) were approved by the owner on 2026-11-16.
- **Date / owner / approver:** 2026-11-16 / project owner / project owner, approved 2026-11-17.
- **Context and hard constraints:**
  - Claude Code's local controls are best effort by the vendor's own documentation: shell deny rules match command text, hooks fail open on timeout, the sandbox covers shell commands only, and without managed settings a plugin mod can approve what a deny rule refuses (`docs/phase-00/RESEARCH.md`, 5.2–5.5).
  - What a code host can block depends on its plan. Bitbucket Cloud without Premium only warns (RESEARCH 8).
  - Consumers use GitHub and Bitbucket Cloud Premium and may be on any Claude plan. The kit's own repository is on a personal GitHub account.
  - `docs/15` forbids presenting a text-only prompt as a binding control.
- **Decision drivers:** claims that match reality; security; portability across hosts and plans.
- **Options considered:**
  1. Do nothing: keep describing local controls and gates as non-bypassable.
  2. Require organisation-managed settings and an enterprise host plan from every consumer.
  3. Name three enforcement layers and grade each repository by what its host can actually block.
- **Decision and why:** option 3.
  - Layers: L1 advisory (instructions), L2 local best effort (permission rules, hooks, sandbox, role tool lists), L3 authoritative (branch protection and CI on the code host, organisation-managed agent settings). Every control names its layer, and only L3 may be called blocking.
  - Grades: each repository declares **enforced** or **advisory** in `aek.yaml`. The grade is a human attestation, read by CI from the base branch and never from the pull request. Enforced means the host blocks merges, dismisses approvals when new commits are pushed, protects the CI, policy and gate-definition path groups, and no credential the agent can reach has admin or bypass rights, or an approval that counts. The grade is that of the weakest path group. `verify` fails when the grade is undeclared.
  - Option 1 keeps a claim the evidence contradicts. Option 2 excludes most consumers, including the kit's own repository.
- **Positive consequences:** the kit works on any plan; every claim is checkable; the route from advisory to enforced is explicit.
- **Negative consequences and new risks:**
  - An advisory repository carries beta status and runs High or Critical tasks only with a per-task `risk_accepted` record and R3 review. Nothing on an advisory host enforces that restriction; it is L1.
  - On the kit's own repository most Phase 02 work touches CI configuration, policy files or gate definitions, which are High risk, so each such task needs the owner's `risk_accepted` record and R3 review, in the interim form until Phases 06 and 09 (`docs/07`).
  - This relaxes the approved correction DC-05, which barred High and Critical tasks on an advisory repository outright.
  - The kit's own repository starts advisory.
  - The grade is self-declared. Nothing measures it, except where the host exposes its settings to `verify`, and the credential condition is true per workstation, not per repository.
  - A solo owner's credential is always an admin one, so enforced grade needs the agent to work without it.
- **Data/contracts/migrations impact:** `aek.yaml` gains `adoption_grade`. `docs/07`, `docs/09`, `docs/13` and `docs/15` name layers. `docs/05` makes CI configuration, policy files and gate definitions High risk and states the advisory exception.
- **Failure and rollback plan:** a repository found weaker than declared is re-declared advisory by its owner. Reverting this ADR restores the earlier wording only; it removes no control.
- **Tests/evidence required:** deny fixtures B04-5, branch and path protection B02-6, bypass simulations B10-3, grade check B10-2.
- **Revisit trigger:** managed settings become available to every consumer; a host changes what a plan can block; the kit repository's plan or visibility changes; unknowns U8 or U9 are answered.
