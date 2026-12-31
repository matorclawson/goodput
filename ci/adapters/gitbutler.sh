#!/usr/bin/env bash
set -euo pipefail
mkdir "$RUNNER_TEMP/but"
curl -fsSL -o "$RUNNER_TEMP/but/but" https://releases.gitbutler.com/releases/release/0.23.7-3413/linux/x86_64/but
echo "40c58a03afcf31ea1fbe77da52d563ea4908a8cc0a2dd11186e1aa881d9229c5  $RUNNER_TEMP/but/but" | sha256sum -c
chmod +x "$RUNNER_TEMP/but/but"
"$RUNNER_TEMP/but/but" --version
BUT_BIN="$RUNNER_TEMP/but/but" python3 -m unittest -v test_contract test_gitbutler
