"""Workers: machines that run jobs. Token management for admins, and the API workers call.

A worker token looks like `gw_<id>_<secret>`. Only a SHA-256 of the secret is stored, so the board can
check a token but never show it again; revoking deletes it. Workers hold no cloud credentials: everything
they do goes through /v1/worker/*, which only lets them

  - report a heartbeat (machine name, GPU, gyms)
  - publish gym catalogs, the owner's code and progress (only workers owned by an admin)
  - lease a queued job, stream its output, extend the lease, and complete it
  - read and write the progress of the user whose isolated job they are running

workers/{id}   name, owner_uid, owner_email, token_hash, created_at, last_seen, revoked
runners/{id}   heartbeat (what the Compute page shows)
"""

import hashlib
import hmac
import logging
import secrets
import threading
import time

import os
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field

from gymhub import bundle, gpufallback, guard, gymaccess, gymversions, health, jobqueue, poolview, routing
from gymhub.board import auth
from gymhub.board.auth import User, current_user, require_admin
from gymhub.store import expires_in, now, problem_id

router = APIRouter()
_cache: dict[str, tuple[float, dict]] = {}
_lock = threading.Lock()
_activity = {"written": 0.0, "read": 0.0, "at": 0.0}

# What machines cost the board is requests and Firestore reads per poll, so they poll fast only while
# someone whose jobs they take is using the board. With workers only (no GYMHUB_POOLS), that is the
# machine's owner: a member's worker polls fast while that member works, and an idle worker's polls
# cost no Firestore read (its lease is answered from what the board knows, see `lease`). Opening the
# board (/api/me) wakes the owner's workers, so the first test rarely waits for an idle poll; at worst
# IDLE_POLL_MS. An idle poll costs one small request: 20 idle workers stay inside Cloud Run's free tier.
ACTIVE_POLL_MS = 2000
IDLE_POLL_MS = 30_000
# After a burst of work, avoid checking an empty queue every two seconds for
# the whole active window. This is a delay hint only, never a cached job result.
_EMPTY_DELAYS = (ACTIVE_POLL_MS, ACTIVE_POLL_MS, 4000, 6000, 8000)
_empty_polls: dict[str, tuple[float, int]] = {}
ACTIVE_WINDOW = 10 * 60
IDLE_LEASE_CHECK_SECONDS = 900  # recovery scan for jobs with no activity signal
# Firestore cost per idle poll is what makes extra machines cost money, so these are read rarely:
ACTIVITY_CACHE_SECONDS = 300  # "is the board being used for jobs admin machines take?"
SWEEP_EVERY_SECONDS = 300  # requeue expired leases, drop old run-mode jobs (per board instance)
LAST_SEEN_EVERY_SECONDS = 300  # how often a heartbeat also updates workers/{id}.last_seen
STAGING_LAST_SEEN_SECONDS = 3600
OWN_WORKERS_SECONDS = 600  # how long an instance remembers which workers a user owns
HEARTBEAT_MS = 120_000
IDLE_HEARTBEAT_MS = 300_000  # leases still poll every 30 seconds to pick up activity
WORKER_DOC_SECONDS = 300  # how long an instance trusts its copy of workers/{id} (token, owner activity)
_sweep = {"at": 0.0}
_capabilities: dict[str, tuple[float, dict | None]] = {}  # worker id -> (time, capabilities from its heartbeat)
_last_seen: dict[str, float] = {}
_own_workers: dict[tuple[int, str], tuple[float, list[str]]] = {}  # (store, uid) -> (time, ids of the workers they own)
_user_activity_written: dict[tuple[int, str], float] = {}  # (store, uid) -> when this instance last marked their workers
_idle_checked: dict[str, tuple[float, bool]] = {}  # last idle queue check and whether board jobs can wake it
# On-demand hosts poll each second while busy, even with a backlog only other machines can run.
STAGING_RESCAN_SECONDS = 30
STAGING_MARKER_SECONDS = 10  # less than the Modal host's 20 second idle exit
_staging_misses: dict[str, tuple[float, str, list[str], dict]] = {}
_staging_marker: tuple[float, str | None] = (0, None)
_stop_marker_watch = None
_heartbeats: dict[str, tuple[float, dict, dict]] = {}  # worker id -> (when written, its fields, the doc written)


def watch_staging_work():
    """One metered marker listener per staging worker service, shared by every busy host."""
    global _stop_marker_watch
    if (not guard.Fuse.staging() or os.environ.get("GYMHUB_SURFACE") != "workers"
            or _stop_marker_watch is not None):
        return

    def changed(doc):
        global _staging_marker
        _staging_marker = (time.monotonic() + STAGING_MARKER_SECONDS, (doc or {}).get("rev"))

    try:
        _stop_marker_watch = _store().watch_doc("board_cache", "work", changed)
    except Exception:
        # The synchronous marker read remains available if the listener cannot start.
        logging.getLogger(__name__).exception("Unable to watch staging work marker")


def stop_staging_watch():
    global _stop_marker_watch, _staging_marker
    if _stop_marker_watch is not None:
        _stop_marker_watch()
        _stop_marker_watch = None
    _staging_marker = (0, None)
    _staging_misses.clear()


def _work_marker(store):
    """Fall back to a direct read before an idle host can exit if the stream stalls."""
    global _staging_marker
    cached = _staging_marker
    if cached[1] and time.monotonic() < cached[0]:
        return cached[1]
    marker = (store.get("board_cache", "work") or {}).get("rev")
    if _stop_marker_watch is not None and _staging_marker is cached:
        _staging_marker = (time.monotonic() + STAGING_MARKER_SECONDS, marker)
    return marker


def _store():
    from gymhub.board.app import store

    return store


# ---- activity: workers poll fast only while people use the board --------------------------------


def record_activity(user: User | None = None) -> None:
    """Called on exercise views and job submissions (`user`), and on uploads that machines validate
    (None). Workers only: marks the user's own workers, so they poll fast while their owner works.
    Otherwise (or for board jobs), the board-wide mark. Each is written at most once a minute per instance."""
    if user is not None and not pools_enabled():
        _mark_own_workers(user)
        return
    stamp = time.time()
    if stamp - _activity["written"] < 60:
        return
    _activity["written"] = stamp
    _activity["at"] = stamp
    _store().set("settings", "activity", {"at": stamp})


def _mark_own_workers(user: User) -> None:
    stamp = time.time()
    store = _store()
    key = (id(store), user.uid)  # one store per process in production; tests make a new one each time
    if stamp - _user_activity_written.get(key, 0) < 60:
        return
    _user_activity_written[key] = stamp
    known = _own_workers.get(key)
    if known is None or stamp - known[0] > OWN_WORKERS_SECONDS:
        ids = [doc_id for doc_id, doc in store.where("workers", "owner_uid", user.uid) if not doc.get("revoked")]
        known = _own_workers[key] = (stamp, ids)
    for worker_id in known[1]:
        store.set("workers", worker_id, {"owner_active_at": stamp}, merge=True)
        with _lock:  # this instance sees it at once; others within WORKER_DOC_SECONDS (worker_doc)
            cached = _cache.get(worker_id)
            if cached:
                _cache[worker_id] = (cached[0], {**cached[1], "owner_active_at": stamp})


def _board_active() -> bool:
    """Was the board used for jobs any admin machine takes (validations, or anything with pools on)
    in the last ACTIVE_WINDOW? Read from the store at most every ACTIVITY_CACHE_SECONDS."""
    stamp = time.time()
    if stamp - _activity["read"] > ACTIVITY_CACHE_SECONDS:
        _activity["read"] = stamp
        _activity["at"] = max(_activity["at"], (_store().get("settings", "activity") or {}).get("at", 0))
    return stamp - _activity["at"] < ACTIVE_WINDOW


def _active_for(worker: "Worker | None") -> bool:
    """Should this worker poll fast? With the pool on, whenever anyone uses the board (as before).
    With workers only, while its owner does (`owner_active_at` on its workers doc, which the board
    reads anyway to check the token, see worker_doc), and an admin's machine also while there
    are board jobs such as validations."""
    if worker is None or pools_enabled():
        return _board_active()
    owner_at = worker_doc(worker.id).get("owner_active_at") or 0
    if time.time() - owner_at < ACTIVE_WINDOW:
        return True
    return worker.owner_is_admin and _board_active()


def poll_interval_ms(worker: "Worker | None" = None) -> int:
    return ACTIVE_POLL_MS if _active_for(worker) else IDLE_POLL_MS


# ---- tokens ------------------------------------------------------------------------------------


def _hash(secret: str) -> str:
    return hashlib.sha256(secret.encode()).hexdigest()


class Worker(BaseModel):
    id: str
    name: str
    owner_uid: str
    owner_email: str
    owner_is_admin: bool = False
    shared_uids: list[str] = []
    shared_everyone: bool = False


class PollPaused(Exception):
    """An authenticated poll needs an idle reply so existing runners back off."""


def _token_parts(request: Request) -> tuple[str, str]:
    header = request.headers.get("authorization", "")
    token = header.removeprefix("Bearer ").strip()
    if not token.startswith("gw_") or token.count("_") < 2:
        raise HTTPException(401, "Missing or malformed worker token")
    _prefix, worker_id, secret = token.split("_", 2)
    return worker_id, _hash(secret)


def _verified_token(request: Request) -> tuple[str, dict]:
    worker_id, digest = _token_parts(request)
    doc = worker_doc(worker_id)
    if not doc or doc.get("revoked") or not hmac.compare_digest(doc.get("token_hash", ""), digest):
        raise HTTPException(401, "This worker token is not valid (revoked or wrong)")
    return worker_id, doc


def current_worker(request: Request) -> Worker:
    return _authorized_worker(request, *_verified_token(request))


def _authorized_worker(request: Request, worker_id: str, doc: dict) -> Worker:
    worker = worker_from_doc(worker_id, doc)
    if worker is None:
        raise HTTPException(403, "The owner of this worker is disabled")
    from gymhub.board.app import fuse

    # During a staging stop the middleware already rejects new work. A member's machine
    # must still be able to finish its own lease using the usual token and lease checks.
    draining = fuse.staging_paused() and request.url.path.startswith(("/v1/worker/jobs/", "/v1/worker/sessions/"))
    if fuse.resting and not worker.owner_is_admin and not draining:
        if request.url.path in ("/v1/worker/lease", "/v1/worker/heartbeat"):
            raise PollPaused
        raise HTTPException(503, "The board is resting until 00:00 UTC (it used today's allowance)")
    return worker


def worker_doc(worker_id: str) -> dict:
    """workers/{id}, read from the store at most every WORKER_DOC_SECONDS per instance ({} when there
    is none): every request a machine makes checks its token, so a shorter time is a read per machine
    per minute. Revoking a token or changing its sharing applies at once on the instance that did it
    and reaches other instances within that time; so does the owner's activity (`_mark_own_workers`)."""
    with _lock:
        cached = _cache.get(worker_id)
    if cached and time.time() - cached[0] < WORKER_DOC_SECONDS:
        return cached[1]
    doc = _store().get("workers", worker_id) or {}
    with _lock:
        _cache[worker_id] = (time.time(), doc)
    return doc


def worker_from_doc(worker_id: str, doc: dict) -> Worker | None:
    """The worker a workers/{id} document describes; None when its owner is disabled."""
    owner = auth.load_user(doc["owner_uid"]) if doc.get("owner_uid", "").startswith("g_") else None
    owner_is_admin = (owner or {}).get("role") == "admin" or doc.get("owner_email") in auth.admin_emails() or auth.mode() == "dev"
    if owner is not None and owner.get("status") == "disabled":
        return None
    return Worker(
        id=worker_id, name=doc.get("name", worker_id), owner_uid=doc["owner_uid"], owner_email=doc.get("owner_email", ""),
        owner_is_admin=owner_is_admin, shared_uids=doc.get("shared_uids") or [], shared_everyone=bool(doc.get("shared_everyone")),
    )


def _require_owner_worker(worker: Worker) -> None:
    if not worker.owner_is_admin:
        raise HTTPException(403, "Only workers owned by an admin may publish gyms")


class NewWorker(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    # What the token is for, as the Compute page shows it: a pool bridge (the dispatcher, pool step 2)
    # or a worker. Only a label: what a machine may do follows from what it reports.
    kind: Literal["bridge", "worker"] = "worker"


def pools_enabled() -> bool:
    """GYMHUB_POOLS=1 turns the compute pool back on for this board: pool bridges (dispatchers) take
    jobs, shared machines grade for the people they are shared with, and the Compute page shows the
    pool's setup. Off by default: the board grades with workers only, and a worker grades only its
    owner's runs (another member's run waits for that member's own worker)."""
    return os.environ.get("GYMHUB_POOLS", "").strip().lower() in ("1", "true", "yes")


def is_bridge(capabilities: dict | None) -> bool:
    """A runner that grades through the compute pool: a pool bridge or a dispatcher."""
    caps = capabilities or {}
    return bool(caps.get("pool") or caps.get("dispatch_only"))


def hosted() -> bool:
    """A board on the internet (Google sign-in or IAP), not one on a laptop or a LAN."""
    return auth.mode() in ("app", "iap")


def legacy_runner(doc: dict) -> bool:
    """A runners document the board no longer lists or sends jobs to: one with nothing in it (left by
    removing a worker that had never connected), and, with workers only, a pool bridge or dispatcher,
    or, on a hosted board, a direct runner (a checkout reading the store with cloud credentials, from
    before workers; it has no owner and no worker token). A local board's own runner is direct and stays."""
    if not doc.get("name") and not doc.get("capabilities"):
        return True
    if pools_enabled():
        return False
    if is_bridge(doc.get("capabilities")):
        return True
    return not doc.get("worker_id") and hosted()


CLEANUP_VERSION = 1


def prune_runners(store, force: bool = False) -> list[str]:
    """Delete the runners documents nothing uses any more, once per CLEANUP_VERSION (settings/runners_cleanup
    remembers it; `force` runs it anyway): blank ones, those of removed (revoked) or deleted workers, and
    legacy runners (`legacy_runner`) that are offline. Returns the deleted ids."""
    if not force and (store.get("settings", "runners_cleanup") or {}).get("version", 0) >= CLEANUP_VERSION:
        return []
    deleted = []
    for runner_id, doc in store.recent("runners", "heartbeat_at", 500):
        stale = time.time() - (doc.get("heartbeat_at") or 0) >= health.RUNNER_ONLINE_SECONDS
        if doc.get("worker_id"):
            worker = store.get("workers", doc["worker_id"])
            gone = worker is None or bool(worker.get("revoked"))
        else:
            gone = False
        blank = not doc.get("name") and not doc.get("capabilities")
        if gone or blank or (stale and legacy_runner(doc)):
            store.delete("runners", runner_id)
            _heartbeats.pop(runner_id, None)
            deleted.append(runner_id)
    store.set("settings", "runners_cleanup", {"version": CLEANUP_VERSION, "at": now(), "deleted": deleted})
    return deleted


@router.post("/api/workers/cleanup")
def cleanup_runners(_admin: User = Depends(require_admin)):
    """Delete the machine records nothing uses any more now (prune_runners), not only once at start."""
    return {"deleted": prune_runners(_store(), force=True)}


@router.post("/api/workers")
def create_worker(body: NewWorker, admin: User = Depends(require_admin)):
    if body.kind == "bridge" and not pools_enabled():
        raise HTTPException(409, "This board grades with workers only (no compute pool): add a worker instead.")
    worker_id = secrets.token_hex(6)
    secret = secrets.token_urlsafe(32)
    _store().set(
        "workers", worker_id,
        {"name": body.name.strip(), "owner_uid": admin.uid, "owner_email": admin.email, "token_hash": _hash(secret),
         "created_at": now(), "last_seen": None, "revoked": False, "kind": body.kind},
    )
    # The only time the token is shown. api_url: where the machine reaches the board (behind IAP, the
    # worker-only service deploy/gcp.sh sets as GYMHUB_WORKER_URL; empty means the board's own address).
    return {"id": worker_id, "name": body.name.strip(), "token": f"gw_{worker_id}_{secret}",
            "api_url": os.environ.get("GYMHUB_WORKER_URL", "")}


def _machine(doc: dict, runner: dict) -> dict:
    """What the Compute page shows of a worker's machine, from its latest heartbeat (runners/{id})."""
    # The host's links carry its key: the board uses them, no page shows them.
    caps = {k: v for k, v in (runner.get("capabilities") or {}).items() if k not in ("wake_url", "tool_url")}
    if (runner.get("capabilities") or {}).get("wake_url"):
        caps["on_demand"] = True  # a host the board wakes for each job (Modal): no heartbeat between jobs
    online = time.time() - (runner.get("heartbeat_at") or 0) < health.RUNNER_ONLINE_SECONDS
    return {"online": online, "busy": runner.get("busy") if online else None, "gpu": runner.get("gpu"), "platform": runner.get("platform"),
            "capabilities": caps or None, "last_seen": max(doc.get("last_seen") or 0, runner.get("heartbeat_at") or 0) or None,
            "connected": bool(runner) or bool(doc.get("last_seen"))}


@router.get("/api/workers")
def list_workers(_admin: User = Depends(require_admin)):
    """Every worker on the board (admins), with its machine's state; pool bridge tokens apart, and only
    with the pool on (with workers only they get no jobs: `legacy` lists them so an admin can revoke them)."""
    store = _store()
    runners = dict(store.recent("runners", "heartbeat_at", 200))
    workers, legacy = [], []
    for worker_id, doc in store.recent("workers", "created_at", 200):
        if doc.get("revoked"):
            continue
        runner = runners.get(worker_id) or {}
        row = ({key: doc.get(key) for key in ("name", "owner_email", "created_at")}
               | {"id": worker_id, "kind": doc.get("kind") or "worker"} | _machine(doc, runner))
        if not pools_enabled() and (row["kind"] == "bridge" or is_bridge(runner.get("capabilities"))):
            legacy.append(row)
        else:
            workers.append(row)
    return {"workers": workers, "legacy": legacy}


@router.delete("/api/workers/{worker_id}")
def revoke_worker(worker_id: str, _admin: User = Depends(require_admin)):
    store = _store()
    if store.get("workers", worker_id) is None:
        raise HTTPException(404, "No such worker")
    return _revoke(worker_id)


# ---- the worker API --------------------------------------------------------------------------


class Heartbeat(BaseModel):
    capabilities: dict | None = None
    name: str = Field(default="", max_length=80)
    host: str = Field(default="", max_length=120)
    gpu: str = Field(default="", max_length=120)
    platform: str = Field(default="", max_length=120)
    gyms: list[str] = Field(default_factory=list, max_length=50)
    busy: str | None = None
    repo: str = Field(default="", max_length=400)
    stopping: bool = False
    pool_report: dict | None = None  # a pool bridge's view of its pool, for the Compute page (gymhub/poolview.py)


# Hints are only for declining leases and repeating identical idle status.
# No grant of work, changed capabilities, or other worker action may use one.
_idle_beats: dict[str, tuple[tuple, dict, Worker, dict]] = {}
_empty_queues: dict[str, tuple] = {}


def _idle_worker(request, revision, body=None):
    from gymhub.board.app import fuse

    worker_id, digest = _token_parts(request)
    hint = _idle_beats.get(worker_id)
    if not hint or fuse.resting or pools_enabled():
        return None
    seen, doc, worker, previous = hint
    if not hmac.compare_digest(doc["token_hash"], digest):
        return None
    if seen != revision:
        # A marker can change just after an ordinary token lookup. Never bind the
        # new revision to those old credentials or to a stale activity timestamp.
        with _lock:
            _cache.pop(worker_id, None)
            _idle_beats.pop(worker_id, None)
            _activity["read"] = 0.0
        auth.forget_user(worker.owner_uid)
        return None
    if (_cache.get(worker_id, (0, None))[1] is not doc
            or (body is not None and previous != body.model_dump())
            or time.time() - (doc.get("owner_active_at") or 0) < ACTIVE_WINDOW
            or (worker.owner_is_admin and time.time() - _activity["at"] < ACTIVE_WINDOW)):
        return None
    return worker


@router.post("/v1/worker/heartbeat")
def report_heartbeat(body: Heartbeat, request: Request):
    from gymhub.board.app import fuse

    revision = _store().work_revision()
    repeat = _idle_worker(request, revision, body)
    if repeat:
        return heartbeat(body, repeat, repeat=True)
    if fuse.recheck_staging_pause():
        raise PollPaused
    worker = current_worker(request)
    _idle_beats.pop(worker.id, None)
    before = _cache.get(worker.id)
    reply = heartbeat(body, worker)
    if (before and not body.stopping and reply["heartbeat_ms"] == IDLE_HEARTBEAT_MS
            and before is _cache.get(worker.id)):
        _idle_beats[worker.id] = (revision, before[1], worker, body.model_dump())
    return reply


def heartbeat(body: Heartbeat, worker: Worker, *, repeat=False):
    store = _store()
    fields = body.model_dump(exclude={"stopping", "pool_report"})
    if isinstance(fields.get("capabilities"), dict) and not worker.owner_is_admin:
        # Browser workspaces (envtasks/remote.py) run on an admin's Modal host only; the board pings a
        # host's wake link, so only an admin's machine may give one.
        # Likewise the cloud GPU fallback (gymhub/gpufallback.py): it grades other members' runs.
        fields["capabilities"] = {k: v for k, v in fields["capabilities"].items()
                                  if k not in ("remote_sessions", "wake_url", "tool_url", "gpu_fallback", "rattle_fallback", "python_fallback", "python_scratch", "flash_gpus")}
        body.capabilities = fields["capabilities"]
    # Only an admin's machine may tell everyone which pool machines grade their jobs.
    report = poolview.clean_report(body.pool_report) if worker.owner_is_admin else None
    if report is not None:
        fields["pool_report"] = report
    at = now()
    fields.update(name=worker.name, worker_id=worker.id, owner_email=worker.owner_email)
    # Written when something changed (busy, capabilities, gyms, ...), when the machine stops, and
    # otherwise every HEARTBEAT_WRITE_SECONDS: a write per heartbeat for every machine was most of the
    # board's Firestore writes. A machine counts as online for RUNNER_ONLINE_SECONDS after the last write.
    poll_ms = IDLE_POLL_MS if repeat else poll_interval_ms(worker)
    idle = (poll_ms == IDLE_POLL_MS and not pools_enabled() and not body.busy
            and not (body.capabilities or {}).get("wake_url"))
    heartbeat_ms = IDLE_HEARTBEAT_MS if idle else HEARTBEAT_MS
    # When switching to slower beats, refresh early enough to stay online until the next beat.
    refresh = min(health.HEARTBEAT_WRITE_SECONDS, health.RUNNER_ONLINE_SECONDS - heartbeat_ms / 1000 - 60)
    last = _heartbeats.get(worker.id)
    staging = guard.Fuse.staging()
    restarted = staging and last is not None and not last[2].get("heartbeat_at")
    if body.stopping or restarted or last is None or last[1] != fields or at - last[0] >= refresh:
        previous = store.get("runners", worker.id) if last is None else last[2]
        online = health.add_online(previous, at)  # online time behind utilization on the Admin page
        written = {**fields, "heartbeat_at": 0 if body.stopping else at, "online_slots": online}
        store.set("runners", worker.id, written)
        _heartbeats[worker.id] = (at, fields, written)
    _capabilities[worker.id] = (time.time(), body.capabilities)
    # The Compute page uses the newer of heartbeat_at and last_seen. Checkpoint
    # the duplicate timestamp less often, but keep the stop time when heartbeat_at clears.
    seen = _last_seen.get(worker.id, 0)
    if staging:
        # Authentication already fetched this document. Reuse its checkpoint
        # after a cold start or a handoff between worker service instances.
        cached = _cache.get(worker.id)
        if cached:
            seen = max(seen, cached[1].get("last_seen") or 0)
    interval = STAGING_LAST_SEEN_SECONDS if staging else LAST_SEEN_EVERY_SECONDS
    if (staging and body.stopping) or at - seen > interval:
        store.set("workers", worker.id, {"last_seen": at}, merge=True)
        _last_seen[worker.id] = at
    return {"worker": worker.id, "poll_ms": poll_ms, "heartbeat_ms": heartbeat_ms,
            "can_publish": worker.owner_is_admin}


class Catalog(BaseModel):
    gym: str = Field(max_length=40)
    meta: dict
    problems: list[dict] = Field(max_length=500)


@router.post("/v1/worker/catalog")
def publish_catalog(body: Catalog, worker: Worker = Depends(current_worker)):
    _require_owner_worker(worker)
    store = _store()
    if (store.get("gyms", body.gym) or {}).get("source") == "bundle":
        # Not an error: a hosted board ships its gyms itself (gymhub/courses.py), so a worker with the same
        # gym in its image is told once, and does not retry.
        return {"ok": True, "ignored": f"{body.gym!r} is an uploaded gym; a machine's local gym cannot replace it"}
    slugs = set()
    for problem in body.problems:
        slug = str(problem.get("slug", ""))
        if not slug or "/" in slug or "__" in slug:
            raise HTTPException(400, f"bad exercise name {slug!r}")
        slugs.add(slug)
        store.set("problems", problem_id(body.gym, slug), {**problem, "gym": body.gym, "updated_at": now()})
    gymversions.prune_gym_rows(store, "problems", body.gym, slugs)
    # merge: keep settings made on the board (visibility, tags)
    store.set("gyms", body.gym, {**body.meta, "id": body.gym, "problems": len(slugs), "runner": worker.name, "updated_at": now()}, merge=True)
    return {"ok": True, "problems": len(slugs)}


class Code(BaseModel):
    gym: str
    slug: str
    current: dict


@router.post("/v1/worker/code")
def publish_code(body: Code, worker: Worker = Depends(current_worker)):
    _require_owner_worker(worker)
    store = _store()
    if (store.get("gyms", body.gym) or {}).get("source") == "bundle":
        return {"ok": True, "ignored": "an uploaded gym"}
    doc_id = problem_id(body.gym, body.slug)
    if store.get("problems", doc_id) is not None:
        store.set("problems", doc_id, {"current": body.current, "updated_at": now()}, merge=True)
    return {"ok": True}


class Progress(BaseModel):
    gym: str
    data: dict


@router.post("/v1/worker/progress")
def publish_progress(body: Progress, worker: Worker = Depends(current_worker)):
    _require_owner_worker(worker)
    store = _store()
    if (store.get("gyms", body.gym) or {}).get("source") == "bundle":
        return {"ok": True, "ignored": "an uploaded gym"}
    store.set("progress", body.gym, {"gym": body.gym, "data": body.data, "updated_at": now()})
    return {"ok": True}


class LeaseRequest(BaseModel):
    gyms: list[str] = Field(max_length=50)


def _next_poll(worker_id: str, poll_ms: int, leased: bool) -> int:
    stamp = time.monotonic()
    with _lock:
        if leased or poll_ms != ACTIVE_POLL_MS:
            _empty_polls.pop(worker_id, None)
            return poll_ms
        previous, index = _empty_polls.get(worker_id, (stamp, 0))
        if stamp - previous > IDLE_POLL_MS / 1000:
            index = 0
        _empty_polls[worker_id] = (stamp, min(index + 1, len(_EMPTY_DELAYS) - 1))
        return _EMPTY_DELAYS[index]


def _lease_worker(request: Request) -> Worker | None:
    """Skip the owner lookup only to return no work. No cached hint can grant a lease."""
    from gymhub.board.app import fuse

    revision = _store().work_revision()
    idle = _idle_worker(request, revision)
    if idle and _empty_queues.get(idle.id) == revision:
        return None
    worker_id, doc = _verified_token(request)
    if _empty_queues.get(worker_id) not in (None, revision):
        _empty_queues.pop(worker_id, None)
        _idle_checked.pop(worker_id, None)
    stamp = time.time()
    caps = _capabilities.get(worker_id)
    last, board_jobs = _idle_checked.get(worker_id, (0, False))
    if (not fuse.resting and not pools_enabled()
            and stamp - last < IDLE_LEASE_CHECK_SECONDS
            and stamp - (doc.get("owner_active_at") or 0) >= ACTIVE_WINDOW
            and caps and stamp - caps[0] < WORKER_DOC_SECONDS + IDLE_POLL_MS / 1000
            and not (caps[1] or {}).get("wake_url") and (not board_jobs or not _board_active())):
        return None
    return _authorized_worker(request, worker_id, doc)


@router.post("/v1/worker/lease")
def lease(body: LeaseRequest, worker: Worker | None = Depends(_lease_worker)):
    from gymhub.board.app import fuse

    if worker is None:
        return {"job": None, "poll_ms": IDLE_POLL_MS}
    store = _store()
    poll_ms = poll_interval_ms(worker)
    # An on-demand host (one with a wake link) must not wait for the idle scan.
    woken = worker.owner_is_admin and bool((_worker_capabilities(store, worker.id) or {}).get("wake_url"))
    idle = poll_ms == IDLE_POLL_MS and not pools_enabled() and not woken
    revision = store.work_revision()
    _empty_queues.pop(worker.id, None)
    if idle:
        # Workers only and nobody this machine works for is using the board: its owner's jobs come
        # from the owner's own page views and submissions, which mark it active first. So the queue
        # is not read, except every IDLE_LEASE_CHECK_SECONDS in case a job slipped past that.
        if time.time() - _idle_checked.get(worker.id, (0, False))[0] < IDLE_LEASE_CHECK_SECONDS:
            return {"job": None, "poll_ms": poll_ms}
    if fuse.recheck_staging_pause():
        raise PollPaused
    if idle:
        _idle_checked[worker.id] = (time.time(), worker.owner_is_admin)
    if time.time() - _sweep["at"] > SWEEP_EVERY_SECONDS:
        _sweep["at"] = time.time()
        jobqueue.sweep(store)
    capabilities = _worker_capabilities(store, worker.id)
    marker = None
    if woken and guard.Fuse.staging():
        # Every enqueue and requeue atomically replaces this marker. Notifications can
        # only suppress empty polls. Even a stalled watch cannot extend the rescan deadline.
        miss = _staging_misses.get(worker.id)
        marker = _work_marker(store)
        if (marker and miss and time.monotonic() < miss[0]
                and miss[1:] == (marker, body.gyms, capabilities)):
            return {"job": None, "poll_ms": _next_poll(worker.id, poll_ms, False)}
    job = jobqueue.lease(store, body.gyms, worker.id, capabilities=capabilities, skip=_lease_rules(store, worker, capabilities),
                         name=worker.name, scopes=_lease_scopes(worker, capabilities))
    if marker:
        if job is None:
            # Existing jobs can become eligible without a write, e.g. their owner's machine goes offline.
            _staging_misses[worker.id] = (time.monotonic() + STAGING_RESCAN_SECONDS, marker, body.gyms, capabilities)
        else:
            _staging_misses.pop(worker.id, None)
    # Only skip recovery sweeps on a genuinely empty board. Running jobs still
    # need expiry checks, even if they belong to a different machine.
    if (idle and job is None
            and not store.count_where("jobs", "status", "running")
            and not store.count_where("jobs", "status", "queued")):
        _empty_queues[worker.id] = revision
    return {"job": job, "poll_ms": _next_poll(worker.id, poll_ms, job is not None)}


FULL_SCAN_SECONDS = 600  # a scoped worker still reads the whole queue this often (jobs with no submitter)
_full_scan: dict[str, float] = {}


def _lease_scopes(worker: Worker, capabilities: dict | None) -> list[dict] | None:
    """Which queued jobs a lease needs to read (jobqueue.lease `scopes`), or None for the whole queue.

    Every queued document a lease reads is a billed Firestore read, and machines poll every few
    seconds while their owner works, so reading the whole queue made each poll cost as many reads as
    there were queued jobs anywhere on the board (jobs nobody's machine can take included). With
    workers only, `_lease_rules` lets a machine take its owner's jobs, and an admin's task host also
    anyone's environment jobs (`env`: verifications and browser workspaces); so only those are read.
    The cloud GPU fallback takes anyone's GPU runs, and with pools on machines may be shared: both
    normally read the whole queue, as does every admin machine once every FULL_SCAN_SECONDS (a job with no
    submitter, from before sign-in, is an admin machine's)."""
    if worker.owner_is_admin and guard.Fuse.staging() and gpufallback.is_fallback_host(capabilities):
        # A Modal host cannot validate ordinary course uploads. Leave that backlog
        # out of its queries. Session jobs have env=True, older verifications may not.
        scopes = [{"action": action} for action in sorted(gpufallback.ACTIONS)]
        scopes.extend([{"env": True}, {"action": "verify_env"}])
        if (capabilities or {}).get("rattle_modal"):
            scopes.append({"action": "validate", "gym": "rattle"})
        return scopes
    if pools_enabled() or gpufallback.is_fallback_host(capabilities):
        return None
    stamp = time.time()
    if worker.owner_is_admin and stamp - _full_scan.get(worker.id, 0) > FULL_SCAN_SECONDS:
        _full_scan[worker.id] = stamp
        return None
    scopes = [{"uid": worker.owner_uid}]
    if worker.owner_is_admin and ((capabilities or {}).get("task_host") or (capabilities or {}).get("remote_sessions")):
        scopes.append({"env": True})
    return scopes


def _worker_capabilities(store, worker_id: str) -> dict | None:
    """From the worker's latest heartbeat on this instance; read from Firestore only when unknown or stale."""
    cached = _capabilities.get(worker_id)
    if cached and time.time() - cached[0] < 120:
        return cached[1]
    capabilities = (store.get("runners", worker_id) or {}).get("capabilities")
    _capabilities[worker_id] = (time.time(), capabilities)
    return capabilities


def may_run_for(worker: Worker, uid: str | None) -> bool:
    """Whose jobs this machine may take: its owner's, and those of the people its owner shared it with
    (everyone, or by email). Private by default, an admin's machine too: a pool bridge sends only its
    owner's jobs to the owner's pool machines until the owner shares it ("Share the pool" on the
    Compute page, POST /api/my/workers/{id}/sharing)."""
    if not uid:  # a job from before sign-in (no submitter): the board owner's, as before
        return worker.owner_is_admin
    if uid == worker.owner_uid:
        return True
    # Workers only (no GYMHUB_POOLS): a machine grades its owner's runs and nobody else's, shared or not.
    return pools_enabled() and (worker.shared_everyone or uid in worker.shared_uids)


def isolates(capabilities: dict | None, job: dict) -> bool:
    """Does this machine grade the job somewhere that isolates it from the machine and its owner? Only
    the compute pool does. A runner's own claim of a sandbox (`sandbox` in its capabilities, sent by
    runners from before the host-mount sandbox was removed, #132) is trusted only when the board says
    so (GYMHUB_TRUST_RUNNER_SANDBOX=1): the board cannot check it, and a runner can say anything."""
    if pools_enabled() and routing.on_pool(capabilities, job):
        return True
    trust = os.environ.get("GYMHUB_TRUST_RUNNER_SANDBOX", "").strip().lower() in ("1", "true", "yes")
    return trust and bool((routing.for_job(capabilities, job) or {}).get("sandbox"))


def is_shared(worker: Worker) -> bool:
    return worker.shared_everyone or bool(worker.shared_uids)


def _lease_rules(store, worker: Worker, capabilities: dict | None, head_start: bool = True,
                 *, listing: tuple[str, dict] | None = None):
    """skip(job): the rules of who may run what on this worker. `head_start`: also leave a fresh job
    to its submitter's own machine (off when only asking whether the worker could take it)."""
    prefer_own = _prefer_own_machine(store, worker) if is_shared(worker) and head_start else None
    leave_to_faster = _leave_to_faster_machine(store, worker, capabilities) if head_start else None
    # Home already has this course for its availability hint. Actual leases always
    # start with an empty cache and read current permissions from the store.
    gym_docs: dict[str, dict | None] = {}
    if listing is not None and not head_start:
        gym_docs[listing[0]] = listing[1]
    fallback = worker.owner_is_admin and gpufallback.is_fallback_host(capabilities)
    own_cache: dict = {}

    def may_hold_gym(job: dict) -> bool:
        """An uploaded gym's bundle (graders, hidden tests) reaches this machine only if the gym is
        public or the machine's owner has a role on it (#117). Local gyms run from files the machine
        already has. A pool bridge passes a gym on only to its own pool machines unless the leased
        job says `gym_public` (gymhub/jobqueue.py sets it; gymhub/runner/pooled.py)."""
        if worker.owner_is_admin or not job.get("bundle"):
            return True
        gym = job.get("gym", "")
        if gym not in gym_docs:
            gym_docs[gym] = store.get("gyms", gym)
        doc = gym_docs[gym]
        if doc is None:
            return False
        return gymaccess.visibility(doc) == "public" or gymaccess.role(worker.owner_uid, False, doc) is not None

    def skip(job: dict) -> bool:
        uid = job.get("uid")
        # Verifying an environment task (gymhub/envtasks/service.py) runs the snapshot in a hardened
        # sibling container on a task host (no network, no capabilities, no socket): an admin's host
        # takes anyone's (trusted results), a member's own host only its owner's (self-reported).
        if job.get("action") == "verify_env":
            return not (worker.owner_is_admin or (uid and uid == worker.owner_uid))
        # A browser workspace (gymhub/envtasks/remote.py) runs anyone's session: only on an admin's host
        # that says it runs them (the Modal task host).
        if str(job.get("action", "")).startswith("session_"):
            return not (worker.owner_is_admin and (capabilities or {}).get("remote_sessions"))
        # The verdict that publishes a gym comes from the machine that validates it, so only an
        # admin's machine does: never a member's own, or one shared with them. Validating runs the
        # uploader's reference code, so another uploader's version waits for an admin machine shared
        # with them (may_run_for).
        if job.get("action") == "validate" and not worker.owner_is_admin:
            return True
        # The cloud GPU fallback (an admin's Modal host): eligible GPU and Python runs, each in its own
        # fresh sandbox (that is the isolation), only while the submitter has no worker of their own
        # online for it and is within today's allowance (gymhub/gpufallback.py). Nothing else.
        if fallback:
            # A board-seeded course can be validated before it is public. Do
            # not extend the member fallback to user-uploaded validation jobs.
            if (job.get("action") == "validate" and (capabilities or {}).get("rattle_modal")
                    and job.get("isolated") and routing.modal_rattle_job(job) and job.get("version_doc") and uid):
                version = store.get("gym_versions", job["version_doc"]) or {}
                return not (gpufallback.enabled() and version.get("source") == "repo"
                            and version.get("gym") == "rattle" and version.get("uid") == uid
                            and version.get("sha") == job["bundle"].get("sha")
                            and not gpufallback.over_limit(store, uid))
            return not gpufallback.takes(store, job, worker.id, own_cache, host=capabilities)
        if gpufallback.scratchpad(job):
            return True
        # Workers only: a pool bridge or dispatcher gets nothing, so every run is graded by a worker.
        if not pools_enabled() and is_bridge(capabilities):
            return True
        if not may_run_for(worker, uid):
            return True
        if not may_hold_gym(job):
            return True
        # Someone else's code runs only where it is isolated: on the compute pool, whose containers have
        # no network, a read-only root and no capabilities (pool/agent.py). A worker runs only its owner's
        # code, whatever it reports: a "sandbox" a runner claims for itself (runners from before #132)
        # counts only with GYMHUB_TRUST_RUNNER_SANDBOX=1.
        if job.get("isolated") and uid != worker.owner_uid and not isolates(capabilities, job):
            return True
        if leave_to_faster and leave_to_faster(job):
            return True
        return bool(prefer_own and prefer_own(job))

    return skip


OWN_MACHINE_HEAD_START = 15  # seconds a member's own online machine gets before shared machines take their job


def _prefer_own_machine(store, worker: "Worker"):
    """For shared machines: leave a fresh job to its submitter's own machine if that one is online and able."""
    own_cache: dict[str, list[dict]] = {}

    def own_machines(uid: str) -> list[dict]:
        if uid not in own_cache:
            machines = []
            for worker_id, doc in store.where("workers", "owner_uid", uid):
                runner = store.get("runners", worker_id) or {}
                if not doc.get("revoked") and worker_id != worker.id and time.time() - runner.get("heartbeat_at", 0) < health.RUNNER_ONLINE_SECONDS:
                    machines.append(runner)
            own_cache[uid] = machines
        return own_cache[uid]

    def skip(job: dict) -> bool:
        if not job.get("uid") or time.time() - job.get("created_at", 0) > OWN_MACHINE_HEAD_START:
            return False
        if job.get("target"):  # the learner chose where it runs ("Run on")
            return False
        if job.get("action") == "validate":  # an own machine may not validate (see _lease_rules): no head start
            return False
        return any(
            routing.serves(runner, job.get("gym", ""), bool(job.get("bundle")))
            and routing.unmet(routing.for_job(runner.get("capabilities"), job), job.get("requires")) is None
            for runner in own_machines(job["uid"])
        )

    return skip


# Checking an uploaded course compiles and runs all of it, and a machine does one job at a time: on a
# small one (a Jetson) that takes many minutes, while its owner's runs wait. So a much bigger machine
# that is online gets the check first. Shorter than ACTIVE_WINDOW, so the small machine is still polling
# fast when its turn comes.
FASTER_MACHINE_HEAD_START = 5 * 60
FASTER_MACHINE_CPUS = 1.5  # "much bigger": at least this many times the CPUs
ONLINE_RUNNERS_SECONDS = 30  # a waiting check is looked at on every poll: do not read the runners each time
_online_runners: dict = {"at": 0.0, "store": None, "rows": []}


def _recent_runners(store) -> list[tuple[str, dict]]:
    if _online_runners["store"] is not store or time.time() - _online_runners["at"] > ONLINE_RUNNERS_SECONDS:
        _online_runners.update(at=time.time(), store=store, rows=list(store.recent("runners", "heartbeat_at", 50)))
    return _online_runners["rows"]


def _leave_to_faster_machine(store, worker: "Worker", capabilities: dict | None):
    """For course checks: leave a fresh one to a much bigger online machine that may take it and can."""
    from gymhub.board import runtargets

    cpus = (capabilities or {}).get("cpus")

    def skip(job: dict) -> bool:
        if job.get("action") != "validate" or job.get("target") or not isinstance(cpus, int):
            return False
        if time.time() - job.get("created_at", 0) > FASTER_MACHINE_HEAD_START:
            return False
        for runner_id, runner in _recent_runners(store):
            theirs = (runner.get("capabilities") or {}).get("cpus")
            if (runner_id != worker.id and isinstance(theirs, int) and theirs >= cpus * FASTER_MACHINE_CPUS
                    and runtargets.online(runner) and not legacy_runner(runner)
                    and not gpufallback.is_fallback_host(runner.get("capabilities"))
                    and runtargets.able(runner_id, runner, job) and runtargets.allowed(store, runner_id, runner, job)):
                return True
        return False

    return skip


class JobUpdate(BaseModel):
    output: str | None = Field(default=None, max_length=400_000)
    lease_id: str | None = Field(default=None, max_length=80)  # which lease of the job this worker holds
    host: str | None = Field(default=None, max_length=80)  # a pool bridge: the pool machine running it


@router.post("/v1/worker/jobs/{job_id}/update")
def update(job_id: str, body: JobUpdate, worker: Worker = Depends(current_worker)):
    return {"stop": jobqueue.update(_store(), job_id, worker.id, body.output, body.lease_id, host=body.host)}


class JobComplete(BaseModel):
    final: dict
    user_progress: dict | None = None
    lease_id: str | None = Field(default=None, max_length=80)


@router.post("/v1/worker/jobs/{job_id}/bundle")
def job_bundle(job_id: str, worker: Worker = Depends(current_worker)):
    """An uploaded gym's bundle, only to the worker currently running a job that needs it."""
    from gymhub.blobs import BlobMissing, open_blobs
    from gymhub.gymversions import bundle_for_job

    job = _store().get("jobs", job_id)
    if not job or routing.benchmark_job(job) or job.get("runner") != worker.id or job.get("status") != "running":
        raise HTTPException(409, "This worker does not hold that job")
    bundle = bundle_for_job(job)
    if bundle is None:
        raise HTTPException(404, "That job has no bundle")
    try:
        data = open_blobs().get(bundle["key"])
    except BlobMissing:
        raise HTTPException(404, "The bundle is missing from storage") from None
    return Response(content=data, media_type="application/gzip")


@router.post("/v1/worker/jobs/{job_id}/snapshot")
def job_snapshot(job_id: str, which: str = "", worker: Worker = Depends(current_worker)):
    """An environment task's submitted snapshot, only to the task host verifying it. For a member's
    session_sync (bring main into a running workspace): `which=base` is main at the workspace's
    revision, `which=main` main at the revision the job names."""
    from gymhub.blobs import BlobMissing, open_blobs

    job = _store().get("jobs", job_id)
    member_start = job and job.get("action") == "session_start" and job.get("member_id")  # a team member's start: main
    member_sync = job and job.get("action") == "session_sync" and job.get("member_id")
    if not job or routing.benchmark_job(job) or job.get("runner") != worker.id or job.get("status") != "running" or not (
            job.get("action") == "verify_env" or member_start or member_sync):
        raise HTTPException(409, "This worker does not hold that verification")
    try:
        if member_sync:
            from gymhub.envtasks import teamwork

            if which not in ("base", "main"):
                raise HTTPException(400, "which must be base or main")
            session = _store().get("sessions", str(job.get("session_id") or "")) or {}
            rev = int(job.get("from_rev" if which == "base" else "to_rev") or 0)
            if not 0 <= rev <= int(((session.get("team") or {}).get("main") or {}).get("rev") or 0):
                raise HTTPException(404, "No such main revision")
            data = teamwork.rev_snapshot(_store(), open_blobs(), session, rev)
        else:
            data = open_blobs().get(str(job.get("snapshot_key") or ""))
    except (BlobMissing, ValueError):
        raise HTTPException(404, "The snapshot is missing from storage") from None
    return Response(content=data, media_type="application/x-tar")


@router.post("/v1/worker/jobs/{job_id}/workspace")
async def job_workspace(job_id: str, request: Request, worker: Worker = Depends(current_worker)):
    """A browser workspace's files (a tar of its workdir), from the task host saving it for Submit
    (gymhub/envtasks/remote.py): stored and queued for verification like an uploaded snapshot."""
    from gymhub.blobs import open_blobs
    from gymhub.envtasks import service

    store = _store()
    job = store.get("jobs", job_id)
    if not job or routing.benchmark_job(job) or job.get("runner") != worker.id or job.get("status") != "running" or job.get("action") != "session_snapshot":
        raise HTTPException(409, "This worker does not hold that save")
    if int(request.headers.get("content-length") or 0) > service.MAX_SNAPSHOT_UPLOAD:
        raise HTTPException(413, f"The workspace is over {service.MAX_SNAPSHOT_UPLOAD // (1024 * 1024)} MiB")
    data = await request.body()
    session = store.get("sessions", str(job.get("session_id") or ""))
    if not session:
        raise HTTPException(404, "No such session")
    if job.get("member_id"):  # a team member's workspace: into the merge queue (RFC 002), not a submission
        from gymhub.envtasks import teamwork

        try:
            merge = teamwork.saved(store, open_blobs(), {**job, "id": job_id}, data)
        except teamwork.TeamError as exc:
            raise HTTPException(exc.status, str(exc)) from None
        return {"merge_id": merge["merge_id"]}
    try:
        submission = service.submit(store, open_blobs(), session, data, str(job.get("idempotency_key") or job_id),
                                    submitted_by=job.get("submitted_by"), agent_cost_usd=job.get("agent_cost_usd"),
                                    submitted_at=session.get("submit_requested_at") or None)
    except service.SessionError as exc:
        raise HTTPException(exc.status, str(exc)) from None
    record_activity()  # wake the task hosts: a verification is waiting
    from gymhub.envtasks import remote

    remote.wake_hosts(store)
    return {"submission_id": submission["submission_id"]}


class SessionEnded(BaseModel):
    reason: Literal["idle", "timeout", "exited"] = "exited"
    usage: dict | None = None  # the sandbox's run, for the daily Modal estimate (envtasks/spend.py)
    member_id: str = Field(default="", max_length=80)  # a team member's own workspace (RFC 002)


@router.post("/v1/worker/sessions/{session_id}/ended")
def session_ended(session_id: str, body: SessionEnded, worker: Worker = Depends(current_worker)):
    """The task host saw a browser workspace's sandbox end by itself: the session expires."""
    from gymhub.envtasks import remote

    session = remote.ended(_store(), session_id, worker.id, body.reason, body.member_id,
                           sandbox_id=(body.usage or {}).get("sandbox_id", ""))
    if body.usage and session is not None and worker.owner_is_admin:
        from gymhub.envtasks import spend

        spaces = (session.get("team") or {}).get("workspaces") or {}
        workspace = spaces.get(body.member_id, {}) if body.member_id else session
        spend.charge_attempt(_store(), session_id, body.usage, session["gym"], session["slug"],
                             sandbox_id=workspace.get("sandbox_id", ""))
    return {"state": (session or {}).get("state")}


@router.post("/v1/worker/jobs/{job_id}/complete")
def complete(job_id: str, body: JobComplete, worker: Worker = Depends(current_worker)):
    if not worker.owner_is_admin and isinstance(body.final, dict):
        body.final.pop("usage", None)  # only an admin's (Modal) host spends the board's money
    if not jobqueue.complete(_store(), job_id, worker.id, body.final, body.user_progress, lease_id=body.lease_id):
        return Response(status_code=409)
    return {"ok": True}


# ---- registering a machine: one-time code -> bundle + token -----------------------------------
#
# registrations/{code}   uid, email, name, expires_at, used


REGISTRATION_SECONDS = 10 * 60
INSTALL_SCRIPT = Path(__file__).parent / "install.sh"
_bundle_cache: dict[str, bytes] = {}


def _bundle_bytes() -> bytes:
    """The bundle baked into the image at deploy time, or built from this checkout in development."""
    if "data" not in _bundle_cache:
        baked = Path(os.environ.get("GYMHUB_BUNDLE", "/app/worker-bundle.tar.gz"))
        _bundle_cache["data"] = baked.read_bytes() if baked.is_file() else bundle.build()
    return _bundle_cache["data"]


def _new_code() -> str:
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # no 0/O, 1/I
    raw = "".join(secrets.choice(alphabet) for _ in range(8))
    return f"{raw[:4]}-{raw[4:]}"


class Registration(BaseModel):
    name: str = Field(min_length=1, max_length=40, pattern=r"^[A-Za-z0-9._-]+$")


@router.post("/api/my/workers/registration")
def start_registration(body: Registration, user: User = Depends(current_user)):
    # The machine bundle is the runner's code; adding a machine is running code, so the same rule applies.
    if not auth.can_run(user):
        raise HTTPException(403, "Running code is not enabled for members on this board yet, so you cannot add a machine.")
    code = _new_code()
    _store().set(
        "registrations", code,
        {"uid": user.uid, "email": user.email, "name": body.name.strip(), "expires_at": now() + REGISTRATION_SECONDS,
         "used": False, "created_at": now(), "expire_at": expires_in(86400)},  # expire_at: deleted by Firestore's TTL
    )
    # Behind IAP machines use a second, worker-only service (deploy/gcp.sh): the install command points there.
    return {"code": code, "expires_in": REGISTRATION_SECONDS, "install_url": os.environ.get("GYMHUB_WORKER_URL", "")}


@router.get("/api/my/workers")
def my_workers(user: User = Depends(current_user)):
    store = _store()
    mine = []
    pools = pools_enabled()
    for worker_id, doc in store.where("workers", "owner_uid", user.uid):
        if doc.get("revoked"):
            continue
        runner = store.get("runners", worker_id) or {}
        caps = runner.get("capabilities") or {}
        # With workers only, a pool bridge token gets no jobs: not one of this user's workers (an admin
        # revokes it under "All workers").
        if not pools and (doc.get("kind") == "bridge" or is_bridge(caps)):
            continue
        for_others = []
        if pools:  # a machine shared with others: what it ran for them (one query per machine, so only then)
            recent = sorted(store.where("jobs", "runner", worker_id), key=lambda item: item[1].get("created_at", 0), reverse=True)[:8]
            for_others = [
                {"when": job.get("created_at"), "who": job.get("created_by"), "exercise": f"{job.get('gym')}/{job.get('slug')}",
                 "action": job.get("action"), "status": job.get("status"), "ok": job.get("ok"), "host": job.get("host")}
                for _id, job in recent if job.get("uid") != user.uid
            ]
        mine.append({"id": worker_id, "name": doc.get("name"), "kind": doc.get("kind") or "worker", "created_at": doc.get("created_at"),
                     **_machine(doc, runner),
                     "sandbox": bool(caps.get("sandbox")), "pool": bool(caps.get("pool")),
                     "shared_emails": doc.get("shared_emails") or [],
                     "dispatcher": bool(caps.get("dispatch_only") or (caps.get("pool") or {}).get("dispatch_only")),
                     "shared_everyone": bool(doc.get("shared_everyone")), "jobs_for_others": for_others})
    mine.sort(key=lambda item: item.get("created_at") or 0)
    return {"workers": mine, "runs": "only your jobs", "can_add": can_add_machines(), "can_run": auth.can_run(user),
            "cloud_gpu": gpufallback.status(store, user.uid)}


def can_add_machines() -> bool:
    """Behind IAP a machine reaches the board only through the worker-only service (GYMHUB_WORKER_URL)."""
    return auth.mode() != "iap" or bool(os.environ.get("GYMHUB_WORKER_URL"))


class Sharing(BaseModel):
    emails: list[str] = Field(default_factory=list, max_length=200)
    everyone: bool = False


@router.post("/api/my/workers/{worker_id}/sharing")
def share_my_worker(worker_id: str, body: Sharing, user: User = Depends(current_user)):
    if not pools_enabled():
        raise HTTPException(409, "This board grades with workers only: a worker grades only its owner's runs.")
    store = _store()
    doc = store.get("workers", worker_id)
    if doc is None or doc.get("revoked") or doc.get("owner_uid") != user.uid:
        raise HTTPException(404, "No such machine")
    emails = sorted({email.strip().lower() for email in body.emails if email.strip()})
    uids, unknown = [], []
    for email in emails:
        found = [uid for uid, item in store.where("users", "email", email) if item.get("status") == "active"]
        (uids.extend(found) if found else unknown.append(email))
    if unknown:
        raise HTTPException(400, f"Not on this board yet: {', '.join(unknown)}. They need to sign in once first.")
    store.set("workers", worker_id, {"shared_uids": uids, "shared_emails": emails, "shared_everyone": body.everyone}, merge=True)
    with _lock:
        _cache.pop(worker_id, None)
    return {"ok": True}


@router.delete("/api/my/workers/{worker_id}")
def remove_my_worker(worker_id: str, user: User = Depends(current_user)):
    store = _store()
    doc = store.get("workers", worker_id)
    if doc is None or (doc.get("owner_uid") != user.uid and not user.is_admin):
        raise HTTPException(404, "No such machine")
    return _revoke(worker_id)


def _revoke(worker_id: str) -> dict:
    store = _store()
    store.set("workers", worker_id, {"revoked": True, "token_hash": ""}, merge=True)
    # Its runners doc goes too: a removed machine is listed nowhere (setting heartbeat_at here left a blank
    # row behind for a worker that had never connected).
    store.delete("runners", worker_id)
    _heartbeats.pop(worker_id, None)
    _staging_misses.pop(worker_id, None)
    with _lock:
        _cache.pop(worker_id, None)
    # The machine can no longer report, so its running jobs end here: a cancelled one is closed,
    # anything else goes back to the queue for another machine (the old lease id stops counting).
    for job_id, job in store.where("jobs", "runner", worker_id):
        if job.get("status") != "running":
            continue
        note = "\n(The machine running this job was removed from the board.)\n"
        if job.get("cancel"):
            update = {"status": "cancelled", "ok": False, "finished_at": now(), "lease_expires_at": None}
        elif job.get("tries", 1) >= jobqueue.MAX_TRIES:  # as sweep does: a job never bounces between machines forever
            jobqueue._end_without_result(store, job_id, job, job.get("lease_expires_at"), "error",
                                         note.rstrip("\n") + f" It had run {jobqueue.MAX_TRIES} times; it was stopped.\n")
            continue
        else:
            update = {"status": "queued", "runner": None, "host": None, "via": None, "lease_id": None, "lease_expires_at": None}
        if not store.claim("jobs", job_id, {"status": "running", "runner": worker_id},
                           {**update, "output": (job.get("output") or "") + note}):
            continue
        if update["status"] == "cancelled":
            health.log_finished(job_id, job, update)
        else:
            health.log_requeued(job_id, job, "machine removed")
    return {"ok": True}


def _valid_registration(code: str) -> dict:
    doc = _store().get("registrations", code)
    if not doc or doc.get("used") or doc.get("expires_at", 0) < now():
        raise HTTPException(403, "This registration code is not valid. Create a new one on the board's Compute page.")
    return doc


@router.get("/install.sh", response_class=PlainTextResponse)
def install_script(request: Request):
    board = os.environ.get("GYMHUB_PUBLIC_URL") or str(request.base_url).rstrip("/")
    if request.headers.get("x-forwarded-proto") == "https":
        board = board.replace("http://", "https://", 1)
    return PlainTextResponse(INSTALL_SCRIPT.read_text().replace("__BOARD__", board), media_type="text/x-shellscript")


@router.get("/v1/register/bundle.tar.gz")
def download_bundle(code: str):
    _valid_registration(code)
    return Response(_bundle_bytes(), media_type="application/gzip", headers={"Content-Disposition": "attachment; filename=gymhub-worker.tar.gz"})


class Register(BaseModel):
    code: str = Field(max_length=20)
    host: str = Field(default="", max_length=120)


@router.post("/v1/register")
def register(body: Register):
    store = _store()
    doc = _valid_registration(body.code)
    if not store.claim("registrations", body.code, {"used": False}, {"used": True, "used_at": now()}):
        raise HTTPException(403, "This registration code was just used.")
    worker_id = secrets.token_hex(6)
    secret = secrets.token_urlsafe(32)
    store.set(
        "workers", worker_id,
        {"name": doc["name"], "owner_uid": doc["uid"], "owner_email": doc["email"], "token_hash": _hash(secret),
         "created_at": now(), "last_seen": None, "revoked": False, "host": body.host},
    )
    _own_workers.pop((id(store), doc["uid"]), None)  # their next page view marks this one active too
    _user_activity_written.pop((id(store), doc["uid"]), None)
    return {"worker_id": worker_id, "token": f"gw_{worker_id}_{secret}", "name": doc["name"]}
