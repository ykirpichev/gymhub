"""The skill profile API (RFC 002 step 4; gymhub/envtasks/profiles.py). Off unless GYMHUB_ENV_TASKS=1.
People only (an agent token gets 403): a profile is its owner's to see and to share.

    GET  /api/env/profile                    yours, and the profiles of agents on teams you own
    POST /api/env/profile                    {public: bool}  share yours at a random link, or stop
    POST /api/env/profile/agents/{key}       {public: bool}  the same for one of your agents
    GET  /api/env/profiles/{public_id}       a profile its owner made public (anyone signed in)
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request

from gymhub.envtasks import profiles
from gymhub.envtasks.teams import Principal, principal

router = APIRouter()


def _person(who: Principal) -> str:
    if who.agent:
        raise HTTPException(403, "Profiles are for people: an agent's profile is its team owner's to share")
    return who.user.uid


def _store():
    from gymhub.envtasks import routes

    return routes._store()


@router.get("/api/env/profile")
def mine(who: Principal = Depends(principal)):
    uid = _person(who)
    store = _store()
    agents = [{"key": doc["key"], **profiles.view(doc)} for doc in profiles.owned_agents(store, uid)]
    return {"profile": profiles.view(store.get("profiles", uid)), "agents": agents}


@router.post("/api/env/profile")
async def share(request: Request, who: Principal = Depends(principal)):
    uid = _person(who)
    body = await request.json()
    return {"profile": profiles.view(profiles.set_public(_store(), uid, bool(body.get("public"))))}


@router.post("/api/env/profile/agents/{key}")
async def share_agent(key: str, request: Request, who: Principal = Depends(principal)):
    uid = _person(who)
    store = _store()
    doc = store.get("profiles", key) if key.startswith("agent__") else None
    if not doc or doc.get("owner_uid") != uid:
        raise HTTPException(404, "No such agent profile")
    body = await request.json()
    return {"profile": profiles.view(profiles.set_public(store, key, bool(body.get("public"))))}


@router.get("/api/env/profiles/{public_id}")
def public(public_id: str, who: Principal = Depends(principal)):
    doc = profiles.by_public_id(_store(), public_id)
    if not doc:
        raise HTTPException(404, "No such profile, or it is not shared")
    return {"profile": profiles.view(doc)}
