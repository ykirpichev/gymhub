"""Bounded expiry discovery of unfinished schema-2 completion jobs (queued at S, running at lease expiry).

Schema-2 jobs are synthetic: freeze and admission still refuse schema 2, so the frozen v2 edition,
admission, intent and receipt come from the test-only fixtures in tests/test_benchmark_budgets_v2.py
(admitted at 100, D = 160, Q = 600, V = 1800: a receipt at t gives S = t + 600). Nothing here
admits a real v2 edition, starts a verifier, schedules anything or calls a provider.
"""
import json
from pathlib import Path

import pytest
from google.api_core.exceptions import FailedPrecondition, ServiceUnavailable

from gymhub.envtasks.benchmarks import (admission as a, budgets_v2 as v, completion as q, completion_v2 as w,
                                        contracts as c, editions as e, expiry as x, persistence as p, recovery as rec)
from tests.test_benchmark_budgets_v2 import receive, seed
from tests.test_benchmark_completion import start as start_v1
from tests.test_benchmark_results import arena  # noqa: F401

TASK = Path(__file__).parent / "fixtures/benchmarks/task-v1.json"
REPORT = {"schema": 1, "kind": "benchmark_completion_delivery", "outcome": {"status": "passed", "reward": None},
          "evidence_digest": "sha256:" + "e" * 64}


def queued(store, edition, *, received=110):
    """A queued schema-2 job with S = received + 600."""
    seeded = seed(store, json.loads(TASK.read_text()), starts_at=50, bound_at=100, ends_at=200, wall=60,
                  edition=edition)
    receive(store, seeded, received)
    held = v.hold_verification(store, seeded["sid"], envelope_micro_usd=0, at=received + 1)
    doc = w.create(store, seeded["ledger_id"], seeded["reservation_id"], at=received + 1, authorization={
        "worker_id": "worker", "destination_id": "approved_host", "deployment_digest": "sha256:" + "a" * 64,
        "artifact_ref": "scoped_blob", "hold_id": held["hold_id"], "expires_at": held["expires_at"]})
    assert doc["grant"]["start_by"] == received + 600
    return doc


def running(store, edition, *, received=110, lease_sec=60):
    """A running schema-2 job whose lease expires at received + 2 + lease_sec."""
    doc = queued(store, edition, received=received)
    return w.start(store, doc["id"], worker_id="worker", grant_id=doc["grant"]["id"], lease_id="lease",
                   at=received + 2, lease_sec=lease_sec)


def renew(store, doc, at, lease_sec=60):
    return w.renew(store, doc["id"], worker_id="worker", grant_id=doc["grant"]["id"], lease_id="lease", at=at,
                   lease_sec=lease_sec)


def accept(store, doc, at):
    return w.accept(store, doc["id"], {**REPORT, "grant_id": doc["grant"]["id"]}, worker_id="worker",
                    lease_id="lease", at=at)


def status(store, doc):
    return store.get(q.JOBS, doc["id"])["status"]


def budget(store, doc):
    return store.get(v.BUDGETS, doc["binding"]["session_id"])


def slices(store, phase, at, *, max_items=1, state=None, limit=10):
    out = []
    for _ in range(limit):
        out.append(x.run_slice(store, phase=phase, at=at, continuation=state, max_items=max_items))
        state = out[-1]["continuation"]
        if out[-1]["reason"] == "exhausted":
            return out
    raise AssertionError("expiry scan did not exhaust")


def interleave(store, after_query):
    """Run `after_query(identity)` once, after the query returned it and before expire."""
    original = store.due_page

    def due_page(*args, **kw):
        page = original(*args, **kw)
        if page["items"] and after_query is not None:
            after_query(page["items"][0][0])
        return page
    store.due_page = due_page


class Refusing:
    """A store any I/O on which fails the test."""

    def __getattr__(self, name):
        raise AssertionError(f"unexpected storage call {name}")


@pytest.fixture
def store(arena):
    """Schema-1 jobs (one queued with grant expiry 160, one running with lease expiry 137) share the store."""
    store, ledger, _, records = arena(starts=2)
    from gymhub.envtasks.benchmarks import budgets as b
    v1 = []
    for record in records:
        key = next(k for k, entry in ledger["entries"].items() if entry["session_id"] == record["session_id"])
        p.receive(store, ledger["id"], key, record["artifact_digest"], entrant_id="entrant", at=115)
        identity = q.job_id(record["session_id"], None)
        hold = b.hold(store, record["session_id"], q.hold_key(identity), identity, 30, at=116, lease_sec=50)
        v1.append(q.create(store, ledger["id"], key, expected_head=None, reason="initial", at=116, authorization={
            "worker_id": "worker", "destination_id": "approved_host", "deployment_digest": "sha256:" + "a" * 64,
            "artifact_ref": "scoped_blob", "hold_id": hold["hold_id"], "expires_at": 160}))
    v1[1] = start_v1(store, v1[1])
    store.v1 = [store.get(q.JOBS, doc["id"]) for doc in v1]
    return store


def test_mixed_phases_keep_their_own_cursor_and_ignore_schema1_and_accepted_work(store):
    q1, q2 = queued(store, "q-1", received=110), queued(store, "q-2", received=112)  # S = 710, 712
    r1, r2 = running(store, "r-1", received=110), running(store, "r-2", received=111)  # lease 172, 173
    done = running(store, "a-1", received=110)
    accept(store, done, 150)
    finishing = store.get(q.JOBS, done["id"])
    budgets = [budget(store, doc) for doc in (q1, q2, r1, r2)]
    state = {"queued": None, "running": None}
    seen = {"queued": [], "running": []}
    for phase, at in [("running", 200), ("queued", 800), ("running", 201), ("queued", 801)]:
        out = x.run_slice(store, phase=phase, at=at, continuation=state[phase], max_items=1)
        assert out["reason"] == "item_limit" and out["phase"] == phase
        assert out["counts"] == dict(queries=1, attempted=1, stopped=1, not_due=0, changed=0)
        state[phase] = out["continuation"]
        assert state[phase]["phase"] == phase and state[phase]["cutoff"] == (200 if phase == "running" else 800)
        seen[phase].append(state[phase]["after"]["id"])
        other = "queued" if phase == "running" else "running"
        with pytest.raises(c.ContractError):  # a cursor never crosses into the other phase
            x.run_slice(Refusing(), phase=other, at=900, continuation=state[phase])
    assert seen == {"queued": [q1["id"], q2["id"]], "running": [r1["id"], r2["id"]]}
    for phase in state:
        final = x.run_slice(store, phase=phase, at=900, continuation=state[phase])
        assert final["reason"] == "exhausted" and final["continuation"] is None
        assert final["counts"] == dict(queries=1, attempted=0, stopped=0, not_due=0, changed=0)
    assert [status(store, doc) for doc in (q1, q2, r1, r2)] == ["benchmark_cancelled"] * 2 + ["benchmark_cleanup"] * 2
    assert store.get(q.JOBS, done["id"]) == finishing  # accepted work is not in either phase
    assert [store.get(q.JOBS, doc["id"]) for doc in store.v1] == store.v1  # schema 1 is never queried
    assert [budget(store, doc) for doc in (q1, q2, r1, r2)] == budgets  # no hold release or settlement


@pytest.mark.parametrize("phase, due", [("queued", 710), ("running", 172)])
def test_exact_due_boundary_expires_and_earlier_cutoff_does_not(store, phase, due):
    doc = queued(store, "one") if phase == "queued" else running(store, "one")
    before = store.get(q.JOBS, doc["id"])
    early = x.run_slice(store, phase=phase, at=due - 1)
    assert early["reason"] == "exhausted" and early["counts"]["attempted"] == 0
    assert store.get(q.JOBS, doc["id"]) == before
    out = x.run_slice(store, phase=phase, at=due)
    assert out["counts"]["stopped"] == 1 and out["oldest_due_age_sec"] == 0
    saved = store.get(q.JOBS, doc["id"])
    assert saved["status"] == ("benchmark_cancelled" if phase == "queued" else "benchmark_cleanup")
    assert saved["cancel"] is (phase == "queued") and saved["accepted"] is None
    with pytest.raises(e.Conflict):  # never runnable again
        renew(store, doc, due) if phase == "running" else w.start(
            store, doc["id"], worker_id="worker", grant_id=doc["grant"]["id"], lease_id="lease", at=due)


def test_fixed_cutoff_and_item_limit_leave_later_work_for_a_fresh_scan(store):
    docs = [queued(store, f"q-{n}", received=110 + n) for n in range(3)]  # S = 710, 711, 712
    first = x.run_slice(store, phase="queued", at=711, max_items=1)
    assert first["reason"] == "item_limit" and first["oldest_due_age_sec"] == 1
    resumed = x.run_slice(store, phase="queued", at=900, continuation=first["continuation"], max_items=100)
    assert resumed["reason"] == "exhausted" and resumed["counts"]["stopped"] == 1
    assert resumed["oldest_due_age_sec"] == 900 - 711
    assert [status(store, doc) for doc in docs] == ["benchmark_cancelled"] * 2 + ["benchmark_queued"]
    fresh = x.run_slice(store, phase="queued", at=900)
    assert fresh["counts"]["stopped"] == 1 and status(store, docs[2]) == "benchmark_cancelled"


@pytest.mark.parametrize("ticks, queries", [([0, 5], 0), ([0, 0, 5], 1)])
def test_cooperative_time_limit_never_consumes_an_unprocessed_item(store, ticks, queries):
    doc = queued(store, "one")
    clock = iter(ticks)
    out = x.run_slice(store, phase="queued", at=800, max_seconds=5, clock=lambda: next(clock))
    assert out["reason"] == "time_limit" and out["counts"]["queries"] == queries
    assert out["counts"]["attempted"] == 0 and out["continuation"]["after"] is None
    assert status(store, doc) == "benchmark_queued"


def test_renewed_lease_is_left_running_until_its_new_expiry(store):
    doc = running(store, "one")  # lease 172, R = 112 + 1800
    interleave(store, lambda identity: renew(store, doc, 171))  # a slow heartbeat commits after the query
    out = x.run_slice(store, phase="running", at=180)
    assert out["counts"] == dict(queries=2, attempted=1, stopped=0, not_due=1, changed=0)
    saved = store.get(q.JOBS, doc["id"])
    assert saved["status"] == "benchmark_running" and saved["lease"]["expires_at"] == 231
    del store.due_page
    assert x.run_slice(store, phase="running", at=230)["counts"]["attempted"] == 0
    assert x.run_slice(store, phase="running", at=231)["counts"]["stopped"] == 1


def test_acceptance_before_expire_keeps_the_proposal_publishable(store):
    doc = running(store, "one")
    budgets = budget(store, doc)
    accepted = {}
    interleave(store, lambda identity: accepted.setdefault("doc", accept(store, doc, 171)))
    out = x.run_slice(store, phase="running", at=180)
    assert out["counts"]["changed"] == 1 and out["counts"]["stopped"] == 0
    saved = store.get(q.JOBS, doc["id"])
    assert saved == accepted["doc"] and saved["status"] == "benchmark_finishing"
    assert budget(store, doc) == budgets
    del store.due_page
    assert rec.run_slice(store, at=181)["counts"]["published"] == 1
    assert store.get(p.JOURNALS, doc["binding"]["session_id"])["records"] == [saved["accepted"]["proposal"]]


def test_start_before_expire_is_reported_changed(store):
    doc = queued(store, "one")  # S = 710
    interleave(store, lambda identity: w.start(store, doc["id"], worker_id="worker", grant_id=doc["grant"]["id"],
                                               lease_id="lease", at=709, lease_sec=60))
    out = x.run_slice(store, phase="queued", at=710)
    assert out["counts"]["changed"] == 1 and status(store, doc) == "benchmark_running"


@pytest.mark.parametrize("phase", ["queued", "running"])
def test_lost_transaction_reply_backs_off_then_finds_the_job_already_stopped(store, phase):
    doc = queued(store, "one") if phase == "queued" else running(store, "one")
    transact = store.transact

    def lossy(collection, identity, fn):
        saved = transact(collection, identity, fn)
        raise ServiceUnavailable("private backend diagnostic")
    store.transact = lossy
    first = x.run_slice(store, phase=phase, at=800)
    store.transact = transact
    assert first["reason"] == "storage_unavailable" and "private" not in str(first)
    assert first["continuation"]["after"] is None and first["continuation"]["next_at"] == 802
    stopped = store.get(q.JOBS, doc["id"])
    assert stopped["status"] in {"benchmark_cancelled", "benchmark_cleanup"}
    assert x.run_slice(store, phase=phase, at=801, continuation=first["continuation"])["reason"] == "backoff"
    final = x.run_slice(store, phase=phase, at=802, continuation=first["continuation"])
    assert final["reason"] == "exhausted" and final["counts"]["attempted"] == 0
    assert w.expire(store, doc["id"], at=900) == stopped == store.get(q.JOBS, doc["id"])  # idempotent


def test_transient_backoff_doubles_to_128_and_stops_at_the_eighth_failure(store):
    doc = queued(store, "one")

    def down(*args, **kw):
        raise ServiceUnavailable("private outage")
    store.due_page = down
    state, at, delays = None, 800, []
    for failures in range(1, 9):
        out = x.run_slice(store, phase="queued", at=at, continuation=state)
        state = out["continuation"]
        assert out["reason"] == ("retry_limit" if failures == 8 else "storage_unavailable")
        assert out["counts"]["queries"] == 1 and "private" not in str(out)
        assert (state["failures"], state["failed_at"], state["after"]) == (failures, at, None)
        delays.append(state["next_at"] - at)
        if failures < 8:
            early = x.run_slice(store, phase="queued", at=state["next_at"] - 1, continuation=state)
            assert early["reason"] == "backoff" and early["counts"]["queries"] == 0
        at = state["next_at"]
    assert delays[:7] == [2, 4, 8, 16, 32, 64, 128]
    store.due_page = lambda *args, **kw: pytest.fail("no I/O after the retry limit")
    again = x.run_slice(store, phase="queued", at=at + 10_000, continuation=state)
    assert again["reason"] == "retry_limit" and again["counts"]["queries"] == 0
    assert status(store, doc) == "benchmark_queued"


def test_backoff_resets_after_a_successful_item(store):
    first, second = queued(store, "one", received=110), queued(store, "two", received=111)
    original = store.due_page
    calls = []

    def flaky(*args, **kw):
        calls.append(1)
        if len(calls) == 2:
            raise ServiceUnavailable("private outage")
        return original(*args, **kw)
    store.due_page = flaky
    out = x.run_slice(store, phase="queued", at=800)
    assert out["reason"] == "storage_unavailable" and out["continuation"]["after"]["id"] == first["id"]
    final = x.run_slice(store, phase="queued", at=802, continuation=out["continuation"])
    assert final["reason"] == "exhausted" and final["continuation"] is None
    assert status(store, second) == "benchmark_cancelled"


def _set(path, value):
    def apply(doc):
        target = doc
        for key in path[:-1]:
            target = target[key]
        if value is KeyError:
            del target[path[-1]]
        else:
            target[path[-1]] = value
    return apply


TAMPERS = {
    "schema-3": _set(["schema"], 3),
    "schema-bool": _set(["schema"], True),
    "schema-float": _set(["schema"], 2.0),
    "schema-1": _set(["schema"], 1),
    "window": _set(["binding", "window", "start_by"], 713),
    "grant": _set(["grant", "verification_deadline"], 9999),
    "action": _set(["action"], "other"),
}


@pytest.mark.parametrize("name", sorted(TAMPERS))
def test_unsupported_or_tampered_record_stops_with_last_cursor(store, name):
    first, second = queued(store, "one", received=110), queued(store, "two", received=112)
    target = store.get(q.JOBS, second["id"])
    TAMPERS[name](target)
    store.set(q.JOBS, second["id"], target)
    with pytest.raises(x.ExpiryInterrupted) as caught:
        x.run_slice(store, phase="queued", at=800)
    out = caught.value.report
    assert isinstance(caught.value.__cause__, c.ContractError) and str(caught.value) == \
        "benchmark expiry requires operator attention"
    assert out["reason"] == "operator_required"
    assert out["counts"] == dict(queries=2, attempted=1, stopped=1, not_due=0, changed=0)
    assert out["continuation"]["after"]["id"] == first["id"] and store.get(q.JOBS, second["id"]) == target
    with pytest.raises(x.ExpiryInterrupted) as again:  # the retained cursor stops on it again, never skips
        x.run_slice(store, phase="queued", at=801, continuation=out["continuation"])
    assert again.value.report["continuation"] == out["continuation"]


def test_schema1_record_relabelled_into_the_v2_query_stops(store):
    """A schema-1 running job (lease expiry 137) whose dispatch fence claims completion@2 matches
    the running query; the strict schema-2 check stops it before expire or any identity is reported."""
    v1 = store.get(q.JOBS, store.v1[1]["id"])
    v1["requires"] = dict(w.REQUIRES)
    store.set(q.JOBS, v1["id"], v1)
    with pytest.raises(x.ExpiryInterrupted) as caught:
        x.run_slice(store, phase="running", at=800)
    out = caught.value.report
    assert isinstance(caught.value.__cause__, c.ContractError)
    assert out["counts"]["attempted"] == 0 and out["continuation"]["after"] is None
    assert store.get(q.JOBS, v1["id"]) == v1


@pytest.mark.parametrize("fault", ["index", "unknown", "cursor", "expire"])
def test_backend_failures_stop_for_an_operator_with_partial_progress(store, monkeypatch, fault):
    first, second = queued(store, "one", received=110), queued(store, "two", received=112)
    original, calls = store.due_page, []

    def failing(collection, filters, field, at, *, limit, after):
        calls.append(after)
        if len(calls) == 2:
            if fault == "index":
                raise FailedPrecondition("private index name")
            if fault == "unknown":
                raise RuntimeError("private")
            if fault == "cursor":
                after = {**after, "scope": "0" * 64}
        return original(collection, filters, field, at, limit=limit, after=after)
    store.due_page = failing
    if fault == "expire":
        expire = w.expire
        monkeypatch.setattr(w, "expire", lambda s, i, *, at: (_ for _ in ()).throw(RuntimeError("private"))
                            if i == second["id"] else expire(s, i, at=at))
    with pytest.raises(x.ExpiryInterrupted) as caught:
        x.run_slice(store, phase="queued", at=800)
    out = caught.value.report
    assert out["continuation"]["after"]["id"] == first["id"] and "private" not in str(out)
    assert out["counts"]["stopped"] == 1 and status(store, second) == "benchmark_queued"


@pytest.mark.parametrize("page", [
    "missing-next",
    "empty-with-cursor",
    "not a page",
    "two",
    "next-none",
    "beyond-cutoff",
    "behind-cursor",
    "running-in-queued",
])
def test_malformed_query_pages_fail_closed(store, page):
    first, second = queued(store, "one", received=110), running(store, "two", received=111)
    original = store.due_page

    def fake(collection, filters, field, at, *, limit, after):
        real = original(collection, filters, field, at, limit=limit, after=after)
        doc = store.get(q.JOBS, first["id"])
        item = (first["id"], doc)
        cursor = {"scope": "0" * 64, "due": 710, "id": first["id"]}
        return {"missing-next": {"items": []},
                "empty-with-cursor": {"items": [], "next": cursor},
                "two": {"items": [item, item], "next": cursor},
                "next-none": {"items": [item], "next": None},
                "beyond-cutoff": {"items": [item], "next": cursor},
                "behind-cursor": {"items": [item], "next": cursor},
                "running-in-queued": {"items": [(second["id"], store.get(q.JOBS, second["id"]))],
                                      "next": {**cursor, "due": 173, "id": second["id"]}},
                }.get(page, page) if after is None or page == "behind-cursor" else real
    store.due_page = fake
    at = 709 if page == "beyond-cutoff" else 800
    state = None
    if page == "behind-cursor":  # an honest first page, then a backend that ignores the cursor
        store.due_page = original
        state = x.run_slice(store, phase="queued", at=at, max_items=1)["continuation"]
        store.due_page = fake
    with pytest.raises(x.ExpiryInterrupted) as caught:
        x.run_slice(store, phase="queued", at=at, continuation=state)
    assert isinstance(caught.value.__cause__, c.ContractError)
    assert caught.value.report["counts"]["attempted"] == 0
    assert status(store, second) == "benchmark_running"


def _continuation(**changes):
    state = {"schema": 1, "kind": x.KIND, "phase": "queued", "cutoff": 700, "after": None, "failures": 0,
             "next_at": 0, "failed_at": None}
    return {**state, **changes}


@pytest.mark.parametrize("kwargs", [
    dict(phase="cleanup"), dict(phase=None), dict(phase=True), dict(phase="QUEUED"),
    dict(max_items=0), dict(max_items=101), dict(max_items=True), dict(max_seconds=0), dict(max_seconds=31),
    dict(at=-1), dict(at=True),
    dict(continuation=_continuation(phase="running")),
    dict(continuation=_continuation(kind="benchmark_recovery_scan")),
    dict(continuation=_continuation(schema=2)),
    dict(continuation=_continuation(extra=1)),
    dict(continuation=_continuation(cutoff=801)),
    dict(continuation=_continuation(failures=9, next_at=1, failed_at=700)),
    dict(continuation=_continuation(failures=1, next_at=703, failed_at=700)),
    dict(continuation=_continuation(failures=0, next_at=0, failed_at=700)),
    dict(continuation=_continuation(after={"scope": "0" * 64, "due": 701, "id": "bj_" + "0" * 64})),
    dict(continuation=_continuation(after={"scope": "0" * 64, "due": 1, "id": "job"})),
    dict(continuation={"schema": 1, "kind": "benchmark_recovery_scan", "cutoff": 700, "after": None,
                       "failures": 0, "next_at": 0, "failed_at": None}),
])
def test_invalid_arguments_or_continuations_fail_before_any_io(kwargs):
    with pytest.raises(c.ContractError):
        x.run_slice(Refusing(), **{"phase": "queued", "at": 800, **kwargs})


def test_publication_recovery_refuses_an_expiry_continuation():
    with pytest.raises(c.ContractError):
        rec.run_slice(Refusing(), at=800, continuation=_continuation())


class Recording:
    def __init__(self, inner):
        self.inner, self.collections = inner, set()

    def __getattr__(self, name):
        method = getattr(self.inner, name)

        def call(collection, *args, **kw):
            self.collections.add((name, collection))
            return method(collection, *args, **kw)
        return call


def test_unavailable_context_still_expires_by_job_id_without_ledger_or_result_access(store, monkeypatch):
    docs = {"queued": queued(store, "q-1"), "running": running(store, "r-1")}
    for doc in docs.values():
        sid = doc["binding"]["session_id"]
        v.fence(store, sid, "account_deleted", at=150)
        intent = store.get(a.INTENTS, sid)
        store.delete(a.LEDGERS, intent["ledger_id"])
        store.delete(a.INTENTS, sid)
        store.delete(p.JOURNALS, sid)
    budgets = {phase: budget(store, doc) for phase, doc in docs.items()}
    calls = []
    for name in ("_job", "expire"):  # looked up on completion_v2 at call time
        original = getattr(w, name)
        monkeypatch.setattr(w, name, lambda *args, _name=name, _original=original, **kw:
                            calls.append(_name) or _original(*args, **kw))
    recording = Recording(store)
    for phase in docs:
        assert x.run_slice(recording, phase=phase, at=800)["counts"]["stopped"] == 1
    assert recording.collections == {("due_page", q.JOBS), ("transact", q.JOBS)}
    assert {"_job", "expire"} <= set(calls)
    assert [status(store, doc) for doc in docs.values()] == ["benchmark_cancelled", "benchmark_cleanup"]
    assert {phase: budget(store, doc) for phase, doc in docs.items()} == budgets  # still held, fenced, untouched
    assert all(hold["state"] == "held" for hold in budgets["queued"]["holds"].values())


def test_report_is_bounded_and_never_returns_snapshots(store):
    doc = queued(store, "one")
    out = x.run_slice(store, phase="queued", at=800)
    assert set(out) == {"reason", "phase", "continuation", "counts", "oldest_due_age_sec"}
    assert doc["id"] not in json.dumps(out)  # exhausted: no cursor, no identities or snapshots


@pytest.mark.parametrize('change', [
    {'scope': None}, {'scope': 'private diagnostic'}, {'extra': 'private diagnostic'},
    {'due': 710.0}, {'due': True},
])
def test_malformed_returned_cursor_never_expires_or_exposes_private_fields(store, change):
    doc = queued(store, 'one')
    original = store.due_page
    def malformed(*args, **kwargs):
        page = original(*args, **kwargs)
        page['next'].update(change)
        return page
    store.due_page = malformed
    with pytest.raises(x.ExpiryInterrupted) as caught:
        x.run_slice(store, phase='queued', at=800, max_items=1)
    out = caught.value.report
    assert out['counts']['attempted'] == 0 and out['continuation']['after'] is None
    assert 'private' not in str(out) and status(store, doc) == 'benchmark_queued'
