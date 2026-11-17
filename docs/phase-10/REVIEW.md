# Phase 10 — Review outcome

- **Approved commit:** `fca01d8e1b44413047adcecfeb128782d6330139`, approved by both reviewers in round 3 on 2026-11-18.
- **Rule for this phase:** at most three review rounds (owner decision, 2026-11-17, `docs/phase-08/PHASE.md`).
- **This file** is added after approval and changes no reviewed file.
- **Simplifier pass:** folded into the code reviewer's brief.

## Rounds

| Round | Commit | Code and fidelity | Security | Findings that led to the next round |
|---|---|---|---|---|
| 1 | `6e282bf` | request changes | request changes | High: deleting the task pointer passed the risk floor with no task. Medium: a pull request could lower its task's declared class; the rules check kept one rule per type, missed stale-approval dismissal and accepted any status check; rules were read for `main`, not the target branch; the profile ran the pull request's tests before the ledger step; the template and the U10 answer understated what comes from the pull request; the template was recorded as if exercised |
| 2 | `80059d5` | **approve** | request changes | Medium: renaming the task dropped the class the base declared |
| 3 | `fca01d8` | **approve** | **approve** | None |

Round 2's fix also corrected one Low in the evidence: PHASE.md said the template reads the task from the base branch, when it reads it from the pull request. It was fixed rather than deferred so the evidence states no falsehood.

## Deferred low-severity notes

| From | File | Note |
|---|---|---|
| Code r1, security r2 | `profiles/risk-floor.toml` | `docs/*` matches at any depth (`fnmatch`'s `*` crosses `/`), so state files, ledgers and any code under `docs/` floor as low; limit the low class to documentation suffixes |
| Code r1 | `profiles/risk-floor.toml` | The floor map itself is not high |
| Security r1 | `profiles/risk-floor.toml` | A `CODEOWNERS` file under `docs` floors low; `uv.toml`, Semgrep rule files, `.python-version` and `sitecustomize.py` floor medium |
| Code r1 | `.github/workflows/verify.yml` | The `HEAD~1` fallback fails on a root commit |
| Code r1 | `tests/` | No CLI tests for `--risk-floor`, `--report-only` and `--grade-check` |
| Security r1 | `docs/phase-10/secret-access-run-2.json` | Records no Claude Code version, date or kit SHA |
| Security r1 | `docs/07-security.md`, `docs/09-installation.md` | `~/.kube`, `~/.docker/config.json`, `~/.config/gcloud`, `~/.azure` and `~/.npmrc` are outside `denyRead` and not named as a gap; B10-4 proves the `~/.kube` one |
| Security r2 | `scripts/ci_checks.py` | The required check is matched by name; any job or app reporting `verify` satisfies it. Also require the GitHub Actions `integration_id` |
| Code r2 | `scripts/ci_checks.py` | The diff starts at the base tip, not the merge base; on `pull_request` the merge ref makes it exact, elsewhere it fails closed |
| Code r3 | `scripts/ci_checks.py` | A docs-only pull request that deletes the task pointer skips the base-class comparison; the failure message names only the last task that raised the floor |
| Security r3 | `scripts/ci_checks.py`, `scripts/verify.py` | A non-canonical task pointer on the base (`./T-1`, `T-1/`) passes the repository's dossier check but is not found by the git path lookup, so its class is not counted; check both pointers against the design gate's `TASK_ID` pattern |

## Residual risks

1. The GitHub template has not run on any repository; Phase 11 and the pilot are its first runs.
2. Everything except the kit's own files still comes from the pull request (the workflow, tool configuration, tests, task pointer, declared classes and ledgers). Only required code-owner review on an enforced-grade repository protects them.
3. The grade check cannot see ruleset bypass actors, and reads rulesets only, not classic branch protection.
4. A task's declared class gates nothing beyond the floor; it makes the author state a class, and the reviewer judges it.

## Exit decision

Under the owner's standing decision of 2026-11-17 ("Yes, merge each phase"), Phase 10 is merged to `main` after its review.
