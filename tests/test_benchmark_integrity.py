"""Read-only integrity audit of records the due queries can miss, on SQLite and, in CI, Firestore.

Schema-2 jobs and launch records are synthetic (freeze and admission still refuse schema 2): jobs come
from the expiry fixtures, launch records are clones of the launch world's authorization. Nothing is
repaired, expired, fenced, scheduled or sent to a provider; every audit store here refuses any call
other than `id_page`.
"""
import copy
import json
import sqlite3

import pytest

from gymhub.envtasks.benchmarks import (completion as q, completion_v2 as w, contracts as c, expiry as x,
                                        integrity as i, launches as l)
from gymhub.store import SqliteStore
from tests.benchmark_fake_provider import Timer
from tests.test_benchmark_completion_v2 import VD
from tests.test_benchmark_contracts import task  # noqa: F401
from tests.test_benchmark_expiry import queued, running
from tests.test_benchmark_firestore import backend, completion_job  # noqa: F401
from tests.test_benchmark_launches import clone, world  # noqa: F401

ORDINARY = {"action": "test", "status": "done", "gym": "algo", "requires": {"gpu": False}, "output": "ok"}
PRIVATE = "private-entrant-alice"  # an ID that must never appear in a report


class ReadOnly:
    """Forwards only `id_page` (recording each call's collection and limit); anything else fails."""

    def __init__(self, inner):
        self.inner, self.calls, self.errors, self.pages = inner, [], [], []

    def id_page(self, collection, *, limit, after=None):
        self.calls.append((collection, limit))
        if self.errors:
            raise self.errors.pop(0)
        page = self.inner.id_page(collection, limit=limit, after=after)
        return self.pages.pop(0)(page) if self.pages else page

    def __getattr__(self, name):
        raise AssertionError(f"the integrity audit made a {name} call")


def audit(store, phase, *, at=1_000, max_items=3, page_size=2, limit=50):
    """Slices until the pass is exhausted; returns the reports."""
    reports, state = [], None
    for _ in range(limit):
        reports.append(i.run_slice(store, phase=phase, at=at, continuation=state, max_items=max_items,
                                   page_size=page_size))
        state = reports[-1]["continuation"]
        if reports[-1]["reason"] == "exhausted":
            return reports
    raise AssertionError("integrity pass did not exhaust")


def totals(reports):
    counts = {}
    for report in reports:
        for key, value in report["counts"].items():
            counts[key] = counts.get(key, 0) + value
    return counts, sorted((f["job_id"], f["code"]) for report in reports for f in report["findings"])


def public(report):
    """Everything a caller may log: the report without its private continuation."""
    return json.dumps({key: value for key, value in report.items() if key != "continuation"})


def snapshot(store, collection):
    page, docs = store.id_page(collection, limit=100), {}
    while True:
        docs.update(page["items"])
        if page["next"] is None:
            return docs
        page = store.id_page(collection, limit=100, after=page["next"])


def busy():
    exc = sqlite3.OperationalError("database is locked")
    exc.sqlite_errorcode = sqlite3.SQLITE_BUSY
    return exc


def _without(key):
    def apply(doc):
        del doc[key]
    return apply


# Launch records -------------------------------------------------------------------------------

LAUNCH_TAMPERS = {  # name: (change, code, evades discovery's due query)
    "due-missing": (_without("due_at"), "due_field", True),
    "due-string": (lambda doc: doc.update(due_at=str(doc["due_at"])), "due_field", True),
    "due-null": (lambda doc: doc.update(due_at=None), "due_field", True),
    "due-moved": (lambda doc: doc.update(due_at=doc["due_at"] + 1), "due_field", False),
    "kind-case": (lambda doc: doc.update(kind="Benchmark_launch"), "kind", True),
    "schema-bool": (lambda doc: doc.update(schema=True), "schema", False),
    "schema-float": (lambda doc: doc.update(schema=1.5), "schema", False),
    "schema-2": (lambda doc: doc.update(schema=2), "schema", False),
    "identity": (lambda doc: doc.update(job_id=q.job_id("bs_" + "f" * 64, None)), "identity", False),
    "extra-key": (lambda doc: doc.update(note="private"), "invalid", False),
    "permit": (lambda doc: doc.update(permit={"launcher_id": "x", "issued_at": 0, "create_by": 0}), "invalid", False),
}


def test_launch_records_invisible_to_the_due_query_are_reported_without_writes(world):
    store, template = world.store, world.prepare()["launch"]
    for n in (1, 2):
        store.set(l.LAUNCHES, *clone(template, n))
    tombstone = clone(template, 3)[0]
    store.set(l.LAUNCHES, tombstone, {"schema": 1, "kind": l.TOMBSTONE, "job_id": tombstone})
    expected, evading = [], []
    for n, (name, (change, code, evades)) in enumerate(sorted(LAUNCH_TAMPERS.items()), start=10):
        job_id, record = clone(template, n)
        change(record)
        store.set(l.LAUNCHES, job_id, record)
        expected.append((job_id, code))
        if evades:
            evading.append(job_id)
    for identity in (PRIVATE, "bj_" + "A" * 64, "bj_short"):
        store.set(l.LAUNCHES, identity, copy.deepcopy(template))
    before = snapshot(store, l.LAUNCHES)

    discovered = store.due_page(l.LAUNCHES, {"kind": l.KIND}, "due_at", VD, limit=100)["items"]
    assert not set(evading) & {identity for identity, _ in discovered}  # the gap this audit closes

    reports = audit(ReadOnly(store), "launches")
    counts, findings = totals(reports)
    assert findings == sorted(expected)
    assert (counts["valid"], counts["tombstone"], counts["malformed_id"]) == (3, 1, 3)  # +1: the world's own
    assert counts["invalid"] == len(LAUNCH_TAMPERS) and counts["ambiguous"] == 0
    assert counts["inspected"] == len(before) and all(r["snapshot"] is False for r in reports)
    for report in reports:
        text = public(report)
        assert PRIVATE not in text and "bj_short" not in text and "A" * 64 not in text
        assert "bs_" not in text and "private" not in text and "session" not in text
    assert snapshot(store, l.LAUNCHES) == before


def test_launch_audit_reports_non_objects_on_sqlite(tmp_path):
    store = SqliteStore(tmp_path / "work.db")
    job_id = q.job_id("bs_" + "1" * 64, None)
    store.set(l.LAUNCHES, job_id, ["not", "a", "record"])
    report = i.run_slice(ReadOnly(store), phase="launches", at=1)
    assert report["findings"] == [{"job_id": job_id, "code": "not_object"}] and report["reason"] == "exhausted"


# Jobs -----------------------------------------------------------------------------------------

def _tamper(path, value):
    def apply(doc):
        target = doc
        for key in path[:-1]:
            target = target[key]
        target[path[-1]] = value
    return apply


JOB_TAMPERS = {  # name: (base, change, code, evades the expiry query)
    "status-case": ("queued", _tamper(["status"], "Benchmark_queued"), "status", True),
    "requires": ("queued", _tamper(["requires"], {"benchmark": "completion@3"}), "requires", True),
    "start-by-string": ("queued", _tamper(["grant", "start_by"], "710"), "due_field", True),
    "lease-null-expiry": ("running", _tamper(["lease", "expires_at"], None), "due_field", True),
    "lease-missing": ("running", _tamper(["lease"], None), "due_field", True),
    "schema-3": ("queued", _tamper(["schema"], 3), "schema", False),
    "schema-bool": ("queued", _tamper(["schema"], True), "schema", False),
    "kind": ("queued", _tamper(["kind"], "benchmark_other"), "kind", False),
    "window": ("queued", _tamper(["binding", "window", "start_by"], 713), "invalid", False),
    "identity": ("queued", _tamper(["id"], q.job_id("bs_" + "e" * 64, None)), "identity", False),
}


def test_jobs_audit_validates_benchmark_targets_and_counts_ordinary_jobs(backend, task):
    _, v1, _ = completion_job(backend, task)  # schema 1, running
    good = [queued(backend, "good-q"), running(backend, "good-r")]
    expected, evading = [], []
    for n, (name, (base, change, code, evades)) in enumerate(sorted(JOB_TAMPERS.items())):
        doc = (queued if base == "queued" else running)(backend, f"t-{n}")
        doc = copy.deepcopy(backend.get(q.JOBS, doc["id"]))
        change(doc)
        backend.set(q.JOBS, doc_id := q.job_id(doc["binding"]["session_id"], None), doc)
        expected.append((doc_id, code))
        if evades:
            evading.append(doc_id)
    relabelled = queued(backend, "relabel")
    backend.set(q.JOBS, relabelled["id"], {**backend.get(q.JOBS, v1["id"]), "id": relabelled["id"]})
    expected.append((relabelled["id"], "invalid"))  # schema-1 content under a schema-2 job's ID (binding differs)
    stray = q.job_id("bs_" + "d" * 64, None)
    backend.set(q.JOBS, stray, dict(ORDINARY))  # a benchmark job ID holding an ordinary job
    expected.append((stray, "ambiguous"))
    for n in range(3):
        backend.set(q.JOBS, f"20261210000000-{n:08x}", dict(ORDINARY))
    backend.set(q.JOBS, PRIVATE, {**ORDINARY, "requires": {"benchmark": "completion@2"}})  # ambiguous, not echoed
    backend.set(q.JOBS, "bj_" + PRIVATE, dict(good[0]))  # malformed benchmark ID, not echoed
    before = snapshot(backend, q.JOBS)

    for phase in ("queued", "running"):
        filters, field = x.query(phase)
        found = {identity for identity, _ in backend.due_page(q.JOBS, filters, field, 2**40, limit=100)["items"]}
        assert not set(evading) & found

    reports = audit(ReadOnly(backend), "jobs", max_items=5, page_size=3)
    counts, findings = totals(reports)
    assert findings == sorted(expected)
    assert (counts["valid"], counts["valid_v1"], counts["ordinary"]) == (2, 1, 3)
    assert (counts["malformed_id"], counts["ambiguous"], counts["invalid"]) == (1, 2, len(JOB_TAMPERS) + 1)
    assert counts["inspected"] == len(before)
    for report in reports:
        text = public(report)
        assert PRIVATE not in text and "bs_" not in text and "grant" not in text and "worker" not in text
    assert snapshot(backend, q.JOBS) == before


def test_jobs_audit_classifies_documents_too_broken_to_read(tmp_path, monkeypatch):
    store = SqliteStore(tmp_path / "work.db")
    named = q.job_id("bs_" + "2" * 64, None)
    store.set(q.JOBS, named, "not a document")
    store.set(q.JOBS, "20261210000000-00000000", 7)
    out = i.run_slice(ReadOnly(store), phase="jobs", at=1)
    assert out["findings"] == [{"job_id": named, "code": "not_object"}]
    assert out["counts"]["ambiguous"] == 1 and out["counts"]["ordinary"] == 0

    # A reader that fails in an unexpected way is reported (looked up at call time), not a stall.
    v2 = q.job_id("bs_" + "3" * 64, None)
    store.set(q.JOBS, v2, {"schema": 2, "kind": "benchmark_completion_job", "id": v2})

    def broken(value, identity):
        raise KeyError("private reader detail")
    monkeypatch.setattr(w, "_job", broken)
    out = i.run_slice(ReadOnly(store), phase="jobs", at=1)
    assert {"job_id": v2, "code": "validator_error"} in out["findings"] and "private" not in public(out)


# Bounds, continuation and failures ------------------------------------------------------------

@pytest.fixture
def plain(tmp_path):
    """Ten benchmark-ID launch tombstones (valid records) in ID order."""
    store = SqliteStore(tmp_path / "work.db")
    store.ids = sorted(q.job_id(f"bs_{n:064x}", None) for n in range(10))
    for job_id in store.ids:
        store.set(l.LAUNCHES, job_id, {"schema": 1, "kind": l.TOMBSTONE, "job_id": job_id})
    return store


def test_item_bound_splits_queries_and_a_full_final_page_needs_one_empty_read(plain):
    store = ReadOnly(plain)
    out = i.run_slice(store, phase="launches", at=5, max_items=5, page_size=2)
    assert out["reason"] == "item_limit" and store.calls == [(l.LAUNCHES, 2), (l.LAUNCHES, 2), (l.LAUNCHES, 1)]
    assert out["counts"]["inspected"] == 5 and out["continuation"]["after"]["id"] == plain.ids[4]
    assert out["continuation"]["started_at"] == 5
    rest = i.run_slice(store, phase="launches", at=6, continuation=out["continuation"], max_items=5, page_size=5)
    assert rest["reason"] == "item_limit" and rest["counts"]["inspected"] == 5
    end = i.run_slice(store, phase="launches", at=7, continuation=rest["continuation"])
    assert end["reason"] == "exhausted" and end["counts"] == {**end["counts"], "queries": 1, "inspected": 0}
    assert end["continuation"] is None


def test_insertions_behind_the_cursor_wait_for_the_next_pass_and_deletion_is_survived(plain):
    first = i.run_slice(ReadOnly(plain), phase="launches", at=5, max_items=3)
    behind = q.job_id("bs_" + "a" * 64, None)
    while behind >= first["continuation"]["after"]["id"]:  # pick an ID behind the consumed cursor
        behind = q.job_id("bs_" + behind[3:], None)
    plain.set(l.LAUNCHES, behind, {"schema": 1, "kind": l.KIND, "job_id": behind})  # corrupt
    plain.delete(l.LAUNCHES, first["continuation"]["after"]["id"])
    rest = i.run_slice(ReadOnly(plain), phase="launches", at=6, continuation=first["continuation"], max_items=50)
    assert rest["reason"] == "exhausted" and rest["counts"]["inspected"] == 7 and rest["findings"] == []
    again = i.run_slice(ReadOnly(plain), phase="launches", at=7, max_items=50)
    assert again["findings"] == [{"job_id": behind, "code": "invalid"}] and again["counts"]["inspected"] == 10


def test_cooperative_time_limit_keeps_the_last_consumed_cursor(plain):
    out = i.run_slice(ReadOnly(plain), phase="launches", at=5, clock=Timer(step=5), max_seconds=5)
    assert out["reason"] == "time_limit" and out["counts"]["queries"] == 0 and out["continuation"]["after"] is None
    ticks = iter([0, 0, 5])  # deadline, first query, then out of time before the second
    out = i.run_slice(ReadOnly(plain), phase="launches", at=5, clock=lambda: next(ticks), max_seconds=5,
                      page_size=4)
    assert out["reason"] == "time_limit" and out["counts"]["inspected"] == 4
    assert out["continuation"]["after"]["id"] == plain.ids[3]


def test_transient_failures_back_off_keep_the_cursor_and_stop_at_the_eighth(plain):
    store = ReadOnly(plain)
    first = i.run_slice(store, phase="launches", at=10, max_items=2)
    state, at = first["continuation"], 10
    for failures in range(1, i.MAX_FAILURES + 1):
        store.errors = [busy()]
        out = i.run_slice(store, phase="launches", at=at, continuation=state)
        assert out["reason"] == ("retry_limit" if failures == i.MAX_FAILURES else "storage_unavailable")
        state = out["continuation"]
        assert state["failures"] == failures and state["next_at"] == at + 2 ** failures
        assert state["after"] == first["continuation"]["after"] and state["started_at"] == 10
        if failures < i.MAX_FAILURES:
            calls = len(store.calls)
            waiting = i.run_slice(store, phase="launches", at=state["next_at"] - 1, continuation=state)
            assert waiting["reason"] == "backoff"
            assert len(store.calls) == calls
        at = state["next_at"]
    calls = len(store.calls)
    assert i.run_slice(store, phase="launches", at=at + 999, continuation=state)["reason"] == "retry_limit"
    assert len(store.calls) == calls
    resumed = i.run_slice(store, phase="launches", at=at + 2, max_items=50,
                          continuation={**state, "failures": 1, "failed_at": at, "next_at": at + 2})
    assert resumed["reason"] == "exhausted" and resumed["counts"]["inspected"] == 8


def test_unexpected_failures_and_misbehaving_pages_stop_with_a_redacted_partial_report(plain):
    store = ReadOnly(plain)
    first = i.run_slice(store, phase="launches", at=5, max_items=2, page_size=2)
    cursor = first["continuation"]
    store.errors = [RuntimeError(f"private backend diagnostic {PRIVATE}")]
    with pytest.raises(i.IntegrityInterrupted) as caught:
        i.run_slice(store, phase="launches", at=6, continuation=cursor)
    report = caught.value.report
    assert str(caught.value) == "benchmark integrity audit requires operator attention"
    assert isinstance(caught.value.__cause__, RuntimeError) and "private" not in str(report)
    assert report["reason"] == "operator_required" and report["continuation"] == cursor
    for name, change in (
            ("not a page", lambda page: []),
            ("too many", lambda page: {**page, "items": page["items"] + page["items"][:1]}),
            ("unordered", lambda page: {**page, "items": page["items"][::-1]}),
            ("behind the cursor", lambda page: {"items": [(plain.ids[0], {})] + page["items"][1:],
                                                "next": page["next"]}),
            ("cursor mismatch", lambda page: {**page, "next": {**page["next"], "id": plain.ids[9]}}),
            ("scope change", lambda page: {**page, "next": {**page["next"], "scope": "0" * 64}}),
            ("short page with cursor", lambda page: {**page, "items": page["items"][:1]}),
            ("not an item", lambda page: {**page, "items": [("x",)] + page["items"][1:]})):
        store.pages = [change]
        with pytest.raises(i.IntegrityInterrupted) as caught:
            i.run_slice(store, phase="launches", at=6, continuation=cursor, page_size=2)
        assert caught.value.report["continuation"] == cursor, name
        assert caught.value.report["counts"]["inspected"] == 0, name


def test_unpageable_document_ids_stop_without_echoing_them(tmp_path):
    store = SqliteStore(tmp_path / "work.db")
    store.set(l.LAUNCHES, f"{PRIVATE}/x", {})  # possible only in SQLite
    with pytest.raises(i.IntegrityInterrupted) as caught:
        i.run_slice(ReadOnly(store), phase="launches", at=1)
    assert PRIVATE not in str(caught.value.report) and PRIVATE not in str(caught.value)
    assert caught.value.report["counts"]["inspected"] == 0


def good_state(**change):
    return {"schema": 1, "kind": i.KIND, "phase": "launches", "started_at": 10, "after": None, "failures": 0,
            "next_at": 0, "failed_at": None, **change}


@pytest.mark.parametrize("kwargs", [
    dict(phase="expiry"), dict(phase=None), dict(phase="Jobs"), dict(at=-1), dict(at=True),
    dict(max_items=0), dict(max_items=i.MAX_ITEMS + 1), dict(max_items=True), dict(page_size=0),
    dict(page_size=101), dict(max_seconds=0), dict(max_seconds=31),
    dict(continuation=good_state(phase="jobs")), dict(continuation=good_state(kind=x.KIND)),
    dict(continuation=good_state(started_at=11)), dict(continuation=good_state(failures=1)),
    dict(continuation=good_state(failures=1, next_at=12, failed_at=9)),
    dict(continuation=good_state(failed_at=10)), dict(continuation=good_state(extra=1)),
    dict(continuation=good_state(schema=True)), dict(continuation=good_state(after={"scope": "x", "id": "a"})),
    dict(continuation=good_state(after={"scope": "0" * 64, "id": ""})),
    dict(continuation=good_state(after={"scope": "0" * 64, "id": "a", "due": 1})),
    dict(continuation={"schema": 1, "kind": x.KIND, "phase": "queued", "cutoff": 10, "after": None,
                       "failures": 0, "next_at": 0, "failed_at": None}),
])
def test_invalid_arguments_and_continuations_fail_before_any_io(kwargs):
    args = {"phase": "launches", "at": 10, **kwargs}
    with pytest.raises(c.ContractError):
        i.run_slice(ReadOnly(None), **args)


def test_other_slices_refuse_an_integrity_continuation():
    with pytest.raises(c.ContractError):
        x.run_slice(ReadOnly(None), phase="queued", at=10, continuation=good_state())


def test_report_shape_is_fixed_and_never_claims_a_snapshot(plain):
    out = i.run_slice(ReadOnly(plain), phase="launches", at=5, max_items=50)
    assert set(out) == {"reason", "phase", "snapshot", "continuation", "counts", "findings"}
    assert out["snapshot"] is False and out["reason"] == "exhausted" and out["findings"] == []
    assert set(out["counts"]) == {"queries", "inspected", "valid", "tombstone", "invalid", "malformed_id",
                                  "ambiguous"}
    assert not any(job_id in json.dumps(out) for job_id in plain.ids)
