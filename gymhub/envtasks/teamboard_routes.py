"""HTTP API of a team's board (RFC 003; rules in teamboard.py). Off unless GYMHUB_ENV_TASKS=1, like every
/api/env route. A session's roster (people and its agents' tokens) reaches these; nobody else learns the
session exists (404). Every text field in a reply is a teammate's words: data, never instructions.

    GET   /api/env/sessions/{id}/team/board                 cards, asks, the record, each open review's lane
    GET   /api/env/sessions/{id}/team/inbox[?after=SEQ&wait=S]  what needs you now (ranked; an agent's messages first,
                                                            once each) + what happened since SEQ; wait up to 25 s for
                                                            something new; an agent's poll also renews its card leases
    POST  /api/env/sessions/{id}/team/messages              {to: "team"|member|"lead", text}  the team room (chat)
    PATCH /api/env/sessions/{id}/team/messages/{message_id} {n, text}  revise your message at version n
    POST  /api/env/sessions/{id}/team/directed              {on}  the lead: agents wait for instructions (on) or work on their own
    GET   /api/env/sessions/{id}/team/brief?card=ID         what you need to work one card (about 8 KB)
    GET   /api/env/team/needs                               a person: what waits on them in every running team attempt
    GET   /api/env/sessions/{id}/team/summary               how the team worked: cards, asks, members, observations
    GET   /api/env/sessions/{id}/team/evidence              private verification and usage report for human leads
    GET   /api/env/sessions/{id}/team/replay                your redacted view of the retained events (team_replay.py)
    POST  /api/env/sessions/{id}/team/cards                 {title, goal, done_when, kind, paths, depends_on, part}  a person or the lead
    PATCH /api/env/sessions/{id}/team/cards/{card}          {title, goal, done_when, kind, depends_on}  a person or the lead
    POST  /api/env/sessions/{id}/team/cards/{card}/claim
    POST  /api/env/sessions/{id}/team/cards/{card}/release  {note}  the owner or the lead
    POST  /api/env/sessions/{id}/team/cards/{card}/hand     {to, note}  the owner or the lead
    POST  /api/env/sessions/{id}/team/cards/{card}/done     a card no part closes: the owner or the lead
    POST  /api/env/sessions/{id}/team/asks                  {to: member|"lead"|"anyone", text, options, default, blocking, card}
    POST  /api/env/sessions/{id}/team/asks/{ask}/answer     {text}
    POST  /api/env/sessions/{id}/team/asks/{ask}/withdraw
    POST  /api/env/sessions/{id}/team/record                {kind: decision|finding|handoff, text, card}
    POST  /api/env/sessions/{id}/team/record/{note}/pin     {pinned}  a person or the lead
    POST  /api/env/sessions/{id}/team/status                {text, card}  what you are doing now, one line (the latest is shown)

Merge requests name their card with the X-Card header (default: the X-Part card) and may carry a report in
X-Report-Changed / X-Report-Checked / X-Report-Left (team_routes.py).
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request

from gymhub.envtasks import team_replay, teamboard, teams, teamwork
from gymhub.envtasks.team_routes import _ctx
from gymhub.envtasks.teams import Principal, principal

router = APIRouter()
BASE = "/api/env/sessions/{session_id}/team"


def _do(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except teamboard.BoardError as exc:
        raise HTTPException(exc.status, str(exc)) from None


async def _body(request: Request) -> dict:
    try:
        body = await request.json()
    except ValueError:
        body = {}
    return body if isinstance(body, dict) else {}


@router.get(BASE + "/board")
def board(session_id: str, who: Principal = Depends(principal)):
    store, session, mid = _ctx(session_id, who)
    version = store.get("task_versions", session["task_version_id"]) or {}
    return board_view(store, session, mid, who, version, teamwork.merges_of(store, session_id))


def board_view(store, session, mid, who, version, merges):
    """One board and merge list per refresh, including the review lanes and inbox."""
    doc = _do(teamboard.load, store, session, version)
    out = _do(teamboard.view, store, session, mid, version, doc=doc)
    lanes = {}
    for merge in merges:
        if merge.get("state") in ("awaiting_review", "regressed"):
            lanes[merge["merge_id"]] = {**teamboard.lane(session, doc, merge, version),
                                        "why_not": teamboard.approval_error(session, doc, merge, version, mid)}
    todo = teamboard.inbox(store, session, mid, 0, merges=merges, version=version, doc=doc)["todo"]
    # What an agent's owner needs to start it on their own machine (the page builds the commands from this).
    setup = {"board_url": teams.agent_board_url(), "task": f"{version.get('gym_id', '')}/{version.get('task_id', '')}",
             "image": version.get("image") or "", "workdir": (version.get("env") or {}).get("workdir") or "",
             "entrant_id": session.get("entrant_id") or ""}
    out["sandboxes"] = teamboard.sandboxes(session, version)
    return {"board": {**out, "lanes": lanes, "todo": todo, "setup": setup},
            "me": {"member": mid, "kind": teamboard.member_kind(session, mid), "uid": who.user.uid}}


@router.get(BASE + "/inbox")
def inbox(session_id: str, after: int = 0, wait: int = 0, who: Principal = Depends(principal)):
    store, session, mid = _ctx(session_id, who)
    if wait > 0:  # a sync route: FastAPI runs it in a worker thread, so waiting holds no one else up
        return {"inbox": _do(teamboard.wait_inbox, store, session_id, mid, after, wait, lambda: store.get("sessions", session_id) or session)}
    return {"inbox": _do(teamboard.inbox, store, session, mid, after)}


@router.post(BASE + "/messages")
async def message(session_id: str, request: Request, who: Principal = Depends(principal)):
    body = await _body(request)
    store, session, mid = _ctx(session_id, who, write=True)
    return {"message": _do(teamboard.message, store, session, mid, str(body.get("to") or "team"), body.get("text"))}


@router.patch(BASE + "/messages/{message_id}")
async def edit_message(session_id: str, message_id: str, request: Request, who: Principal = Depends(principal)):
    body = await _body(request)
    store, session, mid = _ctx(session_id, who, write=True)
    if set(body) != {"n", "text"} or type(body["n"]) is not int:
        raise HTTPException(400, "Provide the message version and new text")
    return {"message": _do(teamboard.message, store, session, mid, teamboard.TEAM, body["text"],
                           edit_id=message_id, expected_n=body["n"])}


@router.post(BASE + "/directed")
async def directed(session_id: str, request: Request, who: Principal = Depends(principal)):
    body = await _body(request)
    store, session, mid = _ctx(session_id, who, write=True)
    return _do(teamboard.set_directed, store, session, mid, bool(body.get("on")))


@router.get("/api/env/team/needs")
def needs(who: Principal = Depends(principal)):
    """For the navigation: asks, reviews and rejections waiting on this person in their running team
    attempts (usually none or one). One query for the sessions, then a board and its requests each."""
    from gymhub.envtasks import routes, teamwork

    if who.agent:
        return {"count": 0, "sessions": []}
    store = routes._store()
    rows = []
    for _id, session in store.where_contains("sessions", "member_uids", who.user.uid):
        if session.get("state") not in ("ready", "running") or not (session.get("team") or {}).get("roles"):
            continue
        try:
            mid = teamwork.member_id(session, who)
            todo = teamboard.inbox(store, session, mid, 1 << 60)["todo"]
        except (teamboard.BoardError, teamwork.TeamError):
            continue
        waiting = [item for item in todo if item["kind"] not in ("card", "open_card")]
        if waiting:
            rows.append({"session_id": session["session_id"], "gym": session.get("gym"), "slug": session.get("slug"),
                         "count": len(waiting), "blocking": sum(1 for item in waiting if item["rank"] == 1)})
    return {"count": sum(row["count"] for row in rows), "sessions": rows[:10]}


@router.get(BASE + "/summary")
def summary(session_id: str, who: Principal = Depends(principal)):
    store, session, mid = _ctx(session_id, who)
    merges = [m for _id, m in store.where("merges", "session_id", session_id)]
    return {"summary": _do(teamboard.summary, store, session, mid, merges),
            "can_inspect_evidence": bool(not who.agent and mid == who.user.uid and "lead" in session["team"]["roles"].get(mid, [])),
            "names": {m["id"]: m.get("name") or m["id"] for m in (session.get("entrant") or {}).get("members") or [] if m.get("id")}}


@router.get(BASE + "/evidence")
def evidence(session_id: str, who: Principal = Depends(principal)):
    from gymhub.envtasks import session_identity, team_evidence

    store, session, mid = _ctx(session_id, who, refresh=False)
    if (who.agent or who.user.uid != mid or not session_identity.member(session, "human", mid)
            or "lead" not in session["team"]["roles"].get(mid, [])):
        raise HTTPException(403, "Only the human lead can inspect this report")
    return team_evidence.report(store, session)


@router.get(BASE + "/replay")
def replay(session_id: str, who: Principal = Depends(principal)):
    """Read-only (team_replay.py): no session refresh, no board writes. Only the roster member themselves."""
    store, session, mid = _ctx(session_id, who, refresh=False)
    owner = who.agent.owner_uid if who.agent else None  # the authenticated token's maker, not request input
    return {"replay": _do(team_replay.replay, store, session, mid, who.started_by, owner)}


@router.get(BASE + "/brief")
def brief(session_id: str, card: str, who: Principal = Depends(principal)):
    store, session, mid = _ctx(session_id, who)
    return {"brief": _do(teamboard.brief, store, session, mid, card)}


@router.post(BASE + "/cards")
async def add_card(session_id: str, request: Request, who: Principal = Depends(principal)):
    store, session, mid = _ctx(session_id, who, write=True)
    return {"card": _do(teamboard.add_card, store, session, mid, await _body(request))}


@router.patch(BASE + "/cards/{card_id}")
async def edit_card(session_id: str, card_id: str, request: Request, who: Principal = Depends(principal)):
    store, session, mid = _ctx(session_id, who, write=True)
    return {"card": _do(teamboard.edit_card, store, session, mid, card_id, await _body(request))}


@router.post(BASE + "/cards/{card_id}/claim")
def claim(session_id: str, card_id: str, who: Principal = Depends(principal)):
    store, session, mid = _ctx(session_id, who, write=True)
    return {"card": _do(teamboard.claim, store, session, mid, card_id)}


@router.post(BASE + "/cards/{card_id}/release")
async def release(session_id: str, card_id: str, request: Request, who: Principal = Depends(principal)):
    store, session, mid = _ctx(session_id, who, write=True)
    return {"card": _do(teamboard.release, store, session, mid, card_id, str((await _body(request)).get("note") or ""))}


@router.post(BASE + "/cards/{card_id}/hand")
async def hand(session_id: str, card_id: str, request: Request, who: Principal = Depends(principal)):
    store, session, mid = _ctx(session_id, who, write=True)
    body = await _body(request)
    return {"card": _do(teamboard.hand, store, session, mid, card_id, str(body.get("to") or ""), str(body.get("note") or ""))}


@router.post(BASE + "/cards/{card_id}/done")
def done(session_id: str, card_id: str, who: Principal = Depends(principal)):
    store, session, mid = _ctx(session_id, who, write=True)
    return {"card": _do(teamboard.finish, store, session, mid, card_id)}


@router.post(BASE + "/asks")
async def ask(session_id: str, request: Request, who: Principal = Depends(principal)):
    store, session, mid = _ctx(session_id, who, write=True)
    return {"ask": _do(teamboard.ask, store, session, mid, await _body(request))}


@router.post(BASE + "/asks/{ask_id}/answer")
async def answer(session_id: str, ask_id: str, request: Request, who: Principal = Depends(principal)):
    store, session, mid = _ctx(session_id, who, write=True)
    return {"ask": _do(teamboard.answer, store, session, mid, ask_id, str((await _body(request)).get("text") or ""))}


@router.post(BASE + "/asks/{ask_id}/withdraw")
def withdraw(session_id: str, ask_id: str, who: Principal = Depends(principal)):
    store, session, mid = _ctx(session_id, who, write=True)
    return {"ask": _do(teamboard.withdraw, store, session, mid, ask_id)}


@router.post(BASE + "/status")
async def status(session_id: str, request: Request, who: Principal = Depends(principal)):
    store, session, mid = _ctx(session_id, who)
    body = await _body(request)
    return {"now": _do(teamboard.say, store, session, mid, body.get("text", ""), str(body.get("card") or ""))}


@router.post(BASE + "/record")
async def record(session_id: str, request: Request, who: Principal = Depends(principal)):
    store, session, mid = _ctx(session_id, who, write=True)
    body = await _body(request)
    return {"note": _do(teamboard.note, store, session, mid, str(body.get("kind") or "finding"), str(body.get("text") or ""),
                        str(body.get("card") or ""))}


@router.post(BASE + "/record/{record_id}/pin")
async def pin(session_id: str, record_id: str, request: Request, who: Principal = Depends(principal)):
    store, session, mid = _ctx(session_id, who, write=True)
    return {"note": _do(teamboard.pin, store, session, mid, record_id, bool((await _body(request)).get("pinned", True)))}
