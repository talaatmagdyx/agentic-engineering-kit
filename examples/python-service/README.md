# Python profile reference service

A disposable service the kit runs its Python profile against, so the gates are proved on something other than production code. It has one pure domain function (`orders/domain.py`), one port (`orders/ports.py`) and one SQLite adapter (`orders/adapters.py`), with tests. It has no API endpoint and no dependencies of its own; the tools come from the kit's lock.

Run the profile from the kit root:

```bash
uv run --locked python -I scripts/verify.py --profile python --target examples/python-service --evidence evidence.json
```

The gate definitions here are the project's own: `ruff.toml`, `pyrightconfig.json` (basedpyright in Pyright's standard mode) and `.importlinter` (the layer contract). The Semgrep rules are the kit's, in `profiles/python/semgrep`.
