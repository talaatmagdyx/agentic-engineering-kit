# Python profile reference service, `src` layout

The same disposable service as `examples/python-service`, with its package under `src/`. The kit runs its
Python profile against both, so the gates are proved on a flat layout and on a `src` layout.

```bash
uv run --locked python -I scripts/verify.py --profile python --target examples/python-service-src --evidence evidence.json
```

The profile treats `src/` as the import root only when the target has no package or module of its own at
the top level. A project with both keeps the flat behaviour.
