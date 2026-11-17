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
 && useradd --create-home --shell /bin/bash agent
USER agent
