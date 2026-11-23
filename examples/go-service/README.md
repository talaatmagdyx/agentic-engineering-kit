# Go profile reference service

A disposable Go module the kit runs its Go profile against (ADR-016), so the gates are proved on something other than production code. It has one pure function (`orders/orders.go`) with tests, and no requirements in `go.mod`, so the dependency audit reports `nothing_to_audit`.

Run the profile from the kit root, with `go`, `gofmt` and the pinned Gitleaks and OSV-Scanner on `PATH`:

```bash
uv run --locked python -I scripts/verify.py --profile go --target examples/go-service --evidence evidence.json
```

The gates are `gofmt`, `go vet`, Gitleaks, OSV-Scanner and `go test -race`; `tests/test_go_profile.py` breaks a copy of this module once per gate.
