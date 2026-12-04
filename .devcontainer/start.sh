#!/usr/bin/env bash
# Runs on every start of the Codespace: the ledger and the desk, in the
# background, logging to /tmp/sentry-demo.log.
cd "$(dirname "$0")/.."
nohup ./scripts/demo.sh > /tmp/sentry-demo.log 2>&1 &
