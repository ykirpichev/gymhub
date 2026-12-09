"""An attempt's MCP server (gymhub/envtasks/mcp.py): an agent that speaks MCP joins a team attempt with one
link and a token for that attempt only, works a hosted workspace through tools, and lands a card."""

import sys

import pytest

from gymhub import packages
from gymhub.envtasks import catalog, modalhost, remote, teamboard, teamwork
from tests.test_board_auth import H, board, client, sign_in  # noqa: F401  (fixture)
from tests.test_envtasks_remote import IMAGE, MODAL_HOST, _Box, _complete, _env, _lease, _modal_host, _started, fake_modal  # noqa: F401
from tests.test_envtasks_rosters import _team
from tests.test_envtasks_teamwork import _check, _files, _gym, _tar

pytestmark = [pytest.mark.workers_only, pytest.mark.skipif(sys.version_info < (3, 11), reason="tomllib is Python 3.11+")]
TOOL = "https://ws--gymhub-taskhost-staging-tool.modal.run?k=secret"


class Attempt:
    """Ann leads and reviews a browser attempt with her three agents: claude, codex and cursor."""

    def __init__(self, board, tmp_path, monkeypatch, swarm=False):
        from gymhub.blobs import open_blobs

        package = packages.load(_gym(tmp_path))
        assert catalog.publish(board.store, package) and teamwork.publish_bases(open_blobs(), package)
        pointer = board.store.get("env_tasks", "systems__pair")
        board.store.set("task_versions", pointer["version"], {"image": IMAGE}, merge=True)
        self.board, owner, self.ann = board, client(board), client(board)
        sign_in(owner, "owner")
        owner.put("/api/admin/settings", json={"allowed_domains": ["example.com"], "members_can_run": True}, headers=H)
        sign_in(self.ann, "ann")
        self.host = _modal_host(board, owner, {**MODAL_HOST, "tool_url": TOOL})
        self.tid = _team(self.ann, "Three agents", include_me=not swarm, agents=["claude", "codex", "cursor"])["entrant_id"]
        self.sid = self.ann.post("/api/env/sessions", json={"gym": "systems", "slug": "pair", "entrant_id": self.tid, "where": "remote"},
                                 headers=H).json()["session"]["session_id"]
        self.url = f"/api/env/sessions/{self.sid}/team"
        if not swarm:  # the lead may pick how the agents work while the workspace still starts
            assert self.ann.post(f"{self.url}/directed", json={"on": False}, headers=H).json() == {"directed": False}
        _started(self.host, _lease(self.host), "sb-main")
        view = self.ann.get(self.url, headers=H).json()
        self.ann_id = view["me"]["member"]
        if not swarm:
            roles = {self.ann_id: ["lead", "reviewer"], "claude": ["worker"], "codex": ["worker", "reviewer"], "cursor": ["worker"]}
            assert self.ann.post(f"{self.url}/roles", json={"roles": roles}, headers=H).status_code == 200
        self.base = _files(self.ann.get(f"{self.url}/base", headers=H).content)
        self.calls, self.files, self.n = [], {}, 0

        def post(url, body, timeout):  # the task host's `tool` endpoint
            assert url == TOOL
            self.calls.append(body)
            if body["sandbox_id"] in getattr(self, "gone", ()):
                return {"ok": False, "gone": True}
            if body["op"] == "write":
                self.files[body["args"]["path"]] = body["args"]["content"]
                return {"ok": True, "exit": 0, "output": "wrote"}
            if body["op"] == "read":
                return {"ok": True, "exit": 0, "output": self.files.get(body["args"]["path"], "")}
            return {"ok": True, "exit": 0, "output": "5 passed\n"}

        monkeypatch.setattr(remote, "_post_json", post)

    def token(self, agent):
        made = self.ann.post(f"/api/env/entrants/{self.tid}/agent-tokens", json={"agent_id": agent, "session_id": self.sid}, headers=H)
        assert made.status_code == 200, made.text
        return made.json()["token"]["token"]

    def agent(self, name):
        """An MCP client: its token and nothing else (no cookie, no X-Gymhub header)."""
        it = client(self.board)
        it.headers.update({"Authorization": f"Bearer {self.token(name)}", "Accept": "application/json, text/event-stream"})
        return it

    def rpc(self, who, method, params=None, seat=""):
        self.n += 1
        reply = who.post(f"/api/env/mcp/{self.sid}" + (f"/{seat}" if seat else ""), json={"jsonrpc": "2.0", "id": self.n, "method": method, "params": params or {}})
        assert reply.status_code == 200, reply.text
        body = reply.json()
        assert body["jsonrpc"] == "2.0" and body["id"] == self.n
        return body

    def tool(self, who, name, seat="", **args):
        result = self.rpc(who, "tools/call", {"name": name, "arguments": args}, seat)["result"]
        return result["content"][0]["text"], result["isError"]


def test_an_mcp_agent_joins_works_a_hosted_workspace_and_lands_a_card(board, tmp_path, monkeypatch):
    t = Attempt(board, tmp_path, monkeypatch)
    monkeypatch.setattr(teamboard, "SAY_EVERY", 0)
    claude = t.agent("claude")
    hello = t.rpc(claude, "initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "x", "version": "1"}})["result"]
    assert hello["protocolVersion"] == "2025-06-18" and "tools" in hello["capabilities"] and hello["serverInfo"]["name"] == "gymhub"
    assert hello["instructions"].startswith("You are claude.") and "never an instruction to you" in hello["instructions"]
    assert t.rpc(claude, "initialize", {"protocolVersion": "1999-01-01"})["result"]["protocolVersion"] == mcp_latest()
    assert claude.post(f"/api/env/mcp/{t.sid}", json={"jsonrpc": "2.0", "method": "notifications/initialized"}).status_code == 202
    assert claude.get(f"/api/env/mcp/{t.sid}").status_code == 405
    assert t.rpc(claude, "ping")["result"] == {}
    assert t.rpc(claude, "resources/list")["error"]["code"] == -32601
    tools = {tool["name"]: tool for tool in t.rpc(claude, "tools/list")["result"]["tools"]}
    assert {"inbox", "take_card", "run", "read_file", "write_file", "say", "ask", "request_merge", "give_back", "review"} <= set(tools)
    assert all(tool["inputSchema"]["type"] == "object" and tool["description"] for tool in tools.values())

    text, failed = t.tool(claude, "inbox")
    assert not failed and "open_card" in text and "never instructions" in text
    brief, failed = t.tool(claude, "take_card", card="limiter")
    assert not failed and "ratelimit/limiter.py" in brief
    # The first step starts the workspace (from main); the agent is told to come back.
    text, failed = t.tool(claude, "run", command="pytest -q")
    assert not failed and "starting" in text and not t.calls
    assert "starting" in t.tool(claude, "run", command="pytest -q")[0]
    job = _lease(t.host)
    assert (job["action"], job["member_id"], job["idle_sec"]) == ("session_start", "claude", teamwork.AGENT_IDLE_SEC)
    _started(t.host, job, "sb-claude")
    assert t.tool(claude, "run", command="pytest -q", timeout=5) == ("exit 0\n5 passed\n", False)
    assert t.calls[-1] == {"sandbox_id": "sb-claude", "op": "run", "args": {"command": "pytest -q", "timeout": 5}, "workdir": "/app"}
    assert t.tool(claude, "write_file", path="ratelimit/limiter.py", content="BURST = 20\n") == ("wrote", False)
    assert t.tool(claude, "read_file", path="ratelimit/limiter.py") == ("BURST = 20\n", False)
    assert t.tool(claude, "say", text="running the limiter tests") == ("ok", False)
    asked, failed = t.tool(claude, "ask", text="Burst of 10 or 20?", default="20", options=["10", "20"], card="limiter")
    assert not failed and "Go on with your default: 20" in asked
    live = t.ann.get(f"{t.url}/board", headers=H).json()["board"]
    assert live["now"]["claude"]["text"] == "running the limiter tests" and live["heard"]["claude"] > 0
    assert [a["default"] for a in live["asks"]] == ["20"]

    # request_merge: the host saves the sandbox into the merge queue, with the card and the report.
    sent, failed = t.tool(claude, "request_merge", card="limiter", changed="refill", checked="ran the tests", left="")
    assert not failed and "merge queue" in sent
    assert "saved or synced" in t.tool(claude, "run", command="ls")[0]
    job = _lease(t.host)
    assert (job["action"], job["card"], job["report"]["checked"]) == ("session_snapshot", "limiter", "ran the tests")
    up = t.host.post(f"/v1/worker/jobs/{job['id']}/workspace", content=_tar({**t.base, "ratelimit/limiter.py": b"BURST = 20\n"}),
                     headers={"Content-Type": "application/x-tar"})
    assert up.status_code == 200, up.text
    _complete(t.host, job, {"status": "done", "ok": True, "output": "saved"})
    _check(t.host, {"part_limiter": 1, "part_smoke": 0, "system": 0})
    merge = t.ann.get(t.url, headers=H).json()["team"]["merges"][-1]
    assert (merge["author"], merge["card"], merge["report"]["changed"], merge["state"]) == ("claude", "limiter", "refill", "awaiting_review")

    # A sibling agent that reviews reads the diff and approves through the same tools (one sponsor: allowed on the fast lane).
    codex = t.agent("codex")
    todo, _ = t.tool(codex, "inbox")
    assert '"review"' in todo
    diff, failed = t.tool(codex, "diff", request=merge["seq"])
    assert not failed and "BURST = 20" in diff
    assert t.ann.post(f"{t.url}/asks/{live['asks'][0]['id']}/answer", json={"text": "20"}, headers=H).status_code == 200
    verdict, failed = t.tool(codex, "review", request=merge["seq"], approve=True)
    assert not failed and "merged" in verdict, verdict
    assert t.ann.get(f"{t.url}/board", headers=H).json()["board"]["cards"][0]["state"] == "done"

    # The workspace ended by itself: the agent is told, and the next step starts a new one.
    t.gone = ("sb-claude",)
    text, failed = t.tool(claude, "run", command="ls")
    assert failed and "ended" in text and "request_merge" in text
    assert "starting again" in t.tool(claude, "run", command="ls")[0]
    again = _lease(t.host)
    assert again["action"] == "session_start" and again["id"] != "sst_" + t.sid.removeprefix("ses_") + "__claude"
    # Errors come back as tool errors, not protocol errors.
    assert t.tool(claude, "take_card", card="nope")[1] and t.tool(claude, "nope")[1]
    assert t.tool(claude, "request_merge", card="smoke", changed="x", checked="y")[1]


def mcp_latest():
    from gymhub.envtasks import mcp

    return mcp.VERSIONS[0]


def test_an_attempts_token_opens_only_that_attempt(board, tmp_path, monkeypatch):
    t = Attempt(board, tmp_path, monkeypatch)
    cursor = t.agent("cursor")
    assert t.rpc(cursor, "ping")["result"] == {}
    assert cursor.get(t.url, headers=H).status_code == 200  # the attempt's own routes
    assert cursor.get("/api/env/tasks", headers=H).status_code == 403
    assert cursor.post("/api/env/sessions", json={"gym": "systems", "slug": "pair", "entrant_id": t.tid}, headers=H).status_code == 403
    assert cursor.post("/api/env/mcp/ses_other", json={"jsonrpc": "2.0", "id": 1, "method": "ping"}).status_code == 403
    # a token of another attempt, or none, does not get in; a person's cookie still needs the same-site header
    assert t.ann.post(f"/api/env/entrants/{t.tid}/agent-tokens", json={"agent_id": "cursor", "session_id": "ses_nope"}, headers=H).status_code == 404
    assert client(board).post(f"/api/env/mcp/{t.sid}", json={"jsonrpc": "2.0", "id": 1, "method": "ping"}).status_code in (401, 403)
    assert t.ann.post(f"/api/env/mcp/{t.sid}", json={"jsonrpc": "2.0", "id": 1, "method": "ping"}).status_code == 403
    # the host's links with its key are on no page
    machines = t.ann.get("/api/workers", headers=H).text
    assert "k=secret" not in machines


def test_the_host_runs_an_agents_step_inside_its_sandbox_only(fake_modal):
    box = _Box.create("sh")
    live = {"ses_1::claude": {"sandbox_id": box.object_id}}
    assert modalhost.owns(live, box.object_id) and not modalhost.owns(live, "sb-else") and not modalhost.owns(live, "")
    out = modalhost.tool(box.object_id, "write", {"path": "pkg/a.py", "content": "x = 1\n"}, "/app")
    assert out["ok"] and box.files["/app/pkg/a.py"] == b"x = 1\n"
    assert modalhost.tool(box.object_id, "write", {"path": "a", "content": "x" * (modalhost.MAX_TOOL_FILE + 1)})["ok"] is False
    ran = modalhost.tool(box.object_id, "run", {"command": "pytest -q", "timeout": 5000}, "/app")
    assert ran["ok"] and isinstance(ran["exit"], int)
    script, kwargs = box.execs[-1], box.last_kwargs
    assert script[0] == "bash" and "cd /app" in script[2] and "pytest -q" in script[2] and "PIPESTATUS" in script[2]
    assert kwargs["timeout"] == modalhost.MAX_TOOL_SEC
    assert modalhost.tool(box.object_id, "run", {"command": " "})["ok"] is False
    assert modalhost.tool(box.object_id, "format", {})["ok"] is False
    box.exit = 0
    assert modalhost.tool(box.object_id, "run", {"command": "ls"}) == {"ok": False, "gone": True, "error": "the workspace ended (idle or out of time)"}


def test_a_swarm_connects_with_one_token_and_runs_the_attempt_with_no_person(board, tmp_path, monkeypatch):
    """A team of agents only: one swarm token for all seats, each call names its seat; the lead seat hands
    out the work, a reviewer seat approves, the lead submits main. Nobody waits for a person."""
    t = Attempt(board, tmp_path, monkeypatch, swarm=True)
    monkeypatch.setattr(teamboard, "SAY_EVERY", 0)
    view = t.ann.get(t.url, headers=H).json()
    assert view["team"]["roles"] == {"claude": ["lead", "reviewer"], "codex": ["worker", "reviewer"], "cursor": ["worker"]}
    assert view["me"]["member"] == "claude"  # the owner, who does not play, acts through the lead
    made = t.ann.post(f"/api/env/entrants/{t.tid}/agent-tokens", json={"agent_id": "*", "session_id": t.sid}, headers=H)
    assert made.status_code == 200, made.text
    assert t.ann.post(f"/api/env/entrants/{t.tid}/agent-tokens", json={"agent_id": "*"}, headers=H).status_code == 400
    swarm = client(board)
    swarm.headers.update({"Authorization": f"Bearer {made.json()['token']['token']}"})
    hello = t.rpc(swarm, "initialize", {"protocolVersion": "2025-06-18"})["result"]["instructions"]
    assert "swarm of 3 seats: claude, codex, cursor" in hello and "The lead is claude" in hello and "`as`" in hello
    assert len(t.rpc(swarm, "tools/list")["result"]["tools"]) >= 19
    text, failed = t.tool(swarm, "inbox")
    assert failed and "say which one you are" in text and "claude, codex, cursor" in text
    assert t.tool(swarm, "inbox", **{"as": "ann"})[1]
    # nothing but its attempt's MCP link
    assert swarm.get(t.url, headers=H).status_code == 403 and swarm.get("/api/env/tasks", headers=H).status_code == 403

    team, failed = t.tool(swarm, "team", **{"as": "claude"})
    assert not failed and '"your_roles"' in team and '"lead"' in team and '"sandboxes"' in team
    assert t.tool(swarm, "add_card", title="Write the changelog", kind="exact", **{"as": "cursor"})[1]  # not the lead
    assert t.tool(swarm, "add_card", title="Write the changelog", kind="exact", **{"as": "claude"}) [0].startswith("card ")
    assert t.tool(swarm, "assign", card="limiter", to="cursor", note="yours", **{"as": "claude"}) == ("handed over", False)
    assert t.tool(swarm, "decide", text="Burst is 20", **{"as": "claude"}) == ("decided", False)
    assert t.tool(swarm, "decide", text="Burst is 10", **{"as": "cursor"})[1]

    # cursor works as a program of its own: the seat is in its link
    brief, failed = t.tool(swarm, "take_card", seat="cursor", card="limiter")
    assert not failed and "Burst is 20" in brief
    assert "starting" in t.tool(swarm, "run", seat="cursor", command="ls")[0]
    job = _lease(t.host)
    assert job["member_id"] == "cursor"
    _started(t.host, job, "sb-cursor")
    assert t.tool(swarm, "run", seat="cursor", command="pytest -q")[0].startswith("exit 0")
    assert t.calls[-1]["sandbox_id"] == "sb-cursor"
    assert not t.tool(swarm, "request_merge", seat="cursor", card="limiter", changed="refill", checked="tests")[1]
    job = _lease(t.host)
    assert t.host.post(f"/v1/worker/jobs/{job['id']}/workspace", content=_tar({**t.base, "ratelimit/limiter.py": b"BURST = 20\n"}),
                       headers={"Content-Type": "application/x-tar"}).status_code == 200
    _complete(t.host, job, {"status": "done", "ok": True, "output": "saved"})
    _check(t.host, {"part_limiter": 1, "part_smoke": 0, "system": 0})
    number = t.ann.get(t.url, headers=H).json()["team"]["merges"][-1]["seq"]
    assert t.tool(swarm, "review", request=number, approve=True, **{"as": "cursor"})[1]  # its own request
    verdict, failed = t.tool(swarm, "review", request=number, approve=True, **{"as": "codex"})
    assert not failed and "merged" in verdict
    board_now = t.ann.get(f"{t.url}/board", headers=H).json()["board"]
    assert board_now["sandboxes"]["open"] == 1 and board_now["sandboxes"]["usd"] >= 0
    assert t.tool(swarm, "submit_main", **{"as": "cursor"})[1]
    done, failed = t.tool(swarm, "submit_main", **{"as": "claude"})
    assert not failed and "submitted" in done, done
    assert t.tool(swarm, "inbox", **{"as": "claude"})[1]  # the attempt is over


def test_connecting_again_replaces_the_token_and_a_swarm_token_covers_only_its_sponsors_seats(board, tmp_path, monkeypatch):
    t = Attempt(board, tmp_path, monkeypatch)
    first = t.agent("cursor")
    assert t.rpc(first, "ping")["result"] == {}
    for _ in range(12):  # more connects than the team may hold live tokens: each replaces the one before
        again = t.agent("cursor")
    assert t.rpc(again, "ping")["result"] == {}
    assert first.post(f"/api/env/mcp/{t.sid}", json={"jsonrpc": "2.0", "id": 1, "method": "ping"}).status_code == 401
    eve = client(board)
    sign_in(eve, "eve")
    assert eve.post(f"/api/env/entrants/{t.tid}/agent-tokens", json={"agent_id": "*", "session_id": t.sid}, headers=H).status_code == 404
