#!/usr/bin/env bash
# Starts a four-participant Canton network, uploads the Sentry contracts to all
# nodes, and allocates the demo parties on the node that hosts them.
#
#   sandbox   :6864  Owner, Founder, Alice  - the wallet node
#   pebblebox :7864  Bank, Merchant, ...    - the counterparty node
#   sidebox   :8864  a second host for the owner, Bob, nobody's counterparty
#   agentbox  :9864  Agent                  - the agent's own node
#
# All four share one synchronizer and settle the same transactions, which is
# what makes the privacy page evidence rather than assertion. The owner is
# hosted on sandbox and sidebox and deliberately not on pebblebox or agentbox,
# so one topology shows that the owner exists on more than one independent
# node, that the counterparty's node never receives the policy, and that the
# agent's node cannot submit for the owner.
#
# Every participant requires a JWT (see network.conf), each signed with its own
# secret, generated fresh into .ledger/secret-<node> on each run.
# scripts/ledger_token.py mints a token for one ledger user on one node. Setup
# runs as participant_admin; the demo users get CanActAs for their own party
# and nothing more.
# Ctrl-C stops them; all state is in memory only.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
RUN="$ROOT/.ledger"
DAR="$ROOT/main/.daml/dist/sentry-0.1.0.dar"
# The governance packages: BitSafe's threshold engine and Sentry's governed
# actions. Uploaded everywhere, because any participant that has to interpret
# part of a release transaction needs the code, not just the contracts.
GOV_DARS=(
  "$ROOT/governance/vendor/splice-util-0.1.4.dar"
  "$ROOT/governance/vendor/governance-action-v1-0.1.0.dar"
  "$ROOT/governance/vendor/governance-core-v1-0.1.0.dar"
  "$ROOT/governance/.daml/dist/sentry-governance-0.1.0.dar"
)
SCRIPTS_DAR="$ROOT/test/.daml/dist/sentry-test-0.1.0.dar"
CONF="$ROOT/scripts/network.conf"
REMOTE="$ROOT/scripts/remote.conf"

WALLET_JSON="http://localhost:6864"
COUNTERPARTY_JSON="http://localhost:7864"
GOVERNANCE_JSON="http://localhost:8864"
AGENT_JSON="http://localhost:9864"
WALLET_GRPC=6865
COUNTERPARTY_GRPC=7865
GOVERNANCE_GRPC=8865
AGENT_GRPC=9865

rm -rf "$RUN" && mkdir -p "$RUN"
umask 077
for node in sandbox pebblebox sidebox agentbox; do
  head -c 32 /dev/urandom | base64 | tr -d '\n' > "$RUN/secret-$node"
done
umask 022
export SENTRY_SECRET_SANDBOX="$(cat "$RUN/secret-sandbox")"
export SENTRY_SECRET_PEBBLEBOX="$(cat "$RUN/secret-pebblebox")"
export SENTRY_SECRET_SIDEBOX="$(cat "$RUN/secret-sidebox")"
export SENTRY_SECRET_AGENTBOX="$(cat "$RUN/secret-agentbox")"
# Participants refuse tokens that live longer than max-token-life (15m), so a
# fresh admin token is minted for each step rather than one for the whole run.
admin_token() { python3 "$ROOT/scripts/ledger_token.py" participant_admin "$1"; }
(cd "$ROOT/test" && dpm build > "$RUN/build.out" 2>&1) || { cat "$RUN/build.out"; exit 1; }

cd "$RUN"
dpm sandbox --no-tty -c "$CONF" > "$RUN/sandbox.out" 2>&1 &
SANDBOX=$!
trap 'kill $SANDBOX 2>/dev/null || true' EXIT

echo "Starting four Canton participants..."
until grep -q 'Successfully started all nodes' "$RUN/log/canton.log" 2>/dev/null; do
  kill -0 $SANDBOX 2>/dev/null || { echo "Canton exited:"; tail -20 "$RUN/sandbox.out"; exit 1; }
  sleep 1
done

# The built-in bootstrap connects some participants and not others, and which
# ones varies between runs, so every participant is reconnected explicitly.
# reconnect_all is idempotent.
echo "Connecting all participants to the synchronizer..."
console() { dpm canton-console -c "$REMOTE" --no-tty < "$1" 2>&1 | sed 's/\x1b\[[0-9]*m//g'; }
for attempt in $(seq 1 30); do
  out=$(console "$ROOT/scripts/connect-all.sc" || true)
  echo "$out" | grep -q "CONNECTED=.*sandbox:1.*pebblebox:1.*sidebox:1.*agentbox:1" && break
  sleep 3
done
echo "$out" | grep -o "CONNECTED=.*" || { echo "Participants never connected"; exit 1; }

upload_one() { # name, json api, dar
  for attempt in $(seq 1 30); do
    status=$(curl -s -o "$RUN/upload-$1.out" -w '%{http_code}' -X POST "$2/v2/packages" \
      -H "Authorization: Bearer $(admin_token "$1")" \
      -H 'Content-Type: application/octet-stream' --data-binary @"$3")
    [ "$status" = 200 ] && return 0
    grep -q CANNOT_AUTODETECT_SYNCHRONIZER "$RUN/upload-$1.out" || { echo "Upload of $(basename "$3") to $1 failed ($status):"; cat "$RUN/upload-$1.out"; exit 1; }
    # A participant reported connected above can still be dropped afterwards
    # (seen on CI: sidebox:1, then a minute of no synchronizer), so waiting
    # alone does not recover it. Reconnect every few failures.
    if [ $((attempt % 5)) = 0 ]; then
      echo "  $1 has no synchronizer, reconnecting: $(console "$ROOT/scripts/connect-all.sc" | grep -o 'CONNECTED=.*')"
    fi
    sleep 2
  done
  echo "Upload of $(basename "$3") to $1 never succeeded"; cat "$RUN/upload-$1.out"; exit 1
}

upload() { # name, json api
  echo "Uploading packages to $1..."
  upload_one "$1" "$2" "$DAR"
  for d in "${GOV_DARS[@]}"; do upload_one "$1" "$2" "$d"; done
}
upload sandbox "$WALLET_JSON"
upload pebblebox "$COUNTERPARTY_JSON"
upload sidebox "$GOVERNANCE_JSON"
upload agentbox "$AGENT_JSON"

allocate() { # script name, grpc port, label, node
  echo "Allocating $3 parties..."
  admin_token "$4" > "$RUN/admin.token"
  dpm script --dar "$SCRIPTS_DAR" --script-name "Setup:$1" \
    --ledger-host localhost --ledger-port "$2" --wall-clock-time \
    --access-token-file "$RUN/admin.token" \
    > "$RUN/setup-$3.out" 2>&1 || { cat "$RUN/setup-$3.out"; exit 1; }
}
allocate walletParties "$WALLET_GRPC" wallet sandbox
allocate counterpartyParties "$COUNTERPARTY_GRPC" counterparty pebblebox
allocate agentParty "$AGENT_GRPC" agent agentbox
# One governance member per participant that hosts the owner, so a threshold
# of two needs confirmations from parties on different nodes.
allocate memberAlice "$WALLET_GRPC" member-alice sandbox
allocate memberBob "$GOVERNANCE_GRPC" member-bob sidebox

# A read-only user per node for reads that are not on behalf of one party:
# the privacy matrix asks every node about every party. It can read and
# cannot submit, so holding its token grants no spending power.
reader() { # name, json api
  status=$(curl -s -o "$RUN/reader-$1.out" -w '%{http_code}' -X POST "$2/v2/users" \
    -H "Authorization: Bearer $(admin_token "$1")" -H 'Content-Type: application/json' \
    -d '{"user":{"id":"reader","isDeactivated":false,"identityProviderId":""},"rights":[{"kind":{"CanReadAsAnyParty":{"value":{}}}}]}')
  [ "$status" = 200 ] || { echo "Creating the reader user on $1 failed ($status):"; cat "$RUN/reader-$1.out"; exit 1; }
}
echo "Creating the read-only reader user on each node..."
reader sandbox "$WALLET_JSON"
reader pebblebox "$COUNTERPARTY_JSON"
reader sidebox "$GOVERNANCE_JSON"
reader agentbox "$AGENT_JSON"

# Host the owner on a second participant, before it holds any contracts.
echo "Hosting the owner party on sandbox and sidebox..."
console "$ROOT/scripts/host-owner.sc" | grep -oE "HOSTS=.*|SANDBOX_ERR=.*|SIDEBOX_ERR=.*" || true

# Two members, threshold two: no single node can release a held request.
echo "Creating the governance rules..."
python3 "$ROOT/scripts/governance-setup.py" || { echo "Governance setup failed"; exit 1; }

echo
echo "Ledger ready."
echo "  wallet node       $WALLET_JSON  Owner, Founder, Alice"
echo "  counterparty node $COUNTERPARTY_JSON  Bank, Merchant, Stranger, Outsider"
echo "  governance node   $GOVERNANCE_JSON  second host for the Owner party, hosts Bob"
echo "  agent node        $AGENT_JSON  Agent, and nothing else"
echo "  governance        2 of 2: Alice on sandbox, Bob on sidebox"
echo "Ctrl-C to stop."
wait $SANDBOX
