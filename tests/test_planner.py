"""No network or credentials needed. Optional harness test uses a loopback stub."""
import asyncio
import contextlib
import json

import pytest
from fastapi import HTTPException
from starlette.requests import Request

from gymhub.board import planner
from tests.test_board_auth import board  # noqa: F401
from tests.test_gym_access import people  # noqa: F401


def request(origin="http://localhost:8080"):
    return Request({"type": "http", "scheme": "http", "path": "/api/plans/generate",
                    "headers": [(b"host", b"localhost:8080"), (b"origin", origin.encode())],
                    "client": ("127.0.0.1", 5000)})


def test_gate(monkeypatch, tmp_path):
    monkeypatch.setattr(planner, "CONFIG", tmp_path / "planner.json")
    monkeypatch.setattr(planner, "BINARY", tmp_path)
    monkeypatch.setenv("GYMHUB_AUTH", "dev")
    assert not planner.enabled(request())
    planner.CONFIG.write_text("{}")
    assert planner.enabled(request())
    with pytest.raises(HTTPException) as err:
        planner.generate(request("https://other.test"), planner.Goal(goal="attention"), None)
    assert err.value.status_code == 403
    for mode in ("app", "local", "iap"):
        monkeypatch.setenv("GYMHUB_AUTH", mode)
        assert not planner.enabled(request())


def test_metadata(monkeypatch):
    monkeypatch.setattr(planner.catalog, "gyms", lambda _: [
        ("private", {"visibility": "private"}), ("shared", {"visibility": "shared"}),
        ("gpu", {"visibility": "public", "requires": {"gpu": True}}), ("cuda", {"visibility": "public"})])
    monkeypatch.setattr(planner.catalog, "problems", lambda _, gym: [
        ("id", {"slug": "tiles", "title": "Tiling", "answer": "secret", "starter": "code hidden"})])
    activities = planner.choices(None, "CUDA")
    assert activities == {"cuda/tiles": ["cuda", "Tiling", "code", 10]}
    assert "secret" not in planner.instructions("CUDA", activities)


def test_output():
    def events(ref):
        doc = {"title": "Test", "days": [{"title": "Day", "steps": [ref]}]}
        return json.dumps({"type": "text", "part": {"text": json.dumps(doc)}})

    assert planner.decode(events(1), {"gym/tile": []})["days"][0]["steps"] == ["gym/tile"]
    for ref in (0, -1, 2, True, "other/gym"):
        with pytest.raises(HTTPException):
            planner.decode(events(ref), {"gym/tile": []})


@pytest.mark.skipif(not planner.BINARY.is_file(), reason="requires the local OpenCode binary")
def test_opencode(monkeypatch):
    calls = []
    response = json.dumps({"title": "My plan", "days": [{"title": "Day", "steps": [1]}]})

    class Reply:
        status_code = 200

        def iter_bytes(self):
            for delta, reason in [({"role": "assistant", "content": response}, None), ({}, "stop")]:
                data = {"id": "test", "object": "chat.completion.chunk", "model": "test",
                        "choices": [{"index": 0, "delta": delta, "finish_reason": reason}]}
                yield ("data: " + json.dumps(data) + "\n\n").encode()
            yield b"data: [DONE]\n\n"

    @contextlib.contextmanager
    def fake_provider(*args, **kwargs):
        calls.append(kwargs["json"])
        yield Reply()

    monkeypatch.setattr(planner.httpx, "stream", fake_provider)
    monkeypatch.setattr(planner, "token", lambda config: "fake")
    prompt = planner.instructions("Practice attention with me", {"llm/attn": ["LLM", "Attention", "code", 15]})
    result = planner.run({"endpoint": "test"}, prompt)
    assert planner.decode(result, {"llm/attn": []})["title"] == "My plan"
    assert len(calls) == 1 and "tools" not in calls[0]
    assert calls[0]["messages"] == [{"role": "user", "content": prompt}]


def test_production_owner_only(monkeypatch, tmp_path):
    from gymhub.store import SqliteStore

    owner = planner.auth.User("1", "owner@example.com", role="admin")
    member = planner.auth.User("2", "member@example.com")
    admin = planner.auth.User("3", "admin@example.com", role="admin")
    monkeypatch.setattr(planner, "BINARY", tmp_path)
    secret = tmp_path / "inference"
    secret.write_text("test-key")
    monkeypatch.setattr(planner, "PROVIDER_KEY", secret)
    monkeypatch.delenv("GYMHUB_STORE_PREFIX", raising=False)
    monkeypatch.delenv("GYMHUB_ALLOWED_EMAILS", raising=False)
    monkeypatch.setenv("GYMHUB_AUTH", "app")
    monkeypatch.setenv("GYMHUB_PUBLIC_URL", "https://gymhub.dev")
    monkeypatch.setenv("K_SERVICE", "gymhub-board")
    monkeypatch.setenv("GYMHUB_ADMIN_EMAILS", owner.email)
    monkeypatch.setenv("GYMHUB_PLANNER_ENDPOINT", "test.us-west.modal.direct")
    req = Request({"type": "http", "scheme": "https", "path": "/api/plans/generate",
                   "headers": [(b"host", b"gymhub.dev"), (b"origin", b"https://gymhub.dev")]})
    assert planner.enabled(req, owner)
    assert not planner.enabled(request(), owner)
    assert not planner.enabled(req, member)
    assert not planner.enabled(req, admin)
    assert not planner.enabled(req)
    store = SqliteStore(str(tmp_path / "test.db"))
    goal = planner.Goal(goal="A new goal")
    calls = []

    def stub(config, prompt):
        assert planner.token(config) == "test-key"
        calls.append(prompt)
        return json.dumps({"type": "text", "part": {"text": json.dumps({"days": [{"steps": [1]}]})}})

    monkeypatch.setattr(planner, "run", stub)
    monkeypatch.setattr(planner, "choices", lambda *_: {"gym/slug": ["test"]})
    with pytest.raises(HTTPException) as err:
        planner.generate(req, goal, store, admin)
    assert err.value.status_code == 403
    assert planner.generate(req, goal, store, owner)["days"][0]["steps"] == ["gym/slug"]
    with pytest.raises(HTTPException) as err:
        planner.generate(req, goal, store, owner)
    assert err.value.status_code == 429
    assert len(calls) == 1
    monkeypatch.setenv("GYMHUB_STORE_PREFIX", "staging-")
    assert not planner.enabled(req, owner)


def test_study_chat(monkeypatch, tmp_path):
    from pydantic import ValidationError

    monkeypatch.setenv("GYMHUB_AUTH", "dev")
    monkeypatch.setattr(planner, "CONFIG", tmp_path / "planner.json")
    monkeypatch.setattr(planner, "BINARY", tmp_path)
    planner.CONFIG.write_text('{"endpoint":"test.us-west.modal.direct"}')
    prompts = []

    finished = []

    class Reply:
        status_code = 200

        def iter_lines(self):
            for delta in [{"reasoning_content":"private"}, {"content":"Four "}, {"content":"bytes."}]:
                yield "data: " + json.dumps({"choices":[{"delta":delta}]})
            finished.append(True)
            yield "data: [DONE]"

    @contextlib.contextmanager
    def stub(method, url, *, json, headers, **options):
        assert method == "POST" and url == planner.UPSTREAM and json["stream"]
        assert headers == {"Authorization": "Bearer test"}
        prompts.append(json["messages"][0]["content"])
        yield Reply()

    monkeypatch.setattr(planner, "token", lambda config: "test")
    monkeypatch.setattr(planner.httpx, "stream", stub)
    data = dict(context="Transpose axes", history=[{"question": "Why?", "answer": "Check the dtype."}],
                question="How big is float32?")
    body = planner.Question(**data)
    with pytest.raises(HTTPException) as err:
        planner.chat(request("https://wrong.example"), body, None, None)
    assert err.value.status_code == 403 and not prompts
    assert planner.chat(request(), body, None, None) == {"text": "Four bytes."}
    assert json.loads(prompts[0].splitlines()[-1]) == data
    planner.chat(request(), planner.Question(**data, selection=True), None, None)
    assert "only the learner’s selection" in prompts[-1]
    assert json.loads(prompts[-1].splitlines()[-1]) == data
    req = request()
    req.scope["headers"].append((b"accept", b"application/x-ndjson"))
    finished.clear()

    async def read():
        reply = planner.chat(req, body, None, None)
        assert reply.media_type == "application/x-ndjson"
        assert json.loads(await anext(reply.body_iterator)) == {"text":"Four "}
        assert not finished and planner.BUSY.locked()
        assert [json.loads(line) async for line in reply.body_iterator] == [{"text":"bytes."}, {"done":True}]
        assert not planner.BUSY.locked()
        await reply.background()
        abandoned = planner.chat(req, body, None, None)
        await abandoned.background()
        assert not planner.BUSY.locked()

    asyncio.run(read())
    monkeypatch.setattr(Reply, "iter_lines", lambda self: iter(["data: broken"]))
    broken = planner.chat(req, body, None, None)

    async def interrupted():
        return [json.loads(line) async for line in broken.body_iterator]

    assert list(asyncio.run(interrupted())[0]) == ["error"]
    assert not planner.BUSY.locked()
    with pytest.raises(ValidationError):
        planner.Question(**data, scratchpad="private")
    with pytest.raises(ValidationError):
        planner.Question(**{**data, "history": data["history"] * 5})
    with pytest.raises(HTTPException):
        planner.final_text('{"type":"tool_use"}')


def test_chat_endpoint_requires_admin_and_respects_gym_switch(monkeypatch, board, people):
    from tests.test_board_auth import H
    from tests.test_gym_access import _gym

    _gym(board, visibility="public")
    calls = []
    monkeypatch.setattr(planner, "chat", lambda req, body, store, user: calls.append(body.question) or {"text":"ok"})
    body = {"gym":"g1", "context":"A worked example", "question":"Why?"}
    assert people["eve"].post("/api/plans/chat", json=body, headers=H).status_code == 403
    owner = people["owner"]
    assert owner.post("/api/plans/chat", json=body, headers=H).json() == {"text":"ok"}
    board.store.set("gyms", "g1", {"tutor":False}, merge=True)
    assert owner.post("/api/plans/chat", json=body, headers=H).status_code == 403
    assert calls == ["Why?"]
