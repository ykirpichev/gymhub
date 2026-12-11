"""A small MCP client for one GymHub team attempt ("Streamable HTTP", the transport GymHub speaks).

Standard library only, so the whole SDK can be copied into any project. It sends one JSON-RPC message
per POST and reads either a JSON reply or a short SSE stream (both are allowed by the protocol), and it
keeps the `Mcp-Session-Id` a server may hand out.

    conn = Connection(url, token)            # url: the attempt's MCP link; token: ga_... from its page
    hello = conn.initialize()                # server instructions, protocol version
    text, failed = conn.call("inbox")        # any tool by name
    seat = conn.seat("worker-2")             # a swarm link: the same connection, speaking as one seat
"""

from __future__ import annotations

import itertools
import json
import threading
import time
import urllib.error
import urllib.request

PROTOCOL = "2025-06-18"


class McpError(RuntimeError):
    """The server answered with a JSON-RPC error, or not at all."""


class Connection:
    def __init__(self, url: str, token: str, seat: str = "", timeout: float = 720, client: str = "gymhub-agent", transport=None,
                 retries: int = 6, sleep=time.sleep):
        self.url, self.token, self.as_seat, self.timeout, self.client = url.rstrip("/"), token, seat, timeout, client
        self.retries, self.sleep = retries, sleep
        self.transport = transport or _urllib  # (url, headers, body, timeout) -> (status, headers, body): swap it in tests
        self.session_id = ""
        self.hello: dict = {}
        self._ids = itertools.count(1)
        self._lock = threading.Lock()

    # ---- the protocol ------------------------------------------------------------------------------
    def _post(self, message: dict):
        head = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream",
                "Authorization": f"Bearer {self.token}", "MCP-Protocol-Version": self.hello.get("protocolVersion", PROTOCOL)}
        if self.session_id:
            head["Mcp-Session-Id"] = self.session_id
        body = json.dumps(message).encode()
        for attempt in range(self.retries + 1):  # the board limits calls per minute: wait, then try again
            status, headers, raw = self.transport(self.url, head, body, self.timeout)
            if status not in (429, 502, 503) or attempt == self.retries:
                break
            told = {k.lower(): v for k, v in headers.items()}.get("retry-after", "")
            wait = float(told) if told.replace(".", "", 1).isdigit() else min(60.0, 5.0 * 2 ** attempt)
            if wait > 120:  # the board is resting for hours (its daily limits): say so instead of waiting
                break
            self.sleep(wait)
        if status >= 400:
            hint = " (the token is wrong or expired: press Connect again on the attempt's page)" if status in (401, 403) else ""
            hint = hint or (" (too many calls: wait a little between inbox polls)" if status == 429 else "")
            raise McpError(f"HTTP {status}{hint}: {raw.decode('utf-8', 'replace')[:500]}")
        lower = {k.lower(): v for k, v in headers.items()}
        self.session_id = lower.get("mcp-session-id") or self.session_id
        body, kind = raw.decode("utf-8", "replace"), lower.get("content-type", "")
        if "id" not in message or not body.strip():
            return None
        if "text/event-stream" in kind:  # the reply is the `data:` of the event that answers our id
            for event in body.split("\n\n"):
                data = "\n".join(line[5:].strip() for line in event.splitlines() if line.startswith("data:"))
                if data:
                    parsed = json.loads(data)
                    if parsed.get("id") == message["id"]:
                        return parsed
            raise McpError("the event stream ended without an answer")
        return json.loads(body)

    def request(self, method: str, params: dict | None = None) -> dict:
        reply = self._post({"jsonrpc": "2.0", "id": next(self._ids), "method": method, "params": params or {}})
        if not isinstance(reply, dict):
            raise McpError(f"no answer to {method}")
        if reply.get("error"):
            raise McpError(f"{method}: {reply['error'].get('message')}")
        return reply.get("result") or {}

    def notify(self, method: str, params: dict | None = None) -> None:
        self._post({"jsonrpc": "2.0", "method": method, **({"params": params} if params else {})})

    def initialize(self) -> dict:
        with self._lock:
            if not self.hello:
                self.hello = self.request("initialize", {"protocolVersion": PROTOCOL, "capabilities": {},
                                                         "clientInfo": {"name": self.client, "version": "1"}})
                self.notify("notifications/initialized")
        return self.hello

    @property
    def instructions(self) -> str:
        return str(self.initialize().get("instructions") or "")

    def tools(self) -> list[dict]:
        """The tools as the server lists them: [{"name", "description", "inputSchema"}]."""
        self.initialize()
        return list(self.request("tools/list").get("tools") or [])

    def call(self, name: str, args: dict | None = None, **more) -> tuple[str, bool]:
        """One tool call -> (text, failed). A failed call is a normal answer (the text says why)."""
        self.initialize()
        args = {**(args or {}), **more}
        if self.as_seat:
            args.setdefault("as", self.as_seat)
        result = self.request("tools/call", {"name": name, "arguments": args})
        text = "\n".join(part.get("text", "") for part in result.get("content") or [] if part.get("type") == "text")
        return text, bool(result.get("isError"))

    # ---- conveniences ------------------------------------------------------------------------------
    def seat(self, seat: str) -> "Connection":
        """The same link speaking as one seat of a swarm (the `as` argument on every call)."""
        other = Connection(self.url, self.token, seat, self.timeout, self.client, self.transport, self.retries, self.sleep)
        other.hello, other.session_id = self.hello, self.session_id
        return other

    def solo(self) -> bool:
        """A single-agent attempt (a task without team parts): tools `task`, `run`, `read_file`, `write_file`, `submit`."""
        return bool(((self.initialize().get("_meta") or {}).get("gymhub") or {}).get("solo"))

    def swarm(self) -> dict:
        """For a swarm link: {"seats": [...], "lead": seat} (from the server's hello)."""
        meta = (self.initialize().get("_meta") or {}).get("gymhub") or {}
        return {"seats": list(meta.get("seats") or []), "lead": str(meta.get("lead") or ""), "you": str(meta.get("you") or "")}


def _urllib(url: str, headers: dict, body: bytes, timeout: float):
    request = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as reply:
            return reply.status, dict(reply.headers.items()), reply.read()
    except urllib.error.HTTPError as exc:
        return exc.code, dict(exc.headers.items()), exc.read()
    except (urllib.error.URLError, TimeoutError) as exc:
        raise McpError(f"cannot reach {url}: {exc}") from None


def data(text: str):
    """The JSON part of a tool's answer (GymHub puts a one-line note on teammates' text above it), or None."""
    start = text.find("{")
    if start < 0:
        return None
    try:
        return json.loads(text[start:])
    except ValueError:
        return None
