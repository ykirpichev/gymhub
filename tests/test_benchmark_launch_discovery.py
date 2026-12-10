"""Bounded launch-record discovery (execution-authorization.md "Recovery"), on SQLite and, in CI, Firestore.

Fake providers only (tests/benchmark_fake_provider.py); no real provider, schedule or credential.
Records are synthetic clones of one authorization (the callbacks read only their own document).
"""

import sqlite3

import pytest

from gymhub.envtasks.benchmarks import contracts as c, launch_discovery as d, launches as l
from gymhub.store import Store
from tests.benchmark_fake_provider import ContractProvider, Clock, Timer
from tests.test_benchmark_completion_v2 import S, VD
from tests.test_benchmark_contracts import task  # noqa: F401
from tests.test_benchmark_firestore import backend  # noqa: F401
from tests.test_benchmark_launch_stop import CREATE_BY, FENCED, SCOPE
from tests.test_benchmark_launches import LAUNCHER, PERMITTED, PROVIDER, clone, world  # noqa: F401

PERMIT = {"launcher_id": LAUNCHER, "issued_at": PERMITTED, "create_by": CREATE_BY}


def fenced(at=FENCED, reason="cancelled"):
    return {"permit": PERMIT, "fence": {"reason": reason, "at": at, "permitted": True, "started": False},
            "due_at": at}


class Setup:
    def __init__(self, world):
        self.world, self.store = world, world.store
        self.template = world.prepare()["launch"]  # the world's own record: unpermitted, due at S
        self.clock = Clock(VD - 100)  # provider time: after H, before absolute expiry at VD
        self.fake = ContractProvider(self.clock, scope=SCOPE)
        self.providers = {(PROVIDER, "approved_host"): self.fake}

    def add(self, n, **change):
        job_id, record = clone(self.template, n, **change)
        self.store.set(l.LAUNCHES, job_id, record)
        return job_id

    def launch(self, job_id, at=PERMITTED):
        """A resource the provider accepted for this record's name before create_by."""
        record = l.read(self.store, job_id)
        before, self.clock.t = self.clock.t, at
        self.fake.create(l.request({**record, "fence": None, "stop": None, "due_at": VD}, launcher_id=LAUNCHER,
                                   now=at), timeout_sec=1)
        self.clock.t = before

    def slice(self, at, *, store=None, providers=None, timer=None, **kw):
        return d.run_slice(store or self.store, self.providers if providers is None else providers, at=at,
                           now=lambda: at, clock=timer or Timer(), **kw)


@pytest.fixture
def setup(world):
    return Setup(world)


def test_one_pass_fences_confirms_stops_and_reschedules(setup):
    unpermitted = setup.world.job_id
    expired = setup.add(1, permit=PERMIT, due_at=VD)
    running = setup.add(2, **fenced())
    setup.launch(running)
    quiet = setup.add(3, **fenced(reason="worker_revoked"))
    later = setup.add(4, **fenced(at=VD + 10))
    out = setup.slice(VD, max_items=10)
    assert out["reason"] == "exhausted" and out["continuation"] is None
    counts = out["counts"]
    assert (counts["never_permitted"], counts["confirmed"], counts["stopping"], counts["fenced"]) == (1, 2, 1, 2)
    assert counts["attempted"] == 4 and counts["queries"] == 5
    assert l.read(setup.store, unpermitted)["stop"]["evidence"] == "never_permitted"
    assert l.read(setup.store, expired)["fence"]["reason"] == "expired"
    assert l.read(setup.store, expired)["stop"]["evidence"] == "inventory_complete"
    assert l.read(setup.store, quiet)["stop"]["evidence"] == "inventory_complete"
    assert l.read(setup.store, running)["stop"] is None and setup.fake.running() == []
    assert l.read(setup.store, running)["due_at"] > VD  # rescheduled: it left this pass
    assert l.read(setup.store, later)["due_at"] == VD + 10  # not due, never listed
    assert out["oldest_due_age_sec"] == VD - FENCED and out["overdue"] == [] and out["unproven"] == []
    due = l.read(setup.store, running)["due_at"]
    setup.clock.t = due
    again = setup.slice(due, max_items=10)
    assert again["counts"]["confirmed"] == 2 and again["reason"] == "exhausted"  # running + later
    assert l.read(setup.store, running)["stop"] is not None


def test_item_and_time_limits_keep_a_consistent_cursor(setup):
    setup.store.set(l.LAUNCHES, setup.world.job_id, {**setup.template, "permit": PERMIT, "due_at": VD})
    for n in range(3):
        setup.add(10 + n, **fenced(at=FENCED + n))
    first = setup.slice(VD, max_items=2)
    assert first["reason"] == "item_limit" and first["counts"]["confirmed"] == 2
    cursor = first["continuation"]
    assert cursor["after"]["due"] == FENCED + 1
    # The time budget runs out after the page is read: the fetched item is not processed.
    timer = Timer(step=3)
    stalled = setup.slice(VD, continuation=cursor, timer=timer, max_seconds=5)
    assert stalled["reason"] == "time_limit" and stalled["continuation"] == cursor
    assert stalled["counts"]["attempted"] == 0
    # ... or right before the provider call (less than a whole second left): same cursor.
    timer = Timer(step=2)
    budget = setup.slice(VD, continuation=cursor, timer=timer, max_seconds=5)
    assert budget["reason"] == "time_limit" and budget["continuation"] == cursor
    done = setup.slice(VD, continuation=cursor, max_items=5)
    assert done["reason"] == "exhausted" and done["counts"]["confirmed"] == 2  # third clone, then the world's


class Pages(Store):
    """Replaces the next due pages (a misbehaving backend) and can fail queries with a storage error."""

    def __init__(self, inner):
        self.inner, self.pages, self.errors = inner, [], []

    def get(self, collection, doc_id):
        return self.inner.get(collection, doc_id)

    def transact(self, collection, doc_id, fn):
        return self.inner.transact(collection, doc_id, fn)

    def due_page(self, *args, **kw):
        if self.errors:
            raise self.errors.pop(0)
        page = self.inner.due_page(*args, **kw)
        return self.pages.pop(0)(page) if self.pages else page


def busy():
    exc = sqlite3.OperationalError("database is locked")
    exc.sqlite_errorcode = sqlite3.SQLITE_BUSY
    return exc


def test_corrupt_or_unexpected_pages_stop_for_an_operator_with_the_last_cursor(setup):
    first = setup.add(20, **fenced(at=FENCED))
    second = setup.add(21, **fenced(at=FENCED + 1))
    pages = Pages(setup.store)
    tombstone = {"schema": 1, "kind": l.TOMBSTONE, "job_id": second}
    originals = {job_id: setup.store.get(l.LAUNCHES, job_id) for job_id in (first, second)}
    for name, change in (
            ("tombstone", lambda page: {**page, "items": [(second, tombstone)]}),
            ("corrupt", lambda page: {**page, "items": [(second, {**page["items"][0][1], "extra": 1})]}),
            ("other job", lambda page: {**page, "items": [(first, page["items"][0][1])]}),
            ("beyond cutoff", lambda page: {"items": [(second, {**page["items"][0][1], "due_at": VD + 1})],
                                            "next": {**page["next"], "due": VD + 1}}),
            ("two items", lambda page: {**page, "items": page["items"] * 2}),
            ("cursor mismatch", lambda page: {**page, "next": {**page["next"], "id": first}}),
            ("cursor on empty", lambda page: {"items": [], "next": page["next"]}),
            ("not a page", lambda page: [])):
        for job_id, record in originals.items():
            setup.store.set(l.LAUNCHES, job_id, record)
        pages.pages = [lambda page: page, change]
        with pytest.raises(d.LaunchDiscoveryInterrupted) as caught:
            setup.slice(VD, store=pages, max_items=5)
        report = caught.value.report
        assert report["reason"] == "operator_required", name
        assert report["continuation"]["after"]["id"] in (first, None), name
        assert l.read(setup.store, second)["stop"] is None, name
    # A corrupt stored record found by the query also stops (and is never overwritten).
    stored = {**l.read(setup.store, second), "permit": {**PERMIT, "create_by": CREATE_BY + 1}}
    setup.store.set(l.LAUNCHES, second, stored)
    with pytest.raises(d.LaunchDiscoveryInterrupted):
        setup.slice(VD, max_items=5)
    assert setup.store.get(l.LAUNCHES, second) == stored


def test_storage_interruptions_back_off_and_adapter_errors_interrupt(setup):
    job_id = setup.add(30, **fenced())
    pages = Pages(setup.store)
    state, at = None, VD
    for failures in range(1, d.MAX_FAILURES + 1):
        pages.errors = [busy()]
        out = setup.slice(at, store=pages, continuation=state)
        assert out["reason"] == ("retry_limit" if failures == d.MAX_FAILURES else "storage_unavailable")
        state = out["continuation"]
        assert state["failures"] == failures and state["next_at"] == at + 2 ** failures
        assert state["cutoff"] == VD and state["after"] is None
        if failures < d.MAX_FAILURES:
            assert setup.slice(state["next_at"] - 1, store=pages, continuation=state)["reason"] == "backoff"
        at = state["next_at"]
    assert setup.slice(at, continuation=state)["reason"] == "retry_limit"
    assert l.read(setup.store, job_id)["stop"] is None
    # A success resets the backoff and the same scan continues.
    resumed = setup.slice(at + 2, continuation={**state, "failures": 1, "failed_at": at, "next_at": at + 2})
    assert resumed["reason"] == "exhausted" and l.read(setup.store, job_id)["stop"] is not None
    setup.store.set(l.LAUNCHES, job_id, clone(setup.template, 30, **fenced())[1])

    class Broken(ContractProvider):
        def inventory(self, scope, *, timeout_sec):
            raise RuntimeError("adapter bug")

    with pytest.raises(d.LaunchDiscoveryInterrupted) as caught:
        setup.slice(VD, providers={(PROVIDER, "approved_host"): Broken(setup.clock, scope=SCOPE)})
    assert caught.value.report["continuation"]["after"] is None
    assert l.read(setup.store, job_id)["stop"] is None


def test_missing_adapters_unproven_replies_and_overdue_are_reported(setup):
    blocked = setup.add(40, **fenced())
    overdue_at = FENCED + 86_401
    out = setup.slice(overdue_at, providers={})
    assert out["counts"]["blocked"] == 1 and out["counts"]["never_permitted"] == 1
    assert out["blocked"] == [{"job_id": blocked, "code": "adapter_missing"}]
    assert out["overdue"] == [blocked] and setup.fake.calls == []
    assert l.read(setup.store, blocked)["due_at"] == overdue_at + 3600
    setup.clock.t = overdue_at + 3600
    setup.fake.fail = ["unavailable"]
    out = setup.slice(overdue_at + 3600)
    assert out["unproven"] == [{"job_id": blocked, "code": "unavailable"}] and out["overdue"] == [blocked]


def test_invalid_arguments_and_continuations_fail_before_any_io(setup):
    good = {"schema": 1, "kind": d.KIND, "cutoff": VD, "after": None, "failures": 0, "next_at": 0,
            "failed_at": None}
    for kwargs in (dict(max_items=0), dict(max_items=101), dict(max_seconds=31), dict(max_items=True),
                   dict(continuation={**good, "kind": "benchmark_expiry_scan"}),
                   dict(continuation={**good, "cutoff": VD + 1}), dict(continuation={**good, "failures": 1}),
                   dict(continuation={**good, "after": {"scope": "0" * 64, "due": VD + 1, "id": "x"}}),
                   dict(continuation={**good, "extra": 1})):
        with pytest.raises(c.ContractError):
            setup.slice(VD, store=None, **kwargs)
    for bad in (dict(providers=[]), dict(now=None)):
        with pytest.raises(c.ContractError):
            d.run_slice(setup.store, bad.get("providers", {}), at=VD, now=bad.get("now", lambda: VD))
    assert setup.slice(S - 1)["counts"]["attempted"] == 0  # nothing due before S
