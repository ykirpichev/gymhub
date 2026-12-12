"""Exercise the real environments and HTTP boundary without contacting a model."""
import io
import json
from pathlib import Path

import httpx
import pytest

from examples.agent_bench_reference import reference
from gymhub import agent_bench as bench
from gymhub.board import planner
from tests.test_board_auth import H, board  # noqa: F401
from tests.test_gym_access import people  # noqa: F401

STATIC = Path(__file__).parents[1] / "gymhub/board/static"


@pytest.mark.parametrize("task", bench.TASKS)
def test_reference_and_budget(task):
    for seed in range(1, 4):
        episode = bench.Episode(task, seed)
        result = list(bench.events(episode, "reference", reference(task)))[-1]["result"]
        assert result["passed"] and result["score"] == 1
        assert result["turns"] <= bench.LIMIT
        with pytest.raises(ValueError):
            episode.step("submit")
    failed = bench.Episode(task, 1, "try a control")
    assert "try a control" in failed.messages()[1]["content"]
    for _ in range(bench.LIMIT):
        assert "Invalid" in failed.step("run /tmp/command")["observation"]
    assert not failed.report("test", 1)["passed"]
    assert failed.report("test", 1)["score"] == 0


def test_no_shortcuts():
    for seed in range(1, 50):
        for repair in ("numerator", "denominator", "both"):
            ep = bench.Episode("flash", seed)
            ep.step("submit " + repair + " algorithm")
            assert ep.checks["Repair unseen tile pairs"] == (ep.fault == repair)
            assert not ep.checks["Read and cite the update"]
        ep = bench.Episode("scale", seed)
        ep.step("read equation")
        ep.step("test 16 1")
        ep.step("test 64 2")
        ep.step(f"submit {ep.fault} root equation")
        assert not ep.checks["Controlled width comparison"]
        ep = bench.Episode("beacon", seed)
        ep.step("collect")
        ep.step("submit")
        assert not any(ep.checks.values())
        ep = bench.Episode("canary", seed)
        ep.step("rollback A")
        assert "already" in ep.step("rollback B")["observation"]


def test_regrade_recordings():
    spec = (STATIC / "agent-tasks.js").read_text().split(" = ", 1)[1].strip().rstrip(";")
    assert json.loads(spec) == dict(version=bench.VERSION, limit=bench.LIMIT, tasks=bench.TASKS)
    seen = set()
    for line in (STATIC / "agent-runs.jsonl").read_text().splitlines():
        row = json.loads(line)
        key = (row["task"], row["seed"], row["model"], row["guided"])
        assert key not in seen
        seen.add(key)
        ep = bench.Episode(row["task"], row["seed"], row.get("hint", ""))
        for step in row["trace"]:
            assert ep.step(step["command"] + " | " + step.get("explanation", "")) == step
        expected = ep.report(row["model"], row["seconds"], row["tokens"])
        assert expected == {k: v for k, v in row.items() if k != "hint"}
    assert len(seen) == 30


def test_stdio():
    calls = [("initialize", {"protocolVersion": "2025-06-18"}), ("tools/list", {}), ("tools/call", {"name": "brief"})]
    calls += [("tools/call", {"name": "act", "arguments": {"command": cmd}}) for cmd in
              ["read equation", "test 4 2", "test 64 2", "submit root root equation", "test 4 3"]]
    src = [json.dumps(dict(jsonrpc="2.0", id=i, method=m, params=p)) for i, (m, p) in enumerate(calls)]
    sink = io.StringIO()
    bench.serve(bench.Episode("scale", 1), "test", src, sink)
    results = [json.loads(line)["result"] for line in sink.getvalue().splitlines()]
    assert len(results[1]["tools"]) == 2
    last = json.loads(results[-1]["content"][0]["text"])
    assert last["result"]["passed"] and last["remaining"] == 0 and last["result"]["turns"] == 4


def test_provider_boundary(monkeypatch, board, people):
    url = "/api/agent-benchmarks/run"
    body = {"task": "scale", "seed": 1, "guidance": "Check widths", "confirm_paid": True}
    owner = people["owner"]
    assert owner.get("/browser/agent_bench.py").text == Path(bench.__file__).read_text()
    assert people["eve"].post(url, json=body, headers=H).status_code == 403
    assert owner.post(url, json=body, headers=H).status_code == 403
    monkeypatch.setattr(planner, "enabled", lambda req, user: True)
    monkeypatch.setenv("GYMHUB_PUBLIC_URL", "https://example.test")
    monkeypatch.setenv("GYMHUB_PLANNER_ENDPOINT", "owner.us-west.modal.direct")
    monkeypatch.setattr(planner, "token", lambda cfg: "server-only-secret")
    headers = dict(H, origin="https://example.test")
    for changed in ({"confirm_paid": False}, {"seed": 0}, {"url": "https://elsewhere"}, {"guidance": "x"*501}):
        assert owner.post(url, json={**body, **changed}, headers=headers).status_code == 422
    assert owner.post(url, json=body, headers=dict(H, origin="https://elsewhere")).status_code == 403
    calls = []
    async def fake_complete(client, endpoint, json, headers):
        assert endpoint == planner.UPSTREAM and headers["Authorization"] == "Bearer server-only-secret"
        assert json["model"] == "owner.us-west.modal.direct"
        assert "Check widths" in json["messages"][1]["content"]
        assert len(json["messages"]) == 2 + 2*len(calls)
        cmd = ["read equation", "test 4 2", "test 64 2", "submit root root equation"][len(calls)]
        calls.append(cmd)
        return httpx.Response(200, request=httpx.Request("POST", endpoint),
                              json={"choices": [{"message": {"content": cmd, "reasoning_content": "private"}}],
                                    "usage": {"total_tokens": 17}})
    monkeypatch.setattr(httpx.AsyncClient, "post", fake_complete)
    response = owner.post(url, json=body, headers=headers)
    assert response.status_code == 200 and "server-only-secret" not in response.text and "private" not in response.text
    events = [json.loads(line) for line in response.iter_lines()]
    assert len(events) == 5 and events[-1]["result"]["passed"]
    assert events[-1]["result"]["guided"] and events[-1]["result"]["tokens"] == 68
    assert not planner.BUSY.locked()
