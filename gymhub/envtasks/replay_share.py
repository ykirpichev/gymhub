"""Share a sanitized copy of your team replay, by consent (#291).

A replay starts private: GET .../team/replay is the member's own view (team_replay.py). A person who took part
may share a frozen, sanitized copy of that view:

  GET    /api/env/sessions/{id}/team/replay/share   the exact copy others would see (the preview), its digest
                                                     and the link you already made, if any
  POST   /api/env/sessions/{id}/team/replay/share   {"consent": true, "digest": <preview digest>} makes the link
  GET    /api/env/replay-shares                     your links
  GET    /api/env/replay-shares/{share_id}          a shared copy: signed-in people on this board only
  DELETE /api/env/replay-shares/{share_id}          stop sharing: the copy is erased, the link stops working

Rules:
  - only a person on the frozen roster shares, and only their own view (team_replay.replay with their own
    identity, so the owner's lead stand-in, admins off the roster and agents are refused); never while the
    attempt is still running;
  - the copy is built here from the projection alone: event kinds, pseudonymous actor and entity labels,
    elapsed seconds, coverage counts and the task's public name. No session, entrant or member ids, names,
    text, files, wall-clock times, scores or spend; "you" becomes "sharer";
  - consent is to the previewed bytes: the POST recomputes the copy and refuses if its digest differs from
    the one the person saw, so a later board change never widens what they agreed to share;
  - a link is read by signed-in people who may use environment tasks on this board (teams.principal, so
    the pilot gate applies), never by agent tokens or anonymous visitors; ids are unguessable;
  - revoking erases the stored copy (not just a flag), so further reads get 410 and nothing else;
  - nothing here starts a worker, invokes a model, edits code or changes a score.
"""

from __future__ import annotations

import hashlib
import json
import secrets
import time

from fastapi import APIRouter, Depends, HTTPException, Request

from gymhub.envtasks import states, team_replay, teamboard
from gymhub.envtasks.teams import Principal, principal

COLLECTION = "replay_shares"
SCHEMA = "gymhub.replay_share.v1"
MAX_SHARES = 50  # live links per person
BASE = "/api/env/sessions/{session_id}/team/replay/share"

router = APIRouter()

COVERAGE_KEYS = ("history", "retained_limit", "retained", "contiguous", "dropped_before_window", "missing_within_window",
                 "missing_after_window", "projected")
NOTICE = ("A sanitized copy of one participant's view of a team's coordination events, shared by that participant. "
          "It has no names, messages, code, tests, scores or spending, and it is not a complete history, a measure "
          "of anyone's ability or contribution, or evidence of a result's causes.")


def _person(who: Principal = Depends(principal)) -> Principal:
    if who.agent:
        raise HTTPException(403, "Only people share or read shared replays")
    return who


def _label(ref) -> str:
    return "sharer" if ref == "you" else ref if ref == "board" or isinstance(ref, str) else "unknown"


def sanitize(replay: dict, version: dict) -> dict:
    """The copy others would see, from the projection only (every field rebuilt, nothing passed through)."""
    events = []
    for event in replay.get("events") or []:
        actor = event.get("actor") or {}
        events.append({"index": len(events) + 1, "kind": event.get("kind"),
                       "actor": {"ref": _label(actor.get("ref")), "kind": actor.get("kind")},
                       "refs": {k: v for k, v in (event.get("refs") or {}).items() if k in team_replay.REF_ORDER},
                       "elapsed_s": event.get("elapsed_s")})
    coverage = replay.get("coverage") or {}
    omitted = coverage.get("omitted") or {}
    title = version.get("title") if isinstance(version.get("title"), str) else ""
    return {"schema": SCHEMA, "replay_schema": team_replay.SCHEMA, "status": replay.get("status"),
            "unavailable_reason": replay.get("unavailable_reason"),
            "task": {"gym": str(version.get("gym_id") or ""), "slug": str(version.get("task_id") or ""), "title": title[:200]},
            "sharer_kind": "human", "events": events,
            "coverage": {**{k: coverage.get(k) for k in COVERAGE_KEYS},
                         "not_shown": sum(v for v in omitted.values() if isinstance(v, int))},
            "limitations": list(team_replay.LIMITATIONS), "notice": NOTICE}


def digest(copy: dict) -> str:
    return hashlib.sha256(json.dumps(copy, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def _own_copy(session_id: str, who: Principal):
    from gymhub.envtasks.team_routes import _ctx

    store, session, mid = _ctx(session_id, who, refresh=False)
    if session.get("state") not in states.TERMINAL:
        raise HTTPException(409, "Share a replay once the attempt has ended")
    try:
        replay = team_replay.replay(store, session, mid, who.started_by, None)
    except teamboard.BoardError as exc:
        raise HTTPException(exc.status, str(exc)) from None
    if replay.get("status") != "available" or not replay.get("events"):
        raise HTTPException(409, "There is no recorded history to share for this attempt")
    version = store.get("task_versions", session.get("task_version_id") or "") or {}
    return store, session, sanitize(replay, version)


def _mine(store, uid: str) -> list[dict]:
    return [doc for _id, doc in store.where(COLLECTION, "owner_uid", uid) if not doc.get("revoked_at")]


def _link(doc: dict) -> dict:
    return {"share_id": doc["share_id"], "url": f"#/replay/{doc['share_id']}", "created_at": doc.get("created_at"),
            "task": (doc.get("copy") or {}).get("task"), "events": len((doc.get("copy") or {}).get("events") or [])}


@router.get(BASE)
def preview(session_id: str, who: Principal = Depends(_person)):
    store, session, copy = _own_copy(session_id, who)
    current = [d for d in _mine(store, who.user.uid) if d.get("session_id") == session_id]
    return {"preview": copy, "digest": digest(copy), "shared": _link(current[0]) if current else None,
            "audience": "Signed-in people on this board who can open environment tasks"}


async def _body(request: Request) -> dict:
    try:
        body = await request.json()
    except ValueError:
        body = None
    return body if isinstance(body, dict) else {}


@router.post(BASE)
async def share(session_id: str, request: Request, who: Principal = Depends(_person)):
    body = await _body(request)
    if body.get("consent") is not True:
        raise HTTPException(400, "Sharing needs your explicit consent")
    store, session, copy = _own_copy(session_id, who)
    if not isinstance(body.get("digest"), str) or body["digest"] != digest(copy):
        raise HTTPException(409, "The replay changed since your preview. Preview it again before sharing")
    mine = _mine(store, who.user.uid)
    current = [d for d in mine if d.get("session_id") == session_id]
    if current:
        return {"shared": _link(current[0])}
    if len(mine) >= MAX_SHARES:
        raise HTTPException(429, f"You have {MAX_SHARES} shared replays; stop sharing one first")
    share_id = "rs_" + secrets.token_urlsafe(18)
    doc = {"share_id": share_id, "owner_uid": who.user.uid, "session_id": session_id, "created_at": time.time(),
           "digest": body["digest"], "copy": copy, "revoked_at": None}
    store.set(COLLECTION, share_id, doc)
    return {"shared": _link(doc)}


@router.get("/api/env/replay-shares")
def my_shares(who: Principal = Depends(_person)):
    from gymhub.envtasks import routes

    return {"shares": [_link(d) for d in sorted(_mine(routes._store(), who.user.uid), key=lambda d: d.get("created_at") or 0)]}


def _shared(store, share_id: str) -> dict:
    doc = store.get(COLLECTION, share_id) if share_id.startswith("rs_") and len(share_id) <= 64 else None
    if not doc:
        raise HTTPException(404, "No such shared replay")
    return doc


@router.get("/api/env/replay-shares/{share_id}")
def read_share(share_id: str, who: Principal = Depends(_person)):
    from gymhub.envtasks import routes

    doc = _shared(routes._store(), share_id)
    if doc.get("revoked_at") or not doc.get("copy"):
        raise HTTPException(410, "This replay is no longer shared")
    return {"replay": doc["copy"], "yours": doc.get("owner_uid") == who.user.uid}


@router.delete("/api/env/replay-shares/{share_id}")
def revoke(share_id: str, who: Principal = Depends(_person)):
    from gymhub.envtasks import routes

    store = routes._store()
    doc = _shared(store, share_id)
    if doc.get("owner_uid") != who.user.uid:
        raise HTTPException(404, "No such shared replay")  # others learn nothing about whose link it is
    store.set(COLLECTION, share_id, {"share_id": share_id, "owner_uid": doc["owner_uid"], "session_id": doc.get("session_id"),
                                     "created_at": doc.get("created_at"), "revoked_at": time.time(), "copy": None})
    return {"revoked": True}
