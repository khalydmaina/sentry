#!/usr/bin/env bash
# Runs on every start of the Codespace: the ledger and the desk, in the
# background, logging to /tmp/sentry-demo.log.
#
# Codespaces ends this command's process group as soon as the script exits.
# A background child that has not yet reached setsid is still in that group,
# so exiting straight after `&` killed the demo before it started. The script
# waits until the demo leads its own session, out of reach of that kill.
# /tmp/sentry-start.marker records when this script last ran.
cd "$(dirname "$0")/.."
date -u > /tmp/sentry-start.marker
setsid nohup ./scripts/demo.sh > /tmp/sentry-demo.log 2>&1 < /dev/null &
demo=$!
for _ in $(seq 100); do
  [ "$(ps -o sid= -p "$demo" | tr -d ' ')" = "$demo" ] && exit 0
  sleep 0.1
done
echo "start.sh: the demo did not move to its own session" >&2
exit 1
