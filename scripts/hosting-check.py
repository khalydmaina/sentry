import json, urllib.request, uuid
from ledger_token import auth_headers
W, C, A = "http://localhost:6864", "http://localhost:7864", "http://localhost:9864"
def call(base, m, p, b=None):
    d = json.dumps(b).encode() if b is not None else None
    r = urllib.request.Request(base+p, data=d, method=m, headers={**({"Content-Type":"application/json"} if d else {}), **auth_headers(b, p, base)})
    try: return json.loads(urllib.request.urlopen(r, timeout=30).read() or "null")
    except urllib.error.HTTPError as e: raise SystemExit(f"{m} {base}{p} -> {e.code}\n{e.read().decode()[:300]}")
party = lambda b,u: call(b,"GET",f"/v2/users/{u}")["user"]["primaryParty"]
owner, agent = party(W,"owner"), party(A,"agent")
bank, merchant = party(C,"bank"), party(C,"merchant")

def submit(base, user, p, cmd):
    return call(base,"POST","/v2/commands/submit-and-wait-for-transaction",
        {"commands":{"commands":[cmd],"commandId":str(uuid.uuid4()),"userId":user,"actAs":[p]}})["transaction"]

tx = submit(C,"bank",bank,{"CreateCommand":{"templateId":"#sentry:Wallet.Holding:WalletHolding",
    "createArguments":{"issuer":bank,"owner":owner,"agent":agent,"amount":"1000.0000000000"}}})
holding = next(e["CreatedEvent"]["contractId"] for e in tx["events"] if e.get("CreatedEvent"))
print("bank minted on pebblebox")

tx = submit(W,"owner",owner,{"CreateCommand":{"templateId":"#sentry:Wallet.Policy:WalletPolicy",
    "createArguments":{"owner":owner,"agent":agent,"issuer":bank,"holding":holding,
    "perTxCap":"200.0000000000","dailyCap":"300.0000000000","allowedCounterparties":[merchant],
    "autoApproveThreshold":"50.0000000000","windowLength":{"microseconds":"86400000000"},"recentSpends":[],
    "maxHeldPerWindow":"5","recentHeld":[]}}})
print("owner signed the policy on sandbox")

def acs(base, p):
    end = call(base,"GET","/v2/state/ledger-end")["offset"]
    rows = call(base,"POST","/v2/state/active-contracts",{"eventFormat":{"filtersByParty":{p:{"cumulative":[
        {"identifierFilter":{"WildcardFilter":{"value":{"includeCreatedEventBlob":False}}}}]}},"verbose":True},
        "activeAtOffset":end})
    names=[r["contractEntry"]["JsActiveContract"]["createdEvent"]["templateId"].split(":")[-1]
           for r in rows if r.get("contractEntry",{}).get("JsActiveContract")]
    return sorted(names)

print()
print("owner, asked of sandbox   (hosts owner):", acs(W, owner))
print("owner, asked of sidebox   (hosts owner):", acs("http://localhost:8864", owner))
print("owner, asked of pebblebox (does not)   :", acs(C, owner))
# agentbox does not host the owner, but it hosts the agent, an observer on the
# holding and the policy, so it stores those two and only those two: the
# owner's governance rules, which the agent is not party to, never reach it.
# That agentbox cannot submit for the owner is agent-node-check.py's job.
print("owner, asked of agentbox  (via agent)   :", acs(A, owner))
print("agent, asked of agentbox               :", acs(A, agent))
print("bank,  asked of pebblebox              :", acs(C, bank))
print("merchant, asked of pebblebox           :", acs(C, merchant))
