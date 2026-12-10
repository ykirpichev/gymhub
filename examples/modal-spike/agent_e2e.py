"""M2 end to end: an agent solves a task in a browser workspace on Modal, through the agent API only.

Runs a real board (local, SQLite) with the real Modal task host (gymhub/envtasks/modalhost.py, in a
thread, against the board's worker API) and a scripted agent that uses only what an agent gets: a team
agent token (ga_...) and the HTTP API of docs/design/stateful-tasks/agent-api.md:

  1. whoami, the task page, POST /api/env/sessions {where: "remote"}; poll until ready
  2. the terminal over ttyd's websocket: look around, write the fix, run the task's own check
  3. POST .../submit (no body): the host saves the workspace, a fresh sandbox runs the hidden tests
  4. poll for the verdict; then a second session submitted untouched must score 0

The agent is scripted (it types the task's reference fix): this checks the platform path an agent
takes, not an agent's skill. Needs MODAL_TOKEN_ID/SECRET and GYMHUB_TTYD; gyms/ fetched.

    python examples/modal-spike/agent_e2e.py --gym terminal --slug log_report --out agent.json
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import json
import os
import socket
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))


BOARD_READY_SEC = 30
WORKSPACE_READY_SEC = 300
VERDICT_SEC = 600
TERMINAL_TOTAL_SEC = 180
TERMINAL_MARKER_SEC = 60
TERMINAL_FRAME_BYTES = 64 * 1024
TERMINAL_TOTAL_BYTES = 4 * 1024 * 1024
HTTP_RESPONSE_BYTES = 4 * 1024 * 1024


def wait_until(probe, *, timeout, label, interval=0.5, clock=time.monotonic, sleep=time.sleep):
    """Cooperative polling bound. A synchronous probe must bound its own I/O.

    Reject late success too; never start another probe once the deadline has passed.
    """
    deadline = clock() + timeout
    while True:
        remaining = deadline - clock()
        if remaining <= 0:
            raise TimeoutError(f"{label} timed out")
        value = probe()
        remaining = deadline - clock()
        if remaining <= 0:
            raise TimeoutError(f"{label} timed out")
        if value:
            return value
        sleep(min(interval, remaining))


def wait_session(client, sid, *, verdict=False):
    def probe():
        session = client.call("GET", f"/api/env/sessions/{sid}")["session"]
        done = (session.get("result") or session["state"] in ("failed", "expired", "cancelled")) if verdict else (
            session["state"] not in ("queued", "provisioning"))
        return session if done else None
    return wait_until(probe, timeout=VERDICT_SEC if verdict else WORKSPACE_READY_SEC,
                      label="session verdict" if verdict else "session readiness")


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Http:
    def __init__(self, base: str, token: str = "", stop=None):
        self.base, self.token, self.stop = base, token, stop

    def call(self, method: str, path: str, body=None, headers: dict | None = None, raw: bytes | None = None):
        if self.stop is not None and self.stop.is_set():
            raise RuntimeError("scripted actor stopped")
        data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
        head = {"X-Gymhub": "1", "Content-Type": "application/json", **(headers or {})}
        if self.token:
            head["Authorization"] = f"Bearer {self.token}"
        request = urllib.request.Request(self.base + path, data=data, method=method, headers=head)
        try:
            with urllib.request.urlopen(request, timeout=60) as reply:
                data = reply.read(HTTP_RESPONSE_BYTES + 1)
                if len(data) > HTTP_RESPONSE_BYTES:
                    raise RuntimeError("board response exceeds limit")
                return json.loads(data or b"{}")
        except urllib.error.HTTPError as exc:
            raise RuntimeError(f"{method} {path}: {exc.code} {exc.read(300).decode(errors='replace')}") from None


def finish_actors(workers, stop, *, timeout=60, clock=time.monotonic):
    """One join allowance; never proceed to submission while an actor remains active."""
    deadline = clock() + timeout
    for worker in workers:
        worker.join(timeout=max(0, deadline - clock()))
    if any(worker.is_alive() for worker in workers):
        stop.set()
        raise TimeoutError("scripted agents did not finish")


async def type_lines(url: str, lines: list[str]) -> str:
    """Bound connection, sends and receives; compatible with the project's Python 3.10 floor."""
    return await asyncio.wait_for(_type_lines(url, lines), timeout=TERMINAL_TOTAL_SEC)


async def _type_lines(url: str, lines: list[str]) -> str:
    import websockets

    out: list[str] = []
    received = 0
    total_deadline = time.monotonic() + TERMINAL_TOTAL_SEC
    async with websockets.connect(url.replace("https://", "wss://").rstrip("/") + "/ws", subprotocols=["tty"],
                                  open_timeout=20, close_timeout=5, max_size=TERMINAL_FRAME_BYTES,
                                  max_queue=16) as ws:
        await ws.send(json.dumps({"AuthToken": "", "columns": 160, "rows": 40}))

        async def until(marker: str) -> None:
            nonlocal received
            deadline = min(total_deadline, time.monotonic() + TERMINAL_MARKER_SEC)
            tail = ""
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError("terminal marker timed out")
                message = await asyncio.wait_for(ws.recv(), timeout=remaining)
                if time.monotonic() >= deadline:
                    raise TimeoutError("terminal marker timed out")
                data = message if isinstance(message, (bytes, bytearray)) else message.encode()
                received += len(data)  # Control frames also consume the bounded read allowance.
                if received > TERMINAL_TOTAL_BYTES:
                    raise RuntimeError("terminal output exceeds limit")
                if data[:1] == b"0":
                    chunk = data[1:].decode(errors="replace")
                    out.append(chunk)
                    combined = tail + chunk
                    if (marker and marker in combined) or (not marker and chunk):
                        return
                    tail = combined[-len(marker):] if marker else ""

        await until("")
        for n, line in enumerate(lines):
            await ws.send(("0" + f"{line}; echo DONE{n}-$(({n}+1000))\r").encode())
            await until(f"DONE{n}-{n + 1000}")
    return "".join(out)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gym", default="terminal")
    parser.add_argument("--slug", default="log_report")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    report: dict = {"task": f"{args.gym}/{args.slug}"}
    failures: list[str] = []
    workdir = Path(tempfile.mkdtemp())
    os.environ.update(GYMHUB_STORE=f"sqlite:{workdir / 'board.db'}", GYMHUB_AUTH="dev", GYMHUB_ENV_TASKS="1",
                      GYMHUB_SEED_COURSES="0", GYMHUB_ADMIN_EMAILS="local-dev", GYMHUB_MODAL_APP=os.environ.get("GYMHUB_MODAL_APP", "gymhub-m2-spike"))

    import uvicorn

    from gymhub import packages
    from gymhub.board import app as board
    from gymhub.envtasks import catalog, modalhost
    from gymhub.runner.backends import ApiBackend

    gym_dir = REPO / "gyms" / args.gym
    catalog.publish(board.store, packages.load(gym_dir))
    # GYMHUB_AUTH=dev has no users documents; an agent token checks that its team's owner is active.
    board.store.set("users", "local-dev", {"email": "local-dev", "name": "Local dev", "role": "admin", "status": "active"})
    port = free_port()
    server = uvicorn.Server(uvicorn.Config(board.app, host="127.0.0.1", port=port, log_level="warning"))
    threading.Thread(target=server.run, daemon=True).start()
    base = f"http://127.0.0.1:{port}"
    wait_until(lambda: server.started, timeout=BOARD_READY_SEC, label="board startup", interval=0.1)

    admin = Http(base)  # GYMHUB_AUTH=dev: the board's admin, who owns the team and the task host
    worker_token = admin.call("POST", "/api/workers", {"name": "modal"})["token"]
    team = admin.call("POST", "/api/env/entrants", {"name": "E2E agents", "include_me": False,
                                                    "agents": [{"name": "scripted", "model": "none", "harness": "agent_e2e.py"}]})["entrant"]
    agent_id = next(m["id"] for m in team["members"] if m["kind"] == "agent")
    agent = Http(base, admin.call("POST", f"/api/env/entrants/{team['entrant_id']}/agent-tokens",
                                  {"agent_id": agent_id, "name": "e2e"})["token"]["token"])

    stop = threading.Event()
    live: dict = {}

    def host() -> None:  # the Modal task host, as deployed, but in this process
        while not stop.is_set():
            modalhost.serve(ApiBackend(base, worker_token), REPO / "gyms", name="modal", idle_s=5, live=live,
                            log=lambda line: print("host:", line))

    threading.Thread(target=host, daemon=True).start()
    time.sleep(2)

    def attempt(lines: list[str], label: str) -> dict:
        started = time.monotonic()
        session = agent.call("POST", "/api/env/sessions", {"gym": args.gym, "slug": args.slug, "where": "remote"})["session"]
        sid = session["session_id"]
        session = wait_session(agent, sid)
        ready_s = round(time.monotonic() - started, 1)
        if session["state"] != "ready":
            raise RuntimeError(f"{label}: session {session['state']}: {session.get('error')}")
        printed = asyncio.run(type_lines(session["terminal_url"], lines)) if lines else ""
        submitted = time.monotonic()
        agent.call("POST", f"/api/env/sessions/{sid}/submit", raw=b"",
                   headers={"Idempotency-Key": f"e2e-{label}", "X-Agent-Cost-Usd": "0"})
        session = wait_session(agent, sid, verdict=True)
        return {"ready_s": ready_s, "submit_to_verdict_s": round(time.monotonic() - submitted, 1),
                "state": session["state"], "result": session.get("result"), "terminal_link_hidden": not session.get("terminal_url"),
                "terminal_tail": printed[-600:]}

    try:
        whoami = agent.call("GET", "/api/env/whoami")
        report["whoami"] = {"kind": whoami.get("kind"), "team": whoami.get("team")}
        page = agent.call("GET", f"/api/env/tasks/{args.gym}/{args.slug}")
        report["remote_available"] = page["remote"]["available"]
        solve = (gym_dir / "problems" / args.slug / "task" / "solution" / "solve.sh").read_bytes()
        fix = [
            "cd /app && ls",
            "head -n 3 sample.log",
            f"echo {base64.b64encode(solve).decode()} | base64 -d > /tmp/fix.sh && bash /tmp/fix.sh",
            "bash check.sh 2>&1 | tail -n 3",
        ]
        report["solved"] = attempt(fix, "solved")
        report["untouched"] = attempt([], "untouched")
        solved, untouched = report["solved"]["result"] or {}, report["untouched"]["result"] or {}
        if solved.get("status") != "passed" or solved.get("reward") != 1:
            failures.append(f"the fixed workspace did not pass: {solved}")
        if untouched.get("status") != "failed" or untouched.get("reward") != 0:
            failures.append(f"the untouched workspace did not fail with 0: {untouched}")
        if solved.get("tier") != "trusted_worker":
            failures.append(f"tier {solved.get('tier')}")
        if live:
            failures.append(f"sandboxes still open: {list(live)}")
        # The host reports every sandbox it ran (two workspaces, two verifications): the daily estimate.
        from gymhub.envtasks import spend

        today = board.store.get("modal_spend", spend.day()) or {}
        report["modal_spend"] = {"usd": today.get("usd"), "by_kind": today.get("by_kind")}
        kinds = today.get("by_kind") or {}
        if (kinds.get("session") or {}).get("count") != 2 or (kinds.get("verify") or {}).get("count") != 2:
            failures.append(f"sandbox usage not reported: {kinds}")
    except Exception as exc:  # noqa: BLE001
        failures.append(f"{type(exc).__name__}: {exc}")
    finally:
        stop.set()
        server.should_exit = True
        import modal

        for info in list(live.values()):
            try:
                modal.Sandbox.from_id(info["sandbox_id"]).terminate()
            except Exception:  # noqa: BLE001
                pass
    report["failures"] = failures
    text = json.dumps(report, indent=2)
    print(text)
    if args.out:
        args.out.write_text(text)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
