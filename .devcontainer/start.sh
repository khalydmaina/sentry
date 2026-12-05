#!/usr/bin/env bash
# Runs on every start of the Codespace: the ledger and the desk, in the
# background, logging to /tmp/sentry-demo.log.
#
# setsid gives the demo its own session. Started with a plain `nohup ... &`
# it shared the postStartCommand's process group, and no demo was running once
# the Codespace finished starting, though the same line run by hand worked.
# /tmp/sentry-start.marker records when this script last ran.
cd "$(dirname "$0")/.."
date -u > /tmp/sentry-start.marker
setsid nohup ./scripts/demo.sh > /tmp/sentry-demo.log 2>&1 < /dev/null &
