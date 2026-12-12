"""The weekly challenge and its leaderboard (gymhub/envtasks/competitions.py, competition_routes.py)."""

import sys
from datetime import datetime, timezone

import pytest

from gymhub.envtasks import competitions, contracts
from tests.test_board_auth import H, board, client, sign_in  # noqa: F401  (fixture)
from tests.test_envtasks_sessions import _host, _setup, _submit, _workspace

pytestmark = [pytest.mark.workers_only, pytest.mark.skipif(sys.version_info < (3, 11), reason="tomllib is Python 3.11+")]


@pytest.fixture(autouse=True)
def _env_tasks_on(monkeypatch):
    monkeypatch.setenv("GYMHUB_ENV_TASKS", "1")
    competitions.clear_cache()
    yield
    competitions.clear_cache()


def _second_task(store):
    pointer = store.get("env_tasks", "systems__fix_rate_limiter")
    version = store.get("task_versions", pointer["version"])
    store.set("task_versions", "systems__log_report__0", {**version, "id": "systems__log_report__0", "task_id": "log_report",
                                                          "title": "Log report"})
    store.set("env_tasks", "systems__log_report", {**pointer, "slug": "log_report", "version": "systems__log_report__0",
                                                  "title": "Log report", "order": 2})


def _verify(host, reward, status=None):
    job = host.post("/v1/worker/lease", json={"gyms": []}).json()["job"]
    final = {"status": "done", "ok": True, "output": "",
             "result": {"status": status or ("passed" if reward >= 1 else "failed"), "reward": reward,
                        "components": {"reward": reward}}}
    host.post(f"/v1/worker/jobs/{job['id']}/complete", json={"final": final, "lease_id": job["lease_id"]})
    return job


def test_weeks_are_iso_weeks_in_utc():
    at = datetime(2026, 12, 9, 15, 0, tzinfo=timezone.utc).timestamp()  # a Wednesday
    assert competitions.week_id(at) == "week-2026-W50"
    start, end = competitions.week_window(at)
    assert datetime.fromtimestamp(start, timezone.utc) == datetime(2026, 12, 7, tzinfo=timezone.utc)
    assert end - start == 7 * 24 * 3600
    assert competitions.week_id(datetime(2027, 1, 1, tzinfo=timezone.utc).timestamp()) == "week-2026-W53"


def test_the_rotation_moves_on_each_week(board, tmp_path, monkeypatch):
    _setup(board, tmp_path)
    _second_task(board.store)
    monkeypatch.setenv("GYMHUB_WEEKLY_TASKS", "1")
    week = 7 * 24 * 3600
    at = datetime(2026, 12, 9, tzinfo=timezone.utc).timestamp()
    picks = [competitions.pick_tasks(board.store, at + n * week, 1)[0]["slug"] for n in range(4)]
    assert sorted(set(picks)) == ["fix_rate_limiter", "log_report"] and picks[0] != picks[1] and picks[0] == picks[2]
    first = competitions.ensure_week(board.store, at)
    assert competitions.ensure_week(board.store, at)["created_at"] == first["created_at"]  # made once
    contracts.Competition.from_dict(first)  # a valid M0 Competition


def test_a_weekly_attempt_ranks_by_reward_then_time_and_filters_by_view(board, tmp_path):
    _gym, owner, ann, eve = _setup(board, tmp_path)
    store = board.store
    page = ann.get("/api/env/competitions/current", headers=H).json()
    competition = page["competition"]
    assert page["open"] and competition["competition_id"] == competitions.week_id()
    assert [t["slug"] for t in competition["tasks"]] == ["fix_rate_limiter"]
    assert page["standings"]["rows"] == []

    cid = competition["competition_id"]
    # The task page advertises practice independently of weekly challenge participation.
    task_page = ann.get("/api/env/tasks/systems/fix_rate_limiter", headers=H).json()
    assert "practice" in task_page["task"]["modes"] and task_page["week"]["competition_id"] == cid
    # Practice and the weekly attempt are separate sessions on the same task.
    practice = ann.post("/api/env/sessions", json={"gym": "systems", "slug": "fix_rate_limiter"}, headers=H).json()["session"]
    started = ann.post(f"/api/env/competitions/{cid}/sessions", json={"gym": "systems", "slug": "fix_rate_limiter"}, headers=H)
    assert started.status_code == 200, started.text
    attempt = started.json()["session"]
    assert attempt["session_id"] != practice["session_id"] and attempt["competition_id"] == cid
    assert attempt["deadline"] <= competition["ends_at"]
    assert store.get("sessions", attempt["session_id"])["mode"] == "competition"
    assert ann.post(f"/api/env/competitions/{cid}/sessions", json={"gym": "systems", "slug": "nope"}, headers=H).status_code == 404

    host = _host(board, owner)
    _submit(ann, attempt["session_id"], _workspace({"a.py": b"half"}))
    _verify(host, 0.5)
    eve_attempt = eve.post(f"/api/env/competitions/{cid}/sessions", json={"gym": "systems", "slug": "fix_rate_limiter"}, headers=H).json()["session"]
    _submit(eve, eve_attempt["session_id"], _workspace({"a.py": b"full"}))
    _verify(host, 1)
    # A practice result never enters the weekly standings.
    _submit(ann, practice["session_id"], _workspace({"a.py": b"practice"}))
    _verify(host, 1)

    rows = ann.get(f"/api/env/competitions/{cid}/standings", headers=H).json()["rows"]
    assert [(r["rank"], r["name"], r["reward"], r["solved"], r["mine"]) for r in rows] == [
        (1, "Eve", 1.0, 1, False), (2, "Ann", 0.5, 0, True)]
    assert rows[0]["view"] == "human" and rows[0]["tasks"][0]["reward"] == 1.0
    text = ann.get(f"/api/env/competitions/{cid}", headers=H).text
    assert "owner_uid" not in text and "example.com" not in text

    # Ann tries again and gets the full reward, slower than Eve: reward ties, time decides.
    again = ann.post(f"/api/env/competitions/{cid}/sessions", json={"gym": "systems", "slug": "fix_rate_limiter"}, headers=H).json()["session"]
    store.set("sessions", again["session_id"], {"started_at": again["started_at"] - 600}, merge=True)
    _submit(ann, again["session_id"], _workspace({"a.py": b"full too"}))
    _verify(host, 1)
    rows = ann.get(f"/api/env/competitions/{cid}/standings", headers=H).json()["rows"]
    assert [(r["name"], r["reward"]) for r in rows] == [("Eve", 1.0), ("Ann", 1.0)]
    assert rows[1]["elapsed_ms"] >= 600_000

    # Views: an agent entrant (as the rosters work freezes it into a session) shows only under agent.
    session = store.get("sessions", eve_attempt["session_id"])
    result = dict(store.get("results", session["submission_id"]))
    agent = {"entrant_id": "ent_bot", "name": "Eve's bot", "view": "agent",
             "members": [{"kind": "agent", "id": "bot", "name": "bot", "model": "m1", "harness": "h1"}]}
    competitions.record(store, {**result, "submission_id": "sub_bot", "reward": 0.75, "status": "failed"},
                        {**session, "entrant": agent})
    by_view = {view: [r["name"] for r in ann.get(f"/api/env/competitions/{cid}/standings?view={view}", headers=H).json()["rows"]]
               for view in ("all", "human", "agent", "hybrid", "agent-team")}
    assert by_view == {"all": ["Eve", "Ann", "Eve's bot"], "human": ["Eve", "Ann"], "agent": ["Eve's bot"],
                       "hybrid": [], "agent-team": []}
    bot = ann.get(f"/api/env/competitions/{cid}/standings?view=agent", headers=H).json()["rows"][0]
    assert bot["agents_detail"] == [{"name": "bot", "model": "m1", "harness": "h1", "declared": True}] and bot["agent_cost_usd"] is None
    assert ann.get(f"/api/env/competitions/{cid}/standings?view=robots", headers=H).status_code == 400


def test_errors_and_self_reported_results_never_rank(board, tmp_path):
    _gym, owner, ann, _eve = _setup(board, tmp_path)
    store = board.store
    cid = ann.get("/api/env/competitions/current", headers=H).json()["competition"]["competition_id"]
    attempt = ann.post(f"/api/env/competitions/{cid}/sessions", json={"gym": "systems", "slug": "fix_rate_limiter"}, headers=H).json()["session"]
    _submit(ann, attempt["session_id"], _workspace({"a.py": b"x"}))
    host = _host(board, owner)
    job = host.post("/v1/worker/lease", json={"gyms": []}).json()["job"]
    host.post(f"/v1/worker/jobs/{job['id']}/complete",
              json={"final": {"status": "error", "ok": False, "output": "Docker failed"}, "lease_id": job["lease_id"]})
    assert store.get("standings", cid) is None
    session = store.get("sessions", attempt["session_id"])
    self_reported = {"submission_id": "sub_x", "status": "passed", "reward": 1, "tier": "self_reported"}
    assert competitions.record(store, self_reported, session) is False
    assert ann.get(f"/api/env/competitions/{cid}/standings", headers=H).json()["rows"] == []


def test_closed_weeks_attempt_limits_and_admin_picks(board, tmp_path):
    _gym, owner, ann, _eve = _setup(board, tmp_path)
    store = board.store
    _second_task(store)
    cid = competitions.week_id()
    assert ann.put(f"/api/env/competitions/{cid}", json={"tasks": [{"gym": "systems", "slug": "log_report"}]}, headers=H).status_code == 403
    set_ = owner.put(f"/api/env/competitions/{cid}", json={"tasks": [{"gym": "systems", "slug": "fix_rate_limiter"}],
                                                          "title": "Rate limits week", "attempt_limit": 1}, headers=H)
    assert set_.status_code == 200, set_.text
    page = ann.get("/api/env/competitions/current", headers=H).json()
    assert page["competition"]["title"] == "Rate limits week" and page["competition"]["attempt_limit"] == 1
    assert owner.put("/api/env/competitions/nope", json={"tasks": []}, headers=H).status_code == 400

    first = ann.post(f"/api/env/competitions/{cid}/sessions", json={"gym": "systems", "slug": "fix_rate_limiter"}, headers=H).json()["session"]
    _submit(ann, first["session_id"], _workspace({"a.py": b"x"}))
    again = ann.post(f"/api/env/competitions/{cid}/sessions", json={"gym": "systems", "slug": "fix_rate_limiter"}, headers=H)
    assert again.status_code == 429

    past = "week-2020-W01"
    owner.put(f"/api/env/competitions/{past}", json={"tasks": [{"gym": "systems", "slug": "log_report"}]}, headers=H)
    closed = ann.post(f"/api/env/competitions/{past}/sessions", json={"gym": "systems", "slug": "log_report"}, headers=H)
    assert closed.status_code == 409
    ids = [c["competition_id"] for c in ann.get("/api/env/competitions", headers=H).json()["competitions"]]
    assert ids == [cid, past]


def test_the_leaderboard_costs_one_read_per_instance_per_cache_window(board, tmp_path):
    _gym, _owner, ann, _eve = _setup(board, tmp_path)
    store = board.store
    ann.get("/api/env/competitions/current/standings", headers=H)
    reads = []
    real_get = store.get

    def counting_get(collection, doc_id):
        reads.append((collection, doc_id))
        return real_get(collection, doc_id)

    store.get = counting_get
    try:
        for view in ("all", "human", "agent", "hybrid"):
            assert ann.get(f"/api/env/competitions/current/standings?view={view}", headers=H).status_code == 200
    finally:
        store.get = real_get
    assert not [r for r in reads if r[0] in ("competitions", "standings")]


def test_an_agent_token_plays_the_week_for_its_team_and_ranks_under_agents(board, tmp_path):
    from tests.test_envtasks_rosters import _agent_client, _team, _token

    _gym, owner, ann, eve = _setup(board, tmp_path)
    team = _team(ann, "Ann's bots", include_me=False, agents=["claude"])
    agent_id = team["members"][0]["id"]
    agent = _agent_client(board, _token(ann, team["entrant_id"], agent_id)["token"])
    cid = agent.get("/api/env/competitions/current").json()["competition"]["competition_id"]
    task = {"gym": "systems", "slug": "fix_rate_limiter"}
    assert agent.post(f"/api/env/competitions/{cid}/sessions", json={**task, "entrant_id": "solo_x"}).status_code == 403
    assert eve.post(f"/api/env/competitions/{cid}/sessions", json={**task, "entrant_id": team["entrant_id"]}, headers=H).status_code == 404
    started = agent.post(f"/api/env/competitions/{cid}/sessions", json=task)
    assert started.status_code == 200, started.text
    session = started.json()["session"]
    assert session["entrant_id"] == team["entrant_id"] and session["started_by"]["kind"] == "agent"
    reply = agent.post(f"/api/env/sessions/{session['session_id']}/submit", content=_workspace({"a.py": b"bot"}),
                       headers={"Idempotency-Key": "k", "Content-Type": "application/x-tar", "X-Agent-Cost-Usd": "0.25"})
    assert reply.status_code == 200, reply.text
    _verify(_host(board, owner), 1)
    page = agent.get(f"/api/env/competitions/{cid}").json()
    assert [s["session_id"] for s in page["sessions"]] == [session["session_id"]]
    rows = ann.get(f"/api/env/competitions/{cid}/standings?view=agent", headers=H).json()["rows"]
    assert [(r["name"], r["view"], r["agent_cost_usd"], r["mine"]) for r in rows] == [("Ann's bots", "agent", 0.25, True)]
    assert ann.get(f"/api/env/competitions/{cid}/standings?view=human", headers=H).json()["rows"] == []


def test_top_results_are_verified_again_and_the_lower_reward_stands(board, tmp_path):
    """Threat T3: an admin re-runs the hidden tests (fresh random cases) on the top attempts."""
    _gym, owner, ann, eve = _setup(board, tmp_path)
    store = board.store
    cid = ann.get("/api/env/competitions/current", headers=H).json()["competition"]["competition_id"]
    host = _host(board, owner)
    for person, reward in ((ann, 1), (eve, 1)):
        attempt = person.post(f"/api/env/competitions/{cid}/sessions", json={"gym": "systems", "slug": "fix_rate_limiter"}, headers=H).json()["session"]
        _submit(person, attempt["session_id"], _workspace({"a.py": person.get("/api/me").json()["user"]["email"].encode()}))
        _verify(host, reward)
    assert ann.post(f"/api/env/competitions/{cid}/reverify", json={"top": 5}, headers=H).status_code == 403
    queued = owner.post(f"/api/env/competitions/{cid}/reverify", json={"top": 5}, headers=H).json()
    assert queued["queued"] == 2
    assert owner.post(f"/api/env/competitions/{cid}/reverify", json={"top": 5}, headers=H).json()["queued"] == 0  # once

    first = _verify(host, 1)       # holds up
    assert first["reverify"] and first["id"].startswith("rev_")
    second = _verify(host, 0.25)   # fitted one draw of the hidden cases
    rows = ann.get(f"/api/env/competitions/{cid}/standings", headers=H).json()["rows"]
    by_reward = sorted((r["reward"], r["tasks"][0]["checked"], r["tasks"][0]["lowered"]) for r in rows)
    assert by_reward == [(0.25, True, True), (1.0, True, False)]
    # The submission's own result is untouched: the re-check lives on the standings.
    lowered = store.get("results", second["submission_id"])
    assert lowered["reward"] == 1 and lowered["status"] == "passed"
    # A check that could not score changes nothing.
    competitions.apply_reverify(store, cid, first["submission_id"], {"status": "infra_error", "reward": None, "trusted": True})
    rows = ann.get(f"/api/env/competitions/{cid}/standings", headers=H).json()["rows"]
    assert sorted(r["reward"] for r in rows) == [0.25, 1.0]


def test_a_closed_week_gets_its_final_check_once(board, tmp_path, monkeypatch):
    _gym, owner, ann, eve = _setup(board, tmp_path)
    store = board.store
    cid = ann.get("/api/env/competitions/current", headers=H).json()["competition"]["competition_id"]
    host = _host(board, owner)
    for person in (ann, eve):
        attempt = person.post(f"/api/env/competitions/{cid}/sessions", json={"gym": "systems", "slug": "fix_rate_limiter"}, headers=H).json()["session"]
        _submit(person, attempt["session_id"], _workspace({"a.py": person.get("/api/me").json()["user"]["email"].encode()}))
        _verify(host, 1)
    week = store.get("competitions", cid)
    assert competitions.close_week(store, week) == []  # still open
    assert competitions.close_week(store, week, at=week["ends_at"] + 60) == []  # in the grace for late verdicts
    later = week["ends_at"] + competitions.CLOSE_GRACE_SEC + 1
    monkeypatch.setattr(competitions, "now", lambda: later)
    competitions.clear_cache()
    # Next week's first visitor closes last week: both best attempts are queued for a second look, once.
    page = ann.get(f"/api/env/competitions/{cid}", headers=H).json()
    assert page["final"] == {"closed": True, "started": True, "checked": 0, "of": 2, "final": False}
    assert competitions.close_week(store, store.get("competitions", cid)) == []
    _verify(host, 1)
    _verify(host, 1)
    competitions.clear_cache()
    assert ann.get(f"/api/env/competitions/{cid}", headers=H).json()["final"]["final"] is True


def test_a_reverification_keeps_the_tasks_architecture(board, tmp_path):
    _gym, owner, ann, _eve = _setup(board, tmp_path)
    store = board.store
    cid = ann.get("/api/env/competitions/current", headers=H).json()["competition"]["competition_id"]
    host = _host(board, owner)
    attempt = ann.post(f"/api/env/competitions/{cid}/sessions", json={"gym": "systems", "slug": "fix_rate_limiter"}, headers=H).json()["session"]
    _submit(ann, attempt["session_id"], _workspace({"a.py": b"x"}))
    _verify(host, 1)
    version_id = store.get("sessions", attempt["session_id"])["task_version_id"]
    store.set("task_versions", version_id, {"requires": {"cpus": 1, "arch": "amd64"}}, merge=True)
    assert owner.post(f"/api/env/competitions/{cid}/reverify", json={"top": 5}, headers=H).json()["queued"] == 1
    jobs = [doc for _id, doc in store.where("jobs", "reverify", True)]
    assert [job["requires"]["arch"] for job in jobs] == ["amd64"]


def test_weekly_coverage_counts_pinned_versions_beyond_preview(board, tmp_path, monkeypatch):
    _, _, ann, eve = _setup(board, tmp_path)
    store = board.store
    _second_task(store)
    week = competitions.set_week(store, competitions.week_id(), [("systems", "fix_rate_limiter"), ("systems", "log_report")],
                                 attempt_limit=3)
    first, second = [t["task_version_id"] for t in week["tasks"]]
    url = "/api/env/competitions/" + week["competition_id"]
    uid = ann.get("/api/me").json()["user"]["uid"]
    base = {"uid": uid, "competition_id": week["competition_id"], "task_version_id": first, "state": "completed"}

    def save(n, **extra):
        sid = f"ses_{n}"
        store.set("sessions", sid, {**base, "session_id": sid, "created_at": n, "submission_id": f"sub_{n}", **extra})

    save(1, task_version_id=second)
    for i in range(2, 24):
        save(i, entrant_id=f"team_{i // 3}")
    save(24, state="expired", submission_id=None)
    save(25, state="failed", fault="infra", submission_id=None)
    save(26, state="verifying")
    save(27, task_version_id="retired")
    save(28, competition_id="practice")
    save(29, uid="other")
    reads = []
    get = store.get

    def counted(collection, key):
        if collection == "results":
            reads.append(key)
        return get(collection, key)

    monkeypatch.setattr(store, "get", counted)
    monkeypatch.setenv("GYMHUB_AGENT_ATTEMPTS", "5")
    page = ann.get(url, headers=H).json()
    assert len(page["sessions"]) == 20 and len(reads) <= 20
    assert "sub_1" not in reads
    assert page["coverage"] == {first: {"sessions": 25, "submitted": 23}, second: {"sessions": 1, "submitted": 1}}
    assert page["agent_attempt_limit"] == 3
    monkeypatch.setenv("GYMHUB_AGENT_ATTEMPTS", "2")
    empty = eve.get(url, headers=H).json()
    assert empty["agent_attempt_limit"] == 2
    assert empty["coverage"] == {v: {"sessions": 0, "submitted": 0} for v in (first, second)}


def test_weekly_preview_and_counts_use_the_same_session_scope(board, tmp_path, monkeypatch):
    from gymhub.board.auth import User
    from gymhub.envtasks import competition_routes, rosters, service
    from gymhub.envtasks.teams import Principal

    _setup(board, tmp_path)
    store = board.store
    week = competitions.current(store)
    version = week["tasks"][0]["task_version_id"]
    member = {"id": "bot", "kind": "agent"}
    agent = rosters.Agent("tok", "team", member, "ann", "ses_0")
    who = Principal(User("ann", "ann@example.com"), agent)
    for n in range(22):
        sid = f"ses_{n}"
        store.set("sessions", sid, {"session_id": sid, "entrant_id": "team", "uid": "ann", "created_at": n,
                                    "competition_id": week["competition_id"], "task_version_id": version,
                                    "entrant": {"members": [member]}, "sponsors": {"bot": "ann"}, "state": "ready"})
    refreshed = []
    monkeypatch.setattr(service, "refresh", lambda _, doc: refreshed.append(doc["session_id"]) or doc)
    page = competition_routes._page(store, week, who, "all")
    assert refreshed == [s["session_id"] for s in page["sessions"]] == ["ses_0"]
    assert page["coverage"] == {version: {"sessions": 1, "submitted": 0}}
    agent.owner_uid = "other"
    assert competition_routes._page(store, week, who, "all")["coverage"][version]["sessions"] == 0
    assert refreshed == ["ses_0"]


def test_selected_limits_are_shared_and_stale_terms_cannot_start(board, tmp_path, monkeypatch):
    monkeypatch.setenv("GYMHUB_AGENT_ATTEMPTS", "2")
    _gym, _owner, ann, _eve = _setup(board, tmp_path)
    store = board.store
    cid = competitions.week_id()
    week = competitions.set_week(store, cid, [("systems", "fix_rate_limiter")], attempt_limit=3, budget={"usd": 2.5})
    task = ann.get("/api/env/tasks/systems/fix_rate_limiter", headers=H).json()
    page = ann.get("/api/env/competitions/current", headers=H).json()
    assert task["weekly_task"] == {"id": task["task"]["id"], "team": False}
    policy = task["attempt_policy"]
    assert policy == page["attempt_policy"]
    assert policy["attempt_limit"] == 3 and policy["agent_attempt_limit"] == page["agent_attempt_limit"] == 2
    assert policy["budget"]["usd"] == 2.5 and task["practice_budget"]["usd"] == 10
    body = {"gym": "systems", "slug": "fix_rate_limiter", "where": "local"}
    path = f"/api/env/competitions/{cid}/sessions"
    # A different instance edited the week while the task page was open.
    store.set("competitions", cid, {**week, "attempt_limit": 1})
    assert ann.post(path, headers=H, json={**body, "policy_id": policy["id"]}).status_code == 409
    assert ann.post("/api/env/sessions", headers=H, json={**body, "practice_version": "old"}).status_code == 409
    assert not ann.get("/api/env/tasks/systems/fix_rate_limiter", headers=H).json()["sessions"]
    competitions.clear_cache()
    new = ann.get("/api/env/competitions/current", headers=H).json()["attempt_policy"]
    assert new["id"] != policy["id"] and new["agent_attempt_limit"] == 1
    assert ann.post(path, headers=H, json={**body, "policy_id": new["id"]}).is_success
