"""Member credentials: how a bearer token maps to the hash stored in `members.token_hash`.

Shared by the server's routes (pool/server.py) and the internal ledger access layer
(pool/execution_access.py), so both authenticate a member token the same way.
"""

import hashlib

MEMBER_PREFIX = "pm_"  # member tokens; machine tokens start with pa_
MAX_TOKEN = 512  # far longer than any token the server issues; longer input is not a token


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def member_token_hash(token) -> str | None:
    """The stored hash a member token would have, or None if `token` cannot be a member token."""
    if type(token) is not str or not token.startswith(MEMBER_PREFIX) or len(token) > MAX_TOKEN:
        return None
    try:
        return token_hash(token)
    except UnicodeEncodeError:  # lone surrogates: not a token the server issued
        return None
