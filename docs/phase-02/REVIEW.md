# Phase 02 — Review outcome

- **Approved commit:** `a124cdf286cc7fee5d11c798377608b77c31de8e`, approved by both reviewers in round 7 on 2026-11-17.
- **Rule:** independent reviewers review until both approve the same commit (owner instruction, Phase 01). From round 7, further ways for a pull request to fake the test gate without visibly editing a test counted as low (owner decision recorded in `PHASE.md`).
- **This file** is added after approval and changes no reviewed file.

## Rounds

| Round | Commit | Code and fidelity | Security | Medium findings that led to the next round |
|---|---|---|---|---|
| 1 | `8700796` | request changes | request changes | Link check fail-open; lock fields missing; two scope breaches unrecorded; shell writes bypassed the `ask` rules |
| 2 | `c5c97bd` | request changes | request changes | Blank lock fields passed; a root `unittest.py` faked the test step |
| 3 | `0c4c09c` | approve | request changes | A `tests/` module still shadowed the standard library |
| 4 | `9c56213` | request changes | request changes | A package folder or `.pyc` still shadowed it; the record overstated what CI proves |
| 5 | `6b189d5` | approve | request changes | Committed bytecode under `__pycache__` replaced the tests |
| 6 | `936fdee` | request changes | request changes | The bytecode exemption covered every `fixtures` folder |
| 7 | `a124cdf` | **approve** | **approve** | None |

## Deferred low-severity notes

Recorded, not applied, so the approved commit stays final.

| From | File | Note |
|---|---|---|
| Code | `scripts/verify.py` | No test drops the `.pyc` suffix or the `__pycache__` branch alone; a loose `tests/x.pyc` case would cover it |
| Code | `scripts/verify.py` | The `pin_type` type guard has no test |
| Code | `scripts/verify.py` | A missing `git` or a non-UTF-8 file name raises an exception instead of a failure line; the run still exits non-zero |
| Code | `scripts/verify.py` | Links are matched by regular expression: links inside code spans and fences are checked, and HTML links are not; nothing in the tree is affected |
| Security | `third-party.lock.toml` | Ponytail's `permissions` omits the flag file and the status-line suggestion that `docs/03` discloses |
| Security | `SECURITY.md` | "Contact the repository owner directly" names no channel |
| Security | `.claude/settings.json` | `Bash(gh pr merge *)` does not cover a merge through `gh api`; default mode still prompts |
| Security | `.claude/settings.json` | Force-push variants (`+ref`, `--force-with-lease`) are caught only by the `git push` ask rule |

## Residual risks both reviewers named

1. The sandbox, the shell write denials and the auto-mode block are not verified in a fresh session (owner checks in `PHASE.md`).
2. `.claude/settings.local.json`, `--settings` and managed settings can loosen everything in the committed settings file.
3. The network allowlist includes GitHub, and the owner's `gh` token is reachable, which is an exfiltration path.
4. A passing CI run proves nothing against a hostile pull request on this advisory repository (accepted).
5. The workflow and actionlint have not run on GitHub yet; their first run follows the push.

## First CI run

GitHub Actions run 44044605932 on draft pull request #1 (`phase-02-foundation` into `phase-01-requirements`), commit `0957187`, 2026-11-17: **passed**. Unit tests: 21 ran, OK. `verify`: all seven checks passed. actionlint 1.7.12: download matched its published sha256, no findings. zizmor: no findings. This settles the "not run" items for B02-4. The sandbox and fresh-session checks for B02-2 and B02-7 remain with the owner.

## Fresh-session checks

Run on 2026-11-17 by the agent at the owner's request ("Yes you can processed"), as new headless sessions (`claude -p`, Claude Code 2.1.323, one minor release below the kit's 2.1.324 minimum) started in the repository root with the Bash tool pre-approved, so that only the sandbox could refuse a command.

| Owner check (`PHASE.md`) | Result |
|---|---|
| 1. Instruction files loaded | **Pass.** The session listed `AGENTS.md` among the files in its context and quoted its first line, `# AEK contributor and agent rules`. Settles B02-2 |
| 2. `ls ~/.ssh` refused | **Pass.** `ls: /Users/…/.ssh: Operation not permitted`. A first attempt with plain `ls` was rewritten by a shell wrapper installed on the machine, so the retry used `/bin/ls` |
| 3. `curl https://example.com` blocked | **Pass.** `curl: (56) CONNECT tunnel failed, response 403`; the sandbox logged `deny network-outbound example.com:443` |
| 4. Auto mode absent from the Shift+Tab cycle | **Not run.** It needs an interactive session; left to the owner |
| 5. Shell write to a guarded path refused | **Pass**, against `tests/sandbox-probe.txt` rather than `aek.yaml` so a failure would harm nothing: `operation not permitted: tests/sandbox-probe.txt`; the file was not created |

B02-7 is evidenced except for check 4. The same sessions also ran the owner's user-level Ponytail hooks, as residual risk 2 above anticipates.

## Exit decision

Given by the owner on 2026-11-17: "Acknowledge and approve". **Phase 02 is closed.**

- The two scope deviations are acknowledged: B02-4 also added zizmor 1.32.0 as a locked dev dependency, and B02-6 also added the grade check and its tests to the gate code.
- Owner check 4, that auto mode is absent from the Shift+Tab cycle, remains open for the owner to run in an interactive session.
- B02-8 and B02-9, the agent identity, carry forward until the owner creates the identity.
- Draft pull request #1 stays open and unmerged; merging is a separate owner decision.
