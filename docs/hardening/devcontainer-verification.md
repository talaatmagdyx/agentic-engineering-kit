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

- **VS Code** is covered in the next section.
- Claude Code was not signed in inside the container, so no agent session ran there.
- The container's network is Docker's default: it reaches the internet. The agent's sandbox inside it limits that; the container itself does not.
- A build on a docker-container builder without amd64 emulation fails with `exec /bin/sh: no such file or directory`; use a builder that can run amd64.

## VS Code (2026-11-20)

Run with VS Code 1.123.0 and Dev Containers 0.466.0 on the same Mac, on a scratch repository, with `probes/vscode_attach_check.sh`. The host had an SSH key loaded in its agent and git's keychain helper set, so forwarding would show. The image was the one built above (`"image"` in place of `"build"` in the scratch copy only, because VS Code builds with the default builder, which here cannot emulate amd64).

### Found and fixed

1. **The recipe did not start in VS Code.** `${devcontainerId}` is not substituted in `workspaceMount`, so Docker refused the volume name `aek-agent-${devcontainerId}`. Plain `docker run` never read that field. Fixed: the volume is in `mounts`, where the variable is substituted, and `workspaceMount` is `""`, so VS Code mounts no host folder.
2. **VS Code forwards the host's logins when it attaches.** Before the fix, after attaching: an SSH agent socket in `/tmp` leading to the host's key, a git credential helper in `~/.gitconfig` and `/etc/gitconfig` that asks VS Code on the host for the GitHub login, the host's `.gitconfig` copied in, and a git-extension socket. There is no VS Code setting that turns off the SSH agent forwarding. Fixed: a `postAttachCommand` deletes the SSH, helper and git-extension sockets, removes the global credential helper and any Docker credential store, and the recipe sets `git.terminalAuthentication` to `false`.

### Result after the fix

| Check, after VS Code attached | Result |
|---|---|
| Container starts with the recipe's mounts only (`/inbox` read-only, `/outbox`, the workspace volume) | Pass |
| SSH agent socket | None; `SSH_AUTH_SOCK` in VS Code's environment points at a deleted socket |
| VS Code's helper socket (git and Docker logins) | None |
| `git credential fill` for github.com with VS Code's environment | 0 passwords returned |
| Docker credential store | Absent |
| `git push` from the container | Fails: `could not read Username` |

### Limits

- **The cleanup runs after VS Code attaches.** For a few seconds the channels exist; no agent is running yet. The command runs again on every attach.
- **The git extension recreates its socket** within a second. With terminal authentication off, a terminal gets no `GIT_ASKPASS`. A process that sets it by hand can make VS Code ask the human for a password; it cannot read a stored one silently. Not tested further.
- **`/etc/gitconfig` keeps VS Code's helper line** (root-owned); it fails because its socket is gone.
- **The opposite case was not run.** Before the fix the socket and helper were present; a password was not actually fetched, so as not to touch the owner's real token.
- **Belt and braces on each laptop:** set the VS Code user settings `dev.containers.copyGitConfig` to `false`, `dev.containers.gitCredentialHelperConfigLocation` to `none` and `dev.containers.dockerCredentialHelper` to `false`. The recipe cannot set these. Not tested here.
- The dev container CLI alone (`devcontainer up`) forwards nothing; the forwarding comes from VS Code attaching.
