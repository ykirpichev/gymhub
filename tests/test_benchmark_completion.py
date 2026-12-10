"""Completion storage crash/race contracts; synthetic trusted inputs, no execution or providers."""
import copy
from concurrent.futures import ThreadPoolExecutor

import pytest

from gymhub.envtasks.benchmarks import budgets as b, completion as q, contracts as c, editions as e, persistence as p, results as r
from gymhub.store import SqliteStore
from tests.test_benchmark_persistence import arena, setup, receive, append  # noqa: F401
from tests.test_benchmark_results import next_revision


def prepare(arena, *, parent=None, reason="initial"):
    store, ledger, key, record = setup(arena)
    receive(store, ledger, key, record)
    if parent is not None:
        record = {**record, "outcome": {"status": parent, "reward": None}}
        append(store, ledger, key, record)
    head = r.revision_id(record) if parent is not None else None
    identity = q.job_id(record["session_id"], head)
    hold = b.hold(store, record["session_id"], q.hold_key(identity), identity, 30, at=116, lease_sec=50)
    auth = {"worker_id": "worker", "destination_id": "approved_host", "deployment_digest": "sha256:" + "a" * 64,
            "artifact_ref": "scoped_blob", "hold_id": hold["hold_id"], "expires_at": 160}
    doc = q.create(store, ledger, key, expected_head=head, reason=reason, authorization=auth, at=120 if parent else 116)
    return store, ledger, key, doc, auth


def start(store, doc, **kw):
    return q.start(store, doc["id"], **{"worker_id": "worker", "grant_id": doc["grant"]["id"], "lease_id": "lease",
                                      "at": max(117, doc["grant"]["issued_at"]), "lease_sec": 20, **kw})


def report(doc, status="passed"):
    return {"schema": 1, "kind": "benchmark_completion_delivery", "grant_id": doc["grant"]["id"],
            "outcome": {"status": status, "reward": None}, "evidence_digest": "sha256:" + "e" * 64}


def accept(store, doc, **kw):
    return q.accept(store, doc["id"], report(doc), **{"worker_id": "worker", "lease_id": "lease", "at": 120, **kw})


def test_job_grant_and_hold_identity_are_stable_and_legacy_routes_refuse(arena):
    from gymhub import routing, jobqueue
    store, ledger, key, doc, auth = prepare(arena)
    assert routing.benchmark_job(doc)
    before = copy.deepcopy(doc)
    assert q.create(store, ledger, key, expected_head=None, reason="initial", authorization=auth, at=999) == doc
    assert store.get(q.JOBS, doc["id"]) == before
    assert jobqueue.lease(store, "worker", []) is None
    assert b.read(store, doc["binding"]["session_id"])["held_micro_usd"] == 30
    with pytest.raises(e.Conflict):
        q.create(store, ledger, key, expected_head=None, reason="initial", authorization={**auth, "worker_id": "other"}, at=116)
    assert store.get(q.JOBS, doc["id"]) == before


@pytest.mark.parametrize("status,terminal", [("passed", "benchmark_done"), ("failed", "benchmark_done"), ("infra_error", "benchmark_error")])
def test_accepted_proposal_is_board_built_and_publication_does_not_settle_budget(arena, status, terminal):
    store, ledger, key, doc, _ = prepare(arena)
    start(store, doc)
    saved = q.accept(store, doc["id"], report(doc, status), worker_id="worker", lease_id="lease", at=120)
    result = saved["accepted"]["proposal"]
    assert result["recorded_at"] == 120 and result["session_id"] == doc["binding"]["session_id"]
    assert result["cost"] == {"model_micro_usd": None, "compute_micro_usd": None, "model_source": "unknown", "compute_source": "unknown"}
    assert result["participation"] == {"declared_mode": "unknown", "evidence_level": "declared", "evidence_digest": None}
    assert p.read(store, ledger, key)["records"] == []
    final = q.publish(store, doc["id"], at=121)
    assert final["status"] == terminal and final["publication"]["state"] == "published"
    assert p.read(store, ledger, key)["records"] == [result]
    assert q.publish(store, doc["id"], at=999) == final
    assert b.read(store, doc["binding"]["session_id"])["held_micro_usd"] == 30


@pytest.mark.parametrize("after_commit", [False, True])
@pytest.mark.parametrize("boundary", ["accept", "append", "ack"])
def test_crash_or_lost_reply_recovers_exact_proposal_without_reexecution(arena, after_commit, boundary):
    store, ledger, key, doc, _ = prepare(arena)
    start(store, doc)
    if boundary != "accept":
        accept(store, doc)
    transact = store.transact
    target = p.JOURNALS if boundary == "append" else q.JOBS
    def crash(collection, identity, fn):
        if collection != target:
            return transact(collection, identity, fn)
        if after_commit:
            transact(collection, identity, fn)
        raise RuntimeError("simulated board crash")
    store.transact = crash
    with pytest.raises(RuntimeError):
        accept(store, doc) if boundary == "accept" else q.publish(store, doc["id"], at=121)
    store.transact = transact
    recovered = accept(store, doc, at=125)
    assert recovered["accepted"]["accepted_at"] == (125 if boundary == "accept" and not after_commit else 120)
    final = q.publish(store, doc["id"], at=126)
    assert p.read(store, ledger, key)["records"] == [final["accepted"]["proposal"]]


def test_identical_delivery_recovers_before_clock_expiry_and_cancellation_checks(arena):
    store, _, _, doc, _ = prepare(arena)
    start(store, doc)
    accept(store, doc)
    cancelled = q.cancel(store, doc["id"], at=121)
    assert cancelled["status"] == "benchmark_finishing"
    assert accept(store, doc, at=0) == cancelled
    assert accept(store, doc, at=999) == cancelled
    for change in ({"worker_id": "another"}, {"lease_id": "another"}):
        with pytest.raises(e.Conflict):
            accept(store, doc, at=999, **change)
    with pytest.raises(e.Conflict):
        q.accept(store, doc["id"], report(doc, "failed"), worker_id="worker", lease_id="lease", at=120)
    assert q.publish(store, doc["id"], at=121)["status"] == "benchmark_done"


@pytest.mark.parametrize("first", ["cancel", "expire"])
def test_cancelled_or_expired_execution_cannot_complete_or_restart(arena, first):
    store, _, _, doc, _ = prepare(arena)
    start(store, doc)
    if first == "cancel":
        saved = q.cancel(store, doc["id"], at=119)
    else:
        saved = q.expire(store, doc["id"], at=137)
    assert saved["status"] == "benchmark_cleanup"
    with pytest.raises(e.Conflict):
        accept(store, doc, at=138)
    with pytest.raises(e.Conflict):
        start(store, doc, at=138, lease_id="replacement")
    assert store.get(q.JOBS, doc["id"]) == saved


def test_acceptance_and_cancellation_race_has_one_atomic_winner(arena):
    store, ledger, key, doc, _ = prepare(arena)
    start(store, doc)
    def submit():
        try:
            return accept(SqliteStore(store.path), doc)
        except e.Conflict:
            current = store.get(q.JOBS, doc["id"])
            assert current["cancel"] and current["status"] == "benchmark_cleanup" and current["accepted"] is None
            return None
    def cancel():
        return q.cancel(SqliteStore(store.path), doc["id"], at=120)
    with ThreadPoolExecutor(max_workers=2) as pool:
        delivered, _ = list(pool.map(lambda fn: fn(), [submit, cancel]))
    final = q.publish(store, doc["id"], at=121)
    assert final["cancel"]
    assert (final["accepted"] is not None) == (delivered is not None)
    assert len(p.read(store, ledger, key)["records"]) == (delivered is not None)


def test_competing_deliveries_cannot_fork_a_job(arena):
    store, ledger, key, doc, _ = prepare(arena)
    start(store, doc)
    def deliver(number):
        try:
            value = {**report(doc), "evidence_digest": "sha256:" + str(number) * 64}
            return q.accept(SqliteStore(store.path), doc["id"], value, worker_id="worker", lease_id="lease", at=120)
        except e.Conflict:
            return None
    with ThreadPoolExecutor(max_workers=4) as pool:
        outcomes = list(pool.map(deliver, range(4)))
    assert sum(value is not None for value in outcomes) == 1
    q.publish(store, doc["id"], at=121)
    assert len(p.read(store, ledger, key)["records"]) == 1


def test_renewal_is_fenced_bounded_and_cannot_resurrect_or_shorten(arena):
    store, _, _, doc, _ = prepare(arena)
    start(store, doc)
    args = {"worker_id": "worker", "grant_id": doc["grant"]["id"], "lease_id": "lease", "at": 120}
    with pytest.raises(c.ContractError) as invalid:
        q.renew(store, doc["id"], **{**args, "lease_id": None})
    assert type(invalid.value) is c.ContractError
    for bad in ({"lease_id": "other"}, {"worker_id": "other"}, {"grant_id": "sha256:" + "f" * 64}, {"at": 137}):
        with pytest.raises(e.Conflict):
            q.renew(store, doc["id"], **{**args, **bad})
    renewed = q.renew(store, doc["id"], **args, lease_sec=30)
    assert renewed["lease"]["expires_at"] == 150
    assert q.renew(store, doc["id"], **{**args, "at": 118}, lease_sec=1) == renewed
    assert q.renew(store, doc["id"], **args, lease_sec=1000)["lease"]["expires_at"] == 160
    accept(store, doc)
    with pytest.raises(e.Conflict):
        q.renew(store, doc["id"], **args)


def test_transaction_callbacks_are_pure_and_repeatable(arena):
    store, _, _, doc, _ = prepare(arena)
    transact = store.transact
    def repeated(collection, identity, fn):
        def callback(current):
            before = copy.deepcopy(current)
            first = fn(current)
            assert current == before and fn(current) == first
            return fn(current)
        return transact(collection, identity, callback)
    store.transact = repeated
    start(store, doc)
    accept(store, doc)
    q.publish(store, doc["id"], at=121)


@pytest.mark.parametrize("reason,parent", [("reverification", "passed"), ("infrastructure_correction", "infra_error")])
def test_authorized_parent_and_purpose_are_immutable(arena, reason, parent):
    store, ledger, key, doc, auth = prepare(arena, parent=parent, reason=reason)
    start(store, doc)
    accept(store, doc, at=121)
    final = q.publish(store, doc["id"], at=122)
    assert final["status"] == "benchmark_done"
    assert len(p.read(store, ledger, key)["records"]) == 2
    assert q.create(store, ledger, key, expected_head=doc["binding"]["parent"]["id"], reason=reason, authorization=auth, at=999) == final
    wrong = "reverification" if reason == "infrastructure_correction" else "infrastructure_correction"
    with pytest.raises(c.ContractError):
        q.create(store, ledger, key, expected_head=doc["binding"]["parent"]["id"], reason=wrong, authorization=auth, at=122)


def test_publication_of_an_old_saved_revision_does_not_rewind_head(arena):
    store, ledger, key, doc, _ = prepare(arena)
    start(store, doc)
    accepted = accept(store, doc)
    first = accepted["accepted"]["proposal"]
    append(store, ledger, key, first)
    second = next_revision(first, recorded_at=125)
    append(store, ledger, key, second)
    assert q.publish(store, doc["id"], at=126)["status"] == "benchmark_done"
    assert p.read(store, ledger, key)["head"] == r.revision_id(second)


@pytest.mark.parametrize("damage", ["head", "context"])
def test_permanent_publication_failure_is_retained_without_hot_retry(arena, damage, monkeypatch):
    store, ledger, key, doc, _ = prepare(arena)
    start(store, doc)
    accepted = accept(store, doc)
    if damage == "head":
        append(store, ledger, key, {**accepted["accepted"]["proposal"], "recorded_at": 119})
    else:
        store.delete(e.TASKS, doc["binding"]["task_version_id"])
    final = q.publish(store, doc["id"], at=121)
    assert final["status"] == "benchmark_finishing"
    assert final["publication"]["state"] == ("conflict" if damage == "head" else "invalid")
    monkeypatch.setattr(p, "append", lambda *args, **kw: pytest.fail("permanent outcome was retried"))
    assert q.publish(store, doc["id"], at=999) == final


def test_transient_errors_have_durable_bounded_backoff_and_replay(arena, monkeypatch):
    store, ledger, key, doc, _ = prepare(arena)
    start(store, doc)
    saved = accept(store, doc)
    original = p.append
    def unavailable(*args, **kw):
        raise p.TransientPublicationError("private-detail")
    monkeypatch.setattr(p, "append", unavailable)
    final = q.publish(store, doc["id"], at=121)
    assert final["publication"] == {"state": "pending", "attempts": 1, "next_at": 123,
                                    "code": "storage_unavailable", "revision_id": None}
    assert q.publish(store, doc["id"], at=122) == final
    assert final["accepted"] == saved["accepted"]
    monkeypatch.setattr(p, "append", original)
    assert q.publish(store, doc["id"], at=123)["status"] == "benchmark_done"
    assert len(p.read(store, ledger, key)["records"]) == 1


def test_retry_exhaustion_becomes_operator_work(arena, monkeypatch):
    store, _, _, doc, _ = prepare(arena)
    start(store, doc)
    saved = accept(store, doc)
    def unavailable(*args, **kw):
        raise p.TransientPublicationError("private-detail")
    monkeypatch.setattr(p, "append", unavailable)
    for index in range(q.MAX_PUBLICATION_ATTEMPTS):
        saved = q.publish(store, doc["id"], at=saved["publication"]["next_at"])
        assert saved["publication"]["attempts"] == index + 1
    assert saved["publication"]["state"] == "invalid" and saved["publication"]["code"] == "retry_limit"
    assert q.publish(store, doc["id"], at=999999) == saved


@pytest.mark.parametrize("damage", ["proposal", "digest", "grant", "scope", "legacy_state", "oversize"])
def test_corrupt_jobs_never_publish_or_rebuild_evidence(arena, damage):
    store, ledger, key, doc, _ = prepare(arena)
    start(store, doc)
    saved = accept(store, doc)
    if damage == "proposal":
        saved["accepted"]["proposal"]["cost"]["model_source"] = "measured"
    elif damage == "digest":
        saved["accepted"]["delivery_digest"] = "sha256:" + "f" * 64
    elif damage == "grant":
        saved["grant"]["worker_id"] = "other"
    elif damage == "scope":
        saved["binding"]["task_version_id"] = "bt_" + "f" * 64
    elif damage == "legacy_state":
        saved["status"] = "running"
    else:
        saved["extra"] = "x" * (c.MAX_RECORD_BYTES + 1)
    store.set(q.JOBS, doc["id"], saved)
    with pytest.raises(c.ContractError):
        q.publish(store, doc["id"], at=121)
    assert store.get(q.JOBS, doc["id"]) == saved
    assert p.read(store, ledger, key)["records"] == []


def test_legacy_cancel_flag_refuses_acceptance_and_renewal_but_allows_cleanup(arena):
    store, _, _, doc, _ = prepare(arena)
    start(store, doc)
    store.set(q.JOBS, doc["id"], {"cancel": True}, merge=True)
    with pytest.raises(e.Conflict):
        accept(store, doc)
    with pytest.raises(e.Conflict):
        q.renew(store, doc["id"], worker_id="worker", grant_id=doc["grant"]["id"], lease_id="lease", at=120)
    assert q.cancel(store, doc["id"], at=121)["status"] == "benchmark_cleanup"


def test_expired_report_is_refused_before_any_sweep(arena):
    store, _, _, doc, _ = prepare(arena)
    running = start(store, doc)
    with pytest.raises(e.Conflict):
        accept(store, doc, at=137)
    assert store.get(q.JOBS, doc["id"]) == running


@pytest.mark.parametrize("change", [{"expires_at": 167}, {"expires_at": 116}, {"hold_id": "f" * 64},
                                    {"deployment_digest": "latest"}, {"artifact_ref": "../foreign"}])
def test_invalid_authorizations_never_create_jobs(arena, change):
    store, ledger, key, doc, auth = prepare(arena)
    store.delete(q.JOBS, doc["id"])
    with pytest.raises(c.ContractError):
        q.create(store, ledger, key, expected_head=None, reason="initial", authorization={**auth, **change}, at=116)
    assert store.get(q.JOBS, doc["id"]) is None


def test_grant_issuance_race_preserves_one_grant_and_its_shared_hold(arena):
    store, ledger, key, doc, auth = prepare(arena)
    store.delete(q.JOBS, doc["id"])
    def issue(number):
        try:
            return q.create(SqliteStore(store.path), ledger, key, expected_head=None, reason="initial",
                            authorization={**auth, "worker_id": "worker_" + str(number)}, at=116)
        except e.Conflict:
            return None
    with ThreadPoolExecutor(max_workers=4) as pool:
        outcomes = list(pool.map(issue, range(4)))
    winner, = [value for value in outcomes if value is not None]
    assert store.get(q.JOBS, doc["id"]) == winner
    assert b.read(store, doc["binding"]["session_id"])["held_micro_usd"] == 30


def test_forged_result_fields_and_malformed_rewards_are_rejected(arena):
    store, _, _, doc, _ = prepare(arena)
    running = start(store, doc)
    for extra in ({"participation": {}}, {"cost": {}}, {"recorded_at": 1},
                  {"outcome": {"status": "passed", "reward": {"numerator": 1, "denominator": 0}}}):
        with pytest.raises(c.ContractError):
            q.accept(store, doc["id"], {**report(doc), **extra}, worker_id="worker", lease_id="lease", at=120)
        assert store.get(q.JOBS, doc["id"]) == running


def test_unknown_publication_errors_leave_recovery_state_unchanged(arena, monkeypatch):
    store, _, _, doc, _ = prepare(arena)
    start(store, doc)
    saved = accept(store, doc)
    def broken(*args, **kw):
        raise TypeError("unexpected")
    monkeypatch.setattr(p, "append", broken)
    with pytest.raises(TypeError):
        q.publish(store, doc["id"], at=121)
    assert store.get(q.JOBS, doc["id"]) == saved


@pytest.mark.parametrize("boundary", ["read", "ack_before", "ack_after"])
def test_publication_read_and_ack_interruptions_are_typed_and_recoverable(arena, boundary):
    errors = pytest.importorskip("google.api_core.exceptions")
    store, ledger, key, doc, _ = prepare(arena)
    start(store, doc)
    saved = accept(store, doc)
    get, transact = store.get, store.transact
    failure = ValueError("private-sdk-wrapper")
    failure.__cause__ = errors.Aborted("private-detail")
    def unavailable(collection, identity):
        if collection == q.JOBS:
            raise failure
        return get(collection, identity)
    def interrupted(collection, identity, fn):
        if collection != q.JOBS:
            return transact(collection, identity, fn)
        if boundary == "ack_after":
            transact(collection, identity, fn)
        raise failure
    if boundary == "read":
        store.get = unavailable
    else:
        store.transact = interrupted
    with pytest.raises(p.TransientPublicationError) as caught:
        q.publish(store, doc["id"], at=121)
    assert caught.value.__cause__ is failure and "private" not in str(caught.value)
    store.get, store.transact = get, transact
    current = get(q.JOBS, doc["id"])
    assert current["accepted"] == saved["accepted"]
    assert q.publish(store, doc["id"], at=122)["status"] == "benchmark_done"
    assert p.read(store, ledger, key)["records"] == [saved["accepted"]["proposal"]]


def test_queued_grant_expiry_is_terminal_without_releasing_its_hold(arena):
    store, _, _, doc, _ = prepare(arena)
    assert q.expire(store, doc["id"], at=159) == doc
    cancelled = q.expire(store, doc["id"], at=160)
    assert cancelled["status"] == "benchmark_cancelled" and cancelled["cancel"]
    assert b.read(store, doc["binding"]["session_id"])["held_micro_usd"] == 30
    with pytest.raises(e.Conflict):
        start(store, doc, at=160)


@pytest.mark.parametrize("status", ["passed", "infra_error"])
def test_cancelling_published_work_preserves_the_terminal_record(arena, status):
    store, _, _, doc, _ = prepare(arena)
    start(store, doc)
    q.accept(store, doc["id"], report(doc, status), worker_id="worker", lease_id="lease", at=120)
    final = q.publish(store, doc["id"], at=121)
    assert q.cancel(store, doc["id"], at=122) == final
    assert store.get(q.JOBS, doc["id"]) == final


@pytest.mark.parametrize("metadata", [
    {"state": "pending", "code": "head_conflict", "attempts": 1, "next_at": 122},
    {"state": "conflict", "code": None, "attempts": 1, "next_at": 0},
    {"state": "invalid", "code": "retry_limit", "attempts": 1, "next_at": 0},
    {"state": "pending", "code": "storage_unavailable", "attempts": 32, "next_at": 122},
    {"state": "pending", "code": None, "attempts": 0, "next_at": 0},
])
def test_inconsistent_publication_metadata_cannot_reenable_blocked_work(arena, metadata):
    store, ledger, key, doc, _ = prepare(arena)
    start(store, doc)
    saved = accept(store, doc)
    saved["publication"].update(metadata)
    store.set(q.JOBS, doc["id"], saved)
    with pytest.raises(c.ContractError, match="metadata"):
        q.publish(store, doc["id"], at=123)
    assert store.get(q.JOBS, doc["id"]) == saved and p.read(store, ledger, key)["records"] == []
