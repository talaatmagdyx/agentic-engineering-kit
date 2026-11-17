# Phase 07 — Review outcome

- **Approved commit:** `3053fb5a2f026aff969b86f22f3b0b014e5d7bdd`, approved by both reviewers in round 11 on 2026-11-17.
- **Rule:** independent reviewers review until both approve the same commit (owner instruction, Phase 01). Ways for a pull request to fake the test gate without visibly editing a test count as low (owner decision, Phase 02). After round 7 the owner was asked whether to cap the loop and answered "Keep going".
- **This file** is added after approval and changes no reviewed file.
- **Simplifier pass:** `f856dfe`, before round 1. It changed only `scripts/python_profile.py`.
- **Evidence:** the three local runs in this folder were produced at `a6de751`; `3053fb5` changed only tests and docs.

## Rounds

| Round | Commit | Code and fidelity | Security | Findings that led to the next round |
|---|---|---|---|---|
| 1 | `3193b7f` | request changes | request changes | A `pytest.py` in the target replaced the test runner; target files that can weaken a gate were not all listed; tests run the target's code with the caller's environment, unstated; the audit fell back to the kit's lock, and an empty target passed |
| 2 | `e14cb1a` | request changes | request changes | High: a `typing_extensions.py` in the target replaced a module import-linter loads; a `pdb.py` or `sniffio.py` did the same to pytest; three pytest settings files were not listed |
| 3 | `4945bbd` | request changes | request changes | A `.pyc` with no source passed the shadowing check; code only in `node_modules/`, `build/`, `dist/` or a hidden folder, or in a file over 1 MB, was skipped by a tool's defaults; Ruff obeyed an unlisted `.ignore` |
| 4 | `7ff24ba` | request changes | request changes | A `.pyi` stub beside a module hid its type errors; a tracked file named like an option switched every Ruff rule off |
| 5 | `9e7524c` | request changes | request changes | High: a `.basedpyright/baseline.json` in the target hid every type error; a file name beginning with a space dropped out of scope; an `.importlinter` with no contracts passed |
| 6 | `5781b4b` | approve | request changes | High: basedpyright ran a `.venv/bin/python` found in the target |
| 7 | `3d323fa` | approve | request changes | `gitleaks dir` skipped a committed secret under `venv/lib/` by its default allowlist |
| 8 | `a02c99f` | approve | request changes | High: a NUL byte in a file's first 8 KB left it unscanned as binary |
| 9 | `f0b8342` | approve | request changes | High: a file starting with a zip header, sorted first, made Gitleaks read the whole stream as an archive and scan nothing |
| 10 | `f0b8342` | request changes | approve | No test reached the scanned-bytes check, the only thing stopping a crafted tar header |
| 11 | `3053fb5` | **approve** | **approve** | None |

Round 10 reviewed `f0b8342`, the same commit as round 9, after the fix for round 9 had landed in `a6de751` and its evidence in `f0b8342`.

Every round was about one question: can a target's own content make a gate record `pass` without its check having run, or run code before the last two gates? Each finding was reproduced by a reviewer, fixed in the runner, and covered by a fixture that fails without the fix. Several fixes changed how the profile works: in-scope files are named to the tools, the two gates that load target code run last and refuse shadowing, basedpyright gets the locked interpreter and an empty baseline, and Gitleaks is fed the files on stdin and must report scanning every byte.

## Deferred low-severity notes

Recorded, not applied, so the approved commit stays final.

| From | File | Note |
|---|---|---|
| Code r1 | `schemas/evidence.schema.json` | No format checker runs; `skipped_approved` is unconstrained; `completed_at` before `started_at` validates |
| Code r1 | `scripts/python_profile.py` | A dirty tree records `pass` against `HEAD`, with only a note |
| Code r1 | `tests/test_python_profile.py` | The fixture runs share one `.venv` sync in parallel |
| Code r1 | `docs/phase-07/PHASE.md` | The Semgrep pin override is listed as a deviation, not yet an owner decision |
| Security r1 | `scripts/python_profile.py` | Redaction replaces only the home path; other absolute paths and the folder layout under `~` reach the evidence |
| Security r1 | `scripts/python_profile.py` | `uv`, Gitleaks and OSV-Scanner come from `PATH` and are not hash-checked locally |
| Security r3, r5 | `scripts/python_profile.py` | `PYTHONPATH`, `PYTHONHOME` and `GITLEAKS_CONFIG*` are inherited; relative `PATH` entries are kept |
| Security r2, r3 | `scripts/python_profile.py` | The shadowing check looks at top-level names only |
| Security r4 | `scripts/python_profile.py` | `.ipynb`, `.pyw`, shebang scripts, submodules and directory symlinks are out of scope; a huge file list fails with E2BIG; Semgrep's `errors[]` do not block |
| Security r4 | `.github/workflows/verify.yml` | CI runs `uv run python -P`, not `--locked -I` |
| Code r7 | `docs/08-quality-gates.md` | Imports resolve from the tools project's environment, so a dependency the target does not declare is not caught |
| Security r7 | `scripts/python_profile.py` | Ruff's checked-file count is not verified, as basedpyright's and Semgrep's are |
| Code r7 | `docs/phase-07/PHASE.md` | A target path containing a quote fails the tests gate (fails closed) |
| Code r8 | `tests/test_python_profile.py` | No secret fixture runs through the git branch of the file listing; no fixture has a clean binary file |
| Code r8, r9 | `scripts/python_profile.py` | Joining files can create a false finding (fails closed); the whole stream is held in memory; an unreadable file crashes the run (fails closed); symlink text is not scanned; Gitleaks notes may carry ANSI codes |
| Security r8 | `scripts/python_profile.py` | UTF-16 files are not decoded, as with `gitleaks dir` |
| Code r10 | `docs/08-quality-gates.md`, `docs/phase-07/PHASE.md` | They say the fixed first line stops archive reading; that holds for magic at offset 0, and the scanned-bytes check catches the rest |
| Security r10 | `scripts/python_profile.py` | The secrets stream reads the working tree, not `HEAD` |
| Security r10 | `third-party.lock.toml` | The Gitleaks entry's scope still says `gitleaks dir` |
| Code r6–r11 | `docs/` | Wording, rounding and count nits: "neither is a pass", "six small files", one total's range rounding, the B07-3 row's commit, an import's order |
| Security r11 | `profiles/python/semgrep/sql-string-building.yml` | The rule misses SQL built in a variable first, by implicit concatenation or passed by keyword |

## Residual risks both reviewers named

1. A `pass` from the import-contract and test gates means nothing on untrusted code: imported target code runs with the developer's environment and can exit with success. The profile should run only on code you would run anyway, or in the dev container.
2. The target's own gate-definition files and inline suppression comments can weaken any gate. They need owner review, which nothing enforces on an advisory repository.
3. Semgrep's own pins are overridden to clear six advisories; Semgrep does not support that combination, and only `semgrep scan` with local rules is tested on it.
4. CI has not run at any Phase 07 commit; B07-3's "fails in CI" and B07-5's CI timing need a pull request or a push to `main`.

## Exit decision

Given by the owner on 2026-11-17: "Please merge it", in answer to whether the Phase 07 exit is approved, keeping the Semgrep pin override, and the branch is pushed and merged. **Phase 07 is closed.** Acknowledged deviations: basedpyright replaces Pyright; Semgrep's pins on `mcp` and OpenTelemetry are overridden to clear six advisories, a combination Semgrep does not support; the tools live in the kit's lock; the reference service has no API endpoint; Gitleaks and OSV-Scanner are not version-checked locally; a `pass` from the import-contract and test gates means nothing on untrusted code. B07-3's CI failures and B07-5's CI timing come with the first CI run on `main`. `main` is fast-forwarded to this branch.
