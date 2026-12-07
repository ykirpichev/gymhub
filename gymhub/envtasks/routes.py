"""The board's environment-task API (RFC 001, M1: local sessions). Mounted only with GYMHUB_ENV_TASKS=1.

    GET  /api/env/tasks                          the published tasks (env_tasks/)
    GET  /api/env/tasks/{gym}/{slug}             one task's public page + your sessions and results
    POST /api/env/sessions                       {gym, slug}: a local session (your own Docker)
    GET  /api/env/sessions/{id}                  its state, submission and result
    POST /api/env/sessions/{id}/submit           body: the workspace tar (`gymhub.cli task submit`, or the
                                                 file `gymhub.cli task snapshot` wrote, uploaded on the
                                                 task page); header Idempotency-Key
    POST /api/env/sessions/{id}/cancel

Signed-in users, or a personal API token (`publisher`), with permission to run code (`can_run`).
Nothing here returns task/ files, verifier refs or worker details.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request

from gymhub.board.auth import User, can_run, publisher
from gymhub.envtasks import service

router = APIRouter()

SESSION_FIELDS = ("session_id", "task_version_id", "gym", "slug", "mode", "state", "created_at", "started_at",
                  "deadline", "submission_id", "fault", "error", "competition_id")
RESULT_FIELDS = ("status", "reward", "components", "tier", "verify_ms", "finished_at")
VERSION_FIELDS = ("id", "gym_id", "task_id", "title", "difficulty", "summary", "statement", "hints", "editorial",
                  "minutes", "concepts", "env", "gym_title", "track", "license", "source_url", "digest", "image")


def _store():
    from gymhub.board import app

    return app.store


def _runner(user: User = Depends(publisher)) -> User:
    if not can_run(user):
        raise HTTPException(403, "Running code is not enabled for your account on this board")
    return user


def _current_version(store, gym: str, slug: str) -> dict:
    pointer = store.get("env_tasks", f"{gym}__{slug}")
    version = store.get("task_versions", pointer["version"]) if pointer else None
    if not version:
        raise HTTPException(404, "No such task")
    return version


def _own_session(store, session_id: str, user: User) -> dict:
    session = store.get("sessions", session_id)
    if not session or (session.get("uid") != user.uid and not user.is_admin):
        raise HTTPException(404, "No such session")
    return service.refresh(store, session)


def _session_view(store, session: dict) -> dict:
    out = {key: session.get(key) for key in SESSION_FIELDS}
    result = store.get("results", session["submission_id"]) if session.get("submission_id") else None
    out["result"] = {key: result.get(key) for key in RESULT_FIELDS} if result else None
    if result and result.get("status") in ("infra_error", "verifier_error"):
        out["result"]["message"] = "The verification failed on our side: this attempt is not scored. Start a new session to try again."
    return out


@router.get("/api/env/tasks")
def list_tasks(_user: User = Depends(publisher)):
    rows = [doc for _id, doc in _store().recent("env_tasks", "order", 500)]
    rows.sort(key=lambda doc: (doc.get("gym", ""), doc.get("order", 0)))
    return {"tasks": rows}


@router.get("/api/env/tasks/{gym}/{slug}")
def task_page(gym: str, slug: str, user: User = Depends(publisher)):
    store = _store()
    version = _current_version(store, gym, slug)
    mine = sorted((doc for _id, doc in store.where("sessions", "uid", user.uid)
                   if doc.get("gym") == gym and doc.get("slug") == slug), key=lambda doc: -doc.get("created_at", 0))
    return {"task": {key: version.get(key) for key in VERSION_FIELDS},
            "sessions": [_session_view(store, service.refresh(store, doc)) for doc in mine[:20]]}


@router.post("/api/env/sessions")
async def new_session(request: Request, user: User = Depends(_runner)):
    body = await request.json()
    store = _store()
    version = _current_version(store, str(body.get("gym", "")), str(body.get("slug", "")))
    if "practice" not in (version.get("modes") or []):
        raise HTTPException(409, "This task is not open for practice")
    try:
        session = service.create_session(store, user.uid, user.name or user.email.split("@")[0], version)
    except service.SessionError as exc:
        raise HTTPException(exc.status, str(exc)) from None
    return {"session": _session_view(store, session), "task": {key: version.get(key) for key in ("id", "image", "env", "digest")}}


@router.get("/api/env/sessions/{session_id}")
def get_session(session_id: str, user: User = Depends(publisher)):
    store = _store()
    return {"session": _session_view(store, _own_session(store, session_id, user))}


@router.post("/api/env/sessions/{session_id}/submit")
async def submit(session_id: str, request: Request, user: User = Depends(_runner)):
    from gymhub.blobs import open_blobs

    store = _store()
    session = _own_session(store, session_id, user)
    if session.get("uid") != user.uid:
        raise HTTPException(403, "Only the session's owner submits")
    length = int(request.headers.get("content-length") or 0)
    if length > service.MAX_SNAPSHOT_UPLOAD:
        raise HTTPException(413, f"The snapshot is over {service.MAX_SNAPSHOT_UPLOAD // (1024 * 1024)} MiB")
    data = await request.body()
    try:
        submission = service.submit(store, open_blobs(), session, data, request.headers.get("idempotency-key", ""))
    except service.SessionError as exc:
        raise HTTPException(exc.status, str(exc)) from None
    from gymhub.board import workers

    workers.record_activity()  # wake the task hosts: a verification is waiting
    workers.record_activity(user)  # and the submitter's own
    return {"submission_id": submission["submission_id"], "snapshot": submission["snapshot"],
            "session": _session_view(store, store.get("sessions", session_id))}


@router.post("/api/env/sessions/{session_id}/cancel")
def cancel(session_id: str, user: User = Depends(publisher)):
    store = _store()
    return {"session": _session_view(store, service.cancel(store, _own_session(store, session_id, user)))}

