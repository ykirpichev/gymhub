"""Session access follows the frozen accountable identity, including listing and MCP."""

import copy

import pytest

from gymhub.envtasks import rosters, service, teamboard, teamwork
from gymhub.envtasks.session_identity import agent_seats
from tests.test_board_auth import H, board, client, sign_in  # noqa: F401
from tests.test_envtasks_rosters import _agent_client, _token
from tests.test_envtasks_teamboard import Team
from tests.test_envtasks_teamwork import _env_tasks_on  # noqa: F401


@pytest.mark.parametrize("case", ["sponsor", "missing_sponsors", "missing_entry", "conflicting_member",
                                  "duplicate", "other_kind", "foreign_entrant", "foreign_scope", "new_agent"])
def test_unbound_tokens_have_no_read_or_write_authority(case):
    session = {"session_id": "ses_one", "entrant_id": "ent_one", "uid": "ann",
               "entrant": {"members": [{"kind": "agent", "id": "bot"}]}, "sponsors": {"bot": "ann"}}
    agent = rosters.Agent("tok", "ent_one", {"kind": "agent", "id": "bot"}, "ann")
    assert service.may_read(session, uid="ann", agent=agent)
    assert service.may_write(session, uid="ann", agent=agent)
    if case == "sponsor":
        agent.owner_uid = "eve"
    elif case == "missing_sponsors":
        session.pop("sponsors")
    elif case == "missing_entry":
        session["sponsors"] = {}
    elif case == "conflicting_member":
        session["entrant"]["members"][0]["sponsor_uid"] = "eve"
    elif case == "duplicate":
        session["entrant"]["members"].append({"kind": "human", "id": "bot"})
    elif case == "other_kind":
        session["entrant"]["members"][0]["kind"] = "human"
    elif case == "foreign_entrant":
        agent.entrant_id = "ent_other"
    elif case == "foreign_scope":
        agent.session_id = "ses_on"  # a prefix is not the same attempt
    elif case == "new_agent":
        agent.member["id"] = "later"
    assert not service.may_read(session, uid="ann", agent=agent)
    assert not service.may_write(session, uid="ann", agent=agent)  # no owner's fallback for a token


def test_swarm_seats_require_current_and_frozen_sponsorship_and_exact_scope():
    session = {"session_id": "ses_one", "entrant_id": "ent_one",
               "entrant": {"members": [{"kind": "agent", "id": name} for name in ("a", "b", "c")]},
               "sponsors": {"a": "ann", "b": "ann", "c": "eve"}}
    agent = rosters.Agent("tok", "ent_one", {"kind": "agent", "id": "*", "seats": ["a", "c", "new"]},
                          "ann", "ses_one", True)
    assert list(agent_seats(session, agent)) == ["a"]
    assert service.may_read(session, agent=agent)
    assert not service.may_write(session, agent=agent)  # resolve one seat before a write
    agent.session_id = ""
    assert not service.may_read(session, agent=agent)
    agent.session_id = "ses_one"
    agent.member["seats"] = ["c", "new"]
    assert not service.may_read(session, agent=agent)


def _rpc(agent, sid, method="initialize", arguments=None):
    return agent.post(f"/api/env/mcp/{sid}", json={"jsonrpc": "2.0", "id": 1, "method": method,
                       "params": {"name": "inbox", "arguments": arguments or {}}})


def test_reassigned_agent_is_rejected_before_reads_refresh_or_workspace_actions(board, tmp_path, monkeypatch):
    t = Team(board, tmp_path)
    original = board.store.get("sessions", t.sid)
    tid = original["entrant_id"]
    assert t.ann.delete(f"/api/env/entrants/{tid}/members/agent/claude", headers=H).status_code == 200
    assert t.claude.get(t.url).status_code == 401
    assert t.eve.post(f"/api/env/entrants/{tid}/agents", json={"name": "claude"}, headers=H).status_code == 200
    replaced = _agent_client(board, _token(t.eve, tid, "claude")["token"])
    assert replaced.get("/api/env/whoami").status_code == 200
    board.store.set("sessions", t.sid, {**original, "deadline": 1, "where": "remote"})
    with monkeypatch.context() as m:
        m.setattr(service, "refresh", lambda *a, **k: pytest.fail("unauthorized refresh"))
        m.setattr(teamwork, "start_workspace", lambda *a, **k: pytest.fail("unauthorized workspace"))
        m.setattr(teamboard, "inbox", lambda *a, **k: pytest.fail("unauthorized inbox"))
        for suffix in ("", "/team", "/team/board", "/team/main", "/team/summary", "/team/inbox"):
            assert replaced.get(f"/api/env/sessions/{t.sid}{suffix}").status_code == 404
        for suffix in ("/team/workspace", "/team/workspace/save", "/team/workspace/sync", "/team/workspace/stop", "/cancel"):
            assert replaced.post(f"/api/env/sessions/{t.sid}{suffix}").status_code == 404
        assert _rpc(replaced, t.sid).status_code == 404
        page = replaced.get("/api/env/tasks/systems/pair")
        assert page.status_code == 200 and page.json()["sessions"] == []
    assert board.store.get("sessions", t.sid)["state"] == original["state"]
    board.store.set("sessions", t.sid, original)
    assert t.codex.get(t.url).status_code == 200
    assert t.eve.delete(f"/api/env/entrants/{tid}/members/agent/claude", headers=H).status_code == 200
    assert t.ann.post(f"/api/env/entrants/{tid}/agents", json={"name": "claude"}, headers=H).status_code == 200
    again = _agent_client(board, _token(t.ann, tid, "claude")["token"])
    assert again.get(t.url).json()["me"]["member"] == "claude"
    assert _rpc(again, t.sid).status_code == 200


def test_later_agents_and_ambiguous_humans_cannot_enter_frozen_team_seats(board, tmp_path, monkeypatch):
    t = Team(board, tmp_path)
    original = board.store.get("sessions", t.sid)
    tid = original["entrant_id"]
    assert t.ann.post(f"/api/env/entrants/{tid}/agents", json={"name": "later"}, headers=H).status_code == 200
    later = _agent_client(board, _token(t.ann, tid, "later")["token"])
    assert later.get(t.url).status_code == 404
    assert later.get("/api/env/tasks/systems/pair").json()["sessions"] == []
    ambiguous = copy.deepcopy(original)
    ambiguous["entrant"]["members"].append({"kind": "agent", "id": t.eve_id})
    board.store.set("sessions", t.sid, ambiguous)
    with monkeypatch.context() as m:
        m.setattr(service, "refresh", lambda *a, **k: pytest.fail("ambiguous seat refreshed"))
        assert t.eve.get(t.url, headers=H).status_code == 403
        assert t.eve.get("/api/env/team/needs", headers=H).status_code == 200
    assert t.ann.get(t.url, headers=H).status_code == 200


def test_swarm_handshake_and_calls_exclude_removed_or_reassigned_seats(board, tmp_path):
    t = Team(board, tmp_path)
    tid = board.store.get("sessions", t.sid)["entrant_id"]
    assert t.ann.delete(f"/api/env/entrants/{tid}/members/agent/claude", headers=H).status_code == 200
    swarm = _agent_client(board, _token(t.ann, tid, "*", session_id=t.sid)["token"])
    hello = _rpc(swarm, t.sid).json()["result"]
    assert hello["_meta"]["gymhub"]["seats"] == ["codex"]
    removed = _rpc(swarm, t.sid, "tools/call", {"as": "claude"}).json()["result"]
    assert removed["isError"]
    assert t.eve.post(f"/api/env/entrants/{tid}/agents", json={"name": "claude"}, headers=H).status_code == 200
    eve_swarm = _agent_client(board, _token(t.eve, tid, "*", session_id=t.sid)["token"])
    hello = _rpc(eve_swarm, t.sid).json()["result"]
    assert hello["_meta"]["gymhub"]["seats"] == ["eve-bot"]
    assert _rpc(eve_swarm, t.sid, "tools/call", {"as": "claude"}).json()["result"]["isError"]
    stored = board.store.get("sessions", t.sid)
    board.store.set("sessions", t.sid, {**stored, "sponsors": {}})
    assert _rpc(eve_swarm, t.sid).status_code == 404
    assert t.codex.get(t.url).status_code == 404
    assert t.ann.get(t.url, headers=H).status_code == 200
