"""Environment tasks, M2: rosters of humans and agents, invites, agent tokens and the agent API
(gymhub/envtasks/rosters.py, teams.py, routes.py), behind GYMHUB_ENV_TASKS=1."""

import json
import sys

import pytest

from gymhub.envtasks import rosters
from tests.test_board_auth import H, board, client, sign_in  # noqa: F401  (fixture)
from tests.test_envtasks_sessions import _env_tasks_on, _host, _setup, _submit, _workspace  # noqa: F401  (fixture)

pytestmark = [pytest.mark.workers_only, pytest.mark.skipif(sys.version_info < (3, 11), reason="tomllib is Python 3.11+")]

TASK = {"gym": "systems", "slug": "fix_rate_limiter"}


def _agent_client(board, token):
    agent = client(board)
    agent.headers.update({"Authorization": f"Bearer {token}", "X-Gymhub": "1"})
    return agent


def _team(person, name="Team", include_me=True, agents=()):
    reply = person.post("/api/env/entrants", json={"name": name, "include_me": include_me,
                                                    "agents": [{"name": a, "model": "claude-opus-5-5", "harness": "claude-code 3.1"}
                                                               for a in agents]}, headers=H)
    assert reply.status_code == 200, reply.text
    return reply.json()["entrant"]


def _join(owner, person, entrant_id):
    code = owner.post(f"/api/env/entrants/{entrant_id}/invites", headers=H).json()["invite"]["code"]
    reply = person.post("/api/env/join", json={"code": code}, headers=H)
    assert reply.status_code == 200, reply.text
    return code


def _token(owner, entrant_id, agent_id, **extra):
    reply = owner.post(f"/api/env/entrants/{entrant_id}/agent-tokens", json={"agent_id": agent_id, **extra}, headers=H)
    assert reply.status_code == 200, reply.text
    return reply.json()["token"]


def test_every_user_has_a_solo_entrant_and_teams_derive_their_view(board, tmp_path):
    _gym, _owner, ann, eve = _setup(board, tmp_path)
    listed = ann.get("/api/env/entrants", headers=H).json()["entrants"]
    assert [(e["entrant_id"].startswith("solo_"), e["view"], e["solo"]) for e in listed] == [(True, "human", True)]

    duo = _team(ann, "Ann + bot", agents=["Claude"])
    bots = _team(ann, "Bots", include_me=False, agents=["Claude", "Claude", "Other"])
    assert duo["view"] == "human+agent" and bots["view"] == "agent-team"
    assert [m["id"] for m in bots["members"]] == ["claude", "claude-2", "other"]  # unique agent ids
    humans = _team(ann, "Humans")
    _join(ann, eve, humans["entrant_id"])
    assert ann.get(f"/api/env/entrants/{humans['entrant_id']}", headers=H).json()["entrant"]["view"] == "human-team"
    lone = _team(ann, "Lone bot", include_me=False, agents=["Solo"])
    assert lone["view"] == "agent"
    hybrid = _team(ann, "Hybrid", agents=["A"])
    _join(ann, eve, hybrid["entrant_id"])
    assert ann.get(f"/api/env/entrants/{hybrid['entrant_id']}", headers=H).json()["entrant"]["view"] == "hybrid-team"

    assert ann.post("/api/env/entrants", json={"name": "", "agents": []}, headers=H).status_code == 400
    assert ann.post("/api/env/entrants", json={"name": "Nobody", "include_me": False}, headers=H).status_code == 400
    # Eve sees the teams she joined, not Ann's others; the owner's extras are the owner's only.
    eves = {e["name"]: e for e in eve.get("/api/env/entrants", headers=H).json()["entrants"]}
    assert {"Humans", "Hybrid"} <= set(eves) and len(eves) == 3  # and her solo entrant
    assert "invites" not in eves["Humans"] and eves["Humans"]["tokens"] == []  # only her own agents' tokens
    assert eve.get(f"/api/env/entrants/{duo['entrant_id']}", headers=H).status_code == 404


def test_quick_teams_take_opencode_as_a_declared_harness(board, tmp_path):
    """"Play with your agents" offers OpenCode beside the others. Its model is a declared label only:
    nothing about running it reaches the board, and the same picks reuse the same team."""
    _gym, _owner, ann, _eve = _setup(board, tmp_path)
    picks = {"agents": [{"kind": "opencode", "model": "qwen3-coder"}, {"kind": "sdk"}], "include_me": False}
    team = ann.post("/api/env/entrants/quick", json=picks, headers=H).json()["entrant"]
    assert sorted((m["kind"], m.get("harness", ""), m.get("model", "")) for m in team["members"]) == [
        ("agent", "GymHub reference agent", ""), ("agent", "OpenCode", "qwen3-coder")]
    assert team["view"] == "agent-team" and "OpenCode" in team["name"]
    again = ann.post("/api/env/entrants/quick", json={**picks, "agents": picks["agents"][::-1]}, headers=H).json()["entrant"]
    assert again["entrant_id"] == team["entrant_id"]
    assert ann.post("/api/env/entrants/quick", json={"agents": [{"kind": "open-code"}]}, headers=H).status_code == 400
    assert set(rosters.QUICK_AGENTS) == {"claude", "codex", "cursor", "opencode", "sdk", "other"}

    # Another MCP harness, named by the person: a declared label (cleaned and capped), the generic one if unnamed.
    # Only "other" takes a harness name; a name sent with another kind changes nothing.
    named = ann.post("/api/env/entrants/quick", json={"agents": [{"kind": "other", "harness": "  OpenHands\n0.9 ", "model": "qwen3"}],
                                                       "include_me": False}, headers=H).json()["entrant"]
    assert [(m["kind"], m["name"], m["harness"], m["model"]) for m in named["members"]] == [("agent", "OpenHands 0.9", "OpenHands 0.9", "qwen3")]
    unnamed = ann.post("/api/env/entrants/quick", json={"agents": [{"kind": "other"}], "include_me": False}, headers=H).json()["entrant"]
    assert [m["harness"] for m in unnamed["members"]] == ["Another MCP agent"] and unnamed["entrant_id"] != named["entrant_id"]
    long = ann.post("/api/env/entrants/quick", json={"agents": [{"kind": "other", "harness": "x" * 100}], "include_me": False}, headers=H).json()["entrant"]
    assert len(long["members"][0]["harness"]) <= 40
    ignored = ann.post("/api/env/entrants/quick", json={"agents": [{"kind": "codex", "harness": "Not Codex"}], "include_me": False}, headers=H).json()["entrant"]
    assert [m["harness"] for m in ignored["members"]] == ["Codex"]


def test_invites_are_single_use_owner_only_and_expire(board, tmp_path):
    _gym, owner, ann, eve = _setup(board, tmp_path)
    team = _team(ann, "Pair")
    code = _join(ann, eve, team["entrant_id"])
    assert owner.post("/api/env/join", json={"code": code}, headers=H).status_code == 404  # used
    assert eve.post(f"/api/env/entrants/{team['entrant_id']}/invites", headers=H).status_code == 403
    assert owner.post("/api/env/join", json={"code": "nonsense"}, headers=H).status_code == 400
    invite = ann.post(f"/api/env/entrants/{team['entrant_id']}/invites", headers=H).json()["invite"]
    entrant_id, invite_id, secret = invite["code"].split(".")
    assert owner.post("/api/env/join", json={"code": f"{entrant_id}.{invite_id}.wrong"}, headers=H).status_code == 404
    doc = board.store.get("entrants", entrant_id)
    board.store.set("entrants", entrant_id, {"invites": [{**doc["invites"][0], "expires_at": 1.0}]}, merge=True)
    assert owner.post("/api/env/join", json={"code": invite["code"]}, headers=H).status_code == 404  # expired

    # Eve leaves; Ann (owner) can remove members but not Eve's leaving for her.
    assert eve.delete(f"/api/env/entrants/{entrant_id}/members/human/{_uid(board, 'eve')}", headers=H).json()["entrant"] is None
    assert eve.get(f"/api/env/entrants/{entrant_id}", headers=H).status_code == 404


def _uid(board, who):
    return next(doc_id for doc_id, doc in board.store.where("users", "email", f"{who}@example.com"))


def test_a_team_shares_its_session_and_the_roster_is_frozen_at_start(board, tmp_path):
    _gym, owner, ann, eve = _setup(board, tmp_path)
    team = _team(ann, "Pair", agents=["Helper"])
    _join(ann, eve, team["entrant_id"])
    started = eve.post("/api/env/sessions", json={**TASK, "entrant_id": team["entrant_id"]}, headers=H)
    assert started.status_code == 200, started.text
    session = started.json()["session"]
    assert session["entrant_id"] == team["entrant_id"] and session["started_by"]["kind"] == "human"
    assert session["entrant"] == {"name": "Pair", "view": "hybrid-team", "humans": 2, "agents": 1,
                                  "agents_detail": [{"name": "Helper", "model": "claude-opus-5-5",
                                                     "harness": "claude-code 3.1", "declared": True}]}
    assert "@" not in json.dumps(session) and _uid(board, "ann") not in json.dumps(session["entrant"])

    # Ann (a member) sees it on the task page and may submit it; an outsider may not even see it.
    page = ann.get("/api/env/tasks/systems/fix_rate_limiter", headers=H).json()
    assert page["sessions"][0]["session_id"] == session["session_id"]
    assert owner.get(f"/api/env/sessions/{session['session_id']}", headers=H).status_code == 200  # admin
    outsider = client(board)
    sign_in(outsider, "zed")
    assert outsider.get(f"/api/env/sessions/{session['session_id']}", headers=H).status_code in (401, 404)

    # A later roster change does not change the attempt.
    ann.post(f"/api/env/entrants/{team['entrant_id']}/agents", json={"name": "Second"}, headers=H)
    stored = board.store.get("sessions", session["session_id"])
    assert [m["id"] for m in stored["entrant"]["members"] if m["kind"] == "agent"] == ["helper"]

    reply = _submit(ann, session["session_id"], _workspace({"a.py": b"x"}))
    assert reply.status_code == 200, reply.text
    sub = board.store.get("submissions", reply.json()["submission_id"])
    assert sub["entrant_id"] == team["entrant_id"] and sub["submitted_by"] == {"kind": "human", "id": _uid(board, "ann")}
    assert sub["agent_cost_usd"] is None

    # Someone not on the team cannot start for it.
    assert outsider.post("/api/env/sessions", json={**TASK, "entrant_id": team["entrant_id"]}, headers=H).status_code in (401, 403, 404)


def test_an_agent_token_runs_a_session_end_to_end_for_its_team_only(board, tmp_path):
    _gym, owner, ann, eve = _setup(board, tmp_path)
    team = _team(ann, "Ann's bot", include_me=False, agents=["Claude"])
    other = _team(eve, "Eve's bot", include_me=False, agents=["Bot"])
    token = _token(ann, team["entrant_id"], "claude")
    assert token["token"].startswith("ga_") and token["expires_at"] > 0
    agent = _agent_client(board, token["token"])

    me = agent.get("/api/env/whoami").json()
    assert me == {"kind": "agent", "agent": {"id": "claude", "name": "Claude", "model": "claude-opus-5-5", "harness": "claude-code 3.1"},
                  "entrant_id": team["entrant_id"], "team": "Ann's bot"}
    assert [t["slug"] for t in agent.get("/api/env/tasks").json()["tasks"]] == ["fix_rate_limiter"]
    assert "passed" not in agent.get("/api/env/tasks?progress=1").json()["tasks"][0]
    # It plays only for its team, and cannot touch rosters, tokens or the rest of the board.
    assert agent.post("/api/env/sessions", json={**TASK, "entrant_id": other["entrant_id"]}).status_code == 403
    assert agent.get("/api/env/entrants").status_code == 403
    assert agent.post(f"/api/env/entrants/{team['entrant_id']}/agent-tokens", json={"agent_id": "claude"}).status_code == 403
    assert agent.get("/api/me").status_code == 401
    assert agent.get("/api/my/tokens").status_code == 401
    assert agent.post("/api/my/tokens", json={"name": "x"}).status_code == 401

    session = agent.post("/api/env/sessions", json=TASK).json()["session"]
    assert session["entrant_id"] == team["entrant_id"] and session["started_by"] == {"kind": "agent", "id": "claude"}
    assert session["entrant"]["view"] == "agent"
    stored = board.store.get("sessions", session["session_id"])
    assert stored["uid"] == _uid(board, "ann")  # the owner is accountable: quotas and verify jobs
    assert agent.get("/api/env/tasks/systems/fix_rate_limiter").json()["sessions"][0]["session_id"] == session["session_id"]
    assert ann.get(f"/api/env/sessions/{session['session_id']}", headers=H).status_code == 200  # the owner watches
    assert eve.get(f"/api/env/sessions/{session['session_id']}", headers=H).status_code == 404
    # Another team's agent cannot read or submit it.
    eves_agent = _agent_client(board, _token(eve, other["entrant_id"], "bot")["token"])
    assert eves_agent.get(f"/api/env/sessions/{session['session_id']}").status_code == 404

    bad_cost = agent.post(f"/api/env/sessions/{session['session_id']}/submit", content=_workspace({"a": b"x"}),
                          headers={"Idempotency-Key": "k", "Content-Type": "application/x-tar", "X-Agent-Cost-Usd": "lots"})
    assert bad_cost.status_code == 400
    reply = agent.post(f"/api/env/sessions/{session['session_id']}/submit", content=_workspace({"ratelimit/limiter.py": b"# fixed\n"}),
                       headers={"Idempotency-Key": "k", "Content-Type": "application/x-tar", "X-Agent-Cost-Usd": "0.42"})
    assert reply.status_code == 200, reply.text
    sub = board.store.get("submissions", reply.json()["submission_id"])
    assert sub["submitted_by"] == {"kind": "agent", "id": "claude"} and sub["agent_cost_usd"] == 0.42

    host = _host(board, owner)
    job = host.post("/v1/worker/lease", json={"gyms": []}).json()["job"]
    final = {"status": "done", "ok": True, "output": "passed", "result": {"status": "passed", "reward": 1, "components": {"reward": 1}}}
    host.post(f"/v1/worker/jobs/{job['id']}/complete", json={"final": final, "lease_id": job["lease_id"]})
    view = agent.get(f"/api/env/sessions/{session['session_id']}").json()["session"]
    assert view["state"] == "completed" and view["result"]["status"] == "passed" and view["result"]["tier"] == "trusted_worker"


def test_agent_tokens_stop_on_revoke_removal_archive_and_expiry(board, tmp_path):
    _gym, _owner, ann, eve = _setup(board, tmp_path)
    team = _team(ann, "Bots", include_me=False, agents=["A", "B"])
    path = f"/api/env/entrants/{team['entrant_id']}"
    assert ann.post(f"{path}/agent-tokens", json={"agent_id": "a", "hours": 24 * 30}, headers=H).status_code == 400
    assert ann.post(f"{path}/agent-tokens", json={"agent_id": "nobody"}, headers=H).status_code == 404
    assert eve.post(f"{path}/agent-tokens", json={"agent_id": "a"}, headers=H).status_code == 404

    revoked, removed, expiring, archived = (_token(ann, team["entrant_id"], agent) for agent in ("a", "b", "a", "a"))
    listed = ann.get(path, headers=H).json()["entrant"]["tokens"]
    assert len(listed) == 4 and all("hash" not in t and "token" not in t for t in listed)

    assert _agent_client(board, revoked["token"]).get("/api/env/whoami").status_code == 200
    assert eve.delete(f"/api/env/agent-tokens/{revoked['id']}", headers=H).status_code == 404
    assert ann.delete(f"/api/env/agent-tokens/{revoked['id']}", headers=H).status_code == 200
    assert _agent_client(board, revoked["token"]).get("/api/env/whoami").status_code == 401

    assert _agent_client(board, removed["token"]).get("/api/env/whoami").status_code == 200
    ann.delete(f"{path}/members/agent/b", headers=H)
    assert _agent_client(board, removed["token"]).get("/api/env/whoami").status_code == 401

    board.store.set("agent_tokens", expiring["id"], {"expires_at": 1.0}, merge=True)
    rosters._cache.clear()
    assert _agent_client(board, expiring["token"]).get("/api/env/whoami").status_code == 401

    assert _agent_client(board, archived["token"]).get("/api/env/whoami").status_code == 200
    assert ann.delete(path, headers=H).status_code == 200
    assert _agent_client(board, archived["token"]).get("/api/env/whoami").status_code == 401
    assert _agent_client(board, "ga_nothing_here").get("/api/env/whoami").status_code == 401
    assert _agent_client(board, "ga_bad").get("/api/env/whoami").status_code == 401


def test_quotas_count_against_the_accountable_person(board, tmp_path):
    from gymhub.envtasks import service

    _gym, _owner, ann, _eve = _setup(board, tmp_path)
    team = _team(ann, "Bots", include_me=False, agents=["A"])
    agent = _agent_client(board, _token(ann, team["entrant_id"], "a")["token"])
    first = agent.post("/api/env/sessions", json=TASK).json()["session"]
    assert agent.post("/api/env/sessions", json=TASK).json()["session"]["session_id"] == first["session_id"]
    mine = ann.post("/api/env/sessions", json=TASK, headers=H).json()["session"]
    assert mine["session_id"] != first["session_id"]  # a different entrant: a different workspace
    store = board.store
    pointer = store.get("env_tasks", "systems__fix_rate_limiter")
    version = store.get("task_versions", pointer["version"])
    store.set("task_versions", "other2", {**version, "id": "other2", "task_id": "t2"})
    store.set("env_tasks", "systems__t2", {**pointer, "slug": "t2", "version": "other2"})
    assert agent.post("/api/env/sessions", json={"gym": "systems", "slug": "t2"}).status_code == 429
    assert service.MAX_ACTIVE_SESSIONS == 2


def test_limits_on_teams_members_and_invites(board, tmp_path, monkeypatch):
    _gym, _owner, ann, _eve = _setup(board, tmp_path)
    monkeypatch.setattr(rosters, "MAX_ENTRANTS_PER_OWNER", 2)
    _team(ann, "One")
    team = _team(ann, "Two")
    assert ann.post("/api/env/entrants", json={"name": "Three"}, headers=H).status_code == 429
    monkeypatch.setattr(rosters, "MAX_MEMBERS", 3)
    ann.post(f"/api/env/entrants/{team['entrant_id']}/agents", json={"name": "a"}, headers=H)
    ann.post(f"/api/env/entrants/{team['entrant_id']}/invites", headers=H)
    assert ann.post(f"/api/env/entrants/{team['entrant_id']}/invites", headers=H).status_code == 400  # full with the invite
    assert ann.post(f"/api/env/entrants/{team['entrant_id']}/agents", json={"name": ""}, headers=H).status_code == 400


def test_public_roster_never_carries_identities():
    snap = {"entrant_id": "ent_1", "name": "Pair", "members": [
        {"kind": "human", "id": "uid-ann", "name": "Ann Example"},
        {"kind": "agent", "id": "claude", "name": "Claude", "model": "m", "harness": "h", "declared": True}]}
    out = rosters.public_roster(snap)
    assert out == {"name": "Pair", "view": "human+agent", "humans": 1, "agents": 1,
                   "agents_detail": [{"name": "Claude", "model": "m", "harness": "h", "declared": True}]}
    assert "uid-ann" not in json.dumps(out) and "Ann Example" not in json.dumps(out)
