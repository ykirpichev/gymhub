"""Team metrics and the skill profile (RFC 002 step 4, gymhub/envtasks/profiles.py, profile_routes.py)."""

import sys

import pytest

from gymhub.envtasks import profiles
from tests.test_board_auth import H, board, client, sign_in  # noqa: F401  (fixture)
from tests.test_envtasks_teamwork import _check, _env_tasks_on, _merge, _setup  # noqa: F401  (fixture)

pytestmark = [pytest.mark.workers_only, pytest.mark.skipif(sys.version_info < (3, 11), reason="tomllib is Python 3.11+")]


def _final(host, reward=1.0):
    job = host.post("/v1/worker/lease", json={"gyms": []}).json()["job"]
    assert job and job["submission_id"] and not job.get("merge_id")
    final = {"status": "done", "ok": True, "output": "",
             "result": {"status": "passed" if reward == 1 else "failed", "reward": reward, "components": {"reward": reward}}}
    assert host.post(f"/v1/worker/jobs/{job['id']}/complete", json={"final": final, "lease_id": job["lease_id"]}).status_code == 200


def _team_attempt(board, tmp_path):
    """Eve works, Ann leads and reviews: one good merge approved, one good merge rejected (a false
    alarm), one that changes nothing approved (a miss), one conflict; Ann submits main."""
    sid, ann, eve, outsider, host, base, ann_id, eve_id = _setup(board, tmp_path, reviewer=True)
    review = lambda mid, ok: ann.post(f"/api/env/sessions/{sid}/team/merges/{mid}/review", json={"approve": ok}, headers=H)  # noqa: E731
    good = _merge(eve, sid, {**base, "ratelimit/limiter.py": b"# fix\n", "README.md": b"x"}, "e1", part="limiter").json()["merge"]
    _check(host, {"part_limiter": 1, "part_smoke": 0, "system": 0})
    assert review(good["merge_id"], True).json()["merge"]["state"] == "merged"
    main = {**base, "ratelimit/limiter.py": b"# fix\n", "README.md": b"x"}
    smoke = _merge(eve, sid, {**main, "test_smoke.py": b"# smoke\n"}, "e2", part="smoke", from_rev=1).json()["merge"]
    _check(host, {"part_limiter": 1, "part_smoke": 1, "system": 1})
    assert review(smoke["merge_id"], False).json()["merge"]["state"] == "rejected"  # it raised the score: a false alarm
    noop = _merge(eve, sid, {**main, "notes.txt": b"n"}, "e3", from_rev=1).json()["merge"]
    _check(host, {"part_limiter": 1, "part_smoke": 0, "system": 0})
    assert review(noop["merge_id"], True).json()["merge"]["state"] == "merged"  # raised nothing: a miss
    clash = _merge(eve, sid, {**base, "ratelimit/limiter.py": b"# other\n"}, "e4", from_rev=0).json()["merge"]
    assert clash["state"] == "conflict"
    assert ann.post(f"/api/env/sessions/{sid}/team/submit", headers={**H, "Idempotency-Key": "s"}).status_code == 200
    _final(host, 0.4)
    return sid, ann, eve, outsider, ann_id, eve_id


def test_a_team_attempt_gets_team_metrics_and_folds_into_each_members_profile(board, tmp_path):
    sid, ann, eve, outsider, ann_id, eve_id = _team_attempt(board, tmp_path)
    result = board.store.get("results", board.store.get("sessions", sid)["submission_id"])
    tm = result["team_metrics"]
    assert (tm["merges"], tm["merged"], tm["conflicts"]) == (4, 2, 1)
    assert (tm["catches"], tm["misses"], tm["false_alarms"], tm["reviewed"]) == (0, 1, 1, 3)
    assert tm["parallelism"] == 0.5  # one of two members got a change in
    assert tm["crossings"] == 1  # README.md is outside the limiter part's paths
    assert tm["members"][eve_id]["parts_fixed"] == 1 and tm["members"][eve_id]["merged"] == 2
    lead = board.store.get("profiles", ann_id)["roles"]
    assert set(lead) == {"lead", "reviewer"} and lead["reviewer"]["samples"]["misses"] == [1]
    worker = board.store.get("profiles", eve_id)["roles"]["worker"]
    assert worker["attempts"] == 1 and worker["samples"]["acceptance"] == [0.5]
    # The same result again changes nothing.
    session = board.store.get("sessions", sid)
    assert profiles.record(board.store, result, session) == 2
    assert board.store.get("profiles", eve_id)["roles"]["worker"]["attempts"] == 1


def test_profiles_show_ranges_after_three_attempts_and_are_private_until_shared(board, tmp_path):
    sid, ann, eve, outsider, ann_id, eve_id = _team_attempt(board, tmp_path)
    mine = eve.get("/api/env/profile", headers=H).json()["profile"]
    assert mine["roles"]["worker"] == {"attempts": 1, "ranges": {}}  # fewer than 3: nothing shown
    doc = board.store.get("profiles", eve_id)
    for n in (2, 3):
        doc["roles"]["worker"]["attempts"] = n
        doc["roles"]["worker"]["samples"]["parts_fixed"].append(n - 1)
    board.store.set("profiles", eve_id, doc)
    ranges = eve.get("/api/env/profile", headers=H).json()["profile"]["roles"]["worker"]["ranges"]
    assert ranges["parts_fixed"] == {"low": 1, "median": 1, "high": 2, "n": 3}
    assert mine["public_id"] == ""
    shared = eve.post("/api/env/profile", json={"public": True}, headers=H).json()["profile"]
    assert shared["public"] and shared["public_id"].startswith("pf_")
    assert outsider.get(f"/api/env/profiles/{shared['public_id']}", headers=H).json()["profile"]["roles"]["worker"]["attempts"] == 3
    eve.post("/api/env/profile", json={"public": False}, headers=H)
    assert outsider.get(f"/api/env/profiles/{shared['public_id']}", headers=H).status_code == 404
    assert outsider.get("/api/env/profiles/pf_nope", headers=H).status_code == 404


def test_agents_get_a_profile_their_team_owner_controls(board, tmp_path):
    from tests.test_envtasks_rosters import _agent_client, _team, _token

    sid, ann, eve, outsider, ann_id, _e = _team_attempt(board, tmp_path)
    team = _team(ann, "Bots", include_me=False, agents=["claude"])
    agent = _agent_client(board, _token(ann, team["entrant_id"], team["members"][0]["id"])["token"])
    assert agent.get("/api/env/profile").status_code == 403  # profiles are people's to see and share
    assert ann.get("/api/env/profile", headers=H).json()["agents"] == []  # nothing verified yet
    # A verified attempt by the bot team folds into the agent's profile, owned by the team's owner.
    result = {"submission_id": "sub_bot", "session_id": "ses_bot", "status": "passed", "reward": 1.0, "components": {},
              "tier": "trusted_worker", "verify_ms": 1, "hardware": "", "worker_id": "w", "verifier_version": "",
              "provenance": {}, "elapsed_ms": 600000, "usage": {"cost_usd": 0.3}}
    session = {"session_id": "ses_bot", "uid": ann_id, "entrant": {"owner_uid": ann_id, "members": team["members"]}}
    assert profiles.record(board.store, result, session) == 1
    agents = ann.get("/api/env/profile", headers=H).json()["agents"]
    assert [(a["name"], a["roles"]["solo"]["attempts"]) for a in agents] == [("claude", 1)]
    key = agents[0]["key"]
    assert key == profiles.agent_key(ann_id, team["members"][0])
    assert eve.post(f"/api/env/profile/agents/{key}", json={"public": True}, headers=H).status_code == 404
    assert ann.post(f"/api/env/profile/agents/{key}", json={"public": True}, headers=H).json()["profile"]["public"]


def test_your_data_export_and_account_deletion_cover_profiles(board, tmp_path):
    from gymhub import accounts

    sid, ann, eve, outsider, ann_id, eve_id = _team_attempt(board, tmp_path)
    board.store.set("profiles", "agent__x", {"key": "agent__x", "kind": "agent", "owner_uid": eve_id, "roles": {}})
    assert set(accounts.export(board.store, eve_id)["profiles"]) == {eve_id, "agent__x"}
    accounts.delete(board.store, eve_id)
    assert board.store.get("profiles", eve_id) is None and board.store.get("profiles", "agent__x") is None
    assert board.store.get("profiles", ann_id) is not None
