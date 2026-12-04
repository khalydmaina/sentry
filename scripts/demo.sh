#!/usr/bin/env bash
# The whole demo in one command: the four-node ledger and the desk.
#
#   ./scripts/demo.sh
#
# Starts the desk first, so the page is up straight away and shows the ledger
# starting, then boots the ledger, which takes a few minutes. The desk
# reconnects on its own when the ledger is ready. Ctrl-C stops both.
#
# A GitHub Codespace runs this on start (see .devcontainer/), with its output
# in /tmp/sentry-demo.log.
set -uo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
export PATH="$HOME/.dpm/bin:$PATH"

[ -d "$ROOT/app/node_modules" ] || (cd "$ROOT/app" && npm ci --no-audit --no-fund)

(cd "$ROOT/app" && exec npx vite --port 5173 --strictPort) &
DESK=$!
"$ROOT/scripts/ledger.sh" &
LEDGER=$!

stop() {
  kill "$DESK" "$LEDGER" 2>/dev/null
  # ledger.sh hands the sandbox to a JVM outside its process tree.
  pkill -f "canton-open-source.*network.conf" 2>/dev/null
  wait 2>/dev/null
}
trap stop EXIT INT TERM

echo "Desk: http://localhost:5173 (it shows the ledger starting until it is ready)"
wait "$LEDGER"
