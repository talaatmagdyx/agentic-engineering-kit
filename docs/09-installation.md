# 09 — Installing, configuring and adopting AEK

## Before install

Confirm local Claude Code / selected agent version, approved platform (GitHub or Bitbucket), Git, supported runtime, permission model, chosen language profile and CI provider. Verify official installation instructions at use time; plugin commands and hook schemas can change. Evaluate all external code and licenses. The Claude adapter requires Claude Code 2.1.324 or later. Its local sandbox exists on macOS, Linux and WSL2 only (`docs/07`).

## Host capability and adoption grade

What a code host can enforce depends on its plan. Check this before adopting.

| Capability | GitHub Team | GitHub Enterprise Cloud | Bitbucket Cloud Standard | Bitbucket Cloud Premium |
|---|---|---|---|---|
| Block merge on a failed required check | Yes | Yes | No, warning only | Yes |
| Bind the check to a specific source | Yes | Yes | No | Via a required custom merge check |
| Author's own approval excluded | Yes | Yes | Yes | Yes |
| Protect CI configuration from edits inside the pull request | Code-owner review; push rules | Also organisation-level required workflows | No | Workspace dynamic pipelines |

Personal GitHub accounts:

- **GitHub Free, private repository:** no protected branches, rulesets or code owners. Advisory grade.
- **GitHub Pro, private repository:** all three are available. The single owner keeps full control and can switch protection off; bypass lists exist only for organisation repositories.
- A collaborator on a personal private repository gets write access only, which suits a non-admin agent identity. On a repository without branch protection that same write access lets the identity push to the default branch and merge its own pull request, and nothing on the host stops it.

Limits on the CI channel described under Adoption model:

- A private repository on a personal account can share reusable workflows only with the same owner's other private repositories.
- Bitbucket pipeline sharing is a Premium feature, works only inside one workspace, and pins to a branch or tag, not to a commit SHA.
- The organisation-level required-workflows rule is documented for GitHub Enterprise only.

Every repository declares one **adoption grade** in `aek.yaml`. The grade is a human attestation, not a measurement. The agent is instructed never to write it (L1); on an enforced-grade repository `aek.yaml` is code-owned (L3). CI reads the grade and the kit revision from the base branch, never from the pull request, and where the host exposes its settings `verify` compares them with the declaration (`verify.py --grade-check --base-ref REF`; on GitHub it reads the default branch's rulesets). `templates/ci/github-verify.yml` is the GitHub workflow that does this and runs every kit gate from a checkout of the pinned kit revision. The credential condition is per workstation, so each developer attests it for their own environment.

- **Enforced:** the host blocks merges, dismisses approvals when new commits are pushed, protects all three path groups below, counts only approvals from code owners (GitHub, with a human-owned `CODEOWNERS` entry for `*`) or default reviewers (Bitbucket), and no credential the agent can reach has admin or bypass rights, or an approval that counts. The agent identity is neither a code owner nor a default reviewer.
- **Advisory:** anything less. Advisory forces beta status and is recorded in evidence. It bars High and Critical tasks unless the owner records a `risk_accepted` approval for the task (`docs/07`, security exception process) and the task gets R3 review. Nothing on an advisory host enforces these consequences; they are L1 (`docs/07`).
- `verify` fails when the grade is undeclared. That failure blocks a merge only where CI is a required check.

A repository's grade is that of its weakest path group:

- **CI configuration:** `.github/**`, `bitbucket-pipelines.yml`.
- **Policy:** `.claude/**`, `.mcp.json`, `AGENTS.md`, `CLAUDE.md`, `CODEOWNERS`, `aek.yaml`.
- **Gate definitions:** tool configuration files, rule and ignore files, the lock manifest. For the Python profile these are, in any folder, `ruff.toml`, `.ruff.toml`, `pyrightconfig.json`, `.importlinter`, `pyproject.toml`, `uv.lock`, `.gitleaks.toml`, `.gitleaksignore`, `osv-scanner.toml`, `.semgrepignore`, `.gitignore`, any `.pyi` stub and the `typings/` folder, the `.basedpyright/` folder (the profile passes its own empty baseline instead), any Semgrep rule file, `conftest.py`, `pytest.ini`, `.pytest.ini`, `pytest.toml`, `.pytest.toml`, `setup.cfg` and `tox.ini`; the kit's own rules in `profiles/python/semgrep` come from the pinned kit revision. For the Go profile they are, in any folder, `go.mod`, `go.sum`, `go.work`, `go.work.sum`, everything under `vendor/`, and `.golangci.yml`, `.golangci.yaml`, `.golangci.toml` and `.golangci.json`, as well as the shared ones above (`.gitleaks.toml`, `.gitleaksignore`, `osv-scanner.toml`, `.gitignore`).

On GitHub all three are protected by required human code-owner review. On Bitbucket Premium, workspace dynamic pipelines cover the pipeline definition and a required custom merge check covers the other two. Phase 10 proves each mechanism before a repository is declared enforced.

## Adoption model

The consumer records **one kit revision**, a full commit SHA, in `aek.yaml`. Two channels deliver that same revision.

1. **CI channel, authoritative and agent-neutral:** the pipeline fetches the kit's gate definitions at the pinned SHA. The mechanism for each host is proven in Phase 10.
2. **Claude channel:** the kit plugin, delivered through the kit marketplace registered in the consumer's committed `.claude/settings.json` with its `ref` set to the same revision. Plugin skills are namespaced, so they cannot collide with other commands.

Other agents read the same `skills/` directories at the pinned revision.

**Copied files.** The consumer's CI stub and settings file are copied from templates, so they sit outside both channels. Each copy carries the kit revision and a hash of its template. Templates are copied only where the target is absent; there is no merge tool.

**Upgrade and rollback.** Run the install command below with the new SHA; never edit the SHA by hand, since a hand edit leaves the copies' stamps behind and fails the check. It sets the SHA in `aek.yaml` and in the marketplace entry. A copied file that still matches its recorded template hash is replaced with the template at the new revision; one the consumer has changed is reported and left for a human. `verify` fails when the two channels differ or a copied file has drifted. The changed files are policy files, so an upgrade or rollback is a High task with its own design approval, risk acceptance and review (`docs/16`, "Maintainer tasks"); without one, CI fails it at the risk floor.

Because CI reads the revision from the base branch, an upgrade pull request is checked against the old revision's gate definitions, and the new revision takes effect after merge. The channel and drift checks compare the pull request's own `aek.yaml`, marketplace entry and copied files with each other, as data, so a consistent upgrade passes them. A first-adoption pull request has no `aek.yaml` on its base branch, so no kit gate runs on it; it needs human review like any policy change.

A git submodule remains a fallback for offline pilots. An `aek` command line beyond one `verify` entry point is deferred until two consumers need it.

## Consumer manifest

```yaml
aek_revision: "<full 40-character commit SHA of the kit>"
profile: python            # python | go; a manifest that names none is python
adoption_grade: enforced   # declared by a human: enforced | advisory
```

`--ci`, `--simplifier-parity` and `--consumer-check` read the profile from `aek.yaml`; a `--profile` flag that disagrees with it fails, so CI cannot run another profile than the one installed (ADR-016).

The manifest holds only what `verify` and CI read. Gate lists, review rounds and protected paths come from the pinned kit revision and from the host's configuration; they are not repeated here.

From a checkout of the kit, `verify.py --install REV --owner OWNER [--host github|bitbucket] --target DIR` writes `aek.yaml` without the grade, copies `.claude/settings.json` and the host's CI stub from the templates at REV, and stamps each copy and the host in `aek.copies.json`. Where they are absent it also writes three starter files that are the consumer's to edit and are never upgraded or removed: `AGENTS.md`, `CLAUDE.md` and a `README.md` in `docs/tasks`, the folder whose presence switches the design gate on. If `.claude/settings.json` already exists and is not the kit's copy, the install reports it and exits 1: move your own rules to `.claude/settings.local.json`, remove the file and install again. The stub is `.github/workflows/aek-verify.yml` for GitHub, which is also what a consumer with no recorded host has, and `bitbucket-pipelines.yml` for Bitbucket. The host is fixed at the first install; changing it needs an uninstall. The same command with a newer or older SHA upgrades or rolls back. A Go repository adds `--profile go` on its first install: that writes `profile: go`, the Go CI stub (the GitHub stub plus `actions/setup-go` at the version `go.mod` names) and the Go settings, which add an allow-list for `go build`, `go test`, `go vet` and `gofmt`, and `ask` rules for `go mod download` and for `-toolexec`, `-exec`, `-vettool` and `-overlay` on any `go` command, and remove nothing. They add no sandbox host, and a consumer must not add the Go module hosts or list `go` in `excludedCommands` (`docs/07`): the agent cannot download modules from the Go proxy, so a human reviews `git diff <base> -- go.mod go.sum` and then runs `GOENV=off GOWORK=off GOTOOLCHAIN=local GOFLAGS= go mod download` in their own terminal (with `GOPRIVATE` or `GOPROXY` set as environment variables first for private modules). Later installs keep the recorded profile without the flag. The install refuses `--profile go` with `--host bitbucket` (there is no Bitbucket stub for Go yet), at a kit revision without the Go profile, and on an `aek.yaml` that already names another profile: changing a consumer's profile is a separate High upgrade task (uninstall, then install). `--consumer-check --target DIR` fails on a channel mismatch, or when a copy is not exactly what the kit's template renders at the pinned revision; the CI template runs it, but the pull request controls that workflow file, so code-owner review stays the control. `--uninstall --target DIR` removes the manifest, the stamps and every unmodified copy, and reports a modified one.

### The one edit a consumer may make to its copied settings

A consumer adds its package registries to `sandbox.network.allowedDomains` in `.claude/settings.json` (ADR-015). The rule is narrow on purpose:

- Only exact host names may be appended, after the kit's own entries: no wildcard, no numeric address in any form (the last label must start with a letter), no port, no URL.
- The file must then be byte for byte the kit's copy with those names appended, in the kit's formatting (two-space JSON). A retyped value, a duplicate key, a reordered list or any other difference fails `--consumer-check`, as before.
- `--consumer-check` names the added hosts in a `NOTE` line.
- In CI, a host the consumer adds that is not already allowed on the base branch **fails the pull request that adds it**. A human reviews that pull request and merges it, like a first adoption; later pull requests pass. A green build therefore never widens the sandbox on the consumer's word. A host the kit's own settings template lists at the revision the pull request pins does not fail it, when that revision is a released kit commit (on the kit's `main`) that does not go back from the base's revision: the host passed the kit's own review, and the upgrade that brings it is a High task with its own design approval and risk acceptance (`docs/16`). On an advisory repository those approvals are the pull request author's own record, so read the settings diff of an upgrade. A base pinned to a kit revision from before this rule still fails an upgrade once on such hosts, because CI runs the base branch's kit.
- An install, upgrade or rollback carries the added hosts to the new copy every time. A rollback to a kit older than 0.2.0, which accepts no added host, is refused until they are removed.

### Both CI stubs run one command

Each stub checks out the kit at the revision the base branch's `aek.yaml` names, installs uv, Gitleaks and OSV-Scanner, and runs `verify.py --ci --profile python --base-ref REF --target . --tools-project KIT --evidence FILE` (`--profile go` in the Go stub, which also installs Go with `actions/setup-go`). The profile is read from the base branch's `aek.yaml`, as the kit revision is: the command fails when `--profile`, the pull request's `aek.yaml` or the base branch's disagree. That command runs, in order and stopping at the first failure: the grade check, the risk floor, every review ledger, the consumer check (with the base-branch comparison of the host and the allowed domains), and the language profile. It removes `GH_TOKEN`, `GITHUB_TOKEN` and `AEK_KIT_TOKEN` from the environment the pull request's tests are given. On Linux a process can still read the starting environment of its ancestors, so treat both tokens as readable by the pull request's code: keep them read-only and narrow. The base branch is always named `refs/remotes/origin/<branch>`, which a tag called `origin/<branch>` cannot stand in for. A test fails the kit if a stub runs anything else from `verify.py` or names a different tool version.

Three limits of this design, none hidden by a passing check:

- **The stub belongs to the pull request and the kit to the base branch.** A pull request that upgrades the kit runs the new stub against the old kit. From a revision before 0.2.0 it fails because the old kit has no `--ci`. After that it fails whenever the upgrade changes a pinned scanner version, because the new stub downloads the new version and the old kit accepts only the old one. Each such pull request needs human review and, on an enforced-grade repository, a merge by someone allowed to merge past a failed check. Moving the downloads into a kit script would remove the second case; that is an open decision (ADR-015).
- **The kit checkout on GitHub is inside the workspace**, because the checkout action requires it. From 0.2.0 the kit declares itself a uv workspace root, so the pull request's own `pyproject.toml` cannot adopt it as a member and supply its lock. A consumer still pinned to an older kit revision does not have that protection. On Bitbucket the kit is cloned outside the repository.
- **Bitbucket.** The pipeline file comes from the pull request. The kit checkout needs a read-only token for a private kit (`AEK_KIT_TOKEN`, a secured variable). The enforced grade cannot be verified. A repository can have only one pipeline file, so the stub is for a repository that has none: where `bitbucket-pipelines.yml` already exists the installer skips it and `--consumer-check` fails until a human resolves it. The stub has not been run on a real repository yet.

The recorded host cannot be changed by a pull request: the consumer check fails when the other host's stub is present, and the CI sequence fails when the host differs from the base branch's.

### Local tools

Gitleaks and OSV-Scanner are binaries on `PATH`. The profile accepts only the versions pinned in `profiles/python/tools.toml` (the Go profile's `profiles/go/tools.toml` pins the same two, and a test fails when they disagree); another version is `blocked`, like an absent tool, so a workstation and CI judge with the same scanner. The pin is exact, so a package manager's newer build is refused until the kit moves its pin; take the pinned release from the project's release page. `verify.py --preflight` (`--preflight --profile go` for the Go profile's pins) lists what it finds and where to get the pinned release. It installs nothing. The Go profile also needs `go` on `PATH`, at the version the repository's `go.mod` names, and uses the `gofmt` of that Go's `GOROOT`; `--preflight --profile go` reports both. Without them its format, vet and test gates are `blocked`.

### Project layout

The Python profile imports the target's packages from the target folder, or from its `src/` folder when `src/` holds a package and the target has no package of its own at the top level other than `tests`. Loose files such as `setup.py` do not count. A project with packages in both places keeps the flat behaviour, and its evidence says so (`docs/08`, Import root).

## Deciding the grade

Recommended beyond these: require branches to be up to date before merging (GitHub's rule on the required check), so `verify` always ran on the combined state. The CI stub runs only on pull requests, so this is what keeps the default branch checked whole.

A human answers these and writes `adoption_grade` in `aek.yaml`. Declare `enforced` only when every answer is yes; otherwise declare `advisory`. `verify` can confirm the rows marked "checked", on GitHub only.

| # | Question | Checked by `verify --grade-check` |
|---|---|---|
| 1 | Does the host block a merge when the `verify` check fails? | Yes, on GitHub (required status check) |
| 2 | Is at least one approving review required, from a code owner (GitHub) or default reviewer (Bitbucket)? | Yes, on GitHub |
| 3 | Does a push after approval dismiss the approval? | Yes, on GitHub |
| 4 | Are force pushes to the default branch blocked? | Yes, on GitHub |
| 5 | Are the three path groups above (CI configuration, policy, gate definitions) owned by a human code owner? | No: read `CODEOWNERS` yourself |
| 6 | Is the agent's identity neither a code owner nor a default reviewer, and without admin or bypass rights? | No: bypass actors are not in the API's answer |
| 7 | On this workstation, can the agent reach no credential with admin, bypass or approval rights? | No: each developer attests it |

A repository with no host yet, a GitHub Free private repository, Bitbucket below Premium, and any Bitbucket repository whose controls are not yet proven are all `advisory`.

## Claude Code adapter

- Root `CLAUDE.md` begins with the import `@AGENTS.md` and then holds concise always-on rules and references, not an encyclopedia. Without the import Claude Code reads `CLAUDE.md` alone and the policy in `AGENTS.md` is not loaded. Keep the file under 200 lines.
- Skills arrive through the kit plugin from `skills/<name>/SKILL.md`, namespaced by the plugin's name. They are targeted, progressively loaded reusable tasks.
- Roles arrive through the plugin from the kit's `.claude/agents/<role>.md`, which its `plugin.json` lists. Each is read-only and declares `tools: Read, Grep, Glob`; `verify` fails a role without that list.
- `.claude/settings.json` is copied from `templates/claude-settings.json` and checked against the installed version's schema. It registers the kit marketplace with `ref` set to the kit revision's full SHA (Claude Code 2.1.324 or later), enables the `aek` plugin, disables auto and bypass modes, asks before a push (in its usual forms, with git global options before `push`, or through `send-pack`), a merge, a `gh api` call or a `sh -c` or `bash -c` wrapper, denies a force push in any argument order, denies edits of CI configuration, policy files and `~/.claude`, denies reads of credential files, `~/.pypirc`, `~/.npmrc` and `.env` files, turns on the sandbox with `failIfUnavailable`, lets sandboxed commands reach exactly `pypi.org`, `files.pythonhosted.org` and `api.osv.dev` besides GitHub, so the agent runs the gates and `uv run --locked` itself with a cache in its own temporary folder (`UV_CACHE_DIR="${TMPDIR:-/tmp}/aek-uv"`; the sandbox cannot write uv's usual cache, so nothing it downloads reaches tools run outside it), and sets `attribution` to empty strings, so Claude Code adds no co-author or "Generated with" line (the starter `AGENTS.md` asks for an `Agent-Assisted: yes` trailer instead). On macOS the dependency audit is `blocked` inside the sandbox: OSV-Scanner, a Go program, cannot verify TLS there unless `sandbox.enableWeakerNetworkIsolation` is set, which the kit leaves off (`docs/07`). Every rule is L2: `.claude/settings.local.json` outranks it, and only managed settings lock it (`docs/07`). The `ask` rules match command prefixes, so a form they do not list, such as a script file that runs `git push` or another interpreter, still pushes; what stops an unapproved push is an agent environment without push credentials and the host's branch protection (DC-03). Replace `OWNER` and the revision placeholder; a project with another package registry adds it to `allowedDomains`.
- Check the copied settings with `python3 -I probes/deny_fixtures.py <empty directory> <consumer>/.claude/settings.json`, run from a checkout of the kit at the pinned revision. Without the second argument it tests the kit's template. It runs the kit's deny fixtures as fresh headless sessions in a throwaway repository and fails on any outcome that differs from `docs/phase-04/PHASE.md`, or when a session did not run. It uses the developer's Claude Code login, and fixtures 6 and 13 probe the developer's own home directory.
- For work involving hooks, MCP servers or third-party plugins, run the agent in the dev container from `templates/devcontainer/`, which holds no host credentials, so a push fails inside it. Before the container starts, `initializeCommand` writes the host repository's branches and tags as a bundle to `~/.aek<absolute path of the repository>/=io/inbox/`, mounted read-only. The bundle carries those commits only, never configuration, hooks, stashes or notes; a secret committed to any branch or tag travels with it. Both directories sit outside the working tree, so a symlink committed to the repository cannot redirect them, and each repository path has its own. Because no accepted path contains `=`, the `=io` component keeps one repository's directories from sitting inside another's, and the command refuses to start if any of them is a symlink. The command takes both paths as separate arguments, so a folder name is never parsed by a shell, and it refuses to start when the home or repository path holds a character other than letters, digits, space, `.`, `_`, `-` and `/`, since such a name could also inject mount options. The agent works on its own clone of it in a container volume, made by `aek-clone`, and commits there. `aek-clone` refuses a repository that uses Git LFS and leaves the workspace empty; submodules are not fetched. `aek-bundle` writes its branches to the outbox; from the repository root the developer runs `git fetch ~/.aek"$PWD"/=io/outbox/agent.bundle 'refs/heads/*:refs/remotes/agent/*'`, reviews the commits and pushes. Nothing else the agent writes, including ignored files such as `.venv` or `.claude/settings.local.json`, reaches the host's working tree. The container can write any file to the outbox: use only the bundle, delete everything else unread, and point no editor task, watcher or build script at it. Open it with plain `docker`, the dev container CLI or VS Code; under VS Code set the three user settings in `docs/16` and check with `probes/vscode_attach_check.sh` (`docs/hardening/devcontainer-verification.md`).
- Do not set `"disableAllHooks": true`: it switches off the kit's design gate, and the edit fails `--consumer-check`.
- Context7: the MCP plugin mode only, never the CLI setup mode; verify connectivity and privacy. Use a nonsecret example query.
- Code Simplifier: the kit's `code-simplification` skill, optionally accelerated by the bundled `/simplify`; run only on changed non-test code after tests pass. The Anthropic `code-simplifier` plugin is not enabled.
- Code Review: the kit's tool-restricted reviewer roles on every host. They read a diff file produced by the gate step and return findings, which the caller writes to the ledger. The bundled `/code-review` and the Anthropic Code Review plugin are optional extras, never the gate.

## Consumer repository initialization

```text
consumer-repo/
  AGENTS.md             # policy references and project-specific constraints
  CLAUDE.md             # minimal Claude adapter; first line imports AGENTS.md
  aek.yaml              # pinned kit revision, profile, adoption grade
  docs/architecture/    # approved project design and ADRs
  .claude/settings.json # copied from the kit template: permissions, sandbox, marketplace entry
  .ci/ or host pipeline # stub copied from the kit template; gates come from the pinned revision
```

## Setup verification checklist

- Resolve exact kit/upstream versions and digests.
- Check every permission and hook in a disposable repository.
- Verify docs query returns library/version/source.
- Verify a bad lint fixture causes local and CI failure.
- Verify unsafe read/write, push, bypass and secret access against the layer meant to stop each (`docs/07`), writing the expected outcome down first.
- Verify independent reviewer sees diff and generates machine-readable output.
- Verify a failed review cannot be silently marked approved.
- Ensure uninstall removes development tooling without affecting app runtime.

## Upgrade/rollback

Use the one procedure above (`--install` with the new SHA, `docs/16`, "Maintainer tasks"). Stage upgrades in a pilot repo; run golden tasks and security bypass fixtures; record migration notes and backward compatibility; set the previous kit revision for rollback. Don't silently auto-upgrade plugins or rewrite consumer policy files.
