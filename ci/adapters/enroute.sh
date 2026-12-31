#!/usr/bin/env bash
set -euo pipefail
curl -fsSL -o enroute.tar.gz https://github.com/enroute-sh/enroute/releases/download/v0.4.2/enroute-0.4.2-x86_64-unknown-linux-gnu.tar.gz
echo "919d86afff745eabe61e109f63d8c685b3d9b0b8ef236eef35e640368f02afc4  enroute.tar.gz" | sha256sum -c
mkdir "$RUNNER_TEMP/enroute" && tar -xzf enroute.tar.gz -C "$RUNNER_TEMP/enroute" --strip-components=1 && rm enroute.tar.gz
"$RUNNER_TEMP/enroute/enroute" --version
ENROUTE_BIN="$RUNNER_TEMP/enroute/enroute" python3 -m unittest -v test_contract test_enroute
