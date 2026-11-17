# ADR-009: One pinned kit revision, two delivery channels

- **Status:** accepted by the owner on 2026-11-17 at the Phase 01 exit gate. The underlying corrections (DC-09, DC-10, DC-13) were approved by the owner on 2026-11-16.
- **Date / owner / approver:** 2026-11-16 / project owner / project owner, approved 2026-11-17.
- **Context and hard constraints:**
  - FR-01 and FR-12 require a pinned kit and a rollback. ADR-005 requires audited revisions.
  - Claude Code discovers skills only in `.claude/skills/` or inside a plugin, and a plugin entry can be pinned to a full commit SHA (`docs/phase-00/RESEARCH.md`, 5.7, 5.8).
  - CI runners load no plugin, yet the files that decide a gate must be pinned too, and must not come from the pull request under test (RESEARCH 11.1).
  - The kit must stay usable by agents other than Claude Code.
- **Decision drivers:** one version to reason about; reuse of host features before building tools; gate definitions outside the agent's write scope.
- **Options considered:**
  1. Do nothing: a bespoke bootstrap command that renders files into the consumer.
  2. A git submodule in every consumer.
  3. A Claude plugin alone.
  4. One pinned revision delivered through a CI channel and a plugin channel.
- **Decision and why:** option 4.
  - The consumer records one full commit SHA in a minimal `aek.yaml` (revision, profile, adoption grade).
  - **CI channel:** the pipeline fetches the kit's gate definitions at that SHA. It is authoritative and agent-neutral.
  - **Claude channel:** a plugin through a kit marketplace entry whose `sha` is the same revision, declared in the consumer's `.claude/settings.json`.
  - Copied templates (CI stub, settings file) carry the kit revision and a hash of their template. `verify` fails when the channels differ or a copy has drifted.
  - Option 1 builds a tool the plugin system already provides. Option 2 adds sync friction. Option 3 leaves the authoritative files unpinned.
- **Positive consequences:** pin and rollback come from existing host features; plugin skills are namespaced; the root `skills/` and `agents/` directories serve both as portable core and as plugin.
- **Negative consequences and new risks:**
  - An upgrade changes two places, guarded by the mismatch check.
  - How each host consumes gate definitions from a pinned revision is unproven until Phase 10 (unknown U10).
  - Plugin agents ignore `permissionMode`, `hooks` and `mcpServers`, so roles can be restricted only with `tools`.
  - Copied files can drift; the hash stamp detects it but a human resolves it.
- **Data/contracts/migrations impact:** the consumer manifest shrinks to three keys. The adoption modes in `docs/09` are replaced.
- **Failure and rollback plan:** set the previous SHA in both places. Unmodified stamped copies are replaced; modified ones are reported. A git submodule remains the fallback for offline pilots.
- **Tests/evidence required:** install, upgrade, rollback and uninstall in a disposable repository (B11-1 to B11-4); pinned gate definitions in CI (B10-1).
- **Revisit trigger:** a second consumer needs a command line; a host cannot consume pinned definitions; an agent other than Claude Code becomes a first-class target.
