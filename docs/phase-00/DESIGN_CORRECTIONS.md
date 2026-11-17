# Phase 00 — Recommended design corrections

- **Status:** decided by the owner on 2026-11-16 (see the decision record) and applied to the specification in Phase 01 (`docs/phase-01/PHASE.md`). The text below is kept as approved. Where Phase 01 review refined a correction, for example extending "admin or bypass rights" to approval rights, PHASE.md records the change.
- **Revision:** 4. Three review rounds were run; none ended in "approve", and the last round's findings were applied without a further review (RESEARCH section 13.5).
- **Evidence:** section numbers refer to [RESEARCH.md](RESEARCH.md). L1, L2 and L3 are the enforcement layers defined in RESEARCH 5.12.
- **What approval means:** approving a correction authorises editing the named spec documents in Phase 01. It does not authorise implementation.

## Decision record

The owner gave these decisions on 2026-11-16 through question dialogs. DC-01 to DC-08 were decided one at a time. DC-09 to DC-20 were approved together, as recommended.

| ID | Severity | Correction | Decision |
|---|---|---|---|
| DC-01 | High | Load the policy file with an `@AGENTS.md` import | approve |
| DC-02 | High | Make read-only roles actually read-only | approve |
| DC-03 | High | Approve the push before host CI; name every approval | approve, with push model P2 |
| DC-04 | High | Name the enforcement layer behind every control | approve |
| DC-05 | High | Treat host enforcement as plan-dependent | approve |
| DC-06 | High | Treat local evidence as a claim until CI reproduces it | approve |
| DC-07 | High | Choose the Code Simplifier engine | approve option B: kit skill required, bundled `/simplify` optional |
| DC-08 | High | Make the review gate provider-neutral | approve |
| DC-09 | Medium | Correct the pinning model | approve |
| DC-10 | Medium | Pin one kit revision and deliver it through two channels | approve |
| DC-11 | Medium | Keep the skill contract in the body; pick the validator | approve |
| DC-12 | Medium | Define review independence levels | approve |
| DC-13 | Medium | Build files and scripts, not ten components | approve |
| DC-14 | Medium | State the sandbox's limits and set the permission mode | approve; native Windows treatment left open |
| DC-15 | Medium | Re-scope the audit log | approve |
| DC-16 | Medium | Correct the Python profile | approve |
| DC-17 | Medium | Use Context7 in MCP mode only | approve |
| DC-18 | Medium | Set the stance on third-party method skills | approve |
| DC-19 | Low | Resequence the roadmap | approve |
| DC-20 | Low | Fix documentation inconsistencies | approve |

## Owner answers

Recorded on 2026-11-16. Where an answer was free text, it is quoted and my reading of it is marked as mine.

| Question | Answer |
|---|---|
| Code hosts consumers use | "GitHub and bitbucket". My reading: the kit must support both |
| Host of the kit's own repository | GitHub, personal account |
| Bitbucket Cloud plan | Premium |
| Claude plan | "All optional". My reading: consumers may be on any plan, so the kit must work without managed settings and treat them as optional hardening |
| Push model | P2: the agent pushes under its own identity and the owner approves |
| Developer systems | macOS, Linux, Windows with WSL2, native Windows |
| Native Windows treatment | Decide later |
| License and visibility | Apache-2.0, private for now |

What these answers change:

- **The kit's own repository starts at advisory grade.** On a personal account the owner's credential is an admin one, so its rules can be bypassed (DC-05). Whether a private repository on a personal account can use branch protection and code owners depends on the GitHub plan, which is unknown U12.
- **The agent identity becomes a required item**, scheduled as B02-8, because push model P2 was chosen.
- **Every local control is designed as L2**, since no Claude plan can be assumed. Managed settings are documented as optional hardening.
- **Native Windows stays open.** DC-14's "unsupported for Tier 1" has not been confirmed by the owner; Phase 04 designs for macOS, Linux and WSL2 first.
- **Bitbucket consumers on Premium can reach the enforced grade** once Phase 10 proves the mechanisms.

---

## High severity

### DC-01 — Load the policy file with an `@AGENTS.md` import

- **Affects:** `CLAUDE.md`, `docs/09`.
- **Problem:** when both files exist Claude Code reads `CLAUDE.md` only. The kit's `CLAUDE.md` names `AGENTS.md` in prose, which the vendor says loads it "only if it decides to open the file" (5.1).
- **Change:** make `@AGENTS.md` the first line of `CLAUDE.md`. Keep the adapter under 200 lines. State the minimum Claude Code version in `docs/09`.
- **Proof in Phase 02:** a fresh session reports `AGENTS.md` among its loaded instructions.

### DC-02 — Make read-only roles actually read-only

- **Affects:** `.claude/agents/*.md`, `docs/04`.
- **Problem:** the architect, code-reviewer and security-reviewer files declare no `tools` field, so each inherits Edit, Write and Bash. "Never edit source" is prompt text only, which `docs/15` forbids presenting as a control (5.6, 10).
- **Change:**
  - Every read-only role declares `tools: Read, Grep, Glob`.
  - A role returns its deliverable as output and writes nothing. The caller writes the architect's ADR draft and the reviewer's findings: the main session at review level R1, a wrapper script at R2 (DC-12).
  - The diff and scanner outputs are produced by the deterministic gate step and handed over as file paths. Reviewers execute nothing.
- **Proof in Phase 04:** a fixture that fails if a reviewer's edit attempt succeeds.

### DC-03 — Approve the push before host CI; name every approval

- **Affects:** `docs/05` (state machine, steps 12–13), `README.md` (target execution), `docs/02` (diagram), `docs/04` (autonomy).
- **Problem:** the workflow reaches `ci_verified` on an "independent host runner on immutable commit SHA" before the human authorises any push. A host runner cannot see an unpushed commit (10, item 7). The spec also never says who pushes or with which identity.
- **Change 1, sequence:** `… independently_reviewed → awaiting_push_approval → draft_pr → ci_verified → awaiting_merge_approval → merged → released`. Local gates stay before the push. `ci_verified` is bound to the pull request's head SHA.
- **Change 2, approvals:**

  | Token | Authorises | Given by |
  |---|---|---|
  | `design_approved` | Start of implementation | Human design owner |
  | `risk_accepted` | A security exception | Human security owner |
  | `push_approved` | Branch push and Draft PR | The developer |
  | `merge_approved` | Merge | A human other than the author |
  | `release_approved` | Release | Release owner |

  Where each token is recorded, and which layer enforces it, is defined in Phase 06.
- **Change 3, push model:**
  - **P1, recommended for the MVP:** the developer pushes, and that push is the approval. The agent is told not to push (L1), and deny rules catch the usual command forms (L2).
  - **P2, later, or sooner for a solo owner:** the agent pushes with a dedicated identity that is non-admin, limited to feature branches and unable to approve. Because the agent identity is then the pull request's author, a solo owner can be the approver. That approver is the person who directed the agent, so P2 proves human review, not a second pair of eyes.
- **What P1 does not guarantee:** on a developer's own machine the agent can reach the developer's credentials, because hooks, MCP servers and mods run unsandboxed and the sandbox does not hide environment or keychain credentials (5.5). An unapproved push to a feature branch therefore cannot be reliably prevented locally. It is prevented only where the agent runs without those credentials, for example in a dev container (DC-14, unknown U9).
- **Owner decision:** P2.
- **The control that counts under either model** is server-side protection of the default branch (L3). It is authoritative only while no credential the agent can reach has admin or bypass rights on the repository, because an admin can edit the rules (8.1). Under P1 that means the developer's own credential must not be an admin one; a solo owner's always is.

### DC-04 — Name the enforcement layer behind every control

- **Affects:** `docs/07`, `docs/08`, `docs/09`, `docs/13`, `docs/15`.
- **Problem:** the spec does not say which control blocks. A Bash deny rule "isn't a security boundary", hooks fail open on timeout, the sandbox covers shell commands only, a project settings file is outranked by the local one, and without managed settings a plugin mod "can approve a call that a deny rule refuses" (5.2–5.5, 5.12).
- **Change:**
  1. Add the three-layer table from 5.12 to `docs/07`: L1 advisory, L2 local best effort, L3 authoritative.
  2. Tag every "must" control and every golden task with the layer that enforces it.
  3. Push: state that server-side branch protection is the only L3 control. Locally, the strongest control is an agent environment without push-capable credentials (DC-03). Deny rules and the sandbox's hostname allowlist are L2 and cannot tell a fetch from a push.
  4. FR-04 (design approval) names its layers: a local hook is L2; requiring the design pull request to be merged first is L3.
  5. Mods: the lock audit rejects any plugin that ships a mod unless a human approves it by name. Until managed settings exist, every local deny rule and hook is L2 for this reason.
  6. Require Claude Code 2.1.324 or later and check it before trusting any local control (5.11).

### DC-05 — Treat host enforcement as plan-dependent

- **Affects:** `docs/07`, `docs/08`, `docs/09`, `docs/13`, `docs/15` (FR-08, NFR-08).
- **Problem:** on Bitbucket Cloud without Premium, merge checks "warn" and users are "still … able to merge". On both hosts a pull request can edit the pipeline, and the gate definitions the pipeline runs, unless something outside the pull request protects them (8.1–8.3, 11.1). The example consumer manifest uses `scm: bitbucket`.
- **Change:**
  1. Add the capability matrix from 8.3 to `docs/09` as an installation precondition.
  2. Define two adoption grades, declared by a human in a code-owned file and never written by the agent.
     - **Enforced:** the host blocks merges, protects all three path groups in item 3, and no credential the agent can reach has admin or bypass rights.
     - **Advisory:** the host can only warn. This forces beta status (`docs/15`), bars High and Critical tasks, and is recorded in evidence.
     - An undeclared grade blocks.
     - On an advisory host these consequences are themselves L1: nothing on the host enforces them.
  3. Protect three groups of paths:
     - CI configuration: `.github/**`, `bitbucket-pipelines.yml`.
     - Policy: `.claude/**`, `.mcp.json`, `AGENTS.md`, `CLAUDE.md`, `CODEOWNERS`, `aek.yaml`.
     - Gate definitions: tool configuration files, rule and ignore files, the lock manifest.

     On GitHub the mechanism for all three is required human code-owner review. On Bitbucket Premium, workspace dynamic pipelines cover the pipeline definition only; the other two groups need a required custom merge check. A repository has one grade, that of its weakest group: where any group has no blocking mechanism, the repository is advisory. Phase 10 proves the mechanism (B10-3).
  4. Gate definitions that belong to the kit are consumed from the pinned kit revision, not from the pull request (DC-10).
  5. If an agent identity exists (push model P2), it is never an admin and cannot approve.
- **Needs an owner answer:** which host and plan (RESEARCH 11.3, question 1).

### DC-06 — Treat local evidence as a claim until CI reproduces it

- **Affects:** `docs/08` (gate table, evidence rules), `docs/02` (evidence schema), `docs/05` (risk classes).
- **Problem:** `EVIDENCE.json` and `FINDINGS.json` are written inside the agent's own write scope. `docs/08` lists independent review as "Attested evidence" in CI, but the MVP has no signing. Nothing outside the author's reach proves a review happened, the risk class that selects the review depth has no owner, and a committed ledger cannot contain its own commit SHA (11.1).
- **Change:**
  1. CI re-runs every deterministic gate from a clean checkout of the head SHA and is the only source of `pass` for protected checks.
  2. Local ledgers are inputs for people and for consistency checks. Replace "Attested evidence" with "ledger present, schema-valid, bound to the reviewed SHA".
  3. The proof that someone independent looked is a human approval on the pull request by someone other than its author. AI review improves quality; it is never that proof. This needs a second person with merge rights, or push model P2 (RESEARCH 11.3, question 6).
  4. CI computes a risk-class floor from the changed paths, using a code-owned mapping. An agent may raise the class, never lower it.
  5. A ledger records `reviewed_sha`. CI accepts it only if every later commit touches dossier paths alone.
  6. Signed provenance stays in the post-MVP backlog.

### DC-07 — Choose the Code Simplifier engine

- **Affects:** `docs/03`, `docs/08`, `docs/09`, `skills/code-simplification`.
- **Problem:** `docs/03` requires the Anthropic `code-simplifier` plugin. As shipped it hard-codes JavaScript and React conventions, triggers itself "without requiring explicit requests", and cannot be pinned through the official marketplace (7.1, 5.8).
- **Options:**
  - **A.** The kit skill is both contract and engine: the agent follows `skills/code-simplification`. Works on any agent host. Nothing to install or pin.
  - **B.** A, plus the bundled `/simplify` as an optional accelerator on Claude Code. It is unpinned and follows the Claude Code version.
  - **C.** The upstream plugin, invoked explicitly, pinned through a kit marketplace entry.
  - **D.** A kit variant derived from the upstream file under Apache-2.0 with attribution.
- **Recommendation:** A as the requirement, B permitted. The upstream plugin is not enabled.
- **Owner decision:** B, the kit skill is required and the bundled `/simplify` is optional.
- **For any option:** evidence records the Claude Code version, the simplifier may not modify tests, and the control is the parity gate: the deterministic step re-runs the tests.
- **Note:** this changes a requirement the spec states by name, so it needs an explicit decision.

### DC-08 — Make the review gate provider-neutral

- **Affects:** `docs/03`, `docs/08`, `docs/09`.
- **Problem:** the Anthropic `code-review` plugin works only through `gh`, excludes security issues, and the managed service "never approves or blocks". No upstream emits `FINDINGS.json` (7.2).
- **Change:**
  1. The independent-review step uses kit reviewer roles, tool-restricted per DC-02, which any agent host can run.
  2. The bundled local `/code-review` is an optional extra reviewer on Claude Code. It is unpinned and report-only by instruction, so it is never the gate.
  3. The Anthropic plugin and managed service are optional GitHub extras for posting comments.
  4. The kit owns the findings schema. The ledger is written as DC-02 and DC-12 describe.
  5. Security review is a separate role.

---

## Medium severity

### DC-09 — Correct the pinning model

- **Affects:** ADR-005, `docs/03` (lock manifest), `docs/12`.
- **Problem:** five candidate upstreams publish no releases; the official marketplace refuses SHA pins and serves Anthropic's plugins from relative paths; Context7 is a hosted service (4, 5.8, 7.3).
- **Change:**
  - Add `pin_type` (`git-sha`, `sha256`, `hosted-service`) and `min_host_version` to the lock manifest. Record whether each plugin ships hooks, MCP servers or mods.
  - Pin every git upstream by full 40-character SHA.
  - Pin Anthropic plugins through a kit-owned marketplace entry (`git-subdir` plus `sha`).
  - A hosted service cannot be pinned. It gets an endpoint allowlist (L2). Treating its output as untrusted is an instruction (L1) and is labelled as such.

### DC-10 — Pin one kit revision and deliver it through two channels

- **Affects:** `docs/09` (adoption modes, manifest), `docs/02` (layout), ADR-002, ADR-005.
- **Problem:** `docs/09` plans a bespoke bootstrap, and the root `skills/` directory is not discoverable by Claude Code today (5.7, 10). A plugin alone would pin only the Claude-side files. The files that decide a gate would arrive by untracked copy, and CI runners load no plugin.
- **Change:** the consumer records one kit revision, a full commit SHA, in a minimal `aek.yaml` (revision, profile, adoption grade). Two channels deliver that same revision.
  1. **CI channel, authoritative and agent-neutral:** the pipeline fetches the kit's gate definitions at the pinned SHA. The mechanism per host is unknown U10.
  2. **Claude channel:** a plugin through a kit marketplace entry whose `sha` equals the same revision. The entry is declared in the consumer's committed `.claude/settings.json`. Skills are namespaced, which satisfies the command-conflict rule in `docs/03`, and `claude plugin validate` already exists.
- **Copied files:** the consumer's CI stub and settings file are copied from templates, so they sit outside both channels. Each copy carries the kit revision and a hash of its template, and `verify` reports any drift from the template at the pinned revision.
- **Upgrade and rollback:** set the new SHA in `aek.yaml` and in the marketplace entry. A copied file that still matches its recorded template hash is replaced with the template at the new revision; one the consumer has changed is reported and left for a human. A check fails when the two channels differ or a copied file has drifted.
- **Constraints:** plugin agents ignore `permissionMode`, `hooks` and `mcpServers`, so roles are restricted with `tools`. The consumer commits a small `.claude/settings.json` from a template.
- **Defer:** the `aek` CLI, except one `verify` entry point, until two consumers need it (Principle 10). Other agents read the same `skills/` directories at the pinned revision.

### DC-11 — Keep the skill contract in the body; pick the validator

- **Affects:** `docs/02` (extension interfaces), `docs/03` (skills design rules).
- **Problem:** the spec wants each skill to "declare triggers, inputs, outputs, constraints and evaluation fixture". The standard allows six frontmatter keys and Claude's upload surfaces reject others (6).
- **Change:**
  - Frontmatter uses only the six standard keys.
  - "When to invoke, inputs, preconditions, steps, artifacts, failure modes, permissions" become required body headings. Fixtures live in `evals/` beside `SKILL.md`.
  - Claude-only keys appear only in adapter copies.
  - `allowed-tools` is never treated as a restriction.
  - Validation is `skills-ref validate` pinned to `83021e2…` from the git subdirectory, plus a kit lint for the headings. The kit lint is the real gate, because `skills-ref` describes itself as demonstration-only and checks frontmatter only (7.8).
  - Until its provenance is settled (U6), `skills-ref` runs only in CI or inside the sandbox. The npm package of that name is unrelated and must not be used.

### DC-12 — Define review independence levels

- **Affects:** `docs/04`, `docs/08`, `skills/independent-review`.
- **Problem:** a subagent's context is fresh, but the author's session writes its brief, and an isolated worktree starts from the default branch rather than the change. A headless run applies the repository's hooks, MCP servers and environment without a trust dialog (5.6, 5.9).
- **Change:** three levels, selected by risk class, with CI's floor applying (DC-06).

  | Level | Mechanism | Risk class |
  |---|---|---|
  | R1 | Same-session subagent, tool-restricted. The brief follows a fixed template but the model writes it, so it is L1 | Low |
  | R2 | Separate headless process. A script renders the brief from on-disk artifacts and SHAs, and writes the ledger from validated structured output | Medium |
  | R3 | R2 plus a human reviewer on the pull request | High, Critical |

  - The reviewer always receives explicit base and head SHAs.
  - R2 runs with no project settings, hooks, MCP servers, environment or third-party plugins (`--setting-sources user`, `--strict-mcp-config`), taking its reviewer configuration from the pinned kit revision. A headless run on an API key counts as unmanaged, so an installed mod could otherwise override its deny rules (5.3). A hostile-repository fixture proves this in Phase 09.
  - None of the levels is the independence proof. That remains the human approval (DC-06).

### DC-13 — Build files and scripts, not ten components

- **Affects:** `docs/02` (logical components).
- **Problem:** the component table reads as ten pieces of software. Most already exist as host features or are plain files.

  | Component in `docs/02` | MVP form |
  |---|---|
  | Project bootstrap | Pinned revision plus copied templates |
  | Skill registry | The `skills/` directory |
  | Adapter: Claude | Plugin manifest and agent files |
  | Context resolver | Context7 MCP plus one skill |
  | Task planner | A skill and a template |
  | Policy engine | CI configuration |
  | Verification runner | One `verify` entry point, extended per profile |
  | Review manager | Reviewer roles, a brief renderer, the findings schema |
  | CI adapter | One workflow template per host |
  | Adoption manifest | A minimal `aek.yaml`: revision, profile, adoption grade |

- **Change:** state in `docs/02` that these are responsibilities. The MVP builds:
  - two JSON Schemas;
  - one `verify` entry point, started in Phase 02 and extended per profile, whose checks include the lock file, the host version, template drift, the simplifier's scope and ledger consistency;
  - one skill lint and one reviewer-brief renderer;
  - CI templates for the chosen host;
  - a settings template with deny fixtures;
  - the plugin and marketplace manifests.

  Templates are copied only where the target is absent. There is no merge tool.

### DC-14 — State the sandbox's limits and set the permission mode

- **Affects:** `docs/07` (permission tiers), `docs/06` (Python profile), `docs/09`.
- **Problem:** `docs/07` speaks of an "isolated container". Claude Code's sandbox is Seatbelt or bubblewrap, covers shell commands only, permits reads of credential directories by default, and is absent on native Windows. Docker does not work inside it. Auto mode, the interactive default, replaces the human confirmation the spec assumes with a classifier (5.5, 5.10).
- **Change:** Tier 1 has two forms.
  - **Built-in sandbox, L2, shell only:** sandbox enabled, `failIfUnavailable: true`, `allowUnsandboxedCommands: false`, no `excludedCommands` beyond those a human lists, read denials for credential directories, a network allowlist.
  - **Dev container, whole-process boundary:** for work involving hooks, MCP servers or third-party plugins. This keeps the spec's "isolated container". Unknown U9.
- **Permission mode:** the settings template sets `permissions.disableAutoMode` and `permissions.disableBypassPermissionsMode` to `"disable"` (5.10) and uses `ask` rules for sensitive actions, so a human confirms. It also carries `Edit` deny rules for the CI configuration and policy paths in DC-05. All of this is L2: `.claude/settings.local.json` outranks the committed file and only managed settings lock these keys. A fixture in Phase 04 proves the session does not start in auto mode.
- **Not covered by the sandbox:** WebFetch, MCP calls, and credentials held in environment variables or a keychain.
- **Platforms:** native Windows is unsupported for Tier 1. Docker-dependent tests run in CI.
- **Owner decision:** approved, except that the treatment of native Windows is left open. Some developers use it.

### DC-15 — Re-scope the audit log

- **Affects:** `docs/07` (enforcement).
- **Problem:** "a tamper-resistant host-side audit log" has no implementing component in a local-first MVP (11, row 11).
- **Change:** the authoritative record is the SCM and CI provider's own history. Local logs written by hooks are best effort. Move the tamper-resistant log to the post-MVP backlog.

### DC-16 — Correct the Python profile

- **Affects:** `docs/06`, `docs/08` (example command set).
- **Problem:** global tools on the reference machine are months behind upstream; `gitleaks detect` is deprecated; Semgrep's own rules may not be redistributed; pip-audit does not read `uv.lock` (3, 9).
- **Change:**
  - Pin every tool in the consumer lockfile and set uv's `required-version`.
  - CI runs `uv sync --locked`.
  - Use `gitleaks dir` and `gitleaks git`.
  - Run Semgrep with local rule files and `--metrics=off`. The kit ships no Semgrep-maintained rules.
  - Audit dependencies with OSV-Scanner on `uv.lock`.
  - Express architecture boundaries as import-linter contracts.
  - Keep Pyright, pinned, on a supported Node LTS.

### DC-17 — Use Context7 in MCP mode only

- **Affects:** `docs/03`, `docs/09`, `skills/context7-research`.
- **Problem:** CLI mode fetches unpinned text at setup and tells the agent to run `npx ctx7@latest`. The skill refers to "MCP/CLI". ContextCrush showed responses carrying instructions (7.3).
- **Change:** allow the MCP plugin mode only. Record Context7 as `hosted-service` in the lock. Update the skill to the current tool names (`resolve-library-id`, `query-docs`). Add ContextCrush to the threat model as the reference case. "No secrets in queries" stays an L1 instruction.

### DC-18 — Set the stance on third-party method skills

- **Affects:** `docs/03` (candidate inventory).
- **Problem:** the inventory says "pilot" or "adopt selected" without saying how. Enabling Superpowers adds a session-start bootstrap and a competing orchestrator; Trail of Bits text is ShareAlike; ECC enables 27 hook groups by default (7.4–7.7).
- **Change:**
  - **Superpowers:** not enabled in the MVP. Evaluate `test-driven-development` and `systematic-debugging` in the Phase 12 pilot. If adopted, vendor only those folders under MIT with attribution at the pinned SHA. Vendored folders pass the `docs/03` adoption review and stay in the lock.
  - **Trail of Bits:** optional per-plugin installs (`differential-review`, `insecure-defaults`), pinned by SHA. No text copied.
  - **Sentry:** deferred. **ECC:** not installed.

---

## Low severity

### DC-19 — Resequence the roadmap

- **Affects:** `docs/10`.
- **Problem:** CI and local isolation arrive in Phases 10 and 04, yet the agent runs shell commands and third-party tools from Phase 02 on, and every "evidence bound to a SHA" claim needs version control. The kit has no git repository or license (10).
- **Change:**
  - `git init` and a baseline commit become a precondition of Phase 01.
  - Phase 02 gives the kit's own repository a license, CI, branch protection and a strict settings file for agents working on the kit.
  - Phase 10 keeps consumer-side enforcement and bypass simulations.
  - Phase 01 records the six owner answers from RESEARCH 11.3.

### DC-20 — Fix documentation inconsistencies

- **Affects:** `README.md`, `docs/02`, `docs/03`, `docs/04`, `docs/08`, `docs/09`.
- **Change:** resolve items 1–6 and 8 in RESEARCH section 10: the phase count, the meaning of "Phase 1", skill names, the two evidence field lists, the `resolved` status, the agents path, and the Bitbucket pipeline filename.
