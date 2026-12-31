#!/usr/bin/env bash
set -euo pipefail
curl -fsSL -o sl.tar.xz 'https://github.com/facebook/sapling/releases/download/0.2.20261103-145137%2B6282ac56/sapling-0.2.20261103-145137%2B6282ac56-linux-x64.tar.xz'
echo '682f965b3abeae0a5ca0e1d64f35558679bad2fc79d5f6df34c7e82a52f9788c  sl.tar.xz' | sha256sum -c
mkdir "$RUNNER_TEMP/sl"
tar -xJf sl.tar.xz -C "$RUNNER_TEMP/sl"
rm sl.tar.xz
"$RUNNER_TEMP/sl/sl" --version
SL_BIN="$RUNNER_TEMP/sl/sl" python3 -m unittest -v test_contract test_sapling
