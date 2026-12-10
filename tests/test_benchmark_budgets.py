"""Compute-budget holds, settlement and teardown (Arena C2): cap and failure simulations, no workloads."""

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from gymhub.envtasks.benchmarks import admission as a, budgets as b, contracts as c, editions as e
from gymhub.store import SqliteStore

CAP, MODEL_CAP = 1000, 2000


@pytest.fixture
def attempt(tmp_path):
    """A bound attempt: admitted at 111, deadline 151 (wall 40), compute cap 1000, model cap 2000."""
    store = SqliteStore(tmp_path / "budgets.db")
    manifest = json.loads((Path(__file__).parent / "fixtures/benchmarks/task-v1.json").read_text())
    manifest["environment"]["limits"]["wall_sec"] = 40
    task = e.publish_task(store, manifest)
    policy = {"schema": 1, "kind": "benchmark_edition_policy", "task_versions": [task["id"]],
              "starts_at": 100, "ends_at": 200, "attempt_limit": 2,
              "ranking_rule": "resolved-rate@1", "denominator_rule": "all-starts@1",
              "cohort_digest": "sha256:" + "e" * 64,
              "budget": {"wall_sec": 60, "compute_micro_usd": CAP, "model_micro_usd": MODEL_CAP}}
    draft = e.save_draft(store, "alpha", policy)
    e.freeze(store, "alpha", expected_digest=draft["policy_digest"])
    ticket = a.reserve(store, "alpha", "entrant-1", task["id"], "start-1", at=110)
    intent = a.bind(store, ticket["ledger_id"], ticket["reservation_id"], at=111)
    assert intent["deadline"] == 151
    return store, intent["session_id"]


def hold(attempt, key="sandbox-1", amount=400, at=112, resource=None, **kw):
    store, sid = attempt
    return b.hold(store, sid, key, resource or key, amount, at=at, **kw)


def test_hold_then_settle_charges_the_measured_cost(attempt):
    store, sid = attempt
    first = hold(attempt)
    assert first["state"] == "held" and first["expires_at"] == 151  # lease clamped to the deadline
    assert b.read(store, sid)["held_micro_usd"] == 400
    done = b.settle(store, sid, first["hold_id"], 123, at=130)
    assert (done["state"], done["charged"]) == ("settled", 123)
    use = b.read(store, sid)
    assert (use["compute_micro_usd"], use["held_micro_usd"], use["over"]) == (123, 0, [])
    assert b.settle(store, sid, first["hold_id"], 123, at=140) == done  # replay is a no-op
    with pytest.raises(e.Conflict, match="different cost"):
        b.settle(store, sid, first["hold_id"], 124, at=140)


def test_replayed_hold_key_holds_once_and_cannot_change(attempt):
    store, sid = attempt
    first = hold(attempt)
    assert hold(attempt, at=113) == first
    with pytest.raises(e.Conflict, match="different resource or amount"):
        hold(attempt, amount=401)
    assert b.read(store, sid)["held_micro_usd"] == 400


def test_hard_cap_counts_open_holds_and_settled_charges(attempt):
    store, sid = attempt
    one = hold(attempt, "a", 600)
    with pytest.raises(e.Conflict, match="compute budget exhausted"):
        hold(attempt, "b", 401)
    b.settle(store, sid, one["hold_id"], 100, at=120)  # frees 500
    hold(attempt, "b", 900, at=121)
    with pytest.raises(e.Conflict, match="exhausted"):
        hold(attempt, "c", 1, at=122)


def test_concurrent_holds_never_pass_the_cap(attempt):
    store, sid = attempt
    def try_hold(i):
        try:
            return b.hold(store, sid, f"k{i}", f"r{i}", 300, at=112)
        except e.Conflict:
            return None
    with ThreadPoolExecutor(8) as pool:
        got = [r for r in pool.map(try_hold, range(16)) if r]
    assert len(got) == 3  # 3 * 300 <= 1000 < 4 * 300
    assert b.read(store, sid)["held_micro_usd"] == 900


def test_worker_death_expires_the_hold_charges_it_in_full_and_asks_for_teardown(attempt):
    store, sid = attempt
    lost = hold(attempt, "lost", 300, lease_sec=10)  # expires at 122
    hold(attempt, "alive", 200, at=113, lease_sec=30)
    assert b.teardown(store, sid, at=121) == []
    stop = b.teardown(store, sid, at=122)
    assert stop == [{"hold_id": lost["hold_id"], "resource": "lost", "state": "expired"}]
    use = b.read(store, sid)
    assert (use["compute_micro_usd"], use["held_micro_usd"], use["unmeasured_holds"]) == (300, 200, 1)
    # the executor stopped it and finally got a measurement: it replaces the worst case
    b.settle(store, sid, lost["hold_id"], 40, at=125)
    assert b.read(store, sid)["compute_micro_usd"] == 40
    assert b.teardown(store, sid, at=126) == []


def test_unmeasured_settlement_charges_the_hold(attempt):
    store, sid = attempt
    h = hold(attempt, amount=250)
    assert b.settle(store, sid, h["hold_id"], None, at=120)["charged"] == 250
    assert b.read(store, sid)["unmeasured_holds"] == 1


def test_overrun_is_recorded_not_capped_away(attempt):
    store, sid = attempt
    h = hold(attempt, amount=900)
    b.settle(store, sid, h["hold_id"], 1500, at=150)
    use = b.read(store, sid)
    assert use["compute_micro_usd"] == 1500 and use["over"] == ["compute_micro_usd"]
    with pytest.raises(e.Conflict, match="exhausted"):
        hold(attempt, "next", 0 + 1, at=150)


def test_deadline_stops_new_holds_and_tears_down_open_ones(attempt):
    store, sid = attempt
    h = hold(attempt, "long", 100, lease_sec=3600)
    with pytest.raises(e.Conflict, match="deadline"):
        hold(attempt, "late", 1, at=151)
    with pytest.raises(e.Conflict, match="deadline|before admission"):
        hold(attempt, "early", 1, at=110)
    assert [x["resource"] for x in b.teardown(store, sid, at=151)] == ["long"]  # expired at the deadline
    assert b.read(store, sid)["compute_micro_usd"] == 100
    assert hold(attempt, "long", 100, lease_sec=3600)["state"] == "expired"  # a replay after the deadline reads back
    b.settle(store, sid, h["hold_id"], 60, at=160)


def test_model_cost_is_declared_cumulative_and_null_when_unknown(attempt):
    store, sid = attempt
    hold(attempt)
    assert b.read(store, sid)["model_micro_usd"] is None
    b.declare_model(store, sid, "agent-a", 500, at=120)
    b.declare_model(store, sid, "agent-a", 300, at=121)  # a stale retry never lowers or adds
    use = b.declare_model(store, sid, "agent-b", 1600, at=122)
    assert use["model_micro_usd"] == 2100 and use["over"] == ["model_micro_usd"]
    assert b.read(store, sid)["compute_micro_usd"] == 0  # model spend never touches GymHub's compute cap


def test_needs_an_admitted_intent_and_bounded_inputs(attempt):
    store, sid = attempt
    other = "bs_" + "0" * 64
    with pytest.raises(e.Conflict, match="no admitted session intent"):
        b.hold(store, other, "k", "r", 1, at=112)
    for bad in [dict(amount=-1), dict(amount=True), dict(key="has space"), dict(lease_sec=0), dict(lease_sec=3601)]:
        kw = {"key": "k", "amount": 1, **bad}
        with pytest.raises(c.ContractError):
            hold(attempt, kw.pop("key"), kw.pop("amount"), **kw)
    with pytest.raises(c.ContractError):
        b.hold(store, "not-a-session", "k", "r", 1, at=112)
    assert b.read(store, other) is None


def test_hold_history_is_bounded(attempt):
    store, sid = attempt
    for i in range(b.MAX_HOLDS):
        h = b.hold(store, sid, f"k{i}", f"r{i}", 1, at=112)
        b.settle(store, sid, h["hold_id"], 0, at=112)
    with pytest.raises(e.Conflict, match="history is full"):
        b.hold(store, sid, "one-more", "r", 1, at=113)


def test_corrupt_ledger_is_refused_not_repaired(attempt):
    store, sid = attempt
    h = hold(attempt)
    doc = store.get(b.BUDGETS, sid)
    doc["holds"][h["hold_id"]]["charged"] = 5  # an open hold with a charge
    store.set(b.BUDGETS, sid, doc)
    with pytest.raises(c.ContractError):
        b.settle(store, sid, h["hold_id"], 1, at=120)
    doc["holds"][h["hold_id"]]["charged"] = 0
    doc["caps"]["compute_micro_usd"] = 10 ** 9  # a raised cap no longer matches the intent
    store.set(b.BUDGETS, sid, doc)
    with pytest.raises(e.Conflict, match="intent changed"):
        hold(attempt, "x", 1)


def test_callbacks_are_pure_under_retry(attempt, monkeypatch):
    store, sid = attempt
    hold(attempt)
    real = store.transact

    def twice(collection, doc_id, fn):
        before = store.get(collection, doc_id)
        snapshot = json.dumps(before, sort_keys=True)
        fn(before)  # a Firestore retry runs the callback again on the same input
        assert json.dumps(before, sort_keys=True) == snapshot
        return real(collection, doc_id, fn)

    monkeypatch.setattr(store, "transact", twice)
    h = hold(attempt, "second", 100, at=113)
    b.settle(store, sid, h["hold_id"], 50, at=114)
    b.declare_model(store, sid, "agent-a", 5, at=115)
    b.teardown(store, sid, at=116)
    assert b.read(store, sid)["held_micro_usd"] == 400
