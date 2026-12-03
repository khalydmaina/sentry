#!/usr/bin/env python3
"""Mint a ledger access token for one ledger user.

    python3 scripts/ledger_token.py agent          # prints a JWT for the `agent` user
    python3 scripts/ledger_token.py participant_admin

The participants run with JWT auth turned on (see scripts/three-node.conf), so
every Ledger API and JSON API call needs a token, and the participant grants
exactly the rights its user management holds for the token's user. The
`agent` user holds CanActAs(agent) and nothing else, so the agent's token
cannot submit as the owner however the command is written.

Local and CI only. The tokens are HS256, signed with the secret that
scripts/ledger.sh generates fresh for every run into .ledger/secret, which is
never committed. A real deployment uses RS256 or ES256 tokens from an identity
provider, and the owner never shares a key the agent could sign with.
"""
import base64, hashlib, hmac, json, os, sys, time, urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SECRET_FILE = os.path.join(ROOT, ".ledger", "secret")


def secret() -> bytes:
    env = os.environ.get("SENTRY_LEDGER_SECRET")
    if env:
        return env.encode()
    try:
        with open(SECRET_FILE, "rb") as f:
            return f.read().strip()
    except FileNotFoundError:
        raise SystemExit(f"No ledger secret at {SECRET_FILE}. Start the ledger with scripts/ledger.sh first.")


def b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def mint(user: str, ttl_seconds: int = 600) -> str:
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {"sub": user, "scope": "daml_ledger_api", "exp": int(time.time()) + ttl_seconds}
    signing_input = b64(json.dumps(header, separators=(",", ":")).encode()) + "." + b64(
        json.dumps(payload, separators=(",", ":")).encode()
    )
    sig = hmac.new(secret(), signing_input.encode(), hashlib.sha256).digest()
    return signing_input + "." + b64(sig)


# Reads that are not on behalf of one user (the privacy matrix, user lookups)
# go out as this user. ledger.sh gives it CanReadAsAnyParty and nothing that
# can submit.
READER = os.environ.get("SENTRY_READER_USER", "reader")


def auth_headers(body=None, path="") -> dict:
    """The Authorization header for one JSON API call.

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
    return {"Authorization": "Bearer " + mint(user or READER)}


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: ledger_token.py <ledger user>")
    print(mint(sys.argv[1]))
