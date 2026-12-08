"""The board's roster API and agent identity (RFC 001 §5, M2). Included by routes.py, so mounted only
with GYMHUB_ENV_TASKS=1. The rules are in rosters.py.

    GET    /api/env/entrants                         the teams you are on (and you alone, `solo_<uid>`)
    POST   /api/env/entrants                         {name, include_me, agents: [{name, model, harness}]}
    GET    /api/env/entrants/{id}                    a team (owner: also open invites and agent tokens)
    PATCH  /api/env/entrants/{id}                    {name}                                    (owner)
    DELETE /api/env/entrants/{id}                    archive it; its agent tokens stop          (owner)
    POST   /api/env/entrants/{id}/agents             {name, model, harness}: declare an agent   (owner)
    DELETE /api/env/entrants/{id}/members/{kind}/{member_id}   remove (owner) or leave (yourself)
    POST   /api/env/entrants/{id}/invites            a single-use code for a person, 7 days     (owner)
    DELETE /api/env/entrants/{id}/invites/{invite}                                              (owner)
    POST   /api/env/join                             {code}: join a team as yourself
    POST   /api/env/entrants/{id}/agent-tokens       {agent_id, name, hours}: ga_... shown once (owner)
    DELETE /api/env/agent-tokens/{id}                                                           (owner)
    GET    /api/env/whoami                           who this request acts as (people and agents)

Roster routes take a signed-in user or a personal API token (gp_), never an agent token (ga_).
"""

from __future__ import annotations

import os

from dataclasses import dataclass

from fastapi import APIRouter, Depends, HTTPException, Request

from gymhub.board.auth import User, load_user, publisher
from gymhub import envtasks
from gymhub.envtasks import rosters

router = APIRouter()


def _store():
    from gymhub.board import app

    return app.store


@dataclass
class Principal:
    """Who a request acts as: a person (`agent` None), or an agent for its team (`user` is the team's
    owner, who is accountable for its runs)."""

    user: User
    agent: rosters.Agent | None = None

    @property
    def started_by(self) -> dict:
        return {"kind": "agent", "id": self.agent.member["id"]} if self.agent else {"kind": "human", "id": self.user.uid}


def principal(request: Request) -> Principal:
    """A person (cookie or gp_ token) or an agent (Authorization: Bearer ga_...)."""
    from gymhub.board.auth import _user_from

    header = request.headers.get("authorization", "")
    if header.startswith("Bearer ga_"):
        try:
            agent = rosters.token_agent(_store(), header.removeprefix("Bearer ").strip())
        except rosters.RosterError as exc:
            raise HTTPException(exc.status, str(exc)) from None
        if agent.session_id and f"/{agent.session_id}" not in request.url.path.rstrip("/") + "/":
            raise HTTPException(403, "This token works for one attempt only")
        if agent.swarm and not request.url.path.startswith(f"/api/env/mcp/{agent.session_id}"):
            raise HTTPException(403, "A swarm token works only on its attempt's MCP link")
        owner = load_user(agent.owner_uid)
        if not owner or owner.get("status") != "active":
            raise HTTPException(401, "The owner of this agent's team is disabled")
        user = _user_from(agent.owner_uid, owner)
        _pilot_gate(user, owner)  # a token works only while its owner may use environment tasks
        return Principal(user=user, agent=agent)
    return Principal(user=_pilot_gate(publisher(request)))


def _pilot_gate(user: User, doc: dict | None = None) -> User:
    """GYMHUB_ENV_TASKS=pilot: only admins and pilot members get past (envtasks.allowed)."""
    if not envtasks.allowed(user, doc):
        raise HTTPException(403, envtasks.PILOT_ONLY)
    return user


def _person(request: Request) -> User:
    if request.headers.get("authorization", "").startswith("Bearer ga_"):
        raise HTTPException(403, "Agent tokens can only start, submit and read sessions")
    return _pilot_gate(publisher(request))


def _call(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except rosters.RosterError as exc:
        raise HTTPException(exc.status, str(exc)) from None


def _name(user: User) -> str:
    return user.name or (user.email or "").split("@")[0]


@router.get("/api/env/whoami")
def whoami(who: Principal = Depends(principal)):
    if who.agent:
        team = rosters.get(_store(), who.agent.entrant_id) or {}
        return {"kind": "agent", "agent": {k: who.agent.member.get(k) for k in ("id", "name", "model", "harness")},
                "entrant_id": who.agent.entrant_id, "team": team.get("name", "")}
    return {"kind": "human", "uid": who.user.uid, "name": _name(who.user)}


@router.get("/api/env/entrants")
def list_entrants(user: User = Depends(_person)):
    store = _store()
    teams = [rosters.team_view(store, rosters.solo(user.uid, _name(user)), user.uid)]
    teams += [rosters.team_view(store, doc, user.uid) for doc in rosters.mine(store, user.uid)]
    return {"entrants": teams}


@router.post("/api/env/entrants")
async def create_entrant(request: Request, user: User = Depends(_person)):
    body = await request.json()
    store = _store()
    doc = _call(rosters.create, store, user.uid, _name(user), body.get("name", ""),
                include_me=bool(body.get("include_me", True)), agents=body.get("agents") or [])
    return {"entrant": rosters.team_view(store, doc, user.uid)}


@router.post("/api/env/entrants/quick")
async def quick_entrant(request: Request, user: User = Depends(_person)):
    """One click: the team of you (or only your agents) and the agent programs you picked, reused if you have it."""
    body = await request.json()
    store = _store()
    doc = _call(rosters.quick, store, user.uid, _name(user), body.get("agents") or [], include_me=bool(body.get("include_me", True)))
    return {"entrant": rosters.team_view(store, doc, user.uid)}


@router.get("/api/env/entrants/{entrant_id}")
def get_entrant(entrant_id: str, user: User = Depends(_person)):
    store = _store()
    if entrant_id == rosters.SOLO_PREFIX + user.uid:
        return {"entrant": rosters.team_view(store, rosters.solo(user.uid, _name(user)), user.uid)}
    doc = rosters.get(store, entrant_id)
    if not doc or not (rosters.can_see(doc, user.uid) or user.is_admin):
        raise HTTPException(404, "No such team")
    return {"entrant": rosters.team_view(store, doc, user.uid)}


@router.patch("/api/env/entrants/{entrant_id}")
async def rename_entrant(entrant_id: str, request: Request, user: User = Depends(_person)):
    body = await request.json()
    store = _store()
    return {"entrant": rosters.team_view(store, _call(rosters.rename, store, entrant_id, user.uid, body.get("name", "")), user.uid)}


@router.delete("/api/env/entrants/{entrant_id}")
def archive_entrant(entrant_id: str, user: User = Depends(_person)):
    _call(rosters.archive, _store(), entrant_id, user.uid, user.is_admin)
    return {"ok": True}


@router.post("/api/env/entrants/{entrant_id}/agents")
async def add_agent(entrant_id: str, request: Request, user: User = Depends(_person)):
    body = await request.json()
    store = _store()
    doc = _call(rosters.add_agent, store, entrant_id, user.uid, body.get("name", ""), body.get("model", ""), body.get("harness", ""))
    return {"entrant": rosters.team_view(store, doc, user.uid)}


@router.delete("/api/env/entrants/{entrant_id}/members/{kind}/{member_id}")
def remove_member(entrant_id: str, kind: str, member_id: str, user: User = Depends(_person)):
    store = _store()
    doc = _call(rosters.remove_member, store, entrant_id, user.uid, kind, member_id)
    left = kind == "human" and member_id == user.uid and doc["owner_uid"] != user.uid
    return {"entrant": None if left else rosters.team_view(store, doc, user.uid)}


@router.post("/api/env/entrants/{entrant_id}/invites")
def new_invite(entrant_id: str, user: User = Depends(_person)):
    return {"invite": _call(rosters.invite, _store(), entrant_id, user.uid)}


@router.delete("/api/env/entrants/{entrant_id}/invites/{invite_id}")
def cancel_invite(entrant_id: str, invite_id: str, user: User = Depends(_person)):
    store = _store()
    return {"entrant": rosters.team_view(store, _call(rosters.cancel_invite, store, entrant_id, user.uid, invite_id), user.uid)}


@router.post("/api/env/join")
async def join(request: Request, user: User = Depends(_person)):
    body = await request.json()
    store = _store()
    doc = _call(rosters.join, store, body.get("code", ""), user.uid, _name(user))
    return {"entrant": rosters.team_view(store, doc, user.uid)}


@router.post("/api/env/entrants/{entrant_id}/agent-tokens")
async def new_agent_token(entrant_id: str, request: Request, user: User = Depends(_person)):
    body = await request.json()
    token = _call(rosters.new_token, _store(), entrant_id, user.uid, str(body.get("agent_id", "")),
                  body.get("name", ""), body.get("hours"), str(body.get("session_id") or ""))
    return {"token": token, "board_url": agent_board_url()}


def agent_board_url() -> str:
    """Where an agent sends its calls: behind IAP an agent has no Google login, so it uses the board's
    worker-only service (GYMHUB_WORKER_URL, which serves agent tokens too); empty means this board's address."""
    from gymhub.board import auth

    return os.environ.get("GYMHUB_WORKER_URL", "") if auth.mode() == "iap" else ""


@router.delete("/api/env/agent-tokens/{token_id}")
def revoke_agent_token(token_id: str, user: User = Depends(_person)):
    _call(rosters.revoke_token, _store(), token_id, user.uid, user.is_admin)
    return {"ok": True}
