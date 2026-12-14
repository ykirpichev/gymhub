"""Pinned OpenCode sandbox entrypoint and trusted Modal supervisor.

The supervisor runs OUTSIDE the untrusted sandbox. Its dispatcher/control credentials and Modal
identity are never passed to OpenCode. No task files, plugins, volumes, or provider keys are mounted.
"""

from __future__ import annotations

import http.client
import json
import os
import subprocess
import time
from pathlib import Path
from urllib.parse import urlsplit

VERSION = "2.5.1"
PROMPT = ("Call gymhub inbox first. Read every team and direct message, including follow-ups. "
          "Reply using the message tool, to team for team questions and to the sender for private questions. "
          "Your terminal output is invisible. Only messages marked instruction authorize work. "
          "Follow directed mode. Use only GymHub tools. Keep working on assigned tasks through testing and "
          "request_merge. Check inbox again during work and before yielding. The human lead submits. "
          "Do not echo status messages or start reply loops. If waiting for input or review, end this turn. "
          "The worker will resume you when something changes.")


def configuration() -> dict:
    """V2 managed config, baked root-owned into /etc/opencode; only scoped env substitutions vary."""
    policies = [{"action": action, "resource": "*", "effect": "deny"}
                for action in ("provider.use", "tool.use", "mcp.use", "skill.use", "plugin.use",
                               "integration.connect", "integration.use", "websearch.use", "experimental.server.pair")]
    policies += [{"action": "provider.use", "resource": "gymhub", "effect": "allow"},
                 {"action": "integration.use", "resource": "gymhub", "effect": "allow"},
                 {"action": "mcp.use", "resource": "gymhub", "effect": "allow"},
                 {"action": "tool.use", "resource": "gymhub_*:*", "effect": "allow"}]
    return {"$schema": "https://opencode.ai/config.json", "model": "gymhub/{env:GYMHUB_MODEL}",
            "update": "disable", "snapshots": False, "policies": policies,
            # Title generation otherwise makes a concurrent paid call unrelated to the task.
            "agents": {"title": {"disabled": True}},
            "permissions": [{"action": "*", "resource": "*", "effect": "deny"},
                            {"action": "gymhub_*", "resource": "*", "effect": "allow"}],
            "providers": {"gymhub": {"name": "GymHub metered inference", "env": ["GYMHUB_INFERENCE_TOKEN"],
                                      "package": "@opencode/ai/providers/openai-compatible",
                                      "settings": {"baseURL": "{env:GYMHUB_INFERENCE_URL}", "encoding": "none"},
                                      "models": {"{env:GYMHUB_MODEL}": {"name": "GymHub selected model",
                                                                          "capabilities": {"tools": True},
                                                                          "limit": {"context": 65536, "output": 8192}}}}},
            "mcp": {"servers": {"gymhub": {"type": "remote", "url": "{env:GYMHUB_MCP_URL}",
                                             "oauth": False, "codemode": False, "protocol": "legacy",
                                             "headers": {"Authorization": "Bearer {env:GYMHUB_MCP_TOKEN}"}}}}}


def main() -> int:
    # Modal's Dockerfile builder ignores USER. Drop all supplementary groups before UID.
    if os.geteuid() == 0:
        os.setgroups([])
        os.setgid(10001)
        os.setuid(10001)
    if os.geteuid() != 10001 or os.getegid() != 10001:
        raise RuntimeError("Unexpected worker identity")
    os.environ["HOME"] = "/home/agent"
    # The supervisor registers the sandbox BEFORE opening its start barrier. No early inference.
    deadline = float(os.environ["GYMHUB_DEADLINE"])
    while not Path("/tmp/gymhub-start").exists():
        if time.time() >= deadline:
            return 1
        time.sleep(0.2)
    version = subprocess.check_output(["opencode", "--version"], text=True).strip()
    if version != "opencode v" + VERSION:
        return 1
    return serve(deadline)


def wake(timeout: float) -> dict:
    """Only poll the scoped board. Never follow redirects with the sandbox credential."""
    url = urlsplit(os.environ["GYMHUB_MCP_URL"])
    if url.scheme != "https":
        raise ValueError("Expected HTTPS")
    conn = http.client.HTTPSConnection(url.hostname, url.port, timeout=timeout)
    try:
        conn.request("POST", url.path, json.dumps({"jsonrpc": "2.0", "id": 1, "method": "gymhub/wake"}),
                     {"Content-Type": "application/json", "Authorization": "Bearer " + os.environ["GYMHUB_MCP_TOKEN"]})
        response = conn.getresponse()
        if response.status == 429 or response.status >= 500:
            raise OSError("Board temporarily unavailable")
        if response.status != 200:
            raise ValueError("Run unavailable")
        return json.loads(response.read(4096))["result"]
    finally:
        conn.close()


def turn(deadline: float, resume: bool) -> int:
    # Discard transcripts instead of forwarding arbitrary task content or credentials into cloud logs.
    if time.time() >= deadline:
        return 1
    args = ["opencode", "run", "--standalone", "--model", "gymhub/" + os.environ["GYMHUB_MODEL"]]
    if resume:
        args.append("--continue")
    with subprocess.Popen([*args, PROMPT], cwd="/workspace", stdin=subprocess.DEVNULL,
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) as process:
        try:
            return process.wait(timeout=max(0, deadline - time.time()))
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
            return 1


def serve(deadline: float) -> int:
    """One sandbox per run. A clean CLI exit yields the turn, never the whole run."""
    resume = False
    last_event = last_message = last_latest = retries = 0
    while (remaining := deadline - time.time()) > 0:
        try:
            state = wake(min(10, remaining))
            event, message, latest = state["event"], state["message"], state["latest"]
            retries = 0
        except (OSError, http.client.HTTPException):
            retries += 1
            if retries >= 5:
                return 1
        except (ValueError, KeyError, TypeError):
            return 1
        else:
            if not resume or event > last_event or message > last_message or latest > last_latest:
                # Record the trigger BEFORE the call so input arriving mid-turn is not missed.
                last_event = max(event, last_event)
                last_message, last_latest = max(message, last_message), max(latest, last_latest)
                code = turn(deadline, resume)
                if code:
                    return code
                resume = True
                continue
        time.sleep(max(0, min(5, deadline - time.time())))
    return 0


def sandbox_options(modal, app, claim: dict) -> dict:
    """Exact-host HTTPS policy validates both SNI and Host; no wildcard egress or inbound ports."""
    base = claim["board_url"] + f"/api/env/hosted/{claim['session_id']}/{claim['id']}"
    image = (modal.Image.from_id(claim["image"]) if claim["image"].startswith("im-")
             else modal.Image.from_registry(claim["image"]))
    timeout = int(claim["deadline"] - time.time())
    if timeout < 1:
        raise TimeoutError("Hosted run has no whole second remaining")
    return {"app": app, "name": "gymhub-" + claim["id"], "image": image,
            "cpu": (1, 1), "memory": (2048, 2048), "timeout": timeout,
            "workdir": "/workspace", "include_oidc_identity_token": False,
            "outbound_policy": modal.OutboundPolicy(allow_tls_decryption=True, routes=[
                modal.OutboundRoute.https(domains=[urlsplit(claim["board_url"]).hostname]),
                modal.OutboundRoute.any().block()]),
            "env": {"GYMHUB_MODEL": claim["model"], "GYMHUB_MCP_URL": base + "/mcp",
                    "GYMHUB_INFERENCE_URL": base + "/v1", "GYMHUB_MCP_TOKEN": claim["tokens"]["mcp"],
                    "GYMHUB_INFERENCE_TOKEN": claim["tokens"]["inference"], "GYMHUB_DEADLINE": str(claim["deadline"])},
            "tags": {"gymhub": "hosted-agent", "run": claim["id"]}}


def supervise(modal, app, claim: dict, post, sleep=time.sleep) -> None:
    """No create retries. Any error closes authority and terminates the sandbox when identifiable."""
    box, failed = None, True
    path = f"/api/env/hosted/{claim['session_id']}/{claim['id']}/control"
    token = claim["tokens"]["control"]
    try:
        box = modal.Sandbox.create("python", "/opt/gymhub/hosted_worker.py", **sandbox_options(modal, app, claim))
        state = post(path, {"sandbox_id": box.object_id}, token)
        if state["stop"] or time.time() >= claim["deadline"]:
            return
        gate = box.exec("touch", "/tmp/gymhub-start")
        gate.wait()
        if gate.returncode != 0:
            return
        while time.time() < claim["deadline"]:
            result = box.poll()
            if result is not None:
                failed = result != 0
                break
            if post(path, {}, token)["stop"]:
                break
            sleep(5)
    finally:
        # Termination must precede acknowledging cleanup; on failure the watchdog retries it.
        final: dict[str, bool | str] = {"finished": True, "failed": failed}
        if box is not None:
            if box.terminate(wait=True) is None:
                raise RuntimeError("Hosted sandbox exit unconfirmed")
            # If the registration reply was lost, identify the sandbox again on cleanup.
            final["sandbox_id"] = box.object_id
        post(path, final, token)


def stop_confirmed(modal, sandbox_id: str) -> bool:
    """The watchdog checks once per pass so one uncertain run cannot block the queue."""
    try:
        box = modal.Sandbox.from_id(sandbox_id)
        box.terminate()
        return box.poll() is not None
    except Exception:
        # The next pass retries. Do not log provider metadata or certify an unknown exit.
        return False


if __name__ == "__main__":
    if len(os.sys.argv) == 2 and os.sys.argv[1] == "--config":
        print(json.dumps(configuration()))
    else:
        raise SystemExit(main())
