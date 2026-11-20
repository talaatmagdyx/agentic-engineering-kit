# Dev container verification (O2, G1)

Run 2026-11-20 on the owner's approval ("Yes"), from kit commit `dbe822c`, with `probes/devcontainer_probe.sh`.

## How

- Image built from `templates/devcontainer/` for `linux/amd64`, emulated on an ARM Mac (Docker Desktop 29.7.2, its own builder). Image ID `sha256:5456fca3dfd6`, 230 MB. The Claude Code download matched its pinned SHA-256.
- The probe runs the recipe's own `initializeCommand` against a scratch repository and a scratch HOME, mounts the inbox read-only and the outbox as the recipe does, runs `aek-clone`, then the checks below as the `agent` user.
- Plain `docker run`, not VS Code or the dev container CLI.

## Result: 12 of 12 pass

| Check | Result |
|---|---|
| Runs as the non-root user `agent` | Pass |
| No SSH agent socket | Pass |
| No `~/.ssh` folder | Pass |
| No git credential helper | Pass |
| No git credentials file or `gh` config | Pass |
| No token, secret, password or API key in the environment | Pass |
| The host's home folder is not mounted | Pass |
| The inbox is read-only | Pass |
| The clone holds the host's commit (bundle in, `aek-clone`) | Pass |
| `git push` to GitHub fails without credentials | Pass: `could not read Username ... terminal prompts disabled` |
| bubblewrap is present for Claude Code's sandbox | Pass |
| Claude Code runs | Pass: 2.1.326 |

A commit made inside came back as `/outbox/agent.bundle` and was fetched on the host into a separate branch for review.

## What this does not show

- **VS Code and the dev container CLI.** Both can forward the host's SSH agent and git credentials into a container they open, which would undo the first five checks. Not run: the CLI is not installed here, and VS Code needs the owner. O2 stays open for that part.
- Claude Code was not signed in inside the container, so no agent session ran there.
- The container's network is Docker's default: it reaches the internet. The agent's sandbox inside it limits that; the container itself does not.
- A build on a docker-container builder without amd64 emulation fails with `exec /bin/sh: no such file or directory`; use a builder that can run amd64.
