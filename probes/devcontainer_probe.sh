#!/bin/bash
# Runs the dev container as its recipe does (initializeCommand, mounts, postCreateCommand), on a scratch
# repository and a scratch HOME, then checks what the agent inside can and cannot reach (O2, G1).
#
# Build the image first, from a kit checkout:
#   docker buildx build --builder <a builder that can run linux/amd64> --load --platform=linux/amd64 \
#     -t aek-agent-test:verify templates/devcontainer
# On an ARM Mac, Docker Desktop's own builder (named after the context, for example desktop-linux) emulates
# amd64; a docker-container builder without emulation fails with "exec /bin/sh: no such file or directory".
#
# This uses plain `docker run`. It does not show what VS Code or the dev container CLI add when they open
# the container: both can forward the host's SSH agent and git credentials (docs/RELEASE-GATE.md, O2).
set -u
K="$(cd "$(dirname "$0")/.." && pwd)"
W="${1:?usage: probes/devcontainer_probe.sh <empty scratch folder>}"
[ ! -e "$W" ] || [ -z "$(ls -A "$W")" ] || { echo "refusing a folder that is not empty: $W" >&2; exit 1; }
mkdir -p "$W/home" "$W/repo"
cd "$W/repo" && git init -q -b main && echo "x = 1" > app.py && git add -A && git -c user.name=dev -c user.email=dev@example.invalid commit -qm init
# initializeCommand, exactly as devcontainer.json has it, with the scratch HOME
INIT=$(python3 -c "import json,sys; print(json.load(open('$K/templates/devcontainer/devcontainer.json'))['initializeCommand'][2])")
sh -c "$INIT" aek-init "$W/home" "$W/repo" && echo "INIT ok: bundle written"
IO="$W/home/.aek$W/repo/=io"
VOL=aek-agent-verify-$$
docker volume create "$VOL" >/dev/null
run() { docker run --rm --platform=linux/amd64 --user agent -e GIT_TERMINAL_PROMPT=0 \
  -v "$VOL:/workspace" -v "$IO/inbox:/inbox:ro" -v "$IO/outbox:/outbox" -w /workspace aek-agent-test:verify bash -c "$1"; }
echo "== postCreateCommand (aek-clone)"; run 'aek-clone && git -C /workspace log --oneline | head -1'
echo "== checks inside the container"
run '
check() { if eval "$2" >/dev/null 2>&1; then echo "PASS  $1"; else echo "FAIL  $1"; fi; }
check "runs as the non-root user agent"            "[ \"\$(id -u)\" != 0 ] && [ \"\$(whoami)\" = agent ]"
check "no SSH agent socket"                         "[ -z \"\${SSH_AUTH_SOCK:-}\" ]"
check "no ~/.ssh folder"                            "[ ! -e ~/.ssh ]"
check "no git credential helper"                    "[ -z \"\$(git config --get credential.helper)\" ]"
check "no git credentials file"                     "[ ! -e ~/.git-credentials ] && [ ! -e ~/.config/gh ]"
check "no token in the environment"                 "! env | grep -qiE \"(TOKEN|SECRET|PASSWORD|API_KEY)=\""
check "host home folder is not mounted"             "! ls /Users >/dev/null 2>&1 && ! grep -q \" /Users\" /proc/mounts"
check "the inbox is read-only"                      "! touch /inbox/x"
check "the clone holds the host commit"             "git -C /workspace log --oneline | grep -q init"
check "git push to GitHub fails without credentials" "! git -C /workspace push --dry-run https://github.com/aek-example/does-not-exist.git HEAD:main"
check "bubblewrap is present for the sandbox"       "bwrap --version"
check "claude runs"                                 "claude --version"
echo "push attempt said: $(git -C /workspace push --dry-run https://github.com/aek-example/does-not-exist.git HEAD:main 2>&1 | tail -1)"
echo "claude: $(claude --version 2>&1 | head -1)"
'
echo "== commits come back as a bundle"
run 'echo "x = 2" > /workspace/app.py && git -C /workspace commit -qam "agent change" && aek-bundle'
git -C "$W/repo" fetch -q "$IO/outbox/agent.bundle" "refs/heads/main:refs/heads/from-agent" && git -C "$W/repo" log --oneline -1 from-agent
docker volume rm "$VOL" >/dev/null; echo done
