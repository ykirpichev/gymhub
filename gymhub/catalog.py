"""The gym catalog (gyms and their exercise lists), cached in each board instance.

Every Home, Explore and gym page used to read every gym and every exercise document from the store:
about 900 Firestore reads per Home page, when the free tier allows 50,000 a day. The catalog changes
rarely (a new version, a setting), so each instance keeps a copy:

- Writes through this instance (`Watched`, the board's store) drop the copy at once.
- Writes through another instance or a machine reach it within `GYMS_SECONDS` (the gym list). A gym's
  exercise list is read again when the gym's `updated_at` changes, which every publish sets (a new
  version, a machine's catalog); otherwise after `PROBLEMS_SECONDS`. The list carries only what list
  pages show: an exercise's own page reads its document from the store.

Callers get shallow copies: they may set keys on what they receive, not change nested values.
"""

import json
import logging
import os
import re
import threading
import time
from functools import lru_cache
from pathlib import Path

from gymhub import gymversions
from gymhub.blobs import bundle_key, open_blobs

WATCHED = ("gyms", "problems")
GYMS_SECONDS = 300
PROBLEMS_SECONDS = 24 * 3600  # an exercise list changes only with its gym's updated_at (a publish); this is a backstop
MAX_GYMS = 200

_lock = threading.Lock()

# Only fields used in the navigation UI. The worker adds "benchable" during
# validation, so the full API and exercise detail still use the live catalog.
BROWSE_FIELDS = ("slug", "title", "difficulty", "summary", "track", "order", "warmup", "langs",
                 "tests_hash", "kind", "minutes")
BROWSE_FILE = "browse.json"


def browse_rows(problems):
    return [{k: p.get(k) for k in BROWSE_FIELDS} for p in problems]


@lru_cache(maxsize=1)
def _packed(folder):
    # One immutable file per deployment, never a path supplied by a user.
    try:
        data = json.loads((Path(folder) / BROWSE_FILE).read_text())
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _valid_rows(rows, count):
    return (isinstance(rows, list) and len(rows) == count
            and all(isinstance(r, dict) and isinstance(r.get("slug"), str) and r["slug"] for r in rows)
            and len({r["slug"] for r in rows}) == count)


def _uploaded_rows(store, gym_id, doc, sha):
    """A different version may be live, or a course may not ship in this image.
    Upload saves its immutable catalog before validation. Only retain list fields.
    """
    bundle = doc["bundle"]
    if (not re.fullmatch("[0-9a-f]{64}", sha) or not isinstance(doc.get("version"), int)
            or bundle.get("key") != bundle_key(gym_id, sha)
            or bundle.get("version") != doc.get("version")):
        return None
    cache = _entry(store).setdefault("browse", {})
    key = (sha, doc.get("version"), doc.get("problems"))
    cached = cache.get(gym_id)
    if cached and cached[0] == key and time.monotonic() < cached[1]:
        return cached[2]

    rows = None
    try:
        raw = open_blobs().get(gymversions.catalog_key(gym_id, sha), timeout=3)
        data = json.loads(raw)
        if isinstance(data, dict) and _valid_rows(data.get("problems"), doc.get("problems")):
            rows = browse_rows(data["problems"])
    except (Exception, SystemExit) as exc:
        # open_blobs raises SystemExit for unconfigured storage on standalone boards.
        # A missing or unreadable object must not break navigation.
        logging.getLogger(__name__).warning("Using live exercise list for %s (%s)", gym_id, type(exc).__name__)
    # Briefly remember failures too, so a broken object does not delay every visit.
    cache[gym_id] = (key, time.monotonic() + (PROBLEMS_SECONDS if rows is not None else GYMS_SECONDS), rows)
    return rows


def browse(store, gym_id, doc, *, published_only=False):
    """Call after checking visibility on the current board. Never infer availability from the image."""
    if doc.get("source") == "bundle":
        folder = os.environ.get("GYMHUB_COURSES_DIR")
        entry = _packed(folder).get(gym_id) if folder else None
        sha = (doc.get("bundle") or {}).get("sha")
        if isinstance(sha, str) and sha:
            if (isinstance(entry, dict) and entry.get("sha") == sha
                    and _valid_rows(entry.get("problems"), doc.get("problems"))):
                return browse_rows(entry["problems"])
            rows = _uploaded_rows(store, gym_id, doc, sha)
            if rows is not None:
                return [dict(row) for row in rows]
    if published_only:
        # The live collection can contain rows from a publish still in progress.
        # Unlike the immutable catalogs above it must be filtered by version.
        return browse_rows(p for _, p in store.where("problems", "gym", gym_id)
                           if p.get("version") == doc["version"])
    return browse_rows(p for _, p in problems(store, gym_id))


class Watched:
    """The board's store: writes to a gym or an exercise through it drop just that part of the cache."""

    def __init__(self, inner):
        self.inner = inner
        self._work_lock = threading.Lock()
        self.task_list_lock = threading.Lock()
        self._work_until = 0.0
        self._work_revision = None
        self.catalog_cache: dict = {"gyms": None, "gyms_at": 0.0, "problems": {}}

    def work_revision(self):
        """One bounded cross-instance check for the dispatcher and all idle machines.
        Source writes replace the marker in their transaction. Force a full recovery
        scan every six hours even for out-of-band writes that bypass the store.
        """
        with self._work_lock:
            stamp = time.monotonic()
            if stamp >= self._work_until:
                self._work_revision = (self.inner.get("board_cache", "work") or {}).get("rev")
                self._work_until = stamp + 300
            return self._work_revision, int(stamp // 21600)

    def __getattr__(self, name):
        return getattr(self.inner, name)

    def _wrote(self, collection: str, doc_id: str) -> None:
        if collection == "users":
            with self._work_lock:
                self._work_until = 0.0
        if collection == "env_tasks":
            with self.task_list_lock:
                self.catalog_cache.pop("env_tasks", None)
        if collection not in WATCHED:
            return
        gym_id = doc_id if collection == "gyms" else doc_id.split("__", 1)[0]  # problems/{gym}__{slug}
        with _lock:
            if collection == "gyms":
                self.catalog_cache["gyms"] = None
            self.catalog_cache["problems"].pop(gym_id, None)
            self.catalog_cache.get("browse", {}).pop(gym_id, None)

    def set(self, collection, doc_id, data, merge=False):
        result = self.inner.set(collection, doc_id, data, merge=merge)
        self._wrote(collection, doc_id)
        return result

    def delete(self, collection, doc_id):
        result = self.inner.delete(collection, doc_id)
        self._wrote(collection, doc_id)
        return result

    def delete_older(self, collection, doc_id, gym, version):
        deleted = self.inner.delete_older(collection, doc_id, gym, version)
        if deleted:
            self._wrote(collection, doc_id)
        return deleted

    def claim(self, collection, doc_id, expect, update):
        result = self.inner.claim(collection, doc_id, expect, update)
        self._wrote(collection, doc_id)
        return result

    def transact(self, collection, doc_id, fn):
        result = self.inner.transact(collection, doc_id, fn)
        self._wrote(collection, doc_id)
        return result


def _entry(store) -> dict:
    """The cache kept on the board's store (Watched); a store that is not watched gets none."""
    cache = getattr(store, "catalog_cache", None)
    return cache if cache is not None else {"gyms": None, "gyms_at": 0.0, "problems": {}}


def env_tasks(store) -> list[dict]:
    """Public task pointers only. Look up sessions and passes separately on every request."""
    def fetch():
        rows = [doc for _, doc in store.recent("env_tasks", "order", 500)]
        rows.sort(key=lambda doc: (doc.get("gym", ""), doc.get("order", 0)))
        return rows

    lock = getattr(store, "task_list_lock", None)
    if os.environ.get("GYMHUB_STORE_PREFIX") != "staging-" or lock is None:
        return fetch()

    from gymhub.envtasks.catalog import PUBLISHED_DOC

    # Read the publication marker before the list, so a concurrent deploy invalidates
    # this snapshot. The time bound also covers partial or out-of-band updates.
    with lock:
        marker = store.get("settings", PUBLISHED_DOC) or {}
        cache = _entry(store)
        if not marker.get("sha"):
            cache.pop("env_tasks", None)
            return fetch()
        cached = cache.get("env_tasks")
        if not cached or cached[0] != marker or time.monotonic() >= cached[1]:
            cached = (marker, time.monotonic() + GYMS_SECONDS, fetch())
            cache["env_tasks"] = cached
        return [dict(row) for row in cached[2]]


def gyms(store) -> list[tuple[str, dict]]:
    """Up to MAX_GYMS gyms, most recently updated first, as store.recent("gyms", "updated_at", ...)."""
    entry = _entry(store)
    if entry["gyms"] is None or time.monotonic() - entry["gyms_at"] > GYMS_SECONDS:
        fetched = store.recent("gyms", "updated_at", MAX_GYMS)
        with _lock:
            entry["gyms"], entry["gyms_at"] = fetched, time.monotonic()
    return [(doc_id, dict(doc)) for doc_id, doc in entry["gyms"]]


def gym(store, gym_id: str) -> dict | None:
    """One gym's document, from the cached list when it is there."""
    for doc_id, doc in gyms(store):
        if doc_id == gym_id:
            return doc
    return store.get("gyms", gym_id)


def problems(store, gym_id: str) -> list[tuple[str, dict]]:
    """The gym's exercise documents (store.where("problems", "gym", gym_id))."""
    entry = _entry(store)
    stamp = next((doc.get("updated_at") for doc_id, doc in (entry["gyms"] or []) if doc_id == gym_id), None)
    cached = entry["problems"].get(gym_id)
    if cached is None or cached[1] != stamp or time.monotonic() - cached[0] > PROBLEMS_SECONDS:
        fetched = store.where("problems", "gym", gym_id)
        cached = (time.monotonic(), stamp, fetched)
        with _lock:
            entry["problems"][gym_id] = cached
    return [(doc_id, dict(doc)) for doc_id, doc in cached[2]]
