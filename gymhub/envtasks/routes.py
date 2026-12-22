"""The board's environment-task API (RFC 001, M1: local sessions). Mounted only with GYMHUB_ENV_TASKS=1.

    GET  /api/env/tasks                          the published tasks (env_tasks/)
    GET  /api/env/tasks/{gym}/{slug}             one task's public page + your sessions and results
    POST /api/env/sessions                       {gym, slug, where}: "local" (your own Docker, the default) or
                                                 "remote" (a browser terminal on the board's Modal host, remote.py)
    GET  /api/env/sessions/{id}                  its state, submission and result
    POST /api/env/sessions/{id}/submit           body: the workspace tar (`gymhub.cli task submit`, or the
                                                 file `gymhub.cli task snapshot` wrote, uploaded on the
                                                 task page); header Idempotency-Key. A remote session
                                                 sends no body: its host saves the workspace.
    POST /api/env/sessions/{id}/cancel

Signed-in users, a personal API token (`publisher`), or an agent token (ga_..., teams.py) acting for
its team, with permission to run code (`can_run`; an agent's is its team owner's). POST /api/env/sessions
takes an optional `entrant_id` (a team you are on; an agent token always plays for its own team).
A session is shared by its frozen roster: any member (or the team's owner) can read, submit and cancel
it. Rosters and agent tokens: teams.py. Agent clients: docs/design/stateful-tasks/agent-api.md.
Nothing here returns task/ files, verifier refs, worker details or other people's uids.
"""

from __future__ import annotations

import os
import time

from fastapi import APIRouter, Depends, HTTPException, Request

from gymhub.board.auth import User, can_run, require_admin
from gymhub.envtasks import contracts, practice_review, rosters, service, teams
from gymhub.envtasks.catalog import PUBLISHED_DOC
from gymhub.envtasks.teams import Principal, principal

router = APIRouter()
router.include_router(teams.router)


def _team_routes():
    from gymhub.envtasks import team_routes  # RFC 002: roles and the merge queue of team tasks

    return team_routes.router


router.include_router(_team_routes())


def _board_routes():
    from gymhub.envtasks import teamboard_routes  # RFC 003: cards, asks, the record and the inbox of a team

    return teamboard_routes.router


router.include_router(_board_routes())


def _mcp_routes():
    from gymhub.envtasks import mcp  # RFC 003: an attempt's MCP server, for any agent that speaks MCP

    return mcp.router


router.include_router(_mcp_routes())


def _profile_routes():
    from gymhub.envtasks import profile_routes  # RFC 002 step 4: the skill profile

    return profile_routes.router


router.include_router(_profile_routes())


def _hosted_routes():
    from gymhub.envtasks import hosted_routes

    return hosted_routes.router


router.include_router(_hosted_routes())


def _hosted_execution_routes():
    from gymhub.envtasks import hosted_execution

    return hosted_execution.router


router.include_router(_hosted_execution_routes())


def _scenario_routes():
    from gymhub.envtasks import scenarios  # #289: practice scenarios for leading and reviewing agent work

    return scenarios.router


router.include_router(_scenario_routes())


def _mode_routes():
    from gymhub.envtasks import practice_modes  # #288: Coach, Pair programmer, Autonomous, Team lead

    return practice_modes.router


router.include_router(_mode_routes())


def _outcome_routes():
    from gymhub.envtasks import outcome  # #290: what an attempt achieved and what it cost

    return outcome.router


router.include_router(_outcome_routes())


def _replay_share_routes():
    from gymhub.envtasks import replay_share  # #291: share a sanitized replay by consent, revocable

    return replay_share.router


router.include_router(_replay_share_routes())

SESSION_FIELDS = ("session_id", "task_version_id", "gym", "slug", "mode", "state", "created_at", "started_at",
                  "deadline", "submission_id", "fault", "error", "entrant_id", "started_by", "competition_id",
                  "where", "submit_requested_at", "submit_error", "team")
RESULT_FIELDS = ("status", "reward", "components", "tier", "verify_ms", "elapsed_ms", "finished_at")
VERSION_FIELDS = ("id", "gym_id", "task_id", "title", "difficulty", "summary", "statement", "hints", "editorial",
                  "minutes", "concepts", "modes", "env", "gym_title", "track", "license", "source_url", "digest", "image", "team")


def _store():
    from gymhub.board import app

    return app.store


def _runner(who: Principal = Depends(principal)) -> Principal:
    if not can_run(who.user):
        raise HTTPException(403, "Running code is not enabled for your account on this board")
    return who


def _current_version(store, gym: str, slug: str) -> dict:
    pointer = store.get("env_tasks", f"{gym}__{slug}")
    version = store.get("task_versions", pointer["version"]) if pointer else None
    if not version:
        raise HTTPException(404, "No such task")
    return version


def _own_session(store, session_id: str, who: Principal, refresh: bool = True) -> dict:
    """The session if `who` may read it, else 404. `refresh=False`: the same check without service.refresh
    (which may expire or fail the session, queue a remote stop or cancel a job, and nudge the hosts), for
    strictly read-only views; the session is returned as stored."""
    session = store.get("sessions", session_id)
    if not session or not (service.may_read(session, uid=who.user.uid, agent=who.agent)
                           or (who.user.is_admin and not who.agent)):
        raise HTTPException(404, "No such session")
    return service.refresh(store, session) if refresh else session


def _writable(session: dict, who: Principal) -> None:
    if not service.may_write(session, uid=who.user.uid, agent=who.agent) and not (who.user.is_admin and not who.agent):
        raise HTTPException(403, "Only the session's team submits or cancels it")


def _session_view(store, session: dict, *, review=False) -> dict:
    from gymhub.envtasks import budget

    out = {key: session.get(key) for key in SESSION_FIELDS}
    out["where"] = session.get("where") or "local"
    # The terminal link is the key to the live workspace: only while it is open (readers only reach here).
    out["terminal_url"] = session.get("terminal_url") if session.get("state") in ("ready", "running") else None
    out["ide_url"] = (session.get("ide_url") or None) if session.get("state") in ("ready", "running") else None
    out["entrant"] = rosters.public_roster(session.get("entrant") or {})
    if not session.get("team"):  # a single task: its agents connect on the page (solo_mcp.py); when each was last heard from
        heard = session.get("agents_heard") or {}
        out["agents"] = [{**{k: m.get(k) for k in ("id", "name", "model", "harness")}, "heard_at": heard.get(m.get("id"), 0)}
                         for m in (session.get("entrant") or {}).get("members") or [] if m.get("kind") == "agent"]
    if session.get("pair_messages") and session.get("state") in ("queued", "provisioning", "ready", "running"):
        out["pair_messages"] = session["pair_messages"]
    out["feedback_given"] = bool(session.get("feedback_at"))
    result = store.get("results", session["submission_id"]) if session.get("submission_id") else None
    out["result"] = {key: result.get(key) for key in RESULT_FIELDS} if result else None
    if result and result.get("usage") and (review or session.get("competition_id") or session.get("team")
                                            or any(m.get("kind") == "agent" for m in (session.get("entrant") or {}).get("members") or [])):
        out["result"]["usage"] = budget.result_usage(store, session, result)
    elif not result and (usage := budget.ungraded_usage(store, session)):
        out["usage"] = usage
    if result and result.get("status") in ("infra_error", "verifier_error"):
        out["result"]["message"] = "The verification failed on our side: this attempt is not scored. Start a new session to try again."
    return out


def _practice_passes(store, uid: str, versions: set[str]) -> set[str]:
    """Read only. Team ownership alone does not mean the owner played."""
    passed = set()
    for sid, session in store.where_contains("sessions", "member_uids", uid):
        version = session.get("task_version_id")
        submission = session.get("submission_id")
        if (version not in versions or version in passed or session.get("state") != "completed"
                or session.get("competition_id") or not submission):
            continue
        members = (session.get("entrant") or {}).get("members") or []
        if not any(m.get("kind") == "human" and m.get("id") == uid for m in members):
            continue
        result = store.get("results", submission) or {}
        if (result.get("session_id") == sid and result.get("submission_id") == submission
                and result.get("tier") == "trusted_worker" and result.get("status") == "passed"
                and contracts.valid_reward(result.get("reward"))):
            passed.add(version)
    return passed


TASK_LIST_SECONDS = 300


def _task_list(store) -> list[dict]:
    """Public task pointers only. Look up sessions and passes separately on every request."""
    def fetch():
        rows = [doc for _, doc in store.recent("env_tasks", "order", 500)]
        rows.sort(key=lambda doc: (doc.get("gym", ""), doc.get("order", 0)))
        return rows

    lock = getattr(store, "task_list_lock", None)
    if os.environ.get("GYMHUB_STORE_PREFIX") != "staging-" or lock is None:
        return fetch()

    # Read the publication marker before the list, so a concurrent deploy invalidates
    # this snapshot. The time bound also covers partial or out-of-band updates.
    with lock:
        marker = store.get("settings", PUBLISHED_DOC) or {}
        cache = store.catalog_cache
        if not marker.get("sha"):
            cache.pop("env_tasks", None)
            return fetch()
        cached = cache.get("env_tasks")
        if not cached or cached[0] != marker or time.monotonic() >= cached[1]:
            cached = (marker, time.monotonic() + TASK_LIST_SECONDS, fetch())
            cache["env_tasks"] = cached
        return [dict(row) for row in cached[2]]


@router.get("/api/env/tasks")
def list_tasks(who: Principal = Depends(principal), progress: bool = False):
    store = _store()
    rows = _task_list(store)
    if progress and not who.agent and rows:
        passed = _practice_passes(store, who.user.uid, {row["version"] for row in rows if row.get("version")})
        rows = [{**row, "passed": row.get("version") in passed} for row in rows]
    return {"tasks": rows}


@router.get("/api/env/tasks/{gym}/{slug}")
def task_page(gym: str, slug: str, who: Principal = Depends(principal)):
    store = _store()
    version = _current_version(store, gym, slug)
    if who.agent:
        found = store.where_all("sessions", {"entrant_id": who.agent.entrant_id, "gym": gym, "slug": slug})
    else:  # your own and your teams' sessions (member_uids holds the starter, the owner and the members)
        # Legacy sessions may lack member_uids. Limit that compatibility query to this task.
        found = dict(store.where_all("sessions", {"uid": who.user.uid, "gym": gym, "slug": slug}))
        found.update({doc["session_id"]: doc for _id, doc in store.where_contains("sessions", "member_uids", who.user.uid)})
        found = list(found.items())
    mine = sorted((doc for _id, doc in found if doc.get("gym") == gym and doc.get("slug") == slug
                   and service.may_read(doc, uid=who.user.uid, agent=who.agent)),
                  key=lambda doc: -doc.get("created_at", 0))
    from gymhub.envtasks import budget, remote

    sessions = []
    for doc in mine[:20]:
        session = service.refresh(store, doc)
        review = not who.agent and practice_review.eligible(session, version, who.user.uid)
        item = _session_view(store, session, review=review)
        if review:
            item["reviewable"] = True
        sessions.append(item)
    return {"task": {key: version.get(key) for key in VERSION_FIELDS}, "practice_budget": dict(budget.DEFAULT), "sessions": sessions,
            "remote": {"available": remote.available(store) and bool(version.get("image")),
                       "wall_sec": int((version.get("limits") or {}).get("wall_sec") or 2700),
                       "idle_sec": remote.IDLE_SEC}}


@router.get("/api/env/sessions/{first}/compare/{second}")
def compare_solutions(first: str, second: str, request: Request, who: Principal = Depends(principal)):
    import tarfile

    from gymhub.blobs import BlobMissing, open_blobs
    from gymhub.envtasks import snapshot

    if who.agent or request.headers.get("authorization"):
        raise HTTPException(403, "Sign in through the board to compare solutions")
    store, uid = _store(), who.user.uid
    unavailable = HTTPException(404, "No comparable solutions available")
    a, b = (store.get("sessions", sid) for sid in (first, second))
    if (first == second or not a or not b or a.get("session_id") != first or b.get("session_id") != second
            or a.get("uid") != uid or b.get("uid") != uid or not a.get("gym") or not a.get("slug")):
        raise unavailable
    version = _current_version(store, a["gym"], a["slug"])
    if not all(practice_review.eligible(doc, version, uid) for doc in (a, b)):
        raise unavailable
    left, right = (practice_review.receipt(store, doc, uid) for doc in (a, b))
    if not left or not right or left[1] != right[1]:
        raise unavailable
    try:
        files = practice_review.compare(open_blobs(), left[0], right[0], practice_review.paths(version))
    except (BlobMissing, snapshot.BadSnapshot, tarfile.TarError, OSError, RuntimeError):
        raise HTTPException(409, "Saved code unavailable. The recorded results are still available.") from None
    return {"files": files}


def playing_as(store, who: Principal, wanted: str) -> dict | None:
    """The entrant a new session plays for: an agent token always plays for its own team; a person for
    a team they are a human member of, a team of agents only that they own, or alone (None)."""
    if who.agent:
        if wanted and wanted != who.agent.entrant_id:
            raise HTTPException(403, "An agent token plays only for its own team")
        entrant = rosters.get(store, who.agent.entrant_id)
        if not entrant:
            raise HTTPException(401, "This agent's team was archived")
        return entrant
    if wanted and wanted != rosters.SOLO_PREFIX + who.user.uid:
        entrant = rosters.get(store, wanted)
        # ... or for a team of agents only that they own (a swarm they run without playing themselves)
        swarm = bool(entrant) and entrant.get("owner_uid") == who.user.uid and all(m["kind"] == "agent" for m in entrant["members"])
        if not entrant or not (swarm or any(m["kind"] == "human" and m["id"] == who.user.uid for m in entrant["members"])):
            raise HTTPException(404, "No such team, or you are not on it")
        return entrant
    return None


@router.post("/api/env/sessions")
async def new_session(request: Request, who: Principal = Depends(_runner)):
    body = await request.json()
    store = _store()
    version = _current_version(store, str(body.get("gym", "")), str(body.get("slug", "")))
    if "practice_version" in body and body["practice_version"] != version["id"]:
        raise HTTPException(409, "The practice task changed. Refresh and review the new version before starting.")
    if "practice" not in (version.get("modes") or []):
        raise HTTPException(409, "This task is not open for practice")
    user = who.user
    name = user.name or user.email.split("@")[0]
    entrant = playing_as(store, who, str(body.get("entrant_id") or ""))
    where = str(body.get("where") or "local")
    if where not in ("local", "remote"):
        raise HTTPException(400, 'where is "local" or "remote"')
    if where == "remote":
        from gymhub.envtasks import remote

        if not remote.available(store):
            raise HTTPException(503, "Browser workspaces are not available on this board right now: run the task in your own Docker")
    try:
        session = service.create_session(store, user.uid, name, version, entrant=entrant, started_by=who.started_by,
                                         where=where)
    except service.SessionError as exc:
        raise HTTPException(exc.status, str(exc)) from None
    return {"session": _session_view(store, session), "task": {key: version.get(key) for key in ("id", "image", "env", "digest")}}


@router.get("/api/env/sessions/{session_id}")
def get_session(session_id: str, who: Principal = Depends(principal)):
    store = _store()
    return {"session": _session_view(store, _own_session(store, session_id, who))}


def _cost(request: Request) -> float | None:
    """An agent's own declared spend for the attempt (X-Agent-Cost-Usd); unknown is None, never 0."""
    raw = request.headers.get("x-agent-cost-usd")
    if raw in (None, ""):
        return None
    try:
        value = float(raw)
    except ValueError:
        raise HTTPException(400, "X-Agent-Cost-Usd must be a number of US dollars") from None
    if not 0 <= value < 1e6:
        raise HTTPException(400, "X-Agent-Cost-Usd must be between 0 and 1000000")
    return round(value, 6)


@router.post("/api/env/sessions/{session_id}/submit")
async def submit(session_id: str, request: Request, who: Principal = Depends(_runner)):
    from gymhub.blobs import open_blobs

    store = _store()
    session = _own_session(store, session_id, who)
    _writable(session, who)
    if session.get("where") == "remote":
        try:
            session = service.request_snapshot(store, session, request.headers.get("idempotency-key", ""),
                                               submitted_by=who.started_by, agent_cost_usd=_cost(request))
        except service.SessionError as exc:
            raise HTTPException(exc.status, str(exc)) from None
        return {"submission_id": session.get("submission_id") or None, "snapshot": None,
                "session": _session_view(store, store.get("sessions", session_id))}
    length = int(request.headers.get("content-length") or 0)
    if length > service.MAX_SNAPSHOT_UPLOAD:
        raise HTTPException(413, f"The snapshot is over {service.MAX_SNAPSHOT_UPLOAD // (1024 * 1024)} MiB")
    cost = _cost(request)
    data = await request.body()
    try:
        submission = service.submit(store, open_blobs(), session, data, request.headers.get("idempotency-key", ""),
                                    submitted_by=who.started_by, agent_cost_usd=cost)
    except service.SessionError as exc:
        raise HTTPException(exc.status, str(exc)) from None
    from gymhub.board import workers

    workers.record_activity()  # wake the task hosts: a verification is waiting
    workers.record_activity(who.user)  # and the submitter's own (an agent's: its team owner's)
    return {"submission_id": submission["submission_id"], "snapshot": submission["snapshot"],
            "session": _session_view(store, store.get("sessions", session_id))}


@router.post("/api/env/sessions/{session_id}/chat")
async def pair_chat(session_id: str, request: Request, who: Principal = Depends(_runner)):
    from gymhub.envtasks import solo_mcp

    store = _store()
    session = _own_session(store, session_id, who)
    if who.agent or not solo_mcp.paired(session) or not any(
            m["kind"] == "human" and m["id"] == who.user.uid for m in session["entrant"]["members"]):
        raise HTTPException(403, "Only the human partner can send messages here.")
    body = await request.json()
    try:
        messages = solo_mcp.message(store, session_id, who.user.uid, "human", body.get("text") if isinstance(body, dict) else None)
    except solo_mcp.SoloError as exc:
        raise HTTPException(409, str(exc)) from None
    return {"messages": messages}


@router.post("/api/env/sessions/{session_id}/cancel")
def cancel(session_id: str, who: Principal = Depends(principal)):
    store = _store()
    session = _own_session(store, session_id, who)
    _writable(session, who)
    return {"session": _session_view(store, service.cancel(store, session))}


@router.get("/api/env/admin/pilot")
def pilot_report(_admin: User = Depends(require_admin)):
    """Pilot analytics and the Modal estimate (envtasks/spend.py), for the admin's Tasks page."""
    from gymhub.envtasks import feedback, spend

    store = _store()
    return {**spend.report(store), "feedback": feedback.summary(store)}


@router.post("/api/env/admin/wake")
def wake_task_hosts(_admin: User = Depends(require_admin)):
    """Start the on-demand task hosts now (they have no schedule): picks up anything a lost wake left."""
    from gymhub.envtasks import remote

    store = _store()
    remote.wake_hosts(store)
    return {"hosts": len([doc for doc in remote.hosts(store) if (doc.get("capabilities") or {}).get("wake_url")])}


@router.post("/api/env/sessions/{session_id}/feedback")
async def give_feedback(session_id: str, request: Request, who: Principal = Depends(principal)):
    """A person's answers after a scored attempt (envtasks/feedback.py), and optionally a call with us."""
    from gymhub.board.auth import load_user
    from gymhub.envtasks import feedback

    if who.agent:
        raise HTTPException(403, "Feedback is for the people on the team")
    store = _store()
    session = _own_session(store, session_id, who)
    if not service.may_read(session, uid=who.user.uid, agent=None):  # not an admin's view of someone else's
        raise HTTPException(404, "No such session")
    body = await request.json()
    if not isinstance(body, dict):
        raise HTTPException(400, "Send a JSON object")
    try:
        feedback.submit(store, session, who.user.uid, body, load_user(who.user.uid))
    except feedback.FeedbackError as exc:
        raise HTTPException(exc.status, str(exc)) from None
    return {"ok": True}


@router.post("/api/env/admin/interviews/{uid}")
async def interview_contacted(uid: str, request: Request, _admin: User = Depends(require_admin)):
    from gymhub.envtasks import feedback

    body = await request.json()
    if not feedback.mark_contacted(_store(), uid, bool((body or {}).get("contacted"))):
        raise HTTPException(404, "No such interview request")
    return {"ok": True}
