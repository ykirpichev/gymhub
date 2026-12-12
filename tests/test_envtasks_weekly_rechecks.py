"""Weekly ranking must survive duplicate deliveries, lost responses and concurrent check requests."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest

from gymhub.envtasks import agentboard, competitions as weeks, service
from gymhub.store import SqliteStore

CID = "week-2026-W49"
WEEK = {"competition_id": CID, "tasks": [{"task_version_id": "v"}], "ends_at": 1, "final_check_at": 2}
SESSION = {"competition_id": CID, "task_version_id": "v", "uid": "owner",
           "entrant": {"entrant_id": "bot", "name": "Example", "view": "agent",
                       "members": [{"kind": "agent", "id": "a", "model": "m", "harness": "h"}]}}
ORIGINAL = {"status": "passed", "reward": 1, "submission_id": "sub_a", "tier": "trusted_worker", "submitted_at": 1}
CHECK = {"status": "failed", "reward": 0.25, "trusted": True, "finished_at": 5}


@pytest.fixture
def store(tmp_path):
    weeks.clear_cache()
    db = SqliteStore(str(tmp_path / "db.sqlite"))
    assert weeks.record(db, ORIGINAL, SESSION)
    yield db
    weeks.clear_cache()


def best(store):
    return store.get("standings", CID)["entries"]["bot"]["tasks"]["v"]


def test_recheck_is_immutable_even_after_original_redelivery_and_a_new_best(store):
    assert weeks.apply_reverify(store, CID, "sub_a", CHECK)
    saved = store.get("standings", CID)
    for duplicate in (CHECK, {**CHECK, "reward": 0}, {**CHECK, "reward": 1}, {"status": "infra_error"}):
        assert not weeks.apply_reverify(store, CID, "sub_a", duplicate)
        assert not weeks.record(store, ORIGINAL, SESSION)
        assert store.get("standings", CID) == saved
    assert best(store)["reward"] == 0.25 and best(store)["reverify"]["original"] == 1
    assert weeks.record(store, {**ORIGINAL, "submission_id": "sub_b", "reward": 0.75}, SESSION)
    assert not weeks.record(store, ORIGINAL, SESSION)
    assert best(store)["submission_id"] == "sub_b" and "reverify" not in best(store)
    assert not weeks.apply_reverify(store, CID, "sub_a", CHECK)
    assert not weeks.final_status(store, WEEK)["final"]


@pytest.mark.parametrize("invalid", [{"trusted": False}, {"trusted": 1}, {"status": "infra_error", "reward": None},
                                     {"reward": None}, {"reward": True}, {"reward": -1}, {"reward": 1.1},
                                     {"reward": "0.4"}, {"reward": float("nan")}, {"reward": float("inf")}])
def test_only_trusted_scored_checks_count_for_final_and_agents(store, invalid):
    assert not weeks.apply_reverify(store, CID, "sub_a", {**CHECK, **invalid})
    assert "reverify" not in best(store)
    assert weeks.final_status(store, WEEK)["checked"] == 0
    assert not weeks.final_status(store, WEEK)["final"]
    assert agentboard._rechecks(store, WEEK) == {}
    weeks.apply_reverify(store, CID, "sub_a", CHECK)
    assert weeks.final_status(store, WEEK)["final"]
    assert list(agentboard._rechecks(store, WEEK).values()) == [[1, 0]]


def test_old_inconclusive_note_does_not_certify_a_week(store):
    doc = store.get("standings", CID)
    doc["entries"]["bot"]["tasks"]["v"]["reverify"] = {**CHECK, "trusted": False}
    store.set("standings", CID, doc)
    assert not weeks.final_status(store, WEEK)["final"]
    assert agentboard._rechecks(store, WEEK) == {}
    week = weeks.standings(store, WEEK)
    assert "checked" not in week["rows"][0]["tasks"][0]


def test_racing_recheck_requests_cannot_reset_a_claimed_job(store, monkeypatch):
    from gymhub.envtasks import remote

    store.set("submissions", "sub_a", {"session_id": "ses_a"})
    monkeypatch.setattr(remote, "wake_hosts", lambda *_: None)
    barrier = Barrier(2)
    get = store.get

    def synchronized_read(collection, key):
        row = get(collection, key)
        if collection == "task_versions":
            barrier.wait(timeout=5)
        return row

    monkeypatch.setattr(store, "get", synchronized_read)
    with ThreadPoolExecutor(2) as workers:
        results = list(workers.map(lambda _: weeks.reverify(store, WEEK), range(2)))
    assert sorted(results) == [[], ["rev_a"]]
    store.set("jobs", "rev_a", {"status": "running", "lease_id": "lease"}, merge=True)
    monkeypatch.setattr(store, "get", get)
    assert weeks.reverify(store, WEEK) == []
    assert store.get("jobs", "rev_a")["lease_id"] == "lease"


@pytest.mark.parametrize("bad", [True, -0.01, 1.001, float("nan"), float("inf")])
def test_invalid_reward_is_never_ranked_or_coerced_to_a_score(store, bad):
    assert not weeks.record(store, {**ORIGINAL, "reward": bad, "submission_id": "sub_c"}, SESSION)
    job = {"submission_id": "sub_a", "competition_id": CID, "reverify": True}
    check = service.finish(store, job, {"status": "done", "result": {"status": "passed", "reward": bad}})
    assert check["status"] == "verifier_error" and check["reward"] is None


def test_late_recheck_belongs_only_to_the_displaced_winner(store):
    store.set("results", "sub_a", {**ORIGINAL, "competition_id": CID})
    # A faster tie takes first while the recheck of the original is running.
    doc = store.get("standings", CID)
    doc["entries"]["bot"]["tasks"]["v"]["elapsed_ms"] = 200
    store.set("standings", CID, doc)
    assert weeks.record(store, {**ORIGINAL, "submission_id": "sub_b", "elapsed_ms": 100}, SESSION)
    assert not weeks.apply_reverify(store, CID, "sub_a", CHECK)
    assert "reverify" not in best(store)
    assert weeks.apply_reverify(store, CID, "sub_b", {**CHECK, "reward": 0.5})
    assert not weeks.record(store, ORIGINAL, SESSION)
    assert best(store)["reward"] == 0.5
    assert store.get("standings", CID)["past_rechecks"]["sub_a"]["original"] == 1
    assert "past_rechecks" not in weeks.standings(store, WEEK)


def test_over_budget_entries_do_not_take_a_final_check_slot(store):
    doc = store.get("standings", CID)
    doc["entries"]["bot"]["tasks"]["v"]["over"] = ["usd"]
    store.set("standings", CID, doc)
    assert weeks.final_status(store, WEEK)["of"] == 0
    assert weeks.standings(store, WEEK)["rows"][0]["rank"] is None


@pytest.mark.parametrize("committed", [False, True])
def test_agent_stats_recover_when_the_first_result_delivery_is_interrupted(store, monkeypatch, committed):
    from gymhub import leaderboard

    monkeypatch.setattr(leaderboard, "trusted", lambda *args: True)
    store.set("sessions", "ses_a", {**SESSION, "session_id": "ses_a", "state": "completed"})
    job = {"session_id": "ses_a", "submission_id": "sub_a", "gym": "demo"}
    final = {"status": "done", "result": {"status": "passed", "reward": 1}}
    record = agentboard.record

    def interrupt(*args):
        if committed:
            record(*args)
        raise RuntimeError("lost response")

    with monkeypatch.context() as patch:
        patch.setattr(agentboard, "record", interrupt)
        with pytest.raises(RuntimeError, match="lost response"):
            service.finish(store, job, final)
    assert store.get("results", "sub_a")["reward"] == 1
    for _ in range(2):
        service.finish(store, job, {"status": "done", "result": {"status": "failed", "reward": 0}})
    config, = store.get("agent_stats", CID)["configs"].values()
    assert config["tasks"]["v"]["attempts"] == config["tasks"]["v"]["solved"] == 1


def test_old_result_replay_cannot_count_again_without_a_receipt(store):
    store.set("results", "sub_a", {**ORIGINAL, "session_id": "ses_a"})
    store.set("sessions", "ses_a", {**SESSION, "session_id": "ses_a", "state": "completed"})
    service.finish(store, {"session_id": "ses_a", "submission_id": "sub_a", "gym": "demo"}, {"status": "error"})
    assert store.get("agent_stats", CID) is None


def test_provider_qualified_setups_stay_distinct_and_legacy_stats_still_join(store, monkeypatch):
    import hashlib

    def session(harness, model):
        member = {"kind": "agent", "id": "a", "harness": harness, "model": model}
        return {**SESSION, "entrant": {**SESSION["entrant"], "members": [member]}}

    one, two = session("runner", "provider/model"), session("runner/provider", "model")
    old_key = hashlib.sha256(b"agent|runner/provider/model").hexdigest()[:16]
    numbers = {"attempts": 1, "solved": 0, "reward_sum": 0, "cost_sum": 0, "cost_n": 0, "hosted": 0, "solve_ms": []}
    legacy = {"bracket": "agent", "agents": agentboard.agent_setups(one["entrant"]), "tasks": {"v": numbers}}
    store.set("agent_stats", CID, {"configs": {old_key: legacy}})
    assert agentboard.record(store, ORIGINAL, one)
    assert agentboard.record(store, {**ORIGINAL, "submission_id": "sub_b"}, two)
    monkeypatch.setattr(agentboard, "weeks_for", lambda *args: [WEEK])
    monkeypatch.setattr(agentboard, "_rechecks", lambda *args: {
        agentboard.setup_key("agent", agentboard.agent_setups(one["entrant"])): [1, 1]})
    rows = agentboard.board(store)["rows"]
    assert {r["agents"][0]["harness"]: (r["attempts"], r["weeks"], r["rechecked"]) for r in rows} == {
        "runner": (2, 1, 1), "runner/provider": (1, 1, 0)}
    assert agentboard.setup_key("agent", [{"harness": "a", "model": "b+c/d"}]) != agentboard.setup_key(
        "agent", [{"harness": "a", "model": "b"}, {"harness": "c", "model": "d"}])


@pytest.mark.parametrize("change", [{"submission_id": ""}, {"submission_id": 9}, {"submission_id": "other"},
                                    {"session_id": "other"}, {"competition_id": "other"}])
def test_invalid_or_unrelated_receipts_cannot_contribute_to_a_setup(store, change):
    assert not agentboard.record(store, {**ORIGINAL, **change}, {**SESSION, "submission_id": "sub_a", "session_id": "a"})
    assert store.get("agent_stats", CID) is None
