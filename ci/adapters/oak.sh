#!/usr/bin/env bash
set -euo pipefail
mkdir "$RUNNER_TEMP/oak"
curl -fsSL -o "$RUNNER_TEMP/oak/oak" https://github.com/oakdotspace/oak/releases/download/v0.109.1/oak-linux-x86_64
echo "3c72399b4e1fc1e7b652e40e8e07d4d4cdef1eb46760b900ddeabd51cf7c2e94  $RUNNER_TEMP/oak/oak" | sha256sum -c
chmod +x "$RUNNER_TEMP/oak/oak"
OAK_BIN="$RUNNER_TEMP/oak/oak" python3 -m unittest -v test_contract test_oak
