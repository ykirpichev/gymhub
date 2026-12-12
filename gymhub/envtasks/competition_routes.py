"""The weekly challenge API (RFC 001 M2; gymhub/envtasks/competitions.py). Mounted with GYMHUB_ENV_TASKS=1.

    GET  /api/env/competitions                       the recent weeks
    GET  /api/env/competitions/current               this week: tasks, window, your attempts, standings
    GET  /api/env/competitions/{id}                  the same for any week
    GET  /api/env/competitions/{id}/standings?view=  all | human | agent | hybrid | an exact roster view
    GET  /api/env/season?view=&weeks=                the last weeks added up per entrant (default 8)
    GET  /api/env/agents?scope=&competition=&task=&bracket=&format=
                                                     agent setups (harness + model) ranked by pass rate
                                                     over every scored attempt (agentboard.py); csv or json
    GET  /api/env/open/agents?...                    the same without signing in, when GYMHUB_PUBLIC_AGENT_BOARD=1
    POST /api/env/competitions/{id}/sessions         {gym, slug}: start an attempt (a local session)
    PUT  /api/env/competitions/{id}                  admin: {tasks: [{gym, slug}], title, attempt_limit}

Standings never carry uids or emails: names, roster views and member counts only.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import PlainTextResponse

from gymhub.board.auth import User, require_admin
from gymhub.envtasks import competitions
from gymhub.envtasks.routes import _runner, _session_view, _store, playing_as
from gymhub.envtasks.teams import Principal, principal

router = APIRouter()

PUBLIC = ("competition_id", "title", "starts_at", "ends_at", "attempt_limit", "ranking_rule", "tasks", "kind", "budget")


def _competition(store, competition_id: str) -> dict:
    found = competitions.current(store) if competition_id == "current" else competitions.get(store, competition_id)
    if not found:
        raise HTTPException(404, "No such challenge" if competition_id != "current" else "No tasks are published for a weekly challenge yet")
    return found


def _remote_available(store) -> bool:
    from gymhub.envtasks import remote

    try:
        return bool(remote.available(store))
    except Exception:  # noqa: BLE001  the page shows without it
        return False


def _page(store, competition: dict, who: Principal, view: str) -> dict:
    from gymhub.envtasks import service

    try:
        board = competitions.standings(store, competition, view, who.user.uid)
    except competitions.CompetitionError as exc:
        raise HTTPException(exc.status, str(exc)) from None
    cid = competition["competition_id"]
    found = (competitions.team_attempts(store, who.agent.entrant_id, cid) if who.agent
             else competitions.attempts(store, who.user.uid, cid))
    mine = [doc for doc in found if service.may_read(doc, uid=who.user.uid, agent=who.agent)]
    mine.sort(key=lambda doc: -doc.get("created_at", 0))
    # Count the caller's submissions across entries using only session metadata. A submission
    # can be awaiting grading or unranked. The shared per-entrant limit is enforced at start.
    coverage = {task["task_version_id"]: {"sessions": 0, "submitted": 0} for task in competition["tasks"]}
    for doc in mine:
        counts = coverage.get(doc.get("task_version_id"))
        if counts is not None:
            counts["sessions"] += 1
            if doc.get("submission_id"):
                counts["submitted"] += 1
    policy = competitions.attempt_policy(competition)
    if not competitions.is_open(competition) and not competition.get("final_check_at"):
        if competitions.close_week(store, competition):  # a closed week someone looks at: its final check starts
            competition = {**competition, "final_check_at": competitions.now()}
    return {"competition": {key: competition.get(key) for key in PUBLIC}, "open": competitions.is_open(competition),
            "final": competitions.final_status(store, competition),
            "now": competitions.now(), "standings": board, "remote": {"available": _remote_available(store)},
            "coverage": coverage, "agent_attempt_limit": policy["agent_attempt_limit"], "attempt_policy": policy,
            "sessions": [_session_view(store, service.refresh(store, doc)) for doc in mine[:20]],
            "past": competitions.recent(store)}


@router.get("/api/env/competitions")
def list_competitions(_who: Principal = Depends(principal)):
    return {"competitions": competitions.recent(_store())}


@router.get("/api/env/competitions/{competition_id}")
def competition_page(competition_id: str, view: str = "", who: Principal = Depends(principal)):
    store = _store()
    return _page(store, _competition(store, competition_id), who, view)


@router.get("/api/env/competitions/{competition_id}/standings")
def competition_standings(competition_id: str, view: str = "", who: Principal = Depends(principal)):
    store = _store()
    try:
        return competitions.standings(store, _competition(store, competition_id), view, who.user.uid)
    except competitions.CompetitionError as exc:
        raise HTTPException(exc.status, str(exc)) from None


@router.get("/api/env/season")
def season_standings(view: str = "", weeks: int = competitions.SEASON_WEEKS, who: Principal = Depends(principal)):
    try:
        return competitions.season(_store(), view, who.user.uid, weeks)
    except competitions.CompetitionError as exc:
        raise HTTPException(exc.status, str(exc)) from None


def _agent_board(scope: str, competition: str, task: str, bracket: str, weeks: int, fmt: str):
    from gymhub.envtasks import agentboard

    try:
        data = agentboard.board(_store(), scope or "week", competition, task, bracket or "agent", weeks)
    except (agentboard.BoardError, competitions.CompetitionError) as exc:
        raise HTTPException(exc.status, str(exc)) from None
    if fmt == "csv":
        name = f"gymhub-agents-{data['scope']}-{data['bracket']}.csv"
        return PlainTextResponse(agentboard.to_csv(data), media_type="text/csv",
                                 headers={"Content-Disposition": f'attachment; filename="{name}"'})
    if fmt not in ("", "json"):
        raise HTTPException(400, "format is json or csv")
    return data


@router.get("/api/env/agents")
def agent_board(scope: str = "week", competition: str = "", task: str = "", bracket: str = "agent",
                weeks: int = competitions.SEASON_WEEKS, format: str = "", _who: Principal = Depends(principal)):
    return _agent_board(scope, competition, task, bracket, weeks, format)


@router.get("/api/env/open/agents")
def open_agent_board(scope: str = "week", competition: str = "", task: str = "", bracket: str = "agent",
                     weeks: int = competitions.SEASON_WEEKS, format: str = ""):
    """No sign-in: setups, counts and rates only (no team or person names). Off unless the admin opens it."""
    from gymhub.envtasks import agentboard

    if not agentboard.public_enabled():
        raise HTTPException(404, "Not found")
    return _agent_board(scope, competition, task, bracket, weeks, format)


def _where(store, body: dict) -> str:
    where = str(body.get("where") or "local")
    if where not in ("local", "remote"):
        raise HTTPException(400, 'where is "local" or "remote"')
    if where == "remote":
        from gymhub.envtasks import remote

        if not remote.available(store):
            raise HTTPException(503, "Browser workspaces are not available on this board right now: run the task in your own Docker")
    return where


@router.post("/api/env/competitions/{competition_id}/sessions")
async def start_attempt(competition_id: str, request: Request, who: Principal = Depends(_runner)):
    """A person (alone or for a team they are on) or an agent token (for its own team) starts an attempt."""
    from gymhub.envtasks import service

    body = await request.json()
    store = _store()
    competition = _competition(store, competition_id)
    if "policy_id" in body:
        # A previously rendered page may outlive an admin edit or a board instance's cache.
        competition = store.get("competitions", competition["competition_id"])
        if not competition or body["policy_id"] != competitions.attempt_policy(competition)["id"]:
            raise HTTPException(409, "The challenge changed. Refresh and review the new rules before starting.")
    entrant = playing_as(store, who, str(body.get("entrant_id") or ""))
    user = who.user
    try:
        session = competitions.start(store, user.uid, user.name or user.email.split("@")[0], competition,
                                     str(body.get("gym", "")), str(body.get("slug", "")),
                                     entrant=entrant, started_by=who.started_by, where=_where(store, body))
    except (competitions.CompetitionError, service.SessionError) as exc:
        raise HTTPException(exc.status, str(exc)) from None
    version = store.get("task_versions", session["task_version_id"]) or {}
    return {"session": _session_view(store, session),
            "task": {key: version.get(key) for key in ("id", "image", "env", "digest")}}


@router.post("/api/env/competitions/{competition_id}/reverify")
async def reverify_top(competition_id: str, request: Request, admin: User = Depends(require_admin)):
    """Run the hidden tests again on the top entrants' best attempts (threat T3); the lower reward stands."""
    body = await request.json() if (await request.body()) else {}
    store = _store()
    jobs = competitions.reverify(store, _competition(store, competition_id), int(body.get("top") or 10), admin.email or "")
    return {"queued": len(jobs), "jobs": jobs}


@router.put("/api/env/competitions/{competition_id}")
async def set_competition(competition_id: str, request: Request, _admin: User = Depends(require_admin)):
    body = await request.json()
    tasks = [(str(t.get("gym", "")), str(t.get("slug", ""))) for t in body.get("tasks") or [] if isinstance(t, dict)]
    try:
        doc = competitions.set_week(_store(), competition_id, tasks, str(body.get("title") or ""),
                                    int(body.get("attempt_limit") or 0),
                                    budget=body.get("budget") if isinstance(body.get("budget"), dict) else None)
    except competitions.CompetitionError as exc:
        raise HTTPException(exc.status, str(exc)) from None
    return {"competition": {key: doc.get(key) for key in PUBLIC}}
