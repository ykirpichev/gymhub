"""The same Arena persistence contracts on SQLite and a real local Firestore emulator.

The Firestore half refuses non-loopback endpoints and always uses a demo project. No ADC,
production database, provider calls or gym content is needed. CI requires the emulator half.
"""

import copy
import os
import re
import uuid
from concurrent.futures import ThreadPoolExecutor

import pytest

from gymhub.envtasks.benchmarks import admission as a, budgets as b, contracts as c, editions as e, persistence as p
from gymhub.store import FirestoreStore, PrefixedStore, SqliteStore
from tests import test_benchmark_contracts as contracts_tests
from tests.test_benchmark_contracts import policy, task  # noqa: F401
from tests.test_benchmark_results import next_revision, result


@pytest.fixture(params=["sqlite", "firestore"])
def backend(request, tmp_path):
    if request.param == "sqlite":
        yield SqliteStore(tmp_path / "arena.db")
        return
    endpoint = os.environ.get("FIRESTORE_EMULATOR_HOST", "")
    if not endpoint:
        if os.environ.get("GYMHUB_FIRESTORE_TESTS") == "required":
            pytest.fail("Firestore integration is required but FIRESTORE_EMULATOR_HOST is absent")
        pytest.skip("local Firestore emulator is not running")
    if not re.fullmatch(r"127\.0\.0\.1:[0-9]{1,5}", endpoint):
        pytest.fail("Firestore integration requires an explicit IPv4 loopback emulator endpoint")
    from google.auth.credentials import AnonymousCredentials
    store = FirestoreStore(project="demo-gymhub-tests")
    assert isinstance(store.client._credentials, AnonymousCredentials)
    isolated = PrefixedStore(store, "arena-test-" + uuid.uuid4().hex + "-")
    try:
        yield isolated
    finally:
        store.client.close()



def test_count_on_each_backend(backend):
    scoped = PrefixedStore(backend, "course-")
    assert scoped.count_where("problems", "gym", "a") == 0
    backend.set("problems", "other", {"gym": "a"})
    for slug, gym in (("one", "a"), ("two", "a"), ("three", "b")):
        scoped.set("problems", slug, {"gym": gym})
    assert scoped.count_where("problems", "gym", "a") == 2


def race_then_retry_aborted(operations):
    """Firestore may exhaust its bounded SDK retries. Retry only an explicit ABORTED
    operation after the concurrent writers settle, keeping its original idempotency key/head.
    Unexpected failures and a second abort propagate; no failed call is counted as a winner.
    """
    def run(operation):
        try:
            return False, operation()
        except (ValueError, p.TransientPublicationError) as exc:
            from google.api_core.exceptions import Aborted
            cause = exc.__cause__
            if isinstance(exc, p.TransientPublicationError) and isinstance(cause, ValueError):
                cause = cause.__cause__
            if not isinstance(cause, Aborted):
                raise
            return True, operation

    with ThreadPoolExecutor(max_workers=len(operations)) as pool:
        outcomes = list(pool.map(run, operations))
    return [value() if aborted else value for aborted, value in outcomes]


def admitted(store, task):
    published = e.publish_task(store, task)
    frozen = e.freeze(store, "round", expected_digest=e.save_draft(store, "round", policy(task))["policy_digest"])
    ticket = a.reserve(store, "round", "entrant", published["id"], "first", at=110)
    intent = a.bind(store, ticket["ledger_id"], ticket["reservation_id"], at=111)
    record = result(session_id=intent["session_id"], task_version_id=published["id"],
                    policy_digest=frozen["policy_digest"], verifier_digest=c.digest(task["verifier"]))
    return ticket, record


def test_immutable_editions_and_legacy_record_round_trip(backend, task):
    contracts_tests.test_publish_is_immutable_and_freeze_preserves_legacy_records(backend, task)
    legacy = {"schema": 1, "custom": {"old": None, "a.b": {"future": [1, "x"]}}, "status": "active"}
    backend.set("sessions", "old-session", legacy)
    assert backend.get("sessions", "old-session") == legacy
    backend.transact("sessions", "old-session", lambda value: {**value, "status": "saved"})
    assert backend.get("sessions", "old-session") == {**legacy, "status": "saved"}


def test_stale_policy_edits_and_missing_versions_fail_closed(backend, task):
    contracts_tests.test_missing_task_and_corrupt_policy_cannot_freeze(backend, task)


def test_whole_document_transactions_remove_nested_keys_and_rollback(backend):
    backend.set("scope", "one", {"nested": {"keep": 1, "remove": 2}})
    backend.transact("scope", "one", lambda _: {"nested": {"keep": 3}})
    assert backend.get("scope", "one") == {"nested": {"keep": 3}}

    def aborted(current):
        current["nested"]["keep"] = 99
        raise RuntimeError("abort")

    with pytest.raises(RuntimeError):
        backend.transact("scope", "one", aborted)
    assert backend.get("scope", "one") == {"nested": {"keep": 3}}


def test_concurrent_admission_enforces_cap_and_idempotency(backend, task):
    published = e.publish_task(backend, task)
    draft = e.save_draft(backend, "round", policy(task))
    e.freeze(backend, "round", expected_digest=draft["policy_digest"])

    def reserve(number):
        try:
            return a.reserve(backend, "round", "entrant", published["id"], f"key-{number}", at=110)
        except e.Conflict:
            return None

    tickets = [ticket for ticket in race_then_retry_aborted([lambda n=n: reserve(n) for n in range(4)])
               if ticket is not None]
    assert len(tickets) == 2
    ledger = backend.get(a.LEDGERS, tickets[0]["ledger_id"])
    assert len(ledger["entries"]) == 2
    intents = race_then_retry_aborted([
        lambda: a.bind(backend, tickets[0]["ledger_id"], tickets[0]["reservation_id"], at=111) for _ in range(4)])
    assert all(intent == intents[0] for intent in intents)
    backend.delete(a.INTENTS, intents[0]["session_id"])
    recovered = a.reconcile(backend, ledger["id"], at=200)
    assert recovered["intents"] == [intents[0]] and len(recovered["released"]) == 1


def test_receipt_and_result_history_survive_response_loss(backend, task):
    ticket, record = admitted(backend, task)
    ledger, key = ticket["ledger_id"], ticket["reservation_id"]
    receipt = p.receive(backend, ledger, key, record["artifact_digest"], entrant_id="entrant", at=115)
    assert p.receive(backend, ledger, key, record["artifact_digest"], entrant_id="entrant", at=999) == receipt
    first = p.append(backend, ledger, key, record, expected_head=None, at=record["recorded_at"])
    second = next_revision(record, recorded_at=250)
    head = p.append(backend, ledger, key, second, expected_head=first["head"], at=250)["head"]
    assert p.append(backend, ledger, key, record, expected_head=None, at=record["recorded_at"])["head"] == head
    assert p.read(backend, ledger, key)["records"] == [record, second]
    before = p.read(backend, ledger, key)
    transact = backend.transact

    def lost_reply(collection, identity, fn):
        transact(collection, identity, fn)
        raise RuntimeError("reply lost after commit")

    backend.transact = lost_reply
    third = next_revision(second, recorded_at=251)
    try:
        with pytest.raises(RuntimeError):
            p.append(backend, ledger, key, third, expected_head=head, at=251)
    finally:
        backend.transact = transact
    p.append(backend, ledger, key, third, expected_head=head, at=251)
    assert p.read(backend, ledger, key)["records"] == before["records"] + [third]


def test_concurrent_results_cannot_fork_and_receipt_is_immutable(backend, task):
    ticket, first = admitted(backend, task)
    ledger, key = ticket["ledger_id"], ticket["reservation_id"]
    p.receive(backend, ledger, key, first["artifact_digest"], entrant_id="entrant", at=115)
    head = p.append(backend, ledger, key, first, expected_head=None, at=120)["head"]

    def append(number):
        try:
            return p.append(backend, ledger, key, next_revision(first, recorded_at=121 + number), expected_head=head, at=130)
        except p.HeadConflict:
            return None

    outcomes = race_then_retry_aborted([lambda n=n: append(n) for n in range(4)])
    assert sum(outcome is not None for outcome in outcomes) == 1
    saved = p.read(backend, ledger, key)
    assert len(saved["records"]) == 2
    with pytest.raises(e.Conflict):
        p.receive(backend, ledger, key, "sha256:" + "f" * 64, entrant_id="entrant", at=116)
    damaged = copy.deepcopy(saved)
    damaged["records"].pop(0)
    backend.set(p.JOURNALS, first["session_id"], damaged)
    with pytest.raises(c.ContractError):
        p.read(backend, ledger, key)


# Arena C2: compute-budget holds on both backends. Cap 1000 micro-USD; the bound attempt is
# admitted at 111. Only explicit ABORTED is retried (race_then_retry_aborted), with the same key.

CAP = 1000


def budgeted(store, task):
    published = e.publish_task(store, task)
    rules = policy(task)
    rules["budget"]["compute_micro_usd"] = CAP
    e.freeze(store, "round", expected_digest=e.save_draft(store, "round", rules)["policy_digest"])
    ticket = a.reserve(store, "round", "entrant", published["id"], "first", at=110)
    intent = a.bind(store, ticket["ledger_id"], ticket["reservation_id"], at=111)
    assert intent["constraints"]["compute_micro_usd"] == CAP
    return intent


def conflict_is_none(operation):
    def run():
        try:
            return operation()
        except e.Conflict:
            return None
    return run


def losing_reply(store):
    """The commit lands, then the caller never hears back (a dropped response)."""
    transact = store.transact

    def lost(collection, identity, fn):
        transact(collection, identity, fn)
        raise RuntimeError("reply lost after commit")
    return transact, lost


def test_concurrent_budget_holds_never_pass_the_cap(backend, task):
    sid = budgeted(backend, task)["session_id"]
    outcomes = race_then_retry_aborted([
        conflict_is_none(lambda n=n: b.hold(backend, sid, f"key-{n}", f"sandbox-{n}", 300, at=112))
        for n in range(6)])
    won = [hold for hold in outcomes if hold is not None]
    assert len(won) == 3  # 3 * 300 <= 1000 < 4 * 300
    assert len({hold["hold_id"] for hold in won}) == 3
    saved = backend.get(b.BUDGETS, sid)
    assert sorted(saved["holds"]) == sorted(hold["hold_id"] for hold in won)
    assert b.read(backend, sid)["held_micro_usd"] == 900 and b.read(backend, sid)["over"] == []
    with pytest.raises(e.Conflict, match="exhausted"):
        b.hold(backend, sid, "one-more", "sandbox-x", 101, at=113)


def test_concurrent_replays_of_one_hold_key_hold_once(backend, task):
    sid = budgeted(backend, task)["session_id"]
    replays = race_then_retry_aborted([lambda: b.hold(backend, sid, "start", "sandbox", 400, at=112)
                                       for _ in range(4)])
    assert all(hold == replays[0] for hold in replays)
    assert b.read(backend, sid)["held_micro_usd"] == 400
    assert len(backend.get(b.BUDGETS, sid)["holds"]) == 1
    with pytest.raises(e.Conflict, match="different resource or amount"):
        b.hold(backend, sid, "start", "sandbox", 401, at=113)


def test_budget_hold_and_settle_survive_response_loss(backend, task):
    sid = budgeted(backend, task)["session_id"]
    transact, lost = losing_reply(backend)
    backend.transact = lost
    try:
        with pytest.raises(RuntimeError, match="reply lost"):
            b.hold(backend, sid, "start", "sandbox", 400, at=112)
    finally:
        backend.transact = transact
    committed = backend.get(b.BUDGETS, sid)
    retried = b.hold(backend, sid, "start", "sandbox", 400, at=113)  # the exact key, not a fresh one
    assert backend.get(b.BUDGETS, sid) == committed
    assert list(committed["holds"]) == [retried["hold_id"]] and retried["held_at"] == 112

    backend.transact = lost
    try:
        with pytest.raises(RuntimeError, match="reply lost"):
            b.settle(backend, sid, retried["hold_id"], 123, at=130)
    finally:
        backend.transact = transact
    settled = b.settle(backend, sid, retried["hold_id"], 123, at=140)
    assert (settled["state"], settled["charged"], settled["settled_at"]) == ("settled", 123, 130)
    use = b.read(backend, sid)
    assert (use["compute_micro_usd"], use["held_micro_usd"]) == (123, 0)
    with pytest.raises(e.Conflict, match="different cost"):
        b.settle(backend, sid, retried["hold_id"], 124, at=141)


def test_lease_expiry_charges_in_full_then_late_settlement_replaces_it(backend, task):
    sid = budgeted(backend, task)["session_id"]
    lost = b.hold(backend, sid, "lost", "sandbox-lost", 300, at=112, lease_sec=10)  # expires at 122
    alive = b.hold(backend, sid, "alive", "sandbox-alive", 200, at=113, lease_sec=30)
    assert b.teardown(backend, sid, at=121) == []
    sweeps = race_then_retry_aborted([lambda: b.teardown(backend, sid, at=122) for _ in range(3)])
    assert all(stop == [{"hold_id": lost["hold_id"], "resource": "sandbox-lost", "state": "expired"}]
               for stop in sweeps)
    use = b.read(backend, sid)
    assert (use["compute_micro_usd"], use["held_micro_usd"], use["unmeasured_holds"]) == (300, 200, 1)
    # A full-charge expiry still counts against the cap until a measurement arrives.
    with pytest.raises(e.Conflict, match="exhausted"):
        b.hold(backend, sid, "more", "sandbox-more", 501, at=123)

    late = race_then_retry_aborted([
        conflict_is_none(lambda m=m: b.settle(backend, sid, lost["hold_id"], m, at=125)) for m in (40, 41, 42)])
    winners = [hold for hold in late if hold is not None]
    assert len(winners) == 1 and winners[0]["state"] == "settled"
    assert b.read(backend, sid)["compute_micro_usd"] == winners[0]["measured"]
    assert b.settle(backend, sid, alive["hold_id"], None, at=126)["charged"] == 200
    use = b.read(backend, sid)
    assert (use["held_micro_usd"], use["unmeasured_holds"]) == (0, 1)
    assert b.teardown(backend, sid, at=127) == []


def tamper_intent(store, intent):
    store.set(a.INTENTS, intent["session_id"], {**intent, "deadline": intent["deadline"] + 1000})


def tamper_admission(store, intent):
    ledger = store.get(a.LEDGERS, intent["ledger_id"])
    ledger["context"]["constraints"]["compute_micro_usd"] = 10 ** 9
    store.set(a.LEDGERS, intent["ledger_id"], ledger)


def tamper_caps(store, intent):
    doc = store.get(b.BUDGETS, intent["session_id"])
    doc["caps"]["compute_micro_usd"] = 10 ** 9
    store.set(b.BUDGETS, intent["session_id"], doc)


@pytest.mark.parametrize("tamper", [tamper_intent, tamper_admission, tamper_caps])
def test_budget_operations_refuse_a_mismatched_context_and_write_nothing(backend, task, tamper):
    intent = budgeted(backend, task)
    sid = intent["session_id"]
    held = b.hold(backend, sid, "start", "sandbox", 400, at=112)
    tamper(backend, intent)
    before = backend.get(b.BUDGETS, sid)
    operations = [lambda: b.hold(backend, sid, "start", "sandbox", 400, at=113),
                  lambda: b.hold(backend, sid, "new", "sandbox-2", 1, at=113),
                  lambda: b.settle(backend, sid, held["hold_id"], 1, at=120),
                  lambda: b.teardown(backend, sid, at=120),
                  lambda: b.declare_model(backend, sid, "agent-a", 1, at=120),
                  lambda: b.read(backend, sid)]
    for operation in operations:
        with pytest.raises((e.Conflict, c.ContractError)):
            operation()
    assert backend.get(b.BUDGETS, sid) == before


def test_publication_outcomes_preserve_journal_on_each_backend(backend, task):
    ticket, record = admitted(backend, task)
    ledger, key = ticket["ledger_id"], ticket["reservation_id"]
    p.receive(backend, ledger, key, record["artifact_digest"], entrant_id="entrant", at=record["submitted_at"])
    before = p.read(backend, ledger, key)
    with pytest.raises(p.ClockAhead):
        p.append(backend, ledger, key, record, expected_head=None, at=119)
    assert p.read(backend, ledger, key) == before
    p.append(backend, ledger, key, record, expected_head=None, at=120)
    second = next_revision(record)
    p.append(backend, ledger, key, second, expected_head=second["previous"], at=121)
    before = p.read(backend, ledger, key)
    with pytest.raises(p.HeadConflict):
        p.append(backend, ledger, key, next_revision(record, recorded_at=122),
                 expected_head=second["previous"], at=122)
    assert p.append(backend, ledger, key, record, expected_head=None, at=0)["head"] == before["head"]
    assert p.read(backend, ledger, key) == before
    backend.delete(e.TASKS, record["task_version_id"])
    with pytest.raises(p.InvalidPublication):
        p.append(backend, ledger, key, record, expected_head=None, at=120)
    assert backend.get(p.JOURNALS, record["session_id"]) == before


def completion_job(backend, task):
    from gymhub.envtasks.benchmarks import completion as q
    ticket, record = admitted(backend, task)
    p.receive(backend, ticket["ledger_id"], ticket["reservation_id"], record["artifact_digest"],
              entrant_id="entrant", at=record["submitted_at"])
    identity = q.job_id(record["session_id"], None)
    hold = b.hold(backend, record["session_id"], q.hold_key(identity), identity, 30, at=116, lease_sec=50)
    auth = {"worker_id": "worker", "destination_id": "approved_host", "deployment_digest": "sha256:" + "a" * 64,
            "artifact_ref": "scoped_blob", "hold_id": hold["hold_id"], "expires_at": 160}
    doc = q.create(backend, ticket["ledger_id"], ticket["reservation_id"], expected_head=None, reason="initial", authorization=auth, at=116)
    q.start(backend, identity, worker_id="worker", grant_id=doc["grant"]["id"], lease_id="lease", at=117)
    report = {"schema": 1, "kind": "benchmark_completion_delivery", "grant_id": doc["grant"]["id"],
              "outcome": {"status": "passed", "reward": None}, "evidence_digest": "sha256:" + "e" * 64}
    return ticket, doc, report


def test_completion_response_loss_and_publication_recovery(backend, task):
    from gymhub.envtasks.benchmarks import completion as q
    ticket, doc, report = completion_job(backend, task)
    transact = backend.transact
    def lose_reply(collection, identity, fn):
        saved = transact(collection, identity, fn)
        if collection == q.JOBS:
            raise RuntimeError("response lost after commit")
        return saved
    backend.transact = lose_reply
    with pytest.raises(RuntimeError):
        q.accept(backend, doc["id"], report, worker_id="worker", lease_id="lease", at=120)
    backend.transact = transact
    accepted = q.accept(backend, doc["id"], report, worker_id="worker", lease_id="lease", at=999)
    assert accepted["accepted"]["accepted_at"] == 120
    backend.transact = lose_reply
    with pytest.raises(RuntimeError):
        q.publish(backend, doc["id"], at=121)
    backend.transact = transact
    final = q.publish(backend, doc["id"], at=122)
    assert final["status"] == "benchmark_done"
    assert p.read(backend, ticket["ledger_id"], ticket["reservation_id"])["records"] == [accepted["accepted"]["proposal"]]


def test_completion_competing_deliveries_and_reconcilers(backend, task):
    from gymhub.envtasks.benchmarks import completion as q
    ticket, doc, report = completion_job(backend, task)
    def submit(number):
        try:
            return q.accept(backend, doc["id"], {**report, "evidence_digest": "sha256:" + str(number) * 64},
                            worker_id="worker", lease_id="lease", at=120)
        except e.Conflict:
            return None
    outcomes = race_then_retry_aborted([lambda n=n: submit(n) for n in range(4)])
    assert sum(value is not None for value in outcomes) == 1
    finished = race_then_retry_aborted([lambda: q.publish(backend, doc["id"], at=121) for _ in range(4)])
    # A reconciler whose append exhausted SDK contention retries may return its durable pending
    # snapshot before another reconciler publishes. Check the snapshot's explicit retry state,
    # then the final stored result; an earlier return is not a promise about the latest state.
    for value in finished:
        if value["status"] == "benchmark_done":
            assert value["publication"]["state"] == "published"
        else:
            assert value["status"] == "benchmark_finishing", value["publication"]
            assert value["publication"]["state"] == "pending", value["publication"]
            assert value["publication"]["code"] == "storage_unavailable", value["publication"]
            assert value["publication"]["attempts"] >= 1 and value["publication"]["next_at"] > 121
    current = backend.get(q.JOBS, doc["id"])
    if current["publication"]["state"] == "pending":
        assert current["publication"]["code"] == "storage_unavailable"
        # One bounded recovery after concurrent writers settle, with the exact saved proposal.
        q.publish(backend, doc["id"], at=current["publication"]["next_at"])
    assert backend.get(q.JOBS, doc["id"])["status"] == "benchmark_done"
    assert len(p.read(backend, ticket["ledger_id"], ticket["reservation_id"])["records"]) == 1


def test_completion_cancel_acceptance_race(backend, task):
    from gymhub.envtasks.benchmarks import completion as q
    ticket, doc, report = completion_job(backend, task)
    def submit():
        try:
            return q.accept(backend, doc["id"], report, worker_id="worker", lease_id="lease", at=120)
        except e.Conflict:
            current = backend.get(q.JOBS, doc["id"])
            assert current["cancel"] and current["status"] == "benchmark_cleanup" and current["accepted"] is None
            return None
    accepted, _ = race_then_retry_aborted([submit, lambda: q.cancel(backend, doc["id"], at=120)])
    final = q.publish(backend, doc["id"], at=121)
    assert final["cancel"]
    assert (final["accepted"] is not None) == (accepted is not None)
    assert len(p.read(backend, ticket["ledger_id"], ticket["reservation_id"])["records"]) == (accepted is not None)


def test_completion_expiry_never_releases_for_another_execution(backend, task):
    from gymhub.envtasks.benchmarks import completion as q
    _, doc, report = completion_job(backend, task)
    expired = q.expire(backend, doc["id"], at=147)
    assert expired["status"] == "benchmark_cleanup"
    for action in (lambda: q.accept(backend, doc["id"], report, worker_id="worker", lease_id="lease", at=148),
                   lambda: q.renew(backend, doc["id"], worker_id="worker", grant_id=doc["grant"]["id"], lease_id="lease", at=148),
                   lambda: q.start(backend, doc["id"], worker_id="worker", grant_id=doc["grant"]["id"], lease_id="replacement", at=148)):
        with pytest.raises(e.Conflict):
            action()
    assert backend.get(q.JOBS, doc["id"]) == expired


def test_bounded_due_pages_and_deleted_cursor_on_each_backend(backend):
    from tests.test_store_due_pages import exercise_pages
    exercise_pages(backend)


def test_bounded_document_id_pages_on_each_backend(backend):
    """Unfiltered ID order, malformed fields returned verbatim, deleted cursor, insertions behind and
    ahead of the cursor, exact final page, query and namespace scope (tests/test_store_id_pages.py)."""
    from tests.test_store_id_pages import exercise_id_pages
    exercise_id_pages(backend)


def test_bounded_completion_recovery_slice_on_each_backend(backend, task):
    from gymhub.envtasks.benchmarks import completion as q, recovery
    ticket, doc, report = completion_job(backend, task)
    accepted = q.accept(backend, doc["id"], report, worker_id="worker", lease_id="lease", at=120)
    before = b.read(backend, doc["binding"]["session_id"])
    first = recovery.run_slice(backend, at=121, max_items=1, max_seconds=30)
    assert first["reason"] == "item_limit" and first["counts"]["published"] == 1
    final = recovery.run_slice(backend, at=122, continuation=first["continuation"], max_seconds=30)
    assert final["reason"] == "exhausted" and final["counts"]["attempted"] == 0
    assert p.read(backend, ticket["ledger_id"], ticket["reservation_id"])["records"] == [accepted["accepted"]["proposal"]]
    assert b.read(backend, doc["binding"]["session_id"]) == before


def test_mixed_schema_recovery_dispatches_per_record_on_each_backend(backend, task):
    """Synthetic v2 sessions (small times) interleave with a real v1 job: due 119 (v2), 120 (v1), 121 (v2)."""
    from gymhub.envtasks.benchmarks import completion as q, recovery
    from tests.test_benchmark_recovery_v2 import accepted_v2
    ticket, doc, report = completion_job(backend, task)
    v1 = q.accept(backend, doc["id"], report, worker_id="worker", lease_id="lease", at=120)
    first, last = (accepted_v2(backend, "window-a", accepted_at=119),
                   accepted_v2(backend, "window-b", accepted_at=121))
    budgets = [backend.get(b.BUDGETS, job["binding"]["session_id"]) for job in (first, v1, last)]
    corrupt = {**backend.get(q.JOBS, last["id"]), "schema": 3}
    backend.set(q.JOBS, last["id"], corrupt)
    state = None
    for at in (130, 131):
        out = recovery.run_slice(backend, at=at, continuation=state, max_items=1, max_seconds=30)
        assert out["reason"] == "item_limit" and out["counts"]["published"] == 1
        state = out["continuation"]
    assert state["after"]["id"] == v1["id"] and state["cutoff"] == 130
    with pytest.raises(recovery.RecoveryInterrupted) as stopped:
        recovery.run_slice(backend, at=132, continuation=state, max_seconds=30)
    assert stopped.value.report["continuation"] == state and stopped.value.report["counts"]["attempted"] == 0
    assert backend.get(q.JOBS, last["id"]) == corrupt
    backend.set(q.JOBS, last["id"], last)  # operator repair, then the retained checkpoint resumes
    final = recovery.run_slice(backend, at=133, continuation=state, max_seconds=30)
    assert final["reason"] == "exhausted" and final["counts"]["published"] == 1
    for job, before in zip((first, v1, last), budgets):
        assert backend.get(q.JOBS, job["id"])["status"] == "benchmark_done"
        assert backend.get(p.JOURNALS, job["binding"]["session_id"])["records"] == [job["accepted"]["proposal"]]
        assert backend.get(b.BUDGETS, job["binding"]["session_id"]) == before


def test_schema2_policy_stays_draft_and_cannot_admit_on_each_backend(backend, task):
    from tests.test_benchmark_verification_policy import test_v2_freeze_and_admission_are_explicitly_disabled_without_mutation
    test_v2_freeze_and_admission_are_explicitly_disabled_without_mutation(backend, task)


# Arena C2 schema-2 budget ledger on both backends. Synthetic frozen v2 records (freeze/admission
# still refuse schema 2); C = 5M, H = 1M, Q = 600, V = 1800, admitted at 10 000, D = 13 600.

def budgeted_v2(store, task, received=10_000):
    from tests.test_benchmark_budgets_v2 import receive, seed
    seeded = seed(store, task)
    if received is not None:
        receive(store, seeded, received)
    return seeded["sid"]


def test_v2_reserve_survives_concurrent_workspace_and_verification_holds(backend, task):
    from gymhub.envtasks.benchmarks import budgets_v2 as v
    sid = budgeted_v2(backend, task)
    calls = [conflict_is_none(lambda n=n: v.hold_workspace(backend, sid, f"key-{n}", f"sandbox-{n}", 1_000_000,
                                                            at=10_001)) for n in range(6)]
    calls.insert(3, conflict_is_none(lambda: v.hold_verification(backend, sid, envelope_micro_usd=846_000, at=10_001)))
    won = [hold for hold in race_then_retry_aborted(calls) if hold is not None]
    assert sorted(hold["kind"] for hold in won) == ["verification"] + ["workspace"] * 4
    use = v.read(backend, sid)
    assert (use["held_micro_usd"], use["reserved_micro_usd"], use["over"]) == (5_000_000, 0, [])
    assert sorted(backend.get(b.BUDGETS, sid)["holds"]) == sorted(hold["hold_id"] for hold in won)


def test_v2_concurrent_verification_replays_hold_once_and_survive_response_loss(backend, task):
    from gymhub.envtasks.benchmarks import budgets_v2 as v
    sid = budgeted_v2(backend, task)
    transact, lost = losing_reply(backend)
    backend.transact = lost
    try:
        with pytest.raises(RuntimeError, match="reply lost"):
            v.hold_verification(backend, sid, envelope_micro_usd=0, at=10_001)
    finally:
        backend.transact = transact
    replays = race_then_retry_aborted([lambda n=n: v.hold_verification(backend, sid, envelope_micro_usd=0, at=10_002 + n)
                                       for n in range(4)])
    assert all(hold == replays[0] for hold in replays) and replays[0]["held_at"] == 10_001
    assert replays[0]["expires_at"] == 10_000 + 600 + 1800
    assert list(backend.get(b.BUDGETS, sid)["holds"]) == [replays[0]["hold_id"]]


def test_v2_fence_races_holds_keeps_its_first_reason_and_refuses_later_holds(backend, task):
    from gymhub.envtasks.benchmarks import budgets_v2 as v
    sid = budgeted_v2(backend, task, received=None)
    calls = [conflict_is_none(lambda n=n: v.hold_workspace(backend, sid, f"key-{n}", f"sandbox-{n}", 1, at=10_001))
             for n in range(3)]
    calls += [lambda: v.fence(backend, sid, "cancelled", at=10_001),
              lambda: v.fence(backend, sid, "account_deleted", at=10_002)]
    outcomes = race_then_retry_aborted(calls)
    fences = outcomes[3:]
    assert fences[0] == fences[1] and fences[0]["reason"] in ("cancelled", "account_deleted")
    saved = backend.get(b.BUDGETS, sid)
    assert saved["fence"] == fences[0]
    assert sorted(saved["holds"]) == sorted(hold["hold_id"] for hold in outcomes[:3] if hold is not None)
    with pytest.raises(e.Conflict, match="fenced"):
        v.hold_workspace(backend, sid, "after", "sandbox-after", 1, at=10_003)
    assert backend.get(b.BUDGETS, sid) == saved


@pytest.mark.parametrize("field, value", [(("terms", "queue_sec"), 601), (("window", "start_by"), 10_601),
                                          (("fence",), {"reason": "paused", "at": 10_001}),
                                          (("holds",), {})])
def test_v2_operations_refuse_a_tampered_ledger_and_write_nothing(backend, task, field, value):
    from gymhub.envtasks.benchmarks import budgets_v2 as v
    sid = budgeted_v2(backend, task)
    sandbox = v.hold_workspace(backend, sid, "sandbox", "sandbox", 1, at=10_001)
    v.hold_verification(backend, sid, envelope_micro_usd=0, at=10_001)
    doc = backend.get(b.BUDGETS, sid)
    target = doc
    for key in field[:-1]:
        target = target[key]
    target[field[-1]] = value
    backend.set(b.BUDGETS, sid, doc)
    for operation in (lambda: v.hold_workspace(backend, sid, "new", "sandbox-new", 1, at=10_002),
                      lambda: v.hold_verification(backend, sid, envelope_micro_usd=0, at=10_002),
                      lambda: v.settle(backend, sid, sandbox["hold_id"], 1, stop_evidence="stopped", at=10_002),
                      lambda: v.fence(backend, sid, "cancelled", at=10_002),
                      lambda: v.teardown(backend, sid, at=10_002),
                      lambda: v.read(backend, sid)):
        with pytest.raises((e.Conflict, c.ContractError)):
            operation()
    assert backend.get(b.BUDGETS, sid) == doc


def test_v2_session_is_refused_by_legacy_budget_helpers_on_each_backend(backend, task):
    sid = budgeted_v2(backend, task)
    with pytest.raises(e.Conflict, match="admission is not enabled"):
        b.hold(backend, sid, "key", "resource", 1, at=10_001)
    with pytest.raises(e.Conflict, match="admission is not enabled"):
        b.read(backend, sid)
    assert backend.get(b.BUDGETS, sid) is None


@pytest.mark.parametrize("kind", ["compute", "model"])
def test_v2_report_overflow_refuses_transaction_on_each_backend(backend, task, kind):
    from gymhub.envtasks.benchmarks import budgets_v2 as v
    sid = budgeted_v2(backend, task)
    if kind == "compute":
        first = v.hold_workspace(backend, sid, "first", "first", 0, at=10_001)
        second = v.hold_workspace(backend, sid, "second", "second", 0, at=10_001)
        v.settle(backend, sid, first["hold_id"], 2**63 - 1, stop_evidence="stopped", at=10_002)
        write = lambda: v.settle(backend, sid, second["hold_id"], 1, stop_evidence="stopped", at=10_002)
    else:
        v.declare_model(backend, sid, "first", 2**63 - 1, at=10_001)
        write = lambda: v.declare_model(backend, sid, "second", 1, at=10_002)
    before = backend.get(b.BUDGETS, sid)
    with pytest.raises(c.ContractError):
        write()
    assert backend.get(b.BUDGETS, sid) == before
    c.canonical_json(v.read(backend, sid))


# Arena C2 schema-2 completion job on both backends (verification-window.md tests 18, 19 and 21).
# Synthetic v2 records as above; receipt at D - 1 = 13 599, so S = 14 199 and VD = 15 999.

def windowed_v2(store, task):
    from gymhub.envtasks.benchmarks import budgets_v2 as v
    from tests.test_benchmark_budgets_v2 import receive, seed
    seeded = seed(store, task)
    receive(store, seeded, 13_599)
    return seeded, v.hold_verification(store, seeded["sid"], envelope_micro_usd=846_000, at=13_700)


def test_v2_completion_example_a_survives_response_loss_on_each_backend(backend, task):
    from gymhub.envtasks.benchmarks import budgets_v2 as v, completion_v2 as w
    from tests.test_benchmark_completion_v2 import accept, create, records, renew, start
    seeded, held = windowed_v2(backend, task)
    transact = backend.transact

    def lose_job_reply(collection, identity, fn):
        saved = transact(collection, identity, fn)
        if collection == w.JOBS:
            raise RuntimeError("response lost after commit")
        return saved

    def lossy(action):
        backend.transact = lose_job_reply
        try:
            with pytest.raises(RuntimeError):
                action()
        finally:
            backend.transact = transact

    lossy(lambda: create(backend, seeded, held))
    doc = create(backend, seeded, held, at=13_705)
    assert doc["grant"]["issued_at"] == 13_700 and doc["grant"]["expires_at"] == 15_999
    lossy(lambda: start(backend, doc, lease_sec=30))
    running = start(backend, doc, at=13_725, lease_sec=30)
    assert running["lease"] == {"id": "lease", "started_at": 13_720, "expires_at": 13_750, "run_deadline": 15_520}
    renew(backend, doc, at=13_740, lease_sec=1500)
    lossy(lambda: accept(backend, doc))
    get = backend.get
    def job_only(collection, identity):
        if collection != w.JOBS:
            raise RuntimeError("context storage unavailable")
        return get(collection, identity)
    backend.get = job_only
    try:
        accepted = accept(backend, doc, at=99_999)
    finally:
        backend.get = get
    assert accepted["accepted"]["accepted_at"] == 15_000
    lossy(lambda: w.publish(backend, doc["id"], at=15_001))
    final = w.publish(backend, doc["id"], at=15_002)
    assert final["status"] == "benchmark_done"
    assert records(backend, seeded) == [accepted["accepted"]["proposal"]]
    hold_id = v.verification_identity(seeded["sid"])["hold_id"]
    assert v.settle(backend, seeded["sid"], hold_id, 700_000, stop_evidence="stopped", at=15_100)["charged"] == 700_000


def test_v2_completion_races_have_one_outcome_on_each_backend(backend, task):
    from gymhub.envtasks.benchmarks import completion_v2 as w
    from tests.test_benchmark_completion_v2 import accept, create, records, start
    seeded, held = windowed_v2(backend, task)
    issued = race_then_retry_aborted([conflict_is_none(lambda n=n: create(backend, seeded, held, worker_id=f"w{n}"))
                                      for n in range(3)])
    winner, = [doc for doc in issued if doc is not None]
    assert backend.get(w.JOBS, winner["id"]) == winner
    worker = winner["grant"]["worker_id"]
    started = race_then_retry_aborted([conflict_is_none(lambda n=n: start(backend, winner, worker_id=worker,
                                                                          lease_id=f"lease_{n}")) for n in range(3)])
    running, = [doc for doc in started if doc is not None]
    lease = running["lease"]["id"]
    calls = [conflict_is_none(lambda n=n: accept(backend, winner, worker_id=worker, lease_id=lease, evidence=str(n)))
             for n in range(3)]
    calls.append(lambda: w.cancel(backend, winner["id"], at=15_000))
    outcomes = race_then_retry_aborted(calls)
    delivered = [doc for doc in outcomes[:3] if doc is not None]
    assert len(delivered) <= 1
    final = w.publish(backend, winner["id"], at=15_001)
    assert final["cancel"] and (final["accepted"] is not None) == bool(delivered)
    assert len(records(backend, seeded)) == len(delivered)


@pytest.mark.parametrize("stop", ["expire", "cancel"])
def test_v2_completion_callbacks_are_pure_under_forced_retry_on_each_backend(backend, task, stop):
    from gymhub.envtasks.benchmarks import budgets_v2 as v, completion_v2 as w
    from tests.test_benchmark_completion_v2 import create, start
    seeded, held = windowed_v2(backend, task)
    transact = backend.transact

    def twice(collection, identity, fn):
        def callback(current):
            before = copy.deepcopy(current)
            first = fn(copy.deepcopy(current))
            assert current == before and fn(current) == first
            return first
        return transact(collection, identity, callback)

    backend.transact = twice
    try:
        doc = create(backend, seeded, held)
        if stop == "cancel":
            start(backend, doc)
            assert w.cancel(backend, doc["id"], at=13_730)["status"] == "benchmark_cleanup"
        else:
            assert w.expire(backend, doc["id"], at=14_199)["status"] == "benchmark_cancelled"
        hold_id = v.verification_identity(seeded["sid"])["hold_id"]
        evidence = "stopped" if stop == "cancel" else "never_launched"
        settled = v.settle(backend, seeded["sid"], hold_id, None, stop_evidence=evidence, at=14_200)
        assert settled["charged"] == 1_000_000
    finally:
        backend.transact = transact


def test_v2_completion_and_legacy_readers_stay_separate_on_each_backend(backend, task):
    from gymhub.envtasks.benchmarks import completion as q, completion_v2 as w
    from tests.test_benchmark_completion_v2 import authorization, create
    seeded, held = windowed_v2(backend, task)
    with pytest.raises(e.Conflict, match="admission is not enabled"):
        q.create(backend, seeded["ledger_id"], seeded["reservation_id"], expected_head=None, reason="initial",
                 authorization=authorization(held), at=13_700)
    doc = create(backend, seeded, held)
    for refuse in (lambda: q.cancel(backend, doc["id"], at=13_701), lambda: q.publish(backend, doc["id"], at=13_701)):
        with pytest.raises(c.ContractError):
            refuse()
    assert backend.get(w.JOBS, doc["id"]) == doc


def test_v2_expiry_discovery_per_phase_on_each_backend(backend, task):
    """Bounded expiry discovery (`expiry.run_slice`) of synthetic schema-2 jobs next to a real
    schema-1 running job: per-phase one-item cursors, a renewed lease left running until its new
    expiry, accepted evidence preserved, a lost transaction reply recovered by an idempotent rescan,
    and a relabelled schema-1 record stopping the running phase with its cursor retained.
    Queued S = 710/712; running leases expire at 172/173 (renewed: 210)."""
    from google.api_core.exceptions import ServiceUnavailable
    from gymhub.envtasks.benchmarks import completion as q, completion_v2 as w, expiry as x
    from tests.test_benchmark_expiry import accept, queued, renew, running
    _, v1, _ = completion_job(backend, task)  # schema 1, running: neither phase matches it
    q1, q2 = queued(backend, "q-1", received=110), queued(backend, "q-2", received=112)
    r1, r2 = running(backend, "r-1", received=110), running(backend, "r-2", received=111)
    renewed, done = running(backend, "n-1", received=111), running(backend, "a-1", received=111)
    renew(backend, renewed, 150)
    accepted = accept(backend, done, 150)
    budgets = [backend.get(b.BUDGETS, doc["binding"]["session_id"]) for doc in (q1, q2, r1, r2, renewed)]
    legacy = backend.get(q.JOBS, v1["id"])

    state = {"queued": None, "running": None}
    for phase, at in [("queued", 800), ("running", 200), ("queued", 801), ("running", 201)]:
        out = x.run_slice(backend, phase=phase, at=at, continuation=state[phase], max_items=1, max_seconds=30)
        assert out["reason"] == "item_limit" and out["counts"]["stopped"] == 1
        state[phase] = out["continuation"]
    assert (state["queued"]["after"]["id"], state["running"]["after"]["id"]) == (q2["id"], r2["id"])
    out = x.run_slice(backend, phase="running", at=202, continuation=state["running"], max_seconds=30)
    assert out["reason"] == "exhausted" and out["counts"]["attempted"] == 0  # lease 210 is past the cutoff
    assert backend.get(q.JOBS, renewed["id"])["status"] == "benchmark_running"

    transact = backend.transact

    def lossy(collection, identity, fn):
        transact(collection, identity, fn)
        raise ServiceUnavailable("private backend diagnostic")
    backend.transact = lossy
    try:
        lost = x.run_slice(backend, phase="running", at=210, max_seconds=30)
    finally:
        backend.transact = transact
    assert lost["reason"] == "storage_unavailable" and lost["continuation"]["after"] is None
    assert "private" not in str(lost)
    assert backend.get(q.JOBS, renewed["id"])["status"] == "benchmark_cleanup"  # committed; the reply was lost
    final = x.run_slice(backend, phase="running", at=212, continuation=lost["continuation"], max_seconds=30)
    assert final["reason"] == "exhausted" and final["counts"]["attempted"] == 0
    final = x.run_slice(backend, phase="queued", at=900, continuation=state["queued"], max_seconds=30)
    assert final["reason"] == "exhausted" and final["counts"]["attempted"] == 0

    assert [backend.get(q.JOBS, doc["id"])["status"] for doc in (q1, q2, r1, r2)] == \
        ["benchmark_cancelled"] * 2 + ["benchmark_cleanup"] * 2
    assert backend.get(q.JOBS, done["id"]) == accepted and accepted["status"] == "benchmark_finishing"
    assert backend.get(q.JOBS, v1["id"]) == legacy
    assert [backend.get(b.BUDGETS, doc["binding"]["session_id"]) for doc in (q1, q2, r1, r2, renewed)] == budgets

    relabelled = {**legacy, "requires": dict(w.REQUIRES)}
    backend.set(q.JOBS, v1["id"], relabelled)
    with pytest.raises(x.ExpiryInterrupted) as stopped:
        x.run_slice(backend, phase="running", at=900, max_seconds=30)
    assert stopped.value.report["counts"]["attempted"] == 0
    assert stopped.value.report["continuation"]["after"] is None
    assert backend.get(q.JOBS, v1["id"]) == relabelled


def test_weekly_recheck_race_keeps_one_decision_and_never_reinstates_the_original(backend):
    from gymhub.envtasks import competitions
    from tests.test_envtasks_weekly_rechecks import CHECK, CID, ORIGINAL, SESSION, best

    assert competitions.record(backend, ORIGINAL, SESSION)
    results = race_then_retry_aborted([
        lambda: competitions.apply_reverify(backend, CID, "sub_a", CHECK),
        lambda: competitions.apply_reverify(backend, CID, "sub_a", {**CHECK, "reward": 0.5}),
        lambda: competitions.record(backend, ORIGINAL, SESSION),
    ])
    assert results.count(True) == 1
    winner = best(backend)
    assert winner["reward"] in (0.25, 0.5)
    assert winner["reverify"]["original"] == 1
    assert not competitions.record(backend, ORIGINAL, SESSION)
    assert best(backend) == winner


def test_weekly_agent_stats_concurrent_delivery_counts_each_submission_once(backend):
    from gymhub.envtasks import agentboard
    from tests.test_envtasks_weekly_rechecks import CID, ORIGINAL, SESSION

    results = race_then_retry_aborted([
        lambda: agentboard.record(backend, ORIGINAL, SESSION),
        lambda: agentboard.record(backend, ORIGINAL, SESSION),
        lambda: agentboard.record(backend, {**ORIGINAL, "submission_id": "sub_b"}, SESSION),
    ])
    assert results.count(True) == 2
    config, = backend.get("agent_stats", CID)["configs"].values()
    assert config["tasks"]["v"]["attempts"] == config["tasks"]["v"]["solved"] == 2
    assert not agentboard.record(backend, ORIGINAL, SESSION)


def test_hosted_recovery_racing_with_late_usage_keeps_each_receipt_once(backend):
    from gymhub.envtasks import hosted_runs as hosted, spend

    sid = "attempt"
    session = {"session_id": sid, "where": "remote",
               "attempt_budget": {"agent_minutes": 20, "usd": 1, "merge_checks": 1}}
    for key in ("run_worker", "model_late", "model_unknown"):
        spend.reserve(backend, session, key, 100)
    backend.set("hosted_capacity", "pilot", {"slots": {"worker": {}, "unrelated": {"until": 500}}})
    older = {"open": True, "max_parallel": 1, "pending_spend": {"run_worker": 42},
             "runs": {"worker": {"state": "completed", "sandbox_id": "box", "cleaned": True}}}
    latest = {**older, "pending_spend": {"run_worker": 42, "model_late": 11}}
    backend.set(hosted.COLLECTION, sid, latest)

    # The first poll missed a late response. Its acknowledgement may remove
    # only the entry it actually processed, including after a retry.
    hosted._flush_charges(backend, sid, older)
    saved = backend.get(hosted.COLLECTION, sid)
    assert saved["open"] and saved["pending_spend"] == {"model_late": 11}
    race_then_retry_aborted([lambda: hosted._flush_charges(backend, sid, older),
                             lambda: hosted._flush_charges(backend, sid, latest),
                             lambda: hosted.sweep(backend)])
    final = backend.get(hosted.COLLECTION, sid)
    assert not final["open"] and "pending_spend" not in final
    assert backend.get("hosted_capacity", "pilot") == {"slots": {"unrelated": {"until": 500}}}
    meter = backend.get("attempt_spend", sid)
    assert meter["hosted_nano"] == 53
    assert meter["holds"] == {"model_unknown": 100}
    with pytest.raises(spend.LimitReached):
        spend.reserve(backend, session, "run_worker", 100)
    assert backend.get("attempt_spend", sid) == meter
