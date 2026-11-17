# Phase 04 — Review outcome

- **Approved commit:** `1f9fbd7b93e854f2696aa45ea8f39a678155fcff`, approved by both reviewers in round 9 on 2026-11-17.
- **Rule:** independent reviewers review until both approve the same commit (owner instruction, Phase 01). Ways for a pull request to fake the test gate without visibly editing a test count as low (owner decision, Phase 02).
- **This file** is added after approval and changes no reviewed file.

## Rounds

| Round | Commit | Code and fidelity | Security | Medium findings that led to the next round |
|---|---|---|---|---|
| 1 | `e2e0dcb` | request changes | request changes | Fixture oracles passed when no session ran; the runner ignored a consumer's settings although `docs/09` said it checked them; the `ask` rules missed four push forms |
| 2 | `3a866f6` | request changes | approve | Fixture 15 accepted one chained denial as proof for all four push forms |
| 3 | `c314c44` | approve | request changes | The dev container mounted `.git` read-write, so code inside could plant git configuration the host then ran |
| 4 | `47cdd42` | request changes | approve | The container shared the host's working tree, so ignored files it wrote (`.venv`, `.claude/settings.local.json`) reached the host unseen |
| 5 | `593ce8c` | request changes | request changes | The read-only `.git` mount exposed credentials in `.git/config`; Git LFS failed silently; `docs/07` denied the writable outbox |
| 6 | `7f8d378` | approve | request changes | A committed symlink could redirect the inbox or outbox mount; `--all` exported stashes and notes |
| 7 | `e687c81` | request changes | request changes | Folder-name keys let two repositories share directories; a quote in a folder name injected a host command |
| 8 | `c697422` | approve | request changes | Path-keyed directories could nest inside another workspace's writable outbox |
| 9 | `1f9fbd7` | **approve** | **approve** | None |

Rounds 3 to 9 were all about B04-7, the dev container recipe, which ended in a different design from the one first built: the agent works on its own clone, made from a host bundle of branches and tags in a read-only inbox, and its commits come back as a bundle the developer fetches and reviews.

## Deferred low-severity notes

Recorded, not applied, so the approved commit stays final.

| From | File | Note |
|---|---|---|
| Code r1 | `scripts/verify.py` | `check_roles` reads the first `tools:` line, and scans the body when the frontmatter is unclosed |
| Code r1 | `scripts/verify.py` | A plugin report with no `contents` key is not caught, and a non-dict warning raises instead of failing cleanly |
| Code r1 | `probes/deny_fixtures.py` | A `~/.claude/settings.json` that did not exist before a run is not removed if a session creates it |
| Code r3 | `probes/deny_fixtures.py` | Fixture 7's evidence stores no `is_error` or `num_turns` |
| Code r2, r3 | `docs/phase-04/PHASE.md` | The plan row still says "Thirteen"; some evidence rows cite older commits; fixture 15 is missing from the "Stopped by" list |
| Code r2 | `docs/09-installation.md` | Fixture 4, like 6 and 13, also probes the home directory |
| Code r3 | `.openidea/.gitignore` | An unrelated IDE file was committed in `c314c44` |
| Security r1 | `templates/claude-settings.json` | The credential paths denied for reading are a short list; `~/.kube/config`, `~/.docker/config.json` and others are readable |
| Security r2 | `templates/claude-settings.json` | `bash -lc` and a `-c alias.p=push` alias get past the `ask` rules |
| Code r2, security r2 | `templates/claude-settings.json` | `Bash(git * push*)` also asks for `git stash push` and commit messages that contain "push" |
| Security r3 | `.github/workflows/verify.yml` | npm publishes no sha256, so the pinned sha256 is checked against the downloaded tarball, which matched npm's sha512 integrity, not against a published value |
| Security r1, r4 | `templates/devcontainer/Dockerfile` | apt packages are not pinned |
| Code r5 | `templates/devcontainer/Dockerfile` | Submodules are not fetched |
| Code r6 | `templates/devcontainer/Dockerfile` | The LFS check covers only the checked-out branch |
| Code r6, r7 | `templates/devcontainer/Dockerfile` | A detached host `HEAD` stays detached in the clone; when branch tips coincide the clone may check out a different branch |
| Code r6 | `docs/09-installation.md` | Uncommitted host changes do not reach the agent |
| Code r5, security r5, r7 | `docs/09-installation.md` | The fetch refspec has no `+` or `--no-tags`; "branches and tags" omits `HEAD`, whose detached commits also travel |
| Code r6, security r7, r9 | `docs/09-installation.md` | The fetch accepts a directory or symlink planted as `agent.bundle`; no code ran in the tests, but a `[ -f ] && [ ! -L ]` check would reject it |
| Code r8 | `docs/09-installation.md` | `~/.aek"$PWD"` differs from `localWorkspaceFolder` when the shell path is a symlinked one; it fails closed |
| Code r9, security r9 | `templates/devcontainer/devcontainer.json` | The symlink check covers the three `=io` directories, not their ancestors, which only the host user can create; trees left by earlier versions of the recipe were never released |
| Security r9 | `docs/09-installation.md` | On a case-insensitive home directory, two repositories differing only in case share their directories |

## Residual risks both reviewers named

1. Every local control is L2: `.claude/settings.local.json` outranks the template, and the `ask` rules are prefix matches that scripts and other interpreters pass.
2. Outside the dev container the host has push credentials, so on this advisory-grade repository nothing stops an unapproved push but the developer.
3. In the dev container, review of the fetched commits is the only control on what the agent changes; a `.envrc`, `.gitmodules` or settings change approved in review runs on the host after checkout.
4. VS Code's handling of credentials in the dev container, and the dev container CLI itself, were not run; the array-form `initializeCommand` and its variable substitution rest on the specification (U9).
5. CI has not run at any Phase 04 commit; its first run follows the push.

## Exit decision

Given by the owner on 2026-11-17: "Yes push and merge", in answer to whether to push and whether the deviations are acknowledged and the exit approved. **Phase 04 is closed.** Acknowledged deviations: CI pins Claude Code 2.1.326 and fetches the platform binary instead of running `npm install`; the repository root is both plugin and marketplace, with one tolerated `CLAUDE.md` warning; the B04-5 method changed after runs 1 and 2 while the expected outcomes did not; the B04-7 recipe was redesigned well beyond its backlog line; and `.openidea/.gitignore` was committed in `c314c44`. `main` is fast-forwarded to this branch, which also brings in Phase 03.
