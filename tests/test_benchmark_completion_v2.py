"""Schema-2 completion job (verification-window.md, acceptance tests 15-21) on synthetic records.

Freeze and admission still refuse schema 2, so the frozen v2 edition, bound admission, intent and
journal receipt come from the test-only fixtures in tests/test_benchmark_budgets_v2.py. Nothing here
freezes or admits a real v2 edition, starts a verifier or calls a provider. Numbers follow the
design's example A: C = 5M, H = 1M, Q = 600, V = 1800, admitted at 10 000, D = ends_at = 13 600,
receipt at D - 1 = 13 599, so S = 14 199 and VD = 15 999.
"""

import copy
import json
from concurrent.futures import ThreadPoolExecutor

import pytest

from gymhub.envtasks.benchmarks import (admission as a, budgets_v2 as v, completion as q, completion_v2 as w,
                                        contracts as c, editions as e, persistence as p, recovery, results as r)
from gymhub.store import SqliteStore
from tests.test_benchmark_budgets_v2 import D, H, Q, V, receive, seed, vh, ws
from tests.test_benchmark_completion import accept as accept_v1, prepare as prepare_v1, start as start_v1
from tests.test_benchmark_contracts import store, task  # noqa: F401
from tests.test_benchmark_persistence import arena  # noqa: F401

RECEIVED = D - 1
S, VD = RECEIVED + Q, RECEIVED + Q + V  # 14 199, 15 999
HELD = 13_700
STARTED = 13_720
R = STARTED + V  # 15 520
SETTLEABLE = ("cancelled", "cleanup", "finishing", "done")


def authorization(held, **change):
    return {"worker_id": "worker", "destination_id": "approved_host", "deployment_digest": "sha256:" + "a" * 64,
            "artifact_ref": "scoped_blob", "hold_id": held["hold_id"], "expires_at": held["expires_at"], **change}


def create(store, seeded, held, *, at=HELD, **change):
    return w.create(store, seeded["ledger_id"], seeded["reservation_id"],
                    authorization=authorization(held, **change), at=at)


def start(store, doc, *, at=STARTED, lease_sec=V, **kw):
    return w.start(store, doc["id"], **{"worker_id": "worker", "grant_id": doc["grant"]["id"], "lease_id": "lease",
                                        "at": at, "lease_sec": lease_sec, **kw})


def renew(store, doc, *, at, lease_sec=30, **kw):
    return w.renew(store, doc["id"], **{"worker_id": "worker", "grant_id": doc["grant"]["id"], "lease_id": "lease",
                                        "at": at, "lease_sec": lease_sec, **kw})


def report(doc, status="passed", evidence="e"):
    return {"schema": 1, "kind": "benchmark_completion_delivery", "grant_id": doc["grant"]["id"],
            "outcome": {"status": status, "reward": None}, "evidence_digest": "sha256:" + evidence * 64}


def accept(store, doc, *, at=15_000, status="passed", evidence="e", **kw):
    return w.accept(store, doc["id"], report(doc, status, evidence), **{"worker_id": "worker", "lease_id": "lease",
                                                                       "at": at, **kw})


def records(store, seeded):
    journal = store.get(p.JOURNALS, seeded["sid"])
    return journal["records"]


def settle(store, seeded, measured, *, at, evidence="stopped"):
    hold_id = v.verification_identity(seeded["sid"])["hold_id"]
    return v.settle(store, seeded["sid"], hold_id, measured, stop_evidence=evidence, at=at)


def stored(store, seeded):
    return store.get(q.JOBS, q.job_id(seeded["sid"], None)), store.get(v.BUDGETS, seeded["sid"])


@pytest.fixture
def opened(store, task):
    """Example A up to the verification hold: workspace 4M (expires at D), receipt at D - 1, workspace
    settled at 3.6M after D, verification hold at 13 700."""
    seeded = seed(store, task)
    sandbox = ws(store, seeded["sid"], "sandbox", 4_000_000)
    receive(store, seeded, RECEIVED)
    v.settle(store, seeded["sid"], sandbox["hold_id"], 3_600_000, stop_evidence="stopped", at=13_610)
    return store, seeded, vh(store, seeded["sid"], at=HELD)


@pytest.fixture
def queued(opened):
    store, seeded, held = opened
    return store, seeded, held, create(store, seeded, held)


@pytest.fixture
def running(queued):
    """Started at 13 720 with a lease reaching R = 15 520."""
    store, seeded, held, doc = queued
    return store, seeded, held, start(store, doc)


# 15. create binds the window and a fixed full-time grant.

def test_create_binds_the_window_and_a_fixed_full_time_grant(queued):
    store, seeded, held, doc = queued
    sid = seeded["sid"]
    ids = v.verification_identity(sid)
    assert (doc["schema"], doc["kind"], doc["action"], doc["requires"], doc["status"]) == (
        2, "benchmark_completion_job", "benchmark_verify", {"benchmark": "completion@2"}, "benchmark_queued")
    assert doc["binding"]["window"] == {"window_id": held["window"]["window_id"], "start_by": S, "deadline": VD,
                                        "queue_sec": Q, "grant_micro_usd": H}
    assert (doc["binding"]["parent"], doc["binding"]["reason"], doc["binding"]["deadline"]) == (None, "initial", D)
    grant = doc["grant"]
    assert (grant["issued_at"], grant["start_by"], grant["expires_at"], grant["hold_expires_at"],
            grant["verification_deadline"]) == (HELD, S, VD, VD, VD)
    assert VD > D  # the window may outlive the attempt deadline and ends_at
    assert (doc["id"], grant["hold_id"], grant["resource_id"]) == (ids["job_id"], ids["hold_id"], ids["resource"])
    assert ids["job_id"] == q.job_id(sid, None) and ids["resource"] == q.hold_key(ids["job_id"])
    assert ids["hold_id"] == a._hash({"hold_key": ids["resource"]})
    assert grant["id"] == c.digest({"schema": 2, "binding": doc["binding"],
                                    "grant": {k: x for k, x in grant.items() if k != "id"}})
    assert (doc["lease"], doc["cancel"], doc["accepted"]) == (None, False, None)
    # A replay returns the original grant without writing, even after S; a different one conflicts.
    assert create(store, seeded, held, at=VD + 1) == doc
    with pytest.raises(e.Conflict, match="different authorization"):
        create(store, seeded, held, worker_id="other")
    assert store.get(q.JOBS, doc["id"]) == doc


CREATE_REFUSALS = {
    "short-authorization": (lambda st, sd, h: create(st, sd, h, expires_at=VD - 1), c.ContractError, "exactly"),
    "long-authorization": (lambda st, sd, h: create(st, sd, h, expires_at=VD + 1), c.ContractError, "exactly"),
    "other-hold": (lambda st, sd, h: create(st, sd, h, hold_id="f" * 64), c.ContractError, "another hold"),
    "at-s": (lambda st, sd, h: create(st, sd, h, at=S), e.Conflict, "start allowance"),
    "before-receipt": (lambda st, sd, h: create(st, sd, h, at=RECEIVED - 1), e.Conflict, "precedes the receipt"),
    "before-hold": (lambda st, sd, h: create(st, sd, h, at=HELD - 1), e.Conflict, "live budget hold"),
    "fenced": (lambda st, sd, h: (v.fence(st, sd["sid"], "cancelled", at=HELD), create(st, sd, h, at=HELD + 1)),
               e.Conflict, "fenced"),
    "reverification": (lambda st, sd, h: w.create(st, sd["ledger_id"], sd["reservation_id"], authorization=authorization(h),
                                                  at=HELD, expected_head="br_" + "0" * 64, reason="reverification"),
                       c.ContractError, "no reverification"),
    "unknown-key": (lambda st, sd, h: create(st, sd, h, start_by=S), c.ContractError, "authorization"),
    "bad-artifact": (lambda st, sd, h: create(st, sd, h, artifact_ref="../foreign"), c.ContractError, "artifact_ref"),
}


@pytest.mark.parametrize("name", sorted(CREATE_REFUSALS))
def test_create_refusals_write_no_job(opened, name):
    store, seeded, held = opened
    refuse, error, message = CREATE_REFUSALS[name]
    ledger = store.get(v.BUDGETS, seeded["sid"])
    with pytest.raises(error, match=message):
        refuse(store, seeded, held)
    assert store.get(q.JOBS, q.job_id(seeded["sid"], None)) is None
    if name != "fenced":
        assert store.get(v.BUDGETS, seeded["sid"]) == ledger


def test_create_needs_a_receipt_and_the_verification_hold(store, task):
    seeded = seed(store, task)
    ids = v.verification_identity(seeded["sid"])
    held = {"hold_id": ids["hold_id"], "expires_at": VD}
    with pytest.raises(e.Conflict, match="receipt"):
        create(store, seeded, held)
    receive(store, seeded, RECEIVED)
    with pytest.raises(e.Conflict, match="budget hold"):
        create(store, seeded, held)
    ws(store, seeded["sid"], "sandbox", 1)  # a ledger without the verification hold
    with pytest.raises(e.Conflict, match="live budget hold"):
        create(store, seeded, held)
    assert store.get(q.JOBS, ids["job_id"]) is None


# 16. start before S fixes R; expire at S cancels a queued job.

@pytest.mark.parametrize("at, ok", [(S - 1, True), (S, False)])
def test_start_must_happen_before_s_and_fixes_the_run_deadline(queued, at, ok):
    store, seeded, held, doc = queued
    if ok:
        running = start(store, doc, at=at, lease_sec=30)
        assert running["status"] == "benchmark_running"
        assert running["lease"] == {"id": "lease", "started_at": at, "expires_at": at + 30, "run_deadline": at + V}
        assert at + V < VD
    else:
        with pytest.raises(e.Conflict, match="start allowance"):
            start(store, doc, at=at)
        assert store.get(q.JOBS, doc["id"]) == doc


def test_expire_at_s_cancels_a_queued_job_for_good(queued):
    store, seeded, held, doc = queued
    assert w.expire(store, doc["id"], at=S - 1) == doc
    cancelled = w.expire(store, doc["id"], at=S)
    assert (cancelled["status"], cancelled["cancel"], cancelled["lease"]) == ("benchmark_cancelled", True, None)
    for refuse in (lambda: start(store, doc, at=S - 1), lambda: start(store, doc, at=S + 1)):
        with pytest.raises(e.Conflict):
            refuse()
    assert store.get(q.JOBS, doc["id"]) == cancelled


# 17. renewals clamp to R; acceptance at or after R is refused (example E).

def test_renewals_clamp_to_the_run_deadline_and_never_shorten(queued):
    store, seeded, held, doc = queued
    running = start(store, doc, lease_sec=30)
    assert (running["lease"]["expires_at"], running["lease"]["run_deadline"]) == (STARTED + 30, R)
    renewed = renew(store, doc, at=13_740)
    assert renewed["lease"]["expires_at"] == 13_770
    assert renew(store, doc, at=13_745, lease_sec=1) == renewed  # a slower heartbeat never shortens
    assert renew(store, doc, at=13_760, lease_sec=10**9)["lease"]["expires_at"] == R
    assert renew(store, doc, at=R - 1, lease_sec=2**63 - 1)["lease"]["expires_at"] == R
    with pytest.raises(c.ContractError):
        renew(store, doc, at=R - 1, lease_sec=2**63)
    with pytest.raises(e.Conflict, match="lease is not live"):
        renew(store, doc, at=R)
    with pytest.raises(e.Conflict, match="lease is not live"):
        accept(store, doc, at=R)
    cleanup = w.expire(store, doc["id"], at=R)
    assert cleanup["status"] == "benchmark_cleanup" and cleanup["accepted"] is None
    assert R < VD and v.read(store, seeded["sid"])["by_kind"]["verification"]["held_micro_usd"] == H


def test_acceptance_at_the_last_second_before_r(running):
    store, seeded, held, doc = running
    accepted = accept(store, doc, at=R - 1)
    assert accepted["accepted"]["accepted_at"] == R - 1 and accepted["status"] == "benchmark_finishing"


# 18. Example A end to end, after ends_at.

def test_example_a_last_second_receipt_verified_and_published_after_ends_at(store, task):
    seeded = seed(store, task)
    sid = seeded["sid"]
    sandbox = ws(store, sid, "sandbox", 4_000_000)
    receive(store, seeded, RECEIVED)
    assert [h["kind"] for h in v.teardown(store, sid, at=D)] == ["workspace"]
    v.settle(store, sid, sandbox["hold_id"], 3_600_000, stop_evidence="stopped", at=13_610)
    held = vh(store, sid, at=HELD)
    doc = create(store, seeded, held)
    ids = v.verification_identity(sid)
    assert (doc["id"], doc["grant"]["hold_id"], doc["grant"]["resource_id"], held["resource"]) == (
        ids["job_id"], ids["hold_id"], ids["resource"], ids["resource"])
    running = start(store, doc, lease_sec=30)
    assert running["lease"]["expires_at"] == 13_750 and running["lease"]["run_deadline"] == R
    renew(store, doc, at=13_740)
    renew(store, doc, at=13_760, lease_sec=1500)
    accepted = accept(store, doc)
    proposal = accepted["accepted"]["proposal"]
    assert proposal["recorded_at"] == 15_000 > store.get(a.LEDGERS, seeded["ledger_id"])["context"]["ends_at"]
    assert (proposal["revision"], proposal["previous"], proposal["reason"], proposal["submitted_at"]) == (
        1, None, "initial", RECEIVED)
    assert proposal["cost"] == {"model_micro_usd": None, "model_source": "unknown",
                                "compute_micro_usd": None, "compute_source": "unknown"}
    assert records(store, seeded) == []
    final = w.publish(store, doc["id"], at=15_001)
    assert final["status"] == "benchmark_done" and final["publication"] == {
        "state": "published", "attempts": 0, "next_at": 0, "code": None, "revision_id": r.revision_id(proposal)}
    assert records(store, seeded) == [proposal]
    assert w.publish(store, doc["id"], at=99_999) == final and w.cancel(store, doc["id"], at=15_002) == final
    # The verification hold settles early only because the job is terminal (and the caller asserts the stop).
    settled = settle(store, seeded, 700_000, at=15_100)
    assert (settled["state"], settled["charged"], settled["settled_at"]) == ("settled", 700_000, 15_100)
    use = v.read(store, sid)
    assert (use["compute_micro_usd"], use["held_micro_usd"], use["over"]) == (4_300_000, 0, [])
    assert v.teardown(store, sid, at=VD) == []
    assert store.get(q.JOBS, doc["id"]) == final


# 19. Examples C and D: stopped work stays stopped, with no verdict.

@pytest.mark.parametrize("example", ["C", "D"])
def test_examples_c_and_d_stay_stopped_without_a_verdict(opened, example):
    store, seeded, held = opened
    if example == "C":
        doc = create(store, seeded, held, at=14_100)
        with pytest.raises(e.Conflict, match="start allowance"):
            start(store, doc, at=S)
        stopped = w.expire(store, doc["id"], at=S)
        assert stopped["status"] == "benchmark_cancelled"
        measured, evidence = None, "never_launched"
    else:
        doc = create(store, seeded, held)
        start(store, doc, lease_sec=30)
        renew(store, doc, at=13_740)
        stopped = w.expire(store, doc["id"], at=14_500)
        assert stopped["status"] == "benchmark_cleanup"
        with pytest.raises(e.Conflict, match="never launched"):
            settle(store, seeded, None, at=14_501, evidence="never_launched")
        measured, evidence = 300_000, "stopped"
    for refuse in (lambda: start(store, doc, at=14_150, lease_id="replacement"),
                   lambda: start(store, doc, at=14_150),
                   lambda: renew(store, doc, at=14_501),
                   lambda: accept(store, doc, at=14_501)):
        with pytest.raises(e.Conflict):
            refuse()
    assert create(store, seeded, held, at=14_150) == stopped  # no new grant
    assert w.expire(store, doc["id"], at=VD) == stopped
    assert w.cancel(store, doc["id"], at=14_600)["status"] == stopped["status"]
    assert w.publish(store, doc["id"], at=14_600)["accepted"] is None
    settled = settle(store, seeded, measured, at=14_601, evidence=evidence)
    assert settled["charged"] == (H if measured is None else measured)
    assert records(store, seeded) == []
    assert store.get(q.JOBS, doc["id"])["status"] == stopped["status"]


# Early settlement integrates a validated job snapshot; the stop assertion is still required.

@pytest.mark.parametrize("name", SETTLEABLE)
def test_early_verification_settlement_with_a_job_that_cannot_run_again(queued, name):
    store, seeded, held, doc = queued
    if name == "cancelled":
        job = w.cancel(store, doc["id"], at=13_701)
    else:
        start(store, doc)
        if name == "cleanup":
            job = w.cancel(store, doc["id"], at=13_721)
        else:
            job = accept(store, doc)
            if name == "done":
                job = w.publish(store, doc["id"], at=15_001)
    assert job["status"] == "benchmark_" + name
    before = store.get(q.JOBS, doc["id"])
    assert before == job
    with pytest.raises(c.ContractError, match="evidence"):
        settle(store, seeded, 1, at=15_100, evidence=None)
    if job["lease"] is not None:
        with pytest.raises(e.Conflict, match="never launched"):
            settle(store, seeded, 1, at=15_100, evidence="never_launched")
    settled = settle(store, seeded, 400_000, at=15_100)
    assert (settled["state"], settled["charged"]) == ("settled", 400_000)
    assert settle(store, seeded, 400_000, at=15_101) == settled
    with pytest.raises(e.Conflict, match="different cost"):
        settle(store, seeded, 400_001, at=15_101)
    assert store.get(q.JOBS, doc["id"]) == before  # settlement never touches the job


def test_cancelled_queued_job_settles_as_never_launched_and_cannot_relaunch(queued):
    store, seeded, held, doc = queued
    cancelled = w.cancel(store, doc["id"], at=13_701)
    assert cancelled["status"] == "benchmark_cancelled"
    assert settle(store, seeded, None, at=13_702, evidence="never_launched")["charged"] == H
    # Accounting replay never authorizes a launch: the hold replay is settled, and even a vanished
    # job could not be re-created over a settled hold.
    assert vh(store, seeded["sid"], at=13_703)["state"] == "settled"
    store.delete(q.JOBS, doc["id"])
    with pytest.raises(e.Conflict, match="live budget hold"):
        create(store, seeded, held, at=13_704)
    assert store.get(q.JOBS, doc["id"]) is None


@pytest.mark.parametrize("phase", ["none", "queued", "running"])
def test_early_settlement_refuses_a_missing_queued_or_running_job(opened, phase):
    store, seeded, held = opened
    if phase != "none":
        doc = create(store, seeded, held)
        if phase == "running":
            start(store, doc)
    before = store.get(v.BUDGETS, seeded["sid"])
    with pytest.raises(e.Conflict, match="early verification settlement"):
        settle(store, seeded, 1, at=14_000)
    assert store.get(v.BUDGETS, seeded["sid"]) == before
    assert settle(store, seeded, 1, at=VD)["state"] == "settled"  # late settlement needs no job


def test_early_settlement_refuses_a_corrupt_job_snapshot(running):
    store, seeded, held, doc = running
    cleanup = w.cancel(store, doc["id"], at=13_721)
    store.set(q.JOBS, doc["id"], {**cleanup, "requires": {"benchmark": "completion@1"}})
    before = store.get(v.BUDGETS, seeded["sid"])
    with pytest.raises(c.ContractError):
        settle(store, seeded, 1, at=13_722)
    assert store.get(v.BUDGETS, seeded["sid"]) == before


def test_settleable_refuses_a_job_bound_to_another_window(running):
    store, seeded, held, doc = running
    cleanup = w.cancel(store, doc["id"], at=13_721)
    ledger = store.get(v.BUDGETS, seeded["sid"])
    other = {**ledger, "window": {**ledger["window"], "window_id": "bw_" + "0" * 64}}
    with pytest.raises(e.Conflict, match="not bound"):
        w._settleable(cleanup, other, held["hold_id"], "stopped")
    with pytest.raises(e.Conflict, match="not bound"):
        w._settleable(cleanup, ledger, "f" * 64, "stopped")
    w._settleable(cleanup, ledger, held["hold_id"], "stopped")


# 20. Schema-1 jobs and readers stay separate.

def test_schema1_helpers_refuse_a_schema2_job_and_session(running):
    from gymhub import jobqueue, routing
    store, seeded, held, doc = running
    before = stored(store, seeded)
    with pytest.raises(c.ContractError, match="schema 1"):
        q._job(doc, doc["id"])
    legacy = [lambda: q.start(store, doc["id"], worker_id="worker", grant_id=doc["grant"]["id"], lease_id="lease", at=13_730),
              lambda: q.renew(store, doc["id"], worker_id="worker", grant_id=doc["grant"]["id"], lease_id="lease", at=13_730),
              lambda: q.accept(store, doc["id"], report(doc), worker_id="worker", lease_id="lease", at=13_730),
              lambda: q.cancel(store, doc["id"], at=13_730),
              lambda: q.expire(store, doc["id"], at=13_730),
              lambda: q.publish(store, doc["id"], at=13_730)]
    for refuse in legacy:
        with pytest.raises(c.ContractError):
            refuse()
    with pytest.raises(e.Conflict, match="admission is not enabled"):
        q.create(store, seeded["ledger_id"], seeded["reservation_id"], expected_head=None, reason="initial",
                 authorization=authorization(held), at=HELD)
    proposal = accept(store, doc)["accepted"]["proposal"]
    with pytest.raises(p.InvalidPublication) as typed:  # v1 append keeps refusing schema 2, typed
        p.append(store, seeded["ledger_id"], seeded["reservation_id"], proposal, expected_head=None, at=15_001)
    assert "admission is not enabled" in str(typed.value.__cause__)
    with pytest.raises(e.Conflict, match="admission is not enabled"):
        p.read(store, seeded["ledger_id"], seeded["reservation_id"])
    assert routing.benchmark_job(doc) and jobqueue.lease(store, "worker", []) is None
    assert records(store, seeded) == [] and before[1] == store.get(v.BUDGETS, seeded["sid"])


def test_schema2_helpers_refuse_a_schema1_job_and_session(arena):
    store, ledger, key, doc, auth = prepare_v1(arena)
    before = store.get(q.JOBS, doc["id"])
    with pytest.raises(c.ContractError, match="schema 2"):
        w._job(doc, doc["id"])
    for refuse in (lambda: start(store, doc, at=117), lambda: renew(store, doc, at=117),
                   lambda: accept(store, doc, at=117), lambda: w.cancel(store, doc["id"], at=117),
                   lambda: w.expire(store, doc["id"], at=999), lambda: w.publish(store, doc["id"], at=999)):
        with pytest.raises(c.ContractError):
            refuse()
    with pytest.raises(e.Conflict, match="schema-2"):
        w.create(store, ledger, key, authorization={**auth, "expires_at": 160}, at=116)
    assert store.get(q.JOBS, doc["id"]) == before
    start_v1(store, doc)
    proposal = accept_v1(store, doc)["accepted"]["proposal"]
    with pytest.raises(p.InvalidPublication) as typed:
        p._append_v2(store, ledger, key, proposal, expected_head=None, at=121)
    assert "schema-2" in str(typed.value.__cause__)
    assert p.read(store, ledger, key)["records"] == []
    assert q.publish(store, doc["id"], at=121)["status"] == "benchmark_done"  # v1 is unchanged


def test_recovery_publishes_accepted_schema2_evidence_after_vd(running):
    """Recovery dispatches a schema-2 record to completion_v2: publication after VD reads no ledger."""
    store, seeded, held, doc = running
    accepted = accept(store, doc)
    budget = store.get(v.BUDGETS, seeded["sid"])
    out = recovery.run_slice(store, at=VD + 1)
    assert out["reason"] == "exhausted" and out["counts"]["published"] == 1 and out["blocked"] == []
    assert store.get(q.JOBS, doc["id"])["status"] == "benchmark_done"
    assert records(store, seeded) == [accepted["accepted"]["proposal"]]
    assert store.get(v.BUDGETS, seeded["sid"]) == budget
    assert recovery.run_slice(store, at=VD + 2)["counts"]["attempted"] == 0


@pytest.mark.parametrize("schema", [3, True, 2.0])
def test_recovery_stops_for_an_operator_on_an_unsupported_schema(running, schema):
    store, seeded, held, doc = running
    accepted = {**accept(store, doc), "schema": schema}
    store.set(q.JOBS, doc["id"], accepted)
    with pytest.raises(recovery.RecoveryInterrupted) as stopped:
        recovery.run_slice(store, at=15_001)
    assert stopped.value.report["reason"] == "operator_required"
    assert stopped.value.report["continuation"]["after"] is None
    assert store.get(q.JOBS, doc["id"]) == accepted and records(store, seeded) == []


# 21 and refusals: corrupt jobs, oversized jobs and changed context.

def _regrant(doc):
    doc["grant"]["id"] = w._grant_id(doc["binding"], doc["grant"])


def _change(path, value, regrant=True):
    def apply(doc):
        target = doc
        for key in path[:-1]:
            target = target[key]
        target[path[-1]] = value(target[path[-1]]) if callable(value) else value
        if regrant:
            _regrant(doc)
    return apply


JOB_TAMPER = {
    "schema-1": _change(("schema",), 1, regrant=False),
    "legacy-requires": _change(("requires",), {"benchmark": "completion@1"}, regrant=False),
    "grant-id": _change(("grant", "id"), "sha256:" + "f" * 64, regrant=False),
    "grant-start-by": _change(("grant", "start_by"), S + 1),
    "grant-short-expiry": _change(("grant", "expires_at"), VD - 1),
    "grant-hold-expiry": _change(("grant", "hold_expires_at"), D),
    "grant-deadline": _change(("grant", "verification_deadline"), min(D, RECEIVED + V)),
    "grant-resource": _change(("grant", "resource_id"), "elsewhere"),
    "grant-hold": _change(("grant", "hold_id"), "f" * 64),
    "grant-issued-after-s": _change(("grant", "issued_at"), S),
    "grant-v1-shape": lambda doc: (doc["grant"].pop("start_by"), _regrant(doc)),
    "window-deadline": _change(("binding", "window", "deadline"), VD + 1),
    "window-id": _change(("binding", "window", "window_id"), "bw_" + "0" * 64),
    "window-queue": _change(("binding", "window", "queue_sec"), Q + 1),
    "window-grant": _change(("binding", "window", "grant_micro_usd"), 0),
    "window-missing": lambda doc: (doc["binding"].pop("window"), _regrant(doc)),
    "binding-reason": _change(("binding", "reason"), "reverification"),
    "lease-run-deadline": _change(("lease", "run_deadline"), R + 1, regrant=False),
    "lease-past-run-deadline": _change(("lease", "expires_at"), R + 1, regrant=False),
    "lease-started-at-s": lambda doc: doc["lease"].update(started_at=S, run_deadline=S + V, expires_at=S + 1),
    "lease-v1-shape": lambda doc: doc["lease"].pop("run_deadline"),
    "status": _change(("status",), "benchmark_queued", regrant=False),
    "cancel-flag": _change(("cancel",), 1, regrant=False),
    "oversized": _change(("extra",), "x" * (c.MAX_RECORD_BYTES + 1), regrant=False),
}


def _job_ops(store, seeded, held, doc):
    return {
        "start": lambda: start(store, doc, at=13_730),
        "renew": lambda: renew(store, doc, at=13_730),
        "accept": lambda: accept(store, doc, at=13_730),
        "cancel": lambda: w.cancel(store, doc["id"], at=13_730),
        "expire": lambda: w.expire(store, doc["id"], at=R),
        "publish": lambda: w.publish(store, doc["id"], at=13_730),
        "settle": lambda: settle(store, seeded, 1, at=13_730),
        "create": lambda: create(store, seeded, held),
    }


@pytest.mark.parametrize("op", ["start", "renew", "accept", "cancel", "expire", "publish", "settle", "create"])
@pytest.mark.parametrize("name", sorted(JOB_TAMPER))
def test_every_operation_refuses_a_corrupt_job_and_writes_nothing(running, name, op):
    store, seeded, held, doc = running
    damaged = copy.deepcopy(doc)
    JOB_TAMPER[name](damaged)
    store.set(q.JOBS, doc["id"], damaged)
    ledger = store.get(v.BUDGETS, seeded["sid"])
    with pytest.raises((c.ContractError, e.Conflict)):
        _job_ops(store, seeded, held, doc)[op]()
    assert store.get(q.JOBS, doc["id"]) == damaged and store.get(v.BUDGETS, seeded["sid"]) == ledger
    assert records(store, seeded) == []


ACCEPTED_TAMPER = {
    "proposal": lambda doc: doc["accepted"]["proposal"]["cost"].update(model_source="measured", model_micro_usd=1),
    "proposal-time": lambda doc: doc["accepted"]["proposal"].update(recorded_at=15_001),
    "accepted-after-lease": lambda doc: doc["accepted"].update(accepted_at=R),
    "digest": lambda doc: doc["accepted"].update(delivery_digest="sha256:" + "f" * 64),
    "publication": lambda doc: doc["publication"].update(state="pending", code="head_conflict", attempts=1,
                                                         next_at=15_002),
    "published-early": lambda doc: doc["publication"].update(state="published", next_at=0,
                                                             revision_id=doc["accepted"]["revision_id"]),
}


@pytest.mark.parametrize("name", sorted(ACCEPTED_TAMPER))
def test_corrupt_accepted_evidence_never_publishes_or_settles(running, name):
    store, seeded, held, doc = running
    damaged = accept(store, doc)
    ACCEPTED_TAMPER[name](damaged)
    store.set(q.JOBS, doc["id"], damaged)
    ledger = store.get(v.BUDGETS, seeded["sid"])
    for refuse in (lambda: w.publish(store, doc["id"], at=15_001), lambda: accept(store, doc, at=15_001),
                   lambda: w.cancel(store, doc["id"], at=15_001), lambda: settle(store, seeded, 1, at=15_001)):
        with pytest.raises(c.ContractError):
            refuse()
    assert store.get(q.JOBS, doc["id"]) == damaged and store.get(v.BUDGETS, seeded["sid"]) == ledger
    assert records(store, seeded) == []


def _fence_garbage(store, seeded):
    ledger = store.get(v.BUDGETS, seeded["sid"])
    store.set(v.BUDGETS, seeded["sid"], {**ledger, "fence": {"reason": "paused", "at": 13_725}})


def _other_receipt(store, seeded):
    receive(store, seeded, RECEIVED, artifact="sha256:" + "f" * 64)


def _intent(store, seeded):
    intent = store.get(a.INTENTS, seeded["sid"])
    store.set(a.INTENTS, seeded["sid"], {**intent, "deadline": intent["deadline"] + 1})


def _policy(store, seeded):
    edition = store.get(e.EDITIONS, "window")
    edition["policy"]["verification"]["queue_sec"] = Q + 1
    edition["policy_digest"] = c.digest(edition["policy"])
    store.set(e.EDITIONS, "window", edition)


CONTEXT_DAMAGE = {"ledger-fence": _fence_garbage, "receipt": _other_receipt, "intent": _intent, "policy": _policy,
                  "ledger-deleted": lambda store, seeded: store.delete(v.BUDGETS, seeded["sid"]),
                  "hold-settled": lambda store, seeded: _settled_under_running_job(store, seeded)}


def _settled_under_running_job(store, seeded):
    ledger = store.get(v.BUDGETS, seeded["sid"])
    hold = ledger["holds"][v.verification_identity(seeded["sid"])["hold_id"]]
    hold.update(state="settled", settled_at=13_725, measured=1, charged=1)
    store.set(v.BUDGETS, seeded["sid"], ledger)


@pytest.mark.parametrize("damage", sorted(CONTEXT_DAMAGE))
def test_changed_context_refuses_new_execution_authority_but_not_cleanup(running, damage):
    store, seeded, held, doc = running
    renewed = renew(store, doc, at=13_724)
    CONTEXT_DAMAGE[damage](store, seeded)
    for refuse in (lambda: start(store, doc, at=13_730), lambda: renew(store, doc, at=13_730),
                   lambda: accept(store, doc, at=13_730)):
        with pytest.raises((e.Conflict, c.ContractError)):
            refuse()
    assert store.get(q.JOBS, doc["id"]) == renewed
    # Stopping work by ID never depends on a healthy ledger, admission or journal.
    assert w.expire(store, doc["id"], at=13_731) == renewed
    assert w.cancel(store, doc["id"], at=13_731)["status"] == "benchmark_cleanup"


@pytest.mark.parametrize("damage", sorted(CONTEXT_DAMAGE))
def test_accepted_evidence_recovers_without_a_healthy_context(running, damage):
    store, seeded, held, doc = running
    accepted = accept(store, doc)
    CONTEXT_DAMAGE[damage](store, seeded)
    assert accept(store, doc, at=0) == accepted and accept(store, doc, at=10**9) == accepted
    with pytest.raises(e.Conflict, match="another completion"):
        accept(store, doc, at=15_001, evidence="f")
    assert w.cancel(store, doc["id"], at=15_001) == {**accepted, "cancel": True}
    final = w.publish(store, doc["id"], at=15_002)
    if damage in ("receipt", "policy"):  # the journal's own context is invalid: typed, retained
        assert final["status"] == "benchmark_finishing" and final["publication"] == {
            "state": "invalid", "attempts": 1, "next_at": 0, "code": "invalid_publication", "revision_id": None}
        assert w.publish(store, doc["id"], at=99_999) == final
    else:  # publication reads neither the budget ledger nor the intent
        assert final["status"] == "benchmark_done"
        assert records(store, seeded) == [accepted["accepted"]["proposal"]]


# Fence: new execution authority stops; accepted evidence stays publishable.

def test_fence_refuses_start_renew_and_fresh_acceptance_but_not_cleanup(running):
    store, seeded, held, doc = running
    v.fence(store, seeded["sid"], "account_deleted", at=14_000)
    for refuse in (lambda: start(store, doc, at=14_001), lambda: renew(store, doc, at=14_001),
                   lambda: accept(store, doc, at=14_001)):
        with pytest.raises(e.Conflict, match="fenced"):
            refuse()
    assert store.get(q.JOBS, doc["id"]) == doc
    cleanup = w.cancel(store, doc["id"], at=14_002)
    assert cleanup["status"] == "benchmark_cleanup"
    assert settle(store, seeded, 200_000, at=14_003)["charged"] == 200_000


def test_fence_before_start_refuses_the_queued_job(queued):
    store, seeded, held, doc = queued
    v.fence(store, seeded["sid"], "cancelled", at=13_701)
    with pytest.raises(e.Conflict, match="fenced"):
        start(store, doc, at=13_702)
    assert w.cancel(store, doc["id"], at=13_703)["status"] == "benchmark_cancelled"


def test_late_accepted_evidence_survives_fence_cancel_deadline_and_vd(running):
    store, seeded, held, doc = running
    accepted = accept(store, doc, at=R - 1)
    v.fence(store, seeded["sid"], "account_deleted", at=R)
    assert w.cancel(store, doc["id"], at=R)["status"] == "benchmark_finishing"
    assert w.expire(store, doc["id"], at=10**6)["status"] == "benchmark_finishing"
    assert accept(store, doc, at=10**6)["accepted"] == accepted["accepted"]
    final = w.publish(store, doc["id"], at=VD + 1000)
    assert final["status"] == "benchmark_done" and records(store, seeded) == [accepted["accepted"]["proposal"]]


# Publication metadata is typed and bounded; no raw exception text is stored.

def test_transient_publication_failure_is_typed_bounded_and_recoverable(running, monkeypatch):
    store, seeded, held, doc = running
    accepted = accept(store, doc)

    def unavailable(*args, **kw):
        raise p.TransientPublicationError("private-detail")

    monkeypatch.setattr(p, "_append_v2", unavailable)
    pending = w.publish(store, doc["id"], at=15_001)
    assert pending["publication"] == {"state": "pending", "attempts": 1, "next_at": 15_003,
                                      "code": "storage_unavailable", "revision_id": None}
    assert "private" not in json.dumps(store.get(q.JOBS, doc["id"]))
    assert w.publish(store, doc["id"], at=15_002) == pending
    monkeypatch.undo()
    assert w.publish(store, doc["id"], at=15_003)["status"] == "benchmark_done"
    assert records(store, seeded) == [accepted["accepted"]["proposal"]]


def test_unknown_publication_errors_leave_the_job_unchanged(running, monkeypatch):
    store, seeded, held, doc = running
    accepted = accept(store, doc)
    monkeypatch.setattr(p, "_append_v2", lambda *args, **kw: (_ for _ in ()).throw(TypeError("private")))
    with pytest.raises(TypeError):
        w.publish(store, doc["id"], at=15_001)
    assert store.get(q.JOBS, doc["id"]) == accepted


# Response loss, pure callbacks and races (SQLite here; tests/test_benchmark_firestore.py runs the
# shared-backend versions on the emulator).

@pytest.mark.parametrize("boundary", ["create", "start", "accept", "append", "ack"])
def test_lost_responses_recover_the_committed_state(opened, boundary):
    store, seeded, held = opened
    transact = store.transact
    target = p.JOURNALS if boundary == "append" else q.JOBS

    def lost(collection, identity, fn):
        saved = transact(collection, identity, fn)
        if collection == target:
            raise RuntimeError("reply lost after commit")
        return saved

    def once(steps, action):
        if boundary in steps:
            store.transact = lost
            try:
                with pytest.raises(RuntimeError):
                    action()
            finally:
                store.transact = transact

    once({"create"}, lambda: create(store, seeded, held))
    doc = create(store, seeded, held, at=HELD + 5)
    assert doc["grant"]["issued_at"] == (HELD if boundary == "create" else HELD + 5)
    once({"start"}, lambda: start(store, doc))
    started = start(store, doc, at=STARTED + 5)["lease"]["started_at"]
    assert started == (STARTED if boundary == "start" else STARTED + 5)
    once({"accept"}, lambda: accept(store, doc))
    accepted = accept(store, doc, at=15_005)
    assert accepted["accepted"]["accepted_at"] == (15_000 if boundary == "accept" else 15_005)
    once({"append", "ack"}, lambda: w.publish(store, doc["id"], at=15_006))
    final = w.publish(store, doc["id"], at=15_007)
    assert final["status"] == "benchmark_done"
    assert records(store, seeded) == [accepted["accepted"]["proposal"]]


def test_transaction_callbacks_are_pure_and_repeatable(opened):
    store, seeded, held = opened
    transact = store.transact

    def repeated(collection, identity, fn):
        def callback(current):
            before = copy.deepcopy(current)
            first = fn(current)
            assert current == before and fn(copy.deepcopy(current)) == first
            return fn(current)
        return transact(collection, identity, callback)

    store.transact = repeated
    doc = create(store, seeded, held)
    start(store, doc, lease_sec=30)
    renew(store, doc, at=13_740, lease_sec=2000)
    accept(store, doc)
    w.publish(store, doc["id"], at=15_001)
    settle(store, seeded, 1, at=15_002)
    store.transact = transact
    assert store.get(q.JOBS, doc["id"])["status"] == "benchmark_done"
    assert v.read(store, seeded["sid"])["by_kind"]["verification"]["compute_micro_usd"] == 1


@pytest.mark.parametrize("stop", ["expire", "cancel"])
def test_stop_callbacks_are_pure_under_retry(queued, stop):
    store, seeded, held, doc = queued
    transact = store.transact

    def repeated(collection, identity, fn):
        def callback(current):
            before = copy.deepcopy(current)
            first = fn(current)
            assert current == before and fn(copy.deepcopy(current)) == first
            return first
        return transact(collection, identity, callback)

    store.transact = repeated
    if stop == "cancel":
        start(store, doc)
        assert w.cancel(store, doc["id"], at=13_730)["status"] == "benchmark_cleanup"
    else:
        assert w.expire(store, doc["id"], at=S)["status"] == "benchmark_cancelled"
    assert settle(store, seeded, 1, at=S + 1)["state"] == "settled"


def _none_on_conflict(fn):
    try:
        return fn()
    except e.Conflict:
        return None


def test_grant_issuance_race_keeps_one_grant(opened):
    store, seeded, held = opened
    with ThreadPoolExecutor(max_workers=4) as pool:
        outcomes = list(pool.map(lambda n: _none_on_conflict(
            lambda: create(SqliteStore(store.path), seeded, held, worker_id=f"worker_{n}")), range(4)))
    winner, = [doc for doc in outcomes if doc is not None]
    assert store.get(q.JOBS, winner["id"]) == winner


def test_competing_starts_assign_one_lease(queued):
    store, seeded, held, doc = queued
    with ThreadPoolExecutor(max_workers=4) as pool:
        outcomes = list(pool.map(lambda n: _none_on_conflict(
            lambda: start(SqliteStore(store.path), doc, lease_id=f"lease_{n}")), range(4)))
    winner, = [value for value in outcomes if value is not None]
    assert store.get(q.JOBS, doc["id"]) == winner


def test_competing_deliveries_and_cancellation_have_one_atomic_outcome(running):
    store, seeded, held, doc = running
    calls = [lambda n=n: accept(SqliteStore(store.path), doc, evidence=str(n)) for n in range(4)]
    calls.append(lambda: w.cancel(SqliteStore(store.path), doc["id"], at=15_000))
    with ThreadPoolExecutor(max_workers=5) as pool:
        outcomes = list(pool.map(lambda call: _none_on_conflict(call), calls))
    accepted = [value for value in outcomes[:4] if value is not None]
    assert len(accepted) <= 1
    final = w.publish(store, doc["id"], at=15_001)
    assert final["cancel"] and (final["accepted"] is not None) == bool(accepted)
    assert len(records(store, seeded)) == len(accepted)



def test_accepted_replay_never_reads_unavailable_context(running):
    store, seeded, held, doc = running
    saved = accept(store, doc)
    get = store.get
    def job_only(collection, identity):
        if collection != q.JOBS:
            raise RuntimeError("context storage unavailable")
        return get(collection, identity)
    store.get = job_only
    try:
        assert accept(store, doc, at=VD + 1) == saved
        with pytest.raises(e.Conflict, match="already accepted"):
            accept(store, doc, at=VD + 1, evidence="f")
    finally:
        store.get = get
    assert store.get(q.JOBS, doc["id"]) == saved


def test_fresh_acceptance_does_not_hide_context_outage(running):
    store, seeded, held, doc = running
    get = store.get
    def unavailable(collection, identity):
        if collection == v.BUDGETS:
            raise RuntimeError("context storage unavailable")
        return get(collection, identity)
    store.get = unavailable
    try:
        with pytest.raises(RuntimeError, match="context storage unavailable"):
            accept(store, doc)
    finally:
        store.get = get
    assert store.get(q.JOBS, doc["id"]) == doc
