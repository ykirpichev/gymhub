"""Document store shared by the board (Cloud Run) and the runner (your machine).

Two backends with the same small interface:
- FirestoreStore: production. The board uses its service account, the runner uses your
  application-default credentials. Nothing else can reach the database.
- SqliteStore: local development and tests. Board and runner share one file.

Collections (flat, so both backends stay trivial):
  gyms/{gym}                  title, description, langs, order, runner, updated_at
  problems/{gym}__{slug}      statement, hints, starters, current code, metadata
  progress/{gym}              the gym's progress.json
  jobs/{id}                   test | bench | save | reset requests and their output
  runners/{id}                heartbeat and GPU info

Retention: a document with `expire_at` (a datetime) is scratch. Firestore deletes it some time after
that moment through a TTL policy on the collections in EXPIRING (deploy/gcp.sh ttl sets them);
SqliteStore has no TTL, so `delete_expired` does the same when the job sweep runs.
"""

import hashlib
import json
import re
import os
import sqlite3
import threading
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable, Iterable

Doc = dict


def now() -> float:
    return time.time()


def new_id() -> str:
    return time.strftime("%Y%m%d%H%M%S") + "-" + uuid.uuid4().hex[:8]


def problem_id(gym: str, slug: str) -> str:
    return f"{gym}__{slug}"


# Collections whose documents may carry expire_at. deploy/gcp.sh ttl enables Firestore's TTL policy on
# each of them (and on their "staging-" twins); tests/test_retention.py checks the two lists agree.
EXPIRING = ("jobs", "usage", "attempts", "throttle", "registrations", "board_usage", "metrics_active", "plan_runs")


def expires_in(seconds: float) -> datetime:
    """A value for `expire_at`. Firestore's TTL only acts on timestamps, so this is a real datetime
    (UTC), never a float like the other times in the store."""
    return datetime.now(timezone.utc) + timedelta(seconds=seconds)


def _encode(value):
    if isinstance(value, datetime):
        return {"__datetime__": value.astimezone(timezone.utc).isoformat(timespec="microseconds")}
    raise TypeError(f"{type(value).__name__} is not JSON serializable")


def _decode(obj: dict):
    if len(obj) == 1 and "__datetime__" in obj:
        return datetime.fromisoformat(obj["__datetime__"])
    return obj


def _dumps(data) -> str:
    """JSON for SqliteStore. Datetimes come back as datetimes, as Firestore timestamps do."""
    return json.dumps(data, default=_encode)


def _loads(text: str):
    return json.loads(text, object_hook=_decode)


_DUE_FIELD = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*){0,7}\Z")
MAX_DUE_PAGE = 100


def _due_query(collection, filters, due_field, at, limit, after):
    """Small internal query contract; a cursor is scoped to a fixed query/cutoff, not authorization."""
    if not isinstance(collection, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", collection):
        raise ValueError("invalid due-page collection")
    def field(value):
        return isinstance(value, str) and len(value) <= 128 and _DUE_FIELD.fullmatch(value)
    if type(filters) is not dict or not 1 <= len(filters) <= 4 or any(
            not field(key) or type(value) is not str or not 1 <= len(value) <= 128 for key, value in filters.items()):
        raise ValueError("due-page filters must be 1..4 named string equalities")
    if not field(due_field) or due_field in filters or due_field == "__name__" or "__name__" in filters:
        raise ValueError("invalid due-page order field")
    if type(at) is not int or not 0 <= at < 2**63 or type(limit) is not int or not 1 <= limit <= MAX_DUE_PAGE:
        raise ValueError("invalid due-page cutoff or limit")
    scope = hashlib.sha256(json.dumps({"collection": collection, "filters": filters, "field": due_field, "at": at},
                                     sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    if after is not None:
        if type(after) is not dict or set(after) != {"scope", "due", "id"} or after["scope"] != scope:
            raise ValueError("due-page cursor belongs to another query")
        identity = after["id"]
        if (type(after["due"]) is not int or not 0 <= after["due"] <= at or type(identity) is not str
                or not identity or len(identity.encode()) > 1500 or "/" in identity or "\x00" in identity or identity in {".", ".."}):
            raise ValueError("invalid due-page cursor")
    return scope


def _due_result(items, scope, due_field, at, limit):
    if len(items) > limit:
        raise ValueError("store exceeded the due-page limit")
    last = None
    for identity, doc in items:
        value = doc
        for part in due_field.split("."):
            value = value.get(part) if isinstance(value, dict) else None
        if type(value) is not int or not 0 <= value <= at:
            raise ValueError("stored due time is not a supported integer timestamp")
        position = (value, identity)
        if last is not None and position <= last:
            raise ValueError("store returned unordered due work")
        last = position
    # No extra read to determine exhaustion: a full final page may need one empty next read.
    return {"items": items, "next": {"scope": scope, "due": last[0], "id": last[1]} if len(items) == limit else None}


MAX_ID_PAGE = 100


def _page_id(value) -> bool:
    """A document ID this paging API can continue from: no path separator or NUL, not "." or "..",
    and 1..1500 UTF-8 bytes. Lone surrogates are refused; backend restrictions also apply."""
    if type(value) is not str or not value or "/" in value or "\x00" in value or value in {".", ".."}:
        return False
    try:
        return len(value.encode("utf-8")) <= 1500
    except UnicodeEncodeError:
        return False


def _id_query(collection, limit, after):
    """Validate an ID page; the cursor scope binds only the (possibly prefixed) collection."""
    if not isinstance(collection, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", collection):
        raise ValueError("invalid ID-page collection")
    if type(limit) is not int or not 1 <= limit <= MAX_ID_PAGE:
        raise ValueError("invalid ID-page limit")
    scope = hashlib.sha256(json.dumps({"page": "document_id", "collection": collection},
                                      sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    if after is not None:
        if type(after) is not dict or set(after) != {"scope", "id"} or after["scope"] != scope:
            raise ValueError("ID-page cursor belongs to another collection")
        if not _page_id(after["id"]):
            raise ValueError("invalid ID-page cursor")
    return scope


def _id_result(items, scope, limit, after):
    if len(items) > limit:
        raise ValueError("store exceeded the ID-page limit")
    last = None if after is None else after["id"].encode("utf-8")
    for identity, _ in items:
        if not _page_id(identity):
            raise ValueError("store returned a document ID a page cannot continue from")
        key = identity.encode("utf-8")  # Firestore orders document IDs by UTF-8 bytes, as SQLite's BINARY text
        if last is not None and key <= last:
            raise ValueError("store returned unordered document IDs")
        last = key
    return {"items": items, "next": {"scope": scope, "id": items[-1][0]} if len(items) == limit else None}


def change_marker(collection, doc_id, data=None):
    """Replace a derived cache atomically with its source write, including in prefixed stores.
    Last-seen heartbeats must not wake idle workers. Streamed job output needs no wake either.
    """
    # Integrity audits can encounter malformed records. Such values cannot queue work.
    if data is not None and not isinstance(data, dict):
        return None
    for name in ("gyms", "gym_versions", "workers", "users", "settings", "jobs", "hosted_attempts"):
        if not collection.endswith(name):
            continue
        if name == "settings" and doc_id != "activity":
            return None
        if name == "workers" and data and set(data) == {"last_seen"}:
            return None
        if name == "users" and data and not {"role", "status", "email"}.intersection(data):
            return None
        if name == "jobs" and (data or {}).get("status") != "queued":
            return None
        key = "guest" if name in ("gyms", "gym_versions") else "work"
        return collection.removesuffix(name) + "board_cache", key
    return None


def _check_alternatives(alternatives):
    if not 1 <= len(alternatives) <= 30 or not all(alternatives):
        raise ValueError("expected 1 to 30 nonempty filters")


class Store:
    def get(self, collection: str, doc_id: str) -> Doc | None:
        raise NotImplementedError

    def set(self, collection: str, doc_id: str, data: Doc, merge: bool = False) -> None:
        raise NotImplementedError

    def delete(self, collection: str, doc_id: str) -> None:
        raise NotImplementedError

    def where(self, collection: str, field: str, value) -> list[tuple[str, Doc]]:
        """Documents whose `field` equals `value`."""
        raise NotImplementedError

    def count_where(self, collection: str, field: str, value) -> int:
        """Count matches for one equality filter, using a server aggregation where available."""
        return len(self.where(collection, field, value))

    def where_contains(self, collection: str, field: str, value) -> list[tuple[str, Doc]]:
        """Documents whose list `field` holds `value`."""
        raise NotImplementedError

    def recent(self, collection: str, order_field: str, limit: int) -> list[tuple[str, Doc]]:
        """Newest first by `order_field`."""
        raise NotImplementedError

    def where_all(self, collection: str, filters: dict) -> list[tuple[str, Doc]]:
        """Documents matching every `field == value` in `filters`. On Firestore, equality filters on
        several fields need no composite index, and only the matching documents are read (billed)."""
        raise NotImplementedError

    def where_any(self, collection: str, alternatives: list[dict]) -> list[tuple[str, Doc]]:
        """Union of 1–30 nonempty equality filters, with each matching document returned once."""
        raise NotImplementedError

    def recent_where(self, collection: str, field: str, value, order_field: str, limit: int) -> list[tuple[str, Doc]]:
        """The newest `limit` documents whose `field` equals `value`, newest first by `order_field`.
        Firestore needs a composite index (field, order_field desc), created by deploy/gcp.sh; without
        it this reads every match and sorts here, which is correct but costs more."""
        raise NotImplementedError

    def due_page(self, collection: str, filters: dict, due_field: str, at: int, *, limit: int = 20, after=None) -> dict:
        """Read at most `limit` due documents ordered by (integer due time, document ID).

        Equality filters and the cutoff stay fixed across pages. The next cursor survives deletion
        of its document; it is scoped to this query. This is not a snapshot: repeat from the start
        in later passes to discover work inserted or rescheduled before a consumed cursor.
        Firestore requires a matching composite index; missing indexes MUST fail, never scan all.
        """
        raise NotImplementedError

    def id_page(self, collection: str, *, limit: int = 20, after=None) -> dict:
        """Read at most `limit` documents of `collection` in document-ID order, with no filter.

        Nothing about the documents' fields decides whether or where they appear, so a page also
        returns documents whose due, kind, schema or status fields are missing or corrupt (an
        integrity audit's input). The next cursor names the collection (and its prefix) and the last
        returned ID; it survives deletion of that document. `next` is None on a short page; an exactly
        full final page needs one empty next read. Not a snapshot: documents inserted behind a consumed
        cursor are seen only by a later pass from the start. One bounded query per call, no fallback.
        """
        raise NotImplementedError

    def claim(self, collection: str, doc_id: str, expect: Doc, update: Doc) -> bool:
        """Atomically apply `update` if every field in `expect` matches. Return True on success."""
        raise NotImplementedError

    def transact(self, collection: str, doc_id: str, fn: Callable[[Doc | None], Doc]) -> Doc:
        """Read a document (None if absent), write back what `fn` returns, all in one transaction.

        `fn` may run more than once (Firestore retries on contention), so it must not have side effects.
        Whatever it raises aborts the write and propagates. Returns the document that was written.
        """
        raise NotImplementedError

    def delete_older(self, collection: str, doc_id: str, gym: str, version: int) -> bool:
        """Remove a superseded exercise or key only if a newer publication has not replaced it."""
        raise NotImplementedError

    def delete_expired(self, collection: str) -> int:
        """Delete documents whose expire_at has passed; returns how many. Firestore's TTL policy does
        this by itself, so only backends without one do anything here."""
        return 0

    def watch(self, collection: str, field: str, value, callback: Callable[[list[tuple[str, Doc]]], None]):
        """Call `callback` with the matching documents whenever they may have changed. Returns a stop function."""
        raise NotImplementedError

    def watch_doc(self, collection: str, doc_id: str, callback: Callable[[Doc | None], None]):
        """Call `callback` with the document each time it changes (and once at the start). Returns a stop function."""
        raise NotImplementedError


class SqliteStore(Store):
    def __init__(self, path: str | os.PathLike):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        with self._connect() as db:
            db.execute("create table if not exists docs (coll text, id text, data text, primary key (coll, id))")

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.path, timeout=30, isolation_level=None)
        db.execute("pragma journal_mode=wal")
        return db

    def get(self, collection, doc_id):
        with self._connect() as db:
            row = db.execute("select data from docs where coll=? and id=?", (collection, doc_id)).fetchone()
        return _loads(row[0]) if row else None

    @staticmethod
    def _mark(db, collection, doc_id, data=None):
        marker = change_marker(collection, doc_id, data)
        if marker:
            db.execute("insert or replace into docs values (?, ?, ?)", (*marker, _dumps({"rev": uuid.uuid4().hex})))

    def set(self, collection, doc_id, data, merge=False):
        with self._lock, self._connect() as db:
            db.execute("begin immediate")
            self._mark(db, collection, doc_id, data)
            if merge:
                row = db.execute("select data from docs where coll=? and id=?", (collection, doc_id)).fetchone()
                if row:
                    data = {**_loads(row[0]), **data}
            db.execute(
                "insert or replace into docs (coll, id, data) values (?, ?, ?)",
                (collection, doc_id, _dumps(data)),
            )
            db.execute("commit")

    def delete(self, collection, doc_id):
        with self._lock, self._connect() as db:
            db.execute("begin immediate")
            db.execute("delete from docs where coll=? and id=?", (collection, doc_id))
            self._mark(db, collection, doc_id)
            db.execute("commit")

    def delete_older(self, collection, doc_id, gym, version):
        with self._connect() as db:
            return bool(db.execute(
                "delete from docs where coll=? and id=? and json_extract(data, '$.gym')=? "
                "and coalesce(json_extract(data, '$.version'), 0) < ?", (collection, doc_id, gym, version)
            ).rowcount)

    def delete_expired(self, collection):
        cutoff = datetime.now(timezone.utc).isoformat(timespec="microseconds")
        with self._lock, self._connect() as db:
            cursor = db.execute(
                "delete from docs where coll=? and json_extract(data, '$.expire_at.__datetime__') < ?", (collection, cutoff)
            )
            return cursor.rowcount

    def _all(self, collection) -> Iterable[tuple[str, Doc]]:
        with self._connect() as db:
            rows = db.execute("select id, data from docs where coll=?", (collection,)).fetchall()
        return [(row[0], _loads(row[1])) for row in rows]

    def where(self, collection, field, value):
        return [(doc_id, doc) for doc_id, doc in self._all(collection) if doc.get(field) == value]

    def where_contains(self, collection, field, value):
        return [(doc_id, doc) for doc_id, doc in self._all(collection)
                if isinstance(doc.get(field), list) and value in doc[field]]

    def recent(self, collection, order_field, limit):
        docs = sorted(self._all(collection), key=lambda item: item[1].get(order_field, 0), reverse=True)
        return docs[:limit]

    def where_all(self, collection, filters):
        return [(doc_id, doc) for doc_id, doc in self._all(collection)
                if all(doc.get(field) == value for field, value in filters.items())]

    def where_any(self, collection, alternatives):
        _check_alternatives(alternatives)
        return [(key, doc) for key, doc in self._all(collection)
                if any(all(doc.get(k) == v for k, v in filters.items()) for filters in alternatives)]

    def recent_where(self, collection, field, value, order_field, limit):
        docs = sorted(self.where(collection, field, value), key=lambda item: item[1].get(order_field) or 0, reverse=True)
        return docs[:limit]

    def due_page(self, collection, filters, due_field, at, *, limit=20, after=None):
        scope = _due_query(collection, filters, due_field, at, limit, after)
        path = "$." + due_field
        clauses = ["coll=?"]
        params = [collection]
        for key, value in sorted(filters.items()):
            clauses.append("json_extract(data, ?) = ?")
            params.extend(["$." + key, value])
        clauses.extend(["json_extract(data, ?) >= 0", "json_extract(data, ?) <= ?"])
        params.extend([path, path, at])
        if after is not None:
            clauses.append("(json_extract(data, ?) > ? or (json_extract(data, ?) = ? and id > ?))")
            params.extend([path, after["due"], path, after["due"], after["id"]])
        query = "select id, data from docs where " + " and ".join(clauses) + " order by json_extract(data, ?), id limit ?"
        params.extend([path, limit])
        with self._connect() as db:
            rows = db.execute(query, params).fetchall()
        return _due_result([(identity, _loads(data)) for identity, data in rows], scope, due_field, at, limit)

    def id_page(self, collection, *, limit=20, after=None):
        scope = _id_query(collection, limit, after)
        query, params = "select id, data from docs where coll=?", [collection]
        if after is not None:
            query += " and id > ?"
            params.append(after["id"])
        with self._connect() as db:
            rows = db.execute(query + " order by id limit ?", [*params, limit]).fetchall()
        return _id_result([(identity, _loads(data)) for identity, data in rows], scope, limit, after)

    def claim(self, collection, doc_id, expect, update):
        with self._lock, self._connect() as db:
            db.execute("begin immediate")
            row = db.execute("select data from docs where coll=? and id=?", (collection, doc_id)).fetchone()
            if not row:
                db.execute("rollback")
                return False
            doc = _loads(row[0])
            if any(doc.get(key) != value for key, value in expect.items()):
                db.execute("rollback")
                return False
            self._mark(db, collection, doc_id, update)
            doc.update(update)
            db.execute("update docs set data=? where coll=? and id=?", (_dumps(doc), collection, doc_id))
            db.execute("commit")
            return True

    def transact(self, collection, doc_id, fn):
        with self._lock, self._connect() as db:
            db.execute("begin immediate")
            try:
                row = db.execute("select data from docs where coll=? and id=?", (collection, doc_id)).fetchone()
                new = fn(_loads(row[0]) if row else None)
                self._mark(db, collection, doc_id, new)
                db.execute(
                    "insert or replace into docs (coll, id, data) values (?, ?, ?)", (collection, doc_id, _dumps(new))
                )
            except BaseException:
                db.execute("rollback")
                raise
            db.execute("commit")
            return new

    def watch(self, collection, field, value, callback):
        stop = threading.Event()

        def loop():
            while not stop.is_set():
                try:
                    callback(self.where(collection, field, value))
                except Exception as exc:  # keep polling
                    print(f"watch error: {exc}", flush=True)
                stop.wait(0.5)

        threading.Thread(target=loop, daemon=True).start()
        return stop.set


def _poll_doc(store: "Store", collection: str, doc_id: str, callback, interval: float = 0.5):
    stop = threading.Event()

    def loop():
        last = object()
        while not stop.is_set():
            try:
                doc = store.get(collection, doc_id)
                encoded = json.dumps(doc, sort_keys=True, default=str)
                if encoded != last:
                    last = encoded
                    callback(doc)
            except Exception as exc:  # keep watching
                print(f"watch_doc error: {exc}", flush=True)
            stop.wait(interval)

    threading.Thread(target=loop, daemon=True).start()
    return stop.set


SqliteStore.watch_doc = lambda self, collection, doc_id, callback: _poll_doc(self, collection, doc_id, callback)


class FirestoreStore(Store):
    def __init__(self, project: str | None = None, database: str = "(default)"):
        from google.cloud import firestore

        self._firestore = firestore
        self.client = firestore.Client(project=project, database=database)

    def _ref(self, collection, doc_id):
        return self.client.collection(collection).document(doc_id)

    def get(self, collection, doc_id):
        snapshot = self._ref(collection, doc_id).get()
        return snapshot.to_dict() if snapshot.exists else None

    def _mark(self, batch, collection, doc_id, data=None):
        marker = change_marker(collection, doc_id, data)
        if marker:
            batch.set(self._ref(*marker), {"rev": uuid.uuid4().hex})

    def set(self, collection, doc_id, data, merge=False):
        if not change_marker(collection, doc_id, data):
            self._ref(collection, doc_id).set(data, merge=merge)
            return
        batch = self.client.batch()
        batch.set(self._ref(collection, doc_id), data, merge=merge)
        self._mark(batch, collection, doc_id, data)
        batch.commit()

    def delete(self, collection, doc_id):
        if not change_marker(collection, doc_id):
            self._ref(collection, doc_id).delete()
            return
        batch = self.client.batch()
        batch.delete(self._ref(collection, doc_id))
        self._mark(batch, collection, doc_id)
        batch.commit()

    def delete_older(self, collection, doc_id, gym, version):
        ref = self._ref(collection, doc_id)

        @self._firestore.transactional
        def apply(txn):
            row = ref.get(transaction=txn).to_dict() or {}
            if row.get("gym") != gym or (row.get("version") or 0) >= version:
                return False
            txn.delete(ref)
            return True

        return apply(self.client.transaction())

    def where(self, collection, field, value):
        from google.cloud.firestore_v1.base_query import FieldFilter

        query = self.client.collection(collection).where(filter=FieldFilter(field, "==", value))
        return [(snap.id, snap.to_dict()) for snap in query.stream()]

    def count_where(self, collection, field, value):
        from google.cloud.firestore_v1.base_query import FieldFilter

        query = self.client.collection(collection).where(filter=FieldFilter(field, "==", value))
        return query.count().get()[0][0].value

    def where_contains(self, collection, field, value):
        from google.cloud.firestore_v1.base_query import FieldFilter

        query = self.client.collection(collection).where(filter=FieldFilter(field, "array_contains", value))
        return [(snap.id, snap.to_dict()) for snap in query.stream()]

    def recent(self, collection, order_field, limit):
        query = (
            self.client.collection(collection)
            .order_by(order_field, direction=self._firestore.Query.DESCENDING)
            .limit(limit)
        )
        return [(snap.id, snap.to_dict()) for snap in query.stream()]

    def where_all(self, collection, filters):
        from google.cloud.firestore_v1.base_query import FieldFilter

        query = self.client.collection(collection)
        for field, value in filters.items():
            query = query.where(filter=FieldFilter(field, "==", value))
        return [(snap.id, snap.to_dict()) for snap in query.stream()]

    def where_any(self, collection, alternatives):
        from google.cloud.firestore_v1.base_query import And, FieldFilter, Or

        _check_alternatives(alternatives)
        groups = [And([FieldFilter(field, "==", value) for field, value in filters.items()])
                  for filters in alternatives]
        query = self.client.collection(collection).where(filter=Or(groups))
        return [(snap.id, snap.to_dict()) for snap in query.stream()]

    def recent_where(self, collection, field, value, order_field, limit):
        from google.api_core.exceptions import FailedPrecondition
        from google.cloud.firestore_v1.base_query import FieldFilter

        query = (
            self.client.collection(collection)
            .where(filter=FieldFilter(field, "==", value))
            .order_by(order_field, direction=self._firestore.Query.DESCENDING)
            .limit(limit)
        )
        try:
            return [(snap.id, snap.to_dict()) for snap in query.stream()]
        except FailedPrecondition:  # the composite index is missing (or still building)
            docs = sorted(self.where(collection, field, value), key=lambda item: item[1].get(order_field) or 0, reverse=True)
            return docs[:limit]

    def due_page(self, collection, filters, due_field, at, *, limit=20, after=None):
        from google.cloud.firestore_v1.base_query import FieldFilter

        scope = _due_query(collection, filters, due_field, at, limit, after)
        query = self.client.collection(collection)
        for key, value in sorted(filters.items()):
            query = query.where(filter=FieldFilter(key, "==", value))
        query = (query.where(filter=FieldFilter(due_field, ">=", 0))
                 .where(filter=FieldFilter(due_field, "<=", at))
                 .order_by(due_field).order_by("__name__").limit(limit))
        if after is not None:
            query = query.start_after([after["due"], self._ref(collection, after["id"])])
        # Deliberately no FailedPrecondition fallback: an absent index is an operational failure.
        items = [(snap.id, snap.to_dict()) for snap in query.stream()]
        return _due_result(items, scope, due_field, at, limit)

    def id_page(self, collection, *, limit=20, after=None):
        scope = _id_query(collection, limit, after)
        query = self.client.collection(collection).order_by("__name__")  # single-field: no composite index
        if after is not None:
            query = query.start_after([self._ref(collection, after["id"])])
        items = [(snap.id, snap.to_dict()) for snap in query.limit(limit).stream()]
        return _id_result(items, scope, limit, after)

    def claim(self, collection, doc_id, expect, update):
        ref = self._ref(collection, doc_id)
        transaction = self.client.transaction()

        @self._firestore.transactional
        def apply(txn) -> bool:
            snapshot = ref.get(transaction=txn)
            if not snapshot.exists:
                return False
            doc = snapshot.to_dict()
            if any(doc.get(key) != value for key, value in expect.items()):
                return False
            txn.update(ref, update)
            self._mark(txn, collection, doc_id, update)
            return True

        return apply(transaction)

    def transact(self, collection, doc_id, fn):
        ref = self._ref(collection, doc_id)

        @self._firestore.transactional
        def apply(txn):
            snapshot = ref.get(transaction=txn)
            new = fn(snapshot.to_dict() if snapshot.exists else None)
            txn.set(ref, new)
            self._mark(txn, collection, doc_id, new)
            return new

        return apply(self.client.transaction())

    def watch(self, collection, field, value, callback):
        from google.cloud.firestore_v1.base_query import FieldFilter

        query = self.client.collection(collection).where(filter=FieldFilter(field, "==", value))

        def on_snapshot(snapshots, _changes, _read_time):
            callback([(snap.id, snap.to_dict()) for snap in snapshots])

        watch = query.on_snapshot(on_snapshot)
        return watch.unsubscribe

    def watch_doc(self, collection, doc_id, callback):
        def on_snapshot(snapshots, _changes, _read_time):
            snapshot = snapshots[0] if snapshots else None
            callback(snapshot.to_dict() if snapshot is not None and snapshot.exists else None)

        watch = self._ref(collection, doc_id).on_snapshot(on_snapshot)
        return watch.unsubscribe


class PrefixedStore(Store):
    """Every collection name gets a prefix, so staging (``staging-jobs``, ...) shares the production
    database without seeing its data: Firestore's free tier covers only the default database."""

    def __init__(self, inner: Store, prefix: str):
        self.inner, self.prefix = inner, prefix

    def get(self, collection, doc_id):
        return self.inner.get(self.prefix + collection, doc_id)

    def set(self, collection, doc_id, data, merge=False):
        return self.inner.set(self.prefix + collection, doc_id, data, merge=merge)

    def delete(self, collection, doc_id):
        return self.inner.delete(self.prefix + collection, doc_id)

    def delete_older(self, collection, doc_id, gym, version):
        return self.inner.delete_older(self.prefix + collection, doc_id, gym, version)

    def where(self, collection, field, value):
        return self.inner.where(self.prefix + collection, field, value)

    def count_where(self, collection, field, value):
        return self.inner.count_where(self.prefix + collection, field, value)

    def where_contains(self, collection, field, value):
        return self.inner.where_contains(self.prefix + collection, field, value)

    def recent(self, collection, order_field, limit):
        return self.inner.recent(self.prefix + collection, order_field, limit)

    def where_all(self, collection, filters):
        return self.inner.where_all(self.prefix + collection, filters)

    def where_any(self, collection, alternatives):
        return self.inner.where_any(self.prefix + collection, alternatives)

    def recent_where(self, collection, field, value, order_field, limit):
        return self.inner.recent_where(self.prefix + collection, field, value, order_field, limit)

    def due_page(self, collection, filters, due_field, at, *, limit=20, after=None):
        return self.inner.due_page(self.prefix + collection, filters, due_field, at, limit=limit, after=after)

    def id_page(self, collection, *, limit=20, after=None):
        return self.inner.id_page(self.prefix + collection, limit=limit, after=after)

    def claim(self, collection, doc_id, expect, update):
        return self.inner.claim(self.prefix + collection, doc_id, expect, update)

    def transact(self, collection, doc_id, fn):
        return self.inner.transact(self.prefix + collection, doc_id, fn)

    def delete_expired(self, collection):
        return self.inner.delete_expired(self.prefix + collection)

    def watch(self, collection, field, value, callback):
        return self.inner.watch(self.prefix + collection, field, value, callback)

    def watch_doc(self, collection, doc_id, callback):
        return self.inner.watch_doc(self.prefix + collection, doc_id, callback)


def open_store() -> Store:
    """GYMHUB_STORE=sqlite:/path/to/file.db or firestore[:project]. Default: firestore.
    GYMHUB_STORE_PREFIX (for example "staging-") is put in front of every collection name."""
    spec = os.environ.get("GYMHUB_STORE", "firestore")
    if spec.startswith("sqlite:"):
        store: Store = SqliteStore(spec.removeprefix("sqlite:"))
    elif spec.startswith("firestore"):
        project = spec.partition(":")[2] or os.environ.get("GOOGLE_CLOUD_PROJECT") or None
        store = FirestoreStore(project=project)
    else:
        raise SystemExit(f"Unknown GYMHUB_STORE {spec!r}")
    prefix = os.environ.get("GYMHUB_STORE_PREFIX", "")
    if prefix and not all(ch.isalnum() or ch in "-_" for ch in prefix):
        raise SystemExit(f"GYMHUB_STORE_PREFIX may only hold letters, digits, - and _, not {prefix!r}")
    return PrefixedStore(store, prefix) if prefix else store
