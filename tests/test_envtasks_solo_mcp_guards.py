"""Single-task MCP respects runtime permission, token scope and terminal-state boundaries."""
import time

import pytest

from gymhub.envtasks import rosters
from tests.test_board_auth import H, board, client, sign_in  # noqa: F401
from tests.test_envtasks_remote import TASK, _env, _lease, _started  # noqa: F401
from tests.test_envtasks_solo_mcp import Solo

pytestmark = pytest.mark.workers_only


def request(agent, sid, name, args=None):
    return agent.post(f"/api/env/mcp/{sid}", json={"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                                 "params": {"name": name, "arguments": args or {}}})


def ready(t):
    _started(t.host, _lease(t.host), "sb-guard")


@pytest.mark.parametrize("name,args", [("run", {"command": "true"}), ("read_file", {"path": "a"}),
                                        ("write_file", {"path": "a", "content": "x"}), ("submit", {})])
def test_disabling_execution_blocks_solo_workspace_operations(board, tmp_path, monkeypatch, name, args):
    t = Solo(board, tmp_path, monkeypatch)
    agent = t.agent()
    ready(t)
    owner = client(board)
    sign_in(owner, "owner")
    assert owner.put("/api/admin/settings", json={"members_can_run": False}, headers=H).status_code == 200
    assert t.ann.post(f"/api/env/sessions/{t.sid}/submit", headers=H).status_code == 403
    reply = request(agent, t.sid, name, args)
    assert reply.status_code == 403
    assert not t.calls
    assert not board.store.get("sessions", t.sid).get("submit_requested_at")
    assert request(agent, t.sid, "task").status_code == 200  # public task metadata remains readable


def test_solo_rejects_swarm_link_with_actionable_protocol_error(board, tmp_path, monkeypatch):
    t = Solo(board, tmp_path, monkeypatch)
    made = t.ann.post(f"/api/env/entrants/{t.team['entrant_id']}/agent-tokens",
                      json={"agent_id": "*", "session_id": t.sid}, headers=H)
    assert made.status_code == 200
    agent = client(board)
    agent.headers.update({"Authorization": "Bearer " + made.json()["token"]["token"]})
    reply = t.rpc(agent, "initialize")
    assert reply["error"]["code"] == -32600
    assert "not a swarm link" in reply["error"]["message"]
    assert not t.calls


def test_solo_token_is_attempt_bound_and_revocation_is_immediate(board, tmp_path, monkeypatch):
    t = Solo(board, tmp_path, monkeypatch)
    agent = t.agent()
    assert not t.tool(agent, "task")[1]  # warm the token cache
    assert t.ann.post(f"/api/env/sessions/{t.sid}/cancel", headers=H).status_code == 200
    other = t.ann.post("/api/env/sessions", json={**TASK, "entrant_id": t.team["entrant_id"], "where": "remote"}, headers=H)
    assert other.status_code == 200
    assert other.json()["session"]["session_id"] != t.sid
    assert request(agent, other.json()["session"]["session_id"], "task").status_code == 403
    token_id = agent.headers["Authorization"].removeprefix("Bearer ").split("_", 2)[1]
    assert t.ann.delete(f"/api/env/agent-tokens/{token_id}", headers=H).status_code == 200
    assert request(agent, t.sid, "task").status_code == 401
    assert not t.calls


def test_expired_solo_token_is_refused_even_when_cached(board, tmp_path, monkeypatch):
    t = Solo(board, tmp_path, monkeypatch)
    agent = t.agent()
    assert not t.tool(agent, "task")[1]
    later = time.time() + 30 * 24 * 3600
    monkeypatch.setattr(rosters, "now", lambda: later)
    assert request(agent, t.sid, "task").status_code == 401
    assert not t.calls


@pytest.mark.parametrize("state", ["expired", "cancelled", "failed", "submitted", "verifying", "completed"])
def test_terminal_solo_attempt_never_calls_workspace_or_submits(board, tmp_path, monkeypatch, state):
    t = Solo(board, tmp_path, monkeypatch)
    agent = t.agent()
    ready(t)
    board.store.set("sessions", t.sid, {"state": state}, merge=True)
    for name, args in [("run", {"command": "true"}), ("write_file", {"path": "a", "content": "x"}), ("submit", {})]:
        text, failed = t.tool(agent, name, **args)
        assert failed and "attempt is over" in text.lower()
    assert not t.calls
    assert not board.store.get("sessions", t.sid).get("submit_requested_at")


def test_pending_submit_blocks_more_steps(board, tmp_path, monkeypatch):
    t = Solo(board, tmp_path, monkeypatch)
    agent = t.agent()
    ready(t)
    text, failed = t.tool(agent, "submit")
    assert not failed
    for name in ["run", "submit"]:
        text, failed = t.tool(agent, name, command="true")
        assert failed and "attempt is over" in text.lower()
    assert not t.calls


def test_expired_deadline_blocks_a_ready_workspace(board, tmp_path, monkeypatch):
    t = Solo(board, tmp_path, monkeypatch)
    agent = t.agent()
    ready(t)
    board.store.set("sessions", t.sid, {"deadline": time.time() - 1}, merge=True)
    text, failed = t.tool(agent, "run", command="true")
    assert failed and "attempt is over" in text.lower()
    assert board.store.get("sessions", t.sid)["state"] == "expired"
    assert not t.calls
