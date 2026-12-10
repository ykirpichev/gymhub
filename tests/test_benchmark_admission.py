"""Admission races and process-failure recovery without running any workloads."""

import copy
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from gymhub.envtasks.benchmarks import admission as a, contracts as c, editions as e
from gymhub.store import SqliteStore


@pytest.fixture
def arena(tmp_path):
    store = SqliteStore(tmp_path / "admission.db")
    manifest = json.loads((Path(__file__).parent / "fixtures/benchmarks/task-v1.json").read_text())
    manifest["environment"]["limits"]["wall_sec"] = 40
    task = e.publish_task(store, manifest)
    policy = {"schema": 1, "kind": "benchmark_edition_policy", "task_versions": [task["id"]],
              "starts_at": 100, "ends_at": 200, "attempt_limit": 2,
              "ranking_rule": "resolved-rate@1", "denominator_rule": "all-starts@1",
              "cohort_digest": "sha256:" + "e"*64,
              "budget": {"wall_sec": 60, "compute_micro_usd": 1000, "model_micro_usd": 2000}}
    draft = e.save_draft(store, "alpha", policy)
    e.freeze(store, "alpha", expected_digest=draft["policy_digest"])
    return store, task["id"]


def reserve(arena, key="first", at=110, **kwargs):
    store, task_id = arena
    return a.reserve(store, "alpha", "entrant-1", task_id, key, at=at, **kwargs)


def bind(store, ticket, at=111):
    return a.bind(store, ticket["ledger_id"], ticket["reservation_id"], at=at)


def test_request_replays_create_one_slot_and_one_immutable_intent(arena):
    store, _ = arena
    first = reserve(arena)
    assert reserve(arena, at=112, lease_sec=200) == first
    intent = bind(store, first)
    assert intent["session_id"] == first["session_id"]
    assert intent["deadline"] == 151  # min(task 40, edition 60), anchored at bind
    assert intent["constraints"]["model_micro_usd"] == 2000
    assert bind(store, first, at=900) == intent  # recovery doesn't renew a deadline
    assert a.materialize(store, first["ledger_id"], first["reservation_id"]) == intent
    assert len(store.recent(a.INTENTS, "admitted_at", 20)) == 1
    assert store.recent("sessions", "created_at", 20) == []
    assert store.recent("jobs", "created_at", 20) == []


@pytest.mark.parametrize("at", [99, 200, 201])
def test_no_new_start_outside_window(arena, at):
    with pytest.raises(e.Conflict, match="not open"):
        reserve(arena, at=at)


def test_deadline_is_capped_at_edition_close(arena):
    store, _ = arena
    ticket = reserve(arena, at=199)
    assert ticket["expires_at"] == 200
    assert bind(store, ticket, at=199)["deadline"] == 200


@pytest.mark.parametrize("at", [109, 170])
def test_bind_refuses_backwards_time_and_exact_expiry(arena, at):
    store, _ = arena
    ticket = reserve(arena)
    with pytest.raises(e.Conflict, match="expired or board time"):
        bind(store, ticket, at=at)
    assert store.get(a.INTENTS, ticket["session_id"]) is None


def test_bad_identifiers_never_reach_store():
    class NoAccess:
        def get(self, *_args):
            pytest.fail("invalid ID reached storage")

        def transact(self, *_args):
            pytest.fail("invalid ID reached storage")

    for action in (lambda: a.materialize(NoAccess(), "bad/path", "a"*64),
                   lambda: a.bind(NoAccess(), "bad/path", "a"*64, at=1),
                   lambda: a.reconcile(NoAccess(), "bad/path", at=1)):
        with pytest.raises(c.ContractError):
            action()


def test_duplicate_requests_racing_each_other_allocate_once(arena):
    store, task_id = arena

    def start(_n):
        return a.reserve(SqliteStore(store.path), "alpha", "entrant-1", task_id, "same", at=110)

    with ThreadPoolExecutor(max_workers=4) as workers:
        tickets = list(workers.map(start, range(8)))
    assert all(ticket == tickets[0] for ticket in tickets)
    assert len(store.get(a.LEDGERS, tickets[0]["ledger_id"])["entries"]) == 1


def test_reserve_lost_success_response_reuses_committed_ticket(arena):
    store, _ = arena
    transact = store.transact
    committed = []

    def lose_response(collection, identity, callback):
        committed.append(transact(collection, identity, callback))
        raise OSError("reservation response lost")

    store.transact = lose_response
    with pytest.raises(OSError):
        reserve(arena)
    store.transact = transact
    ticket = reserve(arena, at=111)
    assert ticket["reserved_at"] == 110
    assert len(committed[0]["entries"]) == 1


def test_concurrent_starts_use_a_single_atomic_attempt_cap(arena):
    store, task_id = arena

    def start(n):
        # Separate Store objects model independent processes / separate locks.
        other = SqliteStore(store.path)
        try:
            return a.reserve(other, "alpha", "entrant-1", task_id, str(n), at=110)
        except e.Conflict:
            return None

    with ThreadPoolExecutor(max_workers=8) as workers:
        tickets = list(workers.map(start, range(12)))
    assert sum(ticket is not None for ticket in tickets) == 2


def test_scopes_do_not_collide_and_raw_request_key_is_not_stored(arena):
    store, task_id = arena
    first = reserve(arena, key="private-request-key")
    other = a.reserve(store, "alpha", "entrant-2", task_id, "private-request-key", at=110)
    assert first["ledger_id"] != other["ledger_id"]
    assert first["session_id"] != other["session_id"]
    assert "private-request-key" not in json.dumps(store.get(a.LEDGERS, first["ledger_id"]))


def test_expired_reservations_release_capacity_but_not_their_keys(arena):
    store, _ = arena
    old = reserve(arena, lease_sec=1)
    reserve(arena, key="second", lease_sec=1)
    with pytest.raises(e.Conflict, match="limit"):
        reserve(arena, key="third")
    assert reserve(arena, at=111)["state"] == "released"
    new = reserve(arena, key="third", at=111)
    assert new["state"] == "reserved"
    with pytest.raises(e.Conflict, match="released"):
        bind(store, old, at=110)  # a delayed binder with an old clock is fenced out
    with pytest.raises(e.Conflict, match="not bound"):
        a.materialize(store, old["ledger_id"], old["reservation_id"])


def test_crash_after_binding_recovers_the_same_session_and_keeps_its_slot(arena):
    store, _ = arena
    ticket = reserve(arena)
    transact = store.transact

    def fail_intent(collection, identity, callback):
        if collection == a.INTENTS:
            raise OSError("process died before writing intent")
        return transact(collection, identity, callback)

    store.transact = fail_intent
    with pytest.raises(OSError):
        bind(store, ticket)
    ledger = store.get(a.LEDGERS, ticket["ledger_id"])
    assert ledger["entries"][ticket["reservation_id"]]["state"] == "bound"
    assert store.get(a.INTENTS, ticket["session_id"]) is None
    store.transact = transact
    repaired = a.reconcile(store, ticket["ledger_id"], at=250)
    assert repaired["released"] == []
    assert repaired["intents"][0]["deadline"] == 151
    assert repaired["intents"][0]["session_id"] == ticket["session_id"]
    assert bind(store, ticket, at=251) == repaired["intents"][0]


def test_lost_success_response_after_intent_write_is_idempotent(arena):
    store, _ = arena
    ticket = reserve(arena)
    transact = store.transact

    def lose_response(collection, identity, callback):
        result = transact(collection, identity, callback)
        if collection == a.INTENTS:
            raise OSError("response lost after commit")
        return result

    store.transact = lose_response
    with pytest.raises(OSError):
        bind(store, ticket)
    saved = store.get(a.INTENTS, ticket["session_id"])
    store.transact = transact
    assert bind(store, ticket, at=112) == saved


def test_reconcile_and_stale_bind_race_cannot_resurrect_released_slot(arena):
    store, _ = arena
    ticket = reserve(arena, lease_sec=1)

    def stale_bind():
        try:
            return bind(SqliteStore(store.path), ticket, at=110)
        except e.Conflict:
            return None

    with ThreadPoolExecutor(max_workers=2) as workers:
        binding = workers.submit(stale_bind)
        repair = workers.submit(a.reconcile, SqliteStore(store.path), ticket["ledger_id"], at=111)
        result, _ = binding.result(), repair.result()
    entry = store.get(a.LEDGERS, ticket["ledger_id"])["entries"][ticket["reservation_id"]]
    if result is None:
        assert entry["state"] == "released"
        assert store.get(a.INTENTS, ticket["session_id"]) is None
    else:
        assert entry["state"] == "bound"
        assert store.get(a.INTENTS, ticket["session_id"]) == result


def test_corrupt_intent_is_never_overwritten(arena):
    store, _ = arena
    ticket = reserve(arena)
    intent = bind(store, ticket)
    corrupt = {**intent, "deadline": 999}
    store.set(a.INTENTS, ticket["session_id"], corrupt)
    with pytest.raises(e.Conflict, match="different contents"):
        a.reconcile(store, ticket["ledger_id"], at=250)
    assert store.get(a.INTENTS, ticket["session_id"]) == corrupt


def test_history_bound_keeps_tombstones(arena, monkeypatch):
    store, _ = arena
    monkeypatch.setattr(a, "MAX_ENTRIES", 2)
    reserve(arena, lease_sec=1)
    ticket = reserve(arena, key="second", lease_sec=1)
    a.reconcile(store, ticket["ledger_id"], at=111)
    with pytest.raises(e.Conflict, match="history"):
        reserve(arena, key="third", at=112)
    assert reserve(arena, at=112)["state"] == "released"


def test_transaction_retry_callbacks_have_no_side_effects(arena):
    store, _ = arena
    transact = store.transact

    def retry(collection, identity, callback):
        before = store.get(collection, identity)
        original = copy.deepcopy(before)
        assert callback(before) == callback(before)
        assert before == original
        return transact(collection, identity, callback)

    store.transact = retry
    ticket = reserve(arena)
    intent = bind(store, ticket)
    assert a.reconcile(store, ticket["ledger_id"], at=200)["intents"] == [intent]


@pytest.mark.parametrize("kwargs", [{"at": True}, {"at": -1}, {"at": 110, "lease_sec": 0},
                                     {"at": 110, "lease_sec": 301}, {"at": 110, "lease_sec": True}])
def test_invalid_times_and_leases_fail_before_write(arena, kwargs):
    with pytest.raises(c.ContractError):
        reserve(arena, **kwargs)


def test_draft_and_missing_task_refused(arena):
    store, task_id = arena
    doc = store.get(e.EDITIONS, "alpha")
    doc["state"] = "draft"
    store.set(e.EDITIONS, "alpha", doc)
    with pytest.raises(e.Conflict, match="frozen"):
        reserve(arena)
    doc["state"] = "frozen"
    store.set(e.EDITIONS, "alpha", doc)
    store.delete(e.TASKS, task_id)
    with pytest.raises(c.ContractError, match="task version"):
        reserve(arena)
