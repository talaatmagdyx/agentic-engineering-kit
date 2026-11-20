#!/bin/bash
# Checks what VS Code passed into a dev container it has attached to (O2). Run on the host after
# "Reopen in Container". Prints names and yes/no answers only, never a key or password.
#
# The git test runs `git credential fill` with the environment of VS Code's own server process, as a
# VS Code terminal would; it counts returned passwords and never prints them.
set -u
c="${1:-$(docker ps -q --filter label=devcontainer.local_folder | head -1)}"
[ -n "$c" ] || { echo "usage: probes/vscode_attach_check.sh [container]; no dev container running" >&2; exit 1; }
docker exec -u agent "$c" bash -c '
echo "user: $(whoami)"
echo "VS Code attached: $(ls /tmp/vscode-remote-containers-server-*.js >/dev/null 2>&1 && echo yes || echo no)"
echo "SSH agent sockets in /tmp: $(ls /tmp/vscode-ssh-auth-*.sock 2>/dev/null | wc -l)"
echo "VS Code helper sockets in /tmp: $(ls /tmp/vscode-remote-containers-ipc-*.sock 2>/dev/null | wc -l)"
echo "git extension sockets in /tmp: $(ls /tmp/vscode-git-*.sock 2>/dev/null | wc -l)"
echo "git credential helpers:"; git config --show-origin --get-all credential.helper 2>/dev/null | sed "s/^/  /"
echo "docker config: $([ -e ~/.docker/config.json ] && echo present || echo absent)"
pid=$(grep -lz "^REMOTE_CONTAINERS_IPC=" /proc/[0-9]*/environ 2>/dev/null | head -1 | cut -d/ -f3)
if [ -n "$pid" ]; then
  while IFS= read -r -d "" kv; do case "$kv" in REMOTE_CONTAINERS_IPC=*|SSH_AUTH_SOCK=*) export "$kv"; echo "${kv%%=*} in VS Code env: $([ -S "${kv#*=}" ] && echo "socket exists" || echo "socket missing")";; esac; done < /proc/$pid/environ
fi
echo "git login for github.com: $(printf "protocol=https\nhost=github.com\n\n" | GIT_TERMINAL_PROMPT=0 timeout 20 git credential fill 2>/dev/null | grep -c "^password=") password(s) returned"
'
