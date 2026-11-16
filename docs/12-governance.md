# 12 — Governance, versioning, contribution and ownership

## Roles

Kit maintainer owns version and backwards compatibility. Security owner owns privileged tool policies and accepted exceptions. Developer experience owner maintains onboarding. Language-profile maintainers own executable toolchains. Consumer owners approve project-specific designs and releases.

## Version policy

Use SemVer after initial stability. `0.x` changes may be breaking but require migration notes. Pin one kit revision by full commit SHA in the consumer (`docs/09`); a tag or `latest` is not acceptable as a pin. Version skill behavior, schema, adapter compatibility and gate severities together; release candidates run pilot golden tasks.

## Upstream policy

Maintain `THIRD_PARTY.md` or a machine-readable lock: name, source, exact commit/release, license, attribution requirements, dependency scope, integrity, reviewer and last-evaluated date. The lock also records the pin type (commit SHA, archive digest or hosted service), the minimum agent host version, and whether the upstream ships hooks, MCP servers or mods (`docs/03`). Do not redistribute external skills unless their license expressly permits it. Link/integrate as needed rather than copy by default.

## Design and code changes

Every nontrivial change gets an ADR with status proposed/accepted/rejected/superseded. Mandatory gate weakening requires security/maintainer approval and should never be bundled silently with application implementation. Follow least privilege and backwards compatible migrations.

## Contributions

Issue → small approved design → tests → change → simplifier → review → CI → maintainer merge. Signoff/CLA requirements depend on repository policy. Add at least one positive and one negative evaluation for new skills; add threat tests for new tool permissions. Record user-impact and rollback in each release.

## Documentation ownership

Every docs file names owner and last verification date when adopted. Architecture diagrams and permissions tables must be reviewed when tool versions change. Use single source-of-truth `aek.yaml`/profile schemas rather than duplicate hardcoded rules.
