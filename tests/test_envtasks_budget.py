"""Swarm budgets and cost (RFC 002 step 3, gymhub/envtasks/budget.py): what an attempt used and cost,
caps that make it unranked (shown, not scored), and cost-ranked agent views."""

import sys

import pytest

from gymhub.envtasks import budget, competitions
from gymhub.store import SqliteStore
from tests.test_board_auth import H, board, client, sign_in  # noqa: F401  (fixture)
from tests.test_envtasks_competitions import _verify
from tests.test_envtasks_sessions import _host, _setup, _workspace

pytestmark = [pytest.mark.workers_only, pytest.mark.skipif(sys.version_info < (3, 11), reason="tomllib is Python 3.11+")]


@pytest.fixture(autouse=True)
def _env_tasks_on(monkeypatch):
    monkeypatch.setenv("GYMHUB_ENV_TASKS", "1")
    competitions.clear_cache()
    yield
    competitions.clear_cache()


def _roster(humans=1, agents=0):
    return {"members": [{"kind": "human", "id": f"u{i}"} for i in range(humans)] + [{"kind": "agent", "id": f"a{i}"} for i in range(agents)]}


def test_budgets_are_validated():
    assert budget.normalize(None) == budget.DEFAULT
    assert budget.normalize({"usd": 2})["usd"] == 2.0
    for bad in ({"agent_minutes": 0.5}, {"merge_checks": 1.5}, {"tokens": 1}, {"usd": 0}, {"usd": -1}, {"merge_checks": 1000}, {"agent_minutes": "lots"}, {"usd": True}):
        with pytest.raises(budget.BudgetError):
            budget.normalize(bad)


def test_usage_is_observed_or_declared_and_unknown_is_never_zero(tmp_path):
    store = SqliteStore(str(tmp_path / "db.sqlite"))
    hour = 3600 * 1000
    solo = budget.summary(store, {"entrant": _roster(), "where": "local"}, hour, None)
    assert solo["cost_usd"] == 0 and solo["over"] == [] and solo["agent_minutes"] == 0  # your own machine, no agents
    remote = budget.summary(store, {"entrant": _roster(), "where": "remote", "team": {"checks": 5}}, hour, None)
    assert remote["usd_sandbox"] == round(budget.SANDBOX_USD_PER_HOUR + 5 * budget.CHECK_USD, 4)
    swarm = {"entrant": _roster(1, 4), "where": "local"}
    unknown = budget.summary(store, swarm, hour, None)
    assert unknown["cost_usd"] is None and unknown["agent_minutes"] == 240 and unknown["over"] == ["agent_minutes"]
    declared = budget.summary(store, {**swarm, "declared": {"a0": 1.5, "a1": 2.0}}, hour // 4, 0.5, submitter="a0")
    assert declared["usd_declared"] == 3.5 and declared["cost_usd"] == 3.5 and declared["over"] == []  # a0's 1.5 is the max
    pricey = budget.summary(store, {**swarm, "declared": {"a0": 50}}, 60000, None)
    assert pricey["over"] == ["usd"]


def _attempt(board, person, cid, view_team=None, cost=None, reward=1.0, host=None):
    task = {"gym": "systems", "slug": "fix_rate_limiter", **({"entrant_id": view_team} if view_team else {})}
    session = person.post(f"/api/env/competitions/{cid}/sessions", json=task, headers=H).json()["session"]
    headers = {**H, "Idempotency-Key": session["session_id"], "Content-Type": "application/x-tar"}
    if cost is not None:
        headers["X-Agent-Cost-Usd"] = str(cost)
    assert person.post(f"/api/env/sessions/{session['session_id']}/submit", content=_workspace({"a.py": b"x"}), headers=headers).status_code == 200
    _verify(host, reward)
    return session


def test_agent_views_rank_by_cost_and_over_budget_is_shown_not_ranked(board, tmp_path):
    from tests.test_envtasks_rosters import _team

    _gym, owner, ann, eve = _setup(board, tmp_path)
    cid = competitions.week_id()
    set_ = owner.put(f"/api/env/competitions/{cid}", json={"tasks": [{"gym": "systems", "slug": "fix_rate_limiter"}],
                                                          "budget": {"usd": 3}}, headers=H)
    assert set_.status_code == 200 and set_.json()["competition"]["budget"]["usd"] == 3.0
    assert owner.put(f"/api/env/competitions/{cid}", json={"tasks": [{"gym": "systems", "slug": "fix_rate_limiter"}],
                                                          "budget": {"gpus": 1}}, headers=H).status_code == 400
    host = _host(board, owner)
    cheap = _team(ann, "Cheap", agents=["a"])
    dear = _team(eve, "Dear", agents=["a", "b"])
    silent = _team(owner, "Silent", agents=["a"])
    broke = _team(ann, "Broke", agents=["a"])
    _attempt(board, eve, cid, dear["entrant_id"], cost=2.0, host=host)
    _attempt(board, ann, cid, cheap["entrant_id"], cost=0.5, host=host)
    _attempt(board, owner, cid, silent["entrant_id"], host=host)
    _attempt(board, ann, cid, broke["entrant_id"], cost=9.0, host=host)
    board_ = ann.get(f"/api/env/competitions/{cid}/standings?view=hybrid", headers=H).json()
    assert board_["rule"] == competitions.COST_RULE and board_["budget"]["usd"] == 3.0
    rows = [(r["name"], r["rank"], r["cost_usd"], r["over_budget"]) for r in board_["rows"]]
    assert rows == [("Cheap", 1, 0.5, []), ("Dear", 2, 2.0, []), ("Silent", 3, None, []), ("Broke", None, 9.0, ["usd"])]
    assert board_["rows"][0]["value"] == 2.0  # reward per dollar
    everyone = ann.get(f"/api/env/competitions/{cid}/standings", headers=H).json()
    assert everyone["rule"] == competitions.RULE and everyone["rows"][-1]["rank"] is None
    mine = ann.get(f"/api/env/competitions/{cid}", headers=H).json()["sessions"]
    usage = [ann.get(f"/api/env/sessions/{s['session_id']}", headers=H).json()["session"]["result"].get("usage") for s in mine]
    assert sorted((u["usd_declared"], u["over"]) for u in usage) == [(0.5, []), (9.0, ["usd"])]


def test_cap_uses_known_sandbox_and_checks_when_agent_cost_is_unknown(tmp_path, monkeypatch):
    store = SqliteStore(str(tmp_path / "db.sqlite"))
    session = {"entrant": _roster(agents=1), "where": "remote", "team": {"checks": 2}}
    monkeypatch.setattr(budget, "of_session", lambda *_: {**budget.DEFAULT, "usd": 0.005})
    # One minute plus two checks is exactly the cap. One more millisecond exceeds it.
    at_limit = budget.summary(store, session, 60000, None)
    assert at_limit["over"] == [] and at_limit["cost_usd"] is None
    for declared in (None, 0):
        over = budget.summary(store, session, 60001, declared)
        assert over["over"] == ["usd"]
        assert (over["cost_usd"] is None) == (declared is None)
        assert over["usd_declared"] == declared


def test_caps_compare_before_rounding_and_do_not_double_count_a_retry(tmp_path, monkeypatch):
    store = SqliteStore(str(tmp_path / "db.sqlite"))
    session = {"entrant": _roster(agents=2), "declared": {"a0": 0.1, "a1": 0.2}}
    monkeypatch.setattr(budget, "of_session", lambda *_: {**budget.DEFAULT, "usd": 0.3, "agent_minutes": 1})
    assert budget.summary(store, session, 30000, 0.1, "a0")["over"] == []
    assert budget.summary(store, session, 30001, 0.100001, "a0")["over"] == ["agent_minutes", "usd"]


def test_weekly_overrun_before_display_rounding_is_unranked(board, tmp_path):
    from tests.test_envtasks_rosters import _team

    _gym, owner, ann, _eve = _setup(board, tmp_path)
    cid = competitions.week_id()
    response = owner.put(f"/api/env/competitions/{cid}", json={"tasks": [{"gym": "systems", "slug": "fix_rate_limiter"}],
                                                                 "budget": {"usd": 1}}, headers=H)
    assert response.status_code == 200
    team = _team(ann, "Tiny overrun", agents=["a"])
    _attempt(board, ann, cid, team["entrant_id"], cost=1.000001, host=_host(board, owner))
    for view in ("hybrid", "all"):
        rows = ann.get(f"/api/env/competitions/{cid}/standings?view={view}", headers=H).json()["rows"]
        assert len(rows) == 1 and rows[0]["over_budget"] == ["usd"] and rows[0]["rank"] is None
