"""Practice scenarios (#289): content shape, the hidden answer, recorded decisions and progress."""
import sys

import pytest

from gymhub import packages
from gymhub.envtasks import catalog, scenarios
from tests.test_board_auth import H, board  # noqa: F401
from tests.test_envtasks_rosters import _agent_client, _team, _token
from tests.test_envtasks_sessions import _env_tasks_on, _host, _setup, _submit, _workspace  # noqa: F401

pytestmark = [pytest.mark.workers_only, pytest.mark.skipif(sys.version_info < (3, 11), reason="env tasks")]

FIELDS = ("brief", "category", "difficulty", "minutes", "starter", "evidence", "agent_role", "checks", "debrief")


def test_five_scenarios_one_per_category_each_complete():
    rows = scenarios.all_scenarios()
    assert sorted(s["category"] for s in rows) == sorted(scenarios.CATEGORIES)
    assert len({s["id"] for s in rows}) == 5
    for s in rows:
        assert all(s[key] for key in FIELDS), s["id"]
        assert s["difficulty"] in ("easy", "medium", "hard") and 0 < s["minutes"] <= 60
        options = s["decision"]["options"]
        # one correct decision and at least one plausible failure, each explained
        assert sum(bool(o.get("correct")) for o in options) == 1, s["id"]
        assert len(options) >= 3 and all(o["why"] and o["label"] for o in options)
        assert len({o["id"] for o in options}) == len(options)
        assert "Plausible failure" in s["debrief"]
    # incident and code review are the pilot; the cost challenge is the only simulation and needs no workspace
    assert {s["id"] for s in rows if s["pilot"]} == {"incident-retry-storm", "code-review-boundary"}
    assert [s["id"] for s in rows if s["simulated"]] == ["cost-one-dollar"]
    assert all(s["task"] is None for s in rows if s["simulated"])


def test_linked_tasks_exist_in_the_pinned_gyms_and_are_not_duplicated():
    linked = [s["task"] for s in scenarios.all_scenarios() if s["task"]]
    assert len({(t["gym"], t["slug"]) for t in linked}) == len(linked)
    for task in linked:
        gym = packages.load(task["gym"])
        assert (gym.root / "problems" / task["slug"] / "problem.json").is_file(), task


def test_cost_challenge_is_computed_and_has_one_answer():
    cost = {s["id"]: scenarios.strategy_cost(s) for s in scenarios.COST_STRATEGIES}
    assert cost == {"frontier_solo": 1.08, "small_solo": 0.1344, "small_then_review": 0.5508, "plan_then_small": 0.2508}
    # the highest pass rate is over the cap: the trap; the answer is the best that fits
    top = max(scenarios.COST_STRATEGIES, key=lambda s: s["pass_rate"])
    assert cost[top["id"]] > scenarios.COST_BUDGET_USD
    assert scenarios.best_strategy() == "small_then_review"
    s = scenarios.get("cost-one-dollar")
    assert scenarios.correct_option(s) == "small_then_review"
    assert "simulation" in s["evidence"].lower() and "$1.00" in s["evidence"]


def test_public_view_never_carries_the_answer():
    for s in scenarios.all_scenarios():
        view = scenarios.public(s)
        text = repr(view)
        assert "debrief" not in view and "'correct'" not in text and "'why'" not in text
        for option in s["decision"]["options"]:
            assert option["why"] not in text


def test_routes_hide_until_decided_record_first_try_and_report_progress(board, tmp_path, monkeypatch):
    _, owner, ann, eve = _setup(board, tmp_path)
    catalog.publish(board.store, packages.load("terminal"))
    listed = ann.get("/api/env/scenarios", headers=H).json()
    assert len(listed["scenarios"]) == 5 and listed["categories"] == list(scenarios.CATEGORIES)
    row = next(r for r in listed["scenarios"] if r["id"] == "incident-retry-storm")
    assert row["progress"] == {"status": "not_started", "task_available": True, "task_passed": False,
                               "first_correct": None, "tries": 0}
    # the cost challenge links no task; the team task's gym is not published here
    cost = next(r for r in listed["scenarios"] if r["id"] == "cost-one-dollar")
    assert cost["progress"]["task_available"] is None
    cto = next(r for r in listed["scenarios"] if r["id"] == "startup-cto-split")
    assert cto["progress"]["task_available"] is False
    assert "'correct'" not in repr(listed) and "'why'" not in repr(listed) and "debrief" not in repr(listed)

    page = ann.get("/api/env/scenarios/incident-retry-storm", headers=H).json()
    assert "debrief" not in page
    url = "/api/env/scenarios/incident-retry-storm/decision"
    assert ann.post(url, headers=H, json={"option": "nope"}).status_code == 400
    assert ann.post(url, headers=H, json={}).status_code == 400
    assert ann.post("/api/env/scenarios/nope/decision", headers=H, json={"option": "x"}).status_code == 404

    wrong = ann.post(url, headers=H, json={"option": "scale_out"}).json()
    assert wrong["correct"] is False and wrong["first_correct"] is False and "retries" in wrong["why"]
    assert wrong["scenario"]["debrief"]
    right = ann.post(url, headers=H, json={"option": "fix_retries"}).json()
    assert right["correct"] is True and right["first_correct"] is False and right["tries"] == 2

    page = ann.get("/api/env/scenarios/incident-retry-storm", headers=H).json()
    assert page["debrief"] and page["progress"]["first"] == "scale_out" and page["progress"]["last"] == "fix_retries"
    assert page["progress"]["status"] == "decided"
    # another person's progress is their own
    assert "debrief" not in eve.get("/api/env/scenarios/incident-retry-storm", headers=H).json()

    # the cost challenge completes on the decision alone
    assert ann.post("/api/env/scenarios/cost-one-dollar/decision", headers=H,
                    json={"option": "small_then_review"}).json()["first_correct"] is True
    rows = {r["id"]: r for r in ann.get("/api/env/scenarios", headers=H).json()["scenarios"]}
    assert rows["cost-one-dollar"]["progress"]["status"] == "complete"

    # passing the linked task in practice completes the incident scenario
    host = _host(board, owner)
    session = ann.post("/api/env/sessions", headers=H, json={"gym": "terminal", "slug": "retry_storm"}).json()["session"]
    assert _submit(ann, session["session_id"], _workspace({"inference_client/retry.py": b"x = 1\n"})).status_code == 200
    job = host.post("/v1/worker/lease", json={"gyms": []}).json()["job"]
    final = {"status": "done", "ok": True, "result": {"status": "passed", "reward": 1, "verify_ms": 5}}
    assert host.post(f"/v1/worker/jobs/{job['id']}/complete", json={"final": final, "lease_id": job["lease_id"]}).status_code == 200
    rows = {r["id"]: r for r in ann.get("/api/env/scenarios", headers=H).json()["scenarios"]}
    assert rows["incident-retry-storm"]["progress"]["status"] == "complete"
    assert rows["incident-retry-storm"]["progress"]["task_passed"] is True


def test_agents_cannot_decide_for_a_person(board, tmp_path):
    _, _owner, ann, _eve = _setup(board, tmp_path)
    bot = _team(ann, include_me=False, agents=["Bot"])
    agent = _agent_client(board, _token(ann, bot["entrant_id"], "bot")["token"])
    assert agent.get("/api/env/scenarios").status_code == 403
    assert agent.post("/api/env/scenarios/cost-one-dollar/decision", json={"option": "small_then_review"}).status_code == 403
