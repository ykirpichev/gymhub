"""Launch-record compaction (execution-authorization.md "Tombstones", test 12) on SQLite and, in CI, Firestore.

Synthetic v2 sessions (freeze and admission still refuse schema 2) and fake providers only. Times follow
tests/test_benchmark_launch_stop.py: hold and authorization at 13 700, permit 13 710, fence 13 715,
horizon 14 370, S = 14 199, VD = 15 999. Supporting records (job, budget ledger) are deleted here only to
show that a tombstone replay does not need them; this slice never deletes them.
"""
import copy
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager

import pytest

from gymhub.envtasks.benchmarks import (budgets_v2 as v, completion_v2 as w, contracts as c, integrity,
                                        launch_flow as flow, launch_retention as lr, launch_stop as s,
                                        launches as l, profile_controls as pc)
from gymhub.envtasks.benchmarks.editions import Conflict
from gymhub.store import Store
from tests.benchmark_fake_provider import Clock, ContractProvider, Timer
from tests.test_benchmark_budgets_v2 import H
from tests.test_benchmark_completion_v2 import HELD, RECEIVED, VD, report
from tests.test_benchmark_contracts import task  # noqa: F401
from tests.test_benchmark_firestore import backend  # noqa: F401
from tests.test_benchmark_launch_flow import cancel, start
from tests.test_benchmark_launch_stop import FENCED, HORIZON, SCOPE, confirm, inventory, permitted
from tests.test_benchmark_launches import LAUNCHER, LEASE, PERMITTED, PROVIDER, STARTED, WORKER, world  # noqa: F401
from tests.test_benchmark_pricing_registry import race
from tests.test_benchmark_profile_controls import Probe


def settle(world, measured, at):
    return flow.settle_verification(world.store, world.sid, world.ids["hold_id"], measured, at=at)


def docs(world):
    return [world.store.get(collection, key) for collection, key in (
        (l.LAUNCHES, world.job_id), (w.JOBS, world.job_id), (v.BUDGETS, world.sid))]


def tombstone(world):
    return {"schema": 1, "kind": l.TOMBSTONE, "job_id": world.job_id}


def retained(world, code):
    """compactable and compact both refuse with `code` and change nothing."""
    before = docs(world)
    assert lr.compactable(world.store, world.job_id) == {"eligible": False, "code": code}
    with pytest.raises(lr.Retained) as caught:
        lr.compact(world.store, world.job_id)
    assert caught.value.code == code and str(caught.value) == f"launch record retained ({code})"
    assert docs(world) == before


def compacted(world):
    assert lr.compactable(world.store, world.job_id) == {"eligible": True, "code": None}
    job, ledger = docs(world)[1:]
    assert lr.compact(world.store, world.job_id) == tombstone(world)
    assert docs(world) == [tombstone(world), job, ledger]  # supporting records are retained
    assert lr.compactable(world.store, world.job_id) == {"eligible": False, "code": None}


# Stopped states ---------------------------------------------------------------------------------

def never_permitted(world):
    """Authorized, cancelled before a permit: never_permitted, job cancelled, hold settled in full."""
    world.prepare()
    cancel(world, HELD + 1)
    return settle(world, None, HELD + 2)


def inventory_stopped(world):
    """Permitted, fenced, stop confirmed at the horizon; the queued job cancelled; hold settled."""
    record = permitted(world)
    w.cancel(world.store, world.job_id, at=FENCED)
    confirm(world, inventory(record, as_of=HORIZON), HORIZON)
    return settle(world, 5, HORIZON + 1)


def ran(world, outcome=None, *, settled=True):
    """Permitted, created, started; optionally accepted (`outcome`); cancelled; stop confirmed."""
    world.prepare()
    clock = Clock(PERMITTED)
    fake = ContractProvider(clock, scope=SCOPE)
    s.create_resource(world.store, world.job_id, fake, launcher_id=LAUNCHER, clock=clock, timer=Timer())
    running = start(world, STARTED, STARTED, lease_sec=VD - STARTED)["job"]
    if outcome is not None:
        w.accept(world.store, world.job_id, report(running, outcome), worker_id=WORKER, lease_id=LEASE,
                 at=STARTED + 5)
    cancel(world, STARTED + 6)
    providers = {(PROVIDER, "approved_host"): fake}
    for at in (STARTED + 6, HORIZON):
        clock.t = at
        s.cleanup(world.store, world.job_id, providers, at=at, now=clock, budget=s.Budget(5, Timer()))
    assert l.read(world.store, world.job_id)["stop"]["evidence"] == "inventory_complete"
    if settled:
        settle(world, 100, HORIZON + 1)


def test_never_permitted_with_a_cancelled_job_and_settled_hold_compacts(world):
    never_permitted(world)
    record = l.read(world.store, world.job_id)
    assert record["authorization"]["envelope_micro_usd"] < H  # E <= H is enough; E need not equal H
    compacted(world)


def test_inventory_stop_with_a_cancelled_job_compacts(world):
    inventory_stopped(world)
    compacted(world)


@pytest.mark.parametrize("outcome, status", [(None, "benchmark_cleanup"), ("passed", "benchmark_done"),
                                             ("infra_error", "benchmark_error")])
def test_cleanup_or_published_jobs_compact_and_unpublished_evidence_is_retained(world, outcome, status):
    ran(world, outcome)
    if outcome is not None:
        retained(world, "unpublished")  # accepted, publication pending
        w.publish(world.store, world.job_id, at=HORIZON + 2)
    assert world.store.get(w.JOBS, world.job_id)["status"] == status
    compacted(world)


@pytest.mark.parametrize("publication", [
    {"state": "conflict", "attempts": 1, "next_at": 0, "code": "head_conflict", "revision_id": None},
    {"state": "invalid", "attempts": 1, "next_at": 0, "code": "invalid_publication", "revision_id": None},
])
def test_accepted_evidence_that_can_never_publish_is_retained(world, publication):
    ran(world, "passed")
    job = world.store.get(w.JOBS, world.job_id)
    world.store.set(w.JOBS, world.job_id, {**job, "publication": publication})
    w._job(world.store.get(w.JOBS, world.job_id), world.job_id)  # still a valid finishing job
    retained(world, "unpublishable")


# Refusals of authorized records ------------------------------------------------------------------

def test_unfenced_stop_pending_and_active_jobs_are_retained(world):
    world.prepare()
    retained(world, "unfenced")
    world.permit()
    l.fence(world.store, world.sid, "cancelled", at=FENCED)
    retained(world, "stop_pending")


def test_a_queued_job_or_an_open_hold_is_retained(world):
    world.prepare()
    l.fence(world.store, world.sid, "cancelled", at=HELD + 1)  # never_permitted, job still queued
    retained(world, "job_active")
    w.cancel(world.store, world.job_id, at=HELD + 2)
    retained(world, "hold_open")  # held
    v.teardown(world.store, world.sid, at=VD)
    retained(world, "hold_open")  # expired: charged in full, still not settled
    settle(world, None, VD + 1)
    compacted(world)


def test_missing_job_or_ledger_and_corrupt_records_are_retained_and_never_overwritten(world):
    never_permitted(world)
    record, job, ledger = docs(world)
    world.store.delete(w.JOBS, world.job_id)  # test-only: an authorized record always had its job
    retained(world, "job_missing")
    world.store.set(w.JOBS, world.job_id, job)
    world.store.delete(v.BUDGETS, world.sid)
    retained(world, "ledger_missing")
    for collection, key, value, code in (
            (v.BUDGETS, world.sid, {**ledger, "fence": {"reason": "other", "at": 0}}, "corrupt_ledger"),
            (w.JOBS, world.job_id, {**job, "cancel": "yes"}, "corrupt_job"),
            (l.LAUNCHES, world.job_id, {**record, "extra": 1}, "corrupt_launch"),
            (l.LAUNCHES, world.job_id, {**tombstone(world), "session_id": world.sid}, "corrupt_launch")):
        world.store.set(collection, key, value)
        retained(world, code)
        world.store.set(collection, key, {v.BUDGETS: ledger, w.JOBS: job, l.LAUNCHES: record}[collection])
    world.store.delete(l.LAUNCHES, world.job_id)
    retained(world, "absent")
    with pytest.raises(c.ContractError):
        lr.compactable(world.store, "not-a-job")


@pytest.mark.parametrize("change", [
    lambda auth: auth.update(grant_id="sha256:" + "f" * 64),
    lambda auth: auth.update(worker_id="another-worker"),
    lambda auth: auth.update(envelope_micro_usd=H + 1),
])
def test_cross_document_bindings_are_checked(world, change):
    never_permitted(world)
    record = world.store.get(l.LAUNCHES, world.job_id)
    change(record["authorization"])
    l.launch(record, world.job_id)  # each document is valid on its own
    world.store.set(l.LAUNCHES, world.job_id, record)
    retained(world, "binding")


def _coherent_grant(ledger, sid):
    """A smaller H in the terms and in the settled, fully charged verification hold."""
    ledger["terms"]["grant_micro_usd"] -= 1
    hold = next(h for h in ledger["holds"].values() if h["kind"] == "verification")
    hold["micro_usd"] -= 1
    hold["charged"] = hold["micro_usd"]


def _other_receipt(ledger, sid):
    """Another artifact digest at the same submission time: a new window ID, the same S and VD."""
    span = ledger["window"]
    ledger["window"] = v.window(sid, ledger["terms"], {"artifact_digest": "sha256:" + "9" * 64,
                                                       "submitted_at": span["submitted_at"]})


@pytest.mark.parametrize("change", [
    lambda ledger, sid: ledger.update(admitted_at=ledger["admitted_at"] + 1),
    lambda ledger, sid: ledger.update(deadline=ledger["deadline"] + 1),
    _coherent_grant,
    _other_receipt,
], ids=["admitted_at", "deadline", "grant", "receipt"])
def test_a_ledger_valid_on_its_own_but_not_the_jobs_is_retained(world, change):
    never_permitted(world)
    ledger = world.store.get(v.BUDGETS, world.sid)
    change(ledger, world.sid)
    v._ledger(ledger, world.sid)  # strictly valid on its own
    world.store.set(v.BUDGETS, world.sid, ledger)
    retained(world, "binding")


@pytest.mark.parametrize("change", [
    lambda record: record["start"].update(lease_id="different-lease"),
    lambda record: record["start"].update(started_at=record["start"]["started_at"] + 1),
    lambda record: record.update(start=None, fence={**record["fence"], "started": False}),
], ids=["lease_id", "started_at", "no_start"])
def test_a_job_lease_must_be_the_projection_of_the_launch_start(world, change):
    ran(world)
    assert world.store.get(w.JOBS, world.job_id)["lease"] is not None
    record = world.store.get(l.LAUNCHES, world.job_id)
    change(record)
    l.launch(record, world.job_id)  # strictly valid on its own
    world.store.set(l.LAUNCHES, world.job_id, record)
    retained(world, "binding")


def test_a_start_whose_projection_never_happened_compacts_after_cancellation(world):
    """begin committed, the job projection was interrupted, then the session was cancelled."""
    world.prepare()
    world.permit()
    world.begin(at=STARTED)
    cancel(world, STARTED + 1)
    job, record = world.store.get(w.JOBS, world.job_id), l.read(world.store, world.job_id)
    assert job["status"] == "benchmark_cancelled" and job["lease"] is None
    assert record["start"] is not None and record["fence"]["started"] is True
    confirm(world, inventory(record, as_of=HORIZON), HORIZON)
    settle(world, 5, HORIZON + 1)
    compacted(world)


def test_a_never_permitted_stop_with_a_started_job_is_retained(world):
    """A job started through the unwired helper (no permit or begin) contradicts never_permitted."""
    world.prepare()
    w.start(world.store, world.job_id, worker_id=WORKER, grant_id=world.grant(), lease_id=LEASE, at=HELD + 5)
    cancel(world, HELD + 6)  # never_permitted; the running job moves to cleanup with its lease
    settle(world, None, VD)  # late settlement needs no job snapshot
    retained(world, "binding")


# Never-authorized records ------------------------------------------------------------------------

def test_a_revocation_placeholder_needs_its_session(world):
    l.revoke_fence(world.store, world.job_id, world.profile_id, at=HELD)
    retained(world, "session_unknown")
    cancel(world, HELD + 1)  # fills the session; ledger fenced, never held its verification hold
    compacted(world)


def test_jobless_fenced_ledger_that_never_held_compacts_and_nothing_can_follow(world):
    l.fence(world.store, world.sid, "cancelled", at=HELD)
    retained(world, "ledger_missing")
    v.hold_workspace(world.store, world.sid, "ws", "ws-resource", 1, at=RECEIVED)
    retained(world, "ledger_unfenced")
    v.fence(world.store, world.sid, "cancelled", at=HELD + 1)
    compacted(world)
    with pytest.raises(Conflict, match="fenced"):  # no verification hold can ever be created
        v.hold_verification(world.store, world.sid, envelope_micro_usd=1, at=HELD + 2)
    with pytest.raises(Conflict):  # any create snapshot, before or after the fence, sees no hold: no job
        w.create(world.store, world.seeded["ledger_id"], world.seeded["reservation_id"], at=HELD + 2,
                 authorization={"worker_id": WORKER, "destination_id": "approved_host",
                                "deployment_digest": "sha256:" + "a" * 64, "artifact_ref": "scoped_blob",
                                "hold_id": world.ids["hold_id"], "expires_at": VD})
    assert world.store.get(w.JOBS, world.job_id) is None
    with pytest.raises(l.Fenced):
        world.prepare(at=HELD + 2)


@pytest.mark.parametrize("hold_state", ["held", "expired", "settled"])
def test_a_hold_without_a_job_is_retained_in_every_state(world, hold_state):
    v.hold_verification(world.store, world.sid, envelope_micro_usd=1, at=HELD)
    cancel(world, HELD + 1)  # never_permitted placeholder, ledger fenced, no job
    if hold_state != "held":
        v.teardown(world.store, world.sid, at=VD)
    if hold_state == "settled":
        settle(world, 0, VD + 1)
    assert world.store.get(v.BUDGETS, world.sid)["holds"][world.ids["hold_id"]]["state"] == hold_state
    retained(world, "hold_without_job")


def test_a_never_authorized_record_with_a_cancelled_job_compacts_once_its_hold_settles(world):
    world.create()
    cancel(world, HELD + 1)
    assert l.read(world.store, world.job_id)["authorization"] is None
    retained(world, "hold_open")
    settle(world, None, HELD + 2)
    compacted(world)


# Replay, races and delayed calls -----------------------------------------------------------------

class OnlyLaunches(Store):
    """Counts launch transactions; any job or ledger read fails the test."""

    def __init__(self, inner):
        self.inner, self.transactions = inner, 0

    def get(self, collection, doc_id):
        assert collection == l.LAUNCHES, f"tombstone replay read {collection}"
        return self.inner.get(collection, doc_id)

    def transact(self, collection, doc_id, fn):
        self.transactions += 1
        return self.inner.transact(collection, doc_id, fn)


def test_tombstone_replay_writes_nothing_and_needs_no_supporting_record(world):
    never_permitted(world)
    lr.compact(world.store, world.job_id)
    world.store.delete(w.JOBS, world.job_id)  # test-only: replay must not depend on them
    world.store.delete(v.BUDGETS, world.sid)
    probe = OnlyLaunches(world.store)
    assert lr.compact(probe, world.job_id) == tombstone(world) and probe.transactions == 0
    assert lr.compactable(probe, world.job_id) == {"eligible": False, "code": None}


class Interleaved(Store):
    """Runs `hook` once, right after the first launch-record read (the caller's proof is then stale)."""

    def __init__(self, inner, hook):
        self.inner, self.hook = inner, hook

    def get(self, collection, doc_id):
        doc = self.inner.get(collection, doc_id)
        if collection == l.LAUNCHES and self.hook is not None:
            hook, self.hook = self.hook, None
            hook()
        return doc

    def transact(self, collection, doc_id, fn):
        return self.inner.transact(collection, doc_id, fn)


def test_a_tombstone_written_after_the_proof_is_returned_without_a_second_write(world):
    never_permitted(world)
    store = Interleaved(world.store, lambda: lr.compact(world.store, world.job_id))
    assert lr.compact(store, world.job_id) == tombstone(world)
    assert docs(world)[0] == tombstone(world)


def test_a_record_rewritten_after_the_proof_is_refused_unwritten(world):
    never_permitted(world)
    record = world.store.get(l.LAUNCHES, world.job_id)
    rewritten = copy.deepcopy(record)
    rewritten["authorization"]["envelope_micro_usd"] -= 1  # a privileged rewrite; still valid
    store = Interleaved(world.store, lambda: world.store.set(l.LAUNCHES, world.job_id, rewritten))
    with pytest.raises(lr.Retained) as caught:
        lr.compact(store, world.job_id)
    assert caught.value.code == "changed" and world.store.get(l.LAUNCHES, world.job_id) == rewritten


def test_callback_is_pure_reads_only_its_document_and_replays_a_tombstone(world):
    never_permitted(world)
    probe = Probe(world.store)
    assert lr.compact(probe, world.job_id) == tombstone(world)
    assert len(probe.callbacks) == 1
    with pytest.raises(l._Settled):
        probe.callbacks[0](tombstone(world))


def test_competing_compactions_and_stop_transitions_have_one_tombstone(world):
    record = permitted(world)
    w.cancel(world.store, world.job_id, at=FENCED)
    reply = inventory(record, as_of=HORIZON)
    confirm(world, reply, HORIZON)
    settle(world, 5, HORIZON + 1)
    calls = [lambda: lr.compact(world.store, world.job_id),
             lambda: lr.compact(world.store, world.job_id),
             lambda: l.fence(world.store, world.sid, "operator", at=HORIZON + 2),
             lambda: l.revoke_fence(world.store, world.job_id, world.profile_id, at=HORIZON + 2),
             lambda: confirm(world, reply, HORIZON + 2),
             lambda: l.reschedule(world.store, world.job_id, due_at=HORIZON + 10, at=HORIZON + 2)]
    outcomes = race(calls)
    assert docs(world)[0] == tombstone(world)
    assert outcomes[0] == outcomes[1] == tombstone(world)
    assert all(not isinstance(outcome, Exception) for outcome in outcomes), outcomes
    assert all(outcome == tombstone(world) or outcome["stop"] is not None for outcome in outcomes)


def test_delayed_owner_calls_cannot_resurrect_a_compacted_launch(world):
    never_permitted(world)
    job = world.store.get(w.JOBS, world.job_id)
    # A delayed authorize REPLAY: its early read already sees the authorized, fenced record (so it
    # makes no pre-read), and its transaction meets the tombstone. A paused pre-fence authorization
    # is the separate synchronized test below.
    store = Interleaved(world.store, lambda: lr.compact(world.store, world.job_id))
    with pytest.raises(l.Fenced):
        l.authorize(store, world.sid, world.profile_id, at=HELD)
    for call in (lambda: world.permit(at=PERMITTED),
                 lambda: world.begin(at=STARTED, grant=job["grant"]["id"]),
                 lambda: l.expire(world.store, world.job_id, at=VD)):
        assert l.read(world.store, world.job_id) == tombstone(world)
        try:
            out = call()
        except l.Fenced:
            continue
        assert out == tombstone(world)
    with pytest.raises(l.Fenced):
        world.prepare(at=HELD)
    with pytest.raises(Conflict):
        start(world, STARTED, STARTED)
    assert docs(world)[:2] == [tombstone(world), job]


class Paused(Store):
    """Blocks the first transaction on `collection` until released: the caller's pre-reads (and every
    decision input derived from them) are done, its transaction has not started."""

    def __init__(self, inner, collection):
        self.inner, self.collection = inner, collection
        self.reached, self.release = threading.Event(), threading.Event()

    def get(self, collection, doc_id):
        return self.inner.get(collection, doc_id)

    def transact(self, collection, doc_id, fn):
        if collection == self.collection and not self.reached.is_set():
            self.reached.set()
            assert self.release.wait(30), "paused call was never released"
        return self.inner.transact(collection, doc_id, fn)


@contextmanager
def paused(store, collection, call):
    """Pause after pre-reads; always release and join the worker, even if an assertion fails."""
    gate = Paused(store, collection)
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(call, gate)
        try:
            assert gate.reached.wait(30), "the call never reached its transaction"
            yield gate, future
        finally:
            gate.release.set()


def finish(gate, future):
    gate.release.set()
    return future.result(timeout=30)


def test_a_paused_pre_fence_authorization_cannot_reopen_a_compacted_launch(world):
    """authorize's pre-reads (_plan) saw the queued job and held hold; before its launch transaction,
    the session is cancelled, the hold settled and the record compacted; the resumed transaction meets
    the tombstone and refuses."""
    world.create()  # hold and queued job, without the launch path
    pc.register(world.store, world.profile_id, world.job_id)
    with paused(world.store, l.LAUNCHES,
                lambda store: l.authorize(store, world.sid, world.profile_id, at=HELD)) as (gate, future):
        assert world.store.get(l.LAUNCHES, world.job_id) is None  # the authorization has not committed
        cancel(world, HELD + 1)  # fence (unauthorized placeholder), budget fence, job cancelled
        settle(world, None, HELD + 2)
        job = world.store.get(w.JOBS, world.job_id)
        compacted(world)
        with pytest.raises(l.Fenced):
            finish(gate, future)
    assert docs(world)[:2] == [tombstone(world), job]


def test_a_jobless_hold_is_retained_because_a_paused_create_can_still_commit(world):
    """Why `hold_without_job` stays: a create whose pre-read saw the held hold before the cancellation
    commits a queued job after cancel, budget fence and settlement, with no deletion involved."""
    v.hold_verification(world.store, world.sid, envelope_micro_usd=1, at=HELD)
    authorization = {"worker_id": WORKER, "destination_id": "approved_host",
                     "deployment_digest": "sha256:" + "a" * 64, "artifact_ref": "scoped_blob",
                     "hold_id": world.ids["hold_id"], "expires_at": VD}
    with paused(world.store, w.JOBS, lambda store: w.create(
            store, world.seeded["ledger_id"], world.seeded["reservation_id"], at=HELD,
            authorization=authorization)) as (gate, future):
        cancel(world, HELD + 1)  # never_permitted placeholder, budget fenced, no job yet
        settle(world, 0, VD)  # a jobless hold settles only at VD
        assert world.store.get(w.JOBS, world.job_id) is None
        retained(world, "hold_without_job")
        job = finish(gate, future)
    assert job["status"] == "benchmark_queued" and world.store.get(w.JOBS, world.job_id) == job
    assert world.store.get(v.BUDGETS, world.sid)["holds"][world.ids["hold_id"]]["state"] == "settled"
    retained(world, "job_active")  # the record that would have been compacted is still there


def test_a_delayed_prepare_read_back_is_fenced_and_writes_nothing(world):
    """prepare's read-back of an authorization is recovery, never authority: it carries the fence."""
    never_permitted(world)
    before = docs(world)
    store = Interleaved(world.store, lambda: lr.compact(world.store, world.job_id))
    out = flow.prepare(store, world.seeded["ledger_id"], world.seeded["reservation_id"], world.profile_id,
                       worker_id=WORKER, artifact_ref="scoped_blob", at=HELD)
    assert out["launch"] == before[0] and out["launch"]["fence"] is not None
    assert docs(world) == [tombstone(world), *before[1:]]


def test_settled_replay_integrity_and_discovery_after_compaction(world):
    settled = never_permitted(world)
    lr.compact(world.store, world.job_id)
    assert settle(world, None, HELD + 3)["hold"] == settled["hold"]
    with pytest.raises(Conflict, match="different cost"):
        settle(world, 1, HELD + 3)
    audit = integrity.run_slice(world.store, phase="launches", at=VD, max_items=10)
    assert audit["reason"] == "exhausted" and audit["counts"]["tombstone"] == 1 and audit["findings"] == []
    due = world.store.due_page(l.LAUNCHES, {"kind": l.KIND}, "due_at", 2**40, limit=10)
    assert world.job_id not in [identity for identity, _ in due["items"]]


def test_storage_errors_propagate_without_stored_data(world):
    never_permitted(world)

    class Broken(Store):
        def get(self, collection, doc_id):
            if collection == v.BUDGETS:
                raise RuntimeError("storage unavailable")
            return world.store.get(collection, doc_id)

    with pytest.raises(RuntimeError, match="storage unavailable"):
        lr.compactable(Broken(), world.job_id)
    with pytest.raises(RuntimeError):
        lr.compact(Broken(), world.job_id)
    assert docs(world)[0]["kind"] == l.KIND
