"""Real MCP clients and agent programs on a real GymHub team attempt, end to end, with no model key.

Starts a local board (SQLite) and the task host (gymhub/envtasks/modalhost.py) in this process, with
each sandbox either a local Docker container (`--host docker`, free: examples/agent-clients/dockermodal.py)
or a real Modal sandbox (`--host modal`, a few cents). Agents' steps go from the board to the host as
on a hosted board (remote.tool_call), minus the HTTPS hop to the host's web endpoint.

Then, on one team task (default teams/inference_slo, four parts):

  protocol   the official MCP SDKs connect and list and call tools: Python (`mcp`) and TypeScript (the
             MCP Inspector CLI), and Claude Code's own health check (`claude mcp list`)
  hybrid     a person (this script, through the board's API) leads and reviews while four agents each
             land one card, each a different program, all through the attempt's MCP link:
               claude       Claude Code (`claude -p`), its model a stub (stub_model.py, Anthropic API)
               codex        Codex CLI (`codex exec`), its model the stub (OpenAI Responses API)
               sdk-claude   the reference agent (agents/gymhub_agent), ClaudeModel on the stub
               sdk-openai   the reference agent, OpenAIModel on the stub (Chat Completions)
             then the person submits main: the hidden tests must pass (reward 1)
  swarm      a second attempt with no person: three agents connect with ONE swarm token and the
             reference swarm orchestrator (gymhub_agent.run_swarm) runs every seat; the lead seat submits
  solo       a single task (no team parts, like every Terminal-Bench task; --gym terminal --slug fix_rate_limiter):
             one attempt per open harness on an "open model" (the stub as an OpenAI-compatible server, the way
             vLLM, Ollama or OpenRouter serve one), each started with the board's "Play with my agents" call and
             connected with exactly the lines the page shows (gymhub/board/static/envtasks.js envConnectSnippets):
               opencode-v1  OpenCode 1.x (`opencode run`), provider @ai-sdk/openai-compatible -> Chat Completions
               opencode-v2  OpenCode 2.x, provider @opencode/ai/providers/openai-compatible -> Chat Completions
               codex        Codex CLI (`codex exec`), a custom model provider -> Responses API
               sdk-openai   the reference agent, --model openai:<model>@<base_url> -> Chat Completions
             each must exit 0, submit as the intended agent, and pass the hidden tests (reward 1)

The stub "model" follows a script (gymhub_agent.scripted.Policy) that types each card's own fix
(parts/<id>.sh): this checks the plumbing every agent goes through, not anyone's skill.

    python examples/agent-clients/check.py --host docker --build --out clients.json
    python examples/agent-clients/check.py --only protocol,hybrid --skip codex
    python examples/agent-clients/check.py --only solo --gym terminal --slug fix_rate_limiter --build
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import json
import os
import shutil
import shlex
import subprocess
import sys
import tempfile
import threading
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path[:0] = [str(HERE), str(REPO), str(REPO / "agents"), str(REPO / "examples" / "modal-spike")]

from agent_e2e import Http, free_port  # noqa: E402

TOOL_URL = "https://local--gymhub-tool.modal.run?k=in-process"
# Codex asks before every MCP tool unless told not to, and gives a tool 60 s: a `run` may take up to 600.
CODEX_FLAGS = ["-c", "mcp_servers.gymhub.tool_timeout_sec=660", "-c", 'mcp_servers.gymhub.default_tools_approval_mode="approve"']


class Board:
    """A local board + task host in this process."""

    def __init__(self, host: str, build: bool, gym: str, slug: str):
        self.workdir = Path(tempfile.mkdtemp())
        os.environ.update(GYMHUB_STORE=f"sqlite:{self.workdir / 'board.db'}", GYMHUB_AUTH="dev", GYMHUB_ENV_TASKS="1",
                          GYMHUB_SEED_COURSES="0", GYMHUB_ADMIN_EMAILS="local-dev", GYMHUB_BLOBS=f"file:{self.workdir / 'blobs'}",
                          GYMHUB_MODAL_APP=os.environ.get("GYMHUB_MODAL_APP", "gymhub-m2-spike"))
        self.problem = REPO / "gyms" / gym / "problems" / slug
        self.gym, self.slug = gym, slug
        if host == "docker":
            import dockermodal

            images = {}
            if build:  # the registry may be out of reach: build the task's image from its environment/
                meta = json.loads((self.problem / "problem.json").read_text())
                tag = f"gymhub-local/{gym}-{slug}:check"
                subprocess.run(["docker", "build", "-q", "-t", tag, str(self.problem / "task" / "environment")], check=True)
                images[meta["env"]["image"]] = tag
            dockermodal.install(images)
            self.cleanup = dockermodal.cleanup
            if not os.environ.get("GYMHUB_TTYD"):
                fake = self.workdir / "ttyd"
                fake.write_bytes(b"not used: agents work through tools")
                os.environ["GYMHUB_TTYD"] = str(fake)
        else:
            self.cleanup = lambda: None
        import uvicorn

        from gymhub import packages
        from gymhub.blobs import open_blobs
        from gymhub.board import app as board
        from gymhub.envtasks import catalog, modalhost, remote, teamwork
        from gymhub.runner.backends import ApiBackend

        package = packages.load(REPO / "gyms" / gym)
        catalog.publish(board.store, package)
        teamwork.publish_bases(open_blobs(), package)
        board.store.set("users", "local-dev", {"email": "local-dev", "name": "Local dev", "role": "admin", "status": "active"})
        self.store = board.store
        port = free_port()
        self.server = uvicorn.Server(uvicorn.Config(board.app, host="127.0.0.1", port=port, log_level="warning"))
        threading.Thread(target=self.server.run, daemon=True).start()
        self.base = f"http://127.0.0.1:{port}"
        while not self.server.started:
            time.sleep(0.1)
        self.person = Http(self.base)
        worker = self.person.call("POST", "/api/workers", {"name": "taskhost"})["token"]
        # The deployed host answers agents' steps on a web endpoint; here the board calls it in process.
        remote._post_json = lambda url, body, timeout: modalhost.tool(body["sandbox_id"], body["op"], body["args"], body.get("workdir") or "/app")
        self.stop, self.live = threading.Event(), {}

        def host() -> None:
            while not self.stop.is_set():
                modalhost.serve(ApiBackend(self.base, worker), REPO / "gyms", name="taskhost", idle_s=5, live=self.live,
                                tool_url=TOOL_URL, log=lambda line: print("host:", line, flush=True))

        threading.Thread(target=host, daemon=True).start()
        time.sleep(2)

    def attempt(self, name: str, agents: list[str], with_person: bool) -> dict:
        team = self.person.call("POST", "/api/env/entrants", {"name": name, "include_me": with_person, "agents": [
            {"name": a, "model": "stub", "harness": a} for a in agents]})["entrant"]
        session = self.person.call("POST", "/api/env/sessions", {"gym": self.gym, "slug": self.slug, "entrant_id": team["entrant_id"],
                                                                 "where": "remote"})["session"]
        sid = session["session_id"]
        deadline = time.monotonic() + 300
        while session["state"] in ("queued", "provisioning") and time.monotonic() < deadline:
            time.sleep(0.5)
            session = self.person.call("GET", f"/api/env/sessions/{sid}")["session"]
        if session["state"] != "ready":
            raise RuntimeError(f"attempt {session['state']}: {session.get('error')}")
        if with_person:  # a person with agents directs them by default; this check runs them on their own
            self.person.call("POST", f"/api/env/sessions/{sid}/team/directed", {"on": False})
        view = self.person.call("GET", f"/api/env/sessions/{sid}/team")
        return {"sid": sid, "entrant": team["entrant_id"], "team": view["team"], "me": view["me"],
                "ids": {m["name"]: m["id"] for m in team["members"] if m["kind"] == "agent"},
                "url": f"{self.base}/api/env/mcp/{sid}"}

    def token(self, att: dict, agent_id: str) -> str:
        made = self.person.call("POST", f"/api/env/entrants/{att['entrant']}/agent-tokens",
                                {"agent_id": agent_id, "session_id": att["sid"], "name": "check", "hours": 2})
        return made["token"]["token"]

    def fixes(self) -> dict[str, str]:
        out = {}
        for script in sorted((self.problem / "parts").glob("*.sh")):
            b64 = base64.b64encode(script.read_bytes()).decode()
            out[script.stem] = f"echo {b64} | base64 -d > /tmp/fix-{script.stem}.sh && bash /tmp/fix-{script.stem}.sh && echo fixed {script.stem}"
        return out

    def finish(self, sid: str, timeout: float = 600) -> dict:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            session = self.person.call("GET", f"/api/env/sessions/{sid}")["session"]
            if session.get("result") or session["state"] in ("failed", "expired", "cancelled"):
                return session
            time.sleep(1)
        return session


# ---- protocol: official SDK clients ------------------------------------------------------------------


def protocol(board: Board, report: dict, failures: list, skip: set) -> None:
    att = board.attempt("Protocol check", ["py-sdk", "inspector", "claude-list"], with_person=True)
    out = report.setdefault("protocol", {})

    if "py-sdk" not in skip:
        try:
            out["python_mcp_sdk"] = asyncio.run(_python_sdk(att["url"], board.token(att, att["ids"]["py-sdk"])))
            if out["python_mcp_sdk"].get("error") or "inbox" not in out["python_mcp_sdk"].get("tools", []):
                failures.append(f"python mcp sdk: {out['python_mcp_sdk']}")
        except Exception as exc:  # noqa: BLE001
            failures.append(f"python mcp sdk: {type(exc).__name__}: {exc}")
            out["python_mcp_sdk"] = {"error": traceback.format_exc()[-1500:]}

    if "inspector" not in skip and shutil.which("npx"):
        token = board.token(att, att["ids"]["inspector"])
        base = ["npx", "-y", "@modelcontextprotocol/inspector@latest", "--cli", att["url"], "--transport", "http",
                "--header", f"Authorization: Bearer {token}"]
        listed = subprocess.run(base + ["--method", "tools/list"], capture_output=True, text=True, timeout=300)
        called = subprocess.run(base + ["--method", "tools/call", "--tool-name", "inbox"], capture_output=True, text=True, timeout=120)
        tools = []
        try:
            tools = [t["name"] for t in json.loads(listed.stdout)["tools"]]
        except (ValueError, KeyError):
            pass
        out["typescript_mcp_sdk"] = {"tools": tools, "list_exit": listed.returncode, "call_exit": called.returncode,
                                     "call": called.stdout[-400:], "stderr": (listed.stderr + called.stderr)[-600:]}
        if "inbox" not in tools or called.returncode or "todo" not in called.stdout:
            failures.append(f"typescript mcp sdk (inspector): {out['typescript_mcp_sdk']}")

    if "claude" not in skip and shutil.which("claude"):
        home = Path(tempfile.mkdtemp())
        env = _clean_env(HOME=str(home))
        token = board.token(att, att["ids"]["claude-list"])
        add = subprocess.run(["claude", "mcp", "add", "--transport", "http", "gymhub", att["url"], "--header", f"Authorization: Bearer {token}"],
                             capture_output=True, text=True, env=env, cwd=home, timeout=120)
        listed = subprocess.run(["claude", "mcp", "list"], capture_output=True, text=True, env=env, cwd=home, timeout=180)
        out["claude_mcp_list"] = {"add": (add.stdout + add.stderr)[-300:], "list": (listed.stdout + listed.stderr)[-600:]}
        if "gymhub" not in listed.stdout or "Connected" not in listed.stdout:
            failures.append(f"claude mcp list: {out['claude_mcp_list']}")


async def _python_sdk(url: str, token: str) -> dict:
    from mcp import ClientSession
    from mcp.client import streamable_http as transport

    headers = {"Authorization": f"Bearer {token}"}
    if hasattr(transport, "streamable_http_client"):  # mcp 2.x
        opened = transport.streamable_http_client(url, http_client=transport.create_mcp_http_client(headers=headers))
    else:  # mcp 1.x
        opened = transport.streamablehttp_client(url, headers=headers)
    async with opened as streams:
        async with ClientSession(streams[0], streams[1]) as session:
            hello = await session.initialize()
            tools = await session.list_tools()
            result = await session.call_tool("inbox", {})
            info = getattr(hello, "server_info", None) or getattr(hello, "serverInfo", None)
            version = getattr(hello, "protocol_version", None) or getattr(hello, "protocolVersion", None)
            failed = getattr(result, "is_error", None)
            return {"server": info.name, "protocol": version, "instructions": bool(hello.instructions),
                    "tools": [t.name for t in tools.tools], "inbox_error": failed if failed is not None else result.isError,
                    "inbox": "".join(getattr(c, "text", "") for c in result.content)[:200]}


def _clean_env(**more) -> dict:
    env = {k: v for k, v in os.environ.items() if not k.startswith(("ANTHROPIC_", "OPENAI_", "CLAUDE_CODE_", "CODEX_"))}
    env.update(more)
    return env


# ---- hybrid: a person and four different agent programs ---------------------------------------------


def hybrid(board: Board, report: dict, failures: list, skip: set, stub_url: str) -> None:
    from gymhub_agent import Agent, ClaudeModel, Connection, OpenAIModel

    seats = [s for s in ("claude", "codex", "sdk-claude", "sdk-openai") if s not in skip]
    att = board.attempt("Person + four agent programs", seats, with_person=True)
    sid, url, ids = att["sid"], att["url"], att["ids"]
    me = att["me"]["member"]
    person = board.person
    roles = {me: ["lead", "reviewer"], **{ids[s]: ["worker"] for s in seats}}
    person.call("POST", f"/api/env/sessions/{sid}/team/roles", {"roles": roles})
    cards = [c["id"] for c in person.call("GET", f"/api/env/sessions/{sid}/team/board")["board"]["cards"]]
    plan = dict(zip(seats, cards))
    for seat, card in plan.items():
        person.call("POST", f"/api/env/sessions/{sid}/team/cards/{card}/hand", {"to": ids[seat], "note": f"{seat}: this one is yours"})
    out = report.setdefault("hybrid", {"plan": plan, "agents": {}})
    prompt = "Use the gymhub tools: work this GymHub team attempt until no card is left for you."
    logs: dict[str, list] = {s: [] for s in seats}

    def run(seat: str) -> None:
        token = board.token(att, ids[seat])
        started = time.monotonic()
        try:
            if seat == "claude":
                out["agents"][seat] = _claude_code(url, token, stub_url, prompt)
            elif seat == "codex":
                out["agents"][seat] = _codex(url, token, stub_url, prompt)
            else:
                if seat == "sdk-claude":
                    import anthropic

                    model = ClaudeModel("claude-opus-5-5", client=anthropic.Anthropic(base_url=stub_url, api_key="stub-no-key"))
                else:
                    import openai

                    model = OpenAIModel("stub", client=openai.OpenAI(base_url=f"{stub_url}/v1", api_key="stub-no-key"))
                agent = Agent(Connection(url, token), model, poll_s=2, max_steps=150, log=logs[seat].append, name=seat)
                out["agents"][seat] = {"final": agent.run(), "steps": agent.steps, "log": logs[seat][-12:]}
        except Exception as exc:  # noqa: BLE001
            out["agents"][seat] = {"error": f"{type(exc).__name__}: {exc}", "trace": traceback.format_exc()[-1200:]}
        out["agents"][seat]["seconds"] = round(time.monotonic() - started, 1)

    threads = [threading.Thread(target=run, args=(s,)) for s in seats]
    for thread in threads:
        thread.start()
    handled, deadline = set(), time.monotonic() + 900
    while time.monotonic() < deadline:  # the person: approve what lands, answer asks with their default
        for item in person.call("GET", f"/api/env/sessions/{sid}/team/inbox")["inbox"]["todo"]:
            if item["kind"] == "review" and item["merge"] not in handled:
                handled.add(item["merge"])
                diff = person.call("GET", f"/api/env/sessions/{sid}/team/merges/{item['merge']}/diff")
                theirs = item.get("author") in ids.values()  # the planted request of the scripted teammate is rejected
                out.setdefault("reviews", []).append({"n": item.get("n"), "author": item.get("author"), "approved": theirs})
                person.call("POST", f"/api/env/sessions/{sid}/team/merges/{item['merge']}/review",
                            {"approve": theirs and bool(diff.get("files")), "comment": "check.py: looked at the diff"})
            elif item["kind"] == "ask" and item["ask"]["id"] not in handled:
                handled.add(item["ask"]["id"])
                person.call("POST", f"/api/env/sessions/{sid}/team/asks/{item['ask']['id']}/answer", {"text": item["ask"]["default"]})
        if not any(t.is_alive() for t in threads):
            break
        time.sleep(1)
    for thread in threads:
        thread.join(timeout=30)
    team = person.call("GET", f"/api/env/sessions/{sid}/team")["team"]
    out["merges"] = [{k: m.get(k) for k in ("seq", "author", "card", "state", "reward")} for m in team["merges"]]
    out["main"] = {k: team["main"].get(k) for k in ("rev", "reward", "components")}
    for seat in seats:
        landed = any(m["author"] == ids[seat] and m["state"] == "merged" for m in team["merges"])
        out["agents"][seat]["landed"] = landed
        if not landed:
            failures.append(f"hybrid: {seat} landed nothing: {json.dumps(out['agents'][seat])[:1500]}")
    person.call("POST", f"/api/env/sessions/{sid}/team/submit", raw=b"", headers={"Idempotency-Key": "check-submit"})
    result = board.finish(sid).get("result") or {}
    out["result"] = {k: result.get(k) for k in ("status", "reward", "components")}
    if len(seats) == 4 and result.get("reward") != 1:
        failures.append(f"hybrid: main did not pass: {out['result']}")


def _claude_code(url: str, token: str, stub_url: str, prompt: str) -> dict:
    if not shutil.which("claude"):
        return {"skipped": "no claude on PATH"}
    home = Path(tempfile.mkdtemp())
    env = _clean_env(HOME=str(home), ANTHROPIC_BASE_URL=stub_url, ANTHROPIC_API_KEY="stub-no-key", DISABLE_TELEMETRY="1",
                     CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1", DISABLE_AUTOUPDATER="1", MCP_TOOL_TIMEOUT="700000",
                     ENABLE_TOOL_SEARCH="false")  # the stub cannot search for deferred tools; a real model can
    subprocess.run(["claude", "mcp", "add", "--transport", "http", "gymhub", url, "--header", f"Authorization: Bearer {token}"],
                   capture_output=True, text=True, env=env, cwd=home, timeout=120, check=True)
    done = subprocess.run(["claude", "-p", prompt, "--allowedTools", "mcp__gymhub", "--output-format", "json", "--max-turns", "120"],
                          stdin=subprocess.DEVNULL, capture_output=True, text=True, env=env, cwd=home, timeout=1200)
    return {"exit": done.returncode, "out": done.stdout[-800:], "err": done.stderr[-800:]}


def _codex(url: str, token: str, stub_url: str, prompt: str) -> dict:
    if not shutil.which("codex"):
        return {"skipped": "no codex on PATH"}
    home = Path(tempfile.mkdtemp())
    (home / ".codex").mkdir()
    (home / ".codex" / "config.toml").write_text(f'''model = "stub"
model_provider = "stub"
approval_policy = "never"

[model_providers.stub]
name = "stub"
base_url = "{stub_url}/v1"
env_key = "STUB_KEY"
wire_api = "responses"

''')
    env = _clean_env(HOME=str(home), CODEX_HOME=str(home / ".codex"), GYMHUB_TOKEN=token, STUB_KEY="stub-no-key")
    # exactly what the attempt's page tells a Codex user to run (gymhub/board/static/envtasks.js)
    subprocess.run(["codex", "mcp", "add", "gymhub", "--url", url, "--bearer-token-env-var", "GYMHUB_TOKEN"],
                   stdin=subprocess.DEVNULL, capture_output=True, text=True, env=env, cwd=home, timeout=120, check=True)
    done = subprocess.run(["codex", "exec", "--skip-git-repo-check", "--sandbox", "read-only", *CODEX_FLAGS, prompt],
                          stdin=subprocess.DEVNULL, capture_output=True, text=True, env=env, cwd=home, timeout=1200)
    return _client_result(done)


# ---- solo: one open harness on an open model, a single task ---------------------------------------------

SOLO_PROMPT = ("Use only the gymhub tools: this GymHub task lives in a workspace behind them, not on this machine. Call task first, "
               "work with run, read_file and write_file, check your work, then call submit once.")  # envtasks.js ENV_PROMPT_SOLO


def solo(board: Board, report: dict, failures: list, skip: set, stub_url: str) -> None:
    out = report.setdefault("solo", {})
    base = f"{stub_url}/v1"  # "the model server": what a person types in the page's box
    for kind, seat in (("opencode", "opencode-v1"), ("opencode", "opencode-v2"), ("codex", "codex"), ("sdk", "sdk-openai")):
        if seat in skip or (kind == "opencode" and "opencode" in skip):
            continue
        started = time.monotonic()
        try:
            team = board.person.call("POST", "/api/env/entrants/quick", {"agents": [{"kind": kind, "model": "stub (open model)"}],
                                                                       "include_me": False})["entrant"]
            agent_id = next(m["id"] for m in team["members"] if m["kind"] == "agent")
            session = board.person.call("POST", "/api/env/sessions", {"gym": board.gym, "slug": board.slug, "entrant_id": team["entrant_id"],
                                                                     "where": "remote"})["session"]
            sid = session["session_id"]
            att = {"sid": sid, "entrant": team["entrant_id"]}
            token, url = board.token(att, agent_id), f"{board.base}/api/env/mcp/{sid}"
            if kind == "opencode":
                ran = _opencode(url, token, base, version="v1" if seat.endswith("v1") else "v2")
            elif kind == "codex":
                ran = _codex_open(url, token, base)
            else:
                ran = _sdk_open(url, token, base)
            session = board.finish(sid, timeout=180)  # the agent has exited: its submit is saved and checked by now
            result = session.get("result") or {}
            ran["result"] = {k: result.get(k) for k in ("status", "reward")}
            ran["submitted_by"] = (board.store.get("submissions", session.get("submission_id") or "-") or {}).get("submitted_by")
            if ran.get("exit") != 0 or result.get("reward") != 1 or ran["submitted_by"] != {"kind": "agent", "id": agent_id}:
                failures.append(f"solo {seat}: expected exit 0, reward 1 and submission by this agent; {json.dumps(ran)}")
        except Exception as exc:  # noqa: BLE001
            ran = {"error": f"{type(exc).__name__}: {exc}", "trace": traceback.format_exc()[-1200:]}
            failures.append(f"solo {seat}: {ran['error']}")
        ran["seconds"] = round(time.monotonic() - started, 1)
        out[seat] = ran


def _solo_snippets(kind: str, url: str, token: str, base: str, version: str = "v2") -> list:
    """Use the actual page generator, so real clients catch configuration drift."""
    script = r"""
const fs = require('node:fs'), vm = require('node:vm');
const ctx = vm.createContext({URL, document: {addEventListener() {}}, window: {addEventListener() {}}});
vm.runInContext(fs.readFileSync(process.argv[1], 'utf8'), ctx);
ctx.input = JSON.parse(fs.readFileSync(0, 'utf8'));
const snippets = vm.runInContext(`(() => {
  const setup = envSetupDefaults();
  setup.backend[input.kind] = 'custom'; setup.models.custom = 'stub';
  setup.endpoint = input.base; setup.tools = true; setup.responses = true; setup.version = input.version;
  return envConnectSnippets(input.kind, {...input, setup, prompt: ENV_PROMPT_SOLO});
})()`, ctx);
if (!snippets) throw new Error('Page rejected fixture setup');
process.stdout.write(JSON.stringify(snippets));
"""
    done = subprocess.run(["node", "-e", script, str(REPO / "gymhub/board/static/envtasks.js")],
                          input=json.dumps(dict(kind=kind, url=url, token=token, base=base, version=version)),
                          capture_output=True, text=True, timeout=15, check=True)
    return json.loads(done.stdout)


def _solo_command(snippets: list, program: str) -> list[str]:
    commands = [shlex.split(line) for caption, block in snippets if caption for line in block.splitlines()
                if line.startswith(program + " ")]
    commands = [args for args in commands if len(args) > 1 and args[1] != "mcp"]
    if len(commands) != 1:
        raise AssertionError(f"Expected one {program} launch command from the page")
    return commands[0]


def _client_result(done: subprocess.CompletedProcess) -> dict:
    # Model/tool transcripts can contain task solutions. Keep only execution evidence in CI reports.
    return {"exit": done.returncode, "stdout_bytes": len(done.stdout.encode()), "stderr_bytes": len(done.stderr.encode())}


def _opencode(url: str, token: str, base: str, version: str) -> dict:
    binary = os.environ.get("GYMHUB_OPENCODE_V2") if version == "v2" else shutil.which("opencode")
    if not binary:
        raise RuntimeError(f"OpenCode {version} is required for this matrix")
    snippets = _solo_snippets("opencode", url, token, base, version)
    config = json.loads(snippets[0][1])
    with tempfile.TemporaryDirectory(prefix=f"gymhub-solo-{version}-") as folder:
        root = Path(folder)
        for part in ("config", "data", "cache", "state", "work"):
            (root / part).mkdir(mode=0o700)
        env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "PWD": str(root / "work"),
               **{f"XDG_{name.upper()}_HOME": str(root / name) for name in ("config", "data", "cache", "state")},
               "GYMHUB_TOKEN": token, "MODEL_API_KEY": "stub-no-key", "OPENCODE_DISABLE_AUTOUPDATE": "1",
               "OPENCODE_DISABLE_SHARE": "1", "OPENCODE_CONFIG": str(root / "config.json")}
        if version == "v2":
            # Only automation controls differ from the page's provider/MCP settings.
            config.update({"update": "disable", "snapshots": False, "agents": {"title": {"disabled": True}},
                           "permissions": [{"action": "*", "resource": "*", "effect": "deny"},
                                           {"action": "gymhub_*", "resource": "*", "effect": "allow"}]})
            args = [binary, "run", "--standalone", "--model", "my-model/stub", SOLO_PROMPT]
        else:
            args = [binary, *_solo_command(snippets, "opencode")[1:]]
        (root / "config.json").write_text(json.dumps(config))
        done = subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True, text=True, env=env,
                              cwd=root / "work", timeout=900)
        return {"generation": version, **_client_result(done)}


def _codex_open(url: str, token: str, base: str) -> dict:
    if not shutil.which("codex"):
        return {"skipped": "no codex on PATH"}
    home = Path(tempfile.mkdtemp())
    (home / ".codex").mkdir()
    env = _clean_env(HOME=str(home), CODEX_HOME=str(home / ".codex"), GYMHUB_TOKEN=token, MODEL_API_KEY="stub-no-key")
    subprocess.run(["codex", "mcp", "add", "gymhub", "--url", url, "--bearer-token-env-var", "GYMHUB_TOKEN"],
                   stdin=subprocess.DEVNULL, capture_output=True, text=True, env=env, cwd=home, timeout=120, check=True)
    # the page's line for Codex on your own model server (exec: no terminal here)
    args = _solo_command(_solo_snippets("codex", url, token, base), "codex")
    done = subprocess.run(["codex", "exec", "--skip-git-repo-check", "--sandbox", "read-only", *args[1:]], stdin=subprocess.DEVNULL, capture_output=True, text=True, env=env, cwd=home,
                          timeout=1200)
    return _client_result(done)


def _sdk_open(url: str, token: str, base: str) -> dict:
    env = _clean_env(GYMHUB_TOKEN=token, OPENAI_API_KEY="stub-no-key", PYTHONPATH=str(REPO / "agents"))
    args = _solo_command(_solo_snippets("sdk", url, token, base), "python")
    done = subprocess.run([sys.executable, *args[1:], "--max-steps", "60"],
                          stdin=subprocess.DEVNULL, capture_output=True, text=True, env=env, timeout=1200)
    return _client_result(done)


# ---- swarm: one token, the reference orchestrator, no person ----------------------------------------


def swarm(board: Board, report: dict, failures: list, stub_url: str, seats: int) -> None:
    import anthropic

    from gymhub_agent import ClaudeModel, Connection, run_swarm

    att = board.attempt("Swarm", [f"agent-{n}" for n in range(1, seats + 1)], with_person=False)
    token = board.token(att, "*")
    conn = Connection(att["url"], token)
    info = conn.swarm()
    out = report.setdefault("swarm", {"seats": info})
    logs: list[str] = []
    finals = run_swarm(conn, lambda seat: ClaudeModel("claude-opus-5-5", client=anthropic.Anthropic(base_url=stub_url, api_key="stub-no-key")),
                       log=logs.append, poll_s=3, max_steps=300)
    out["finals"] = finals
    out["log_tail"] = logs[-20:]
    session = board.finish(att["sid"])
    result = session.get("result") or {}
    team = board.person.call("GET", f"/api/env/sessions/{att['sid']}/team")["team"]
    out["merges"] = [{k: m.get(k) for k in ("seq", "author", "card", "state")} for m in team["merges"]]
    out["result"] = {k: result.get(k) for k in ("status", "reward", "submitted_by")}
    if result.get("reward") != 1:
        failures.append(f"swarm: main did not pass: {out['result']} {finals}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", choices=("docker", "modal"), default="docker")
    parser.add_argument("--build", action="store_true", help="build the task image locally (docker host)")
    parser.add_argument("--gym", default="teams")
    parser.add_argument("--slug", default="inference_slo")
    parser.add_argument("--only", default="protocol,hybrid,swarm")
    parser.add_argument("--skip", default="", help="comma-separated: py-sdk,inspector,claude,codex,sdk-claude,sdk-openai,opencode,opencode-v1,opencode-v2")
    parser.add_argument("--swarm-seats", type=int, default=3)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    only, skip = set(args.only.split(",")), set(filter(None, args.skip.split(",")))
    report: dict = {"host": args.host, "task": f"{args.gym}/{args.slug}"}
    failures: list[str] = []
    board = Board(args.host, args.build, args.gym, args.slug)
    import stub_model
    from gymhub_agent.scripted import Policy

    if "solo" in only:  # a single task: read it, run its reference solution, submit
        from gymhub_agent.scripted import SoloPolicy

        fix = base64.b64encode((board.problem / "task" / "solution" / "solve.sh").read_bytes()).decode()
        stub_url, stop_stub = stub_model.serve(SoloPolicy(f"echo {fix} | base64 -d > /tmp/solve.sh && bash /tmp/solve.sh && echo solved",
                                                          wait_s=3))
    else:
        stub_url, stop_stub = stub_model.serve(Policy(board.fixes(), poll_s=2, wait_s=3))
    started = time.monotonic()
    try:
        if "protocol" in only:
            protocol(board, report, failures, skip)
        if "hybrid" in only:
            hybrid(board, report, failures, skip, stub_url)
        if "swarm" in only:
            swarm(board, report, failures, stub_url, args.swarm_seats)
        if "solo" in only:
            solo(board, report, failures, skip, stub_url)
    except Exception as exc:  # noqa: BLE001
        failures.append(f"{type(exc).__name__}: {exc}")
        report["trace"] = traceback.format_exc()[-2000:]
    finally:
        board.stop.set()
        time.sleep(1)
        board.cleanup()
        stop_stub()
    report["seconds"] = round(time.monotonic() - started, 1)
    report["stub_requests"] = {"count": len(stub_model.LOG), "no_gymhub_tools": [e for e in stub_model.LOG if e.get("gymhub_tools") == 0][:6],
                               "unknown": [e for e in stub_model.LOG if e.get("api") in ("unknown", "unsupported")][:6]}
    report["failures"] = failures
    text = json.dumps(report, indent=2, default=str)
    print(text)
    if args.out:
        args.out.write_text(text)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
