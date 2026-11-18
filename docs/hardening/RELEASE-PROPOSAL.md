# Release proposal — 0.2.0 (hardening)

- **Date:** 2026-11-18. **Branch:** `hardening/v0.2.0`, local only. **Reviewed candidate:** `f9563ca033ddeb9b2bd4519a94ec6a0c76cdd53c`. The commits after it are this file and the one-line fix of round 3's L3 with its test. **Base:** `2250e4217bbcfa4d948f878b4760b04a534ab125`.
- **Recommendation: not ready to tag.** The code is complete, review round 3 approved it, and it passes with the real scanners locally. Still open: the kit's CI result on the draft pull request, a run of each consumer CI stub, and the deny-fixture probe. What is needed is listed under "Before a tag".
- Commit messages were rewritten once before review by a human (trailers removed), so the commit IDs here are the rewritten ones; the files are unchanged.
- The branch is pushed and a draft pull request is open. Nothing was merged, tagged or released. The consumer `historical-engine` was copied and never modified; it stays pinned to the base revision.

## What was built

| Phase | Result |
|---|---|
| H06 tools | `profiles/python/tools.toml`, `verify.py --preflight`, version mismatch is `blocked`, status `nothing_to_audit`, deny probe extended |
| H05 layout | `src` layout support, `examples/python-service-src` |
| H02 roles | `reliability-reviewer`, `performance-reviewer` (ADR-013) |
| H03 skills | `tdd-implementation`, `requirements-analysis`, `templates/REQUIREMENTS.md` (ADR-014) |
| H04 CI | `verify.py --ci`, `templates/ci/bitbucket-pipelines.yml`, `--install --host` |
| H07 adoption | added-domain rule for copied settings, grade checklist, version 0.2.0 |
| Review fixes | ADR-015; see "Reviews" |

## Evidence

Workstation: macOS arm64, Python 3.12.2, uv 0.13.8, Gitleaks 8.30.1. Rows 1 to 10 were recorded **without OSV-Scanner**; rows 11 to 14 were recorded afterwards at `48bc7bb` with OSV-Scanner 2.7.0, taken from the project's release page and matching its published SHA-256 (`d4926ef8…bdf70b` for `darwin_arm64`; the same file lists the `linux_amd64` checksum the kit pins).

| # | Command | Result |
|---|---|---|
| 1 | `uv run --locked python -I scripts/verify.py` at the candidate | 13 of 13 PASS |
| 2 | `AEK_ALLOW_SKIP=1 uv run --locked python -P -m unittest discover -s tests` | 149 tests at the branch head, OK, 2 classes skipped (`PythonProfile`, `SimplifierParity`: they need the real OSV-Scanner) |
| 3 | The same without `AEK_ALLOW_SKIP` | The same two classes error with "osv-scanner is not installed; install osv-scanner 2.7.0 from …" |
| 4 | `verify.py --preflight` | `PASS gitleaks 8.30.1`, `BLOCKED osv-scanner is not installed`, exit 1 |
| 5 | Candidate kit run on an unmodified copy of `historical-engine` (still pinned to the base) | consumer check PASS; profile: 8 PASS, dependency audit BLOCKED (no OSV-Scanner), same as before the hardening |
| 6 | On that copy: upgrade to the candidate | 3 files written, consumer check PASS |
| 7 | Append `pypi.org` to the allowed domains; consumer check; reinstall twice | PASS with a NOTE naming `pypi.org`; `KEPT` on both reinstalls |
| 8 | Roll back to the base with `pypi.org` still present | Refused, "nothing was changed"; consumer check still PASS at the candidate |
| 9 | Remove `pypi.org`; roll back to the base | 3 files written, consumer check PASS at the base |
| 10 | SHA-256 of every file before step 6 and after step 9 | Identical except `aek.copies.json`, which gained `"host": "github"`; the base kit ignores that key (step 9's check passes) |

| 11 | `verify.py --preflight` with both scanners | `PASS gitleaks 8.30.1`, `PASS osv-scanner 2.7.0`, exit 0 |
| 12 | `uv run --locked python -P -m unittest discover -s tests`, no `AEK_ALLOW_SKIP` | **178 tests, OK, none skipped** (`PythonProfile` and `SimplifierParity` included) |
| 13 | `verify.py --profile python` on copies of `examples/python-service` and `examples/python-service-src`, each with the kit's lock | 9 of 9 gates PASS on both; the `src` service's tests ran with `pythonpath=<target>/src` |
| 14 | The same on an unmodified copy of `historical-engine` | consumer check PASS; 9 of 9 gates PASS, dependency audit included |
| 15 | Kit CI on draft pull request 2 (`hardening/v0.2.0` → `main`) | See the pull request's `verify` check; recorded here once it has finished |

## Reviews

Reviewers were fresh-context subagents with read-only instructions. None is a human review.

| Round | Commit | Reviewers | Verdicts | Main findings |
|---|---|---|---|---|
| 1 | `7918779` | code; architecture; security; reliability and performance | 4 × request changes | Added domains dropped on the second install; settings comparison accepted retyped values and duplicate keys; a pull request could choose which CI stub is checked; an emptied lock passed the audit; `sitecustomize.py` ran inside the import gate; `src` detection; token in the tests' environment; ambiguous base ref; kit adoptable as a uv workspace member; partial installs; silent test skip |
| 2 | `78a5f34` | security and code | request changes | All eleven round-1 points re-attacked: 7 closed, 4 partly. New: a refused rollback still wrote three files; hex-form IP addresses accepted as host names; `nothing_to_audit` read the wrong `pyproject.toml` for a lock above the target; four fixes without a failing test |
| 3 | `f9563ca` (the diff `78a5f34..f9563ca` only) | security and code | **approve** | No Critical, High or Medium. All five round-2 findings and the `f9563ca` change closed. Three Low: L1, L2, L3 below |

Three rounds is the kit's limit. After round 3, at the owner's request, its three Low findings were fixed:

- **L3:** `dynamic` dependencies no longer count as "declares none". One line with test cases; not reviewed.
- **L1 and L2** (`f7e47ff`): reviewed alone, diff only, by a code reviewer: **approve**, with two follow-ups. Both were taken in `50242f9`: a rollback to a kit that accepts no added domain is now refused from the settings file as it is, so neither a removed stamp nor an edited `aek.yaml` gets past it; and an install that resets a copy's owner says so with a `RESET` line. **`50242f9` is not reviewed.**

### Deferred low-severity notes

| From | File | Note |
|---|---|---|
| Round 2, N4 | `scripts/ci_checks.py`, Bitbucket stub | Tokens are out of the tests' environment but readable from an ancestor process on Linux (stated in `docs/09`) |
| Round 2, N7 | tests | No test fails if `[tool.uv] dev-dependencies` stops counting as a declared dependency |

## Acceptance criteria (`K01-AUDIT.md`, section 7)

| # | Criterion | State |
|---|---|---|
| 1 | `verify` and all tests pass on Linux CI; a workstation without the binaries is told what to install | **Partly.** Local only; no CI run. The message is in place |
| 2 | Five roles and six skills validate; each new one has recorded eval outcomes | **Partly.** They validate. Eval cases are written; none was run |
| 3 | One `--ci` command in both stubs; a passing and a failing run recorded on GitHub and Bitbucket | **Not met.** The command and a parity test exist. Neither stub has run on a host |
| 4 | All nine gates pass on the flat service, the `src` service and a copy of the consumer | **Met locally** (rows 13 and 14) |
| 5 | Flat-layout evidence unchanged | **Met locally**: the `PythonProfile` class, which fixes the flat service's statuses gate by gate, passes with the real scanners (row 12) |
| 6 | 16 deny fixtures match on the template and on the consumer's settings | **Not run.** The probe starts Claude sessions on the owner's login |
| 7 | Install, upgrade, rollback and uninstall leave project files identical | **Met** for install, upgrade and rollback (steps 6 to 10). Uninstall is covered by unit tests only |
| 8 | No check relaxed | **Two deliberate, recorded exceptions:** the added-domain rule (ADR-015, decision 3) and `nothing_to_audit` (release gate K2). Round 1 found both had been built too loosely; both were tightened, and round 3 found no weakening in them |
| 9 | Five independent reviews, every finding dispositioned | **Partly.** Reviews ran; the dispositions are in the commit messages and ADR-015, not in a findings ledger |
| 10 | One version everywhere | **Not met by decision.** The package is 0.2.0; the plugin manifest is 0.5.0 because it was already 0.4.0 and only goes up (CHANGELOG) |
| 11 | Labelled beta | Met |

## Known limits that ship with this proposal

1. An upgrade that moves a scanner pin fails its own pull request (`docs/09`). A kit-side download script would remove this; it is an open owner decision (ADR-015, decision 1).
2. The Bitbucket stub has never run, suits only a repository with no pipeline file, and cannot reach the enforced grade.
3. The audit promised items that were not built: evidence-schema output for the deny probe (it writes a summary instead), a workstation attestation format, golden tasks for the two new roles, and `--grade-check` listing the missing items (it points to the checklist).
4. Tokens are removed from the tests' environment, but on Linux a test can still read an ancestor process's starting environment. Keep both tokens read-only.
5. A `src` project that also keeps a package at the top level is treated as flat; the evidence names both.
6. Pre-existing and unchanged: the CI stub comes from the pull request; code in the target can make the two loading gates pass; nothing checks that a target's lock matches its `pyproject.toml`.

## Before a tag

1. Done: the full test suite with the real scanners (row 12).
2. Review `50242f9` (the follow-up to L1 and L2), diff only.
3. Run the 16 deny fixtures on the template and on the consumer's settings (owner's login).
4. The branch is pushed and a draft pull request is open; record the kit CI result (row 15). Run each consumer stub once green and once red on a real repository.
5. Owner decisions: the kit-side download script; whether the Bitbucket stub should own the whole pipeline file; the version split; approval of ADR-013, ADR-014 and ADR-015.
6. Then, separately, approve upgrading `historical-engine`.
