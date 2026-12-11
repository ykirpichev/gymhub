"""Check the browser-generated OpenCode V2 connection with a real binary and local fake services.

Opt-in: python tests/agent_connections_opencode_smoke.py /path/to/opencode
No real credentials, model calls or task execution. This proves configuration/protocol compatibility,
not model quality, hosted isolation or billing.
"""
import json
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

def connection_fragment(repo, url):
    script = """
const fs = require('node:fs'), vm = require('node:vm');
const ctx = vm.createContext({ URL, document: { addEventListener() {} }, window: { addEventListener() {} } });
vm.runInContext(fs.readFileSync(process.argv[1], 'utf8'), ctx);
ctx.made = {url: process.argv[2], token: 'fake-attempt-token'};
const snippets = vm.runInContext("envConnectSnippets('opencode', made)", ctx);
const candidates = snippets.flatMap(([, text]) => {
  try { const v = JSON.parse(text); return v.mcp ? [v] : []; } catch (_) { return []; }
});
if(candidates.length !== 1) throw new Error('Expected one MCP configuration fragment');
process.stdout.write(JSON.stringify(candidates[0]));
"""
    result = subprocess.run(["node", "-e", script, str(repo / "gymhub/board/static/envtasks.js"), url],
                            capture_output=True, text=True, timeout=10, check=True)
    return json.loads(result.stdout)

def main(binary, repo):
    calls, bodies, failures = [], [], []
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_): pass
        def do_GET(self): self.send_error(405)
        def do_POST(self):
            size = int(self.headers.get("content-length", "0"))
            if not 0 < size <= 1 << 20:
                failures.append("request size"); self.send_error(400); return
            body = json.loads(self.rfile.read(size))
            expected = "Bearer fake-attempt-token" if self.path == "/mcp" else "Bearer fake-inference"
            if self.headers.get("Authorization") != expected:
                failures.append("authorization"); self.send_error(401); return
            if self.path == "/mcp":
                if "id" not in body:
                    self.send_response(202); self.end_headers(); return
                method, result = body.get("method"), {}
                if method == "initialize":
                    result = {"protocolVersion": "2025-06-18", "capabilities": {"tools": {}},
                              "serverInfo": {"name": "gymhub", "version": "smoke"}}
                elif method == "tools/list":
                    result = {"tools": [{"name": "inbox", "description": "Read this test attempt",
                                         "inputSchema": {"type": "object", "properties": {},
                                                         "additionalProperties": False}}]}
                elif method == "tools/call":
                    calls.append(body["params"]["name"])
                    result = {"content": [{"type": "text", "text": "The attempt is over. Stop now."}],
                              "isError": False}
                payload = json.dumps({"jsonrpc": "2.0", "id": body["id"], "result": result}).encode()
                self.send_response(200); self.send_header("Content-Type", "application/json")
                self.end_headers(); self.wfile.write(payload); return
            if self.path != "/v1/chat/completions" or body.get("model") != "fixture-model":
                failures.append("model endpoint"); self.send_error(400); return
            bodies.append(body)
            if len(bodies) > 4:
                failures.append("unexpected retries"); self.send_error(429); return
            tool = next((v["function"]["name"] for v in body.get("tools", [])
                         if v["function"]["name"] == "gymhub_inbox"), None)
            done = any(v["role"] == "tool" for v in body["messages"])
            delta, reason = {"role": "assistant", "content": "Done."}, "stop"
            if tool and not done:
                delta = {"role": "assistant", "tool_calls": [{"index": 0, "id": "call_fixture",
                         "type": "function", "function": {"name": tool, "arguments": "{}"}}]}
                reason = "tool_calls"
            self.send_response(200); self.send_header("Content-Type", "text/event-stream"); self.end_headers()
            for chunk in ({"id": "fixture", "object": "chat.completion.chunk", "model": "fixture-model",
                           "choices": [{"index": 0, "delta": delta, "finish_reason": None}]},
                          {"id": "fixture", "object": "chat.completion.chunk", "model": "fixture-model",
                           "choices": [{"index": 0, "delta": {}, "finish_reason": reason}]},
                          {"id": "fixture", "choices": [], "usage": {"prompt_tokens": 32, "completion_tokens": 8}}):
                self.wfile.write(("data: " + json.dumps(chunk) + "\n\n").encode())
            self.wfile.write(b"data: [DONE]\n\n")
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with tempfile.TemporaryDirectory(prefix="gymhub-connection-smoke-") as folder:
            root = Path(folder)
            for part in ("config", "data", "cache", "state", "work"):
                (root / part).mkdir(mode=0o700)
            base = f"http://127.0.0.1:{server.server_port}"
            config = connection_fragment(repo, base + "/mcp")
            assert set(config["mcp"]["servers"]) == {"gymhub"}
            connection = config["mcp"]["servers"]["gymhub"]
            assert connection["url"] == base + "/mcp" and connection["oauth"] is False
            assert connection["headers"] == {"Authorization": "Bearer {env:GYMHUB_TOKEN}"}
            assert connection["codemode"] is False and connection["protocol"] == "legacy"
            assert connection["timeout"] == {"execution": 660000}
            assert "fake-attempt-token" not in json.dumps(config)
            # Test-only inference and permission configuration, independent of the connection fragment.
            config.update({
                "update": "disable", "snapshots": False,
                "agents": {"title": {"disabled": True}},
                "permissions": [{"action": "*", "resource": "*", "effect": "deny"},
                                {"action": "gymhub_*", "resource": "*", "effect": "allow"}],
                "providers": {"fixture": {"name": "Local smoke fixture", "env": ["FIXTURE_API_KEY"],
                    "package": "@opencode/ai/providers/openai-compatible",
                    "settings": {"baseURL": base + "/v1", "encoding": "none"},
                    "models": {"fixture-model": {"name": "Fixture", "capabilities": {"tools": True},
                                                "limit": {"context": 65536, "output": 8192}}}}}
            })
            (root / "config.json").write_text(json.dumps(config))
            env = {"PATH": "/usr/bin:/bin", "XDG_CONFIG_HOME": str(root / "config"),
                   "XDG_DATA_HOME": str(root / "data"), "XDG_CACHE_HOME": str(root / "cache"),
                   "XDG_STATE_HOME": str(root / "state"), "OPENCODE_CONFIG": str(root / "config.json"),
                   "GYMHUB_TOKEN": "fake-attempt-token", "FIXTURE_API_KEY": "fake-inference"}
            result = subprocess.run([binary, "run", "--standalone", "--model", "fixture/fixture-model",
                                     "Call gymhub_inbox once and then stop."],
                                    cwd=root / "work", env=env, capture_output=True, text=True, timeout=60)
            assert result.returncode == 0, "OpenCode command failed"
            assert not failures, failures
            assert calls == ["inbox"], "Expected one GymHub inbox tool call"
            assert len(bodies) == 2, "Expected two fake inference calls without background requests"
            print(json.dumps({"harness": "opencode", "fake_inference_requests": len(bodies),
                              "mcp_tool_calls": len(calls), "status": "passed"}))
    finally:
        server.shutdown(); server.server_close(); thread.join(timeout=5)

if __name__ == "__main__":
    binary = str(Path(sys.argv[1]).resolve())
    repo = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else Path(__file__).resolve().parents[1]
    main(binary, repo)
