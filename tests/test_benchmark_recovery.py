"""Recovery continuation, interruption and work bounds; no executor/provider operations."""
import copy

import pytest
from google.api_core.exceptions import FailedPrecondition, ServiceUnavailable

from gymhub.envtasks.benchmarks import budgets as b, completion as q, contracts as c, persistence as p, recovery as rec
from gymhub.store import PrefixedStore
from tests.test_benchmark_results import arena  # noqa: F401
from tests.test_benchmark_completion import start, accept


def pending(arena, count=1):
    store, ledger, _, records = arena(starts=count)
    docs = []
    for record in records:
        key = next(k for k, v in ledger["entries"].items() if v["session_id"] == record["session_id"])
        p.receive(store, ledger["id"], key, record["artifact_digest"], entrant_id="entrant", at=115)
        identity = q.job_id(record["session_id"], None)
        hold = b.hold(store, record["session_id"], q.hold_key(identity), identity, 30, at=116, lease_sec=50)
        doc = q.create(store, ledger["id"], key, expected_head=None, reason="initial", at=116,
            authorization={"worker_id": "worker", "destination_id": "approved_host",
                "deployment_digest": "sha256:" + "a" * 64, "artifact_ref": "scoped_blob",
                "hold_id": hold["hold_id"], "expires_at": 160})
        start(store, doc)
        docs.append(accept(store, doc))
    return store, sorted(docs, key=lambda doc: doc["id"])


def test_slices_resume_fixed_cutoff_without_revisiting_published_work(arena):
    store, docs = pending(arena, 3)
    budgets = [b.read(store, doc["binding"]["session_id"]) for doc in docs]
    first = rec.run_slice(store, at=121, max_items=2)
    assert first["reason"] == "item_limit"
    assert first["counts"] == dict(queries=2, attempted=2, published=2, pending=0, blocked=0, changed=0)
    assert first["oldest_due_age_sec"] == 1
    state = copy.deepcopy(first["continuation"])
    assert state["cutoff"] == 121 and state["after"]["id"] == docs[1]["id"]
    # Deleting the prior cursor document must not break continuation.
    store.delete(q.JOBS, docs[1]["id"])
    final = rec.run_slice(store, at=130, continuation=state)
    assert state == first["continuation"]  # caller's durable checkpoint is not mutated
    assert final["reason"] == "exhausted" and final["continuation"] is None
    assert final["counts"]["queries"] == 2 and final["counts"]["published"] == 1
    for doc, budget in zip(docs, budgets):
        binding = doc["binding"]
        assert p.read(store, binding["ledger_id"], binding["reservation_id"])["records"] == [doc["accepted"]["proposal"]]
        assert b.read(store, binding["session_id"]) == budget


def test_new_work_before_cursor_waits_for_fresh_pass(arena):
    store, docs = pending(arena, 2)
    store.delete(q.JOBS, docs[0]["id"])
    first = rec.run_slice(store, at=121, max_items=1)
    store.set(q.JOBS, docs[0]["id"], docs[0])
    end = rec.run_slice(store, at=122, continuation=first["continuation"])
    assert end["reason"] == "exhausted" and end["counts"]["attempted"] == 0
    fresh = rec.run_slice(store, at=123)
    assert fresh["counts"]["published"] == 1


def test_time_limit_after_fetch_retains_unprocessed_item(arena):
    store, docs = pending(arena)
    ticks = iter([0, 0, 5])
    paused = rec.run_slice(store, at=121, clock=lambda: next(ticks))
    assert paused["reason"] == "time_limit"
    assert paused["counts"]["queries"] == 1 and paused["counts"]["attempted"] == 0
    assert paused["continuation"]["after"] is None
    assert store.get(q.JOBS, docs[0]["id"]) == docs[0]
    assert rec.run_slice(store, at=122, continuation=paused["continuation"])["counts"]["published"] == 1


def test_time_limit_before_query_does_no_io(arena, monkeypatch):
    store, _ = pending(arena)
    monkeypatch.setattr(store, "due_page", lambda *args, **kw: pytest.fail("unexpected query"))
    ticks = iter([0, 5])
    paused = rec.run_slice(store, at=121, clock=lambda: next(ticks))
    assert paused["reason"] == "time_limit" and paused["counts"]["queries"] == 0


@pytest.mark.parametrize("after_commit", [False, True])
def test_interrupted_acknowledgement_retries_without_reexecution_or_double_append(arena, after_commit):
    store, docs = pending(arena)
    transact = store.transact
    def interrupted(collection, identity, fn):
        if collection != q.JOBS:
            return transact(collection, identity, fn)
        if after_commit:
            transact(collection, identity, fn)
        raise ServiceUnavailable("private backend diagnostic")
    store.transact = interrupted
    first = rec.run_slice(store, at=121)
    assert first["reason"] == "storage_unavailable"
    assert first["continuation"]["next_at"] == 123 and first["continuation"]["after"] is None
    assert "private" not in str(first)
    assert rec.run_slice(store, at=122, continuation=first["continuation"])["reason"] == "backoff"
    store.transact = transact
    final = rec.run_slice(store, at=123, continuation=first["continuation"])
    assert final["reason"] == "exhausted"
    binding = docs[0]["binding"]
    assert len(p.read(store, binding["ledger_id"], binding["reservation_id"])["records"]) == 1
    assert store.get(q.JOBS, docs[0]["id"])["publication"]["state"] == "published"


def test_query_failures_back_off_and_stop_after_eight_attempts(arena, monkeypatch):
    store, _ = pending(arena)
    calls = []
    def unavailable(*args, **kw):
        calls.append(kw)
        raise ServiceUnavailable("private")
    monkeypatch.setattr(store, "due_page", unavailable)
    state, at = None, 121
    for number in range(1, 9):
        out = rec.run_slice(store, at=at, continuation=state)
        assert out["reason"] == ("retry_limit" if number == 8 else "storage_unavailable")
        state = out["continuation"]
        assert state["failures"] == number and state["next_at"] == at + min(2 ** number, 300)
        at = state["next_at"]
    stopped = rec.run_slice(store, at=at + 999, continuation=state)
    assert stopped["reason"] == "retry_limit" and stopped["counts"]["queries"] == 0
    assert len(calls) == 8


def test_persisted_job_backoff_moves_to_later_scan(arena, monkeypatch):
    store, docs = pending(arena)
    original = p.append
    def unavailable(*args, **kw):
        raise p.TransientPublicationError("private")
    monkeypatch.setattr(p, "append", unavailable)
    first = rec.run_slice(store, at=121)
    assert first["reason"] == "exhausted" and first["counts"]["pending"] == 1
    assert rec.run_slice(store, at=122)["counts"]["attempted"] == 0
    monkeypatch.setattr(p, "append", original)
    assert rec.run_slice(store, at=123)["counts"]["published"] == 1


def test_permanent_conflict_is_reported_without_blocking_later_jobs(arena, monkeypatch):
    store, docs = pending(arena, 2)
    original = p.append
    def conflict(store, ledger, reservation, proposal, **kwargs):
        if proposal["session_id"] == docs[0]["binding"]["session_id"]:
            raise p.HeadConflict("private conflict details")
        return original(store, ledger, reservation, proposal, **kwargs)
    monkeypatch.setattr(p, "append", conflict)
    out = rec.run_slice(store, at=121)
    assert out["reason"] == "exhausted" and out["counts"]["published"] == out["counts"]["blocked"] == 1
    assert out["blocked"] == [{"job_id": docs[0]["id"], "code": "head_conflict"}]
    assert "private" not in str(out)


@pytest.mark.parametrize("error", [FailedPrecondition("index required"), RuntimeError("bug"), PermissionError("denied")])
def test_unknown_or_index_failures_propagate_without_fallback(arena, monkeypatch, error):
    store, _ = pending(arena)
    def fail(*args, **kw):
        raise error
    monkeypatch.setattr(store, "due_page", fail)
    monkeypatch.setattr(store, "_all", lambda *args: pytest.fail("unbounded fallback"))
    with pytest.raises(rec.RecoveryInterrupted) as caught:
        rec.run_slice(store, at=121)
    assert caught.value.__cause__ is error
    assert caught.value.report["reason"] == "operator_required"


def test_corrupt_job_stops_without_advancing_or_mutating(arena):
    store, docs = pending(arena)
    doc = docs[0]
    doc["accepted"]["proposal"]["outcome"]["status"] = "failed"
    store.set(q.JOBS, doc["id"], doc)
    with pytest.raises(rec.RecoveryInterrupted) as caught:
        rec.run_slice(store, at=121)
    assert isinstance(caught.value.__cause__, c.ContractError)
    assert store.get(q.JOBS, doc["id"]) == doc


def test_continuation_cannot_cross_namespace(arena):
    store, _ = pending(arena)
    state = rec.run_slice(store, at=121, max_items=1)["continuation"]
    with pytest.raises(rec.RecoveryInterrupted) as caught:
        rec.run_slice(PrefixedStore(store, "staging-"), at=122, continuation=state)
    assert "another query" in str(caught.value.__cause__)


@pytest.mark.parametrize("kwargs", [
    {"max_items": True}, {"max_items": 0}, {"max_items": 101}, {"max_seconds": 0},
    {"max_seconds": float("nan")}, {"max_seconds": 31}, {"max_seconds": True}, {"at": True},
    {"continuation": {"schema": 1}},
])
def test_bad_inputs_do_no_io(arena, monkeypatch, kwargs):
    store, _ = pending(arena)
    monkeypatch.setattr(store, "due_page", lambda *args, **kw: pytest.fail("unexpected query"))
    with pytest.raises(c.ContractError):
        rec.run_slice(store, **{"at": 121, **kwargs})


def test_partial_blocked_observations_survive_later_operator_error(arena, monkeypatch):
    store, docs = pending(arena, 2)
    def fail(store, ledger, reservation, proposal, **kwargs):
        if proposal["session_id"] == docs[0]["binding"]["session_id"]:
            raise p.HeadConflict("private")
        raise RuntimeError("private unexpected failure")
    monkeypatch.setattr(p, "append", fail)
    with pytest.raises(rec.RecoveryInterrupted) as caught:
        rec.run_slice(store, at=121)
    out = caught.value.report
    assert isinstance(caught.value.__cause__, RuntimeError)
    assert out["reason"] == "operator_required"
    assert out["blocked"] == [{"job_id": docs[0]["id"], "code": "head_conflict"}]
    assert out["continuation"]["after"]["id"] == docs[0]["id"]
    assert out["counts"]["blocked"] == 1 and out["counts"]["attempted"] == 2
    assert "private" not in str(out) and "private" not in str(caught.value)


@pytest.mark.parametrize("field,value", [("next_at", 2**62), ("failed_at", None),
                                       ("failed_at", 122), ("failures", 8)])
def test_corrupt_backoff_checkpoint_fails_before_io(arena, monkeypatch, field, value):
    store, _ = pending(arena)
    def unavailable(*args, **kw):
        raise ServiceUnavailable("private")
    monkeypatch.setattr(store, "due_page", unavailable)
    state = rec.run_slice(store, at=121)["continuation"]
    state[field] = value
    monkeypatch.setattr(store, "due_page", lambda *args, **kw: pytest.fail("unexpected query"))
    with pytest.raises(c.ContractError):
        rec.run_slice(store, at=121, continuation=state)
