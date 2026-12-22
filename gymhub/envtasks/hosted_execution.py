"""Machine-facing routes, accepting only dedicated hosted scope credentials."""

import hmac
import os

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse, Response
from starlette.concurrency import run_in_threadpool

from gymhub.envtasks import hosted_gateway, hosted_runs as runs, mcp, rosters, teamboard, teamwork
from gymhub.envtasks.teams import Principal

router = APIRouter()
TOOLS = [t for t in mcp.TOOLS if t[0] not in {"submit_main", "assign", "add_card", "decide"}]


def _store():
    from gymhub.envtasks import routes
    return routes._store()


def _token(request: Request) -> str:
    return request.headers.get("authorization", "").removeprefix("Bearer ")


def _fail(exc):
    raise HTTPException(exc.status, str(exc)) from None


def _dispatcher(request: Request):
    expected = os.environ.get("GYMHUB_HOSTED_DISPATCH_KEY", "")
    if len(expected) < 32 or not hmac.compare_digest(_token(request), "hd_" + expected):
        raise HTTPException(401, "Invalid hosted dispatcher credential")


@router.post("/api/env/hosted-worker/poll")
def poll(_auth=Depends(_dispatcher)):
    from gymhub.board.app import fuse

    return {"runs": runs.sweep(_store(), idle_backoff=True, paused=fuse.recheck_staging_pause)}


@router.post("/api/env/hosted-worker/{session_id}/{run_id}/claim")
def claim(session_id: str, run_id: str, _auth=Depends(_dispatcher)):
    try:
        return JSONResponse(runs.claim(_store(), session_id, run_id), headers={"Cache-Control": "no-store"})
    except runs.Error as exc:
        _fail(exc)


@router.post("/api/env/hosted-worker/{session_id}/{run_id}/cleaned")
def cleaned(session_id: str, run_id: str, _auth=Depends(_dispatcher)):
    """Dispatcher confirms the sandbox was terminated; never frees an uncertain inference charge."""
    try:
        return runs.heartbeat(_store(), session_id, run_id, finished=True, failed=True)
    except runs.Error as exc:
        _fail(exc)


@router.post("/api/env/hosted/{session_id}/{run_id}/control")
async def control(session_id: str, run_id: str, request: Request):
    store = _store()
    try:
        runs.authenticate(store, _token(request), "control", session_id, run_id, active=False)
        body = await request.json()
        if (not isinstance(body, dict) or set(body) - {"sandbox_id", "finished", "failed"}
                or not isinstance(body.get("sandbox_id", ""), str) or len(body.get("sandbox_id", "")) > 200
                or any(type(body[k]) is not bool for k in ("finished", "failed") if k in body)):
            raise runs.Error(400, "Invalid worker heartbeat")
        return runs.heartbeat(store, session_id, run_id, **body)
    except runs.Error as exc:
        _fail(exc)
    except ValueError:
        raise HTTPException(400, "Send a JSON object") from None


@router.post("/api/env/hosted/{session_id}/{run_id}/v1/chat/completions")
async def completions(session_id: str, run_id: str, request: Request):
    # Bound incoming bodies before JSON parsing. Never accept compressed request bodies.
    if request.headers.get("content-encoding", "identity") != "identity":
        raise HTTPException(400, "Compressed inference requests are not supported")
    data = bytearray()
    async for chunk in request.stream():
        data.extend(chunk)
        if len(data) > hosted_gateway.MAX_BODY:
            raise HTTPException(413, "Inference request is too large")
    import json
    try:
        body = json.loads(data)
        return await hosted_gateway.response(_store(), session_id, run_id, _token(request), body)
    except runs.Error as exc:
        _fail(exc)
    except (ValueError, TypeError):
        raise HTTPException(400, "Invalid JSON request or provider response") from None
    except Exception:
        # Transport errors can contain upstream URLs or credentials. Never echo them.
        raise HTTPException(502, "Inference failed; any accepted request remains reserved for reconciliation") from None


@router.get("/api/env/hosted/{session_id}/{run_id}/mcp")
def no_stream(session_id: str, run_id: str):
    return Response(status_code=405, headers={"Allow": "POST"})


@router.post("/api/env/hosted/{session_id}/{run_id}/mcp")
async def tools(session_id: str, run_id: str, request: Request):
    store = _store()
    try:
        run = runs.authenticate(store, _token(request), "mcp", session_id, run_id)
        session, user = runs.eligible(store, session_id, run)
    except runs.Error as exc:
        _fail(exc)
    try:
        body = await request.json()
    except ValueError:
        return mcp._reply(None, error={"code": -32700, "message": "Parse error"})
    if not isinstance(body, dict) or body.get("jsonrpc") != "2.0":
        return mcp._reply(None, error={"code": -32600, "message": "One JSON-RPC 2.0 message per request"})
    rid, method, params = body.get("id"), body.get("method"), body.get("params", {})
    if not isinstance(params, dict):
        return mcp._reply(rid, error={"code": -32602, "message": "params must be an object"})
    if "id" not in body:
        return Response(status_code=202)
    if method == "initialize":
        return mcp._reply(rid, {"protocolVersion": params.get("protocolVersion") if params.get("protocolVersion") in mcp.VERSIONS else mcp.VERSIONS[0],
                               "capabilities": {"tools": {"listChanged": False}},
                               "serverInfo": {"name": "gymhub", "version": "1"},
                               "instructions": f"You are {run['seat']}. The human lead submits the attempt. "
                               "Your run ends when your first change lands on main. Include your test results "
                               "in the merge request.\n" + mcp.HOSTED_INSTRUCTIONS})
    if method == "gymhub/wake":
        return mcp._reply(rid, await run_in_threadpool(teamboard.hosted_wake, store, session, run["seat"], run_id))
    if method == "ping":
        return mcp._reply(rid, {})
    if method == "tools/list":
        return mcp._reply(rid, {"tools": [{"name": name, "description": ("Read new messages and tasks. Call first and during work." if name == "inbox" else description),
                                          "inputSchema": {**schema, "properties": {k: v for k, v in schema["properties"].items() if k != "as"}},
                                          "annotations": mcp._hints(name)} for name, description, schema in TOOLS]})
    if method != "tools/call":
        return mcp._reply(rid, error={"code": -32601, "message": "Method not found"})
    args, name = params.get("arguments", {}), params.get("name")
    if not isinstance(args, dict) or "as" in args or not isinstance(name, str) or name not in {t[0] for t in TOOLS}:
        return mcp._reply(rid, {"content": [{"type": "text", "text": "Tool or seat override is not allowed for this hosted run"}], "isError": True})
    member = next(m for m in session["entrant"]["members"] if m["kind"] == "agent" and m["id"] == run["seat"])
    who = Principal(user=user, agent=rosters.Agent(run_id, session["entrant_id"], member, run["sponsor"], session_id))
    try:
        text = await run_in_threadpool(mcp.call, store, session, run["seat"], who, name, args, hosted_run_id=run_id)
        if name != "inbox":
            signal = await run_in_threadpool(teamboard.hosted_wake, store, session, run["seat"], run_id)
            if signal["message"]:
                text += "\nGymHub: new chat waiting. Call inbox before continuing."
        failed = False
    except mcp.Wait as exc:
        text, failed = str(exc), False
    except (teamwork.TeamError, teamboard.BoardError, ValueError, TypeError) as exc:
        text, failed = str(exc), True
    return mcp._reply(rid, {"content": [{"type": "text", "text": text}], "isError": failed})
