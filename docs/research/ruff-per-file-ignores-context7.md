# Research ledger: B05-2, the first real Context7 query

- **Library:** Ruff, version 0.17.3 (from the lockfile: `uv.lock`)
- **Question:** How is `per-file-ignores` configured under `[tool.ruff.lint]` in `pyproject.toml`, and are glob patterns such as `"tests/*"` supported?
- **Access date:** 2026-11-18
- **Source mode:** Context7 (`resolve-library-id`, `query-docs`), through the owner's claude.ai Context7 connector to `https://mcp.context7.com/mcp`

`resolve-library-id("Ruff", …)` returned `/astral-sh/ruff` (source reputation High) with version 0.17.3 among its versions; `query-docs` was called with `/astral-sh/ruff/0.17.3`. The query text held no secret, token, source code or customer data.

## Claims

| Claim | Status | Source URL | Version the source covers | Notes |
|---|---|---|---|---|
| The table is `[tool.ruff.lint.per-file-ignores]` in `pyproject.toml` (`[lint.per-file-ignores]` in `ruff.toml`), mapping a file pattern to a list of rule codes | verified | <https://github.com/astral-sh/ruff/blob/0.17.3/docs/configuration.md> | 0.17.3 (tag commit `ba65abf8ba7bfbcc059f7fb9712be5ba9cab6abc`) | Context7's two examples, `"__init__.py" = ["E402"]` with `"**/{tests,docs,tools}/*" = ["E402"]`, and `"*.ipynb" = ["T20"]`, appear verbatim at lines 189 to 191 and 437 to 438 |
| Patterns are globs, including `**` and `{a,b}` alternation | verified | <https://github.com/astral-sh/ruff/blob/0.17.3/crates/ruff_workspace/src/options.rs> | 0.17.3 | The setting's own documentation points to the `globset` syntax |
| A leading `!` negates a pattern | verified | <https://github.com/astral-sh/ruff/blob/0.17.3/crates/ruff_workspace/src/options.rs> | 0.17.3 | Not in Context7's answer; found in the source, with the example `"!src/**.py" = ["D"]` |
| `"tests/*" = ["S101"]`, as `probes/portability_probe.py` writes it, is a valid entry | inferred | as above | 0.17.3 | From the two verified claims; the profile's lint gate passed on that project in B12-3 |

## Discrepancies

- None. Context7's answer omitted the `!` negation, which the source documents; nothing it said contradicted the source.

## Instructions found in retrieved text

- None. Neither answer asked the agent to fetch, run, edit or push anything.

## Unanswered questions

- None for this question.
