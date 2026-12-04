# Try Sentry in this Codespace

Everything here is live: four Canton participants on one synchronizer, and a
desk that reads them over the JSON Ledger API. Nothing on the page is
simulated or recorded.

## 1. Wait for the ledger (about 5 minutes on first start)

The desk opens in a preview tab straight away and shows the ledger starting.
It connects on its own when the ledger is ready. To watch progress:

```sh
tail -f /tmp/sentry-demo.log      # ready when it prints "Ledger ready."
```

If the preview tab did not open, use the **Ports** tab and open port 5173.
Leave that port **private**: the desk plays every seat, so anyone who can
reach it can act as the owner.

## 2. On the desk

1. **Create the wallet.** The bank mints the funds, the owner signs a policy
   for the agent: caps, an allowlist, an auto-approve threshold.
2. **Agent seat.** Send the scenarios. Small payments to the allowlisted
   merchant execute; larger ones are held for the owner; a payment over the
   balance is rejected. The ledger decides each one, not the page.
3. **Bypass attempts.** Eight things a misbehaving agent might try instead.
   Each is sent to the ledger with the agent's credential and each is refused,
   with the ledger's own error.
4. **Owner seat.** Approve or reject what was held, change the policy.
5. **Privacy.** The same contracts, asked of each of the four nodes as each
   party. The counterparty's node never receives the policy.

## 3. The agent as a program, in the terminal

Open a terminal once the ledger is ready and a wallet exists:

```sh
export SENTRY_AGENT_TOKEN=$(python3 scripts/ledger_token.py agent agentbox)
node agent/sentry-agent.mjs status
node agent/sentry-agent.mjs request --amount 40 --to merchant
node agent/sentry-agent.mjs probe              # 6 of 6 refused, balance unchanged
python3 scripts/agent-node-check.py           # even the agent node's admin cannot act as the owner
```

The token is the agent's whole credential, valid for ten minutes, on its own
node only. Mint another with the same command when it expires.

## 4. Every claim, checked

```sh
./scripts/ci.sh
```

Stops the running ledger first if you started one (`pkill -f network.conf`),
then boots a clean one and checks every claim in the README, ending with
`Every claim held.` It takes about ten minutes.

## Start over

Stop the Codespace and start it again, or:

```sh
pkill -f demo.sh; pkill -f network.conf
nohup ./scripts/demo.sh > /tmp/sentry-demo.log 2>&1 &
```

All ledger state is in memory, so a restart is a clean ledger.
