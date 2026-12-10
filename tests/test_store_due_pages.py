"""Bounded recovery queries, stable tie cursors and explicit missing-index failure."""
import copy

import pytest

from gymhub.store import FirestoreStore, PrefixedStore, SqliteStore

FILTERS = {"status": "benchmark_finishing", "publication.state": "pending"}
FIELD = "publication.next_at"


def seed(store):
    for identity, due in [("a", 1), ("b", 1), ("c", 2), ("d", 2), ("e", 3), ("future", 99)]:
        store.set("jobs", identity, {"status": "benchmark_finishing", "publication": {"state": "pending", "next_at": due}})
    store.set("jobs", "wrong-state", {"status": "running", "publication": {"state": "pending", "next_at": 1}})
    store.set("jobs", "blocked", {"status": "benchmark_finishing", "publication": {"state": "conflict", "next_at": 1}})
    store.set("other", "foreign", {"status": "benchmark_finishing", "publication": {"state": "pending", "next_at": 1}})


def page(store, **kw):
    return store.due_page("jobs", FILTERS, FIELD, 3, **{"limit": 2, **kw})


def exercise_pages(store):
    seed(store)
    first = page(store)
    assert [i for i, _ in first["items"]] == ["a", "b"]
    before = copy.deepcopy(first["next"])
    store.delete("jobs", "b")  # cursor is a tuple of values, not a snapshot that must still exist
    second = page(store, after=first["next"])
    assert first["next"] == before
    assert [i for i, _ in second["items"]] == ["c", "d"]
    third = page(store, after=second["next"])
    assert [i for i, _ in third["items"]] == ["e"] and third["next"] is None
    assert page(store, limit=1)["next"] is not None
    with pytest.raises(ValueError, match="another query"):
        store.due_page("jobs", FILTERS, FIELD, 4, limit=2, after=first["next"])
    return first


def test_sqlite_pages_never_materialize_an_entire_collection(tmp_path, monkeypatch):
    store = SqliteStore(tmp_path / "work.db")
    monkeypatch.setattr(store, "_all", lambda *a: pytest.fail("unbounded collection read"))
    exercise_pages(store)


def test_exactly_full_final_page_uses_one_empty_page_for_exhaustion(tmp_path):
    store = SqliteStore(tmp_path / "work.db")
    seed(store)
    full = page(store, limit=5)
    assert len(full["items"]) == 5 and full["next"] is not None
    assert page(store, limit=5, after=full["next"]) == {"items": [], "next": None}


def test_prefixes_scope_queries_and_cursors(tmp_path):
    inner = SqliteStore(tmp_path / "work.db")
    first, second = PrefixedStore(inner, "first-"), PrefixedStore(inner, "second-")
    seed(first)
    seed(second)
    initial = page(first)
    with pytest.raises(ValueError, match="another query"):
        page(second, after=initial["next"])
    assert page(inner)["items"] == []
    first.delete("jobs", "a")
    assert page(second)["items"][0][0] == "a"


def test_new_work_before_a_consumed_cursor_is_found_on_a_fresh_pass(tmp_path):
    store = SqliteStore(tmp_path / "work.db")
    seed(store)
    first = page(store)
    store.set("jobs", "aa", {"status": "benchmark_finishing", "publication": {"state": "pending", "next_at": 1}})
    assert [i for i, _ in page(store, after=first["next"])["items"]] == ["c", "d"]
    assert [i for i, _ in page(store)["items"]] == ["a", "aa"]


@pytest.mark.parametrize("change", [
    {"limit": 0}, {"limit": 101}, {"limit": True}, {"at": -1}, {"at": 2**63}, {"at": True},
    {"collection": "../jobs"}, {"filters": {}}, {"filters": {"status": None}}, {"filters": {"status": True}},
    {"filters": {"x' OR 1=1": "x"}}, {"filters": {"a": "x" * 129}},
    {"due_field": "publication[0]"}, {"due_field": "status"}, {"due_field": "__name__"},
    {"after": {}}, {"after": {"scope": "x", "due": 1, "id": "a"}},
])
def test_invalid_queries_fail_before_reading_storage(tmp_path, monkeypatch, change):
    store = SqliteStore(tmp_path / "work.db")
    monkeypatch.setattr(store, "_connect", lambda: pytest.fail("invalid query reached storage"))
    args = {"collection": "jobs", "filters": FILTERS, "due_field": FIELD, "at": 3, "limit": 2, **change}
    with pytest.raises(ValueError):
        store.due_page(**args)


def test_missing_firestore_index_never_falls_back_to_an_unbounded_read():
    errors = pytest.importorskip("google.api_core.exceptions")
    class Query:
        def __init__(self):
            self.calls = []
        def where(self, *, filter):
            self.calls.append((filter.field_path, filter.op_string, filter.value))
            return self
        def order_by(self, name):
            self.calls.append(("order", name))
            return self
        def limit(self, count):
            assert count == 2
            self.calls.append(("limit", count))
            return self
        def stream(self):
            raise errors.FailedPrecondition("index required")
    query = Query()
    class Client:
        def collection(self, name):
            assert name == "jobs"
            return query
    store = object.__new__(FirestoreStore)
    store.client = Client()
    with pytest.raises(errors.FailedPrecondition):
        page(store)
    assert query.calls == [("publication.state", "==", "pending"), ("status", "==", "benchmark_finishing"),
                           (FIELD, ">=", 0), (FIELD, "<=", 3), ("order", FIELD), ("order", "__name__"), ("limit", 2)]


@pytest.mark.parametrize("change", [{"id": "../x"}, {"id": ""}, {"id": "."}, {"id": "x" * 1501},
                                    {"due": True}, {"due": 4}, {"due": -1}])
def test_malformed_matching_scope_cursor_fails_before_storage(tmp_path, monkeypatch, change):
    store = SqliteStore(tmp_path / "work.db")
    seed(store)
    cursor = {**page(store)["next"], **change}
    monkeypatch.setattr(store, "_connect", lambda: pytest.fail("invalid cursor reached storage"))
    with pytest.raises(ValueError):
        page(store, after=cursor)
