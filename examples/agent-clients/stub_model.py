"""A stub model server: answers like Anthropic's Messages API and OpenAI's Chat Completions and Responses
APIs, but every answer comes from a scripted policy (gymhub_agent.scripted.Policy) instead of a model.

Real agent programs (Claude Code with ANTHROPIC_BASE_URL, Codex with a custom model provider, the
reference agent's Claude and OpenAI adapters) then run their real MCP clients against a GymHub
attempt with no model key and no spend. The policy sees only the gymhub tool calls in the
conversation it is sent, so the server keeps no state between requests.

    server = serve(Policy(fixes={...}))      # -> (base_url, stop)
"""

from __future__ import annotations

import itertools
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

LOG: list[dict] = []  # one line per request, for the report
_ids = itertools.count(1)


def _base(name: str) -> str:
    """A tool's own name, whatever prefix the harness gives MCP tools (mcp__gymhub__x, gymhub__x, gymhub_x)."""
    base = str(name or "").split("__")[-1]
    return base.removeprefix("gymhub_") if base.startswith("gymhub_") else base


def _text_of(content) -> str:
    """A tool result's text, whatever shape the harness sent it in."""
    if isinstance(content, str):
        try:
            parsed = json.loads(content)
        except ValueError:
            return content
        if isinstance(parsed, (list, dict)):
            return _text_of(parsed)
        return content
    if isinstance(content, dict):
        if "content" in content:
            return _text_of(content["content"])
        if "output" in content:
            return _text_of(content["output"])
        return str(content.get("text") or "")
    if isinstance(content, list):  # Codex adds a first part "Wall time: 0.02 seconds\nOutput:" of its own
        content = [part for part in content if not (isinstance(part, dict) and str(part.get("text", "")).startswith("Wall time:"))]
        return "\n".join(_text_of(part) if not isinstance(part, dict) or "text" not in part else str(part["text"]) for part in content)
    return str(content or "")


def _error_of(content, flag=False) -> bool:
    if flag:
        return True
    if isinstance(content, str):
        try:
            content = json.loads(content)
        except ValueError:
            return False
    return bool(isinstance(content, dict) and (content.get("isError") or content.get("is_error")))


# ---- each API's conversation -> the policy's history ----------------------------------------------------


def history_anthropic(messages: list) -> list[dict]:
    calls, out = {}, []
    for message in messages:
        content = message.get("content")
        if not isinstance(content, list):
            continue
        for block in content:
            if block.get("type") == "tool_use":
                calls[block["id"]] = (block["name"], block.get("input") or {})
            elif block.get("type") == "tool_result" and block.get("tool_use_id") in calls:
                name, args = calls[block["tool_use_id"]]
                out.append({"name": _base(name), "args": args, "text": _text_of(block.get("content")),
                            "error": _error_of(block.get("content"), block.get("is_error"))})
    return out


def history_chat(messages: list) -> list[dict]:
    calls, out = {}, []
    for message in messages:
        for call in message.get("tool_calls") or []:
            calls[call["id"]] = (call["function"]["name"], json.loads(call["function"].get("arguments") or "{}"))
        if message.get("role") == "tool" and message.get("tool_call_id") in calls:
            name, args = calls[message["tool_call_id"]]
            text = _text_of(message.get("content"))
            out.append({"name": _base(name), "args": args, "text": text.removeprefix("ERROR: "), "error": text.startswith("ERROR: ")})
    return out


def history_responses(items: list) -> list[dict]:
    calls, out = {}, []
    for item in items if isinstance(items, list) else []:
        if item.get("type") in ("function_call", "custom_tool_call"):
            name = item.get("name") or ""
            if item.get("namespace"):
                name = f"{item['namespace']}__{name}"
            try:
                args = json.loads(item.get("arguments") or item.get("input") or "{}")
            except ValueError:
                args = {}
            calls[item.get("call_id")] = (name, args)
        elif item.get("type") in ("function_call_output", "custom_tool_call_output") and item.get("call_id") in calls:
            name, args = calls[item["call_id"]]
            out.append({"name": _base(name), "args": args, "text": _text_of(item.get("output")), "error": _error_of(item.get("output"))})
    return out


def _tool_names(tools: list) -> list[str]:
    names = []
    for tool in tools or []:
        if tool.get("type") == "namespace":  # a group of tools (one MCP server)
            names += [f"{tool.get('name')}__{t.get('name')}" for t in tool.get("tools") or []]
        else:
            names.append(tool.get("name") or (tool.get("function") or {}).get("name") or "")
    return [n for n in names if n]


class Stub:
    def __init__(self, policy, fixes_by_seat=None):
        self.policy = policy

    def decide(self, api: str, tools: list, history: list[dict]):
        names = _tool_names(tools)
        gym = {_base(n): n for n in names if "gymhub" in n.lower() or _base(n) in ("inbox", "take_card", "request_merge", "task", "submit")}
        if "inbox" not in gym and "submit" not in gym:  # a team attempt has `inbox`, a single task `submit`  # a side request of the harness (a title, a summary...), or tools not loaded
            LOG.append({"api": api, "tools": len(names), "gymhub_tools": 0, "sample": names[:8]})
            return ("text", "OK.", {})
        kind, name, args = self.policy.next(history)
        LOG.append({"api": api, "step": len(history), "do": kind, "tool": name if kind == "call" else "", "args": args if kind == "call" else {}})
        if kind == "call":
            full = gym.get(name, name)
            if "__" in full and any(t.get("type") == "namespace" for t in tools or []):  # Responses namespaces: name inside it
                ns, _, short = full.rpartition("__")
                return ("call", full, args) if not short else ("call", full, args)
            return ("call", full, args)
        return ("text", name, {})


# ---- the wire formats ---------------------------------------------------------------------------------


def _sse(handler, events: list[tuple[str, dict]]) -> None:
    handler.send_response(200)
    handler.send_header("Content-Type", "text/event-stream")
    handler.send_header("Cache-Control", "no-cache")
    handler.end_headers()
    for name, data in events:
        line = (f"event: {name}\n" if name else "") + f"data: {json.dumps(data)}\n\n"
        handler.wfile.write(line.encode())
    handler.wfile.flush()


def _json(handler, body: dict, code: int = 200) -> None:
    data = json.dumps(body).encode()
    handler.send_response(code)
    handler.send_header("Content-Type", "application/json")
    handler.send_header("Content-Length", str(len(data)))
    handler.end_headers()
    handler.wfile.write(data)


def anthropic_reply(handler, body: dict, decision) -> None:
    kind, value, args = decision
    mid, model = f"msg_stub{next(_ids)}", body.get("model", "stub")
    usage = {"input_tokens": 100, "output_tokens": 20, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0}
    if kind == "call":
        block = {"type": "tool_use", "id": f"toolu_stub{next(_ids)}", "name": value, "input": args}
        stop = "tool_use"
    else:
        block, stop = {"type": "text", "text": value}, "end_turn"
    if not body.get("stream"):
        return _json(handler, {"id": mid, "type": "message", "role": "assistant", "model": model, "content": [block],
                               "stop_reason": stop, "stop_sequence": None, "usage": usage})
    start = dict(block, input={}) if kind == "call" else dict(block, text="")
    delta = {"type": "input_json_delta", "partial_json": json.dumps(args)} if kind == "call" else {"type": "text_delta", "text": value}
    _sse(handler, [
        ("message_start", {"type": "message_start", "message": {"id": mid, "type": "message", "role": "assistant", "model": model,
                                                                "content": [], "stop_reason": None, "stop_sequence": None, "usage": usage}}),
        ("content_block_start", {"type": "content_block_start", "index": 0, "content_block": start}),
        ("content_block_delta", {"type": "content_block_delta", "index": 0, "delta": delta}),
        ("content_block_stop", {"type": "content_block_stop", "index": 0}),
        ("message_delta", {"type": "message_delta", "delta": {"stop_reason": stop, "stop_sequence": None}, "usage": {"output_tokens": 20}}),
        ("message_stop", {"type": "message_stop"}),
    ])


def chat_reply(handler, body: dict, decision) -> None:
    kind, value, args = decision
    cid = f"chatcmpl-stub{next(_ids)}"
    if kind == "call":
        message = {"role": "assistant", "content": None, "tool_calls": [
            {"id": f"call_stub{next(_ids)}", "type": "function", "function": {"name": value, "arguments": json.dumps(args)}}]}
        finish = "tool_calls"
    else:
        message, finish = {"role": "assistant", "content": value}, "stop"
    usage = {"prompt_tokens": 100, "completion_tokens": 20, "total_tokens": 120}
    if not body.get("stream"):
        return _json(handler, {"id": cid, "object": "chat.completion", "created": int(time.time()), "model": body.get("model", "stub"),
                               "choices": [{"index": 0, "message": message, "finish_reason": finish}], "usage": usage})
    delta = dict(message)
    if kind == "call":
        delta["tool_calls"] = [dict(delta["tool_calls"][0], index=0)]
    chunk = {"id": cid, "object": "chat.completion.chunk", "created": int(time.time()), "model": body.get("model", "stub")}
    _sse(handler, [("", dict(chunk, choices=[{"index": 0, "delta": delta, "finish_reason": None}])),
                   ("", dict(chunk, choices=[{"index": 0, "delta": {}, "finish_reason": finish}], usage=usage))])
    handler.wfile.write(b"data: [DONE]\n\n")


def responses_reply(handler, body: dict, decision) -> None:
    kind, value, args = decision
    rid = f"resp_stub{next(_ids)}"
    if kind == "call":
        ns, _, short = value.rpartition("__")
        namespaced = any(t.get("type") == "namespace" and t.get("name") == ns for t in body.get("tools") or [])
        item = {"type": "function_call", "id": f"fc_stub{next(_ids)}", "call_id": f"call_stub{next(_ids)}",
                "name": short if namespaced else value, "arguments": json.dumps(args), "status": "completed",
                **({"namespace": ns} if namespaced else {})}
    else:
        item = {"type": "message", "id": f"msg_stub{next(_ids)}", "role": "assistant", "status": "completed",
                "content": [{"type": "output_text", "text": value, "annotations": []}]}
    usage = {"input_tokens": 100, "input_tokens_details": {"cached_tokens": 0}, "output_tokens": 20,
             "output_tokens_details": {"reasoning_tokens": 0}, "total_tokens": 120}
    response = {"id": rid, "object": "response", "created_at": int(time.time()), "model": body.get("model", "stub"), "status": "completed",
                "output": [item], "usage": usage}
    if not body.get("stream"):
        return _json(handler, response)
    events = [("response.created", {"type": "response.created", "response": dict(response, status="in_progress", output=[])}),
              ("response.output_item.added", {"type": "response.output_item.added", "output_index": 0, "item": item})]
    if kind != "call":
        events.append(("response.output_text.delta", {"type": "response.output_text.delta", "item_id": item["id"], "output_index": 0,
                                                       "content_index": 0, "delta": value}))
    events += [("response.output_item.done", {"type": "response.output_item.done", "output_index": 0, "item": item}),
               ("response.completed", {"type": "response.completed", "response": response})]
    _sse(handler, events)


def serve(policy, port: int = 0):
    stub = Stub(policy)

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *a):  # quiet
            pass

        def do_GET(self):
            if self.path.rstrip("/").endswith("/models"):
                return _json(self, {"object": "list", "data": [{"id": "stub", "object": "model", "created": 0, "owned_by": "gymhub"}],
                                    "models": []})
            _json(self, {"error": "not found"}, 404)

        def do_HEAD(self):
            self.send_response(200)
            self.end_headers()

        def do_POST(self):
            size = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(size) if size else b""
            if self.headers.get("Content-Encoding") == "zstd":
                LOG.append({"api": "unsupported", "path": self.path, "encoding": "zstd"})
                return _json(self, {"error": {"message": "send uncompressed requests"}}, 400)
            try:
                body = json.loads(raw or b"{}")
            except ValueError:
                return _json(self, {"error": {"message": "bad json"}}, 400)
            path = self.path.split("?")[0].rstrip("/")
            self.close_connection = True
            if path.endswith("/messages/count_tokens"):
                return _json(self, {"input_tokens": 100})
            if path.endswith("/messages"):
                return anthropic_reply(self, body, stub.decide("anthropic", body.get("tools"), history_anthropic(body.get("messages") or [])))
            if path.endswith("/chat/completions"):
                return chat_reply(self, body, stub.decide("chat", body.get("tools"), history_chat(body.get("messages") or [])))
            if path.endswith("/responses"):
                return responses_reply(self, body, stub.decide("responses", body.get("tools"), history_responses(body.get("input") or [])))
            LOG.append({"api": "unknown", "path": path})
            _json(self, {"error": {"message": f"stub has no {path}"}}, 404)

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{server.server_address[1]}", server.shutdown
