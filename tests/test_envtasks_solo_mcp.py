"""A single task's MCP link (gymhub/envtasks/solo_mcp.py): any MCP agent, on any model, works a task without
team parts (every Terminal-Bench task) in the attempt's own hosted workspace and submits it."""

import sys

import pytest

from gymhub.envtasks import remote, rosters
from tests.test_board_auth import H, board, client  # noqa: F401  (fixture)
from tests.test_envtasks_remote import MODAL_HOST, TASK, _env, _lease, _modal_host, _pin_image, _started  # noqa: F401
from tests.test_envtasks_sessions import _setup

pytestmark = [pytest.mark.workers_only, pytest.mark.skipif(sys.version_info < (3, 11), reason="tomllib is Python 3.11+")]
TOOL = "https://ws--gymhub-taskhost-staging-tool.modal.run?k=secret"


class Solo:
    def __init__(self, board, tmp_path, monkeypatch, include_me=True, where="remote"):
        _gym, owner, self.ann, self.eve = _setup(board, tmp_path)
        _pin_image(board)
        self.board = board
        self.host = _modal_host(board, owner, {**MODAL_HOST, "tool_url": TOOL})
        quick = self.ann.post("/api/env/entrants/quick", json={"agents": [{"kind": "opencode", "model": "qwen3-coder (vLLM)"}],
                                                                "include_me": include_me}, headers=H)
        assert quick.status_code == 200, quick.text
        self.team = quick.json()["entrant"]
        self.agent_id = next(m["id"] for m in self.team["members"] if m["kind"] == "agent")
        started = self.ann.post("/api/env/sessions", json={**TASK, "entrant_id": self.team["entrant_id"], "where": where}, headers=H)
        assert started.status_code == 200, started.text
        self.sid = started.json()["session"]["session_id"]
        self.calls, self.n = [], 0

        def post(url, body, timeout):
            assert url == TOOL
            self.calls.append(body)
            return {"ok": True, "exit": 0, "output": "wrote" if body["op"] == "write" else "3 passed\n"}

        monkeypatch.setattr(remote, "_post_json", post)

    def agent(self):
        made = self.ann.post(f"/api/env/entrants/{self.team['entrant_id']}/agent-tokens",
                             json={"agent_id": self.agent_id, "session_id": self.sid}, headers=H)
        assert made.status_code == 200, made.text
        it = client(self.board)
        it.headers.update({"Authorization": f"Bearer {made.json()['token']['token']}", "Accept": "application/json, text/event-stream"})
        return it

    def rpc(self, who, method, params=None):
        self.n += 1
        reply = who.post(f"/api/env/mcp/{self.sid}", json={"jsonrpc": "2.0", "id": self.n, "method": method, "params": params or {}})
        assert reply.status_code == 200, reply.text
        return reply.json()

    def tool(self, who, name, **args):
        result = self.rpc(who, "tools/call", {"name": name, "arguments": args})["result"]
        return result["content"][0]["text"], result["isError"]


def test_an_open_harness_works_a_single_task_and_submits_it(board, tmp_path, monkeypatch, _env):
    t = Solo(board, tmp_path, monkeypatch)
    assert t.team["members"][1]["harness"] == "OpenCode" and t.team["members"][1]["model"] == "qwen3-coder (vLLM)"
    agent = t.agent()
    hello = t.rpc(agent, "initialize", {"protocolVersion": "2025-06-18"})["result"]
    assert hello["serverInfo"]["title"] == "GymHub task attempt" and hello["_meta"]["gymhub"]["solo"] is True
    assert "submit" in hello["instructions"] and "no internet" in hello["instructions"]
    tools = {tool["name"]: tool for tool in t.rpc(agent, "tools/list")["result"]["tools"]}
    assert set(tools) == {"task", "run", "read_file", "write_file", "submit", "chat"}
    assert tools["submit"]["annotations"]["destructiveHint"] and tools["task"]["annotations"]["readOnlyHint"]

    text, failed = t.tool(agent, "task")
    assert not failed and "Project folder: /app" in text and "clock starts" in text
    text, failed = t.tool(agent, "run", command="pytest -q")  # the workspace is still starting
    assert not failed and "Call this again" in text and not t.calls
    assert t.tool(agent, "submit") == ("The workspace is still starting: there is nothing to submit yet.", False)

    _started(t.host, _lease(t.host), "sb-main")
    assert t.tool(agent, "run", command="pytest -q", timeout=5) == ("exit 0\n3 passed\n", False)
    assert t.calls[-1] == {"sandbox_id": "sb-main", "op": "run", "args": {"command": "pytest -q", "timeout": 5}, "workdir": "/app"}
    assert t.tool(agent, "write_file", path="ratelimit/limiter.py", content="BURST = 20\n") == ("wrote", False)
    assert t.calls[-1]["sandbox_id"] == "sb-main" and t.calls[-1]["op"] == "write"
    page = t.ann.get(f"/api/env/sessions/{t.sid}", headers=H).json()["session"]
    assert [a["id"] for a in page["agents"]] == [t.agent_id] and page["agents"][0]["heard_at"] > 0

    text, failed = t.tool(agent, "submit")
    assert not failed and "attempt is over" in text
    save = _lease(t.host)
    assert save["action"] == "session_snapshot" and save["sandbox_id"] == "sb-main"
    assert save["submitted_by"] == {"kind": "agent", "id": t.agent_id}
    assert save["agent_cost_usd"] is None
    text, failed = t.tool(agent, "run", command="ls")
    assert failed and "attempt is over" in text


@pytest.mark.parametrize("amount", ["0", "0.013527"])
def test_solo_submit_takes_spend_only_from_the_client_header(board, tmp_path, monkeypatch, _env, amount):
    t = Solo(board, tmp_path, monkeypatch, include_me=False)
    agent = t.agent()
    _started(t.host, _lease(t.host), "sb-main")
    agent.headers["X-Agent-Cost-Usd"] = "invalid"
    assert not t.tool(agent, "task")[1]  # ignored on other calls
    for bad in ("invalid", "-1", "nan", "inf", "1000000"):
        response = agent.post(f"/api/env/mcp/{t.sid}", headers={"X-Agent-Cost-Usd": bad},
                              json={"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "submit"}})
        assert response.status_code == 400
    agent.headers["X-Agent-Cost-Usd"] = amount
    assert not t.tool(agent, "submit", agent_cost_usd=97)[1]
    save = _lease(t.host)
    assert save["agent_cost_usd"] == float(amount)
    assert save["submitted_by"] == {"kind": "agent", "id": t.agent_id}


def test_only_the_attempts_agent_and_never_a_local_attempt(board, tmp_path, monkeypatch, _env):
    t = Solo(board, tmp_path, monkeypatch, include_me=False)
    assert t.team["members"][0]["kind"] == "agent"  # the agent alone; its owner watches
    stranger = client(board)
    stranger.headers.update({"Authorization": "Bearer ga_nope_nope"})
    assert stranger.post(f"/api/env/mcp/{t.sid}", json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"}).status_code == 401
    assert t.eve.post(f"/api/env/mcp/{t.sid}", json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"}, headers=H).status_code == 404

    local = Solo(board, tmp_path / "local", monkeypatch, where="local")
    text, failed = local.tool(local.agent(), "run", command="ls")
    assert failed and "own Docker" in text


def test_quick_takes_any_mcp_harness_by_name(tmp_path):
    from gymhub.store import SqliteStore

    store = SqliteStore(str(tmp_path / "s.db"))
    team = rosters.quick(store, "u1", "Ann", [{"kind": "other", "harness": "OpenHands 1.4", "model": "GLM-4.6 on OpenRouter"}])
    agent = next(m for m in team["members"] if m["kind"] == "agent")
    assert (agent["harness"], agent["model"]) == ("OpenHands 1.4", "GLM-4.6 on OpenRouter")
    assert rosters.quick(store, "u1", "Ann", [{"kind": "other"}])["members"][-1]["harness"] == "Another MCP agent"


def test_pair_chat_is_attempt_scoped_and_cannot_impersonate_partner(board, tmp_path, monkeypatch, _env):
    import json

    t = Solo(board, tmp_path, monkeypatch)
    agent = t.agent()
    path = f"/api/env/sessions/{t.sid}/chat"
    assert t.eve.post(path, headers=H, json={"text": "Hello"}).status_code == 404
    assert agent.post(path, json={"text": "Human?"}).status_code == 403
    assert t.ann.post(path, headers=H, json={"text": " "}).status_code == 409
    sent = t.ann.post(path, headers=H, json={"text": "Explain the boundary", "role": "agent"})
    assert sent.json()["messages"] == [{"seq": 1, "role": "human", "text": "Explain the boundary"}]
    assert "Read and reply" in t.tool(agent, "task")[0]
    assert json.loads(t.tool(agent, "chat")[0]) == sent.json()["messages"]
    answer = json.loads(t.tool(agent, "chat", text="Try the exact cutoff")[0])
    assert answer[-1] == {"seq": 2, "role": "agent", "text": "Try the exact cutoff"}
    assert t.ann.get(f"/api/env/sessions/{t.sid}", headers=H).json()["session"]["pair_messages"] == answer
    assert not t.calls
    board.store.set("sessions", t.sid, {"state": "cancelled"}, merge=True)
    assert t.ann.post(path, headers=H, json={"text": "Edit"}).status_code == 409
    assert t.tool(agent, "chat", text="Reply")[1]


def test_agent_only_has_no_pair_channel(board, tmp_path, monkeypatch, _env):
    t = Solo(board, tmp_path, monkeypatch, include_me=False)
    agent = t.agent()
    assert "chat" not in [x["name"] for x in t.rpc(agent, "tools/list")["result"]["tools"]]
    assert t.tool(agent, "chat", text="Hello")[1]
    assert t.ann.post(f"/api/env/sessions/{t.sid}/chat", headers=H, json={"text": "Hello"}).status_code == 403
