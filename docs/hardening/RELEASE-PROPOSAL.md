# Release proposal — 0.2.0 (hardening)

- **Date:** 2026-11-18. **Branch:** `hardening/v0.2.0`, local only. **Reviewed candidate:** `44a25c8a349e67fe08e75ecfc2e9b8691c7c7c0e`. The commits after it are this file and the one-line fix of round 3's L3 with its test. **Base:** `2250e4217bbcfa4d948f878b4760b04a534ab125`.
- **Recommendation: not ready to tag.** The code is complete, its tests pass and review round 3 approved it, but four acceptance criteria are unmet: nothing has run in CI or with the real OSV-Scanner. What is needed is listed under "Before a tag".
- Nothing was pushed, merged, tagged or released. The consumer `historical-engine` was copied and never modified; it stays pinned to the base revision.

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

Workstation: macOS arm64, Python 3.12.2, uv 0.13.8, Gitleaks 8.30.1, **no OSV-Scanner**.

| # | Command | Result |
|---|---|---|
| 1 | `uv run --locked python -I scripts/verify.py` at the candidate | 13 of 13 PASS |
| 2 | `AEK_ALLOW_SKIP=1 uv run --locked python -P -m unittest discover -s tests` | 143 tests, OK, 2 classes skipped (`PythonProfile`, `SimplifierParity`: they need the real OSV-Scanner) |
| 3 | The same without `AEK_ALLOW_SKIP` | The same two classes error with "osv-scanner is not installed; install osv-scanner 2.7.0 from …" |
| 4 | `verify.py --preflight` | `PASS gitleaks 8.30.1`, `BLOCKED osv-scanner is not installed`, exit 1 |
| 5 | Candidate kit run on an unmodified copy of `historical-engine` (still pinned to the base) | consumer check PASS; profile: 8 PASS, dependency audit BLOCKED (no OSV-Scanner), same as before the hardening |
| 6 | On that copy: upgrade to the candidate | 3 files written, consumer check PASS |
| 7 | Append `pypi.org` to the allowed domains; consumer check; reinstall twice | PASS with a NOTE naming `pypi.org`; `KEPT` on both reinstalls |
| 8 | Roll back to the base with `pypi.org` still present | Refused, "nothing was changed"; consumer check still PASS at the candidate |
| 9 | Remove `pypi.org`; roll back to the base | 3 files written, consumer check PASS at the base |
| 10 | SHA-256 of every file before step 6 and after step 9 | Identical except `aek.copies.json`, which gained `"host": "github"`; the base kit ignores that key (step 9's check passes) |

## Reviews

Reviewers were fresh-context subagents with read-only instructions. None is a human review.

| Round | Commit | Reviewers | Verdicts | Main findings |
|---|---|---|---|---|
| 1 | `658e08f` | code; architecture; security; reliability and performance | 4 × request changes | Added domains dropped on the second install; settings comparison accepted retyped values and duplicate keys; a pull request could choose which CI stub is checked; an emptied lock passed the audit; `sitecustomize.py` ran inside the import gate; `src` detection; token in the tests' environment; ambiguous base ref; kit adoptable as a uv workspace member; partial installs; silent test skip |
| 2 | `8d92098` | security and code | request changes | All eleven round-1 points re-attacked: 7 closed, 4 partly. New: a refused rollback still wrote three files; hex-form IP addresses accepted as host names; `nothing_to_audit` read the wrong `pyproject.toml` for a lock above the target; four fixes without a failing test |
| 3 | `44a25c8` (the diff `8d92098..44a25c8` only) | security and code | **approve** | No Critical, High or Medium. All five round-2 findings and the `44a25c8` change closed. Three Low: L1, L2, L3 below |

Three rounds is the kit's limit. After round 3, L3 was fixed (`dynamic` dependencies no longer count as "declares none") with test cases; that one-line change is not reviewed.

### Deferred low-severity notes

| From | File | Note |
|---|---|---|
| Round 3, L1 | `scripts/consumer.py` `install` | The "nothing was changed" refusal of a rollback looks only at stamped copies. With the settings stamp removed from `aek.copies.json`, a rollback skips the settings file and still moves the workflow and `aek.yaml`; the consumer check then fails. Same skip behaviour as the base |
| Round 3, L2 | `scripts/consumer.py` `install` | With stamps that record no owner, an install that names a new owner drops added domains without a `KEPT` or `REPORT` line. It tightens the sandbox |
| Round 2, N4 | `scripts/ci_checks.py`, Bitbucket stub | Tokens are out of the tests' environment but readable from an ancestor process on Linux (stated in `docs/09`) |
| Round 2, N7 | tests | No test fails if `[tool.uv] dev-dependencies` stops counting as a declared dependency |

## Acceptance criteria (`K01-AUDIT.md`, section 7)

| # | Criterion | State |
|---|---|---|
| 1 | `verify` and all tests pass on Linux CI; a workstation without the binaries is told what to install | **Partly.** Local only; no CI run. The message is in place |
| 2 | Five roles and six skills validate; each new one has recorded eval outcomes | **Partly.** They validate. Eval cases are written; none was run |
| 3 | One `--ci` command in both stubs; a passing and a failing run recorded on GitHub and Bitbucket | **Not met.** The command and a parity test exist. Neither stub has run on a host |
| 4 | All nine gates pass on the flat service, the `src` service and a copy of the consumer | **Not met here.** The dependency audit needs OSV-Scanner. The other eight pass on all three |
| 5 | Flat-layout evidence unchanged | **Partly.** The flat tests pass; the real-scanner comparison is in the skipped class |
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

1. Install OSV-Scanner 2.7.0 and run the full test suite without `AEK_ALLOW_SKIP`.
2. Decide whether L1 and L2 are fixed before the tag or carried.
3. Run the 16 deny fixtures on the template and on the consumer's settings (owner's login).
4. Push the branch and let the kit's own CI run; run each stub once green and once red on a real repository.
5. Owner decisions: the kit-side download script; whether the Bitbucket stub should own the whole pipeline file; the version split; approval of ADR-013, ADR-014 and ADR-015.
6. Then, separately, approve upgrading `historical-engine`.
