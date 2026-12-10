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

from gymhub.envtasks.benchmarks import admission as a, contracts as c, editions as e, persistence as p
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



def race_then_retry_aborted(operations):
    """Firestore may exhaust its bounded SDK retries. Retry only an explicit ABORTED
    operation after the concurrent writers settle, keeping its original idempotency key/head.
    Unexpected failures and a second abort propagate; no failed call is counted as a winner.
    """
    def run(operation):
        try:
            return False, operation()
        except ValueError as exc:
            from google.api_core.exceptions import Aborted
            if not isinstance(exc.__cause__, Aborted):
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
        except e.Conflict:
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
