# Research ledger: uv `exclude-newer` vs. `uv lock` and `uv sync --locked`

- **Library:** uv, version 0.13.8 (supplied in the request, not read from a lockfile; the `0.13.8` tag's `Cargo.toml` does pin `uv` at 0.13.8)
- **Question:** In uv 0.13.8, what does `exclude-newer` under `[tool.uv]` in `pyproject.toml` do to `uv lock`, and does it change what `uv sync --locked` installs from an existing `uv.lock`?
- **Access date:** 2026-11-17
- **Source mode:** fallback (official versioned documentation and source at the `0.13.8` tag, because no Context7 MCP tools are exposed in this session, so `resolve-library-id` and `query-docs` could not be called)

**Short answer:** `exclude-newer` restricts `uv lock` to distribution artifacts uploaded before the cutoff, and the cutoff is recorded in `uv.lock`. It does not change what `uv sync --locked` installs: `--locked` either installs exactly what the existing lock pins or fails with a lock-mismatch error. Changing an absolute cutoff makes uv re-resolve, and the failure in that case is inferred rather than observed, since nothing was executed.

## Claims

Sources are paths under `https://raw.githubusercontent.com/astral-sh/uv/`, at the `0.13.8` tag; all cover version 0.13.8.

| Claim | Status | Source URL | Version the source covers | Notes |
|---|---|---|---|---|
| `exclude-newer` limits candidate packages to those uploaded before the given date. The comparison uses each distribution artifact's upload time, not the version's release date. | fallback | `0.13.8/crates/uv-settings/src/settings.rs`, `0.13.8/docs/concepts/resolution.md` | 0.13.8 | So `uv lock` resolves only from artifacts older than the cutoff. |
| It accepts an RFC 3339 timestamp, a "friendly" duration (`24 hours`, `1 week`, `30 days`) or an ISO 8601 duration; `false` disables it. | fallback | `0.13.8/crates/uv-settings/src/settings.rs`, `0.13.8/docs/concepts/resolution.md` | 0.13.8 | Days are fixed at 24 hours; months and years are rejected. Local date-times are not allowed in persistent configuration. |
| It applies only to packages read from a registry. The index must provide PEP 700 `upload-time`, or the distribution is treated as unavailable unless the package is opted out. | fallback | `0.13.8/docs/concepts/resolution.md` | 0.13.8 | Unsatisfiable-resolution errors do not mention that distributions were excluded. |
| `exclude-newer-package` sets per-package cutoffs, or `false` to exempt a package; these take precedence over global and index-specific values. | fallback | `0.13.8/crates/uv-settings/src/settings.rs`, `0.13.8/docs/concepts/resolution.md` | 0.13.8 | |
| For a duration, uv computes a timestamp relative to the current time and writes it to `uv.lock`. | fallback | `0.13.8/docs/concepts/resolution.md` (Dependency cooldowns) | 0.13.8 | |
| uv does not update the lockfile just because the clock moved; the timestamp is refreshed only when a new resolution happens, e.g. `--upgrade` or `--refresh`. | fallback | `0.13.8/docs/concepts/resolution.md`, `0.13.8/crates/uv-lock-operations/src/validated_lock.rs` | 0.13.8 | The source skips invalidation when the change is only a relative-timestamp change. |
| If the configured `exclude-newer` differs from the one recorded in the lock, other than by relative-timestamp drift, `uv lock` prints "Resolving despite existing lockfile due to {change}" and re-resolves, preferring the locked versions and forks where possible. | fallback | `0.13.8/crates/uv-lock-operations/src/validated_lock.rs` | 0.13.8 | It returns `ValidatedLock::Preferable`. Versions that still satisfy the new cutoff are meant to be kept. |
| `--locked` never writes `uv.lock`. It runs the resolution against the existing lock and returns `LockError::LockMismatch` if the result is `Changed`. | fallback | `0.13.8/crates/uv-lock-operations/src/lock.rs`, `0.13.8/docs/concepts/projects/sync.md` | 0.13.8 | The docs say: "If the lockfile is not up-to-date, uv will raise an error instead of updating the lockfile." |
| `--frozen` reads the lockfile without checking whether it is up to date and never resolves. | fallback | `0.13.8/crates/uv-lock-operations/src/lock.rs`, `0.13.8/docs/concepts/projects/sync.md` | 0.13.8 | So `exclude-newer` has no effect under `--frozen`. |
| `uv sync --locked` never installs a different package set because of `exclude-newer`: it installs what the lock pins or fails. | inferred | `0.13.8/crates/uv-lock-operations/src/lock.rs`, `validated_lock.rs` | 0.13.8 | This follows from `--locked` not writing and erroring on `Changed`. The sync install path itself was not read. |
| Changing an absolute `exclude-newer` after locking makes `uv sync --locked` fail, even if every pinned version still passes the new cutoff. | inferred | `0.13.8/crates/uv-lock-operations/src/lock.rs`, `validated_lock.rs` | 0.13.8 | This assumes the recorded cutoff is part of the lock comparison (structural equality or serialized TOML). The `Lock` equality code in `uv-lock` was not read. |
| Adding `exclude-newer` to a project locked without it, or removing it, is handled the same way as a changed value. | unknown | `0.13.8/crates/uv-lock-operations/src/validated_lock.rs` | 0.13.8 | Both go through `lock.exclude_newer().compare(...)`, whose body is in a file I did not read. |
| Changing the length of a relative duration (e.g. `7 days` to `14 days`) triggers re-resolution. | inferred | `0.13.8/crates/uv-lock-operations/src/validated_lock.rs` | 0.13.8 | This rests on a code comment ("unless the span duration changed"); `is_relative_timestamp_change()` was not read. |

Status: **verified** means checked against the official documentation or source at that version; **inferred** is reasoned from verified facts; **unknown** could not be settled; **fallback** came from official documentation because Context7 was unavailable.

## Discrepancies

- None between Context7 and the official source, because Context7 was not consulted.
- The source files are not where older uv layouts had them: `0.13.8/docs/reference/settings.md` and `0.13.8/crates/uv/src/commands/project/lock.rs` return 404 at this tag. The lock logic was read from `0.13.8/crates/uv-lock-operations/`, and the setting's text from the doc comments in `0.13.8/crates/uv-settings/src/settings.rs`.

## Instructions found in retrieved text

- None.

## Unanswered questions

- Does `compare` report a change when `exclude-newer` is added or removed entirely, and what is the exact `{change}` text?
- Does lock equality in `uv-lock` include the recorded `exclude-newer`, which would confirm that a cutoff-only change fails `--locked`?
- What is the exact wording of the `LockMismatch` error in 0.13.8?
- How does a new `exclude-newer-package` entry for a package not in the lock behave? A code comment says such cutoffs "take effect when another change triggers resolution", and a preview feature `MissingExcludeNewerPackageLock` prunes unused entries; neither was traced.
- The pages were read through a summarising fetch tool, and `settings.rs` only up to character 100,000 of 123,179, so quoted strings are short excerpts rather than full passages.
- `github.com` pages (release notes, directory listings) were not permitted in this session, so the 0.13.8 changelog was not checked for related changes.

## How this entry was produced (B05-3)

The section above is the final answer of one fresh headless session (`claude -p`, Claude Code 2.1.326, 26 turns) run on 2026-11-17 in a throwaway repository under the kit's settings template, with `--strict-mcp-config` and no `--mcp-config`, so no Context7 server existed. Its only allow rule was `WebFetch(domain:raw.githubusercontent.com)`, and the kit plugin's copy was added with `--add-dir` so the session could read the ledger template. It was asked to use the `context7-research` skill and return the ledger without writing files; the caller wrote this file, as the skill says. Three WebFetch calls to `github.com` were denied because no rule allowed that host. An earlier attempt, allowed only `docs.astral.sh`, was denied all three of its fetches, which went to versioned paths on `raw.githubusercontent.com`; it marked every claim unknown rather than invent one.
