# ADR-011: Review independence levels; human approval is the proof

- **Status:** accepted by the owner on 2026-11-17 at the Phase 01 exit gate. The underlying corrections (DC-02, DC-03, DC-06, DC-08, DC-12) were approved by the owner on 2026-11-16, with push model P2.
- **Date / owner / approver:** 2026-11-16 / project owner / project owner, approved 2026-11-17.
- **Context and hard constraints:**
  - A subagent starts with a fresh context, but the author's session writes its brief, and an isolated worktree starts from the default branch (`docs/phase-00/RESEARCH.md`, 5.6, 5.9).
  - Review and evidence ledgers are written inside the agent's own write scope, and a committed ledger cannot contain its own commit SHA.
  - A headless run applies a repository's hooks, MCP servers and environment without a trust dialog.
  - No upstream reviewer emits the kit's findings format, and the vendor's review plugin is GitHub-only (RESEARCH 7.2).
  - Neither GitHub nor Bitbucket counts a pull request author's own approval.
- **Decision drivers:** no self-approval; honesty about what an AI review proves; cost that scales with risk.
- **Options considered:**
  1. Do nothing: a same-session fresh-context subagent counts as independent review.
  2. Require a reviewer run in CI for every change.
  3. Three review levels selected by risk class, with a human approval as the only proof.
- **Decision and why:** option 3.
  - **R1**, Low risk: same-session subagent, tool-restricted; its brief follows a template but is model-written.
  - **R2**, Medium risk: a separate headless process; a script renders the brief from on-disk artifacts and SHAs and writes the ledger from validated structured output; no project or user settings, hooks, MCP servers, environment or plugins.
  - **R3**, High and Critical risk: R2 plus a human reviewer on the pull request.
  - Reviewers are the kit's own roles, restricted to reading. They return findings; the caller writes the ledger.
  - CI computes a risk-class floor from the changed paths, and accepts a ledger only when its `reviewed_sha` is followed by dossier-only commits.
  - The proof that a human looked is an approval on the pull request by someone other than its author, given on the commit that is merged. With push model P2 the agent's own identity is the author and the owner approves. The approval is forgeable if the agent can reach a credential whose approval counts.
- **Positive consequences:** the same review step works on GitHub and Bitbucket; the claim made for AI review is no larger than what it proves.
- **Negative consequences and new risks:**
  - Until Phase 09 builds R2, R3 on the kit's own repository takes an interim form (`docs/07`, security exception process): a fresh-context reviewer with reading tools only, then the owner's approval. Medium-risk work uses it too until R2 exists. It lacks R2's isolation from user-level hooks and plugins, which relaxes DC-12 for that period.
  - With one owner, the approver is the person who directed the agent. That proves human review, not a second pair of eyes.
  - R2 needs a wrapper script and hardening against a hostile repository.
  - The agent identity must be built before the agent can push.
- **Data/contracts/migrations impact:** the findings schema gains `reviewed_sha`. `docs/04`, `docs/05` and `docs/08` describe roles, approvals and levels.
- **Failure and rollback plan:** after three review rounds without convergence a human decides (`docs/05`).
- **Tests/evidence required:** brief renderer (B09-2), R1 and R2 runs (B09-3), hostile-repository fixture (B09-4), stale-ledger fixture (B09-5), disagreement fixture (B09-6), risk floor (B10-2), agent identity (B02-8).
- **Revisit trigger:** a second maintainer joins; signed provenance becomes available; a host offers a blocking, provider-neutral review service.
