"""Entrants (rosters of humans and agents) and agent tokens (RFC 001 §5, M2). Behind GYMHUB_ENV_TASKS=1.

An entrant is who competes: one human, one agent, or a team of any mix. A board user owns it (the
captain); the owner need not be a member (an agent-only entrant is owned by the human who runs it).
The leaderboard view (human, agent, human+agent, human-team, agent-team, hybrid-team) is derived from
the roster (contracts.roster_view), never stored. A session freezes the roster at start
(contracts.Entrant.snapshot), so later edits never change an attempt.

    entrants/{ent_...}     contracts.Entrant + member_uids (owner + human members, for array-contains
                           queries), invites [{id, hash, created_at, expires_at}], created_at, archived
    agent_tokens/{id}      uid (the owner), entrant_id, agent_id, name, hash, created_at, expires_at,
                           revoked. Token: ga_<id>_<secret>, shown once.

Without an entrant a user plays as themself: the virtual solo entrant `solo_<uid>` (never stored).

Humans join by invite: the owner makes a single-use code (7 days), the invitee signs in and accepts it.
Agents are declared by the owner (name, model, harness): self-declared, shown as such (threat model T16).
An agent acts only through an agent token: scoped to one entrant and one agent member, short-lived
(24 h by default, 7 days at most), and accepted only by the environment-task session routes (list
tasks, start, read, submit, cancel). Never for rosters, tokens, settings, gyms or anything else.
Removing the agent from the roster, archiving the entrant or revoking the token stops it within
CACHE_SECONDS.

Reads: a roster page is one query (array-contains on member_uids); an agent call is the token and its
entrant, each cached per instance for CACHE_SECONDS.
"""

from __future__ import annotations

import hashlib
import hmac
import re
import secrets
import threading
import time
from dataclasses import dataclass

from gymhub.envtasks import contracts
from gymhub.store import Store, new_id, now

MAX_ENTRANTS_PER_OWNER = 10
MAX_MEMBERS = 8
SWARM = "*"  # agent_id of a swarm token
MAX_PENDING_INVITES = 5
INVITE_SECONDS = 7 * 86400
MAX_TOKENS_PER_ENTRANT = 10
TOKEN_HOURS_DEFAULT = 24
TOKEN_HOURS_MAX = 7 * 24
CACHE_SECONDS = 30
NAME_MAX = 60
FIELD_MAX = 80

SOLO_PREFIX = "solo_"


class RosterError(ValueError):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status


def _hash(secret: str) -> str:
    return hashlib.sha256(secret.encode()).hexdigest()


def _clean(text, limit: int = FIELD_MAX) -> str:
    return re.sub(r"\s+", " ", str(text or "")).strip()[:limit]


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:40] or "agent"


# ---- entrants ---------------------------------------------------------------------------------------


def solo(uid: str, name: str) -> dict:
    """The entrant a user plays as when they pick none: themself alone. Never stored."""
    return {"entrant_id": SOLO_PREFIX + uid, "owner_uid": uid, "name": name or "me",
            "members": [{"kind": "human", "id": uid, "name": name, "model": "", "harness": "", "declared": True}],
            "member_uids": [uid], "solo": True}


def _entrant(doc: dict) -> contracts.Entrant:
    return contracts.Entrant.from_dict(doc)


def _member_uids(doc: dict) -> list[str]:
    uids = [doc["owner_uid"]] + [m["id"] for m in doc.get("members") or [] if m.get("kind") == "human"]
    return list(dict.fromkeys(uids))


def _save(store: Store, doc: dict) -> dict:
    doc = dict(doc)
    _entrant(doc)  # validates the roster
    doc["member_uids"] = _member_uids(doc)
    doc["updated_at"] = now()
    store.set("entrants", doc["entrant_id"], doc)
    _forget(doc["entrant_id"])
    return doc


def _agent(name: str, model: str = "", harness: str = "", taken: set | None = None) -> dict:
    name = _clean(name, NAME_MAX)
    if not name:
        raise RosterError(400, "An agent needs a name")
    agent_id, n = _slug(name), 2
    while taken and agent_id in taken:
        agent_id, n = f"{_slug(name)}-{n}", n + 1
    return contracts.Member(kind="agent", id=agent_id, name=name, model=_clean(model), harness=_clean(harness)).to_dict()


def _member_dict(member: dict) -> dict:
    out = dict(member)
    out.pop("schema", None)
    return out


def create(store: Store, uid: str, user_name: str, name: str, include_me: bool = True, agents: list | None = None) -> dict:
    name = _clean(name, NAME_MAX)
    if not name:
        raise RosterError(400, "Give the team a name")
    owned = [doc for _id, doc in store.where("entrants", "owner_uid", uid) if not doc.get("archived")]
    if len(owned) >= MAX_ENTRANTS_PER_OWNER:
        raise RosterError(429, f"At most {MAX_ENTRANTS_PER_OWNER} teams per person: archive one first")
    members: list[dict] = []
    if include_me:
        members.append({"kind": "human", "id": uid, "name": _clean(user_name, NAME_MAX), "model": "", "harness": "", "declared": True})
    for agent in agents or []:
        if not isinstance(agent, dict):
            raise RosterError(400, "agents: a list of {name, model, harness}")
        members.append({**_member_dict(_agent(agent.get("name", ""), agent.get("model", ""), agent.get("harness", ""),
                                              {m["id"] for m in members if m["kind"] == "agent"})), "sponsor_uid": uid})
    if not members:
        raise RosterError(400, "A team needs at least one member: you, or an agent")
    if len(members) > MAX_MEMBERS:
        raise RosterError(400, f"At most {MAX_MEMBERS} members")
    doc = {"entrant_id": "ent_" + new_id(), "owner_uid": uid, "name": name, "members": members,
           "invites": [], "created_at": now(), "archived": False}
    return _save(store, doc)


# The agent programs a person can pick with one click (the board's "Play with your agents"); the page's
# Connect snippets know each (static/envtasks.js ENV_CLIENTS). Any other agent is added on the Teams page.
QUICK_AGENTS = {"claude": "Claude Code", "codex": "Codex", "cursor": "Cursor", "opencode": "OpenCode", "sdk": "GymHub reference agent",
                "other": "Another MCP agent"}


def _setup(members: list[dict]) -> tuple:
    people = sorted(m["id"] for m in members if m.get("kind") == "human")
    agents = sorted((m.get("harness", ""), m.get("model", "")) for m in members if m.get("kind") == "agent")
    return tuple(people), tuple(agents)


def quick(store: Store, uid: str, user_name: str, picks: list, include_me: bool = True) -> dict:
    """The team for "you (or not) + these agents", made once and reused: picking the same agents again
    plays as the same team, so a week's standings and the agent board see one entrant per setup.
    `picks`: [{"kind": one of QUICK_AGENTS, "model": "...", "harness": "..." (kind "other" only)}] (model and harness
    optional, declared)."""
    if not isinstance(picks, list) or not picks:
        raise RosterError(400, "Pick at least one agent")
    agents, seen = [], set()
    for pick in picks:
        kind = str((pick or {}).get("kind", "")) if isinstance(pick, dict) else ""
        if kind not in QUICK_AGENTS:
            raise RosterError(400, f"agents: one of {', '.join(QUICK_AGENTS)}")
        if kind in seen:
            continue
        seen.add(kind)
        # "other": any MCP-speaking harness (OpenHands, Goose, aider via MCP...), named by the person (declared)
        label = (_clean(str(pick.get("harness") or ""), 40) if kind == "other" else "") or QUICK_AGENTS[kind]
        if kind == "opencode" and pick.get("seats") == 2 and include_me:
            agents.extend({"name": f"{label} {n}", "harness": label, "model": ""} for n in (1, 2))
        else:
            agents.append({"name": label, "harness": label, "model": _clean(str(pick.get("model") or ""))})
    want = (tuple([uid] if include_me else []), tuple(sorted((a["harness"], a["model"]) for a in agents)))
    for _id, doc in store.where("entrants", "owner_uid", uid):
        if not doc.get("archived") and _setup(doc.get("members") or []) == want:
            return doc
    names = ", ".join(a["name"].replace("GymHub reference agent", "reference agent") for a in agents)
    name = f"{_clean(user_name, 24) or 'Me'} + {names}" if include_me else f"{_clean(user_name, 24) or 'My'}'s agents: {names}"
    return create(store, uid, user_name, name[:NAME_MAX], include_me=include_me, agents=agents)


def get(store: Store, entrant_id: str) -> dict | None:
    if not entrant_id or entrant_id.startswith(SOLO_PREFIX):
        return None
    doc = store.get("entrants", entrant_id)
    return doc if doc and not doc.get("archived") else None


def mine(store: Store, uid: str) -> list[dict]:
    rows = [doc for _id, doc in store.where_contains("entrants", "member_uids", uid) if not doc.get("archived")]
    return sorted(rows, key=lambda doc: doc.get("created_at", 0))


def can_see(doc: dict, uid: str) -> bool:
    return uid in (doc.get("member_uids") or _member_uids(doc))


def _owned(store: Store, entrant_id: str, uid: str, is_admin: bool = False) -> dict:
    doc = get(store, entrant_id)
    if not doc or not can_see(doc, uid) and not is_admin:
        raise RosterError(404, "No such team")
    if doc["owner_uid"] != uid and not is_admin:
        raise RosterError(403, "Only the team's owner can change it")
    return doc


def rename(store: Store, entrant_id: str, uid: str, name: str) -> dict:
    doc = _owned(store, entrant_id, uid)
    name = _clean(name, NAME_MAX)
    if not name:
        raise RosterError(400, "Give the team a name")
    return _save(store, {**doc, "name": name})


def sponsor(member: dict, doc: dict) -> str:
    """Who brought an agent to the team: the person who runs it, on their own machine and their own model
    key, and the only one who can make its tokens. Agents added before sponsors existed: the owner."""
    return member.get("sponsor_uid") or doc.get("owner_uid", "")


def add_agent(store: Store, entrant_id: str, uid: str, name: str, model: str = "", harness: str = "") -> dict:
    """Any human member brings their own agent (bring your own agent: GymHub never holds its model key);
    they sponsor it, so its tokens act for them, not for the team's owner."""
    doc = get(store, entrant_id)
    if not doc or doc.get("archived") or not can_see(doc, uid):
        raise RosterError(404, "No such team, or you are not on it")
    if doc.get("solo"):
        raise RosterError(400, "Make a team to add an agent")
    if len(doc["members"]) >= MAX_MEMBERS:
        raise RosterError(400, f"At most {MAX_MEMBERS} members")
    agent = {**_member_dict(_agent(name, model, harness, {m["id"] for m in doc["members"] if m["kind"] == "agent"})), "sponsor_uid": uid}
    return _save(store, {**doc, "members": doc["members"] + [agent]})


def remove_member(store: Store, entrant_id: str, uid: str, kind: str, member_id: str) -> dict:
    """The owner removes anyone but themself (archive the team instead); a human member may leave, and
    takes the agents they sponsor with them; a sponsor may remove their own agent."""
    doc = get(store, entrant_id)
    if not doc or not can_see(doc, uid):
        raise RosterError(404, "No such team")
    leaving = kind == "human" and member_id == uid
    own_agent = kind == "agent" and any(m["kind"] == "agent" and m["id"] == member_id and sponsor(m, doc) == uid for m in doc["members"])
    if doc["owner_uid"] != uid and not leaving and not own_agent:
        raise RosterError(403, "Only the team's owner can remove members")
    if leaving and doc["owner_uid"] == uid and kind == "human":
        if not any(m for m in doc["members"] if not (m["kind"] == "human" and m["id"] == uid)):
            raise RosterError(400, "You are the last member: archive the team instead")
    members = [m for m in doc["members"] if not (m["kind"] == kind and m["id"] == member_id)]
    if len(members) == len(doc["members"]):
        raise RosterError(404, "No such member")
    if kind == "human":  # a person's agents leave with them (theirs to run, not the team's)
        members = [m for m in members if not (m["kind"] == "agent" and sponsor(m, doc) == member_id)]
    if not members:
        raise RosterError(400, "A team needs at least one member: archive it instead")
    saved = _save(store, {**doc, "members": members})
    kept = {m["id"] for m in members if m["kind"] == "agent"}
    for token_id, token in store.where("agent_tokens", "entrant_id", entrant_id):
        if token.get("agent_id") not in kept and not token.get("revoked"):
            store.set("agent_tokens", token_id, {"revoked": True}, merge=True)
            _forget_token(token_id)
    return saved


def archive(store: Store, entrant_id: str, uid: str, is_admin: bool = False) -> None:
    doc = _owned(store, entrant_id, uid, is_admin)
    store.set("entrants", entrant_id, {"archived": True, "updated_at": now()}, merge=True)
    _forget(entrant_id)
    for token_id, token in store.where("agent_tokens", "entrant_id", doc["entrant_id"]):
        if not token.get("revoked"):
            store.set("agent_tokens", token_id, {"revoked": True}, merge=True)
            _forget_token(token_id)


# ---- invites (humans join by a single-use code) -------------------------------------------------------


def invite(store: Store, entrant_id: str, uid: str) -> dict:
    doc = _owned(store, entrant_id, uid)
    at = now()
    pending = [i for i in doc.get("invites") or [] if i.get("expires_at", 0) > at]
    if len(pending) >= MAX_PENDING_INVITES:
        raise RosterError(429, f"At most {MAX_PENDING_INVITES} open invites: cancel one first")
    if len(doc["members"]) + len(pending) >= MAX_MEMBERS:
        raise RosterError(400, f"At most {MAX_MEMBERS} members, counting open invites")
    invite_id, secret = secrets.token_hex(4), secrets.token_urlsafe(18)
    pending.append({"id": invite_id, "hash": _hash(secret), "created_at": at, "expires_at": at + INVITE_SECONDS})
    _save(store, {**doc, "invites": pending})
    return {"id": invite_id, "code": f"{entrant_id}.{invite_id}.{secret}", "expires_at": at + INVITE_SECONDS}


def cancel_invite(store: Store, entrant_id: str, uid: str, invite_id: str) -> dict:
    doc = _owned(store, entrant_id, uid)
    return _save(store, {**doc, "invites": [i for i in doc.get("invites") or [] if i.get("id") != invite_id]})


def join(store: Store, code: str, uid: str, user_name: str) -> dict:
    """Accept an invite: the signed-in user becomes a human member. The code works once."""
    parts = str(code or "").strip().split(".", 2)
    if len(parts) != 3:
        raise RosterError(400, "That is not an invite code")
    entrant_id, invite_id, secret = parts
    failure = RosterError(404, "This invite is not valid (used, cancelled or expired)")

    def apply(doc):
        if not doc or doc.get("archived"):
            raise failure
        at = now()
        match = next((i for i in doc.get("invites") or [] if i.get("id") == invite_id), None)
        if not match or match.get("expires_at", 0) <= at or not hmac.compare_digest(match["hash"], _hash(secret)):
            raise failure
        invites = [i for i in doc["invites"] if i.get("id") != invite_id]
        members = list(doc["members"])
        if not any(m["kind"] == "human" and m["id"] == uid for m in members):
            if len(members) >= MAX_MEMBERS:
                raise RosterError(400, f"The team is full ({MAX_MEMBERS} members)")
            members.append({"kind": "human", "id": uid, "name": _clean(user_name, NAME_MAX), "model": "", "harness": "", "declared": True})
        out = {**doc, "members": members, "invites": invites, "updated_at": at}
        out["member_uids"] = _member_uids(out)
        _entrant(out)
        return out

    doc = store.transact("entrants", entrant_id, apply)
    _forget(entrant_id)
    return doc


# ---- what other people see ----------------------------------------------------------------------------


def public_roster(snapshot: dict) -> dict:
    """A roster for standings and anyone outside the team: counts, the team name and the declared agents.
    No uids, emails or human names (a person shows up by name only through the team name they chose)."""
    members = snapshot.get("members") or []
    humans = sum(1 for m in members if m.get("kind") == "human")
    agents = [m for m in members if m.get("kind") == "agent"]
    return {"name": snapshot.get("name", ""), "view": contracts.roster_view(humans, len(agents)) if members else "",
            "humans": humans, "agents": len(agents),
            "agents_detail": [{"name": a.get("name", ""), "model": a.get("model", ""), "harness": a.get("harness", ""),
                               "declared": bool(a.get("declared", True))} for a in agents]}


def team_view(store: Store, doc: dict, uid: str) -> dict:
    """The roster as its members see it: each agent says whether you sponsor it (and so make its tokens).
    The owner also sees open invites; everyone sees the live tokens of the agents they sponsor (the
    owner: all of them, to revoke)."""
    at = now()
    out = {key: doc.get(key) for key in ("entrant_id", "owner_uid", "name", "created_at")}
    out["members"] = [{**{k: m.get(k) for k in ("kind", "id", "name", "model", "harness", "declared")},
                       **({"yours": sponsor(m, doc) == uid} if m.get("kind") == "agent" else {})} for m in doc["members"]]
    out["view"] = _entrant(doc).view()
    out["is_owner"] = doc["owner_uid"] == uid
    out["solo"] = bool(doc.get("solo"))
    if out["is_owner"] and not doc.get("solo"):
        out["invites"] = [{"id": i["id"], "expires_at": i["expires_at"]} for i in doc.get("invites") or [] if i.get("expires_at", 0) > at]
    if not doc.get("solo"):
        out["tokens"] = sorted(({"id": token_id, **{k: t.get(k) for k in ("agent_id", "name", "created_at", "expires_at")},
                                 "yours": t.get("uid") == uid}
                                for token_id, t in store.where("agent_tokens", "entrant_id", doc["entrant_id"])
                                if not t.get("revoked") and t.get("expires_at", 0) > at and (out["is_owner"] or t.get("uid") == uid)),
                               key=lambda t: -t["created_at"])
    return out


# ---- agent tokens -------------------------------------------------------------------------------------


def new_token(store: Store, entrant_id: str, uid: str, agent_id: str, name: str = "", hours: float | None = None,
              session_id: str = "") -> dict:
    """Only the agent's sponsor makes its tokens: the token acts as them (their right to run code, their
    quotas) and runs on their machine with their model key, which GymHub never sees."""
    doc = get(store, entrant_id)
    if not doc or doc.get("archived") or not can_see(doc, uid):
        raise RosterError(404, "No such team")
    if agent_id == SWARM:  # one token for every agent this person brought, in one attempt (the MCP link names the seat)
        if not session_id:
            raise RosterError(400, "A swarm token is for one attempt: name it")
        if not any(m["kind"] == "agent" and sponsor(m, doc) == uid for m in doc["members"]):
            raise RosterError(404, "You have no agents in this team: add them first")
    else:
        agent = next((m for m in doc["members"] if m["kind"] == "agent" and m["id"] == agent_id), None)
        if not agent:
            raise RosterError(404, "No such agent in this team: add it first")
        if sponsor(agent, doc) != uid:
            raise RosterError(403, "Only the person who added this agent can make its tokens: add your own agent")
    hours = TOKEN_HOURS_DEFAULT if hours in (None, "", 0) else float(hours)
    if not 0 < hours <= TOKEN_HOURS_MAX:
        raise RosterError(400, f"A token lasts at most {TOKEN_HOURS_MAX} hours")
    at = now()
    if session_id:  # connecting the same agent to the same attempt again replaces its earlier token
        for token_id, t in store.where("agent_tokens", "entrant_id", entrant_id):
            if (t.get("session_id"), t.get("agent_id"), t.get("uid")) == (session_id, agent_id, uid) and not t.get("revoked"):
                store.set("agent_tokens", token_id, {"revoked": True}, merge=True)
                _forget_token(token_id)
    live = [1 for _id, t in store.where("agent_tokens", "entrant_id", entrant_id) if not t.get("revoked") and t.get("expires_at", 0) > at]
    if len(live) >= MAX_TOKENS_PER_ENTRANT:
        raise RosterError(429, f"At most {MAX_TOKENS_PER_ENTRANT} live agent tokens per team: revoke one first")
    if session_id:  # a token for one attempt only (the MCP link of that attempt): it opens nothing else
        session = store.get("sessions", session_id)
        if not session or session.get("entrant_id") != entrant_id:
            raise RosterError(404, "No such attempt of this team")
    token_id, secret = secrets.token_hex(8), secrets.token_urlsafe(24)
    store.set("agent_tokens", token_id, {"uid": uid, "entrant_id": entrant_id, "agent_id": agent_id, "session_id": session_id,
                                         "name": _clean(name) or agent_id, "hash": _hash(secret), "created_at": at,
                                         "expires_at": at + hours * 3600, "revoked": False})
    return {"id": token_id, "token": f"ga_{token_id}_{secret}", "expires_at": at + hours * 3600, "agent_id": agent_id}


def revoke_token(store: Store, token_id: str, uid: str, is_admin: bool = False) -> None:
    """The token's maker (the agent's sponsor), the team's owner, or an admin."""
    doc = store.get("agent_tokens", token_id)
    team = (get(store, doc["entrant_id"]) or {}) if doc else {}
    if not doc or (doc.get("uid") != uid and team.get("owner_uid") != uid and not is_admin):
        raise RosterError(404, "No such token")
    store.set("agent_tokens", token_id, {"revoked": True}, merge=True)
    _forget_token(token_id)


_cache: dict[tuple[int, str, str], tuple[float, dict | None]] = {}
_cache_lock = threading.Lock()


def _cached(store: Store, collection: str, doc_id: str) -> dict | None:
    key = (id(store), collection, doc_id)
    with _cache_lock:
        hit = _cache.get(key)
        if hit and time.monotonic() - hit[0] < CACHE_SECONDS:
            return hit[1]
    doc = store.get(collection, doc_id)
    with _cache_lock:
        if len(_cache) > 2000:
            _cache.clear()
        _cache[key] = (time.monotonic(), doc)
    return doc


def _drop(collection: str, doc_id: str) -> None:
    with _cache_lock:
        for key in [key for key in _cache if key[1:] == (collection, doc_id)]:
            _cache.pop(key, None)


def _forget(entrant_id: str) -> None:
    _drop("entrants", entrant_id)


def _forget_token(token_id: str) -> None:
    _drop("agent_tokens", token_id)


@dataclass
class Agent:
    """Who an agent token speaks for."""

    token_id: str
    entrant_id: str
    member: dict  # the agent's roster entry
    owner_uid: str
    session_id: str = ""  # set: the token works for this attempt only
    swarm: bool = False  # speaks for every agent its sponsor brought to that attempt; each call names its seat


def token_agent(store: Store, token: str) -> Agent:
    """The agent behind a ga_ token, or RosterError(401)."""
    parts = token.split("_", 2)  # ga_<hex id>_<secret>; the secret may contain "_"
    if len(parts) != 3 or parts[0] != "ga":
        raise RosterError(401, "Malformed agent token")
    doc = _cached(store, "agent_tokens", parts[1])
    if not doc or doc.get("revoked") or not hmac.compare_digest(doc.get("hash", ""), _hash(parts[2])):
        raise RosterError(401, "This agent token is not valid (revoked or wrong)")
    if doc.get("expires_at", 0) <= now():
        raise RosterError(401, "This agent token has expired: make a new one on the Teams page")
    entrant = _cached(store, "entrants", doc["entrant_id"])
    if not entrant or entrant.get("archived"):
        raise RosterError(401, "This agent's team was archived")
    if doc["agent_id"] == SWARM:  # the seat is named per call (mcp.py), among this sponsor's agents on the attempt
        return Agent(token_id=parts[1], entrant_id=doc["entrant_id"], member={"id": SWARM, "kind": "agent",
                            "seats": [m["id"] for m in entrant.get("members") or []
                                      if m.get("kind") == "agent" and sponsor(m, entrant) == doc["uid"]]}, owner_uid=doc["uid"],
                     session_id=str(doc.get("session_id") or ""), swarm=True)
    member = next((m for m in entrant.get("members") or [] if m.get("kind") == "agent" and m.get("id") == doc["agent_id"]), None)
    if not member or sponsor(member, entrant) != doc["uid"]:
        raise RosterError(401, "This agent is no longer on the team")
    return Agent(token_id=parts[1], entrant_id=doc["entrant_id"], member=member, owner_uid=doc["uid"],
                 session_id=str(doc.get("session_id") or ""))
