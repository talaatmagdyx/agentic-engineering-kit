# Dev container for agent work with no host credentials (DC-14, B04-7).
# Claude Code is the native binary, fetched by checksum with no install scripts, as in the kit's CI.
FROM ubuntu:24.04@sha256:73b999393d07f2bf65a40373778a44dc9a6d54ad7718d29247d8ff9413c4d6a8

ARG CLAUDE_CODE_VERSION=2.1.326
ARG CLAUDE_CODE_SHA256=113a6b58f9ee5a94b8bb841252070f60ff5f295b3d28c7f40b480a5b54f5579b

RUN apt-get update \
 && apt-get install -y --no-install-recommends ca-certificates curl git bubblewrap socat \
 && rm -rf /var/lib/apt/lists/*

RUN curl -fsSLo /tmp/claude-code.tgz \
      "https://registry.npmjs.org/@anthropic-ai/claude-code-linux-x64/-/claude-code-linux-x64-${CLAUDE_CODE_VERSION}.tgz" \
 && echo "${CLAUDE_CODE_SHA256}  /tmp/claude-code.tgz" | sha256sum --check --strict - \
 && tar -xzf /tmp/claude-code.tgz -C /tmp package/claude \
 && install -m 0755 /tmp/package/claude /usr/local/bin/claude \
 && rm -rf /tmp/claude-code.tgz /tmp/package

# No credential helper and no terminal prompt: a push without credentials fails instead of asking.
ENV GIT_TERMINAL_PROMPT=0
RUN git config --system credential.helper "" \
 && useradd --create-home --shell /bin/bash agent \
 && mkdir /workspace && chown agent:agent /workspace

# The agent works on its own clone in a volume, never on the host's working tree or .git. The host
# hands the repository in as a bundle (refs and objects only: no config, hooks or credentials) and
# takes commits back as a bundle in /outbox, which the developer fetches and reviews.
RUN printf '%s\n' '#!/bin/sh' 'set -e' \
      'if [ ! -d /workspace/.git ]; then' \
      '  git clone -q /inbox/host.bundle /workspace' \
      '  if git -C /workspace grep -qI "filter=lfs" -- ":(glob)**/.gitattributes"; then' \
      '    find /workspace -mindepth 1 -delete' \
      '    echo "aek-clone: Git LFS is not supported in this container; nothing was cloned" >&2; exit 1' \
      '  fi' \
      'fi' \
      'git -C /workspace config user.name "aek agent"' \
      'git -C /workspace config user.email "agent@aek.invalid"' > /usr/local/bin/aek-clone \
 && printf '%s\n' '#!/bin/sh' 'set -e' \
      'git -C /workspace bundle create /outbox/agent.bundle --branches' 'echo "wrote /outbox/agent.bundle"' > /usr/local/bin/aek-bundle \
 && chmod 0755 /usr/local/bin/aek-clone /usr/local/bin/aek-bundle
USER agent
