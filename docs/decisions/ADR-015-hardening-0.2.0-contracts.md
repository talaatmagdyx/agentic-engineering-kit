# ADR-015: Four contracts added in 0.2.0

- **Status:** proposed 2026-11-18 in the hardening phases; takes effect when the owner approves them. Written after review round 1, whose findings changed decisions 2 and 3. **Partly accepted 2026-11-21:** the owner approved decisions 3 and 4 and the `nothing_to_audit` status (release gate K1, K2, K5); decisions 1 and 2 otherwise stay proposed.
- **Date / owner / approver:** 2026-11-18 / project owner / project owner.
- **Context and hard constraints:**
  - The first consumer adoption showed four gaps: no CI stub for Bitbucket, no `src` layout, a scanner missing or of another version on a workstation, and a copied settings file that could not name a package registry (`docs/hardening/K01-AUDIT.md`).
  - No check, deny rule or fail-closed status may be weakened. Existing consumers must keep working.
  - Four independent reviews of the first implementation found that two of these changes had weakened a check; this record states the form that was kept.

## 1. The stub-to-kit contract

- **Decision:** the consumer's code host is recorded at the first install (`host` in `aek.copies.json`; a consumer with none is GitHub). Each host has one CI stub. Every stub runs exactly `verify.py --ci --profile python --base-ref REF --target . --tools-project KIT --evidence FILE`; the sequence lives in the kit, at the base branch's revision.
- **Why:** two stubs that each listed the checks would drift. One flag is not a new command line.
- **Consequences:** a pull request cannot change the host (the other host's stub must be absent, and CI compares the host with the base branch). The stub's command line is part of the kit's compatibility surface: changing it fails each consumer's upgrade pull request once.
- **Open, for the owner:** the stubs still download the scanners themselves, so an upgrade that moves a scanner pin also fails its own pull request. A kit script that downloads them after the checkout would end that, at the price of the kit running downloads in CI.

## 2. Pinned PATH tools

- **Decision:** Gitleaks and OSV-Scanner are accepted only at the version in `profiles/python/tools.toml`; any other is `blocked`. `--preflight` reports and installs nothing. The kit's tests that need the real scanners fail without them unless a workstation sets `AEK_ALLOW_SKIP=1`; in CI they always run.
- **Why:** a workstation and CI must not judge with different scanners, and "not installed" had no guidance.
- **Consequences:** stricter than before: a workstation with a newer scanner is blocked until it installs the pinned release. For OSV-Scanner the pin fixes the program, not the advisory database, which changes daily; two runs of the same version can still differ.

## 3. The one sanctioned edit of the copied settings

- **Decision:** a consumer may append exact host names to `sandbox.network.allowedDomains`. The copy must be byte for byte the kit's copy with those names appended. No wildcard, IP address, port or URL. In CI a host not already on the base branch fails the pull request that adds it. Amended 2026-11-22 (owner): a host the kit's own template lists at the pinned revision is exempt when that revision is on the kit's main and descends from the base's pinned revision (an unreleased branch or a downgrade waives nothing); only a consumer's own hosts fail once. The upgrade is a High task, but on an advisory repository its approvals are the author's own record, so the once-failure was the only signal a human saw: the reviewer of an upgrade reads its settings diff.
- **Why:** a sandbox that cannot reach the project's package registry is unusable, and `docs/09` already told consumers to add registries, which then failed the check (release gate K5).
- **This is a deliberate carve-out** from "the copy is exactly the kit's". It is bounded so that it cannot be combined with another change, cannot pass unseen, and is approved by a human once per host. The first implementation compared parsed JSON and accepted retyped values and duplicate keys; the byte comparison replaced it.
- **Consequences:** each added host widens what the sandbox can reach, and the kit cannot judge whether a host is a registry. A rollback below 0.2.0 needs the added hosts removed first.

## 4. Layout is detected, not configured

- **Decision:** the import root is `src/` only when it is a real folder holding a package and the target has no package at the top level other than `tests`; otherwise the target. With packages in both, the target stays the root and the evidence says so. import-linter runs from the import root; nothing goes in `PYTHONPATH`. `sitecustomize` and `usercustomize` are blocked like any shadowing module.
- **Why:** no manifest key to forget, and no project that passed before changes behaviour. An ambiguous layout is reported, not blocked, because blocking it would break flat projects that also have a `src/` folder.
- **Consequences:** a `src` project that also keeps a package at the top (for example `scripts/` with an `__init__.py`) is treated as flat and its import gates fail, with the note naming both. The decision reads the working tree, so an untracked package folder at the top changes it locally.

- **Data/contracts/migrations impact:** `aek.copies.json` gains `host`; the evidence schema gains the status `nothing_to_audit`; `templates/claude-settings.json` also denies edits of `aek.copies.json`. `docs/08` and `docs/09` describe all four.
- **Failure and rollback plan:** a consumer rolls back by installing its previous revision. A GitHub consumer with no added host rolls back cleanly; a Bitbucket consumer cannot go below 0.2.0 (the install is refused and changes nothing); added hosts must be removed first.
