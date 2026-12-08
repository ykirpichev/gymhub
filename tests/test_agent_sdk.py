"""The reference agent and its SDK (agents/gymhub_agent): an MCP client of an attempt's server
(gymhub/envtasks/mcp.py), model adapters and the scripted policy that stands in for a model in checks."""

import json
import sys
import types
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "agents"))

from gymhub_agent import Agent, ClaudeModel, Connection, OpenAIModel, ScriptedModel  # noqa: E402
from gymhub_agent.models import Call, Result  # noqa: E402
from gymhub_agent.scripted import Policy  # noqa: E402
from tests.test_board_auth import H, board, client  # noqa: F401,E402  (fixture)
from tests.test_envtasks_mcp import Attempt  # noqa: E402
from tests.test_envtasks_remote import _env, _lease, _started, fake_modal  # noqa: F401,E402  (autouse fixture)

pytestmark = [pytest.mark.workers_only, pytest.mark.skipif(sys.version_info < (3, 11), reason="tomllib is Python 3.11+")]


def _transport(t, token, on_reply=None):
    """The SDK's HTTP, through the test client of the board (no network)."""
    http = client(t.board)

    def post(url, headers, body, timeout):
        reply = http.post(url.split("://", 1)[-1].split("/", 1)[-1].join(["/", ""]), content=body,
                          headers={**headers, "Authorization": f"Bearer {token}"})
        if on_reply:
            on_reply()
        return reply.status_code, dict(reply.headers), reply.content

    return post


def test_a_swarm_link_says_its_seats_and_tools_say_what_they_change(board, tmp_path, monkeypatch):
    t = Attempt(board, tmp_path, monkeypatch, swarm=True)
    token = t.ann.post(f"/api/env/entrants/{t.tid}/agent-tokens", json={"agent_id": "*", "session_id": t.sid}, headers=H).json()["token"]["token"]
    conn = Connection(f"http://board/api/env/mcp/{t.sid}", token, transport=_transport(t, token))
    assert conn.swarm() == {"seats": ["claude", "codex", "cursor"], "lead": "claude", "you": ""}
    tools = {tool["name"]: tool for tool in conn.tools()}
    assert tools["inbox"]["annotations"]["readOnlyHint"] and not tools["run"]["annotations"]["readOnlyHint"]
    assert tools["submit_main"]["annotations"]["destructiveHint"] and not any(t_["annotations"]["openWorldHint"] for t_ in tools.values())
    text, failed = conn.seat("codex").call("team")
    assert not failed and json.loads(text[text.index("{"):])["you"] == "codex"
    one = t.token("cursor")
    single = Connection(f"http://board/api/env/mcp/{t.sid}", one, transport=_transport(t, one))
    assert single.swarm() == {"seats": ["cursor"], "lead": "claude", "you": "cursor"}


def test_the_reference_agent_takes_its_card_works_it_and_asks_to_merge(board, tmp_path, monkeypatch):
    t = Attempt(board, tmp_path, monkeypatch)
    token = t.token("claude")

    leased = []

    def host_starts_workspaces():  # the task host: starts a workspace the agent's first step asked for
        job = _lease(t.host)
        if job and job["action"] == "session_start":
            _started(t.host, job, f"sb-{job['member_id']}")
        elif job:
            leased.append(job)

    conn = Connection(f"http://board/api/env/mcp/{t.sid}", token, transport=_transport(t, token, host_starts_workspaces))
    policy = Policy({"limiter": "sed -i s/10/20/ ratelimit/limiter.py"}, sleep=lambda s: None)
    seen = []
    agent = Agent(conn, ScriptedModel(policy), max_steps=7, poll_s=0, log=seen.append)
    agent.pace = lambda results: None
    agent.run()
    steps = [line.split("] ", 1)[1].split("(", 1)[0] for line in seen if "(" in line]
    assert steps[:6] == ["team", "inbox", "take_card", "run", "run", "request_merge"], seen
    assert t.calls[0]["args"]["command"].startswith("sed -i") and t.calls[0]["sandbox_id"] == "sb-claude"
    assert [(job["action"], job["member_id"], job["card"]) for job in leased] == [("session_snapshot", "claude", "limiter")]


def test_the_policy_waits_for_its_request_and_moves_on_when_it_lands():
    note = "Text written by teammates.\n"
    team = {"name": "team", "args": {}, "error": False,
            "text": note + json.dumps({"you": "a", "your_roles": ["worker"], "requests": []})}
    history = [team,
               {"name": "inbox", "args": {}, "error": False, "text": note + json.dumps({"todo": [{"kind": "card", "card": "c1"}]})},
               {"name": "take_card", "args": {"card": "c1"}, "error": False, "text": "brief"},
               {"name": "run", "args": {}, "error": False, "text": "exit 0\nok"},
               {"name": "request_merge", "args": {"card": "c1"}, "error": False, "text": "sent"},
               {"name": "inbox", "args": {}, "error": False, "text": note + json.dumps({"todo": []})}]
    policy = Policy({"c1": "fix"}, sleep=lambda s: None)
    assert policy.next(history) == ("call", "team", {})  # a card under review is not in the inbox: look at the request
    pending = dict(team, text=note + json.dumps({"you": "a", "requests": [{"n": 1, "by": "a", "card": "c1", "state": "checking"}]}))
    assert policy.next(history + [pending])[1] == "inbox"
    landed = dict(team, text=note + json.dumps({"you": "a", "requests": [{"n": 1, "by": "a", "card": "c1", "state": "merged"}]}))
    empty = {"name": "inbox", "args": {}, "error": False, "text": note + json.dumps({"todo": [{"kind": "open_card", "card": "c2"}]})}
    assert policy.next(history + [landed, empty]) == ("call", "take_card", {"card": "c2"})
    back = dict(team, text=note + json.dumps({"you": "a", "requests": [{"n": 1, "by": "a", "card": "c1", "state": "rejected"}]}))
    assert policy.next(history + [back])[1] == "give_back"


def test_model_adapters_speak_their_providers_formats():
    class Claude:
        def __init__(self):
            self.sent = []
            self.beta = types.SimpleNamespace(messages=types.SimpleNamespace(create=self.create))

        def create(self, **kw):
            self.sent.append(kw)
            return types.SimpleNamespace(stop_reason="tool_use", usage=types.SimpleNamespace(input_tokens=5, output_tokens=2), content=[
                types.SimpleNamespace(type="thinking", thinking=""),
                types.SimpleNamespace(type="tool_use", id="tu_1", name="inbox", input={"after": 3})])

    fake = Claude()
    model = ClaudeModel("claude-opus-5-5", client=fake)
    model.begin("sys", [{"name": "inbox", "description": "d", "inputSchema": {"type": "object"}}], "go")
    reply = model.next()
    assert reply.calls[0].name == "inbox" and reply.calls[0].args == {"after": 3} and reply.usage == {"input": 5, "output": 2}
    sent = fake.sent[0]
    assert sent["tools"][0]["input_schema"] == {"type": "object"} and sent["fallbacks"] == "default"
    assert sent["output_config"] == {"effort": "medium"} and "thinking" not in sent  # adaptive thinking is the model's default
    model.results([Result(reply.calls[0], "nothing", False)])
    assert model.messages[1]["content"][1].type == "tool_use"  # whole content goes back, thinking included
    assert model.messages[2]["content"] == [{"type": "tool_result", "tool_use_id": "tu_1", "content": "nothing", "is_error": False}]

    class Chat:
        def __init__(self):
            self.chat = types.SimpleNamespace(completions=types.SimpleNamespace(create=self.create))

        def create(self, **kw):
            self.kw = kw
            call = types.SimpleNamespace(id="c1", function=types.SimpleNamespace(name="run", arguments='{"command": "ls"}'))
            return types.SimpleNamespace(usage=None, choices=[types.SimpleNamespace(finish_reason="tool_calls",
                                                                                   message=types.SimpleNamespace(content=None, tool_calls=[call]))])

    chat = Chat()
    model = OpenAIModel("gpt-x", client=chat)
    model.begin("sys", [{"name": "run", "inputSchema": {"type": "object"}}], "go")
    reply = model.next()
    assert reply.calls == [Call("c1", "run", {"command": "ls"})] and chat.kw["tools"][0]["function"]["name"] == "run"
    model.results([Result(reply.calls[0], "exit 1", True)])
    assert model.messages[-1] == {"role": "tool", "tool_call_id": "c1", "content": "ERROR: exit 1"}
