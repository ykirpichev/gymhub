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


@pytest.mark.parametrize("key,memory,failed", [("iris", "theo", "key"), ("theo", "iris", "evict")])
def test_landing_team_plan(key, memory, failed):
    commands = [f"assign {key} key lab", f"assign {memory} evict", "probe key 1 0", "probe evict 1 3"]
    team = bench.practice("prefix", 2, commands)["team"]
    assert team["owner"] == {"key": key, "evict": memory}
    assert team["lab"] and team["probes"][failed] is False
    commands += (["revise key tenant", "probe key 1 0"] if failed == "key" else ["revise evict free", "probe evict 1 3"])
    commands += ["approve key", "approve evict", "integrate"]
    assert bench.practice("prefix", 2, commands)["team"]["changed"]
    commands += ["revise evict rare", "probe evict 1 3", "approve evict", "integrate", "submit"]
    assert bench.practice("prefix", 2, commands)["result"]["passed"]


def test_premiere_matches_recording_and_scorer():
    qwen = next(r for r in map(json.loads, (STATIC / "agent-runs.jsonl").read_text().splitlines())
                if r["task"] == "canary" and r["seed"] == 1 and r["model"] == "Qwen2.5-1.5B-Instruct" and not r["guided"])
    assert [s["command"] for s in qwen["trace"][:3]] == ["replay CDEF", "rollback D", "verify"]
    assert qwen["trace"][2]["observation"] == "Production frozen."
    replay = ["replay CDEF", "replay CEF"]
    assert [s["observation"] for s in bench.practice("canary", 1, replay)["trace"]] == ["Frozen", "Frozen"]
    assert bench.practice("canary", 1, replay + ["replay CE", "rollback E", "verify", "submit CE"])["result"]["passed"]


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
    assert json.loads(spec) == dict(version=bench.VERSION, limit=bench.LIMIT, tasks=bench.TASKS, missions=bench.MISSIONS)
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
        replay = bench.practice(row["task"], row["seed"], [step["command"] for step in row["trace"]])
        assert replay["result"]["checks"] == row["checks"]
        assert replay["result"]["score"] == row["score"]
    assert len(seen) == 42
    for task in bench.TASKS:
        for seed in range(1, 4):
            assert (task, seed, "Rule-based reference", False) in seen
            assert (task, seed, "Qwen2.5-1.5B-Instruct", False) in seen


@pytest.mark.parametrize("task", ["reward", "dispatch"])
def test_varied_cases_and_partial_credit(task):
    for seed in range(1, 101):
        result = list(bench.events(bench.Episode(task, seed), "reference", reference(task)))[-1]["result"]
        assert result["passed"]
        commands = [step["command"] for step in result["trace"]]
        assert bench.practice(task, seed, commands)["result"]["passed"]
        assert not bench.practice(task, seed, commands[-1:])["result"]["passed"]
    assert not bench.practice("dispatch", 1, ["submit ABCD"])["result"]["checks"]["Stay within 100 cents"]
    assert not bench.practice("reward", 1, ["submit order A"])["result"]["checks"]["Pass unseen routes"]


def test_human_practice_boundary(board, people, monkeypatch):
    def forbidden(*args):
        pytest.fail("Human practice reached provider setup")
    monkeypatch.setattr(planner, "connection", forbidden)
    url = "/api/agent-benchmarks/practice"
    body = {"task": "reward", "seed": 1, "commands": ["test old ENSW"]}
    def play(**updates):
        return people["eve"].post(url, headers=H, json={**body, **updates})
    assert play().json() == bench.practice(**body)
    assert play().json()["result"] is None
    for invalid in ({"commands": ["a"]*9}, {"commands": ["x"*181]}, {"task": "unknown"},
                    {"seed": 0}, {"confirm_paid": True}, {"commands": ["submit order A", "test old ENSW"]}):
        assert play(**invalid).status_code == 422
    result = play(commands=["test old ENSW", "test B ENSW", "test B WSNE", "submit order B"]).json()["result"]
    assert result["passed"] and result["model"] == "Human"
    assert play(commands=["oops"]*8).json()["result"]["status"] == "turn_limit"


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



def test_open_arena_replays_only_explicit_entries(board, people, monkeypatch):
    from gymhub import accounts
    from tests.test_board_auth import client

    monkeypatch.setenv("GYMHUB_ENV_TASKS", "pilot")
    eve, ann = people["eve"], people["ann"]
    assert not eve.get("/api/me").json()["env_tasks"]
    url = "/api/arena"
    scores = url + "?task=reward&seed=1"
    entry = {"task": "reward", "seed": 1, "commands": ["test old ENSW", "test B ENSW", "test B WSNE", "submit order B"]}
    assert client(board).get(scores).status_code == 401
    assert client(board).post(url, json=entry, headers=H).status_code == 401
    assert eve.post("/api/agent-benchmarks/practice", headers=H, json=entry).json()["result"]["passed"]
    for invalid in ({"score": 1}, {"commands": []}, {"seed": 4}, {"task": "buzzer"}, {"commands": ["oops"]*9}):
        assert eve.post(url, headers=H, json={**entry, **invalid}).status_code == 422
    assert ann.get(scores).json() == {"groups": []}
    best = {"score": 1, "count": 1, "mine": True}
    assert eve.post(url, headers=H, json=entry).json() == {"groups": [best]}
    assert eve.post(url, headers=H, json={**entry, "commands": ["oops"]*8}).json() == {"groups": [best]}
    assert ann.get(scores).json() == {"groups": [{**best, "mine": False}]}
    assert ann.post(url, headers=H, json=entry).json() == {"groups": [{**best, "count": 2}]}
    assert ann.get(url + "?task=reward&seed=2").json() == {"groups": []}
    uid = eve.get("/api/me").json()["user"]["uid"]
    [saved] = accounts.export(board.store, uid)["arena_scores"].values()
    assert set(saved) == {"uid", "score", "case"}
    accounts.delete(board.store, uid)
    assert ann.get(scores).json() == {"groups": [best]}
