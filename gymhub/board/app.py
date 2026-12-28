"""Control board: lists gyms and exercises, takes submissions, shows results.

It never runs user code. It writes job documents; the runner on your GPU machine picks them up.

    GYMHUB_STORE=sqlite:.cache/gymhub/dev.db GYMHUB_AUTH=dev uvicorn gymhub.board.app:app --port 8080
"""

import asyncio
import copy
import hashlib
import json
import logging
import os
import re
import threading
import time
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse, RedirectResponse, StreamingResponse
from starlette.concurrency import run_in_threadpool
from pydantic import BaseModel, Field

from gymhub import accounts, catalog, flashweek, guard, gpufallback, gymaccess, gymmd, gymversions, health, jobqueue, llm, medals, metrics, packages, quotas, reviews, routing, tutor
from gymhub.blobs import open_blobs
from gymhub.board import auth, authoring, gyms, legal, planner, poolmachines, runtargets, seo, workers
from gymhub.board import diagnostics
from gymhub.board import mocks
from gymhub.board import family, mock_history, ml_solutions
from gymhub.board import library, study
from gymhub.board import feedback, learner_reports, paper_agent, papers, reading_email
from gymhub.board.assets import BoardAssets, pack_asset
from gymhub.board.auth import User, current_user, mode, require_admin
from gymhub.store import expires_in, new_id, now, open_store, problem_id

STATIC = Path(__file__).parent / "static"
RUNNER_ONLINE_SECONDS = health.RUNNER_ONLINE_SECONDS  # gymhub/health.py: heartbeats are written every few minutes
ACTIONS = {"run", "test", "bench", "save", "reset", "hint"}
LIST_FIELDS = (*catalog.BROWSE_FIELDS, "benchable")

app = FastAPI(title="GymHub", docs_url=None, redoc_url=None, openapi_url=None)
fuse = guard.Fuse(lambda: store)  # the board's daily usage and limits (gymhub/guard.py)
limiter = guard.Limiter()
store = catalog.Watched(guard.Metered(open_store(), fuse))  # catalog: the gym list cached per instance (gymhub/catalog.py)
health.setup_logging()
app.include_router(workers.router)
app.include_router(gyms.router)
app.include_router(authoring.router)
app.include_router(poolmachines.router)
app.include_router(legal.router)
app.include_router(seo.router)
app.include_router(library.router)
app.include_router(ml_solutions.router)
app.include_router(feedback.router)
app.include_router(learner_reports.router)
app.include_router(paper_agent.router)
app.include_router(papers.router)
app.include_router(reading_email.router)


def _mount_env_tasks() -> None:
    """Environment tasks (RFC 001, docs/design/stateful-tasks/): only with GYMHUB_ENV_TASKS=1 or pilot."""
    if os.environ.get("GYMHUB_ENV_TASKS", "").strip().lower() not in ("1", "pilot"):  # envtasks.mode()
        return
    from gymhub.envtasks import routes

    app.include_router(routes.router)


_mount_env_tasks()


WORKER_PATHS = ("/v1/", "/install.sh")
AGENT_PATHS = "/api/env/"  # agent tokens only (docs/design/stateful-tasks/agent-api.md, "Boards behind IAP")


@app.middleware("http")
async def worker_surface(request: Request, call_next):
    """GYMHUB_SURFACE=workers: serve only the worker API and the installer.

    Behind IAP the board is reachable only with a Google login, which a machine should not hold. The
    same image is deployed a second time without IAP and with this surface, so machines reach the
    board with their worker token alone (deploy/gcp.sh). Agents are machines too: a request with an agent
    token (Bearer ga_...) also reaches the environment-task routes, which give such a token only its own
    team's sessions (envtasks/teams.py). Nothing else (no cookie, no IAP header, no gp_ token) gets past."""
    if os.environ.get("GYMHUB_SURFACE") == "workers" and not request.url.path.startswith(WORKER_PATHS):
        agent = request.url.path.startswith(AGENT_PATHS) and request.headers.get("authorization", "").startswith("Bearer ga_")
        hosted = ((request.url.path.startswith("/api/env/hosted/") and request.headers.get("authorization", "").startswith("Bearer hr_"))
                  or (request.url.path.startswith("/api/env/hosted-worker/") and request.headers.get("authorization", "").startswith("Bearer hd_")))
        if not (agent or hosted):
            return JSONResponse({"detail": "Not found"}, status_code=404)
    return await call_next(request)


def seed_courses() -> dict[str, str]:
    """GYMHUB_COURSES_DIR (set in the hosted image): upload the repository's courses that changed since the
    last deploy (gymhub/courses.py seed_bundles). Machines validate them; nothing runs here."""
    folder = os.environ.get("GYMHUB_COURSES_DIR")
    if not folder or os.environ.get("GYMHUB_SEED_COURSES", "1") == "0" or os.environ.get("GYMHUB_SURFACE") == "workers":
        return {}
    from gymhub import courses

    log = logging.getLogger("gymhub.courses")
    try:
        outcomes = courses.seed_bundles(store, open_blobs(), Path(folder), auth.admin_emails(), log=log.info)
    except Exception:  # noqa: BLE001 - the board serves either way
        log.exception("could not seed the courses")
        return {}
    if outcomes:
        log.info("courses: %s", ", ".join(f"{gym} {outcome}" for gym, outcome in sorted(outcomes.items())))
        if "uploaded" in outcomes.values():
            workers.record_activity()  # an admin's machine validates the new versions
    return outcomes


def _restore_daily_limits():
    # A fresh revision must respect an existing stop before the first member request.
    if mode() in ("app", "iap"):
        fuse.flush()


app.router.on_startup.append(_restore_daily_limits)
app.router.on_startup.append(workers.watch_staging_work)
app.router.on_shutdown.append(workers.stop_staging_watch)


def _seed_courses_at_start():
    # Waited for (up to a minute) because Cloud Run gives a starting instance its CPU, while a thread left
    # running after start may be throttled between requests. An already seeded revision takes one read.
    seeding = threading.Thread(target=seed_courses, name="seed-courses", daemon=True)
    seeding.start()
    seeding.join(timeout=60)


def publish_env_tasks() -> dict:
    """GYMHUB_ENV_TASKS=1: publish the deploy's packed environment-task gyms (<GYMHUB_COURSES_DIR>/env)."""
    folder = os.environ.get("GYMHUB_COURSES_DIR")
    from gymhub import envtasks

    if not envtasks.enabled() or not folder or os.environ.get("GYMHUB_SURFACE") == "workers":
        return {}
    from gymhub.envtasks import catalog as env_catalog

    try:
        published = env_catalog.publish_bundles(store, Path(folder))
    except Exception:  # noqa: BLE001 - the board serves either way
        logging.getLogger("gymhub.envtasks").exception("could not publish the environment tasks")
        return {}
    if published:
        logging.getLogger("gymhub.envtasks").info("environment tasks: %s", published)
    return published


def _prune_runners_at_start():
    """Delete the runners documents nothing uses any more (workers.prune_runners), once per cleanup version."""
    if os.environ.get("GYMHUB_SURFACE") == "workers":
        return
    try:
        deleted = workers.prune_runners(store)
    except Exception:  # noqa: BLE001 - the board serves either way
        logging.getLogger("gymhub.board").exception("could not prune the runners")
        return
    if deleted:
        logging.getLogger("gymhub.board").info("pruned %d unused runners documents: %s", len(deleted), ", ".join(deleted))


_catalog_deferred = False
_catalog_lock = threading.Lock()


def _start_catalog():
    global _catalog_deferred
    if os.environ.get("GYMHUB_SURFACE") == "workers":
        return
    # A cold start for a guest must not seed courses, publish tasks or prune runners.
    _catalog_deferred = fuse.staging_paused() or (mode() == "app" and fuse.guest_write_pause())
    if _catalog_deferred:
        return
    _seed_courses_at_start()
    publish_env_tasks()
    _prune_runners_at_start()


def _resume_catalog():
    # Only the first request after reset should run a deferred startup, even on a warm instance.
    with _catalog_lock:
        if _catalog_deferred and not fuse.resting:
            _start_catalog()


app.router.on_startup.append(_start_catalog)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    # Google's sign-in iframe checks the board origin. Keep paths and queries private.
    google_sign_in = request.url.path == "/" and mode() == "app"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin" if google_sign_in else "same-origin"
    if not seo.indexable(request):  # staging, local boards, and production's run.app address (gymhub/board/seo.py)
        response.headers["X-Robots-Tag"] = "noindex, nofollow"
    elif request.url.path in ("/guest", "/guest/", "/static/index.html"):
        response.headers["X-Robots-Tag"] = "noindex"
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    elif request.url.path.startswith("/static/"):
        # Navigating between public documents reuses the same fingerprinted app shell.
        asset = request.url.path + "?" + request.url.query
        response.headers["Cache-Control"] = ("public, max-age=31536000, immutable"
                                             if asset in _assets and response.status_code == 200 else "no-cache")
    return response


@app.exception_handler(HTTPException)
async def http_error(_request: Request, exc: HTTPException):
    return JSONResponse({"detail": exc.detail}, status_code=exc.status_code, headers=getattr(exc, "headers", None))


def _runner_docs(user: User) -> list[tuple[str, dict]]:
    """The runners documents that matter to this user. On a hosted board with workers only, a member
    can use only their own machines, so only those are read: one query per call instead of every
    machine on the board. Admins, boards with the pool, and local boards (whose own runner has no
    owner) read the 50 most recent. With workers only an admin, too, uses only their own machines."""
    if workers.pools_enabled() or mode() not in ("app", "iap"):
        return store.recent("runners", "heartbeat_at", 50)
    return store.where("runners", "owner_email", user.email)


def _runners(docs: list[tuple[str, dict]]) -> list[dict]:
    runners = []
    for _doc_id, doc in sorted(docs, key=lambda item: item[1].get("heartbeat_at") or 0, reverse=True)[:20]:
        if workers.legacy_runner(doc):  # an old pool bridge, dispatcher or direct runner: nothing to show
            continue
        doc = dict(doc)
        doc.pop("online_slots", None)  # Admin health only
        doc["online"] = time.time() - doc.get("heartbeat_at", 0) < RUNNER_ONLINE_SECONDS
        runners.append(doc)
    return runners


def _job_summary(doc_id: str, doc: dict) -> dict:
    keys = ("gym", "slug", "lang", "action", "status", "ok", "created_at", "started_at", "finished_at", "runner", "hardware",
            "host", "via")
    summary = {key: doc.get(key) for key in keys}
    summary["id"] = doc_id
    summary["has_code"] = doc.get("code") is not None
    output = doc.get("output") or ""
    summary["headline"] = next((line for line in output.splitlines() if line.strip()), "")[:200]
    return summary


WRITES_PER_MINUTE = int(os.environ.get("GYMHUB_WRITES_PER_MINUTE", "120"))


def _client_key(request: Request) -> str:
    """Who a write counts against: the signed-in user, else the address the platform appended.

    Cloud Run appends the caller's real address to X-Forwarded-For, so the last entry is the one a
    caller cannot choose; the entries before it are whatever the caller sent.
    """
    token = request.cookies.get(auth.SESSION_COOKIE)
    uid = auth.read_session(token) if token else None
    if uid:
        return f"user:{uid}"
    hops = [hop.strip() for hop in (request.headers.get("x-forwarded-for") or "").split(",") if hop.strip()]
    return "ip:" + (hops[-1] if hops else (request.client.host if request.client else "?"))


def _count_write(key: str) -> bool:
    """Count one write in the shared store (every instance sees it). False when over the limit.

    A caller who is not signed in is limited by this instance alone (`guard_requests`), so junk writes
    from addresses read and write nothing; so is a user this instance already saw over the limit."""
    if not key.startswith("user:") and mode() in ("app", "iap"):
        return True
    if key.startswith("user:") and not limiter.allow("writes:" + key, WRITES_PER_MINUTE):
        return False
    window = int(time.time() // 60)
    name = hashlib.sha256(key.encode()).hexdigest()[:32]

    def apply(doc: dict | None) -> dict:
        count = doc["count"] + 1 if doc and doc.get("window") == window else 1
        # One document per signed-in user or address; a day after its last write it is gone.
        return {"window": window, "count": count, "expire_at": expires_in(86400)}

    return store.transact("throttle", name, apply)["count"] <= WRITES_PER_MINUTE


_GUEST_CHECK = re.compile(r"/api/guest/courses/[^/]+/[^/]+/check")
_GUEST_READ = re.compile(
    r"/(?:robots\.txt|sitemap\.xml|guest/?|gyms(?:/[^/]+){0,2}/?|papers(?:/[^/]+)?/?"
    r"|static/.+|browser/(?:compare|examples)\.py"
    r"|api/guest/(?:courses(?:/access|/search|/[^/]+/[^/]+)?|papers(?:/[^/]+)?|paper-practice))"
)


def _guest_check(request: Request) -> bool:
    return request.method == "POST" and bool(_GUEST_CHECK.fullmatch(request.url.path))


@app.middleware("http")
async def throttle_writes(request: Request, call_next):
    """A flood guard on API writes, per signed-in user or caller address, shared by all instances."""
    # Public quiz checks never persist an answer. guard_requests applies the
    # anonymous in-memory limit even if the browser sent a member cookie.
    if (request.method in {"POST", "PUT", "PATCH", "DELETE"} and request.url.path.startswith("/api/")
            and not _guest_check(request)):
        if not await run_in_threadpool(_count_write, _client_key(request)):
            return JSONResponse({"detail": "Too many requests. Slow down and try again in a minute."}, status_code=429)
    return await call_next(request)


@app.middleware("http")
async def same_origin_writes(request: Request, call_next):
    """Cookie sessions: refuse state-changing API calls that come from another site."""
    if request.method in {"POST", "PUT", "PATCH", "DELETE"} and request.url.path.startswith("/api/"):
        # An agent's MCP client sends its token, never a cookie: there is no session another site could ride on.
        mcp = request.url.path.startswith("/api/env/mcp/") and request.headers.get("authorization", "").startswith("Bearer ga_")
        hosted = request.url.path.startswith("/api/env/hosted/") and request.headers.get("authorization", "").startswith("Bearer hr_")
        if request.headers.get("x-gymhub") != "1" and not (mcp or hosted):
            return JSONResponse({"detail": "Missing X-Gymhub header"}, status_code=403)
    return await call_next(request)


def _caller(request: Request) -> tuple[str, str | None]:
    """(who the request limiter counts it against, the signed-in uid or None). Only the session
    cookie's signature is checked: nothing is read from the store."""
    token = request.cookies.get(auth.SESSION_COOKIE)
    uid = auth.read_session(token) if token else None
    if uid:
        return f"user:{uid}", uid
    hops = [hop.strip() for hop in (request.headers.get("x-forwarded-for") or "").split(",") if hop.strip()]
    return "ip:" + (hops[-1] if hops else (request.client.host if request.client else "?")), None


def _is_admin_request(request: Request, uid: str | None) -> bool:
    try:
        if mode() == "iap":
            uid = f"g_{auth.iap_claims(request)['sub']}"
        if mode() == "dev":
            return True
        doc = auth.load_user(uid) if uid else None
    except HTTPException:
        return False
    return bool(doc) and doc.get("status") == "active" and (doc.get("role") == "admin" or doc.get("email") in auth.admin_emails())


RESTING_PATHS = ("/reading/unsubscribe", "/v1/", "/api/auth/", "/healthz", "/api/version", "/privacy", "/terms", "/install.sh")
RESTING = ("This board has used today's free allowance and is resting until 00:00 UTC. "
           "Your code and progress are kept. Please come back later.")


@app.exception_handler(workers.PollPaused)
async def _paused_worker_response(request: Request, exc: workers.PollPaused) -> Response:
    return _idle_poll()


def _idle_poll() -> Response:
    # Existing runners retry a 503 five times. No identity, new work or publishing rights.
    return JSONResponse({"resting": True, "job": None, "poll_ms": 300_000,
                         "heartbeat_ms": 300_000, "can_publish": False},
                        headers={"Cache-Control": "no-store"})


def _paused_staging_response(request: Request) -> Response | None:
    """Do no lookup for idle traffic, including admin machines. Drain existing work through
    the normal authenticated handlers. No new lease, signup, publish or inference is allowed."""
    path = request.url.path
    if path in ("/healthz", "/privacy", "/terms"):
        return None
    if request.method == "POST":
        if path in ("/v1/worker/lease", "/v1/worker/heartbeat"):
            return _idle_poll()
        if path == "/api/admin/guard/resume" or path.startswith(("/v1/worker/jobs/", "/v1/worker/sessions/")):
            return None
        if ((path.startswith("/api/env/hosted-worker/") and path.endswith("/cleaned")) or
                (path.startswith("/api/env/hosted/") and path.endswith("/control"))):
            return None
    return _resting_response(path)


def _resting_response(path: str, show_study: bool = False, show_guest: bool = False) -> Response:
    headers = {"Retry-After": "3600", "Cache-Control": "no-store"}
    if path.startswith(("/api/", "/v1/")):
        return JSONResponse({"detail": RESTING, "resting": True, "study": show_study}, status_code=503, headers=headers)
    return HTMLResponse(study.pause_page(RESTING, show_study, show_guest),
                        status_code=503, headers=headers)


@app.middleware("http")
async def guard_requests(request: Request, call_next):
    """What a public board can cost (gymhub/guard.py): a per-caller request limit that reads nothing,
    and the daily fuse, which also pauses new admin work on staging."""
    if mode() not in ("app", "iap"):  # a local or LAN board pays nothing per request
        return await call_next(request)
    fuse.add("requests", 1)
    # Rejected traffic skips the end-of-request flush. Recheck on rollover and before
    # allowing another expensive staging request, including in a burst of rejected polls.
    path = request.url.path
    # These handlers recheck the shared budget before taking work. Empty polls
    # can share the quiet interval even when the dispatcher calls every five minutes.
    if fuse.staging() and path not in ("/v1/worker/lease", "/v1/worker/heartbeat", "/api/env/hosted-worker/poll"):
        await run_in_threadpool(fuse.recheck_staging_pause)
    elif (fuse.resting or fuse.staging()) and fuse.due():
        await run_in_threadpool(fuse.flush, if_due=True)
    key, uid = await run_in_threadpool(_caller, request)
    writing = request.method in {"POST", "PUT", "PATCH", "DELETE"}
    if not limiter.allow(key, guard.requests_per_minute()):
        return JSONResponse({"detail": "Too many requests. Slow down and try again in a minute."}, status_code=429)
    # First use of each credential and path pays the anonymous limit. Successful
    # calls share a bounded run bucket. The handler still authenticates every call.
    auth_header = request.headers.get("authorization", "")
    hosted = (request.method == "POST" and path.startswith("/api/env/hosted/")
              and auth_header.startswith("Bearer hr_") and guard.anon_writes_per_minute() > 0)
    bucket = limiter.hosted_bucket(path, auth_header) if hosted else ""
    if (uid is None or _guest_check(request)) and writing and not path.startswith("/v1/") and not limiter.allow(
            bucket or "writes:" + key, WRITES_PER_MINUTE if bucket else guard.anon_writes_per_minute()):
        return JSONResponse({"detail": "Too many requests. Slow down and try again in a minute."}, status_code=429)
    if fuse.staging_paused():
        paused = _paused_staging_response(request)
        if paused is not None:
            fuse.add("egress", len(paused.body))
            return paused
    elif fuse.resting and not path.startswith(RESTING_PATHS):
        show_study = study.available(fuse)
        reader = show_study and request.method == "GET" and path in (study.PATH, study.PAPERS_PATH, study.CPU_PATH, study.MEMORY_PATH)
        guests = mode() == "app" and fuse.guest_write_pause()
        public = guests and (_guest_check(request) or
                             (request.method in ("GET", "HEAD") and _GUEST_READ.fullmatch(path)))
        if not reader and not public and not await run_in_threadpool(_is_admin_request, request, uid):
            if guests and request.method == "GET" and path == "/" and "signin" not in request.query_params:
                return RedirectResponse("/guest", headers={"Cache-Control": "no-store"})
            return _resting_response(path, show_study, guests)
    elif _catalog_deferred and not fuse.resting:
        await run_in_threadpool(_resume_catalog)
    with guard.request_usage(request.scope):
        try:
            response = await call_next(request)
        finally:
            fuse.route_request()
    if hosted and not bucket and 200 <= response.status_code < 300 and request.path_params.get("run_id"):
        limiter.hosted_bucket(path, auth_header, verified_run=request.path_params["run_id"])
    fuse.add("egress", int(response.headers.get("content-length") or 0))
    if fuse.due():
        if fuse.staging():
            await run_in_threadpool(fuse.flush, if_due=True)
        else:
            asyncio.get_running_loop().run_in_executor(None, lambda: fuse.flush(if_due=True))
    return response


@app.middleware("http")
async def count_active_members(request: Request, call_next):
    """Product metrics (gymhub/metrics.py): members seen are kept in memory and written about once a minute."""
    response = await call_next(request)
    # A guest visit (even with a cookie) must not flush unrelated member
    # activity. The next authenticated visit or graceful shutdown will do it.
    if getattr(request.state, "member_activity", False) and metrics.activity.due():
        asyncio.get_running_loop().run_in_executor(None, metrics.activity.flush, store)
    return response


def _flush_metrics_at_exit() -> None:
    metrics.activity.flush(store)  # Cloud Run stops an idle instance: keep the members it saw
    # A quiet staging instance may scale down before its next poll. A flush
    # itself leaves one read and one write pending, which need no further flush.
    if fuse.pending["requests"] or (fuse.staging() and max(fuse.pending["reads"], fuse.pending["writes"]) > 1):
        fuse.flush(active=fuse.staging())


app.router.on_shutdown.append(_flush_metrics_at_exit)


# ---- sign-in -------------------------------------------------------------------------------------


_config_cache: dict = {}


@app.get("/api/auth/config")
def auth_config():
    """Public: what the sign-in page needs. Anyone can call it, so the settings are read at most every
    30 seconds per instance (an admin's change applies at once on the instance that saved it)."""
    cached = _config_cache.get("reply")
    if cached and time.monotonic() - cached[0] < 30:
        return cached[1]
    reply = {
        "mode": mode(), "google_client_id": os.environ.get("GYMHUB_GOOGLE_CLIENT_ID", ""),
        "source_url": os.environ.get("GYMHUB_SOURCE_URL", "https://github.com/ykirpichev/gymhub"),
        # Local accounts always start from an invite link; Google sign-in may be open to anyone.
        "open_signup": mode() != "local" and bool(auth.auth_settings().get("open_signup")),
    }
    _config_cache["reply"] = (time.monotonic(), reply)
    return reply


class GoogleSignIn(BaseModel):
    credential: str = Field(max_length=8000)
    invite: str | None = Field(default=None, max_length=100)


@app.post("/api/auth/google")
def sign_in_google(body: GoogleSignIn, request: Request, response: Response):
    if mode() != "app":
        raise HTTPException(400, "Sign-in is not used in this mode")
    uid, _doc = auth.sign_in_google(body.credential, body.invite)
    auth.set_session_cookie(response, request, uid)
    return {"ok": True}


class AcceptInvite(BaseModel):
    invite: str = Field(max_length=100)


@app.post("/api/auth/accept-invite")
def accept_invite(body: AcceptInvite, request: Request):
    """Behind IAP: the visitor is already identified by Google; joining only needs the invite."""
    if mode() != "iap":
        raise HTTPException(400, "Use Sign in with Google to accept an invite")
    auth.admit(auth.iap_claims(request), body.invite)
    return {"ok": True}


@app.post("/api/me/invite")
def redeem_invite(body: AcceptInvite, user: User = Depends(current_user)):
    """A signed-in member opening an invite link: a pilot invite opens environment tasks for them."""
    doc = store.get("users", user.uid) or {}
    update = auth.redeem_pilot_invite(user.uid, doc, body.invite, (user.email or "").lower())
    if update is None:
        return {"ok": True, "pilot": bool(doc.get("pilot")), "note": "You already have an account here."}
    return {"ok": True, "pilot": True}


class LocalSignIn(BaseModel):
    username: str = Field(max_length=64)
    password: str = Field(max_length=200)


class LocalRegister(LocalSignIn):
    name: str = Field(default="", max_length=100)
    invite: str = Field(max_length=100)


def _local_only() -> None:
    if mode() != "local":
        raise HTTPException(400, "This board does not use name-and-password sign-in")


@app.get("/api/auth/invite/{code}")
def invite_details(code: str):
    """Local mode: whom an invite link is for and whether it still works (the account form asks first)."""
    _local_only()
    return auth.invite_info(code)


@app.post("/api/auth/register")
def register_local(body: LocalRegister, request: Request, response: Response):
    """Local mode: create an account from an invite link, or set a new password from a reset link."""
    _local_only()
    uid, _doc = auth.register_local(body.username, body.password, body.name, body.invite)
    auth.set_session_cookie(response, request, uid)
    return {"ok": True}


@app.post("/api/auth/password")
def sign_in_local(body: LocalSignIn, request: Request, response: Response):
    _local_only()
    uid, _doc = auth.sign_in_local(body.username, body.password)
    auth.set_session_cookie(response, request, uid)
    return {"ok": True}


class PasswordChange(BaseModel):
    old: str = Field(max_length=200)
    new: str = Field(max_length=200)


@app.post("/api/me/password")
def change_my_password(body: PasswordChange, user: User = Depends(current_user)):
    _local_only()
    auth.change_password(user.uid, body.old, body.new)
    return {"ok": True}


@app.post("/api/auth/logout")
def sign_out(response: Response):
    auth.clear_session_cookie(response)
    return {"ok": True}


def _env_tasks_allowed(user: User) -> bool:
    from gymhub import envtasks

    return envtasks.allowed(user)


def _env_tasks_mode() -> str:
    from gymhub import envtasks

    return envtasks.mode()


@app.post("/api/plans/generate")
def generate_plan(request: Request, body: planner.Goal, user: User = Depends(current_user)):
    return planner.generate(request, body, store, user)


@app.get("/api/ai/models")
def ai_models(request: Request, user: User = Depends(current_user)):
    """The assistant's model and effort picker. Members pay for models other than the planner's from their own
    monthly AI budget (gymhub/tutor.py), so they see it here too."""
    found = planner.picker(request, store, is_admin=user.is_admin)
    found["budget"] = None if user.is_admin else tutor.monthly_budget()
    found["usage"] = tutor.usage(store, user.uid)
    return found


@app.post("/api/plans/chat")
def study_chat(request: Request, body: planner.Question, user: User = Depends(current_user)):
    if not user.is_admin and (body.practice_task or not body.gym or not planner.member_access(request, store, user).get("study_chat")):
        raise HTTPException(403, "Study chat is unavailable for this account or gym.")
    if body.practice_task:
        if not _env_tasks_allowed(user) or body.selection or body.gym:
            raise HTTPException(403, "Task assistance is unavailable here.")
        task = store.get("task_versions", body.practice_task)
        if not task or "practice" not in (task.get("modes") or []):
            raise HTTPException(404, "No such practice task")
        if not (store.get("gyms", task["gym_id"]) or {}).get("tutor", True):
            raise HTTPException(403, "The owner of this gym turned the tutor off")
        body.context = (task["title"] + "\n" + task["statement"])[:13000] + "\n" + body.context[:3000]
    if body.gym and not require_gym(user, body.gym).get("tutor", True):
        raise HTTPException(403, "The owner of this gym turned the tutor off")
    return planner.chat(request, body, store, user)


@app.get("/api/me")
def me(request: Request, user: User = Depends(current_user)):
    # Every page load starts here: wake this user's own workers now, so they already poll fast by the
    # time the first test is submitted (gymhub/board/workers.py; at most one write a minute).
    workers.record_activity(user)
    me = {"user": user.public(), "auth": mode(), "assessment_gyms": sorted(diagnostics.FORMS), "can_run": auth.can_run(user), "owner": is_owner(user),
          "pools": workers.pools_enabled(), "env_tasks": _env_tasks_allowed(user),
          "notifications": (store.get("users", user.uid) or {}).get("notifications") or {"jobs": True, "machines": True}}
    if (reading := reading_email.preferences(store, user)) is not None:
        me["reading_email"] = reading
    me["runner_poll_ms"] = workers.HEARTBEAT_MS
    if me["can_run"] and (cloud := gpufallback.grades(store)):
        me["cloud"] = cloud
    if paper_agent.model_for(user):
        me["paper_agent"] = True
    if user.is_admin and planner.enabled(request, user):
        me["plan_agent"] = True
    if not user.is_admin:
        me.update(planner.member_access(request, store, user))
        me["usage"] = quotas.usage(store, user.uid)
        me["limits"] = quotas.limits(store)
    if me["env_tasks"] and me["can_run"] and os.environ.get("GYMHUB_HOSTED_AGENTS") in ("preview", "pilot"):
        from gymhub.envtasks.hosted_routes import catalog_for

        me["hosted_agents"] = catalog_for(user.uid, is_admin=user.is_admin)
    return me


@app.get("/api/admin/health")
def admin_health(hours: float = 24, _admin: User = Depends(require_admin)):
    return health.summary(store, hours=max(1.0, min(hours, 24 * 14)))


class NotificationSettings(BaseModel):
    jobs: bool = True
    machines: bool = True


@app.put("/api/me/notifications")
def my_notifications(body: NotificationSettings, user: User = Depends(current_user)):
    store.set("users", user.uid, {"notifications": body.model_dump()}, merge=True)
    auth.forget_user(user.uid)
    return {"notifications": body.model_dump()}


# ---- your data: export and account deletion (gymhub/accounts.py) ---------------------------------


def _own_account(user: User) -> None:
    if mode() == "dev":
        raise HTTPException(400, "A local dev board has no accounts to export or delete")


@app.get("/api/me/export")
def export_my_data(user: User = Depends(current_user)):
    """Everything the board holds about you, as one JSON file."""
    _own_account(user)
    body = json.dumps(accounts.export(store, user.uid), indent=2, default=str)
    return Response(body, media_type="application/json",
                    headers={"Content-Disposition": 'attachment; filename="human-gym-my-data.json"'})


@app.get("/api/me/deletion")
def account_deletion_preview(user: User = Depends(current_user)):
    """What deleting your account removes that other people would notice."""
    _own_account(user)
    blocked = "You are on the board's admin list (GYMHUB_ADMIN_EMAILS). Remove yourself from it first." \
        if user.email in auth.admin_emails() else None
    return {**accounts.preview(store, user.uid), "email": user.email, "blocked": blocked}


class DeleteAccount(BaseModel):
    confirm: str = Field(max_length=200)


@app.delete("/api/me")
def delete_my_account(body: DeleteAccount, response: Response, user: User = Depends(current_user)):
    """Delete your account and your data, now. Gyms you own are deleted for everyone."""
    _own_account(user)
    if user.email in auth.admin_emails():
        raise HTTPException(400, "You are on the board's admin list (GYMHUB_ADMIN_EMAILS); you would be an admin "
                                 "again at your next sign-in. Remove yourself from it first.")
    if body.confirm.strip().lower() != user.email.lower():
        raise HTTPException(400, f"Type your email ({user.email}) to confirm")
    counts = accounts.delete(store, user.uid, open_blobs())
    auth.forget_user(user.uid)
    auth.clear_session_cookie(response)
    logging.getLogger("gymhub.board").info("account %s deleted by its owner: %s", user.uid, counts)
    return {"ok": True, "deleted": counts}


# ---- admin -------------------------------------------------------------------------------------


@app.get("/api/admin/users")
def admin_users(_admin: User = Depends(require_admin)):
    users = [{"uid": uid, **doc} for uid, doc in store.recent("users", "created_at", 500)]
    for user in users:
        user["usage"] = quotas.usage(store, user["uid"])
    return {"users": users, "settings": {**auth.auth_settings(), "signups_so_far": guard.signups_so_far(store)}, "admin_emails": sorted(auth.admin_emails()), "limits": quotas.limits(store),
            "ai": {"enabled": tutor.enabled(store, is_admin=True), "monthly_usd": tutor.board_budget(store), "spent": tutor.board_usage(store),
                   "claude": tutor.claude_enabled(), "providers": [p.public() for p in llm.available()],
                   "tutor_provider": tutor.provider_id(store), "chat_provider": planner.chat_provider_id(store),
                   "plans": planner.plan_summary(store)},
            "guard": fuse.report(), "env_tasks": _env_tasks_mode()}


@app.get("/api/admin/metrics")
def admin_metrics(_admin: User = Depends(require_admin)):
    """Product metrics for the admin dashboard: sign-ups, activations, active members, completions, and
    RFC 001 M4's go/no-go against the targets (with the pilot's task feedback where environment tasks are on)."""
    out = dict(metrics.report(store))
    if _env_tasks_mode():
        from gymhub.envtasks import feedback

        pilot = feedback.summary(store, limit=300)
        out["pilot_feedback"] = {key: pilot[key] for key in ("answers", "people", "again", "would_pay")}
        out["pilot_feedback"]["interviews"] = len(pilot["interviews"])
    return out


class ValidationUpdate(BaseModel):
    started: str | None = Field(default=None, pattern=r"^\d{8}$")
    weeks: int | None = None
    paying: int | None = None
    note: str | None = Field(default=None, max_length=500)


@app.put("/api/admin/validation")
def admin_validation(body: ValidationUpdate, _admin: User = Depends(require_admin)):
    """The go/no-go window (first day YYYYMMDD, weeks) and the hand-counted number of paying people."""
    try:
        return metrics.set_validation(store, body.started, body.weeks, body.paying, body.note)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from None


class UserUpdate(BaseModel):
    role: str | None = None
    status: str | None = None
    pilot: bool | None = None  # environment tasks with GYMHUB_ENV_TASKS=pilot


@app.post("/api/admin/users/{uid}")
def admin_update_user(uid: str, body: UserUpdate, admin: User = Depends(require_admin)):
    doc = store.get("users", uid)
    if doc is None:
        raise HTTPException(404, "No such user")
    update = {}
    if body.role is not None:
        if body.role not in {"admin", "member"}:
            raise HTTPException(400, "Role must be admin or member")
        update["role"] = body.role
    if body.status is not None:
        if body.status not in {"active", "disabled", "waiting"}:
            raise HTTPException(400, "Status must be active, disabled or waiting")
        update["status"] = body.status
    if body.pilot is not None:
        update["pilot"] = body.pilot
    if uid == admin.uid and (update.get("role") == "member" or update.get("status") == "disabled"):
        raise HTTPException(400, "You cannot demote or disable yourself")
    store.set("users", uid, update, merge=True)
    auth.forget_user(uid)
    if doc.get("status") == "waiting" and update.get("status") == "active":
        metrics.record_let_in(store, {**doc, **update})
    return {"ok": True}


@app.get("/api/admin/invites")
def admin_invites(_admin: User = Depends(require_admin)):
    invites = [{"code": code, **doc} for code, doc in store.recent("invites", "created_at", 200)]
    return {"invites": invites}


class InviteRequest(BaseModel):
    email: str | None = Field(default=None, max_length=200)  # local mode: the account name it is for
    role: str = Field(default="member", pattern="^(member|admin)$")
    uses: int = Field(default=1, ge=1, le=1000)
    days: int = Field(default=14, ge=1, le=365)
    note: str = Field(default="", max_length=200)
    pilot: bool = False  # also opens environment tasks (GYMHUB_ENV_TASKS=pilot), for new and existing accounts


@app.post("/api/admin/invites")
def admin_create_invite(body: InviteRequest, admin: User = Depends(require_admin)):
    code = auth.new_invite_code()
    doc = {
        "created_by": admin.email,
        "email": (body.email or "").strip().lower() or None,
        "uses_left": body.uses,
        "uses_total": body.uses,
        "expires_at": now() + body.days * 86400,
        "created_at": now(),
        "note": body.note,
    }
    if body.role == "admin":
        doc["role"] = "admin"
    if body.pilot:
        doc["pilot"] = True
    store.set("invites", code, doc)
    return {"code": code, **doc}


@app.post("/api/admin/users/{uid}/password-reset")
def admin_password_reset(uid: str, admin: User = Depends(require_admin)):
    """Local mode: a one-time link, valid for a day, that lets this person pick a new password."""
    _local_only()
    doc = store.get("users", uid)
    if doc is None or not uid.startswith("l_"):
        raise HTTPException(404, "No such account")
    code = auth.new_invite_code()
    invite = {"created_by": admin.email, "email": doc["email"], "uses_left": 1, "uses_total": 1, "reset_uid": uid,
              "expires_at": now() + 86400, "created_at": now(), "note": "password reset"}
    store.set("invites", code, invite)
    return {"code": code, **invite}


@app.delete("/api/admin/invites/{code}")
def admin_revoke_invite(code: str, _admin: User = Depends(require_admin)):
    store.delete("invites", code)
    return {"ok": True}


class Limits(BaseModel):
    jobs_per_hour: int = Field(ge=0, le=10_000)
    minutes_per_day: int = Field(ge=0, le=24 * 60)
    max_waiting: int = Field(ge=0, le=100)


@app.put("/api/admin/limits")
def admin_limits(body: Limits, _admin: User = Depends(require_admin)):
    """0 means no limit. Admins are never limited."""
    store.set("settings", "limits", body.model_dump())
    return {"ok": True}


class AiSettings(BaseModel):
    monthly_usd: float = Field(ge=0, le=100_000)
    tutor_provider: str | None = Field(default=None, pattern=r"^[a-z0-9-]{1,40}$")
    chat_provider: str | None = Field(default=None, pattern=r"^[a-z0-9-]{1,40}$")


@app.put("/api/admin/ai")
def admin_ai(body: AiSettings, _admin: User = Depends(require_admin)):
    """The board-wide monthly cap on AI spend (tutor, study chat and essay grading; 0 means no cap), and which
    configured model the tutor and the study chat use (gymhub/llm.py; "planner" is the study planner's endpoint)."""
    choices = {p.id for p in llm.available()}
    for name in ("tutor_provider", "chat_provider"):
        chosen = getattr(body, name)
        if chosen and chosen not in choices and not (name == "chat_provider" and chosen == planner.PLANNER_PROVIDER):
            raise HTTPException(400, f"{chosen} is not set up on this board")
    store.set("settings", "ai", {key: value for key, value in body.model_dump().items() if value is not None or key == "monthly_usd"}, merge=True)
    return {"ok": True}


class AuthSettings(BaseModel):
    allowed_domains: list[str] = Field(default_factory=list, max_length=50)
    members_can_run: bool = False
    public_gyms_need_review: bool = True
    open_signup: bool = False
    approve_signups: bool = False
    signups_per_day: int = Field(default=100, ge=0, le=100_000)
    signups_total: int = Field(default=50, ge=0, le=10_000_000)


@app.put("/api/admin/settings")
def admin_settings(body: AuthSettings, _admin: User = Depends(require_admin)):
    domains = sorted({d.strip().lower().lstrip("@") for d in body.allowed_domains if d.strip()})
    if any("." not in d or " " in d for d in domains):
        raise HTTPException(400, "Domains look like example.com")
    store.set("settings", "auth", {"allowed_domains": domains, "members_can_run": body.members_can_run,
                                   "public_gyms_need_review": body.public_gyms_need_review,
                                   "open_signup": body.open_signup, "approve_signups": body.approve_signups,
                                   "signups_per_day": body.signups_per_day, "signups_total": body.signups_total})
    _config_cache.clear()
    return {"ok": True}


@app.post("/api/admin/guard/resume")
def admin_guard_resume(_admin: User = Depends(require_admin)):
    """The board rests after a daily limit (gymhub/guard.py): give it another day's allowance for today."""
    fuse.resume()
    return fuse.report()


# ---- whose data -----------------------------------------------------------------------------------
#
# The owner (the person whose machine runs the jobs) keeps working on the runner's local files:
# solutions/, progress.json, edits from a local editor. Everyone else gets their own workspace and
# progress in Firestore, and their jobs run from a scratch copy that never touches the owner's files.
#
#   workspaces/{uid}__{gym}__{slug}__{lang}   uid, gym, slug, lang, code, updated_at
#   user_progress/{uid}__{gym}                uid, gym, data (same shape as progress.json)


# ---- uploaded gyms (gymhub/gymversions.py) ----------------------------------------------------
# Admins only for now; who else may create gyms, and who may see them, comes with issue #15.


MAX_GYMS_PER_MEMBER = int(os.environ.get("GYMHUB_MAX_GYMS_PER_MEMBER", "10"))


def gym_role(user: User, doc: dict | None) -> str | None:
    return gymaccess.role(user.uid, user.is_admin, doc)


def require_gym(user: User, gym: str, needed: str = "learner") -> dict:
    """The gym's document if this user has at least `needed`. A gym they cannot see does not exist (404)."""
    doc = store.get("gyms", gym)
    current = gym_role(user, doc)
    if current is None:
        raise HTTPException(404, f"No gym {gym!r}")
    if not gymaccess.at_least(current, needed):
        raise HTTPException(403, f"You need to be this gym's {needed} for that")
    return doc


def _may_publish(user: User):
    def check(existing: dict | None, gym_id: str) -> str | None:
        if existing is None:
            draft = store.get("gym_drafts", gym_id)  # someone's unpublished draft in the browser editor holds the id
            if draft and draft.get("owner_uid") != user.uid and not user.is_admin:
                return f"{gym_id!r} is taken by another gym; choose another id"
            deleted = store.get("gym_tombstones", gym_id)  # a deleted gym's id stays its owner's (#120)
            if deleted and deleted.get("owner_uid") != user.uid and not user.is_admin:
                return f"{gym_id!r} belonged to a deleted gym; choose another id"
            if not user.is_admin and len(store.where("gyms", "owner_uid", user.uid)) >= MAX_GYMS_PER_MEMBER:
                return f"You already own {MAX_GYMS_PER_MEMBER} gyms, the most a member may have"
            return None
        if existing.get("source") != "bundle":
            return f"{existing.get('id')!r} is a gym published by a machine's local files; choose another id"
        if not gymaccess.at_least(gym_role(user, existing), "editor"):
            return f"{existing.get('id')!r} is taken by another gym; choose another id"
        return None

    return check


def _start_upload(user: User, data: bytes, extra: dict | None = None) -> dict:
    if not user.is_admin:
        try:
            quotas.check_and_count(store, user.uid)  # validation runs on a machine like any other job
        except quotas.QuotaExceeded as exc:
            raise HTTPException(429, str(exc)) from exc
    version = gymversions.upload(store, open_blobs(), data, user.uid, user.email, _may_publish(user), extra)
    workers.record_activity()  # an admin's machine validates it: wake those up
    reply = {"version": version}
    if not version.get("duplicate"):
        warning = _no_machine_warning(user, version["gym"], {"gpu": False, "tools": []}, bundle=True,
                                      job={"action": "validate", "isolated": True})
        if warning:
            reply["warning"] = warning
    return reply


@app.post("/api/gym-versions")
async def upload_gym_version(request: Request, user: User = Depends(auth.publisher)):
    if not auth.can_run(user):
        raise HTTPException(403, "Creating gyms runs their code on a machine, which is not enabled for members yet.")
    limit = packages.MAX_BUNDLE_BYTES
    if int(request.headers.get("content-length") or 0) > limit:
        raise HTTPException(413, f"The bundle is over {limit // 1024 // 1024} MB")
    data = await request.body()
    if len(data) > limit:
        raise HTTPException(413, f"The bundle is over {limit // 1024 // 1024} MB")
    if gymmd.is_gym_markdown(data):  # one .gym.md file: compiled here (parsing only, no code runs)
        try:
            data = await asyncio.to_thread(gymmd.bundle, data)
        except gymmd.GymMarkdownError as exc:
            return JSONResponse({"detail": f"{len(exc.errors)} problem(s) in the Gym Markdown",
                                 "errors": gymmd.format_errors(exc.errors).split("\n")}, status_code=400)
    try:
        return await asyncio.to_thread(_start_upload, user, data)
    except gymversions.UploadRejected as exc:
        return JSONResponse({"detail": str(exc), "errors": exc.errors}, status_code=400)


@app.get("/api/gym-versions")
def gym_versions(gym: str | None = None, user: User = Depends(auth.publisher), since: str = ""):
    """One gym's versions (its owner and editors), or recent uploads: everyone's for admins, else your own."""
    # The uploads page polls while a build is pending. The guest marker changes
    # atomically with versions and live gym documents, even across services.
    revision = None
    if not gym and user.is_admin:
        revision = (store.get("board_cache", "guest") or {}).get("rev")
        if revision and revision == since:
            return {"unchanged": True}
    if gym:
        existing = store.get("gyms", gym)
        if existing is not None:
            require_gym(user, gym, "editor")
        docs = gymversions.versions(store, gym)
        if existing is None and not user.is_admin:  # never published: only your own attempts
            docs = [doc for doc in docs if doc.get("uid") == user.uid]
    elif user.is_admin:
        docs = [{**doc, "id": doc_id} for doc_id, doc in store.recent("gym_versions", "created_at", 50)]
    else:
        docs = [{**doc, "id": doc_id} for doc_id, doc in store.where("gym_versions", "uid", user.uid)]
        docs.sort(key=lambda doc: doc.get("created_at", 0), reverse=True)
        docs = docs[:50]
    live = {}
    for doc in docs:
        doc.pop("guest_steps", None)
        if doc["gym"] not in live:
            live[doc["gym"]] = (store.get("gyms", doc["gym"]) or {}).get("version")
        doc["live"] = live[doc["gym"]] == doc.get("version")
    return {"versions": docs, **({"revision": revision} if revision else {})}


def _gym_order(doc: dict) -> float:
    """Where a gym sorts among gyms. Versions published before gym.json's "order" was optional may hold None."""
    order = doc.get("order")
    return order if isinstance(order, (int, float)) and not isinstance(order, bool) else 99


def is_owner(user: User) -> bool:
    return mode() == "dev" or user.email in auth.admin_emails()


def _workspace_id(uid: str, gym: str, slug: str, lang: str) -> str:
    return f"{uid}__{gym}__{slug}__{lang}"


def uses_workspace(user: User, gym_doc: dict | None) -> bool:
    """Code and progress in the board's store rather than the runner's files: everyone but the owner,
    and everyone (the owner too) in uploaded gyms, which have no local files."""
    return not is_owner(user) or gymversions.is_bundle_gym(gym_doc)


def progress_for(user: User, gym: str, gym_doc: dict | None = None, mine: dict[str, dict] | None = None) -> dict:
    """`mine`: this user's progress in every gym (_user_progresses), when the caller already read it."""
    if gym_doc is None and is_owner(user):
        gym_doc = store.get("gyms", gym)
    if not uses_workspace(user, gym_doc):
        data = (store.get("progress", gym) or {}).get("data")
    elif mine is not None:
        data = copy.deepcopy(mine.get(gym))
    else:
        data = (store.get("user_progress", f"{user.uid}__{gym}") or {}).get("data")
    data = data or {}
    data.setdefault("version", 1)
    data.setdefault("exercises", {})
    return data


def _save_user_progress(user: User, gym: str, data: dict) -> None:
    store.set("user_progress", f"{user.uid}__{gym}", {"uid": user.uid, "gym": gym, "data": data, "updated_at": now()})


def _visible(user: User, job: dict) -> bool:
    """The owner sees the owner's jobs; everyone else sees only their own."""
    if job.get("isolated"):
        return job.get("uid") == user.uid
    return is_owner(user)


def _solved_count(progress: dict) -> int:
    return sum(
        1 for entry in progress.get("exercises", {}).values() if any("first_solved" in lang for lang in entry.get("langs", {}).values())
    )


def _usable_runners(user: User, docs: list[tuple[str, dict]] | None = None) -> list[dict]:
    """Admins see every machine; members see only their own and those shared with them. A machine is
    private to whoever registered it, an admin's too, until its owner shares it. A runner with no owner
    (direct mode: the board's own, with its store's credentials) grades for the board, so all see it."""
    runners = _runners(_runner_docs(user) if docs is None else docs)
    if not workers.pools_enabled():
        # A removed worker's leftover heartbeat is not a machine (workers.prune_runners deletes it at
        # start; workers/{id} is cached per instance, so this costs little).
        runners = [r for r in runners if not r.get("worker_id") or not workers.worker_doc(r["worker_id"]).get("revoked")
                   and workers.worker_doc(r["worker_id"])]
    if user.is_admin and workers.pools_enabled():
        return runners
    visible = []
    for runner in runners:
        owner_email = runner.get("owner_email")
        if not owner_email or owner_email == user.email:
            visible.append(runner)
            continue
        if not workers.pools_enabled():  # workers only: nothing is shared
            continue
        worker = store.get("workers", runner.get("worker_id", "")) or {}
        if worker.get("shared_everyone") or user.uid in (worker.get("shared_uids") or []):
            visible.append(runner)
    return visible


@app.get("/api/overview")
def overview(user: User = Depends(current_user), view: str = ""):
    """The gym list with solved counts, the usable machines and the newest jobs (Compute page).
    `view=gyms`: the gym list only (the exercise page's gym menu), which reads no jobs: the board
    owner's job list is read from the whole board, a Firestore read per job."""
    gyms = []
    mine = _user_progresses(user)
    tutor_enabled = tutor.enabled(store, is_admin=user.is_admin)
    for doc_id, doc in sorted(catalog.gyms(store), key=lambda item: _gym_order(item[1])):
        if gymaccess.listed(user.uid, user.is_admin, doc):
            gyms.append({**_public_gym(doc, user, tutor_enabled), "id": doc_id, "solved": _solved_count(progress_for(user, doc_id, doc, mine))})
    if view == "gyms":
        return {"gyms": gyms}
    # Run-mode jobs are scratch work: never listed. 15 are shown; a few more are read for the run-mode ones.
    jobs = [_job_summary(doc_id, doc) for doc_id, doc in _recent_jobs(user, 30) if doc.get("action") != "run"][:15]
    return {"gyms": gyms, "runners": _usable_runners(user), "jobs": jobs}


@app.get("/api/runners")
def runners_for_me(user: User = Depends(current_user)):
    """Only the machines this user may use: what pages poll to keep the runner pill fresh. Much cheaper
    than /api/overview, which also lists gyms and jobs."""
    return {"runners": _usable_runners(user)}


def _recent_jobs(user: User, limit: int = 100) -> list[tuple[str, dict]]:
    """The newest jobs this user may see. A member sees only their own, so only those are read (a
    Firestore composite index on jobs (uid, created_at desc), made by deploy/gcp.sh); the board's owner
    also sees the owner's own unisolated jobs, as before."""
    if is_owner(user):
        return [(doc_id, doc) for doc_id, doc in store.recent("jobs", "created_at", limit) if _visible(user, doc) and not jobqueue.comparison(doc)]
    return [(doc_id, doc) for doc_id, doc in store.recent_where("jobs", "uid", user.uid, "created_at", limit) if _visible(user, doc) and not jobqueue.comparison(doc)]


def _problem_jobs(user: User, pid: str) -> list[tuple[str, dict]]:
    """Jobs on one exercise this user may see: a member's own only, so other people's are never read."""
    if is_owner(user):
        return store.where("jobs", "problem", pid)
    return store.where_all("jobs", {"problem": pid, "uid": user.uid})


def _user_progresses(user: User) -> dict[str, dict]:
    """gym -> this user's progress there, in one query: only the gyms they have progress in are read."""
    return {doc.get("gym"): (doc.get("data") or {}) for _id, doc in store.where("user_progress", "uid", user.uid)}


from gymhub.board import ml_weekly
@app.get("/api/ml100/weekly")
def ml_challenge(week: str | None = None, user: User = Depends(current_user)):
    try:
        return ml_weekly.scorecard(store, user, now(), week)
    except ValueError:
        raise HTTPException(404, "No ML challenge for this week") from None


def _without_concepts(problems: list[dict]) -> None:
    """Only the review queue reads them. Lists don't show them, so don't send them for every exercise."""
    for problem in problems:
        problem.pop("concepts", None)


@app.get("/api/home")
def home(user: User = Depends(current_user), view: str = ""):
    """The unqualified API includes job history. Board views only fetch what they display."""
    compact = view in ("home", "learn", "practice", "skills")
    progress_only = view in ("practice", "skills")
    gyms = []
    runner_docs = [] if progress_only else _runner_docs(user)
    tutor_enabled = not progress_only and tutor.enabled(store, is_admin=user.is_admin)
    if view == "practice":
        # Guided paths use a single course. Apply the same listing rules as Home.
        slo = catalog.gym(store, "slo")
        listed = [("slo", slo)] if slo else []
        mine = None
    else:
        listed = sorted(catalog.gyms(store), key=lambda item: _gym_order(item[1]))
        mine = _user_progresses(user)
    for gym_id, doc in listed:
        if not gymaccess.listed(user.uid, user.is_admin, doc):
            continue
        if compact:
            problems = catalog.browse(store, gym_id, doc)
        else:
            problems = [{key: problem.get(key) for key in LIST_FIELDS} for _id, problem in catalog.problems(store, gym_id)]
        problems.sort(key=lambda problem: problem.get("order", 0))
        row = {"id": gym_id, "title": doc.get("title"), "problem_list": problems,
               "progress": progress_for(user, gym_id, doc, mine)}
        if not progress_only:
            row = {**_public_gym(doc, user, tutor_enabled), **row, "gradable": _gradable(user, gym_id, doc, runner_docs)}
        gyms.append(row)
    if progress_only:
        return {"gyms": gyms}
    data = {"gyms": gyms, "runners": _usable_runners(user, runner_docs)}
    if view != "learn":
        data["reviews"] = reviews.queue(store, user.uid, gyms)
        data["medals"] = medals.by_gym(store, user.uid) if any(gym.get("medals") for gym in gyms) else {}
    for gym in gyms:
        _without_concepts(gym["problem_list"])
    if not compact:
        data["jobs"] = [
            _job_summary(doc_id, doc) for doc_id, doc in _recent_jobs(user) if doc.get("action") in {"test", "bench", "answer"}
        ][:10]
    return data


def _public_gym(doc: dict, user: User, tutor_enabled: bool | None = None) -> dict:
    """A gym document as this user may see it: sharing lists and the join code only for its owner."""
    current = gym_role(user, doc)
    shown = {key: value for key, value in doc.items() if key not in {"editors", "learners", "share_code"}}
    shown.update({
        "role": current, "visibility": gymaccess.visibility(doc), "can_fork": gymaccess.can_fork(current, doc),
        "tags": doc.get("tags") or [],
        "tutor": bool(doc.get("tutor", True)) and (tutor.enabled(store, is_admin=user.is_admin) if tutor_enabled is None else tutor_enabled),
    })
    return shown


@app.post("/api/gyms/{gym}/sharing/code")
def viewer_code(gym: str, user: User = Depends(current_user)):
    require_gym(user, gym)
    return family.make_code(store, gym, user)


@app.post("/api/gyms/{gym}/sharing/check")
def check_viewer(gym: str, body: family.Viewer, user: User = Depends(current_user)):
    require_gym(user, gym)
    return {"name": family.viewer(store, gym, body, user)[1]}


@app.post("/api/gyms/{gym}/sharing")
def share_snapshot(gym: str, body: family.Share, user: User = Depends(current_user)):
    require_gym(user, gym)
    return family.share(store, gym, body, user)


@app.get("/api/gyms/{gym}/sharing")
def sharing_status(gym: str, user: User = Depends(current_user)):
    row = store.get("round_shares", family.key(gym, user)) or {}
    return {"until": row.get("until", 0)}


@app.delete("/api/gyms/{gym}/sharing")
def revoke_snapshot(gym: str, user: User = Depends(current_user)):
    store.delete("round_shares", family.key(gym, user))
    return {"until": 0}


@app.post("/api/gyms/{gym}/sharing/read")
def read_snapshot(gym: str, body: family.Link, user: User = Depends(current_user)):
    require_gym(user, gym)
    return family.read(store, gym, body, user, require_gym)


@app.post("/api/gyms/{gym}/mock-plan")
def sync_mock_plan(gym: str, body: mock_history.Sync, user: User = Depends(current_user)):
    require_gym(user, gym)
    return mock_history.sync(store, gym, user, body)


@app.delete("/api/gyms/{gym}/mock-plan")
def delete_mock_plan(gym: str, body: mock_history.Account, user: User = Depends(current_user)):
    require_gym(user, gym)
    return mock_history.remove(store, gym, user, body)


@app.post("/api/gyms/{gym}/mock-quiz")
def mock_quiz(gym: str, body: mocks.Quiz, user: User = Depends(current_user)):
    doc = require_gym(user, gym)
    return mocks.quiz(store, gym, doc, body)


@app.get("/api/gyms/{gym}/mock")
def mock_form(gym: str, user: User = Depends(current_user), paper: str = "a"):
    require_gym(user, gym)
    return mocks.prompts(store, gym, paper)


@app.post("/api/gyms/{gym}/mock")
def mock_grade(gym: str, body: diagnostics.Attempt, user: User = Depends(current_user), paper: str = "a"):
    require_gym(user, gym)
    return mocks.grade(store, gym, body, paper)


@app.get("/api/gyms/{gym}/diagnostic")
def diagnostic_prompts(gym: str, user: User = Depends(current_user)):
    require_gym(user, gym)
    return diagnostics.prompts(gym)


@app.post("/api/gyms/{gym}/diagnostic")
def diagnostic_grade(gym: str, body: diagnostics.Attempt, user: User = Depends(current_user)):
    require_gym(user, gym)
    return diagnostics.grade(gym, body)


@app.get("/api/gyms/{gym}")
def gym_detail(gym: str, user: User = Depends(auth.publisher), view: str = ""):  # also personal API tokens (gymhub.cli)
    doc = require_gym(user, gym)  # unlisted gyms open only after joining with the link's code (POST .../join)
    # Course screens do not use the worker's benchable flag. Keep the full API for CLI clients.
    if view in ("course", "progress"):
        problems = catalog.browse(store, gym, doc)
    else:
        problems = [{key: problem.get(key) for key in LIST_FIELDS} for _id, problem in catalog.problems(store, gym)]
    problems.sort(key=lambda problem: problem.get("order", 0))
    _without_concepts(problems)
    if view == "progress":
        # The GPU design map and paper links need only the ordered list and current learner's marks.
        progress = progress_for(user, gym, doc)
        result = {"gym": {"id": gym, "title": doc.get("title")}, "problems": problems, "progress": progress}
        if gym == flashweek.GYM and any(p["slug"] == flashweek.SLUG for p in problems):
            record = store.get("reviews", f"{user.uid}__{gym}__{flashweek.SLUG}") or {}
            result["flash_week"] = reviews.flash_week(progress["exercises"].get(flashweek.SLUG, {}), record, now())
        return result
    current = {problem["slug"]: problem.get("tests_hash") for problem in problems}
    return {"gym": {**_public_gym(doc, user), "id": gym}, "problems": problems, "progress": progress_for(user, gym, doc),
            "mastery": {r["slug"]: reviews.summary(r) for _, r in store.where_all("reviews", {"uid": user.uid, "gym": gym})
                        if r.get("independent_at") and r.get("slug") in current},
            "tests_changed": _tests_changed(user, gym, current), "path": _path_links(user, gym, doc),
            **({"diagnostic": {**diagnostics.summary(gym), "mock": gym in mocks.FORMS}} if gym in diagnostics.FORMS else {}),
            **_medal_fields(user, gym, doc)}


def _medal_fields(user: User, gym: str, doc: dict) -> dict:
    """The user's medals in a gym (slug -> best, without the run list) and their bets' calibration."""
    if not doc.get("medals"):
        return {"medals": {}, "calibration": None}
    mine = medals.for_gym(store, user.uid, gym)
    return {"medals": {slug: {key: value for key, value in entry.items() if key != "runs"} for slug, entry in mine.items()},
            "calibration": medals.calibration(mine)}


def _path_links(user: User, gym: str, doc: dict) -> dict:
    """The learning path around one gym, as this user sees it: the gyms to take before it (its own
    "prerequisites") and after it (its "next", and every gym that lists it as a prerequisite).
    Only gyms on the gym list this user may open; the catalog is cached, so this reads nothing."""
    listed = {gym_id: other for gym_id, other in catalog.gyms(store) if gymaccess.listed(user.uid, user.is_admin, other)}
    return course_links(gym, doc, listed)


def course_links(gym: str, doc: dict, listed: dict) -> dict:
    """Resolve prerequisite and next-course links within the caller's visible catalog."""
    link = lambda gym_id: {"id": gym_id, "title": listed[gym_id].get("title", gym_id)}  # noqa: E731
    before = [gym_id for gym_id in doc.get("prerequisites") or [] if gym_id in listed and gym_id != gym]
    after = [gym_id for gym_id in doc.get("next") or [] if gym_id in listed and gym_id != gym]
    after += sorted(
        (gym_id for gym_id, other in listed.items() if gym in (other.get("prerequisites") or []) and gym_id != gym),
        key=lambda gym_id: _gym_order(listed[gym_id]),
    )
    after = [gym_id for gym_id in dict.fromkeys(after) if gym_id not in before]
    return {"before": [link(gym_id) for gym_id in before], "after": [link(gym_id) for gym_id in after]}


def _tests_changed(user: User, gym: str, current: dict[str, str | None]) -> dict[str, list[str]]:
    """slug -> languages whose last passing submission ran against tests that have changed since."""
    if not any(current.values()):
        return {}
    changed: dict[str, list[str]] = {}
    for _id, solve in store.where_all("solves", {"uid": user.uid, "gym": gym}):
        slug = solve.get("slug")
        if current.get(slug) and solve.get("tests_hash") != current[slug]:
            changed.setdefault(slug, []).append(solve.get("lang") or "")
    return changed


@app.post("/api/gyms/{gym}/problems/{slug}/independent-check")
def start_check(gym: str, slug: str, resume: str = "", flash_week: bool = False, user: User = Depends(current_user)):
    """A fresh scratch workspace. The server chooses and binds the delayed challenge."""
    gym_doc = require_gym(user, gym)
    if not auth.can_run(user):
        raise HTTPException(403, "Running code is not enabled on this board.")
    origin = store.get("problems", problem_id(gym, slug))
    if not origin or (origin.get("kind") or "code") != "code" or not origin.get("langs") or origin.get("warmup"):
        raise HTTPException(404, "No coding check for this exercise")
    record = store.get("reviews", f"{user.uid}__{gym}__{slug}") or {}
    if flash_week:
        if not flashweek.matches(gym, slug) or "python" not in origin["langs"]:
            raise HTTPException(404, "No seven-day check for this exercise")
        entry = progress_for(user, gym, gym_doc)["exercises"].get(slug, {})
        week = reviews.flash_week(entry, record, now())
        if not week:
            raise HTTPException(409, "Pass the CPU merge exercise to schedule your seven-day check.")
        if week["passed_at"]:
            raise HTTPException(409, "You’ve already passed the seven-day check.")
        if not week["ready"]:
            raise HTTPException(409, "The check opens seven days after your first CPU pass.")
    mastery = not flash_week and reviews.ready(record, now())
    target = reviews.related(origin, [p for _, p in catalog.problems(store, gym)]) if mastery else origin
    attempt = reviews.begin(store, user.uid, gym, target, slug, mastery, resume, flash_week=flash_week)
    # Whitelist the starter materials. Never hydrate a review with a saved solution or history.
    public = {key: target[key] for key in (*LIST_FIELDS, "statement", "starters", "examples", "case_template") if key in target}
    if flash_week:
        public = {"slug": slug, "title": flashweek.TITLE, "kind": "code", "langs": ["python"],
                  "statement": flashweek.STATEMENT, "starters": {"python": flashweek.STARTER}}
    if not gym_doc.get("tutor", True) or target.get("study_chat_disabled"):
        public["study_chat_disabled"] = True
    shown = _public_gym(gym_doc, user)
    return {"problem": public, "gym": {**shown, "id": gym, "tutor": False}, "tutor_after_pass": shown["tutor"],
            "jobs": [], "progress": {}, "check_id": attempt, "mastery_check": mastery,
            "origin_title": origin.get("title", slug)}


@app.get("/api/gyms/{gym}/problems/{slug}")
def problem_detail(gym: str, slug: str, user: User = Depends(auth.publisher)):  # also personal API tokens (gymhub.cli)
    workers.record_activity(user)
    gym_doc = require_gym(user, gym)
    doc = store.get("problems", problem_id(gym, slug))
    if doc is None:
        raise HTTPException(404, f"No exercise {gym}/{slug}")
    doc["report_version"] = learner_reports.version(gym_doc, doc)
    if uses_workspace(user, gym_doc):
        # Never show the owner's code: each user sees their own saved code, or the starter.
        current = {}
        for lang in doc.get("langs", []):
            saved = store.get("workspaces", _workspace_id(user.uid, gym, slug, lang))
            current[lang] = saved["code"] if saved else (doc.get("starters") or {}).get(lang, "")
        doc["current"] = current
        doc["revisions"] = {lang: _revision(code) for lang, code in current.items()}
    progress = progress_for(user, gym, gym_doc)["exercises"].get(slug, {})
    jobs = [
        _job_summary(doc_id, job)
        for doc_id, job in _problem_jobs(user, problem_id(gym, slug))
        if job.get("action") in {"test", "bench", "answer"} and _visible(user, job) and not jobqueue.comparison(job)
        and not (job.get("check") or {}).get("flash_week")
    ]
    jobs.sort(key=lambda job: job.get("created_at") or 0, reverse=True)
    if not gym_doc.get("tutor", True):
        doc["study_chat_disabled"] = True
    # The editorial (worked solution) opens after a first attempt, or when the learner asks for it.
    editorial = doc.pop("editorial", "") or ""
    if editorial:
        if _editorial_open(user, gym, slug, progress, jobs):
            doc["editorial"] = editorial
        else:
            doc["editorial_locked"] = True
    if doc.get("kind", "code") != "code":
        # The learner's latest answer, to show it again (their own only, like everything in jobs).
        last = next((store.get("jobs", job["id"]) for job in jobs if job.get("action") == "answer"), None)
        try:
            doc["last_answer"] = json.loads(last["code"]) if last and last.get("code") else None
        except (TypeError, ValueError):
            doc["last_answer"] = None
    bests, tests_changed = {}, {}
    kind = doc.get("kind", "code")
    for lang in doc.get("langs", []) if kind == "code" else [kind]:  # non-code exercises record under their kind
        record = store.get("bests", f"{user.uid}__{gym}__{slug}__{lang}")
        if record:
            bests[lang] = record.get("by_hardware", {})
        solve = store.get("solves", f"{user.uid}__{gym}__{slug}__{lang}")
        if solve and doc.get("tests_hash") and solve.get("tests_hash") != doc["tests_hash"]:
            tests_changed[lang] = {"version": solve.get("version"), "at": solve.get("at")}
    thresholds = medals.thresholds_for(gym_doc, doc) if kind == "code" else None
    record = (store.get("reviews", f"{user.uid}__{gym}__{slug}") or {}) if kind == "code" else {}
    return {
        "mastery": reviews.summary(record),
        **({"flash_week": reviews.flash_week(progress, record, now())} if flashweek.matches(gym, slug) else {}),
        "problem": doc, "gym": {**_public_gym(gym_doc, user), "id": gym}, "progress": progress, "jobs": jobs[:20],
        "owner": not uses_workspace(user, gym_doc), "bests": bests, "tests_changed": tests_changed,
        "medals": {"thresholds": thresholds, "mine": medals.for_gym(store, user.uid, gym).get(slug)} if thresholds else None,
    }


def _editorial_id(user: User, gym: str, slug: str) -> str:
    return f"{user.uid}__{gym}__{slug}"


def _editorial_open(user: User, gym: str, slug: str, progress: dict, jobs: list[dict]) -> bool:
    """Has this learner tried the exercise (a submission, a recorded attempt) or chosen to read the editorial?"""
    if any(job.get("action") in {"test", "answer"} for job in jobs):
        return True
    if any(int(lang.get("attempts") or 0) > 0 or "first_solved" in lang for lang in (progress.get("langs") or {}).values()):
        return True
    return store.get("editorial_views", _editorial_id(user, gym, slug)) is not None


@app.post("/api/gyms/{gym}/problems/{slug}/editorial")
def open_editorial(gym: str, slug: str, user: User = Depends(auth.publisher)):  # also personal API tokens
    """Show the editorial before trying: recorded, so it stays open and the owner's stats can tell."""
    require_gym(user, gym)
    doc = store.get("problems", problem_id(gym, slug))
    if doc is None or not doc.get("editorial"):
        raise HTTPException(404, "This exercise has no editorial")
    reviews.assisted(store, user.uid, gym, slug)
    store.set("editorial_views", _editorial_id(user, gym, slug), {"uid": user.uid, "gym": gym, "slug": slug, "at": now()})
    return {"editorial": doc["editorial"]}


class JobRequest(BaseModel):
    gym: str = Field(max_length=40)
    slug: str = Field(max_length=80)
    lang: str = Field(default="", max_length=20)
    action: str
    code: str | None = Field(default=None, max_length=200_000)
    options: dict = Field(default_factory=dict)
    # The revision of the saved code this one was written from (see `_revision`). A save or submit
    # whose base is no longer what the board holds is refused with 409. Omitted: overwrite.
    base: str | None = Field(default=None, max_length=64)
    # Run on (gymhub/board/runtargets.py): {"runner": id} or {"pool_machine": name}; omitted: Auto.
    target: dict | None = None


def _revision(code: str) -> str:
    """An opaque name for one version of a workspace file: clients only compare it for equality."""
    return hashlib.sha256(code.encode()).hexdigest()[:16]


def _store_workspace(user: User, request: "JobRequest", workspace: str, problem: dict) -> str:
    """Save the user's code in one transaction that also checks `request.base`. Returns the new revision."""
    def apply(saved: dict | None) -> dict:
        if request.base is not None:
            current = saved["code"] if saved else (problem.get("starters") or {}).get(request.lang, "")
            if _revision(current) != request.base:
                raise HTTPException(
                    409,
                    {"message": f"{request.slug} [{request.lang}] changed on the board since you last pulled it. "
                                "Nothing was saved. Pull it again (or push with --force to overwrite it)."},
                )
        return {"uid": user.uid, "gym": request.gym, "slug": request.slug, "lang": request.lang,
                "code": request.code, "updated_at": now()}

    store.transact("workspaces", workspace, apply)
    return _revision(request.code or "")


RUN_ACTIONS = {"run", "test", "bench"}


def _finished_job(user: User, request: "JobRequest", output: str, revision: str | None = None) -> dict:
    """A job the API completed itself (save, reset, hint for workspace users): nothing to run."""
    job_id = new_id()
    store.set(
        "jobs",
        job_id,
        {
            "gym": request.gym, "slug": request.slug, "problem": problem_id(request.gym, request.slug),
            "lang": request.lang, "action": request.action, "code": None, "options": {},
            "status": "done", "ok": True, "output": output, "created_at": now(), "started_at": now(),
            "finished_at": now(), "created_by": user.email, "uid": user.uid, "isolated": True,
            **jobqueue.expiry(request.action),
        },
    )
    return {"id": job_id, **({"revision": revision} if revision else {})}


@app.post("/api/jobs")
def create_job(request: JobRequest, user: User = Depends(auth.publisher)):  # also personal API tokens (gymhub.cli)
    workers.record_activity(user)
    # A complete main.rt is a scratch run. Only this API action can set the
    # lesson flag, never a client-supplied option on a graded submission.
    lesson = request.action == "rattle_lesson"
    if lesson:
        if (request.gym != "rattle" or request.lang != "rattle" or request.target is not None
                or not (request.code or "").strip()):
            raise HTTPException(400, "Enter a Rattle lesson program to run on Modal.")
        request = request.model_copy(update={"action": "run", "options": {}})
    # An explicit API action fails closed on old boards. Use Run's short retention,
    # quotas and cancellation, without saving a solution or fetching a gym bundle.
    scratch = request.action == "scratch"
    if scratch:
        if request.lang != "python" or not (request.code or "").strip() or not gpufallback.chosen({"target": request.target}):
            raise HTTPException(400, "Choose a Modal sandbox and enter Python code to run.")
        request = request.model_copy(update={"action": "run", "options": {}})
    # A distinct API action fails closed on older boards. Runners still receive
    # a regular bench job, always with its own scratch file and progress.
    comparison = request.action == "compare"
    if comparison:
        if not (request.code or "").strip():
            raise HTTPException(400, "Choose a complete solution to compare.")
        request = request.model_copy(update={"action": "bench", "options": {}})
    if request.action not in ACTIONS:
        raise HTTPException(400, f"Unknown action {request.action!r}")
    if request.action in RUN_ACTIONS and not auth.can_run(user):
        raise HTTPException(
            403,
            "Running code is not enabled for members on this board yet. "
            "An admin can turn it on in Admin settings. You can still edit and save.",
        )
    gym_doc = require_gym(user, request.gym)
    problem = store.get("problems", problem_id(request.gym, request.slug))
    if problem is None:
        raise HTTPException(404, "Unknown exercise")
    if request.action == "run" and request.code is None:
        raise HTTPException(400, "Run needs the code to run")
    if lesson:
        if problem.get("kind") != "lesson" or not gymversions.is_bundle_gym(gym_doc):
            raise HTTPException(400, "Only Rattle lessons can run a standalone program.")
    elif not scratch and request.action != "hint" and request.lang not in problem.get("langs", []):
        raise HTTPException(400, f"{request.slug} has no language {request.lang!r}")
    owner = not uses_workspace(user, gym_doc)
    # Re-solving from scratch (spaced review): a scratch run that never replaces the saved solution.
    review = request.action == "test" and request.options.get("review") is True and request.code is not None
    isolated = not owner or review or comparison or scratch or lesson
    check = None
    if "check_id" in request.options:
        check = reviews.active_check(store, user.uid, request.gym, request.slug, request.options["check_id"])
        week = check and check.get("flash_week")
        allowed = review or (week and request.action == "run")
        if not allowed or not check or check["tests_hash"] != problem.get("tests_hash"):
            raise HTTPException(409, "This check has ended or changed. Start a fresh check from practice.")
        if week:
            if not flashweek.matches(request.gym, request.slug) or request.lang != "python":
                raise HTTPException(409, "This check requires the FlashAttention Python exercise.")
            isolated = True
            request.code += flashweek.DRIVER
    if request.action == "hint":
        reviews.assisted(store, user.uid, request.gym, request.slug)
    requires = routing.requirements(request.gym, gym_doc, request.lang)
    # An uploaded gym's jobs grade with the version the learner is looking at.
    bundle = (gym_doc or {}).get("bundle") if not scratch and gymversions.is_bundle_gym(gym_doc) else None
    routed = {"gym": request.gym, "slug": request.slug, "lang": request.lang, "action": request.action, "uid": user.uid,
              "isolated": isolated, "requires": requires, "bundle": bundle}
    wake_cloud = scratch
    if lesson:
        routed["rattle_lesson"] = True
        grader, *_ = _find_grader(user, request.gym, requires, bool(bundle), job=routed)
        if grader is None:
            cloud = gpufallback.choice(store, routed)
            if not cloud:
                raise HTTPException(503, "No Modal lesson runner is online. Try again later.")
            if cloud["blocked"]:
                raise HTTPException(429, cloud["blocked"])
            wake_cloud = True
    if scratch:
        routed["options"] = {"scratchpad": True}
    target = request.target if request.action in RUN_ACTIONS and request.target else None
    from gymhub import flashgpu

    if request.action in RUN_ACTIONS and not target and flashgpu.targets(routed):
        raise HTTPException(400, "Select a compatible GPU in Run on before starting this hardware lab.")
    if target is not None:  # Run on: only where this user could be routed anyway
        refused = runtargets.check(store, {**routed, "target": target})
        if refused:
            raise HTTPException(403, refused)
        routed["target"] = target
    job_id = new_id()
    if request.action in RUN_ACTIONS and not user.is_admin:
        try:
            quotas.check_and_count(store, user.uid, job_id)
        except quotas.QuotaExceeded as exc:
            raise HTTPException(429, str(exc)) from exc

    if not owner:
        workspace = _workspace_id(user.uid, request.gym, request.slug, request.lang)
        revision = None
        if request.action in {"save", "test", "bench"} and request.code is not None and not (review or comparison):
            revision = _store_workspace(user, request, workspace, problem)
        if request.action == "save":
            return _finished_job(user, request, "Saved to your workspace.\n", revision)
        if request.action == "reset":
            store.delete("workspaces", workspace)
            return _finished_job(user, request, f"Restored the starter for {request.slug} [{request.lang}].\n")
        if request.action == "hint":
            count = request.options.get("count")
            if isinstance(count, int) and count > 0:
                data = progress_for(user, request.gym, gym_doc)
                entry = data["exercises"].setdefault(request.slug, {"hints_seen": 0, "langs": {}})
                entry["hints_seen"] = max(entry.get("hints_seen", 0), count)
                _save_user_progress(user, request.gym, data)
            return _finished_job(user, request, "")

    options = {key: value for key, value in request.options.items() if key in {"runs", "count"} and isinstance(value, int)}
    if request.action == "bench" and request.options.get("profile") is True:
        options["profile"] = True
    if request.action == "bench" and medals.bet_value(request.options.get("bet")) is not None:
        options["bet"] = medals.bet_value(request.options["bet"])  # the learner's guess at the speedup
    if review:
        options["review"] = True
    if comparison:
        options = {"comparison": True, "runs": 7}
    if scratch:
        options = routed["options"]
    if request.action == "run" and request.options.get("cases"):
        cases = request.options["cases"]
        if not isinstance(cases, list) or len(cases) > 20 or len(json.dumps(cases)) > 64_000:
            raise HTTPException(400, "Custom cases must be a list of at most 20 cases, 64 KB in total")
        options["cases"] = cases
        options["only_custom"] = bool(request.options.get("only_custom"))
    store.set(
        "jobs",
        job_id,
        {
            "gym": request.gym,
            "slug": request.slug,
            "problem": problem_id(request.gym, request.slug),
            "lang": request.lang,
            "action": request.action,
            "code": request.code,
            "options": options,
            **({"rattle_lesson": True} if lesson else {}),
            **({"check": check} if check else {}),
            "status": "queued",
            "created_at": now(),
            "created_by": user.email,
            "uid": user.uid,
            "isolated": isolated,
            "requires": requires,
            "bundle": bundle,
            "tests_hash": problem.get("tests_hash"),
            "output": "",
            **({"target": target} if target else {}),
            **jobqueue.expiry("run" if comparison else request.action),
        },
    )
    health.log_created(job_id, {"uid": user.uid, "gym": request.gym, "slug": request.slug, "lang": request.lang,
                                "action": request.action, "isolated": isolated})
    reply = {"id": job_id, **({"revision": revision} if not owner and revision else {})}
    if scratch or lesson:
        if wake_cloud:
            gpufallback.wake_if_needed(store, routed)
        return reply
    if target:
        warning = runtargets.waiting(store, routed)
        if gpufallback.chosen(routed):  # "Run on: Cloud T4": start the on-demand host now
            gpufallback.wake_if_needed(store, {**routed, "id": job_id})
    else:
        runners = list(store.recent("runners", "heartbeat_at", 50))
        warning = _no_machine_warning(user, request.gym, requires, bool(bundle), job=routed, runners=runners)
        if warning and request.action in gpufallback.ACTIONS:
            # None of their machines can grade it: the cloud grader may (gymhub/gpufallback.py), started now.
            routed_job = {**routed, "id": job_id}
            warning = gpufallback.note(store, routed_job) or warning
            gpufallback.wake_if_needed(store, routed_job)
        # Only a note: a busy machine of their own is no reason to start the paid cloud grader.
        warning = warning or _busy_warning(user, request.gym, requires, bool(bundle), routed, runners)
    if warning:
        reply["warning"] = warning
    return reply


def _find_grader(user: User, gym: str, requires: dict, bundle: bool = False, job: dict | None = None,
                 runners: list | None = None, *, listed_doc: dict | None = None) -> tuple[dict | None, set, int, int]:
    """The first online machine this user may use that can run the job (None when there is none), and
    for messages: what the others lack, how many are online, and how many of those grade only their
    owners' jobs. A pool bridge counts with the pool's capabilities for the jobs it grades there
    (gymhub/routing.py). `runners` saves the store read when checking many gyms at once."""
    reasons = set()
    job = {"gym": gym, "uid": user.uid, "bundle": bundle, **(job or {})}
    online, private = 0, 0
    if runners is None:
        runners = store.recent("runners", "heartbeat_at", 50)
    for runner_id, runner in runners:
        if time.time() - runner.get("heartbeat_at", 0) >= RUNNER_ONLINE_SECONDS or workers.legacy_runner(runner):
            continue
        # Callers check cloud fallback separately so a warm host still gets
        # the allowance check, warning and wake-up when no regular grader fits.
        if gpufallback.is_fallback_host(runner.get("capabilities")):
            continue
        online += 1
        # Whose jobs it takes (private unless shared, gymhub/board/workers.py), which gyms may reach it.
        if not runtargets.allowed(store, runner_id, runner, job, listed_doc=listed_doc):
            private += 1
            continue
        if not routing.serves(runner, gym, bundle):
            continue
        if routing.refuses(runner.get("capabilities"), job):
            continue
        missing = routing.unmet(routing.for_job(runner.get("capabilities"), job), requires)
        if missing is None:
            return runner, reasons, online, private
        reasons.add(missing)
    return None, reasons, online, private


def _gradable(user: User, gym_id: str, doc: dict, runners: list) -> bool:
    """Can a machine that is up grade this gym's exercises for this user now? Used to point a new
    learner at an exercise that runs (a machine without a GPU should not start with a GPU kernel).
    A gym whose publishing machine lacks a module it needs (`machine_ready` false, gymhub/runner/catalog.py)
    grades only on the pool, which brings its own image."""
    bundle = doc.get("bundle") if gymversions.is_bundle_gym(doc) else None
    job = {"isolated": uses_workspace(user, doc), "action": "test", "gym_public": gymaccess.public(doc)}
    if gym_id == "rattle" and bundle:
        job.update(gym=gym_id, uid=user.uid, bundle=bundle, lang="rattle")
    requires = routing.requirements(gym_id, doc, job.get("lang", ""))
    grader, *_ = _find_grader(user, gym_id, requires, bool(bundle), job, runners, listed_doc=doc)
    if grader is None:
        if job.get("lang") == "rattle":
            option = gpufallback.choice(store, {**job, "requires": requires})
            return bool(option and not option["blocked"])
        if requires.get("gpu"):
            return gpufallback.available(store)
        if not any(isinstance(lang, dict) and lang.get("id") == "python" for lang in doc.get("langs") or []):
            return False
        return (gpufallback.wants_cpu({**job, "lang": "python", "requires": requires, "bundle": bundle})
                and gpufallback.available(store, cpu=True))
    full = {"gym": gym_id, "uid": user.uid, "bundle": bundle, **job}
    return doc.get("machine_ready", True) is not False or routing.on_pool(grader.get("capabilities"), full)


def _busy_warning(user: User, gym: str, requires: dict, bundle: bool, job: dict, runners: list) -> str | None:
    """When every machine that could take the job is in the middle of another one: which one, and with what."""
    full, first = {"gym": gym, "uid": user.uid, "bundle": bundle, **job}, None
    while True:
        grader, *_ = _find_grader(user, gym, requires, bundle, job, runners)
        if grader is None:
            return first
        runner_id = next(key for key, doc in runners if doc is grader)
        note = runtargets.busy_with(store, runner_id, grader, full)
        if note is None:
            return None
        first = first or note
        runners = [item for item in runners if item[0] != runner_id]


def _no_machine_warning(user: User, gym: str, requires: dict, bundle: bool = False, job: dict | None = None,
                        runners: list | None = None) -> str | None:
    """Say so when no online machine this user may use can run the job (it waits in the queue). A
    pool bridge counts with the pool's capabilities for the jobs it grades there (gymhub/routing.py)."""
    grader, reasons, online, private = _find_grader(user, gym, requires, bundle, job, runners)
    if grader is not None:
        return None
    if reasons:
        return f"No online machine can run this yet (needs {', '.join(sorted(reasons))}). It will wait in the queue."
    if not workers.pools_enabled():
        return ("None of your workers is online. Your runs are graded on your own workers only: add or start one on the "
                "Compute page. The job will wait in the queue until one connects.")
    if online and online == private:
        return ("The machines on this board grade only their owners' jobs, and none is shared with you yet. "
                "The job will wait in the queue until an owner shares a machine (or the pool) with you.")
    return "No machine is online right now. The job will wait in the queue until one connects."


@app.get("/api/run-targets")
def run_targets(gym: str, slug: str, lang: str = "", user: User = Depends(current_user), scratch: bool = False):
    """The "Run on" choices for an exercise: the machines this user's job could run on now."""
    gym_doc = require_gym(user, gym)
    if store.get("problems", problem_id(gym, slug)) is None:
        raise HTTPException(404, "Unknown exercise")
    if not auth.can_run(user):
        return {"choices": []}
    if scratch:
        requires = routing.requirements(gym, gym_doc, lang)
        if lang != "python" or (requires["gpu"] and not user.is_admin):
            return {"choices": []}
        option = gpufallback.choice(store, {"gym": gym, "slug": slug, "lang": lang, "action": "run",
                                            "uid": user.uid, "isolated": True, "options": {"scratchpad": True},
                                            "requires": requires})
        return {"choices": [option] if option else [], "scratch": True}
    bundle = (gym_doc or {}).get("bundle") if gymversions.is_bundle_gym(gym_doc) else None
    job = {"gym": gym, "slug": slug, "lang": lang, "action": "test", "uid": user.uid, "isolated": uses_workspace(user, gym_doc),
           "requires": routing.requirements(gym, gym_doc, lang), "bundle": bundle}
    return {"choices": runtargets.choices(store, job)}


def _own_job(job_id: str, user: User) -> dict:
    doc = store.get("jobs", job_id)
    if doc is None or not _visible(user, doc):
        raise HTTPException(404, "No such job")
    return doc


# A wake can race the host's final lease poll or fail in transit. Retry
# while a learner watches a queued Rattle job, at most once per interval
# across streams and pollers on this board instance.
_RATTLE_WAKE_INTERVAL = 15
_rattle_wake_lock = threading.Lock()
_next_rattle_wake = 0.0


def _retry_rattle_wake(doc: dict) -> None:
    global _next_rattle_wake
    if (doc.get("status") != "queued" or doc.get("gym") != "rattle"
            or not gpufallback.wants_rattle(doc) or not gpufallback.enabled()
            or now() - doc["created_at"] < _RATTLE_WAKE_INTERVAL):
        return
    with _rattle_wake_lock:
        at = time.monotonic()
        if at < _next_rattle_wake:
            return
        _next_rattle_wake = at + _RATTLE_WAKE_INTERVAL
    # Recheck worker eligibility, routing and allowances. Never enqueue a second job.
    gpufallback.wake_if_needed(store, doc)


@app.get("/api/jobs/{job_id}")
def job_detail(job_id: str, user: User = Depends(auth.publisher)):  # also personal API tokens (gymhub.cli)
    doc = _own_job(job_id, user)
    _retry_rattle_wake(doc)
    doc.pop("code", None)
    return {**doc, "id": job_id}


JOB_FIELDS = ("gym", "slug", "lang", "action", "status", "ok", "created_at", "started_at", "finished_at", "runner", "hardware", "tries",
              "host", "via", "target", "mastery")
STREAM_SECONDS = 3600
JOB_KEEPALIVE_SECONDS = 15


@app.get("/api/jobs/{job_id}/events")
async def job_events(job_id: str, request: Request, user: User = Depends(current_user)):
    """Server-Sent Events for one job: its fields and its output as it grows, until it finishes.

    Each event is JSON: the job's fields plus either "append" (new output) or "output" (all of it,
    when the output was replaced, e.g. after a retry). A comment line keeps idle connections open.
    """
    initial = _own_job(job_id, user)
    loop = asyncio.get_running_loop()
    updates: asyncio.Queue = asyncio.Queue()
    stop = store.watch_doc("jobs", job_id, lambda doc: loop.call_soon_threadsafe(updates.put_nowait, doc))

    async def stream():
        doc = initial
        sent = ""
        started = time.time()
        try:
            while time.time() - started < STREAM_SECONDS:
                if await request.is_disconnected():
                    return
                try:
                    doc = await asyncio.wait_for(updates.get(), timeout=JOB_KEEPALIVE_SECONDS)
                except asyncio.TimeoutError:
                    if doc.get("status") == "queued" and doc.get("gym") == "rattle":
                        await run_in_threadpool(_retry_rattle_wake, doc)
                    yield ": keep-alive\n\n"
                    continue
                if doc is None:
                    yield f"data: {json.dumps({'status': 'gone'})}\n\n"
                    return
                event = {key: doc.get(key) for key in JOB_FIELDS} | {"id": job_id}
                output = doc.get("output") or ""
                if output.startswith(sent):
                    event["append"] = output[len(sent):]
                else:
                    event["output"] = output
                sent = output
                yield f"data: {json.dumps(event)}\n\n"
                if doc.get("status") in {"done", "error", "cancelled"}:
                    return
        finally:
            stop()

    headers = {"Cache-Control": "no-store", "X-Accel-Buffering": "no"}
    return StreamingResponse(stream(), media_type="text/event-stream", headers=headers)


@app.get("/api/jobs/{job_id}/code")
def job_code(job_id: str, user: User = Depends(current_user)):
    """The code a submission ran with. Run-mode jobs keep no code."""
    doc = _own_job(job_id, user)
    if doc.get("code") is None:
        raise HTTPException(404, "This job has no stored code (runs are never stored)")
    keys = ("gym", "slug", "lang", "action", "status", "ok", "created_at")
    return {"id": job_id, "code": doc["code"], **{key: doc.get(key) for key in keys}}


@app.post("/api/jobs/{job_id}/cancel")
def cancel_job(job_id: str, user: User = Depends(auth.publisher)):  # also personal API tokens (gymhub.cli)
    doc = _own_job(job_id, user)
    if doc.get("status") == "queued":
        end = {"status": "cancelled", "finished_at": now()}
        if jobqueue.comparison(doc) or gpufallback.scratchpad(doc) or doc.get("rattle_lesson"):
            end["code"] = None
        if store.claim("jobs", job_id, {"status": "queued"}, end):
            health.log_finished(job_id, doc, end)
    else:
        store.set("jobs", job_id, {"cancel": True}, merge=True)
    return {"ok": True}


@app.get("/healthz")
def healthz():
    return {"ok": True}


@app.get("/api/version")
def version():
    # The commit this revision was deployed from (deploy/gcp.sh stamps GYMHUB_COMMIT): a deploy checks that the
    # public board reports the commit it just shipped. Not /healthz: Cloud Run's front end reserves some paths
    # ending in "z" on run.app URLs.
    return {"commit": os.environ.get("GYMHUB_COMMIT", ""), "revision": os.environ.get("K_REVISION", "")}


# The two gymkit modules the browser runs examples with (static/browser-worker.js): comparison and
# the examples runner. Both are public code; no grader is ever served.
BROWSER_PY = {name: Path(__file__).resolve().parents[2] / "gymkit" / name for name in ("compare.py", "examples.py")}


@app.get("/browser/{name}")
def browser_python(name: str):
    if name not in BROWSER_PY:
        raise HTTPException(404, "Not found")
    return PlainTextResponse(BROWSER_PY[name].read_text(), media_type="text/x-python; charset=utf-8",
                             headers={"Cache-Control": "no-cache"})


app.add_api_route(study.PATH, study.reader, methods=["GET"])
app.add_api_route(study.MEMORY_PATH, study.reader, methods=["GET"])
app.add_api_route(study.CPU_PATH, study.reader, methods=["GET"])
app.add_api_route(study.PAPERS_PATH, study.reader, methods=["GET"])


@app.get("/static/try.html", include_in_schema=False)
def old_retry_simulation():
    # This page was in the sitemap. Send saved links and search results to the course list.
    return RedirectResponse("/gyms", status_code=301)


_assets = {}


def _versioned_index() -> str:
    """index.html with ?v=<content hash> on our assets, so a deploy is never hidden by a browser cache."""
    html = (STATIC / "index.html").read_text()
    for name in set(re.findall(r'"/static/([a-zA-Z0-9_.-]+\.(?:js|css))"', html)):
        source = (STATIC / name).read_bytes()
        version = hashlib.sha256(source).hexdigest()[:12]
        _assets[f"/static/{name}?v={version}"] = pack_asset(source)
        html = html.replace(f"/static/{name}", f"/static/{name}?v={version}")
    return html


INDEX_HTML = _versioned_index()
app.mount("/static", BoardAssets(STATIC, _assets), name="static")
# Only the homepage gets this introduction. Library pages supply their own head and article.
HOME_HTML = INDEX_HTML.replace("<title>GymHub</title>", seo.head_tags("/", seo.TITLE, seo.DESCRIPTION), 1).replace(
    '<main id="view"></main>', f"""<main id="view">
    <section class="panel" id="home-intro">
      <h1>{seo.TITLE}</h1><p>{seo.DESCRIPTION}</p>
      <a href="/gyms">Browse programming courses and exercises</a> ·
      <a href="/papers">Read AI research paper guides</a>
    </section></main>""", 1)


@app.get("/docs/gym-markdown")
def gym_markdown_guide():
    """The Gym Markdown reference, as plain Markdown for people and agents (gymhub/GYM_MARKDOWN.md)."""
    return PlainTextResponse(gymmd.guide(), media_type="text/markdown; charset=utf-8")


@app.get("/{path:path}")
def spa(path: str, request: Request):
    if path.startswith(("api/", "gyms/", "papers/")):
        raise HTTPException(404, "Not found")
    headers = {"Cache-Control": "no-cache"}
    if not path and "signin" not in request.query_params:
        return HTMLResponse(HOME_HTML, headers=headers)
    # Sign-in and fallback routes share an empty app shell.
    headers["X-Robots-Tag"] = "noindex"
    return HTMLResponse(INDEX_HTML, headers=headers)


if os.environ.get("GYMHUB_AUTH") not in {None, "app", "iap", "local", "dev"}:
    raise SystemExit("GYMHUB_AUTH must be app, iap, local or dev")
