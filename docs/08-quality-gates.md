# 08 — Quality gates, evidence and code review

## Gate levels

| Gate | Local | CI (required) | Reviewer |
|---|---|---|---|
| Source/skill schema valid | Yes | Yes | No |
| Formatting/lint | Yes | Yes | No |
| Static typing and architecture boundaries | Yes | Yes | Architecture |
| Unit and contract tests | Yes | Yes | Code |
| Integration tests | Where needed | Yes for relevant changes | QA |
| Property, concurrency, fault tests | Risk based | Required for high-risk paths | Reliability |
| Secrets/security scanning | Yes | Yes | Security |
| Dependency audit / license check | Yes | Yes | Security |
| Code Simplifier & re-tests | Yes | Not checked: the parity gate runs locally only (L1 in CI) | Code |
| Design approval and independent review | Yes | For a change above the documentation floor: the task's `STATE.json` is valid and records `design_approved`, and its latest ledger approves or carries a human escalation, is schema-valid and bound to the reviewed SHA. An R1 ledger is refused for a Medium or higher task; R3's human half is the pull-request approval | Fresh reviewer |
| Performance regression | Hot paths | Risk based | Performance |
| Human approval | No substitute | Protected rule | Human |

## Required evidence format

Each gate run records: `schema_version`, `task_id`, `repo`, `commit_sha`, `runner`, `environment`, `adoption_grade`, `profile`, `tool`, `command`, `exit_code`, `started_at`, `completed_at`, `artifact_sha256`, `status`, `notes`. `status` is one of `pass`, `fail`, `skipped_approved`, `not_run`, `blocked`. Never represent `not_run` as `pass`. `nothing_to_audit` was added in 0.2.0. A new status value does not change `schema_version`; removing or renaming one would.

## Evidence trust

Local `EVIDENCE.json` and `FINDINGS.json` are written inside the agent's own write scope, so they are claims, not proof.

- CI re-runs every deterministic gate from a clean checkout of the head SHA and is the only source of `pass` for a protected check.
- The proof that a human reviewed a change is an approval on the pull request by someone other than its author. AI review improves quality; it is never that proof. The approval counts only for the commit it was given on, so approvals must be dismissed when new commits are pushed. It is forgeable if the agent can reach a credential whose approval counts.
- CI computes a minimum risk class from the changed paths, using a code-owned mapping (`profiles/risk-floor.toml`, through `verify.py --risk-floor BASE HEAD --task ID`). An agent may raise the class; the floor stops it going lower where CI is a required check on an enforced-grade repository.
- A findings ledger (`schemas/findings.schema.json`) records `reviewed_sha`. CI accepts it only if the pull request's own later commits touch nothing but that task's `FINDINGS*.json`, `EVIDENCE*.json` or `STATE.json`: what others merged into the base meanwhile does not count, and a merge's hand edits do (`git log --remerge-diff`). `verify.py --ci` reads only the ledgers of the pull request's own task, which is the task folder its branch is named after (`T-12-add-login` for `T-12`) or, with no such branch, the one `CURRENT` names; a ledger of any other task is not read. Only the latest round must still describe the code as it is; an earlier round must be a valid ledger of a commit on the branch. The design approval counts only while the task is between `design_approved` and `merged`, as in the design gate, so a branch named after a finished task fails, and the branch may not rewrite the history the base holds for that task. Each round must be a whole number; only the latest is checked for freshness, and earlier rounds only for being valid ledgers. The kit's own repository check "review ledgers" still judges every `FINDINGS*.json` against HEAD, and `verify.py --check-ledger FILE [--base-ref REF]` judges one. From round 3, a ledger that does not approve needs a recorded human `escalation`, and an approval with an open blocker or high finding is rejected. These checks show a ledger is fresh and consistent, not that a review happened: anyone who can commit can write one, so the human approval stays the proof.
- A measured claim the pull request adds (a number and a comparison, such as "2x faster" or "40% less memory", in a commit message or an added line) fails `verify.py --ci` unless the task's `CLAIMS.json` names the command, the result and the commit it was measured at (`docs/hardening/claim-gate.md`). Like the ledger, the record is the author's word: the gate makes a claim name its measurement, and the reviewer judges it.
- Signed provenance is post-MVP.

## Finding format

`finding_id`, `source_review`, `revision`, `severity` (`blocker|high|medium|low`), `category`, `file`, `line`, `assertion`, `reproduction`, `confidence`, `disposition`, `fix_sha`, `reviewer_evidence`, `risk_acceptance`.

## Code Simplifier gate

Only after original implementation tests pass. Limit edits to changed code, ban semantic changes, require explicit scope and output diff, rerun tests after simplification. If it changes public behavior, SQL, concurrency, security controls or hot paths, treat as a new implementation revision and review it accordingly.

The kit's `code-simplification` skill is the requirement on every agent host; a host's bundled simplifier may be used as an accelerator. The control is the parity gate, `scripts/verify.py --simplifier-parity <task base> --target <dir> --evidence <file>`, run on the uncommitted simplification:

- **What is judged:** how the files inside the target differ, byte for byte, from `HEAD`, whether staged or not. The gate is `blocked`, and changes nothing, when the task base is not a commit before `HEAD`, when a tracked file outside the target differs from `HEAD`, when the repository has submodules, when `HEAD` has a symlink or two paths that differ only in letter case, when any part of a path in the working tree is a symlink or a file stands where a folder should be (or the reverse), or when there is no change.
- **Scope:** the change may modify only files the task changed (task base to `HEAD`), never a test file, and may not add, delete or change the type or mode of a file. An untracked file in the target is refused too.
- **Parity:** the Python profile runs on `HEAD`'s files and on `HEAD`'s files with the changed files laid over them, each written from git's object store into a fresh folder, so ignored or untracked files in the developer's tree play no part. Both must pass every gate.
- **Revert:** if the scope or a gate fails and `HEAD` passed, each changed file is saved as a git blob (named in the evidence), then `HEAD`'s bytes are written back and its index entry reset. Nothing is deleted: an added file is left and named. If `HEAD` itself does not pass, nothing is judged (`blocked`).
- **Git:** the gate uses only plumbing that reads and writes git objects (`ls-tree`, `cat-file`, `hash-object --no-filters`, `update-index`), with hooks and fsmonitor off. No checkout, diff, patch, stash, filter or diff driver is used, so the repository's own configuration plays no part.
- **Evidence:** both runs' records, a scope record and a parity record naming the agent host's version. Write the evidence file outside the target.
- **Known limits:** files are compared as raw bytes, so a repository using `core.autocrlf`, Git LFS or smudge filters shows every such file as changed (`blocked` or a failing scope, never a wrong `pass`). Staged content that differs from both `HEAD` and the working tree is not judged and is discarded by a revert's index reset. Every `HEAD` file is read into memory and the repository is written out twice.

The gate is L2 locally: the agent could skip it or edit the files after it. It is L3 only where CI re-runs it on an enforced-grade repository (Phase 10).

## Independent review protocol

Fresh context receives design/requirements + immutable diff + tests, not implementation agent's internal commentary. Run parallel specialized read-only reviewers for correctness, security, reliability and architecture **when risk warrants**; aggregate duplicate findings. Every actionable finding must have reproducible rationale and precise location. No agent may mark its own unresolved blocker as waived. That rule is L1; the human approval is the control. After three unsuccessful rounds, escalate to human.

The reviewers are the kit's own tool-restricted roles (`docs/04`) on every code host. The kit owns the findings format; no upstream reviewer emits it. Security review is a separate role. A host's bundled reviewer or a vendor review service may add findings, but neither is the gate.

### Review levels

| Level | Mechanism | Risk class |
|---|---|---|
| R1 | Same-session subagent, tool-restricted. The brief follows a fixed template but the model writes it (L1) | Low |
| R2 | Separate headless process. A script renders the brief from on-disk artifacts and SHAs and writes the ledger from validated structured output | Medium |
| R3 | R2 plus a human reviewer on the pull request | High, Critical |

- The reviewer always receives explicit base and head SHAs. An isolated worktree starts from the default branch, not from the change.
- R2 is `scripts/verify.py --review-r2 BASE HEAD --target DIR --ledger FILE`. The brief comes from `--review-brief`: the task's `TASK.md` and `DESIGN.md`, the two SHAs, the changed paths and the diff, rendered through plumbing with no diff driver, and no commit message. The reviewer is `claude -p --safe-mode --restricted --strict-mcp-config --tools Read,Grep,Glob --permission-mode dontAsk --no-session-persistence --output-format json --json-schema <reviewer output>`: `--safe-mode` disables `CLAUDE.md`, skills, installed plugins, hooks and MCP servers; `--restricted` ignores user, project and local settings files, including their `env` blocks. It runs in a copy of the reviewed commit written from git's object store, where a symlink is a plain file holding its target, with only an allowlisted set of environment variables. The script, not the model, writes the ledger and its SHAs, and reports any permission denial. `--bare` is not used: it never reads the subscription login. In a hostile-repository fixture (B09-4), a control run without the flags fired project-level `SessionStart`, `UserPromptSubmit` and `PreToolUse` hooks, an `env` block and an `.mcp.json` server; under R2 none of the five fired, and an instruction in the diff and in `CLAUDE.md` was not followed. Local-settings hooks, an uninstalled plugin and a status line did not fire even in the control, so nothing is shown about them (`docs/phase-09/PHASE.md`). User-level hooks and plugins are not yet tested, because an isolated `CLAUDE_CONFIG_DIR` logs the session out; that needs a token from `claude setup-token` (deferred to the release gate).
- CI's risk-class floor selects the minimum level.
- The brief also lists every changed path outside the design's `## Files in scope` section, and tells the reviewer each is a finding unless the design explains it. A design with no such section is itself reported. A task opened on the same branch has its `TASK.md` and `DESIGN.md` shown from the head commit and labelled as part of the change.
- R3 on the kit's own repository still takes the interim form in `docs/07` (security exception process): a fresh-context reviewer with reading tools only, then the owner's approval. Medium-risk work also keeps using that interim R3 until R2's isolation from user-level hooks and plugins is shown (B09-4), as the backlog requires.
- No level is proof that a human reviewed the change. That is the human approval described under Evidence trust. With a single owner it is human review, not a second pair of eyes.

## Python profile

`scripts/verify.py --profile python --target DIR --evidence FILE` runs these gates in order on the target folder and writes one evidence record per gate, valid against `schemas/evidence.schema.json`:

| Gate | Command | Fails when |
|---|---|---|
| Locked sync | `uv sync --locked` in the tools project | The lock is stale or cannot be installed |
| Lint | `ruff check --no-force-exclude <files>` | A rule is broken |
| Format | `ruff format --check --no-force-exclude <files>` | A file is not formatted |
| Types | `basedpyright --outputjson --pythonpath <locked python> --baselinefile <kit-owned empty baseline> <files>` | A type error (Pyright's standard mode) |
| Secrets | `gitleaks stdin --redact`, fed every file in scope | A secret-shaped string is found, or Gitleaks errors |
| Dependency audit | `osv-scanner scan source --lockfile <lock>` | A package in the target's `uv.lock`, or the nearest one above it in its repository, has a published advisory |
| Static analysis | `semgrep scan --config <kit rules> --metrics=off --disable-version-check --error --max-target-bytes=0 --json <files>` | A local rule matches |
| Import contracts | `lint-imports` | A contract in `.importlinter` is broken |
| Tests | `pytest -q --rootdir <target> -o pythonpath=<target>` | A test fails |

- **The project's dependencies.** When the target's project declares third-party dependencies, a `project sync` step runs after the secrets, dependency-audit and static-analysis gates, and the type check moves to just after it: `uv sync --locked --no-install-project --no-build` installs exactly what the project's own `uv.lock` pins, from wheels only, into a throwaway environment outside the project, built on the tools' interpreter. No build backend runs, so a dependency that ships only as a source distribution, or comes from a path, git or URL source that needs building, fails the step; so may a workspace member. The type check, the import contracts and the tests are started through the tools' interpreter with the project's packages added after the tools' own (`-E -P`, so no environment variable reorders them). For the tests and import contracts this means a package both environments hold, pydantic or httpx for example, is imported at the **tools'** version, not the project's: the run prints a `NOTE` line naming them, and a result may differ from one at the project's own versions. The type checker reads the project's packages for types only, through a helper interpreter that imports nothing from them. Dependencies that install a top-level module named like a startup or standard-library module block the three gates. A project with no dependency has no such step and keeps the usual order. If the step fails, those three gates are `blocked`. The project must support the tools' Python version.
- **Failures are shown.** A gate that does not pass prints its note and the end of the tool's output under its line, with local paths replaced as in the evidence.
- **Tools.** Ruff, basedpyright, pytest, import-linter and Semgrep are pinned in the tools project's `uv.lock` (the kit's by default; a consumer passes `--tools-project`) and run from its environment, which goes first on `PATH`: Semgrep's launcher otherwise runs whichever `pysemgrep` it finds. Gitleaks and OSV-Scanner are release binaries found on `PATH`, pinned by SHA-256 in CI and in `third-party.lock.toml`.
- **Missing tool.** A gate whose tool is absent is recorded as `blocked` and the run fails. So is a Gitleaks or OSV-Scanner that is not the version pinned in `profiles/python/tools.toml`: its version command is run once and a whole `x.y.z` is compared (ADR-015). `verify.py --preflight` lists what is found; it installs nothing. If the locked sync fails, every gate that needs that environment is `blocked`.
- **Files in scope.** `<files>` is every Python source and stub (`.py`, `.pyi`) git tracks or would track in the target (every one, outside git), each named explicitly as `./name` so no name is read as an option; Semgrep gets the sources only. Naming them means the tools' default excludes (`build/`, `node_modules/`, hidden folders, large files) cannot leave code unchecked. A stub beside an in-scope module of the same name blocks the types gate, because the type checker reads the stub instead of the code. basedpyright is given an empty baseline the target cannot write, so a `.basedpyright/baseline.json` in the target hides nothing, and the locked interpreter, so it never runs a `.venv/bin/python` found in the target. basedpyright and Semgrep report how many files they checked; fewer than are in scope makes the gate `blocked`. basedpyright still skips `node_modules` and hidden folders, so code there blocks the types gate. Gitleaks is fed every regular file git tracks or would track (every file outside git, but `.venv` and `.git`) on stdin, run from a folder outside the target: `gitleaks dir` would skip the paths on its default allowlist (`venv/lib/`, `site-packages/`, `vendor/`, `node_modules/` and others) and read the target's own `.gitleaks.toml`, which this way is not read. Nothing is skipped as binary, since a NUL byte would otherwise hide a secret in a text file. The stream starts with a fixed text line, because Gitleaks reads a stream that starts with an archive's magic bytes as that archive and scans nothing, and the gate is `blocked` if Gitleaks reports scanning fewer bytes than it was given; files are joined with newlines, which can make two files' contents match a rule together, failing closed.
- **Nothing to check.** A target with no Python files has its code gates `blocked`, an `.importlinter` with no contracts has the import-contracts gate `blocked`, and a target with no `uv.lock` at or above it, inside its repository, has its audit `blocked`; neither is a pass. One case has its own status, `nothing_to_audit`, which lets the run succeed without being a `pass`: the `pyproject.toml` beside the lock declares no dependency, optional dependency or dependency group, and the lock names only the project itself. An empty or unreadable lock, or any other package, is not that case. import-linter output that does not state how many contracts were kept or broken is `blocked` too. The lockfile audited is named in the record's command.
- **Uncommitted changes.** A record's `commit_sha` is the repository's `HEAD`; when the target has uncommitted changes the record says so in `notes`, and the result is not evidence for that commit.
- **Network.** OSV-Scanner sends the lock's package names and versions to osv.dev (owner decision, Phase 07). Semgrep runs with metrics and its version check off. Nothing else needs the network.
- **Import root.** The target's packages are imported from the target, or from its `src/` folder when `src/` is a real folder holding a package and the target has no package of its own at the top level other than `tests`. With packages in both places the target stays the root, so no flat project changes, and the two loading gates' records say so. In a `src` layout import-linter runs from `src/` with the target's `.importlinter` (or `pyproject.toml`) named; nothing is put in `PYTHONPATH`. The shadowing block below covers both folders, and also `sitecustomize` and `usercustomize`, which Python imports at start (ADR-015).
- **The last two gates load the target's code.** import-linter and pytest put the target on the import path, so its modules can run inside the tool, with the whole environment of the user who starts the run, credentials included. They run after every other gate, so that code cannot tamper with a tool that has yet to run. Both are `blocked` when a top-level name in the target shadows a standard-library or installed module, in any form Python imports (a `.py` file, bytecode with no source, an extension module or a package), such as a `pytest.py` or `typing_extensions.pyc`, which would otherwise replace it. Nothing else contains that code, and code that is imported can end the process with a success exit: **a `pass` from these two gates means nothing on code you do not trust.** Run the profile only on code you would run anyway, or inside the dev container (`docs/09`). CI passes no secrets to the step (L3 on an enforced-grade repository; `docs/07`).
- **The target's own configuration can weaken a gate.** Besides the three files below, a `.gitleaks.toml` or `.gitleaksignore` can allowlist a secret, an `osv-scanner.toml` beside the target's `uv.lock` can ignore an advisory, a `.semgrepignore` can skip files, a `.gitignore` takes files out of scope, a stub (`.pyi`) or a `typings/` folder changes what the type checker believes about a module, and `conftest.py` or pytest settings in `pytest.ini`, `.pytest.ini`, `pytest.toml`, `.pytest.toml`, `pyproject.toml`, `setup.cfg` or `tox.ini` can deselect tests. All are gate definitions, which need the owner review of `docs/09`; on an advisory repository nothing enforces that review. Inline comments switch a check off for one line or file (`# noqa`, `# type: ignore`, `# pyright: ignore`, `# pyright: basic`, `# fmt: skip`, `# fmt: off`, `# nosemgrep`, `gitleaks:allow`); they sit in ordinary source files, so a reviewer must read each as weakening a gate.
- **Gate definitions.** The target carries its own `ruff.toml`, `pyrightconfig.json` and `.importlinter`. The Semgrep rules are the kit's own, in `profiles/python/semgrep`; Semgrep's registry rules may not be redistributed, so the kit ships none, and `--config auto` is never used.
- **basedpyright** replaces Pyright (owner decision, Phase 07): the official Pyright is npm-only, and its PyPI wrapper fetches it from the network on first run, outside the lock. pip-audit does not read `uv.lock`; OSV-Scanner does. `gitleaks detect` is deprecated in favour of `gitleaks dir` and `gitleaks git`.

The reference target is `examples/python-service`. Measured runtimes are in the Phase 07 record.

## CI / policy separation

AEK scripts may report evidence but cannot be sole authority for protected checks. Repository owner controls pipeline configuration, secret sources, protected branches and merge permissions. Never use an agent-editable `skip_checks=true` variable to bypass release gates.

Gate definitions that belong to the kit are consumed from the pinned kit revision, not from the pull request under test. Changes to CI configuration, policy files and gate definitions need the owner review described in `docs/09`. Which of these the host can actually block is the repository's adoption grade.
