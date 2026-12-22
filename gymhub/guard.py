"""What a public board can cost, at most, however many people (or bots) call it.

Three layers, cheapest first:

1. `Limiter`, per instance and in memory, so a refused request reads nothing: each signed-in user,
   machine or caller address gets GYMHUB_REQUESTS_PER_MINUTE requests a minute (default 300), and a
   caller who is not signed in GYMHUB_ANON_WRITES_PER_MINUTE writes (default 30: signing in).
2. `Fuse`, shared by every instance through one document a day (board_usage/{UTC day}, written about
   once a minute under load or every fifteen minutes when quiet): the board counts its Firestore reads and writes, the bytes
   it sends and the requests it answers. Past a daily limit it rests until 00:00 UTC: admins and
   their machines are served on production. Public guest practice stays available
   if only writes are exhausted. Staging pauses admin work and idle workers as well.
   An admin can give it another day's
   allowance (Admin, Daily limits). Past GYMHUB_DAILY_REQUESTS it also asks the kill switch to close the
   door (`close`), because Cloud Run bills even the requests it turns away.
3. The kill switch (deploy/killswitch, set up by `deploy/gcp.sh guard`): a function that stops
   Cloud Run taking requests from the internet when the month's bill reaches the budget, or when a
   board asks. `deploy/gcp.sh reopen` opens the board again.

Limits are environment variables; 0 turns one off. The defaults keep a board inside Google Cloud's
free tier (docs/self-hosting.md "What a public board costs").
"""

import base64
import hashlib
import json
import logging
import os
import threading
import time
from contextlib import contextmanager
from contextvars import ContextVar

from gymhub.store import change_marker, expires_in

FLUSH_SECONDS = 60
# Two idle machines and the hosted dispatcher issue about 81 requests per
# quarter-hour. Keep one metering transaction per interval when well below limits.
IDLE_FLUSH_SECONDS = 900
# Maximum unreported cost per quiet instance before returning to the normal cadence.
IDLE_BATCH = {"reads": 20, "writes": 20, "requests": 90, "egress": 100_000}
STAGING_REST_SECONDS = 15 * 60
USAGE = "board_usage"  # board_usage/{YYYYMMDD}: reads, writes, egress, requests, signups, extra, resting, close_sent

log = logging.getLogger("gymhub.guard")


def _int(name: str, default: int) -> int:
    try:
        return max(0, int(os.environ.get(name, default)))
    except ValueError:
        return default


def daily_limits() -> dict:
    """The board's daily limits (0: none). Firestore's free tier is 50,000 reads and 20,000 writes a day
    for the whole database, and staging (GYMHUB_STORE_PREFIX) shares it, so by default production may
    use 40,000 and 15,000 and staging the rest. Cloud Run's is 2 million requests a month and 1 GiB sent."""
    staging = bool(os.environ.get("GYMHUB_STORE_PREFIX"))
    return {
        "reads": _int("GYMHUB_DAILY_READS", 10_000 if staging else 40_000),
        "writes": _int("GYMHUB_DAILY_WRITES", 5_000 if staging else 15_000),
        "egress": _int("GYMHUB_DAILY_EGRESS_MB", 100 if staging else 500) * 1_000_000,
        "requests": _int("GYMHUB_DAILY_REQUESTS", 50_000 if staging else 300_000),
    }


def today() -> str:
    return time.strftime("%Y%m%d", time.gmtime())


# ---- 1. per-instance request limiter ------------------------------------------------------------------


class Limiter:
    """Requests per key per minute, in this instance's memory. Nothing is read or written to check it."""

    clock = staticmethod(time.time)  # tests hold it still: a limit is per clock minute

    def __init__(self):
        self._lock = threading.Lock()
        self._window = 0
        self._counts: dict[str, int] = {}
        self._hosted: dict[bytes, str] = {}

    def hosted_bucket(self, path: str, authorization: str, *, verified_run: str = "") -> str:
        """Remember a successful scoped POST for rate accounting only. Never cache authorization."""
        fingerprint = hashlib.sha256((path + "\0" + authorization).encode()).digest()
        with self._lock:
            if verified_run:
                # Control heartbeats must be able to stop a busy run.
                channel = "control" if path.endswith("/control") else "work"
                self._hosted[fingerprint] = f"hosted:{verified_run}:{channel}"
            return self._hosted.get(fingerprint, "")

    def allow(self, key: str, limit: int) -> bool:
        if limit <= 0:
            return True
        window = int(self.clock() // 60)
        with self._lock:
            if window != self._window:  # a new minute: forget the last one (a flood of addresses cannot grow this)
                self._window, self._counts = window, {}
                self._hosted.clear()
            count = self._counts.get(key, 0) + 1
            self._counts[key] = count
        return count <= limit

    def count(self, key: str) -> int:
        with self._lock:
            return self._counts.get(key, 0) if self._window == int(self.clock() // 60) else 0


def requests_per_minute() -> int:
    return _int("GYMHUB_REQUESTS_PER_MINUTE", 300)


def anon_writes_per_minute() -> int:
    return _int("GYMHUB_ANON_WRITES_PER_MINUTE", 30)


# ---- 2. the daily fuse -------------------------------------------------------------------------------------


# The router fills in the route after middleware starts. AnyIO copies the context
# into sync handlers. Only registered route templates may become usage keys.
_request_scope = ContextVar("usage_scope", default=None)


@contextmanager
def request_usage(scope):
    token = _request_scope.set(scope)
    try:
        yield
    finally:
        _request_scope.reset(token)


def _endpoint() -> str:
    scope = _request_scope.get()
    if scope is None:
        return "Background"
    route = scope.get("route")
    method = scope.get("method")
    if method not in (getattr(route, "methods", None) or ()):
        return "Middleware"
    return f"{method} {route.path}"


class Metered:
    """A store that adds what it costs to a Fuse: a read per document fetched (an empty query still
    costs one, as on Firestore), a write per write. Sits under catalog.Watched in the board."""

    READS = ("get", "where", "where_contains", "recent", "where_all", "where_any", "recent_where")

    def __init__(self, inner, fuse: "Fuse"):
        self.inner, self.fuse = inner, fuse

    def __getattr__(self, name):
        attr = getattr(self.inner, name)
        if name in self.READS:
            def read(*args, **kwargs):
                result = attr(*args, **kwargs)
                self.fuse.add("reads", max(1, len(result)) if isinstance(result, list) else 1)
                return result
            return read
        if name == "count_where":
            def count(*args, **kwargs):
                matches = attr(*args, **kwargs)
                # A single equality index costs one read per 1,000 entries, minimum one.
                self.fuse.add("reads", max(1, (matches + 999) // 1000))
                return matches
            return count
        if name in ("id_page", "due_page"):
            def page(*args, **kwargs):
                result = attr(*args, **kwargs)
                self.fuse.add("reads", max(1, len(result["items"])))
                return result
            return page
        if name == "delete_older":
            def remove(*args, **kwargs):
                self.fuse.add("reads", 1)
                deleted = attr(*args, **kwargs)
                if deleted:
                    self.fuse.add("writes", 1)
                return deleted
            return remove
        if name in ("set", "delete"):
            def write(*args, **kwargs):
                data = args[2] if len(args) > 2 else kwargs.get("data")
                marker = change_marker(*args[:2], data) if len(args) >= 2 else None
                self.fuse.add("writes", 1 + bool(marker))
                return attr(*args, **kwargs)
            return write
        if name in ("claim", "transact"):
            def read_write(*args, **kwargs):
                self.fuse.add("reads", 1)
                marker = change_marker(*args[:2], args[3] if len(args) > 3 else None) if len(args) >= 2 else None
                self.fuse.add("writes", 1 + bool(marker))
                return attr(*args, **kwargs)
            return read_write
        if name in ("watch", "watch_doc"):
            def watch(collection, *args):
                *rest, callback = args

                def counted(docs):
                    self.fuse.add("reads", max(1, len(docs)) if isinstance(docs, list) else 1)
                    return callback(docs)
                return attr(collection, *rest, counted)
            return watch
        return attr


class Fuse:
    """The board's usage today, from every instance, and whether it is resting.

    Each instance counts what it did since its last flush and adds that to board_usage/{day} in one
    transaction about once a minute under load or every fifteen minutes when quiet, learning the
    board's total in the same step. Staging also flushes on bursts and backs off while paused.
    In-flight work can still overshoot.
    """

    KINDS = ("reads", "writes", "egress", "requests")

    def __init__(self, store_fn):
        self._store_fn = store_fn  # the board's store, looked up when flushing (tests replace it)
        self._lock = threading.Lock()
        self._flushing = threading.Lock()
        self.day = today()
        self.pending = dict.fromkeys(self.KINDS, 0)
        self.by_route: dict[str, dict[str, int]] = {}
        self.totals: dict = {}
        self.flushed_at = time.monotonic()
        self.resting = False
        self.reason = ""

    def add(self, kind: str, amount: int) -> None:
        with self._lock:
            self.pending[kind] = self.pending.get(kind, 0) + amount
            if kind in ("reads", "writes"):
                counts = self.by_route.setdefault(_endpoint(), {"reads": 0, "writes": 0})
                counts[kind] += amount

    def route_request(self) -> None:
        # The router has resolved the template by now, including for zero-read requests.
        with self._lock:
            counts = self.by_route.setdefault(_endpoint(), {"reads": 0, "writes": 0})
            counts["requests"] = counts.get("requests", 0) + 1

    @staticmethod
    def staging() -> bool:
        return os.environ.get("GYMHUB_STORE_PREFIX") == "staging-"

    def staging_paused(self) -> bool:
        return self.resting and self.staging()

    def guest_write_pause(self) -> bool:
        """Public reads may continue only when writes alone stopped production."""
        if not self.resting or self.staging():
            return False
        with self._lock:
            limits = daily_limits()
            scale = 1 + self.totals.get("extra", 0)
            if not limits["writes"] or self.totals.get("writes", 0) <= limits["writes"] * scale:
                return False
            # Count this instance's unflushed work too. Don't wait for the next
            # shared update to stop serving guests at another limit.
            return all(not limits[k] or self.totals.get(k, 0) + self.pending[k] < limits[k] * scale
                       for k in ("reads", "requests", "egress"))

    def due(self, *, active: bool = False) -> bool:
        if today() != self.day:
            return True
        interval = FLUSH_SECONDS
        if self.staging():
            # Limit overshoot on expensive bursts and keep enforcing the request kill switch.
            if self.pending["requests"] >= 500 or max(self.pending["reads"], self.pending["writes"]) >= 100:
                return True
            if self.resting and max(self.pending["reads"], self.pending["writes"]) < 10:
                # Idle polls should not trigger a transaction every minute per instance.
                interval = STAGING_REST_SECONDS
            if active and not self.resting:
                # A quiet worker may have missed a pause on another instance.
                return time.monotonic() - self.flushed_at >= FLUSH_SECONDS
        if not self.resting and all(self.pending[k] < n for k, n in IDLE_BATCH.items()):
            # Keep checking once a minute near any limit, including small custom budgets.
            scale = 1 + self.totals.get("extra", 0)
            if all(not limit or self.totals.get(k, 0) + 2 * IDLE_BATCH[k] < limit * scale
                   for k, limit in daily_limits().items()):
                interval = IDLE_FLUSH_SECONDS
        return time.monotonic() - self.flushed_at >= interval

    def recheck_staging_pause(self) -> bool:
        """Return True to pause before an idle poll starts doing real work."""
        if not self.staging():
            return False
        if self.due(active=True) or self._flushing.locked():
            self.flush(if_due=True, active=True)
        return self.resting

    def flush(self, *, if_due: bool = False, active: bool = False) -> None:
        """Add this instance's counts to today's document and decide whether the board rests."""
        # Active staging requests must see the result of a concurrent check.
        if not self._flushing.acquire(blocking=active):
            return  # another request is flushing
        try:
            # Several requests may have scheduled the same check before the first one finished.
            if if_due and not self.due(active=active):
                return
            with self._lock:
                day, pending = self.day, self.pending
                by_route, self.by_route = self.by_route, {}
                self.pending = dict.fromkeys(self.KINDS, 0)
                self.flushed_at = time.monotonic()
                if today() != day:  # a new UTC day: yesterday's last batch is dropped
                    self.day, day = today(), today()
                    self.resting, self.reason, self.totals = False, "", {}
                    pending = dict.fromkeys(self.KINDS, 0)
                    by_route = {}
            limits = daily_limits()

            def apply(doc):
                doc = dict(doc or {})
                for kind, amount in pending.items():
                    doc[kind] = doc.get(kind, 0) + amount
                # Piggyback on the existing transaction, with no per-request writes.
                routes = dict(doc.get("by_route") or {})
                for route, counts in by_route.items():
                    previous = routes.get(route, {})
                    merged = {**previous, **{k: previous.get(k, 0) + n for k, n in counts.items()}}
                    # Exclude traffic recorded before request counting was deployed.
                    if "requests" in counts and "requests" not in previous and previous.get("reads"):
                        merged["prior_reads"] = previous["reads"]
                    routes[route] = merged
                doc["by_route"] = routes
                over = over_limits(doc, limits)
                doc["resting"] = bool(over)
                doc["reason"] = over
                doc["expire_at"] = expires_in(3 * 86400)
                return doc

            # A fresh instance needs the current limits before it starts serving.
            # With no activity to record, read the ledger without rewriting it.
            if not by_route and not any(pending.values()):
                totals = apply(self._store_fn().get(USAGE, day))
            else:
                totals = self._store_fn().transact(USAGE, day, apply)
            with self._lock:
                self.totals = totals
                self.resting = bool(totals.get("resting"))
                self.reason = totals.get("reason") or ""
            if self.resting:
                log.warning("the board is resting until 00:00 UTC: %s", self.reason)
                if "requests" in self.reason:
                    self._close_once(day, totals)
        except Exception:  # noqa: BLE001 - counting must never break a request
            log.exception("could not record the board's usage")
        finally:
            self._flushing.release()

    def _close_once(self, day: str, totals: dict) -> None:
        level = totals.get("extra", 0)
        if totals.get("close_sent") == level and "close_sent" in totals:
            return

        def mark(doc):
            doc = dict(doc or {})
            if doc.get("close_sent") == level and "close_sent" in doc:
                raise _AlreadySent
            doc["close_sent"] = level
            return doc

        try:
            self._store_fn().transact(USAGE, day, mark)
        except _AlreadySent:
            return
        close(f"{totals.get('requests', 0)} requests today, over the limit of {daily_limits()['requests'] * (1 + level)}")

    def resume(self) -> dict:
        """An admin's "resume": today's limits grow by another day's allowance."""
        limits = daily_limits()

        def apply(doc):
            doc = dict(doc or {})
            doc["extra"] = doc.get("extra", 0) + 1
            over = over_limits(doc, limits)
            doc["resting"], doc["reason"] = bool(over), over
            doc["expire_at"] = expires_in(3 * 86400)
            return doc

        totals = self._store_fn().transact(USAGE, today(), apply)
        with self._lock:
            self.day, self.totals = today(), totals
            self.resting, self.reason = bool(totals.get("resting")), totals.get("reason") or ""
        return totals

    def report(self) -> dict:
        """For the Admin page: today's usage against the limits (this instance's view, up to fifteen minutes old when quiet)."""
        doc = self._store_fn().get(USAGE, today()) or {}
        limits = daily_limits()
        extra = doc.get("extra", 0)
        routes = doc.get("by_route") or {}
        for counts in routes.values():
            if counts.get("requests"):
                reads = counts["reads"] - counts.get("prior_reads", 0)
                counts["reads_per_request"] = round(reads / counts["requests"], 3)
        return {
            "day": today(), "resting": bool(doc.get("resting")), "reason": doc.get("reason") or "",
            "used": {kind: doc.get(kind, 0) for kind in self.KINDS}, "signups": doc.get("signups", 0),
            "limits": {kind: limit * (1 + extra) for kind, limit in limits.items()}, "extra": extra,
            "closing": os.environ.get("GYMHUB_GUARD_TOPIC", "") != "",
            "by_route": dict(sorted(routes.items(),
                                    key=lambda item: -item[1]["reads"])),
        }


class _AlreadySent(Exception):
    pass


def over_limits(doc: dict, limits: dict) -> str:
    """Which daily limits this day's totals passed, in words ("" when none)."""
    scale = 1 + doc.get("extra", 0)
    names = {"reads": "Firestore reads", "writes": "Firestore writes", "egress": "bytes sent", "requests": "requests"}
    return ", ".join(f"{names[kind]} {doc.get(kind, 0)} > {limit * scale}"
                     for kind, limit in limits.items() if limit and doc.get(kind, 0) > limit * scale)


SIGNUP_TOTAL = ("settings", "signup_total")  # {"count": open sign-ups let in so far}; never expires


def signups_so_far(store) -> int:
    return int((store.get(*SIGNUP_TOTAL) or {}).get("count", 0))


def count_open_signup(store, per_day: int, total: int) -> bool:
    """Count one account let in by open sign-up. False when the board's `total` (0: none) or today's
    `per_day` (0: none) is already reached; the account then waits on the waitlist."""

    def bump(doc):
        doc = dict(doc or {})
        if total and doc.get("count", 0) >= total:
            raise _AlreadySent
        doc["count"] = doc.get("count", 0) + 1
        return doc

    try:
        store.transact(*SIGNUP_TOTAL, bump)
    except _AlreadySent:
        return False
    if count_signup(store, per_day):
        return True
    store.transact(*SIGNUP_TOTAL, lambda doc: {**(doc or {}), "count": max(0, (doc or {}).get("count", 1) - 1)})
    return False


def count_signup(store, limit: int) -> bool:
    """Count one open sign-up today. False when today's `limit` (0: none) was already reached."""

    def apply(doc):
        doc = dict(doc or {})
        if limit and doc.get("signups", 0) >= limit:
            raise _AlreadySent
        doc["signups"] = doc.get("signups", 0) + 1
        doc["expire_at"] = expires_in(3 * 86400)
        return doc

    try:
        store.transact(USAGE, today(), apply)
        return True
    except _AlreadySent:
        return False


# ---- 3. asking the kill switch to close the door -------------------------------------------------------


def close(reason: str) -> bool:
    """Ask the kill switch (deploy/killswitch) to stop Cloud Run taking requests for this board.

    Publishes to GYMHUB_GUARD_TOPIC (projects/<p>/topics/<t>, set by deploy/gcp.sh when the kill switch
    is set up); without it, or off Cloud Run, the board only rests."""
    topic = os.environ.get("GYMHUB_GUARD_TOPIC", "")
    service = os.environ.get("K_SERVICE", "")
    if not topic or not service:
        log.warning("over the daily request limit (%s); no kill switch is set up, so the board only rests", reason)
        return False
    board = service.removesuffix("-workers")
    message = {"close": [board, f"{board}-workers"], "reason": reason}
    try:
        import google.auth
        from google.auth.transport.requests import AuthorizedSession

        credentials, _project = google.auth.default(scopes=["https://www.googleapis.com/auth/pubsub"])
        reply = AuthorizedSession(credentials).post(
            f"https://pubsub.googleapis.com/v1/{topic}:publish", timeout=10,
            json={"messages": [{"data": base64.b64encode(json.dumps(message).encode()).decode()}]})
        reply.raise_for_status()
    except Exception:  # noqa: BLE001
        log.exception("could not ask the kill switch to close %s", board)
        return False
    log.warning("asked the kill switch to close %s: %s", board, reason)
    return True
