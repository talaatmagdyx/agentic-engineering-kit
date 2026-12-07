# 16 — Team runbook

For a team that has installed the kit (`docs/09`). What each person does, day to day, and what to do when something stops you. The kit is beta and advisory grade on most plans: where this page says CI "fails", that blocks a merge only where the host makes the check required.

## Words used here

| Word | Meaning |
|---|---|
| Task | One change, with a folder `docs/tasks/<ID>/` holding its `TASK.md` and `STATE.json` |
| Design gate | The hook that stops the agent editing outside the task folder until the design is approved |
| Gates | The checks `verify.py --profile python` runs: lint, format, types, secrets, dependency audit, static analysis, import contracts, tests |
| Ledger | A review's result, `FINDINGS-<level>-<round>.json` in the task folder |
| Risk class | `low`, `medium`, `high` or `critical`, declared in `TASK.md`; CI computes a floor from the paths changed |
| L1, L2, L3 | How strongly a rule holds: an instruction to the agent, a local check that can be bypassed, a rule the code host enforces |
| R1, R2, R3 | Review levels: a subagent in the same session, a separate headless reviewer, R2 plus a human on the pull request |
| Adoption grade | `enforced` or `advisory` in `aek.yaml`: whether the host enforces the rules or only reports |

## Who does what

Fill this in once, in the repository's `AGENTS.md`. One person may hold several roles; the author of a change never approves its merge.

| Role | Does | Typically |
|---|---|---|
| Engineer | Directs the agent, opens the task, answers its questions, approves the push | Everyone |
| Design approver | Reads `DESIGN.md` and records `design_approved` in `STATE.json` | Tech lead or a second engineer |
| Merge approver | Reviews and approves the pull request | Anyone but the author |
| Maintainer | Owns CI, policy and gate-definition files (`templates/consumer/CODEOWNERS`), upgrades the kit, declares the grade | One or two people |
| Security owner | Records a `risk_accepted` approval for a High or Critical task on an advisory repository | Named person |

Task IDs are ticket keys from your tracker, so two engineers cannot pick the same one.

## A kit checkout at the pinned revision

The gates, the review command and the Stop hook run from a kit checkout at exactly the revision in the repository's `aek.yaml`, called `<kit>` in `AGENTS.md`. Keep one per pinned revision beside your usual kit clone, and make a new one after each upgrade:

```bash
git -C <your kit clone> fetch && git -C <your kit clone> worktree add ~/aek-kit-<first 7 of the SHA> <aek_revision from aek.yaml>
uv sync --locked --project ~/aek-kit-<first 7 of the SHA>
uv run --locked --project ~/aek-kit-<first 7 of the SHA> python -I ~/aek-kit-<first 7 of the SHA>/scripts/verify.py --preflight
```

The preflight reports whether Gitleaks and OSV-Scanner are the pinned versions; it installs nothing. Tell the agent the path, and set `AEK_KIT` to it for the Stop hook. It is a path on your machine, so do not commit it into `AGENTS.md`. Inside the sandbox the agent runs `uv` with `UV_CACHE_DIR="${TMPDIR:-/tmp}/aek-uv"`; on macOS the dependency audit is `blocked` there, so run that gate outside the sandbox (CI always runs it). The agent stops before the gates (task-flow step 6) if `<kit>` is missing or at another revision; nothing checks that for it, so say the path when you start a task.

## A normal day

1. Create a branch named after the ticket: `PROJ-12-add-login`.
2. Ask the agent to start the task. It creates the task folder under `docs/tasks`, researches, and writes `DESIGN.md`. It cannot edit code yet.
3. The design approver reads the design and adds the approval to `STATE.json` in an editor (the format is in the `README.md` the install wrote in `docs/tasks`). Commit it.
4. The agent implements test-first, runs the gates, commits the implementation, simplifies through the parity gate, and runs the independent review. For a Medium or higher task the review is R2: `verify.py --review-r2 BASE HEAD --task <ID> --round <n> --target . --ledger docs/tasks/<ID>/FINDINGS-R2-<n>.json`.
5. The agent asks before pushing. Say yes, and it opens a draft pull request.
6. CI runs. A merge approver reviews and merges. If the base branch moved since CI last ran, update the branch first (GitHub's "Update branch"): CI then checks the change together with what others merged. Two pull requests that each passed against the old base can still fail together, and nothing checks the base after a merge (`docs/hardening/simulated-team-1.md`).

## What class is my change

| I am changing | Floor |
|---|---|
| Only text and images: Markdown, `.rst`, `.txt`, pictures under `docs/`, and a task's own JSON records | Low: no task needed |
| A script, a Makefile or a config file, even under `docs/` | Medium |
| Application code and tests | Medium |
| `pyproject.toml`, `uv.lock`, `conftest.py`, `ruff.toml`, `.importlinter`, `.gitignore`, stubs | High |
| `.github/`, `.claude/`, `AGENTS.md`, `CLAUDE.md`, `CODEOWNERS`, `aek.yaml` | High |

Adding a dependency is therefore a High task. On an advisory repository a High task needs a `risk_accepted` approval from the security owner and a human reviewer on the pull request. Keep such changes in their own small task.

## When something stops you

| What you see | What it means | What to do |
|---|---|---|
| `no active task: name the branch after its task folder` | The branch does not contain a task ID, or the task folder does not exist | Rename the branch, or open the task |
| `<ID> is not between design_approved and merged` | The design is not approved yet, or the task is finished | Get the approval recorded, or open a new task |
| `approval entries in STATE.json are written by a human` | The agent tried to approve its own design | A person edits the file |
| A gate prints `FAIL` | The tool found a problem; its output is printed under the line | Fix and run again |
| A gate prints `BLOCKED` | The gate could not run: a tool is missing or the wrong version, there is no `uv.lock`, or `.importlinter` has no contract | Run `verify.py --preflight`; add the missing file. Blocked is never a pass |
| `project sync` fails | The project's dependencies could not be installed | Check the network (the agent's sandbox allows only the hosts in `.claude/settings.json`; a maintainer may add `pypi.org` and `files.pythonhosted.org`) and that the project supports the kit's Python version |
| CI: `risk floor high ... the task declares medium` | The change touches a High path | Raise the class in `TASK.md`, or move that part to its own task |
| Gates: `import contracts` or `tests` blocked, "the project locks other versions of packages the kit's tools also use" | The project pins a package the kit's tools also install, at another version; the tests would run against the kit's | Pin the named packages to the kit's versions in a High task (`pyproject.toml`, `uv.lock`), or wait for a kit release that matches |
| CI: `has no recorded design approval` | Code changed before the approval was committed | The design approver records it |
| CI: `has no review ledger` or `requests changes` | No review, or the latest round did not approve | Run the review; fix every blocker and high finding; review again as the next round |
| CI: `stale: files other than this task's ledgers changed` | Code changed after the review | Run another review round |
| CI: `reviewed_sha ... is not HEAD or an ancestor of it` | The branch was rebased or squashed after the latest review | Review again as a new round. Earlier rounds are only checked for being valid ledgers, so they may stay. Prefer merging the base in |
| Round 3 still does not approve | Reviewer and author disagree | A person decides and writes the decision as `"escalation": "<who decided what, and why>"` in that round's ledger |
| The agent is sent back with `lint fails on uncommitted Python files` | The Stop hook found a lint or format problem in an uncommitted Python file, which may be the agent's or a person's work in progress | The agent fixes its own files and says so for anyone else's; it is asked once per stop, and only once the design is approved |
| The hook itself fails on every edit | `python3` is missing, or the plugin is broken | Install Python 3; a maintainer checks the plugin. Do not disable hooks |

## Maintainer tasks

- **Upgrade or roll back the kit, as a High task.** The install rewrites `aek.yaml`, `aek.copies.json` and `.claude/settings.json`, which are policy files, so CI fails an upgrade pull request with no task (`risk floor high … no task found`). Never merge past that; run the upgrade as a task:
  1. Create a branch and task named after the target commit, `KIT-<first 7 of the new SHA>`, with `- Risk: high`, and a short design: the two revisions, what changes in the kit between them (`git diff <old> <new> -- templates profiles`), the files in scope (`aek.yaml`, `aek.copies.json`, `.claude/settings.json`, the task folder, plus any copy the new templates change) and the rollback (`--install <old SHA>` in a task of its own).
  2. The design approver records `design_approved`, and the security owner `risk_accepted`, each signed with the person's name, not a role.
  3. Fetch the new commit, make a kit checkout at it ("A kit checkout at the pinned revision"), then `verify.py --install <new SHA> --target <repo>`. Never edit the SHA by hand. Run the gates and `--consumer-check` from that new checkout.
  4. Run the R2 review and open the pull request. CI checks it with the base branch's old revision and passes when the task is approved and reviewed. It still fails once when the upgrade moves a pinned scanner version or comes from before 0.2.0, or when the base's kit predates the rule that exempts a released kit's own hosts and the new template lists allowed hosts the base does not (`docs/09`); then a second maintainer reviews it and records the approval on the pull request.
  Afterwards each engineer updates their kit checkout, runs `claude plugin marketplace update aek` so a cached older plugin is not kept, and restarts Claude Code.
- **Existing `.claude/settings.json`:** the kit owns that file. Move your own rules to `.claude/settings.local.json` before installing.
- **Private kit:** add a repository secret `AEK_KIT_TOKEN` holding a read-only token for the kit repository.
- **Uninstall:** `verify.py --uninstall --target <repo>`. It removes the kit's copies and its lines in `aek.yaml`; `AGENTS.md`, `CLAUDE.md`, `docs/tasks/` and a settings file you changed stay.
- **Code owners:** copy `templates/consumer/CODEOWNERS` to the repository root and name real teams.
- **MCP servers:** the kit's settings never approve a project's `.mcp.json` servers on their own. A company enforces an allowlist in managed settings, which no project or user file can override: `templates/managed-settings.json` is a starting point, with `allowManagedMcpServersOnly` and one `allowedMcpServers` entry per approved server, matched by `serverUrl` (`*` wildcards) or `serverCommand` (the exact argument array); a `serverName` entry matches the name only and is not a security control. Its one entry, Context7's hosted URL, is taken from Context7's own pages, not the Claude Code docs: check it against the server your team connects to. The file also locks bypass mode off. It goes at `/Library/Application Support/ClaudeCode/managed-settings.json` on macOS or `/etc/claude-code/managed-settings.json` on Linux (a `managed-settings.d/` folder beside it is merged after it), installed by an administrator or device management, or is delivered as server-managed settings from the claude.ai admin console. To check it: start a session in a scratch folder whose `.mcp.json` names an unlisted server, and confirm the server is not loaded and `--dangerously-skip-permissions` is refused. The key names follow the Claude Code managed-settings and MCP pages (checked 2026-11-23); the file has not yet been deployed and tested (release gate G2).
- **Dev container:** build it with `docker buildx build --builder <one that runs linux/amd64> --load --platform=linux/amd64 -t aek-agent templates/devcontainer`, and check a build with `probes/devcontainer_probe.sh <empty folder>`. After opening it in VS Code, run `probes/vscode_attach_check.sh`: it should show no SSH socket and no password. Also set the VS Code user settings `dev.containers.copyGitConfig: false`, `dev.containers.gitCredentialHelperConfigLocation: "none"` and `dev.containers.dockerCredentialHelper: false` (`docs/hardening/devcontainer-verification.md`). Opened through VS Code it may receive your SSH agent and git credentials; turn that forwarding off and run the probe's checks inside before trusting it.
- **Private kit, more:** the `AEK_KIT_TOKEN` secret can be printed by anyone who can push a branch to the repository and edit the workflow there, so it must read the kit repository and nothing else. Pull requests from forks get no secret and fail the kit checkout.
- **Rules for one part of the code:** keep `AGENTS.md` short and global. Put rules that apply to one folder in `.claude/rules/<name>.md` with a `paths:` list in its frontmatter, or in a `CLAUDE.md` inside that folder; Claude Code loads them when it works on matching files. A maintainer writes them, since the agent may not edit `.claude/`.
- **Fast feedback:** once the active task's design is approved, the kit's Stop hook runs `ruff check` and `ruff format --check` on the repository's uncommitted Python files under the project, once per stop. Those files may include your own work in progress. Set `AEK_KIT` to your kit checkout: the hook uses only the pinned ruff there or in the plugin's own environment, never one from `PATH`, and does nothing without one. It is feedback, not a gate.
- **Numbers:** `verify.py --task-metrics --target <repo>` prints one record per task (`docs/17-adoption-levels-and-pilot.md`).

## What a task costs

- The independent review is the one session the kit starts, and the one it measures: each ledger's `usage` holds its model, cost and tokens, and `verify.py --task-metrics --target .` totals them per task (ADR-018). On a subscription the dollar figure is what the same tokens would cost through the API, not a charge.
- A Medium task is reviewed on `claude-sonnet-5-5`; a High or Critical one, a Low one sent to R2, or one whose class cannot be read, on `claude-opus-5-5` (`profiles/review.toml`).
- Your own session is not in those numbers. In Claude Code, `/cost` shows the session's cost and `/usage` your plan's limits; an administrator sees the organisation's usage page.
- To spend less: one task per session (`/clear` between tasks), the light lane for small code changes, and no request to read every document: the agent loads what it needs.

## Limits to know

- The design gate is local and best effort (L2): a shell write, a local settings file, or an MCP tool the hook does not recognise gets past it. The human approval on the pull request is the control.
- CI checks that a design approval and an approving review are recorded, not that they are genuine: anyone who can commit can write them.
- Only a Python profile exists. A repository with no Python files has its code gates blocked.
- Open items are in `docs/RELEASE-GATE.md`.
