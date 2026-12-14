"""HTTP API of team tasks (RFC 002 step 2; rules in teamwork.py). Off unless GYMHUB_ENV_TASKS=1, like
every /api/env route. A session's roster (people and its agents' tokens) and its owner reach these;
nobody else learns the session exists (404).

    GET  /api/env/sessions/{id}/team                     roles, assignments, live main score, merges, log
    POST /api/env/sessions/{id}/team/roles               {roles: {member: [lead|worker|reviewer]}}  lead, before the first merge
    POST /api/env/sessions/{id}/team/assign              {part, member}  lead
    POST /api/env/sessions/{id}/team/notes               {text}  any member
    POST /api/env/sessions/{id}/team/merges              body: a workspace tar; Idempotency-Key; X-Part;
                                                         X-From-Rev (the main revision it started from);
                                                         X-Agent-Cost-Usd (this member's model spend so far)  lead or worker
    POST /api/env/sessions/{id}/team/merges/{mid}/review {approve, comment, base_rev}  Team lead requires base_rev
    GET  /api/env/sessions/{id}/team/merges/{mid}/diff   what it changes on main (for the reviewer)
    POST /api/env/sessions/{id}/team/merges/{mid}/force  lead: take a merge that lowers a part
    GET  /api/env/sessions/{id}/team/main[?rev=N]        main's snapshot (tar; X-Main-Rev), for `task sync`
    GET  /api/env/sessions/{id}/team/base                the starting workspace (tar), the merge base
    POST /api/env/sessions/{id}/team/workspace           remote sessions: a browser workspace of your own, from main
    POST /api/env/sessions/{id}/team/workspace/save      {part}: send it to the merge queue (it keeps running)
    POST /api/env/sessions/{id}/team/workspace/sync      bring the team's latest main into it (it keeps running)
    POST /api/env/sessions/{id}/team/workspace/stop      end it
    POST /api/env/sessions/{id}/team/submit              lead: submit main (Idempotency-Key)
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, Response

from gymhub.envtasks import service, teamwork
from gymhub.envtasks.teams import Principal, principal

router = APIRouter()


def _ctx(session_id: str, who: Principal, write: bool = False, refresh: bool = True):
    from gymhub.envtasks import routes

    store = routes._store()
    session = routes._own_session(store, session_id, who, refresh=False)
    if write:
        routes._writable(session, who)
    if not session.get("team"):
        raise HTTPException(404, "This session is not a team task")
    try:
        mid = teamwork.member_id(session, who)
    except teamwork.TeamError as exc:
        _fail(exc)
    return store, service.refresh(store, session) if refresh else session, mid


def _fail(exc: teamwork.TeamError | service.SessionError):
    raise HTTPException(exc.status, str(exc)) from None


def _blobs():
    from gymhub.blobs import open_blobs

    return open_blobs()


@router.get("/api/env/sessions/{session_id}/team")
def team(session_id: str, who: Principal = Depends(principal), panel: bool = False, hosted: bool = False):
    if panel and who.agent:
        raise HTTPException(403, "The team panel is for people")
    store, session, mid = _ctx(session_id, who)
    version = store.get("task_versions", session["task_version_id"])
    mine = ((session.get("team") or {}).get("workspaces") or {}).get(mid) or None
    if mine:  # your own terminal link: only to you, only while it runs
        mine = {k: mine.get(k) for k in ("state", "rev", "error", "saving", "saves", "syncing", "sync_note")} | (
            {"terminal_url": mine.get("terminal_url"), "ide_url": mine.get("ide_url") or None}
            if mine.get("state") == "ready" else {})
    merges = teamwork.merges_of(store, session_id)
    result = {"team": teamwork.view(store, session, version, merges=merges),
              "me": {"member": mid, "roles": teamwork.roles_of(session, mid), "workspace": mine}}
    if panel:
        from gymhub.envtasks import hosted_routes, teamboard_routes

        result["panel"] = teamboard_routes.board_view(store, session, mid, who, version or {}, merges)
        if hosted and session.get("where") == "remote" and result["panel"]["board"]["agents"]:
            result["hosted"] = hosted_routes.status_view(store, session)
    return result


@router.post("/api/env/sessions/{session_id}/team/workspace")
def workspace_start(session_id: str, who: Principal = Depends(principal)):
    from gymhub.board.auth import can_run

    if not can_run(who.user):
        raise HTTPException(403, "Running code is not enabled for your account on this board")
    store, session, mid = _ctx(session_id, who, write=True)
    try:
        return {"workspace": teamwork.start_workspace(store, session, mid, who.user.uid)}
    except teamwork.TeamError as exc:
        _fail(exc)


@router.post("/api/env/sessions/{session_id}/team/workspace/check")
def workspace_check(session_id: str, who: Principal = Depends(principal)):
    """Run only the public Prefix checks inside this person's already open sandbox."""
    from gymhub.board.auth import can_run
    from gymhub.envtasks import remote
    from gymhub.store import now

    if who.agent or not can_run(who.user):
        raise HTTPException(403, "Only a member with run access can check their own workspace")
    store, session, mid = _ctx(session_id, who, write=True)
    if (session.get("gym"), session.get("slug"), session.get("mode")) != ("teams", "prefix_cache_serving", "practice"):
        raise HTTPException(404, "No public check for this attempt")
    ws = session["team"].get("workspaces", {}).get(mid) or {}
    if (session.get("where") != "remote" or session.get("state") not in ("ready", "running")
            or ws.get("state") != "ready" or not ws.get("sandbox_id") or ws.get("saving") or ws.get("syncing")):
        raise HTTPException(409, "Open your own workspace and finish syncing before checking")
    remaining = int((session.get("deadline") or 0) - now())
    if remaining < 1:
        raise HTTPException(409, "This attempt has ended")
    seconds = min(remaining, 45)
    try:
        result = remote.tool_call(store, ws["sandbox_id"], "run",
                                  {"command": "python3 /app/check.py", "timeout": seconds}, "/app", seconds + 10)
    except remote.ToolError:
        raise HTTPException(503, "Workspace unavailable. Check your connection and retry.") from None
    if not result.get("ok"):
        raise HTTPException(409, "Workspace unavailable. Reopen your editor before checking.")
    return {"exit": result.get("exit"), "output": str(result.get("output") or "")[-16000:]}


@router.post("/api/env/sessions/{session_id}/team/workspace/save")
async def workspace_save(session_id: str, request: Request, who: Principal = Depends(principal)):
    store, session, mid = _ctx(session_id, who, write=True)
    body = await request.json() if (await request.body()) else {}
    try:
        ws = teamwork.save_workspace(store, session, mid, str(body.get("part") or ""))
    except teamwork.TeamError as exc:
        _fail(exc)
    return {"workspace": {k: ws.get(k) for k in ("state", "saving", "saves")}}


@router.post("/api/env/sessions/{session_id}/team/workspace/sync")
def workspace_sync(session_id: str, who: Principal = Depends(principal)):
    store, session, mid = _ctx(session_id, who, write=True)
    try:
        ws = teamwork.sync_workspace(store, session, mid)
    except (teamwork.TeamError, service.SessionError) as exc:
        _fail(exc)
    return {"workspace": {k: ws.get(k) for k in ("state", "rev", "syncing", "syncs")}}


@router.post("/api/env/sessions/{session_id}/team/workspace/stop")
def workspace_stop(session_id: str, who: Principal = Depends(principal)):
    store, session, mid = _ctx(session_id, who, write=True)
    teamwork.stop_workspace(store, session, mid)
    return {"ok": True}


@router.post("/api/env/sessions/{session_id}/team/roles")
async def roles(session_id: str, request: Request, who: Principal = Depends(principal)):
    store, session, mid = _ctx(session_id, who, write=True)
    try:
        return {"roles": teamwork.set_roles(store, session, mid, (await request.json()).get("roles"))}
    except teamwork.TeamError as exc:
        _fail(exc)


@router.post("/api/env/sessions/{session_id}/team/assign")
async def assign(session_id: str, request: Request, who: Principal = Depends(principal)):
    store, session, mid = _ctx(session_id, who, write=True)
    body = await request.json()
    version = store.get("task_versions", session["task_version_id"]) or {}
    try:
        assignments = teamwork.assign(store, session, version, mid, str(body.get("part") or ""), str(body.get("member") or ""))
    except teamwork.TeamError as exc:
        _fail(exc)
    from gymhub.envtasks import teamboard

    try:  # the part's card follows the assignment (RFC 003)
        if body.get("member"):
            teamboard.hand(store, session, mid, str(body.get("part") or ""), str(body["member"]))
        else:
            teamboard.release(store, session, mid, str(body.get("part") or ""))
    except teamboard.BoardError:
        pass  # the card is done, or the member already holds all the cards they may
    return {"assignments": assignments}


@router.post("/api/env/sessions/{session_id}/team/notes")
async def notes(session_id: str, request: Request, who: Principal = Depends(principal)):
    store, session, mid = _ctx(session_id, who, write=True)
    try:
        teamwork.note(store, session, mid, (await request.json()).get("text"))
    except teamwork.TeamError as exc:
        _fail(exc)
    return {"ok": True}


@router.post("/api/env/sessions/{session_id}/team/merges")
async def merge(session_id: str, request: Request, who: Principal = Depends(principal)):
    from gymhub.board.auth import can_run

    if not can_run(who.user):
        raise HTTPException(403, "Running code is not enabled for your account on this board")
    store, session, mid = _ctx(session_id, who, write=True)
    if int(request.headers.get("content-length") or 0) > service.MAX_SNAPSHOT_UPLOAD:
        raise HTTPException(413, f"The snapshot is over {service.MAX_SNAPSHOT_UPLOAD // (1024 * 1024)} MiB")
    data = await request.body()
    from gymhub.envtasks import budget, routes

    budget.declare(store, session_id, mid, routes._cost(request))  # this member's model spend so far
    try:
        from_rev = int(request.headers.get("x-from-rev") or 0)
    except ValueError:
        raise HTTPException(400, "X-From-Rev must be a number") from None
    try:
        doc = teamwork.request_merge(store, _blobs(), session, mid, data, request.headers.get("idempotency-key", ""),
                                     part=request.headers.get("x-part", ""), from_rev=from_rev,
                                     card=request.headers.get("x-card", ""),
                                     report={"changed": request.headers.get("x-report-changed", ""),
                                             "checked": request.headers.get("x-report-checked", ""),
                                             "left": request.headers.get("x-report-left", "")})
    except teamwork.TeamError as exc:
        _fail(exc)
    from gymhub.board import workers

    workers.record_activity()  # wake the task hosts: a check may be waiting
    return {"merge": {k: doc.get(k) for k in ("merge_id", "seq", "state", "conflicts")}}


@router.post("/api/env/sessions/{session_id}/team/merges/{merge_id}/review")
async def review(session_id: str, merge_id: str, request: Request, who: Principal = Depends(principal)):
    store, session, mid = _ctx(session_id, who, write=True)
    body = await request.json()
    try:
        doc = teamwork.review(store, _blobs(), session, mid, merge_id, bool(body.get("approve")),
                              str(body.get("comment") or ""), base_rev=body.get("base_rev"))
    except teamwork.TeamError as exc:
        _fail(exc)
    return {"merge": {k: doc.get(k) for k in ("merge_id", "seq", "state")}}


@router.get("/api/env/sessions/{session_id}/team/merges/{merge_id}/diff")
def merge_diff(session_id: str, merge_id: str, who: Principal = Depends(principal)):
    store, session, _mid = _ctx(session_id, who)
    try:
        return teamwork.diff(store, _blobs(), session, merge_id)
    except teamwork.TeamError as exc:
        _fail(exc)


@router.post("/api/env/sessions/{session_id}/team/merges/{merge_id}/force")
def force(session_id: str, merge_id: str, who: Principal = Depends(principal)):
    store, session, mid = _ctx(session_id, who, write=True)
    try:
        doc = teamwork.force(store, _blobs(), session, mid, merge_id)
    except teamwork.TeamError as exc:
        _fail(exc)
    return {"merge": {k: doc.get(k) for k in ("merge_id", "seq", "state")}}


@router.get("/api/env/sessions/{session_id}/team/main")
def main(session_id: str, rev: int | None = None, who: Principal = Depends(principal)):
    store, session, _mid = _ctx(session_id, who)
    current = int(session["team"]["main"]["rev"])
    if rev is not None and not 0 <= rev <= current:
        raise HTTPException(404, "No such main revision")
    try:
        data = teamwork.rev_snapshot(store, _blobs(), session, current if rev is None else rev)
    except teamwork.TeamError as exc:
        _fail(exc)
    return Response(content=data, media_type="application/x-tar",
                    headers={"X-Main-Rev": str(current if rev is None else rev)})


@router.get("/api/env/sessions/{session_id}/team/base")
def base(session_id: str, who: Principal = Depends(principal)):
    store, session, _mid = _ctx(session_id, who)
    try:
        return Response(content=teamwork.base_snapshot_of(store, _blobs(), session), media_type="application/x-tar")
    except teamwork.TeamError as exc:
        _fail(exc)


@router.post("/api/env/sessions/{session_id}/team/submit")
def submit(session_id: str, request: Request, who: Principal = Depends(principal)):
    from gymhub.envtasks import routes

    store, session, mid = _ctx(session_id, who, write=True)
    try:
        sub = teamwork.submit(store, _blobs(), session, mid, request.headers.get("idempotency-key", ""),
                              submitted_by=who.started_by, agent_cost_usd=routes._cost(request))
    except (teamwork.TeamError, service.SessionError) as exc:
        _fail(exc)
    from gymhub.board import workers

    workers.record_activity()
    return {"submission_id": sub["submission_id"], "session": routes._session_view(store, store.get("sessions", session_id))}
