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
import os
import threading
import time
from functools import lru_cache
from pathlib import Path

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


def browse(store, gym_id, doc):
    """Call after checking visibility on the current board. Never infer availability from the image."""
    folder = os.environ.get("GYMHUB_COURSES_DIR")
    if folder and doc.get("source") == "bundle":
        entry = _packed(folder).get(gym_id)
        sha = (doc.get("bundle") or {}).get("sha")
        if isinstance(entry, dict) and sha and entry.get("sha") == sha:
            rows = entry.get("problems")
            if (isinstance(rows, list) and len(rows) == doc.get("problems")
                    and all(isinstance(row, dict) and row.get("slug") for row in rows)):
                return browse_rows(rows)
    return browse_rows(p for _, p in problems(store, gym_id))


class Watched:
    """The board's store: writes to a gym or an exercise through it drop just that part of the cache."""

    def __init__(self, inner):
        self.inner = inner
        self.catalog_cache: dict = {"gyms": None, "gyms_at": 0.0, "problems": {}}

    def __getattr__(self, name):
        return getattr(self.inner, name)

    def _wrote(self, collection: str, doc_id: str) -> None:
        if collection not in WATCHED:
            return
        gym_id = doc_id if collection == "gyms" else doc_id.split("__", 1)[0]  # problems/{gym}__{slug}
        with _lock:
            if collection == "gyms":
                self.catalog_cache["gyms"] = None
            self.catalog_cache["problems"].pop(gym_id, None)

    def set(self, collection, doc_id, data, merge=False):
        result = self.inner.set(collection, doc_id, data, merge=merge)
        self._wrote(collection, doc_id)
        return result

    def delete(self, collection, doc_id):
        result = self.inner.delete(collection, doc_id)
        self._wrote(collection, doc_id)
        return result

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
