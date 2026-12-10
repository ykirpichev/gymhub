"""Bounded document-ID pages: no filter, stable collection-scoped cursors, explicit bounds, no fallback.

`exercise_id_pages` also runs on the loopback Firestore emulator (tests/test_benchmark_firestore.py).
"""
import copy

import pytest

from gymhub.store import MAX_ID_PAGE, FirestoreStore, PrefixedStore, SqliteStore

# Documents a due-field, kind, schema or status query would skip; an ID page returns them verbatim.
DOCS = {
    "e": {"kind": "benchmark_launch", "due_at": 5},
    "c": {"kind": "benchmark_launch"},  # due field missing
    "a": {"kind": "benchmark_launch", "due_at": "5"},  # due field of the wrong type
    "d": {"kind": None, "schema": True, "due_at": True},  # bools where ints belong
    "b": {"status": "Benchmark_queued", "requires": {"benchmark": 2}, "nested": {"due": None}},
    "é": {},  # an empty document, non-ASCII ID (UTF-8 C3 A9 sorts after ASCII on both backends)
}


def seed(store):
    for identity, doc in DOCS.items():  # inserted out of ID order
        store.set("jobs", identity, doc)
    store.set("other", "aa", {"kind": "benchmark_launch", "due_at": 1})  # another collection


def ids(page):
    return [identity for identity, _ in page["items"]]


def exercise_id_pages(store):
    seed(store)
    first = store.id_page("jobs", limit=2)
    assert ids(first) == ["a", "b"] and dict(first["items"]) == {key: DOCS[key] for key in "ab"}
    assert set(first["next"]) == {"scope", "id"} and first["next"]["id"] == "b"
    before = copy.deepcopy(first["next"])
    store.delete("jobs", "b")  # the cursor is a value, not a document that must still exist
    store.set("jobs", "aa", {"kind": "benchmark_launch", "due_at": 1})  # inserted behind the cursor
    store.set("jobs", "f", {"late": True})  # inserted ahead of the cursor
    second = store.id_page("jobs", limit=3, after=first["next"])
    assert first["next"] == before and ids(second) == ["c", "d", "e"]
    third = store.id_page("jobs", limit=3, after=second["next"])
    assert ids(third) == ["f", "é"] and third["next"] is None and third["items"][1][1] == {}
    # An exactly full final page needs one empty read to show exhaustion.
    full = store.id_page("jobs", limit=2, after=second["next"])
    assert ids(full) == ["f", "é"] and store.id_page("jobs", limit=2, after=full["next"]) == {"items": [], "next": None}
    # Not a snapshot: only a fresh pass sees the insertion behind the consumed cursor.
    assert ids(store.id_page("jobs", limit=3)) == ["a", "aa", "c"]
    assert ids(store.id_page("jobs", limit=1)) == ["a"]
    with pytest.raises(ValueError, match="another collection"):
        store.id_page("other", limit=2, after=first["next"])
    assert ids(store.id_page("other", limit=MAX_ID_PAGE)) == ["aa"]
    return first


def test_sqlite_id_pages_never_materialize_an_entire_collection(tmp_path, monkeypatch):
    store = SqliteStore(tmp_path / "work.db")
    monkeypatch.setattr(store, "_all", lambda *a: pytest.fail("unbounded collection read"))
    monkeypatch.setattr(store, "where_all", lambda *a: pytest.fail("unbounded collection read"))
    exercise_id_pages(store)


def test_sqlite_orders_ids_by_utf8_bytes(tmp_path):
    store = SqliteStore(tmp_path / "work.db")
    order = ["Z", "a", "é", "", "\U0001f600"]  # code-point order == UTF-8 byte order
    for identity in reversed(order):
        store.set("jobs", identity, {})
    assert ids(store.id_page("jobs", limit=10)) == order
    page, seen = store.id_page("jobs", limit=1), []
    while True:
        seen += ids(page)
        if page["next"] is None:
            break
        page = store.id_page("jobs", limit=1, after=page["next"])
    assert seen == order


def test_prefixes_scope_id_pages_and_cursors(tmp_path):
    inner = SqliteStore(tmp_path / "work.db")
    first, second = PrefixedStore(inner, "first-"), PrefixedStore(inner, "second-")
    seed(first)
    second.set("jobs", "z", {})
    initial = first.id_page("jobs", limit=1)
    with pytest.raises(ValueError, match="another collection"):
        second.id_page("jobs", limit=1, after=initial["next"])
    with pytest.raises(ValueError, match="another collection"):
        inner.id_page("jobs", limit=1, after=initial["next"])
    assert inner.id_page("jobs", limit=5)["items"] == [] and ids(second.id_page("jobs", limit=5)) == ["z"]
    assert ids(first.id_page("jobs", limit=1, after=initial["next"])) == ["b"]


def test_due_and_id_cursors_are_not_interchangeable(tmp_path):
    store = SqliteStore(tmp_path / "work.db")
    store.set("jobs", "a", {"status": "s", "due": 1})
    store.set("jobs", "b", {"status": "s", "due": 1})
    due = store.due_page("jobs", {"status": "s"}, "due", 5, limit=1)
    with pytest.raises(ValueError):
        store.id_page("jobs", limit=1, after=due["next"])
    by_id = store.id_page("jobs", limit=1)
    with pytest.raises(ValueError):
        store.due_page("jobs", {"status": "s"}, "due", 5, limit=1, after=by_id["next"])


def valid_cursor(tmp_path):
    store = SqliteStore(tmp_path / "work.db")
    seed(store)
    return store, store.id_page("jobs", limit=1)["next"]


@pytest.mark.parametrize("change", [
    {"collection": "../jobs"}, {"collection": ""}, {"collection": "x" * 129}, {"collection": None},
    {"limit": 0}, {"limit": MAX_ID_PAGE + 1}, {"limit": True}, {"limit": 2.0}, {"limit": None},
    {"after": {}}, {"after": "a"}, {"after": {"scope": "x", "id": "a"}},
    {"after": "extra"}, {"after": "id:"}, {"after": "id:../x"}, {"after": "id:."}, {"after": "id:.."},
    {"after": "id:a\x00"}, {"after": "id:" + "x" * 1501}, {"after": "id:\ud800"}, {"after": "id:None"},
])
def test_invalid_id_pages_fail_before_reading_storage(tmp_path, monkeypatch, change):
    store, cursor = valid_cursor(tmp_path)
    args = {"collection": "jobs", "limit": 2, **change}
    if args.get("after") == "extra":
        args["after"] = {**cursor, "extra": 1}
    elif isinstance(args.get("after"), str) and args["after"].startswith("id:"):
        value = args["after"][3:]
        args["after"] = {**cursor, "id": None if value == "None" else value}
    monkeypatch.setattr(store, "_connect", lambda: pytest.fail("invalid page reached storage"))
    collection = args.pop("collection")
    with pytest.raises(ValueError):
        store.id_page(collection, **args)


def test_ids_a_page_cannot_continue_from_stop_instead_of_stalling_silently(tmp_path):
    store = SqliteStore(tmp_path / "work.db")
    store.set("jobs", "a", {})
    store.set("jobs", "a/b", {})  # only SQLite can hold this; Firestore document IDs cannot
    with pytest.raises(ValueError, match="cannot continue") as caught:
        store.id_page("jobs", limit=5)
    assert "a/b" not in str(caught.value)
    assert ids(store.id_page("jobs", limit=1)) == ["a"]


class FakeQuery:
    """Records the Firestore query an ID page builds; `results` are (id, dict) pairs to stream."""

    def __init__(self, results=(), error=None):
        self.calls, self.results, self.error = [], list(results), error

    def where(self, *args, **kw):
        pytest.fail("an ID page must not filter")

    def order_by(self, field, **kw):
        assert not kw, "ascending document-ID order only"
        self.calls.append(("order", field))
        return self

    def start_after(self, values):
        self.calls.append(("start_after", [(ref.collection, ref.id) for ref in values]))
        return self

    def limit(self, count):
        self.calls.append(("limit", count))
        return self

    def stream(self):
        if self.error is not None:
            raise self.error
        for identity, doc in self.results:
            yield type("Snap", (), {"id": identity, "to_dict": lambda self, doc=doc: doc})()

    def document(self, identity):
        return type("Ref", (), {"collection": self.name, "id": identity})()


def fake_firestore(query, name="jobs"):
    query.name = name

    class Client:
        def collection(self, collection):
            assert collection == name
            return query

    store = object.__new__(FirestoreStore)
    store.client = Client()
    return store


def test_firestore_id_page_query_shape_is_name_order_cursor_and_limit():
    query = FakeQuery([("a", {}), ("b", {"x": 1})])
    store = fake_firestore(query)
    first = store.id_page("jobs", limit=2)
    assert query.calls == [("order", "__name__"), ("limit", 2)]
    query.calls, query.results = [], [("c", {})]
    assert ids(store.id_page("jobs", limit=2, after=first["next"])) == ["c"]
    assert query.calls == [("order", "__name__"), ("start_after", [("jobs", "b")]), ("limit", 2)]


@pytest.mark.parametrize("results, after", [
    ([("a", {}), ("b", {}), ("c", {})], None),  # more than the limit
    ([("b", {}), ("a", {})], None),  # out of order
    ([("a", {}), ("a", {})], None),  # repeated
    ([("a", {})], "b"),  # not after the cursor
    ([("a/b", {})], None),  # an ID no cursor can hold
])
def test_misbehaving_firestore_results_fail_closed(results, after):
    store = fake_firestore(FakeQuery(results))
    cursor = None
    if after is not None:
        seed_store = fake_firestore(FakeQuery([(after, {})]))
        cursor = seed_store.id_page("jobs", limit=1)["next"]
    with pytest.raises(ValueError):
        store.id_page("jobs", limit=2, after=cursor)


def test_firestore_id_page_errors_propagate_without_fallback():
    errors = pytest.importorskip("google.api_core.exceptions")
    query = FakeQuery(error=errors.FailedPrecondition("private backend diagnostic"))
    with pytest.raises(errors.FailedPrecondition):
        fake_firestore(query).id_page("jobs", limit=3)
    assert query.calls == [("order", "__name__"), ("limit", 3)]
