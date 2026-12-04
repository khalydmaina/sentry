#!/usr/bin/env python3
"""Mint a ledger access token for one ledger user on one participant.

    python3 scripts/ledger_token.py agent agentbox     # the agent's token, on its own node
    python3 scripts/ledger_token.py participant_admin sandbox

The participants run with JWT auth turned on (see scripts/network.conf), so
every Ledger API and JSON API call needs a token, and the participant grants
exactly the rights its user management holds for the token's user. The
`agent` user exists only on agentbox and holds CanActAs(agent) there, so the
agent's token cannot submit as the owner on any node: agentbox does not host
the owner, and the other nodes do not accept agentbox's tokens.

Local and CI only. Each node has its own HS256 secret, which scripts/ledger.sh
generates fresh for every run into .ledger/secret-<node> and which is never
committed. A real deployment uses RS256 or ES256 tokens from an identity
provider, and the owner never holds a key the agent could sign with.
"""
import base64, hashlib, hmac, json, os, sys, time, urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUN = os.path.join(ROOT, ".ledger")

# JSON API port -> participant name, for callers that know only a base URL.
NODE_OF_PORT = {"6864": "sandbox", "7864": "pebblebox", "8864": "sidebox", "9864": "agentbox"}
NODES = tuple(NODE_OF_PORT.values())


def node_of(base: str) -> str:
    port = urllib.parse.urlparse(base).port
    try:
        return NODE_OF_PORT[str(port)]
    except KeyError:
        raise SystemExit(f"No participant known at {base}")


def secret(node: str) -> bytes:
    path = os.path.join(RUN, f"secret-{node}")
    try:
        with open(path, "rb") as f:
            return f.read().strip()
    except FileNotFoundError:
        raise SystemExit(f"No ledger secret at {path}. Start the ledger with scripts/ledger.sh first.")


def b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def mint(user: str, node: str = "sandbox", ttl_seconds: int = 600) -> str:
    """Participants refuse tokens that outlive max-token-life (15m), so keep them short."""
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {"sub": user, "scope": "daml_ledger_api", "exp": int(time.time()) + ttl_seconds}
    signing_input = b64(json.dumps(header, separators=(",", ":")).encode()) + "." + b64(
        json.dumps(payload, separators=(",", ":")).encode()
    )
    sig = hmac.new(secret(node), signing_input.encode(), hashlib.sha256).digest()
    return signing_input + "." + b64(sig)


# Reads that are not on behalf of one user (the privacy matrix, active
# contracts) go out as this user. ledger.sh gives it CanReadAsAnyParty on every
# node and nothing that can submit.
READER = os.environ.get("SENTRY_READER_USER", "reader")


def auth_headers(body=None, path="", base="http://localhost:6864") -> dict:
    """The Authorization header for one JSON API call to the node at `base`.

    A command is sent with the token of the user it names in userId, so the
    participant checks that user's rights against actAs. A user record is
    read with that user's own token, since only an admin may read another
    user's. Everything else is a read and goes out as READER.
    """
    user = None
    if isinstance(body, dict) and isinstance(body.get("commands"), dict):
        user = body["commands"].get("userId")
    elif path.startswith("/v2/users/") and path.count("/") == 3:
        user = urllib.parse.unquote(path.rsplit("/", 1)[1])
    return {"Authorization": "Bearer " + mint(user or READER, node_of(base))}


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3) or (len(sys.argv) == 3 and sys.argv[2] not in NODES):
        raise SystemExit(f"usage: ledger_token.py <ledger user> [{'|'.join(NODES)}]   (default sandbox)")
    print(mint(sys.argv[1], sys.argv[2] if len(sys.argv) == 3 else "sandbox"))
