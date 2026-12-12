"""Human-facing hosted preview, launch, status, and stop. Execution requires the pilot gates."""

import os

from fastapi import APIRouter, Depends, HTTPException, Request

from gymhub.board.auth import can_run
from gymhub.envtasks import hosted, hosted_runs
from gymhub.envtasks.teams import Principal, principal

router = APIRouter()


def _planner(who: Principal = Depends(principal)) -> Principal:
    if os.environ.get("GYMHUB_HOSTED_AGENTS") not in ("preview", "pilot"):
        raise HTTPException(404, "Hosted-agent planning is not enabled")
    if who.agent:
        raise HTTPException(403, "Only a person can plan hosted agents")
    if not can_run(who.user):
        raise HTTPException(403, "Running code is not enabled for your account on this board")
    return who


@router.get("/api/env/hosted-agents/catalog")
def catalog(_who: Principal = Depends(_planner)):
    return catalog_for(_who.user.uid)


def catalog_for(uid: str) -> dict:
    result = hosted.catalog()
    for model in result["models"]:
        model["reservation_nano"] = hosted_runs.nano(hosted.estimate_usd(
            model["id"], input_tokens=hosted_runs.CONTEXT_TOKENS, output_tokens=hosted_runs.OUTPUT_TOKENS))
    try:
        hosted_runs.settings()
        result["launch_available"] = uid in os.environ.get("GYMHUB_HOSTED_SPONSORS", "").split(",")
    except hosted.PlanError:
        pass
    return result


@router.post("/api/env/sessions/{session_id}/hosted-agents/preview")
async def preview(session_id: str, request: Request, who: Principal = Depends(_planner)):
    from gymhub.envtasks import routes

    store = routes._store()
    session = routes._own_session(store, session_id, who)
    routes._writable(session, who)
    try:
        body = await request.json()
    except ValueError:
        raise HTTPException(400, "Send a JSON object") from None
    try:
        plan = hosted.preview(session, store.get("entrants", session.get("entrant_id") or "") or {}, who.user.uid, body)
        plan["launch_available"] = catalog(who)["launch_available"]
        if plan["launch_available"]:
            plan["blockers"] = []
        return {"plan": plan}
    except hosted.PlanError as exc:
        raise HTTPException(exc.status, str(exc)) from None


@router.post("/api/env/sessions/{session_id}/hosted-agents/runs")
async def launch(session_id: str, request: Request, who: Principal = Depends(_planner)):
    from gymhub.envtasks import routes

    store = routes._store()
    routes._writable(routes._own_session(store, session_id, who), who)
    try:
        body = await request.json()
    except ValueError:
        raise HTTPException(400, "Send a JSON object") from None
    try:
        return hosted_runs.launch(store, session_id, who.user.uid, body, request.headers.get("idempotency-key", ""))
    except hosted.PlanError as exc:
        raise HTTPException(exc.status, str(exc)) from None


@router.get("/api/env/sessions/{session_id}/hosted-agents/runs")
def status(session_id: str, who: Principal = Depends(principal)):
    from gymhub.envtasks import routes

    store = routes._store()
    session = routes._own_session(store, session_id, who)
    if who.agent:
        raise HTTPException(403, "Hosted run controls are for people")
    return status_view(store, session)


def status_view(store, session):
    """Public counters for a human already authorized to read the session."""
    from gymhub.envtasks import budget

    session_id = session["session_id"]
    doc = store.get(hosted_runs.COLLECTION, session_id)
    if not doc:
        return {"session_id": session_id, "runs": []}
    return {**hosted_runs.view(doc), "usage": budget.hosted_usage(store, session, doc)}


@router.post("/api/env/sessions/{session_id}/hosted-agents/runs/{run_id}/stop")
def stop(session_id: str, run_id: str, who: Principal = Depends(principal)):
    from gymhub.envtasks import routes, teamwork

    store = routes._store()
    session = routes._own_session(store, session_id, who)
    doc = store.get(hosted_runs.COLLECTION, session_id) or {}
    run = doc.get("runs", {}).get(run_id)
    if not run:
        raise HTTPException(404, "No such hosted run")
    if who.agent or (run["sponsor"] != who.user.uid
                     and "lead" not in teamwork.roles_of(session, who.user.uid)):
        raise HTTPException(403, "Only the sponsor or human lead can stop this run")
    # Stop works with the launch flag off, or after can_run was revoked.
    hosted_runs.stop(store, session_id, run_id)
    return hosted_runs.view(store.get(hosted_runs.COLLECTION, session_id))
