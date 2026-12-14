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
        assert headers["Authorization"] == "Bearer test" and len(headers["Modal-Routing-Affinity-Key"]) == 32
        prompts.append(json["messages"][0]["content"])
        yield Reply()

    monkeypatch.setattr(planner, "token", lambda config: "test")
    monkeypatch.setattr(planner, "_upstream", lambda payload, headers, timeout: stub("POST", planner.UPSTREAM, json=payload, headers=headers, timeout=timeout))
    data = dict(context="Transpose axes", history=[{"question": "Why?", "answer": "Check the dtype."}],
                question="How big is float32?")
    body = planner.Question(**data)
    with pytest.raises(HTTPException) as err:
        planner.chat(request("https://wrong.example"), body, None, None)
    assert err.value.status_code == 403 and not prompts
    assert planner.chat(request(), body, None, None) == {"text": "Four bytes."}
    assert json.loads(prompts[0].splitlines()[-1]) == data
    assert "Use plain text" in prompts[0]
    planner.chat(request(), planner.Question(**data, selection=True), None, None)
    assert "only the learner’s selection" in prompts[-1]
    assert "Markdown" in prompts[-1] and "Use plain text" not in prompts[-1]
    assert "language tag" in prompts[-1] and "expected output" in prompts[-1]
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


def test_repository_partner_uses_only_public_brief_and_preserves_gates(monkeypatch, board, people):
    from tests.test_board_auth import H

    monkeypatch.setenv("GYMHUB_ENV_TASKS", "pilot")
    received = []
    monkeypatch.setattr(planner, "chat", lambda req, body, store, user: received.append(body.context) or {"text":"ok"})
    path = "/api/plans/chat"
    body = {"practice_task":"terminal__rate__01", "context":"Repository practice", "question":"Explain"}
    task = {"gym_id":"terminal", "title":"Fix it", "statement":"Observe the limit.", "modes":["practice"],
            "editorial":"SECRET", "hints":["Hidden until requested"]}
    board.store.set("task_versions", body["practice_task"], task)
    owner = people["owner"]
    assert people["eve"].post(path, json=body, headers=H).status_code == 403
    assert owner.post(path, json=body, headers=H).status_code == 200
    assert received == ["Fix it\nObserve the limit.\nRepository practice"]
    assert owner.post(path, json={**body, "practice_task":"unknown"}, headers=H).status_code == 404
    assert owner.post(path, json={**body, "selection":True}, headers=H).status_code == 403
    board.store.set("gyms", "terminal", {"tutor":False})
    assert owner.post(path, json=body, headers=H).status_code == 403
    assert len(received) == 1


@pytest.fixture
def production_planner(monkeypatch, tmp_path, board):
    monkeypatch.setenv("GYMHUB_PUBLIC_URL", "https://testserver")
    monkeypatch.setenv("K_SERVICE", "gymhub-board")
    monkeypatch.setenv("GYMHUB_PLANNER_ENDPOINT", "test.us-west.modal.direct")
    monkeypatch.delenv("GYMHUB_STORE_PREFIX", raising=False)
    monkeypatch.setattr(planner, "BINARY", tmp_path)
    monkeypatch.setattr(planner, "PROVIDER_KEY", tmp_path / "key")
    planner.PROVIDER_KEY.write_text("test")


def test_member_plan_grant(monkeypatch, production_planner, board, people):
    from tests.test_board_auth import H, client
    from tests.test_gym_access import UIDS

    path = "/api/plans/generate"
    headers = {**H, "Origin": "https://testserver"}
    goal = {"goal": "Study algorithms"}
    member = people["bob"]
    calls = []

    def run(config, prompt):
        calls.append(prompt)
        doc = {"title": "Algorithms", "days": [{"title": "Practice", "steps": [1]}]}
        return json.dumps({"type": "text", "part": {"text": json.dumps(doc)}})

    monkeypatch.setattr(planner, "run", run)
    for value in (False, "true", 1):
        board.store.set("study_chat_access", UIDS["bob"], {"can_generate_plans": value})
        assert "can_generate_plans" not in member.get("/api/me").json()
        assert member.post(path, json=goal, headers=headers).status_code == 403
    board.store.set("study_chat_access", UIDS["bob"], {"can_generate_plans": True, "gyms": ["algo"]})
    me = member.get("/api/me").json()
    assert me["can_generate_plans"] is True and me["study_chat_gyms"] == ["algo"]
    assert not me.get("plan_agent") and not me["user"]["is_admin"]
    assert client(board).post(path, json=goal, headers=headers).status_code == 401
    assert people["eve"].post(path, json=goal, headers=headers).status_code == 403
    assert member.post(path, json=goal, headers=H).status_code == 403
    monkeypatch.setenv("GYMHUB_STORE_PREFIX", "staging-")
    assert "can_generate_plans" not in member.get("/api/me").json()
    assert member.post(path, json=goal, headers=headers).status_code == 403
    monkeypatch.delenv("GYMHUB_STORE_PREFIX")
    chat = {"context": "Example", "question": "Why?"}
    for extra in ({}, {"gym": "other"}, {"practice_task": "repo"}):
        assert member.post("/api/plans/chat", json={**chat, **extra}, headers=headers).status_code == 403
    assert not calls
    response = member.post(path, json=goal, headers=headers)
    assert response.status_code == 200 and response.json()["days"][0]["steps"] == ["algo/p"]
    assert member.post(path, json=goal, headers=headers).status_code == 429
    board.store.set("study_chat_access", UIDS["bob"], {"gyms": ["algo"]})
    assert member.post(path, json=goal, headers=headers).status_code == 403
    assert len(calls) == 1


def test_member_chat_is_course_scoped(monkeypatch, production_planner, board, people):
    from tests.test_board_auth import H
    from tests.test_gym_access import UIDS, _gym

    _gym(board, visibility="public")
    _gym(board, "g2", visibility="public")
    member = people["bob"]
    headers = {**H, "Origin": "https://testserver"}
    body = {"gym": "g1", "context": "A worked example", "question": "Why?", "selection": True}
    calls = []

    @contextlib.contextmanager
    def stream(method, url, **options):
        calls.append(options["json"]["model"])
        yield planner.httpx.Response(200, text='data: {"choices":[{"delta":{"content":"A hint."}}]}\ndata: [DONE]\n')

    monkeypatch.setattr(planner, "_upstream", lambda payload, headers, timeout: stream("POST", planner.UPSTREAM, json=payload, headers=headers, timeout=timeout))
    path = "/api/plans/chat"
    board.store.set("study_chat_access", UIDS["bob"], {"gyms": ["g1"]})
    me = member.get("/api/me").json()
    assert me["study_chat_gyms"] == ["g1"] and not me.get("plan_agent")
    assert people["owner"].get("/api/me").json()["plan_agent"]
    assert "study_chat_gyms" not in people["eve"].get("/api/me").json()
    assert people["eve"].post(path, json=body, headers=headers).status_code == 403
    assert member.post("/api/plans/generate", json={"goal": "AI"}, headers=headers).status_code == 403
    for changes in ({"gym": "g2"}, {"gym": None}, {"practice_task": "repo"}):
        assert member.post(path, json={**body, **changes}, headers=headers).status_code == 403
    assert member.post(path, json=body, headers=H).status_code == 403
    board.store.set("gyms", "g1", {"tutor": False}, merge=True)
    assert member.post(path, json=body, headers=headers).status_code == 403
    board.store.set("gyms", "g1", {"tutor": True}, merge=True)
    assert member.post(path, json=body, headers=headers).json() == {"text": "A hint."}
    # A member waits a few seconds between questions; the reply says how long, for the page's countdown.
    waited = member.post(path, json=body, headers=headers)
    assert waited.status_code == 429 and 1 <= int(waited.headers["Retry-After"]) <= planner.CHAT_COOLDOWN
    assert waited.json()["detail"]["retry_after"] == int(waited.headers["Retry-After"])
    assert "ready again in" in waited.json()["detail"]["message"]
    # Admins have no chat cooldown (the per-account gate still allows one question at a time).
    assert people["owner"].post(path, json=body, headers=headers).status_code == 200
    assert people["owner"].post(path, json=body, headers=headers).status_code == 200
    assert calls == ["test.us-west.modal.direct"] * 3
    # A request that fails gives its window back, so the learner can send it again at once.
    board.store.delete("throttle", f"deepseek-chat-{UIDS['bob']}")

    @contextlib.contextmanager
    def failing(method, url, **options):
        calls.append("failed")
        yield planner.httpx.Response(503, text="cold start")

    monkeypatch.setattr(planner, "_upstream", lambda payload, headers, timeout: failing("POST", planner.UPSTREAM))
    failed = member.post(path, json=body, headers=headers)
    assert failed.status_code == 502 and "HTTP 503" in failed.json()["detail"]
    monkeypatch.setattr(planner, "_upstream", lambda payload, headers, timeout: stream("POST", planner.UPSTREAM, json=payload, headers=headers, timeout=timeout))
    assert member.post(path, json=body, headers=headers).json() == {"text": "A hint."}
    calls[:] = calls[:3]
    board.store.set("study_chat_access", UIDS["bob"], {"gyms": []})
    assert member.post(path, json=body, headers=headers).status_code == 403
