"""Pilot hosted-run authority and nano-dollar ledger, shared across board instances.

One bounded document per attempt contains runs, dispatch outbox, and reservations: admission,
stop, and spending cannot race inside an attempt. Never store prompts, responses or raw tokens.
Global worker slots are conservative leases, retained until the worker's hard deadline even if
dispatch is lost. A crashed dispatcher never reissues a claim or starts a replacement worker.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import math
import os
import re
import secrets
import threading
import time
from decimal import Decimal, ROUND_CEILING
from fractions import Fraction
from urllib.parse import urlsplit

from gymhub.envtasks import hosted, spend
from gymhub.store import now

COLLECTION = "hosted_attempts"
ACTIVE = {"queued", "starting", "running"}
MAX_RUNS = 32
MAX_REQUESTS = 512
LEASE_SECONDS = 120
NANO = spend.NANO
OPENCODE_VERSION = "2.5.1"
# Modal list prices in USD per second, 11 Dec 2026 (https://modal.com/pricing).
# Keep old schedules immutable. The sandbox and the supervising Function use different rates.
COMPUTE_VERSION = "modal-2026-12"
COMPUTE_RATES = {
    "modal-2026-12": (
        Fraction("0.00003942") + 2 * Fraction("0.00000667"),  # 1 core and 2 GiB
        Fraction("0.0000131") / 8 + Fraction("0.00000222") / 4,  # 1/8 core and 256 MiB
    ),
}
CONTEXT_TOKENS = 1_048_576  # full model context, NOT an estimated prompt token count
OUTPUT_TOKENS = 8192
Error = hosted.PlanError


def digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def canonical(value) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def nano(value) -> int:
    return int((Decimal(str(value)) * NANO).to_integral_value(rounding=ROUND_CEILING))


def settings() -> dict:
    """Fail closed. Operators supply pins/endpoints; participants cannot change them."""
    if os.environ.get("GYMHUB_HOSTED_AGENTS") != "pilot":
        raise Error(503, "Hosted execution is disabled")
    board = os.environ.get("GYMHUB_HOSTED_BOARD_URL", "").rstrip("/")
    try:
        parsed = urlsplit(board)
        port = parsed.port
    except ValueError:
        raise Error(503, "Invalid hosted board URL") from None
    image = os.environ.get("GYMHUB_OPENCODE_IMAGE", "")
    dispatch = os.environ.get("GYMHUB_HOSTED_DISPATCH_KEY", "")
    try:
        endpoints = json.loads(os.environ.get("GYMHUB_HOSTED_MODEL_ENDPOINTS", "{}"))
    except ValueError:
        endpoints = {}
    ids = {m.id for m in hosted.MODELS}
    if (parsed.scheme != "https" or not parsed.hostname or parsed.path or parsed.query or parsed.fragment
            or parsed.username or parsed.password or port not in (None, 443)
            or not re.fullmatch(r"(?:[a-zA-Z0-9./_-]+@sha256:[0-9a-f]{64}|im-[a-zA-Z0-9]{22})", image)
            or (not remote_gateway() and (len(dispatch) < 32 or not os.environ.get("GYMHUB_MODAL_PROXY_TOKEN")))
            or not isinstance(endpoints, dict) or set(endpoints) != ids
            or any(not isinstance(v, str) or not re.fullmatch(r"[a-z0-9-]+\.us-west\.modal\.direct", v)
                   for v in endpoints.values())
            or os.environ.get("GYMHUB_HOSTED_VALIDATED") != "opencode-" + OPENCODE_VERSION):
        raise Error(503, "Hosted execution needs a validated image, model endpoints, and gateway configuration")
    return {"board_url": board, "image": image, "harness_version": OPENCODE_VERSION,
            "endpoints": endpoints}


def remote_gateway() -> bool:
    """An IAP frontend queues runs. Only its separate worker service has provider secrets."""
    return (os.environ.get("GYMHUB_SURFACE") != "workers" and os.environ.get("GYMHUB_AUTH") == "iap"
            and bool(os.environ.get("GYMHUB_WORKER_URL"))
            and os.environ.get("GYMHUB_WORKER_URL") == os.environ.get("GYMHUB_HOSTED_BOARD_URL"))


def eligible(store, session_id: str, run: dict) -> tuple[dict, dict]:
    """Fresh account, roster, role, and deadline checks, also during running requests."""
    from gymhub.board import auth
    from gymhub import envtasks

    if os.environ.get("GYMHUB_HOSTED_AGENTS") != "pilot":
        raise Error(403, "Hosted execution was disabled")
    uid = run["sponsor"]
    if uid not in os.environ.get("GYMHUB_HOSTED_SPONSORS", "").split(","):
        raise Error(403, "Hosted execution is not enabled for this sponsor")
    account = store.get("users", uid) or {}
    if account.get("status") != "active":
        raise Error(403, "The sponsor's account is not active")
    user = auth._user_from(uid, account)
    if not auth.can_run(user) or not envtasks.allowed(user, account):
        raise Error(403, "The sponsor no longer has permission to run agents")
    session = store.get("sessions", session_id) or {}
    if session.get("deadline") and session["deadline"] <= now():
        raise Error(409, "The attempt deadline has passed")
    entrant = store.get("entrants", session.get("entrant_id", "")) or {}
    hosted.preview(session, entrant, uid, {"agents": [{"seat": run["seat"], "model": run["model"]}]},
                   is_admin=user.is_admin)
    if run.get("review_by"):
        hosted.require_team_lead(session, uid, [run["seat"]])
    return session, user


def check_team_capacity(plan: dict, doc: dict) -> None:
    """Check both requests together at preview and again inside launch's ledger transaction."""
    if not plan["agents"][0].get("review_by"):
        return
    busy = {r["seat"] for r in doc.get("runs", {}).values() if r["state"] in ACTIVE}
    slots = doc.get("max_parallel", plan["limits"]["max_parallel"])
    if busy.intersection(a["seat"] for a in plan["agents"]) or len(busy) + 2 > slots:
        raise Error(409, "Team lead needs two available seats and two free slots")
    cap = doc.get("budget_nano", nano(plan["limits"]["inference_budget_usd"]))
    available = cap - doc.get("spent_nano", 0) - doc.get("reserved_nano", 0)
    needed = sum(nano(hosted.estimate_usd(a["model"]["id"], input_tokens=CONTEXT_TOKENS, output_tokens=OUTPUT_TOKENS))
                 for a in plan["agents"])
    if needed > available:
        raise Error(402, "Insufficient available budget for both agents to make a request in parallel")


def launch(store, session_id: str, uid: str, body: dict, key: str) -> dict:
    config = settings()
    if not isinstance(key, str) or not 1 <= len(key) <= 128:
        raise Error(400, "Supply an Idempotency-Key of 1–128 characters")
    session = store.get("sessions", session_id) or {}
    entrant = store.get("entrants", session.get("entrant_id", "")) or {}
    plan = hosted.preview(session, entrant, uid, body)  # eligible() checks the current sponsor role below.
    for agent in plan["agents"]:
        eligible(store, session_id, {"sponsor": uid, "seat": agent["seat"], "model": agent["model"]["id"],
                                     "review_by": agent.get("review_by")})
    identity = digest(uid + ":" + key)
    fingerprint = digest(canonical({"agents": plan["agents"], "limits": plan["limits"]}))
    at = now()
    deadline = min(at + plan["limits"]["runtime_minutes"] * 60, session.get("deadline") or float("inf"))

    def apply(doc):
        doc = doc or {"session_id": session_id, "open": True, "runs": {}, "launches": {}, "requests": {},
                      "budget_nano": nano(plan["limits"]["inference_budget_usd"]), "spent_nano": 0,
                      "reserved_nano": 0, "deadline": deadline, "max_parallel": plan["limits"]["max_parallel"]}
        previous = doc["launches"].get(identity)
        if previous:
            if previous["fingerprint"] != fingerprint:
                raise Error(409, "Idempotency-Key was already used for a different plan")
            return doc
        if doc["deadline"] <= at or doc.get("blocked"):
            raise Error(409, "This hosted attempt is expired or requires billing reconciliation")
        if (doc["budget_nano"] != nano(plan["limits"]["inference_budget_usd"])
                or doc["max_parallel"] != plan["limits"]["max_parallel"]):
            raise Error(409, "The attempt's original shared budget and concurrency cannot be changed")
        if len(doc["runs"]) + len(plan["agents"]) > MAX_RUNS:
            raise Error(429, "This attempt has reached its hosted-run limit")
        check_team_capacity(plan, doc)
        busy = {r["seat"] for r in doc["runs"].values() if r["state"] in ACTIVE}
        if busy & {a["seat"] for a in plan["agents"]}:
            raise Error(409, "An agent seat already has an active hosted run")
        ids = []
        for index, agent in enumerate(plan["agents"]):
            rid = "r" + digest(session_id + identity + str(index))[:24]
            model_id = agent["model"]["id"]
            doc["runs"][rid] = {"id": rid, "sponsor": uid, "seat": agent["seat"], "model": model_id,
                                **({"review_by": uid} if agent.get("review_by") else {}),
                                "state": "queued", "created_at": at, "deadline": min(deadline, doc["deadline"]),
                                "catalog_revision": hosted.CATALOG_REVISION,
                                "rates": agent["model"]["usd_per_million_tokens"],
                                "endpoint": config["endpoints"][model_id], "image": config["image"],
                                "harness_version": config["harness_version"], "board_url": config["board_url"],
                                "context_tokens": CONTEXT_TOKENS, "output_tokens": OUTPUT_TOKENS,
                                "spent_nano": 0, "reserved_nano": 0}
            ids.append(rid)
        doc["launches"][identity] = {"fingerprint": fingerprint, "runs": ids}
        doc["open"] = True
        return doc

    result = store.transact(COLLECTION, session_id, apply)
    _wake_dispatcher()
    return view(result, result["launches"][identity]["runs"])


PUBLIC_RUN = ("id", "seat", "sponsor", "model", "review_by", "state", "created_at", "deadline", "started_at",
              "finished_at", "reason", "billing_state", "catalog_revision", "harness_version", "spent_nano", "reserved_nano")


def compute(doc: dict, at: float) -> tuple[Fraction, Fraction]:
    """Estimated worker and per-run controller cost across retries and parallel seats.

    A queued run uses neither resource. The supervisor starts at claim, the sandbox at
    registration. Older ledgers only recorded worker start and run finish. The shared
    scheduled poll has no attempt owner and is excluded.
    """
    worker = controller = Fraction(0)
    for run in doc["runs"].values():
        registered = run.get("registered_at", run.get("started_at"))
        claimed = run.get("claimed_at", registered)
        if claimed is None:
            continue
        worker_rate, controller_rate = COMPUTE_RATES[run.get("compute_version", "modal-2026-12")]
        end = min(at, run["deadline"], run.get("cleaned_at", run.get("finished_at", at)))
        end = Fraction(str(end))
        controller += max(0, end - Fraction(str(claimed))) * controller_rate
        if registered is not None:
            worker += max(0, end - Fraction(str(registered))) * worker_rate
    return worker, controller


def view(doc: dict, ids=None) -> dict:
    # Only aggregate settled counters. Request fingerprints and scoped credentials stay private.
    rows = {rid: {**{k: r[k] for k in PUBLIC_RUN if k in r}, "calls": 0, "tokens": 0}
            for rid, r in doc["runs"].items() if ids is None or rid in ids}
    for req in doc["requests"].values():
        if req["run"] in rows and req["state"] == "settled":
            row = rows[req["run"]]
            row["calls"] += 1
            row["tokens"] += req["usage"]["input"] + req["usage"]["output"]
    return {"session_id": doc["session_id"], "budget_nano": doc["budget_nano"],
            "spent_nano": doc["spent_nano"], "reserved_nano": doc["reserved_nano"],
            "currency": "USD", "units_per_usd": NANO, "budget_scope": "inference", "deadline": doc["deadline"],
            "max_parallel": doc["max_parallel"], "blocked": bool(doc.get("blocked")), "runs": list(rows.values())}


def _watching(doc: dict) -> bool:
    return bool(doc.get("pending_spend")) or any(_needs_watch(r) for r in doc["runs"].values())


def _queue_charge(doc: dict, key: str, amount: int) -> None:
    # Commit the handoff with the evidence. A late usage callback can arrive after
    # the last worker stopped and must make the attempt visible to sweep again.
    doc.setdefault("pending_spend", {})[key] = amount
    doc["open"] = True


def _flush_charges(store, sid: str, doc: dict) -> None:
    """Replay only confirmed outcomes. Both downstream operations are idempotent."""
    pending = doc.get("pending_spend")
    if not pending:
        return
    for key, amount in pending.items():
        if key.startswith("run_"):
            _release_capacity(store, key.removeprefix("run_"))
        spend.settle_hosted(store, sid, key, amount,
                            blocked=key.startswith("model_") and bool(doc.get("blocked")))

    def acknowledge(current):
        # Another callback may have added work while these receipts were committed.
        outstanding = current.get("pending_spend", {})
        for key, amount in pending.items():
            if outstanding.get(key) == amount:
                del outstanding[key]
        if not outstanding:
            current.pop("pending_spend", None)
        current["open"] = _watching(current)
        return current

    store.transact(COLLECTION, sid, acknowledge)


def stop(store, sid: str, rid: str, reason: str = "stopped") -> None:
    def apply(doc):
        if not doc or rid not in doc["runs"]:
            raise Error(404, "No such hosted run")
        run = doc["runs"][rid]
        if run["state"] in ACTIVE:
            run.update(state="stopped", reason=reason, finished_at=now())
            if "claimed_at" not in run:
                _queue_charge(doc, "run_" + rid, 0)
        return doc
    _flush_charges(store, sid, store.transact(COLLECTION, sid, apply))


def complete_merge(store, merge: dict) -> None:
    """Finish only the authenticated authoring run, even after a delayed approval or restart."""
    def apply(doc):
        run = doc["runs"].get(merge["hosted_run_id"])
        if run and run["seat"] == merge["author"] and run["state"] == "running":
            run["reason"] = "merged"
            # Let a previously accepted request return final provider usage. Its reservation
            # prevents concurrent calls. The supervisor stops the sandbox on the next heartbeat.
            if not run.get("inflight"):
                run.update(state="completed", finished_at=now())
        return doc
    store.transact(COLLECTION, merge["session_id"], apply)


def _live(doc: dict, rid: str, *, running=True) -> dict:
    run = (doc or {}).get("runs", {}).get(rid)
    if not run:
        raise Error(401, "Unknown hosted run")
    if (doc.get("blocked") or run["state"] not in ({"running"} if running else ACTIVE)
            or run["deadline"] <= now() or (run.get("lease_until", float("inf")) <= now())):
        raise Error(409, "Hosted run is stopped, expired, or awaiting reconciliation")
    return run


def _safe_to_release(run: dict) -> bool:
    # Older controllers could mark ambiguous creates cleaned without a sandbox ID.
    return run["state"] not in ACTIVE and (
        "claimed_at" not in run or bool(run.get("sandbox_id") and run.get("cleaned")))


def _occupied(attempt: dict, at: float) -> set[str]:
    """Revoking authority alone does not stop a worker. Count even ambiguous claims."""
    return {rid for rid, run in attempt["runs"].items()
            if run["state"] != "queued" and not _safe_to_release(run) and run["deadline"] + 60 > at}


def _capacity(store, run: dict, attempt: dict) -> None:
    at = now()
    owner = digest(attempt["session_id"])
    occupied = _occupied(attempt, at)
    # Repair a lost release after cleanup. A closed run ID cannot be claimed again.
    closed = {rid for rid, row in attempt["runs"].items() if _safe_to_release(row)}

    def apply(doc):
        slots = {key: value for key, value in (doc or {}).get("slots", {}).items()
                 if value["until"] > at and key not in closed}
        if run["id"] not in slots:
            if len(slots) >= 16 or sum(s["sponsor"] == run["sponsor"] for s in slots.values()) >= 4:
                raise Error(429, "Hosted worker capacity is full")
            # Concurrent claims can both see an empty attempt. Serialize their reservations
            # here, including runs launched after this caller read the attempt document.
            reserved = {rid for rid, slot in slots.items() if slot.get("attempt") == owner}
            if len(occupied | reserved) >= attempt["max_parallel"]:
                raise Error(429, "Attempt concurrency is full")
            slots[run["id"]] = {"sponsor": run["sponsor"], "attempt": owner, "until": run["deadline"] + 60}
        return {"slots": slots}
    store.transact("hosted_capacity", "pilot", apply)


def _release_capacity(store, rid: str) -> None:
    def release(doc):
        slots = dict((doc or {}).get("slots", {}))
        slots.pop(rid, None)
        return {"slots": slots}
    store.transact("hosted_capacity", "pilot", release)


def _reserve_compute(store, session: dict, run: dict) -> None:
    # Cover the remaining lifetime at full utilization before dispatch. A direct
    # claim must take the same hold even if the dispatcher skipped the outbox.
    duration = max(0, math.ceil(run["deadline"] - now()))
    amount = math.ceil(duration * sum(COMPUTE_RATES[COMPUTE_VERSION]) * NANO)
    try:
        spend.reserve(store, session, "run_" + run["id"], amount)
    except spend.LimitReached as exc:
        raise Error(402, str(exc)) from None


def claim(store, sid: str, rid: str) -> dict:
    """Claim once; no automatic reclaim on lease expiry or ambiguous Sandbox.create."""
    settings()
    doc = store.get(COLLECTION, sid) or {}
    run = _live(doc, rid, running=False)
    session, _ = eligible(store, sid, run)
    if run["state"] != "queued":
        raise Error(409, "This run was already claimed; it must not be dispatched twice")
    _capacity(store, run, doc)
    tokens = {scope: f"hr_{sid}.{rid}.{scope}.{secrets.token_urlsafe(32)}" for scope in ("mcp", "inference", "control")}
    at = now()
    def apply(doc):
        run = _live(doc, rid, running=False)
        if run["state"] != "queued":
            raise Error(409, "This run was already claimed; it must not be dispatched twice")
        if len(_occupied(doc, at)) >= doc["max_parallel"]:
            raise Error(429, "Attempt concurrency is full")
        run.update(state="starting", claimed_at=at, compute_version=COMPUTE_VERSION, lease_until=at + LEASE_SECONDS,
                   credentials={scope: digest(token) for scope, token in tokens.items()})
        return doc
    try:
        _reserve_compute(store, session, run)
        result = store.transact(COLLECTION, sid, apply)["runs"][rid]
    except Error as exc:
        if exc.status == 402:
            stop(store, sid, rid, "attempt_budget")
        # Cancellation can win after reservation. Release only if the run can never
        # be claimed and no worker could still exist. A racing winner keeps its slot.
        current = (store.get(COLLECTION, sid) or {}).get("runs", {}).get(rid)
        if current and _safe_to_release(current):
            _release_capacity(store, rid)
            if "claimed_at" not in current:
                spend.settle_hosted(store, sid, "run_" + rid, 0)
        raise
    return {**{k: result[k] for k in ("id", "seat", "model", "deadline", "image", "harness_version", "board_url")},
            "session_id": sid, "tokens": tokens}


def authenticate(store, token: str, scope: str, sid: str, rid: str, *, active=True) -> dict:
    parts = token.removeprefix("hr_").split(".")
    if not token.startswith("hr_") or len(parts) != 4 or parts[:3] != [sid, rid, scope]:
        raise Error(401, "Invalid hosted credential scope")
    doc = store.get(COLLECTION, sid) or {}
    run = doc.get("runs", {}).get(rid) or {}
    expected = run.get("credentials", {}).get(scope, "")
    if not expected or not hmac.compare_digest(expected, digest(token)):
        raise Error(401, "Invalid hosted credential")
    if active:
        _live(doc, rid)
        if run.get("reason") == "merged" and scope != "inference":
            raise Error(409, "This run's change has merged")
        eligible(store, sid, run)
    return run


def heartbeat(store, sid: str, rid: str, sandbox_id: str = "", finished: bool = False, failed: bool = False) -> dict:
    """Only control-scoped callers reach this. A stop acknowledgement never revives a run."""
    doc = store.get(COLLECTION, sid) or {}
    run = doc.get("runs", {}).get(rid) or {}
    try:
        _live(doc, rid, running=False)
        eligible(store, sid, run)
    except Error:
        stop(store, sid, rid, "authority_expired")
    at = now()
    def apply(doc):
        run = doc["runs"][rid]
        if sandbox_id:
            if run.get("sandbox_id") and run["sandbox_id"] != sandbox_id:
                raise Error(409, "A run cannot switch workers")
            run["sandbox_id"] = sandbox_id
            run.setdefault("registered_at", at)
        if finished:
            if run["state"] in ACTIVE:
                run.update(state="failed" if failed else "completed", finished_at=at)
            # An ambiguous creation can end authority without proving any resource stopped.
            if run.get("sandbox_id") and not run.get("cleaned"):
                run["cleaned"] = True
                run["cleaned_at"] = at
                charged = sum(compute({"runs": {rid: run}}, at))
                _queue_charge(doc, "run_" + rid, math.ceil(charged * NANO))
        elif run["state"] in ("starting", "running"):
            if not run.get("sandbox_id"):
                raise Error(400, "Register the sandbox before using the run")
            run.update(state="running", lease_until=at + LEASE_SECONDS)
            run.setdefault("started_at", at)
        doc["open"] = _watching(doc)
        return doc
    saved = store.transact(COLLECTION, sid, apply)
    _wake_dispatcher()
    if finished:
        _flush_charges(store, sid, saved)
    result = saved["runs"][rid]
    return {"stop": result["state"] not in ACTIVE, "state": result["state"]}


def _needs_watch(run: dict) -> bool:
    return run["state"] in ACTIVE or bool(run.get("sandbox_id") and not run.get("cleaned"))


# One board store per process. Only an empty outbox may be skipped. A launch
# invalidates the hint immediately here, and other instances retry within five minutes.
IDLE_SWEEP_SECONDS = 300
_poll_lock = threading.Lock()
_empty_until = None
_generation = 0


def _wake_dispatcher():
    global _empty_until, _generation
    with _poll_lock:
        _empty_until = None
        _generation += 1


def sweep(store, *, idle_backoff=False, paused=None) -> list[dict]:
    """Watchdog and durable outbox. Safe to repeat, including after dispatcher crashes."""
    global _empty_until
    revision = store.work_revision() if idle_backoff and hasattr(store, "work_revision") else None
    with _poll_lock:
        generation = _generation
        if idle_backoff and _empty_until and _empty_until[0] is store:
            if revision is not None and revision == _empty_until[2]:
                return []
            if revision is None and time.monotonic() < _empty_until[1]:
                return []
    attempts = store.where(COLLECTION, "open", True)
    if attempts:
        _wake_dispatcher()
        if paused and paused():
            return []  # check the shared budget before reserving compute or dispatching
    elif idle_backoff:
        with _poll_lock:
            # A launch can commit while the query is in flight.
            if generation == _generation:
                _empty_until = (store, time.monotonic() + IDLE_SWEEP_SECONDS, revision)
    pending = []
    for sid, doc in attempts:
        _flush_charges(store, sid, doc)
        still_open = False
        held = None
        available = doc["max_parallel"] - len(_occupied(doc, now()))
        for rid, run in doc["runs"].items():
            if run["state"] in ACTIVE:
                try:
                    _live(doc, rid, running=False)
                    session, _ = eligible(store, sid, run)
                    if run["state"] == "queued" and available > 0:
                        if held is None:
                            held = (store.get("attempt_spend", sid) or {}).get("holds", {})
                        if "run_" + rid not in held:
                            _reserve_compute(store, session, run)
                            # A stop may have completed between the outbox read and
                            # the first hold. Only an unclaimed run can be refunded.
                            run = store.get(COLLECTION, sid)["runs"][rid]
                            if run["state"] not in ACTIVE and "claimed_at" not in run:
                                spend.settle_hosted(store, sid, "run_" + rid, 0)
                except Error as exc:
                    stop(store, sid, rid, "attempt_budget" if exc.status == 402 else "authority_expired")
                    run = (store.get(COLLECTION, sid) or {})["runs"][rid]
            still_open = still_open or _needs_watch(run)
            if run["state"] == "queued":
                if available <= 0:
                    continue
                available -= 1
            elif not run.get("sandbox_id") or run.get("cleaned"):
                continue
            pending.append({"session_id": sid, "id": rid, "state": run["state"],
                            "sandbox_id": run.get("sandbox_id", ""), "deadline": run["deadline"]})
        # No transaction to rewrite open=True on every tick. Recheck under
        # transaction before closing in case another run launched meanwhile.
        if still_open:
            continue

        def close(current):
            current["open"] = _watching(current)
            return current
        store.transact(COLLECTION, sid, close)
    return pending


def cost(run: dict, input_tokens: int, output_tokens: int, cached_tokens: int = 0) -> int:
    rates = run["rates"]
    return int(((Decimal(str(rates["input"])) * (input_tokens - cached_tokens)
                 + Decimal(str(rates["cached_input"])) * cached_tokens
                 + Decimal(str(rates["output"])) * output_tokens) * 1000).to_integral_value(rounding=ROUND_CEILING))


def reserve(store, sid: str, rid: str, fingerprint: str, output_tokens: int) -> str:
    """One in-flight request per run. Identical retries are refused, never silently rebilled."""
    request_id = digest(rid + fingerprint)
    def apply(doc):
        run = _live(doc, rid)
        if run.get("reason") == "merged":
            raise Error(409, "This run's change has merged")
        if request_id in doc["requests"]:
            raise Error(409, "This inference request was already accepted; do not retry it")
        if run.get("inflight"):
            raise Error(409, "The run already has an inference request in flight")
        if len(doc["requests"]) >= MAX_REQUESTS:
            raise Error(429, "This attempt has reached its inference-request limit")
        if type(output_tokens) is not int or not 1 <= output_tokens <= run["output_tokens"]:
            raise Error(400, "Output token limit exceeds the run's bound")
        amount = cost(run, run["context_tokens"], output_tokens)
        if doc["spent_nano"] + doc["reserved_nano"] + amount > doc["budget_nano"]:
            raise Error(402, "Insufficient unreserved inference budget")
        doc["requests"][request_id] = {"run": rid, "state": "reserved", "amount": amount,
                                       "max_output": output_tokens, "created_at": now()}
        doc["reserved_nano"] += amount
        run["reserved_nano"] += amount
        run["inflight"] = request_id
        return doc
    doc = store.transact(COLLECTION, sid, apply)
    # This request is now unique. Do not contact the provider until BOTH the
    # inference sub-limit and the attempt-wide limit have committed.
    try:
        session = store.get("sessions", sid)
        if not session:
            raise spend.LimitReached("The attempt no longer exists")
        spend.reserve(store, session, "model_" + request_id, doc["requests"][request_id]["amount"])
    except spend.LimitReached as exc:
        def undo(current):
            request = current["requests"].pop(request_id)
            run = current["runs"][rid]
            current["reserved_nano"] -= request["amount"]
            run["reserved_nano"] -= request["amount"]
            run.pop("inflight")
            return current
        store.transact(COLLECTION, sid, undo)
        raise Error(402, str(exc)) from None
    return request_id


def usage_counts(usage) -> tuple[int, int, int] | None:
    if not isinstance(usage, dict):
        return None
    counts = [usage.get(k) for k in ("prompt_tokens", "completion_tokens")]
    detail = usage.get("prompt_tokens_details") or {}
    cached = detail.get("cached_tokens", 0) if isinstance(detail, dict) else -1
    if not all(type(n) is int and n >= 0 for n in [*counts, cached]) or cached > counts[0]:
        return None
    return counts[0], counts[1], cached


def settle(store, sid: str, request_id: str, usage: dict | None) -> None:
    """Missing/invalid usage locks the run and keeps the full reservation for reconciliation."""
    def apply(doc):
        request = doc["requests"][request_id]
        run = doc["runs"][request["run"]]
        if request["state"] != "reserved":
            return doc  # exactly once, including callbacks arriving after cancellation
        counts = usage_counts(usage)
        if counts is None:
            request["state"] = "uncertain"
            run["billing_state"] = "usage_unknown"
            if run["state"] in ACTIVE:
                run.update(state="failed", reason="usage_unknown", finished_at=now())
            return doc
        cached = counts[2]
        charged = cost(run, counts[0], counts[1], cached)
        # A provider violating configured bounds freezes the attempt. Record all actual cost.
        if counts[0] > run["context_tokens"] or counts[1] > request["max_output"] or charged > request["amount"]:
            doc["blocked"] = "provider_exceeded_reservation"
            run.update(state="failed", reason=doc["blocked"], finished_at=now())
        request.update(state="settled", charged_nano=charged,
                       usage={"input": counts[0], "output": counts[1], "cached_input": cached})
        doc["reserved_nano"] -= request["amount"]
        run["reserved_nano"] -= request["amount"]
        _queue_charge(doc, "model_" + request_id, charged)
        doc["spent_nano"] += charged
        run["spent_nano"] += charged
        run.pop("inflight", None)
        if run.get("reason") == "merged" and run["state"] == "running":
            run.update(state="completed", finished_at=now())
        return doc
    result = store.transact(COLLECTION, sid, apply)
    if result.get("pending_spend"):
        _wake_dispatcher()
    _flush_charges(store, sid, result)
