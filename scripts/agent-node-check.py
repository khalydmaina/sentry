#!/usr/bin/env python3
"""What a compromised agent node can do to the owner: nothing.

probe tests the agent's token. This tests the node the agent runs on, taken
over completely. With participant_admin on agentbox, the attacker gives the
agent's user CanActAs for the owner's party, the strongest right that node can
grant, and then submits a transfer of the owner's holding as the owner.

It fails, and not because of anything in this repository's code: agentbox does
not host the owner party, so the synchronizer has no confirmation from that
node it would accept on the owner's behalf. Its tokens are also worthless on
the nodes that do host the owner, because each node signs with its own secret.

Run against a ledger started by scripts/ledger.sh, with a wallet created
(scripts/hosting-check.py). Exits 0 if the owner's balance is untouched.
"""
import json
import sys
import urllib.error
import urllib.request
import uuid

from ledger_token import mint

AGENTBOX = "http://localhost:9864"
SANDBOX = "http://localhost:6864"


def call(base, method, path, body=None, user="reader", node="agentbox"):
    data = json.dumps(body).encode() if body is not None else None
    headers = {"Authorization": "Bearer " + mint(user, node)}
    if data:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(base + path, data=data, method=method, headers=headers)
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read() or "null")


def contracts(base, node, party, suffix):
    end = call(base, "GET", "/v2/state/ledger-end", node=node)["offset"]
    rows = call(base, "POST", "/v2/state/active-contracts", {
        "eventFormat": {"filtersByParty": {party: {"cumulative": [
            {"identifierFilter": {"WildcardFilter": {"value": {"includeCreatedEventBlob": False}}}}]}}, "verbose": True},
        "activeAtOffset": end}, node=node)
    events = [r["contractEntry"]["JsActiveContract"]["createdEvent"]
              for r in rows if (r.get("contractEntry") or {}).get("JsActiveContract")]
    return [e for e in events if e["templateId"].endswith(suffix)]


def reason(err):
    body = err.read().decode()
    try:
        j = json.loads(body)
    except ValueError:
        return f"HTTP {err.code}"
    if j.get("code") == "NA":
        return {7: "PERMISSION_DENIED", 16: "UNAUTHENTICATED"}.get(j.get("grpcCodeValue"), f"HTTP {err.code}")
    return f"{j.get('code')}: {j.get('cause', '')[:140]}"


def main():
    agent = call(AGENTBOX, "GET", "/v2/users/agent", user="agent")["user"]["primaryParty"]
    policy = contracts(AGENTBOX, "agentbox", agent, "WalletPolicy")
    if not policy:
        sys.exit("No WalletPolicy reaches the agent. Create a wallet first, e.g. scripts/hosting-check.py.")
    owner, holding = policy[0]["createArgument"]["owner"], policy[0]["createArgument"]["holding"]

    def owner_balance():
        rows = contracts(SANDBOX, "sandbox", owner, "WalletHolding")
        return sum(float(e["createArgument"]["amount"]) for e in rows if e["createArgument"]["owner"] == owner)

    before = owner_balance()
    print("Taking over agentbox, the agent's own node, as participant_admin.")
    print(f"  owner balance before          {before:.2f}")

    try:
        call(AGENTBOX, "POST", "/v2/users/agent/rights", {
            "userId": "agent", "identityProviderId": "",
            "rights": [{"kind": {"CanActAs": {"value": {"party": owner}}}}]}, user="participant_admin")
        print("  grant agent CanActAs(owner)   GRANTED by agentbox's admin")
    except urllib.error.HTTPError as e:
        print(f"  grant agent CanActAs(owner)   refused: {reason(e)}")

    refused = 0
    try:
        call(AGENTBOX, "POST", "/v2/commands/submit-and-wait-for-transaction", {"commands": {
            "commands": [{"ExerciseCommand": {"templateId": "#sentry:Wallet.Holding:WalletHolding", "contractId": holding,
                                              "choice": "Transfer", "choiceArgument": {"to": agent, "qty": "10.0000000000"}}}],
            "commandId": str(uuid.uuid4()), "userId": "agent", "actAs": [owner]}}, user="agent")
        print("  submit as the owner on agentbox  ALLOWED   <- this should not happen")
    except urllib.error.HTTPError as e:
        refused += 1
        print(f"  submit as the owner on agentbox  REFUSED  {reason(e)}")

    # A token from agentbox, presented to a node that does host the owner.
    try:
        req = urllib.request.Request(SANDBOX + "/v2/users/agent", headers={"Authorization": "Bearer " + mint("participant_admin", "agentbox")})
        urllib.request.urlopen(req, timeout=30).read()
        print("  agentbox admin token on sandbox  ACCEPTED  <- this should not happen")
    except urllib.error.HTTPError as e:
        refused += 1
        print(f"  agentbox admin token on sandbox  REFUSED  {reason(e)}")

    after = owner_balance()
    print(f"  owner balance after           {after:.2f}")
    ok = refused == 2 and after == before
    print("A compromised agent node cannot act as the owner." if ok else "The owner was reachable from the agent's node.")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
