"""The open agent leaderboard: setups (harness + model) ranked by pass rate over every scored attempt
(gymhub/envtasks/agentboard.py), trust labels, and the anti-gaming rules at the start of an attempt."""

import sys

import pytest

from gymhub.envtasks import agentboard, competitions, service
from tests.test_board_auth import H, board, client, sign_in  # noqa: F401  (fixture)
from tests.test_envtasks_competitions import _env_tasks_on, _verify  # noqa: F401  (autouse fixture)
from tests.test_envtasks_rosters import _agent_client, _team, _token
from tests.test_envtasks_sessions import _host, _setup, _workspace

pytestmark = [pytest.mark.workers_only, pytest.mark.skipif(sys.version_info < (3, 11), reason="tomllib is Python 3.11+")]

TASK = {"gym": "systems", "slug": "fix_rate_limiter"}


def _agent(board, person, name, agents=("claude",), model="claude-opus-5-5", harness="claude-code 3.1"):
    reply = person.post("/api/env/entrants", json={"name": name, "include_me": False,
                                                    "agents": [{"name": a, "model": model, "harness": harness} for a in agents]}, headers=H)
    assert reply.status_code == 200, reply.text
    team = reply.json()["entrant"]
    return team, _agent_client(board, _token(person, team["entrant_id"], team["members"][0]["id"])["token"])


def _attempt(agent, cid, cost="0.50", key="k"):
    started = agent.post(f"/api/env/competitions/{cid}/sessions", json=TASK)
    assert started.status_code == 200, started.text
    sid = started.json()["session"]["session_id"]
    reply = agent.post(f"/api/env/sessions/{sid}/submit", content=_workspace({"a.py": key.encode()}),
                       headers={"Idempotency-Key": key, "Content-Type": "application/x-tar", "X-Agent-Cost-Usd": cost})
    assert reply.status_code == 200, reply.text
    return sid


def test_every_scored_attempt_counts_once_with_cost_time_and_a_trust_label(board, tmp_path):
    _gym, owner, ann, _eve = _setup(board, tmp_path)
    host = _host(board, owner)
    _team_doc, agent = _agent(board, ann, "Ann's bots")
    cid = agent.get("/api/env/competitions/current").json()["competition"]["competition_id"]
    _attempt(agent, cid, key="one")
    _verify(host, 0.5)
    _attempt(agent, cid, key="two")
    job = _verify(host, 1)

    data = ann.get("/api/env/agents", headers=H).json()
    assert data["rule"] == agentboard.RULE and data["scope"] == "week"
    [row] = data["rows"]
    assert row["label"] == "claude-code 3.1 · claude-opus-5-5" and row["bracket"] == "agent"
    assert (row["attempts"], row["solved"], row["pass_rate"], row["mean_reward"]) == (2, 1, 0.5, 0.75)
    assert row["cost_per_solve"] == pytest.approx(1.0) and row["cost_per_attempt"] == pytest.approx(0.5)
    assert row["trust"] == "declared" and row["hosted_share"] == 0 and row["entrants"] == 1
    assert row["median_solve_ms"] is not None and 0 < row["pass_low"] < 0.5

    # A repeat of the same verification (a retried complete) never counts twice.
    final = {"status": "done", "ok": True, "result": {"status": "passed", "reward": 1, "components": {}}}
    service.finish(board.store, {**board.store.get("jobs", job["id"]), "id": job["id"]}, final)
    competitions.clear_cache()
    assert ann.get("/api/env/agents", headers=H).json()["rows"][0]["attempts"] == 2

    # The weekly standings say how far the work was seen: on the entrant's own machine here.
    rows = ann.get(f"/api/env/competitions/{cid}/standings?view=agent", headers=H).json()["rows"]
    assert rows[0]["trust"] == "declared"

    # Per task and per season; CSV for anyone who wants the raw numbers.
    assert ann.get("/api/env/agents?task=systems/fix_rate_limiter", headers=H).json()["rows"][0]["attempts"] == 2
    assert ann.get("/api/env/agents?task=nope/nope", headers=H).status_code == 404
    season = ann.get("/api/env/agents?scope=season", headers=H).json()
    assert season["rows"][0]["weeks"] == 1
    csv = ann.get("/api/env/agents?format=csv", headers=H)
    assert csv.headers["content-type"].startswith("text/csv")
    assert csv.text.splitlines()[0].startswith("rank,bracket,label,pass_rate") and "claude-opus-5-5" in csv.text
    assert ann.get("/api/env/agents?bracket=robots", headers=H).status_code == 400
    assert ann.get("/api/env/agents?bracket=hybrid", headers=H).json()["rows"] == []


def test_the_open_board_is_off_until_the_admin_opens_it_and_names_nobody(board, tmp_path, monkeypatch):
    _gym, owner, ann, _eve = _setup(board, tmp_path)
    host = _host(board, owner)
    _team_doc, agent = _agent(board, ann, "Ann's secret team")
    cid = agent.get("/api/env/competitions/current").json()["competition"]["competition_id"]
    _attempt(agent, cid)
    _verify(host, 1)
    stranger = client(board)
    assert stranger.get("/api/env/open/agents").status_code == 404
    monkeypatch.setenv("GYMHUB_PUBLIC_AGENT_BOARD", "1")
    reply = stranger.get("/api/env/open/agents")
    assert reply.status_code == 200, reply.text
    assert reply.json()["rows"][0]["solved"] == 1
    assert "Ann" not in reply.text and "secret" not in reply.text


def test_an_agent_team_has_a_few_attempts_per_task_each_week(board, tmp_path, monkeypatch):
    monkeypatch.setenv("GYMHUB_AGENT_ATTEMPTS", "1")
    _gym, owner, ann, _eve = _setup(board, tmp_path)
    host = _host(board, owner)
    _team_doc, agent = _agent(board, ann, "Bots")
    cid = agent.get("/api/env/competitions/current").json()["competition"]["competition_id"]
    _attempt(agent, cid)
    _verify(host, 0)
    again = agent.post(f"/api/env/competitions/{cid}/sessions", json=TASK)
    assert again.status_code == 429 and "1 scored attempt per task" in again.json()["detail"]
    # People alone are not capped by this rule.
    assert ann.post(f"/api/env/competitions/{cid}/sessions", json=TASK, headers=H).status_code == 200


def test_one_entry_per_agent_setup_per_person_per_task(board, tmp_path):
    _gym, owner, ann, eve = _setup(board, tmp_path)
    host = _host(board, owner)
    _first, bots = _agent(board, ann, "Bots")
    cid = bots.get("/api/env/competitions/current").json()["competition"]["competition_id"]
    _attempt(bots, cid)
    _verify(host, 1)
    _second, twin = _agent(board, ann, "Bots again")  # same harness and model, same person
    refused = twin.post(f"/api/env/competitions/{cid}/sessions", json=TASK)
    assert refused.status_code == 409 and "One entry per agent setup" in refused.json()["detail"]
    _third, other = _agent(board, ann, "Codex bots", model="gpt-5.5", harness="codex 1.0")  # a different setup
    assert other.post(f"/api/env/competitions/{cid}/sessions", json=TASK).status_code == 200
    _eves, eves = _agent(board, eve, "Eve's bots")  # someone else with the same setup
    assert eves.post(f"/api/env/competitions/{cid}/sessions", json=TASK).status_code == 200


def test_a_lucky_short_run_does_not_outrank_a_long_good_one(board, tmp_path):
    _gym, _owner, ann, _eve = _setup(board, tmp_path)
    store = board.store
    week = competitions.current(store)
    tv = week["tasks"][0]["task_version_id"]

    def config(harness, attempts, solved, cost):
        return {"bracket": "agent", "agents": [{"harness": harness, "model": "m"}], "entrants": ["x"],
                "tasks": {tv: {"attempts": attempts, "solved": solved, "reward_sum": solved, "cost_sum": cost,
                               "cost_n": attempts, "hosted": attempts, "solve_ms": [60000] * solved}}}

    store.set("agent_stats", week["competition_id"], {"configs": {
        "a": config("lucky", 3, 3, 3.0), "b": config("steady", 50, 45, 50.0), "c": config("cheap", 50, 45, 5.0)}})
    competitions.clear_cache()
    rows = ann.get("/api/env/agents", headers=H).json()["rows"]
    assert [r["agents"][0]["harness"] for r in rows] == ["cheap", "steady", "lucky"]
    assert rows[0]["trust"] == "observed" and rows[0]["cost_per_solve"] == pytest.approx(5 / 45, abs=1e-4)
    assert agentboard.wilson_low(3, 3) < agentboard.wilson_low(45, 50)
