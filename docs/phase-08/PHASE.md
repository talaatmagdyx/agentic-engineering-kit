# Phase 08 — Simplifier and parity gate

- **Status:** closed by the owner's standing decision of 2026-11-17 (`docs/phase-08/REVIEW.md`). Was in progress. Started 2026-11-17 on the owner's instruction "Approve please finalize all phases in need use this soon".
- **Branch:** `phase-08-simplifier`, from `main` at `78caed8`.
- **Repository grade:** advisory (`aek.yaml`).

## Entry gate and dependencies

- Phase 07 closed by the owner on 2026-11-17 (`docs/phase-07/REVIEW.md`); `main` at `78caed8`, CI passed on it.
- Backlog items B08-1 to B08-3 (`docs/phase-00/BACKLOG.md`), design correction DC-07, ADR-010 (the kit skill is the simplifier requirement; a host's bundled simplifier is optional), requirement FR-06.

## Owner decisions for Phases 08 to 12

Given on 2026-11-17, in answer to how to finish the remaining phases soon:

| Question | Answer |
|---|---|
| Review loop | "Cap at 3 rounds": two fresh reviewers per phase; every High or Medium finding is fixed; after round 3 each remaining finding is fixed or recorded as a known limit |
| Push and merge | "Yes, merge each phase": after its review, each phase is fast-forwarded to `main` and pushed without a further question. Anything outside the plan (a download, an account or settings change, a risk acceptance) still stops for the owner |
| Items only the owner can do | "Build what I can, defer the rest": each is recorded as deferred, with what the owner must do |

## Plan

No new risk is taken: the engine is the agent following the kit skill (the required path of ADR-010, which chose option B: the kit skill required, a host's bundled simplifier optional), so no new headless session, download or account is needed.

| ID | Deliverable | Exit evidence |
|---|---|---|
| B08-1 | The skill's steps end in the parity gate. A real run: on a throwaway Python fixture whose last commit adds a nested function and its tests, the agent follows the skill, and the parity gate records the agent host's version | Tests pass before and after, and the diff passes B08-2 |
| B08-2 | `scripts/verify.py --simplifier-parity TASK_BASE --target DIR --evidence FILE`: the uncommitted simplification may modify only files the task changed, no test file, and add, delete or rename nothing | An out-of-scope edit and a test edit both rejected |
| B08-3 | The same gate runs the Python profile on `HEAD` and on the simplification, and reverts the simplification when the scope or a gate fails | A behaviour-changing simplification fails the tests and is reverted |

## Evidence

| Item | Commit | Evidence | State |
|---|---|---|---|
| B08-1 | the Phase 08 commit | On a fixture built by `tests/test_simplifier_parity.py` (`build()`), the agent, this session on Claude Code 2.1.326, followed `skills/code-simplification`: it saved the task base, edited only `orders/domain.py`, flattened the nested conditionals and left the change uncommitted. The parity gate, rerun after review round 3, passed: 20 records, all `pass` (9 gates on `HEAD`, the scope, 9 gates on the simplification, the parity record naming the host version). Evidence in `simplifier-parity-run-1.json`, diff in `simplifier-run-1.diff`, beside this file | Done |
| B08-2 | the Phase 08 commit | `tests/test_simplifier_parity.py`: a test-file edit, an edit to `orders/adapters.py`, which the task did not change, and a staged rename each give a failing scope record naming the path, and are reverted; an added file is refused and left in place. Tracked changes outside a subfolder target block the gate and are kept; a task base that is `HEAD` or not a commit is `blocked` | Done |
| B08-3 | the Phase 08 commit | The same test: changing `>` to `>=` while flattening fails the pytest gate on the simplification (pass on `HEAD`, fail after), and the parity record says "reverted: gates no longer pass: pytest"; the files match `HEAD` afterwards and the change is saved as a blob the evidence names. The same change with an ignored `conftest.py` that turns failures into passes still fails. A planted `post-checkout` hook, a `diff.external` driver and clean and smudge filters never run, and the behaviour change still fails under the external diff. A repository with a submodule, a symlink in `HEAD`, a folder swapped for a symlink, or a file turned into a folder is `blocked`, and no file outside the repository changes. A failing `HEAD`, or no simplification at all, is `blocked` and nothing is reverted | Done |

## Deviations

- **The real run's agent is this session, not a separate headless one**, and the same session wrote the fixture and knew the simplification it wanted. ADR-010 makes the agent following the skill the engine; running it here needs no new risk acceptance. It shows the gate and the skill's steps working, not how well another session simplifies.
- **The simplification is judged uncommitted.** The skill now says to leave it uncommitted and run the gate; a committed simplification would be part of `HEAD` and pass the scope check trivially.
- **The profile's evidence now names `<target>`, `<kit>`, `<tools>` and `<tmp>`** in place of those folders, after the B08-1 evidence showed the scratchpad path, which contains the user's name. The Phase 07 deferred note "redaction only replaces the home path" is resolved by this.
- **Review round 1 changed the gate's design.** The first version judged the developer's own working tree across the whole repository: an ignored `conftest.py` could hide a failure, repository hooks ran during `git worktree add`, and a failed run restored unrelated work and deleted untracked files. Now the change is the tracked diff inside the target, judged in clean worktrees with hooks off, and a revert saved a stash first (replaced in round 2) and deletes nothing.
- **Review round 2 changed it again.** The clean worktrees still used porcelain `git diff`, `git apply`, `git stash` and checkout, so a `diff.external` or textconv driver could empty the patch and pass a behaviour change, and filter drivers ran code. The gate now reads `HEAD` from the object store, compares raw bytes, writes both trees itself, saves reverted files as blobs, and blocks on submodules. The plain Python profile's dirty check still uses `git status`, which can run a repository's filter drivers; `docs/08` says to run untrusted repositories through this gate or in CI.
- **Review round 3 found symlinks.** A symlink committed by the task and retargeted by the simplification made the gate overwrite a file outside the repository while recording `pass`, and a folder swapped for a symlink made the comparison and the revert read and write outside it; a file turned into a folder crashed a revert half done. The gate now checks every `HEAD` path part by part before reading or writing, and refuses to judge `HEAD` with symlinks or case-colliding paths. These round 3 fixes were tested but, under the owner's three-round cap, not reviewed again.
- **The separate simplifier pass was folded into the code reviewer's brief** to save time.
- **The gate is L2 locally**: the agent could skip it or edit after it. It becomes L3 only where CI re-runs it on an enforced-grade repository (Phase 10).

## Open items carried in

- B05-2's real Context7 query, and the two Phase 04 dev container and marketplace checks, wait for the final release gate.
