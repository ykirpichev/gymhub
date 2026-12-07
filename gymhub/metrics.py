"""First-party product metrics: how many people sign up, start, keep coming back and finish tasks.

Kept by the board itself, in its own store. No third-party trackers, no cookies, no page views, no IP
addresses, no device data. Admins are never counted (their own testing would drown a small board).

    metrics/{YYYYMMDD}         day, signups, waitlisted, let_in, activations, completions,
                               by_gym {gym: completions}, by_task {"gym/slug": completions}      (kept)
    metrics_total/all          the same counters since the board started counting, and since    (kept)
    metrics_active/{YYYYMMDD}  day, ids: one pseudonymous id per member active that day,         (70 days)
                               expire_at

Definitions (the dashboard shows the same words):
- signup: an account created (open sign-up, invite or allowed domain), whether it got in or waits.
- activation: a member's first passed task, ever (a coding exercise's tests or a question's answer).
- completion: a member's first pass of a task in one language or answer kind; passing it again is not counted.
- active: a member who used the signed-in board that day (any request made while signed in).
- weekly returner: active in the last 7 days and in the 7 days before.

Cost: events (signups, passes) are rare and add one transaction to a request that already writes several
documents. Activity is kept in memory and written at most once a minute per instance, only when a member
not yet counted today shows up, so a day costs about as many writes as there are active members.
The admin dashboard reads about 100 documents and is cached for five minutes.

The ids in metrics_active are HMAC-SHA256 of the uid with a random key kept in settings/metrics, cut to
16 hex digits: enough to count distinct people across days, and they say nothing about who they are
unless one also holds the key and the uid. They expire after 70 days (the board deletes them, and Firestore's TTL
policy too once `deploy/gcp.sh ttl` has run; see EXPIRING).
"""

import hashlib
import hmac
import logging
import os
import secrets
import threading
import time
from datetime import datetime, timedelta, timezone

from gymhub.store import Store, expires_in

DAILY = "metrics"
TOTAL = ("metrics_total", "all")
ACTIVE = "metrics_active"
KEY = ("settings", "metrics")
ACTIVE_DAYS = 70  # how long the pseudonymous activity markers are kept
FLUSH_SECONDS = 60
CACHE_SECONDS = 300
COUNTERS = ("signups", "waitlisted", "let_in", "activations", "completions")

# What RFC 001 M4 decides go/no-go on.
TARGETS = {"signups": 100, "active_30d": 30, "weekly_returners": 15, "paying": 5}

log = logging.getLogger("gymhub.metrics")


def today() -> str:
    return time.strftime("%Y%m%d", time.gmtime())


def _admins() -> set[str]:
    return {email.strip().lower() for email in os.environ.get("GYMHUB_ADMIN_EMAILS", "").split(",") if email.strip()}


def counted(user: dict | None) -> bool:
    """Whether this account's activity counts: members only, never admins."""
    if not user:
        return False
    return user.get("role") != "admin" and str(user.get("email", "")).lower() not in _admins()


# ---- events ----------------------------------------------------------------------------------------


def _bump(store: Store, changes: dict, gym: str = "", task: str = "") -> None:
    """Add `changes` to today's counters and the running total. Counting never breaks a request."""
    day = today()

    def apply(doc, with_day):
        doc = dict(doc or {})
        if with_day:
            doc["day"] = day
        else:
            doc.setdefault("since", day)
        for name, amount in changes.items():
            doc[name] = doc.get(name, 0) + amount
        if gym and changes.get("completions"):
            doc["by_gym"] = {**doc.get("by_gym", {}), gym: doc.get("by_gym", {}).get(gym, 0) + changes["completions"]}
        if task and changes.get("completions"):
            doc["by_task"] = {**doc.get("by_task", {}), task: doc.get("by_task", {}).get(task, 0) + changes["completions"]}
        return doc

    try:
        store.transact(DAILY, day, lambda doc: apply(doc, True))
        store.transact(*TOTAL, lambda doc: apply(doc, False))
    except Exception:  # noqa: BLE001
        log.exception("could not record product metrics %s", changes)
    _cache.clear()


def record_signup(store: Store, user: dict) -> None:
    """A new account. `user` is its new users document (status active or waiting)."""
    if not counted(user):
        return
    _bump(store, {"signups": 1, "waitlisted": 1 if user.get("status") == "waiting" else 0})


def record_let_in(store: Store, user: dict) -> None:
    """An account that waited on the waitlist got in."""
    if counted(user):
        _bump(store, {"let_in": 1})


def record_pass(store: Store, job: dict, first_for_task: bool) -> None:
    """A member passed a task (called before the pass is saved in solves/). `first_for_task`: they had not
    passed it in this language before."""
    uid = job.get("uid")
    if not uid:
        return
    try:
        user = store.get("users", uid)
        if not counted(user):
            return
        activity.seen(uid)
        activation = 0
        if not user.get("activated_at"):
            # Their first pass ever, unless they passed something before metrics were counted.
            activation = 1 if first_for_task and not store.where("solves", "uid", uid) else 0
            store.set("users", uid, {"activated_at": time.time()}, merge=True)
    except Exception:  # noqa: BLE001
        log.exception("could not record a pass for product metrics")
        return
    if first_for_task or activation:
        gym, slug = job.get("gym", ""), job.get("slug", "")
        _bump(store, {"completions": 1 if first_for_task else 0, "activations": activation},
              gym=gym, task=f"{gym}/{slug}" if gym and slug else "")


# ---- daily active members ------------------------------------------------------------------------------


class Activity:
    """Members seen today by this instance. A member is written once a day per instance at most."""

    def __init__(self):
        self._lock = threading.Lock()
        self._flushing = threading.Lock()
        self.day = today()
        self.known: set[str] = set()  # uids already counted today (by this instance)
        self.pending: set[str] = set()
        self.flushed_at = 0.0
        self._key: bytes | None = None
        self.pruned = ""  # the day this instance last deleted markers past ACTIVE_DAYS

    def seen(self, uid: str) -> None:
        with self._lock:
            if self.day != today():
                self.day, self.known, self.pending = today(), set(), set()
            if uid not in self.known:
                self.known.add(uid)
                self.pending.add(uid)

    def due(self) -> bool:
        return bool(self.pending) and time.monotonic() - self.flushed_at > FLUSH_SECONDS

    def _hmac_key(self, store: Store) -> bytes:
        if self._key is None:
            def make(doc):
                doc = dict(doc or {})
                doc.setdefault("key", secrets.token_hex(32))
                return doc
            doc = store.get(*KEY)
            if not doc or "key" not in doc:
                doc = store.transact(*KEY, make)
            self._key = bytes.fromhex(doc["key"])
        return self._key

    def pseudonym(self, store: Store, uid: str) -> str:
        return hmac.new(self._hmac_key(store), uid.encode(), hashlib.sha256).hexdigest()[:16]

    def flush(self, store: Store) -> None:
        if not self._flushing.acquire(blocking=False):
            return
        try:
            with self._lock:
                day, pending = self.day, self.pending
                self.pending = set()
                self.flushed_at = time.monotonic()
            if not pending:
                return
            ids = {self.pseudonym(store, uid) for uid in pending}

            def apply(doc):
                doc = dict(doc or {})
                doc["day"] = day
                doc["ids"] = sorted(set(doc.get("ids", [])) | ids)
                doc["expire_at"] = expires_in(ACTIVE_DAYS * 86400)
                return doc

            store.transact(ACTIVE, day, apply)
            _cache.clear()
            if self.pruned != day:  # Firestore's TTL deletes them too, once `deploy/gcp.sh ttl` has run
                self.pruned = day
                for offset in range(ACTIVE_DAYS + 1, ACTIVE_DAYS + 4):
                    store.delete(ACTIVE, _day(offset, day))
        except Exception:  # noqa: BLE001 - counting must never break a request
            log.exception("could not record active members")
            with self._lock:
                if self.day == day:
                    self.pending |= pending  # try again next time
        finally:
            self._flushing.release()


activity = Activity()


# ---- the admin dashboard ------------------------------------------------------------------------------------

_cache: dict = {}


def _day(offset: int, base: str | None = None) -> str:
    start = datetime.strptime(base or today(), "%Y%m%d").replace(tzinfo=timezone.utc)
    return (start - timedelta(days=offset)).strftime("%Y%m%d")


def report(store: Store, days: int = 30) -> dict:
    """Everything the admin dashboard shows. Cached per instance for five minutes."""
    cached = _cache.get("report")
    if cached and time.monotonic() - cached[0] < CACHE_SECONDS:
        return cached[1]
    daily = {doc.get("day", doc_id): doc for doc_id, doc in store.recent(DAILY, "day", 90)}
    active = {doc.get("day", doc_id): set(doc.get("ids", [])) for doc_id, doc in store.recent(ACTIVE, "day", ACTIVE_DAYS)}
    total = store.get(*TOTAL) or {}
    waiting = len(store.where("users", "status", "waiting"))

    def union(first: int, last: int) -> set:
        """Members active from `first` to `last` days ago (0: today)."""
        out: set = set()
        for offset in range(first, last + 1):
            out |= active.get(_day(offset), set())
        return out

    this_week, last_week = union(0, 6), union(7, 13)
    series = []
    for offset in range(days - 1, -1, -1):
        day = _day(offset)
        doc = daily.get(day, {})
        series.append({"day": day, "active": len(active.get(day, ())), **{name: doc.get(name, 0) for name in COUNTERS}})

    weeks = []  # rolling 7-day windows, newest first
    for week in range(8):
        now_ids, before = union(7 * week, 7 * week + 6), union(7 * week + 7, 7 * week + 13)
        window = [daily.get(_day(offset), {}) for offset in range(7 * week, 7 * week + 7)]
        weeks.append({
            "from": _day(7 * week + 6), "to": _day(7 * week), "active": len(now_ids),
            "returners": len(now_ids & before) if 7 * week + 13 < ACTIVE_DAYS else None,
            **{name: sum(doc.get(name, 0) for doc in window) for name in ("signups", "activations", "completions")},
        })

    def recent_by(field: str) -> dict:
        out: dict = {}
        for offset in range(30):
            for key, count in daily.get(_day(offset), {}).get(field, {}).items():
                out[key] = out.get(key, 0) + count
        return out

    gyms_30d = recent_by("by_gym")
    gyms = sorted(({"gym": gym, "all": count, "last_30d": gyms_30d.get(gym, 0)}
                   for gym, count in total.get("by_gym", {}).items()), key=lambda row: -row["all"])
    tasks_30d = recent_by("by_task")
    tasks = sorted(({"task": task, "all": count, "last_30d": tasks_30d.get(task, 0)}
                    for task, count in total.get("by_task", {}).items()), key=lambda row: -row["all"])[:25]
    summary = {
        "signups": total.get("signups", 0), "activations": total.get("activations", 0),
        "completions": total.get("completions", 0), "waitlist": waiting,
        "dau": len(active.get(today(), ())), "wau": len(this_week), "active_30d": len(union(0, 29)),
        "weekly_returners": len(this_week & last_week), "paying": None,
    }
    result = {
        "since": total.get("since"), "today": today(), "summary": summary, "targets": TARGETS,
        "daily": series, "weeks": weeks, "gyms": gyms, "tasks": tasks,
    }
    _cache["report"] = (time.monotonic(), result)
    return result
