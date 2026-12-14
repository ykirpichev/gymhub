"""Opt-in protocol smoke test for the pinned binary, using only a local fake provider and MCP.

Run: python tests/hosted_opencode_smoke.py /absolute/path/to/opencode
No provider credentials or network services are used. Not part of ordinary pytest collection.
"""

import json
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from gymhub.envtasks import hosted, hosted_gateway, hosted_worker  # noqa: E402


def check_model(binary, model):
    calls, failures, bodies = [], [], []
    answer = {"to": "lead", "text": "I will check the cache boundary."}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_args): pass
        def do_GET(self): self.send_error(405)
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["content-length"])))
            expected = "Bearer fake-mcp" if self.path == "/mcp" else "Bearer fake-inference"
            if self.headers.get("Authorization") != expected:
                failures.append("Scoped authorization header missing or incorrect")
                self.send_error(401); return
            if self.path == "/mcp":
                method = body.get("method")
                if "id" not in body:
                    self.send_response(202); self.end_headers(); return
                result = {}
                if method == "initialize":
                    result = {"protocolVersion": "2025-06-18", "capabilities": {"tools": {}},
                              "serverInfo": {"name": "gymhub", "version": "test"}}
                elif method == "tools/list":
                    result = {"tools": [
                        {"name": "inbox", "description": "Get your task", "inputSchema": {
                            "type": "object", "properties": {}, "additionalProperties": False}},
                        {"name": "message", "description": "Reply to a teammate", "inputSchema": {
                            "type": "object", "properties": {k: {"type": "string"} for k in answer},
                            "required": list(answer), "additionalProperties": False}},
                    ]}
                elif method == "tools/call":
                    name = body["params"]["name"]
                    calls.append((name, body["params"].get("arguments", {})))
                    text = "Tell the lead what you will check." if name == "inbox" else "Message sent. Stop now."
                    result = {"content": [{"type": "text", "text": text}], "isError": False}
                payload = json.dumps({"jsonrpc": "2.0", "id": body["id"], "result": result}).encode()
                self.send_response(200); self.send_header("Content-Type", "application/json")
                self.end_headers(); self.wfile.write(payload); return
            if self.path != "/v1/chat/completions":
                self.send_error(404); return
            bodies.append(body)
            try:
                hosted_gateway.prepare({"model": model, "endpoint": "fake.us-west.modal.direct",
                                        "output_tokens": 8192}, body)
            except Exception as exc:
                failures.append(str(exc))
                self.send_error(400); return
            available = {t["function"]["name"] for t in body.get("tools", [])}
            delta = {"role": "assistant", "content": "Done."}
            reason = "stop"
            if len(calls) < 2:
                tool, args = ("gymhub_inbox", {}) if not calls else ("gymhub_message", answer)
                if tool not in available:
                    failures.append("Missing tool " + tool)
                    self.send_error(400); return
                delta = {"role": "assistant", "tool_calls": [{"index": 0, "id": f"call_{len(calls)}", "type": "function",
                         "function": {"name": tool, "arguments": json.dumps(args)}}]}
                reason = "tool_calls"
            self.send_response(200); self.send_header("Content-Type", "text/event-stream"); self.end_headers()
            for value in ({"id": "fake", "object": "chat.completion.chunk", "model": model,
                           "choices": [{"index": 0, "delta": delta, "finish_reason": None}]},
                          {"id": "fake", "object": "chat.completion.chunk", "model": model,
                           "choices": [{"index": 0, "delta": {}, "finish_reason": reason}]},
                          {"id": "fake", "choices": [], "usage": {"prompt_tokens": 32, "completion_tokens": 8}}):
                self.wfile.write(("data: " + json.dumps(value) + "\n\n").encode())
            self.wfile.write(b"data: [DONE]\n\n")

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        with tempfile.TemporaryDirectory(prefix="gymhub-opencode-smoke-") as folder:
            root = Path(folder)
            for part in ("config", "data", "cache", "state", "work"): (root / part).mkdir()
            (root / "config.json").write_text(json.dumps(hosted_worker.configuration()))
            base = f"http://127.0.0.1:{server.server_port}"
            # Explicit environment: no inherited provider credentials, user plugins, or project config.
            env = {"PATH": "/usr/bin:/bin", "XDG_CONFIG_HOME": str(root / "config"), "XDG_DATA_HOME": str(root / "data"),
                   "XDG_CACHE_HOME": str(root / "cache"), "XDG_STATE_HOME": str(root / "state"),
                   "OPENCODE_CONFIG": str(root / "config.json"), "GYMHUB_MODEL": model,
                   "GYMHUB_MCP_URL": base + "/mcp", "GYMHUB_INFERENCE_URL": base + "/v1",
                   "GYMHUB_MCP_TOKEN": "fake-mcp", "GYMHUB_INFERENCE_TOKEN": "fake-inference"}
            result = subprocess.run([binary, "run", "--standalone", "--model", "gymhub/" + model,
                                     "Check your inbox, reply to the lead and then stop."], cwd=root / "work", env=env,
                                    text=True, capture_output=True, timeout=60)
            assert result.returncode == 0, result.stderr[-2000:]
            assert not failures, failures
            assert calls == [("inbox", {}), ("message", answer)], {"tools_called": calls, "requests": len(bodies), "stderr": result.stderr[-2000:]}
            assert len(bodies) == 3, "No background title generation or provider retries"
            print(f"{model} passed with {len(bodies)} simulated responses, one inbox check and one reply.")
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    binary = str(Path(sys.argv[1]).resolve())
    assert subprocess.check_output([binary, "--version"], text=True).strip() == "opencode v" + hosted_worker.VERSION
    for entry in hosted.MODELS:
        check_model(binary, entry.id)
