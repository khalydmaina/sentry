#!/usr/bin/env bash
# Runs once when the Codespace is created: the Daml SDK, the desk's packages
# and the contracts, so starting the demo later only boots the ledger.
set -euo pipefail
cd "$(dirname "$0")/.."

# The exact SDK the contracts are built with. A plain install picks the
# newest, which the build then refuses.
curl -sSL https://get.digitalasset.com/install/install.sh | sh -s 3.5.8
export PATH="$HOME/.dpm/bin:$PATH"
grep -q '.dpm/bin' "$HOME/.bashrc" || echo 'export PATH="$HOME/.dpm/bin:$PATH"' >> "$HOME/.bashrc"
dpm version | grep -F 3.5.8

(cd app && npm ci --no-audit --no-fund)
dpm build --all
