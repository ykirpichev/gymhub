"""Exercise session failures against an isolated SQLite board and real Docker task host.

Run from the repository root after gymhub.gymsfetch. No Modal mode or model calls.
The only injected faults are a past board deadline and one failed workspace save.
"""
from __future__ import annotations

import json
import time
from http.client import HTTPConnection
from unittest.mock import patch
from urllib.parse import urlsplit

import dockermodal
from check import Board
from agent_e2e import wait_until  # check adds the modal-spike examples to the path


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def scenario(board, case):
    call = board.person.call
    team = call("POST", "/api/env/entrants/quick", {"agents": [{"kind": "other"}], "include_me": False})["entrant"]
    agent = next(m["id"] for m in team["members"] if m["kind"] == "agent")
    entrant = team["entrant_id"]
    sid = call("POST", "/api/env/sessions", {"gym": board.gym, "slug": board.slug, "entrant_id": entrant,
                                             "where": "remote"})["session"]["session_id"]
    path = f"/api/env/sessions/{sid}"

    def view():
        return call("GET", path)["session"]

    wait_until(lambda: view()["state"] not in ("queued", "provisioning"), label="workspace start", timeout=300)
    require(view()["state"] == "ready", "workspace not ready")
    cid = board.store.get("sessions", sid)["sandbox_id"]
    require(dockermodal.inventory() == {cid}, "expected exactly this workspace before fault injection")
    token = call("POST", f"/api/env/entrants/{entrant}/agent-tokens", {"agent_id": agent, "session_id": sid})["token"]

    def tool(name="run", *, denied=False, closed=False):
        args = {"command": "printf ready"} if name == "run" else {}
        # Inspect the HTTP status directly. Never forward a session token through a proxy or redirect.
        connection = HTTPConnection("127.0.0.1", urlsplit(board.base).port, timeout=30)
        try:
            body = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": args}}
            connection.request("POST", f"/api/env/mcp/{sid}", json.dumps(body), headers={
                "Authorization": "Bearer " + token["token"], "Content-Type": "application/json",
                "Accept": "application/json, text/event-stream"})
            reply = connection.getresponse()
            if denied:
                require(reply.status == 401, "revoked token was not rejected")
                return
            require(reply.status == 200, "unexpected tool HTTP status")
            result = json.loads(reply.read(65536))["result"]
        finally:
            connection.close()
        message = result["content"][0]["text"]
        if closed:
            require(result["isError"] and "attempt is over" in message, "terminal session still accessible")
        else:
            require(not result["isError"] and ("exit 0\nready" in message if name == "run" else "Submitted" in message),
                    "expected successful workspace operation")

    tool()
    if case == "revoke-cancel":
        call("DELETE", "/api/env/agent-tokens/" + token["id"])
        tool(denied=True)
        require(dockermodal.inventory() == {cid}, "revocation unexpectedly destroyed the owner's workspace")
        for _ in range(2):
            require(call("POST", path + "/cancel", {})["session"]["state"] == "cancelled", "cancel was not idempotent")
    elif case == "deadline":
        board.store.set("sessions", sid, {"deadline": time.time() - 1}, merge=True)
        tool(closed=True)
        require(view()["state"] == "expired", "board failed to expire the session")
    elif case == "retry":
        from gymhub.envtasks import modalhost

        with patch.object(modalhost, "save_workspace", side_effect=modalhost.ModalError("injected save failure")) as save:
            tool("submit")
            wait_until(lambda: "injected save failure" in (view().get("submit_error") or ""), label="failed save", timeout=60)
            require(save.call_count == 1, "unexpected extra save")
        require(not board.store.where("submissions", "session_id", sid), "failed save published a submission")
        require(dockermodal.inventory() == {cid}, "failed save lost the workspace")
        tool()
        tool("submit")
        result = board.finish(sid, timeout=180).get("result") or {}
        require(result.get("status") == "failed" and result.get("reward") == 0, "expected untouched control verdict")
        require(len(board.store.where("submissions", "session_id", sid)) == 1, "retry must publish exactly one submission")
        jobs = [job for _, job in board.store.where("jobs", "session_id", sid)]
        require(sum(job["action"] == "session_snapshot" for job in jobs) == 2, "expected a single retry")
        require(sum(job["action"] == "verify_env" for job in jobs) == 1, "expected a single verification")
        tool(closed=True)
    else:
        raise ValueError("unknown lifecycle case")

    # Check before fallback cleanup so a broken stop job cannot pass the test.
    wait_until(lambda: not board.live and not dockermodal.inventory(), label="host and Docker teardown", timeout=60)
    print(f"{case} passed, host and Docker inventories empty", flush=True)


def main():
    board = Board("docker", False, "terminal", "fix_rate_limiter")
    try:
        for case in ("revoke-cancel", "deadline", "retry"):
            scenario(board, case)
    finally:
        board.stop.set()
        board.cleanup()
        board.server.should_exit = True


if __name__ == "__main__":
    main()
