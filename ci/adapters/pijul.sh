#!/usr/bin/env bash
set -euo pipefail
if [[ ! -x "$HOME/pijul/bin/pijul" ]]; then
  sudo apt-get update
  sudo apt-get install -y libsodium-dev libssl-dev libxxhash-dev libzstd-dev pkg-config
  cargo install pijul --version 1.0.0-beta.26 --locked --root "$HOME/pijul"
fi
PIJUL_BIN="$HOME/pijul/bin/pijul" python3 -m unittest -v test_contract test_pijul
