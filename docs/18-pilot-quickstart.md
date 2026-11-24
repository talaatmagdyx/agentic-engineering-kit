# 18 — Pilot quickstart (one page for engineers)

For an engineer in the two-week pilot (`docs/17`). The full detail is in `docs/16`; this page is what you need on day one. The kit's maintainer has already installed it in your repository.

## Once, on your machine

1. Clone the kit, then make a checkout at the revision your repository pins (`aek_revision` in `aek.yaml`), and check the scanners:

   ```bash
   git -C <kit clone> fetch && git -C <kit clone> worktree add ~/aek-kit-<first 7 of the SHA> <aek_revision>
   uv sync --locked --project ~/aek-kit-<first 7 of the SHA>
   uv run --locked --project ~/aek-kit-<first 7 of the SHA> python -I ~/aek-kit-<first 7 of the SHA>/scripts/verify.py --preflight
   ```

   That path is your `<kit>`. Set `AEK_KIT` to it in your shell profile (the Stop hook uses it).
2. Install the plugin. Your GitHub account needs read access to the kit's repository. From your repository's folder, with the same `<aek_revision>`:

   ```bash
   claude plugin marketplace add "talaatmagdyx/agentic-engineering-kit#<aek_revision>" --scope local
   claude plugin install aek@aek --scope project
   git restore .claude/settings.json
   ```

   The repository's `.claude/settings.json` already names the marketplace, but the CLI does not register a marketplace from project settings alone, so the first command is needed once per clone. The install rewrites `.claude/settings.json` with its keys reordered; `git restore` puts the committed file back and the plugin stays installed. Committing the rewrite would make your first task a policy change. The first command writes `.claude/settings.local.json`, which is yours and is never committed. Restart Claude Code. After a kit upgrade, run `claude plugin marketplace update aek` instead. If you work in VS Code, add the three settings in `docs/16`.
3. Run the gates once on the repository as it is, before any task: `uv run --locked --project <kit> python -I <kit>/scripts/verify.py --profile python --target . --evidence /tmp/first.json`. In a Go repository (its `aek.yaml` says `profile: go`) use `--profile go`, with `go` on your `PATH`; first download its modules yourself, in your own terminal, after reading `git diff <base> -- go.mod go.sum`: `GOENV=off GOWORK=off GOTOOLCHAIN=local GOFLAGS= go mod download` (the agent cannot download from the Go proxy, `docs/07`). Tell the maintainer about anything `blocked`.

## Every task

| Step | Who | What |
|---|---|---|
| 1 | You | Branch named after the ticket: `PROJ-12-add-login` |
| 2 | Agent | Ask it to start the task. It writes the task and its design in a `PROJ-12` folder under `docs/tasks` and stops. It cannot edit code yet |
| 3 | The other engineer | Reads `DESIGN.md`, checks the `- Risk:` line (code is **medium** at least), adds the `design_approved` entry to `STATE.json` in an editor, signed with their name. High risk also needs the security owner's `risk_accepted` |
| 4 | Agent | Implements test-first, runs the gates, commits, simplifies, runs the R2 review. Tell it your `<kit>` path |
| 5 | You | Say yes to the push; the agent opens the pull request |
| 6 | The other engineer | Updates the branch if the base moved, reads the diff and the review ledger, merges |

## A small change

A small change can take a lighter review. It may alter at most 25 lines in at most 3 files; documentation and up to 200 added test lines are not counted, removed test lines are; and it may touch no policy or gate file. For such a change, add `- Lane: light` under `- Risk:` in `TASK.md`. Everything in the table above still happens, but the review blocks the merge only on a blocker or high finding: lower ones are printed by CI and kept in the ledger, so the task does not go round the review again for them. A third round without approval still needs a person's decision.

## Messages you will see

| Message | Means | Do |
|---|---|---|
| `no active task: name the branch after its task folder` | The branch has no task ID | Rename the branch or open the task |
| `risk floor medium … the task declares low` (CI) | Code is medium at least | Raise `- Risk:` in `TASK.md`; a new approval is not needed for raising it |
| `dependency audit … blocked … run the dependency audit outside the sandbox` (macOS) | Go tools cannot verify TLS in the sandbox | Run the gate command yourself in a normal terminal; CI always runs it |
| `NOTE … packages came from the tools' environment, not the project's lock` | Information: those packages were imported from the kit's tools. A run-time package at another version would have blocked the gate instead (next row) | Nothing |
| `import contracts`/`tests` blocked, `run-time packages would be imported from the kit's tools instead` | The project pins a package the kit also has, at another version | Pin it to the kit's version in a High task, or tell the maintainer |
| `stale: files other than this task's ledgers changed` (CI) | Code changed after the review | The agent runs another review round; after a review, only the task's ledgers, evidence and `STATE.json` may change |
| `the light lane allows … changed lines` or `… is for changes with a risk floor of medium or lower` (CI) | The change is too big, or touches a policy file, for the light lane | Remove the line from `TASK.md`; the task then follows the normal review rule |
| `NOTE … light lane, medium finding` (CI) | A light task's review left a finding that does not block | Read it; fix it now or open a task for it |
| `has no review ledger` / `requests changes` (CI) | No review, or the latest round asks for changes | The agent fixes and reviews again; after round 3 a person decides |
| `allowed domains not on main` (CI) | The pull request widens the agent's network | A person approves the hosts on the pull request; it fails this once |

## Cost and time to expect

From the simulated team (`docs/hardening/simulated-team-1.md`): a medium task cost about $3–4 in agent sessions plus the review runs, a High task with new dependencies about $6–8, and each needed a few minutes of a second engineer's time for the design approval and the merge. Two engineers doing two or three tasks a day: roughly $150–400 over the two weeks. The maintainer tracks it against the budget agreed before day one.

## Write down

Every time the kit stopped you, whether it was right to, and how many minutes it cost. That note, with `verify.py --task-metrics --target .`, is the pilot's result (`docs/17`, "Numbers to collect").
