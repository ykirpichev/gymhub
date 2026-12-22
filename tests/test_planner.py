"""No network or credentials needed. Optional harness test uses a loopback stub."""
import asyncio
import contextlib
import json

import pytest
from fastapi import HTTPException
from pydantic import ValidationError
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
    assert "short Markdown paragraphs" in prompts[0] and "Use plain text" not in prompts[0]
    planner.chat(request(), planner.Question(**data, selection=True), None, None)
    assert "only the learner’s selection" in prompts[-1]
    assert "Markdown" in prompts[-1] and "Use plain text" not in prompts[-1]
    assert "language tag" in prompts[-1] and "expected output" in prompts[-1]
    assert json.loads(prompts[-1].splitlines()[-1]) == data
    for paper in ("loopserve", "rsi-drift", "lento-1-0", "arxiv-2701-10000"):
        rules, material, _ = planner.chat_prompt(planner.Question(**data, selection=True, paper=paper))
        assert "reading companion" in rules and "[p. N]" in rules and json.loads(material) == data
    with pytest.raises(ValidationError):
        planner.Question(**data, selection=True, paper="../invalid")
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
    board.store.set("study_chat_access", UIDS["bob"], {"can_generate_plans": False})
    assert "can_generate_plans" not in member.get("/api/me").json()
    assert member.post(path, json=goal, headers=headers).status_code == 403
    # Every member has both features unless an operator turned one off.
    board.store.delete("study_chat_access", UIDS["bob"])
    me = member.get("/api/me").json()
    assert me["can_generate_plans"] is True and me["study_chat"] is True
    assert not me.get("plan_agent") and not me["user"]["is_admin"]
    assert client(board).post(path, json=goal, headers=headers).status_code == 401
    assert member.post(path, json=goal, headers=H).status_code == 403
    monkeypatch.setenv("GYMHUB_STORE_PREFIX", "staging-")
    assert "can_generate_plans" not in member.get("/api/me").json()
    assert member.post(path, json=goal, headers=headers).status_code == 403
    monkeypatch.delenv("GYMHUB_STORE_PREFIX")
    chat = {"context": "Example", "question": "Why?"}
    for extra in ({}, {"gym": "other"}, {"practice_task": "repo"}):
        assert member.post("/api/plans/chat", json={**chat, **extra}, headers=headers).status_code in (403, 404)
    assert not calls
    response = member.post(path, json=goal, headers=headers)
    assert response.status_code == 200 and response.json()["days"][0]["steps"] == ["algo/p"]
    assert member.post(path, json=goal, headers=headers).status_code == 429
    assert len(calls) == 1
    # DeepSeek plans count toward the board's monthly cap, and a day has a limit.
    assert 0 < planner.tutor.board_usage(board.store)["usd"] < 0.05
    key = f"deepseek-plan-{UIDS['bob']}"
    for _ in range(planner.MEMBER_PLANS_PER_DAY - 1):
        board.store.delete("throttle", key)
        assert member.post(path, json=goal, headers=headers).status_code == 200
    board.store.delete("throttle", key)
    full = member.post(path, json=goal, headers=headers)
    assert full.status_code == 429 and "today's 5 study plans" in full.json()["detail"]
    board.store.delete("throttle", f"plans-today-{UIDS['bob']}")
    board.store.set("settings", "ai", {"monthly_usd": 0.001})
    capped = member.post(path, json=goal, headers=headers)
    assert capped.status_code == 429 and "AI budget" in capped.json()["detail"]
    assert len(calls) == planner.MEMBER_PLANS_PER_DAY


def test_member_chat_needs_an_open_course(monkeypatch, production_planner, board, people):
    from tests.test_board_auth import H
    from tests.test_gym_access import UIDS, _gym

    _gym(board, visibility="public")
    _gym(board, "g2", visibility="private")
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
    me = member.get("/api/me").json()
    assert me["study_chat"] is True and not me.get("plan_agent")
    assert people["owner"].get("/api/me").json()["plan_agent"]
    for changes in ({"gym": "g2"}, {"gym": None}, {"practice_task": "repo"}):
        assert member.post(path, json={**body, **changes}, headers=headers).status_code in (403, 404)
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
    # Members' questions stop at the board's monthly cap and at a daily limit.
    assert 0 < planner.tutor.board_usage(board.store)["usd"] < 0.05
    cooldown = f"deepseek-chat-{UIDS['bob']}"
    board.store.delete("throttle", cooldown)
    board.store.set("settings", "ai", {"monthly_usd": 0.001})
    assert "AI budget" in member.post(path, json=body, headers=headers).json()["detail"]
    board.store.delete("settings", "ai")
    monkeypatch.setattr(planner, "MEMBER_CHATS_PER_DAY", 1)
    assert "today's 1 study questions" in member.post(path, json=body, headers=headers).json()["detail"]
    board.store.set("study_chat_access", UIDS["bob"], {"study_chat": False})
    assert "study_chat" not in member.get("/api/me").json()
    assert member.post(path, json=body, headers=headers).status_code == 403


def _prod(monkeypatch, tmp_path):
    """A production-shaped board where the owner may generate plans; returns (request, owner, store)."""
    from gymhub.store import SqliteStore

    owner = planner.auth.User("1", "owner@example.com", role="admin")
    monkeypatch.setattr(planner, "BINARY", tmp_path)
    secret = tmp_path / "inference"
    secret.write_text("test-key")
    monkeypatch.setattr(planner, "PROVIDER_KEY", secret)
    monkeypatch.delenv("GYMHUB_STORE_PREFIX", raising=False)
    monkeypatch.delenv("GYMHUB_PLAN_MODELS", raising=False)
    for name, value in {"GYMHUB_AUTH": "app", "GYMHUB_PUBLIC_URL": "https://gymhub.dev", "K_SERVICE": "gymhub-board",
                        "GYMHUB_ADMIN_EMAILS": owner.email, "GYMHUB_PLANNER_ENDPOINT": "test.us-west.modal.direct",
                        "ANTHROPIC_API_KEY": "sk-test", "OPENAI_API_KEY": "sk-test"}.items():
        monkeypatch.setenv(name, value)
    req = Request({"type": "http", "scheme": "https", "path": "/api/plans/generate",
                   "headers": [(b"host", b"gymhub.dev"), (b"origin", b"https://gymhub.dev")]})
    monkeypatch.setattr(planner, "choices", lambda *_: {"gym/a": ["gym"], "gym/b": ["gym"]})
    monkeypatch.setattr(planner, "PLAN_COOLDOWN", 0)
    return req, owner, SqliteStore(str(tmp_path / "test.db"))


def _reply(p, text, **kw):
    reply = planner.llm.Reply(text=text, provider=p.id, model=p.model, input_tokens=4000, output_tokens=900,
                              seconds=12.5, first_token_seconds=1.0, **kw)
    reply.usd = planner.llm.cost(p, reply)
    return reply


@pytest.mark.parametrize("option, invalid", [
    ("days", 0), ("days", 31), ("days", True), ("days", 2.5),
    ("minutes_per_day", 4), ("minutes_per_day", 241), ("minutes_per_day", "20"),
])
def test_schedule_bounds(option, invalid):
    with pytest.raises(ValidationError):
        planner.Goal(goal="attention", **{option: invalid})


def test_schedule_counts_repeated_steps_and_checks_cards():
    items = {"gym/a": ["gym", "Tile", "code", 10]}
    card = dict(title="Recall", minutes=10, lesson="Review", question="Why?", answer="Because")
    goal = planner.Goal(goal="attention", days=3, minutes_per_day=20)

    def decode(steps):
        days = [{"title": "Practice", "steps": values} for values in steps]
        return planner.decode_text(json.dumps({"title": "Plan", "days": days}), items, request_goal=goal)

    assert decode([[1, card], [1, "1"], [card]])["days"][1]["steps"] == ["gym/a", "gym/a"]
    with pytest.raises(HTTPException) as missed:
        decode([[1]])
    assert "requested 3" in missed.value.detail
    with pytest.raises(HTTPException) as over:
        decode([[1], [1, {**card, "minutes": 11}], [1]])
    assert "21 minutes for day 2" in over.value.detail
    for bad in ({"minutes": False}, {"minutes": -1}, {"minutes": 1.5}, {"lesson": "  "}, {"other": 1}):
        with pytest.raises(HTTPException) as invalid:
            decode([[1], [{**card, **bad}], [1]])
        assert invalid.value.status_code == 502


@pytest.mark.parametrize("fallback_minutes", [20, 21])
def test_planner_applies_limits_to_every_provider(monkeypatch, tmp_path, fallback_minutes):
    req, owner, store = _prod(monkeypatch, tmp_path)
    monkeypatch.setattr(planner, "choices", lambda *_: {"gym/a": ["gym", "Tile", "code", 15]})
    monkeypatch.setenv("GYMHUB_PLAN_MODELS", "claude-haiku")
    prompts = []

    def paid(p, system, prompt, **kw):
        prompts.append(prompt)
        return _reply(p, json.dumps({"title": "Too long", "days": [{"title": "A", "steps": [1, 1]}]}))

    def fallback(config, prompt):
        prompts.append(prompt)
        card = dict(title="One", minutes=fallback_minutes, lesson="Read", question="Why?", answer="Because")
        plan = {"title": "Plan", "days": [{"title": "A", "steps": [card]}]}
        return json.dumps({"type": "text", "part": {"text": json.dumps(plan)}})

    monkeypatch.setattr(planner.llm, "complete", paid)
    monkeypatch.setattr(planner, "run", fallback)
    goal = planner.Goal(goal="attention", minutes_per_day=20)
    if fallback_minutes == 20:
        assert planner.generate(req, goal, store, owner)["model"]["provider"] == "planner"
    else:
        with pytest.raises(HTTPException) as over:
            planner.generate(req, goal, store, owner)
        assert "20-minute limit" in over.value.detail
    assert len(prompts) == 2 and all("at most 20 minutes" in p for p in prompts)
    assert "exactly 3 study days" in planner.Goal(goal="attention", days=3).schedule()
    assert planner.Goal(goal="attention").schedule() == ""
    runs = [doc for _, doc in store.recent("plan_runs", "at", 10)]
    assert len(runs) == 2 and sum(r["ok"] for r in runs) == int(fallback_minutes == 20)


def test_plan_models_random_requested_and_fallbacks(monkeypatch, tmp_path):
    import random

    _, _, store = _prod(monkeypatch, tmp_path)
    monkeypatch.delenv("OPENAI_API_KEY")
    seen = {tuple(p.id for p in planner.plan_models(store, rng=random.Random(seed))) for seed in range(30)}
    assert all(len(ids) == planner.PLAN_TRIES and len(set(ids)) == len(ids) for ids in seen)
    assert {ids[0] for ids in seen} == {"claude", "claude-opus", "claude-haiku"}  # no OpenAI key: never GPT
    assert planner.plan_models(store, "claude-haiku")[0].id == "claude-haiku"
    assert planner.plan_models(store, "planner") == []
    with pytest.raises(HTTPException) as err:
        planner.plan_models(store, "openai")
    assert err.value.status_code == 400
    monkeypatch.setenv("GYMHUB_PLAN_MODELS", "claude-haiku")
    assert [p.id for p in planner.plan_models(store)] == ["claude-haiku"]
    monkeypatch.setenv("GYMHUB_PLAN_MODELS", "planner")
    assert planner.plan_models(store) == []
    monkeypatch.delenv("GYMHUB_PLAN_MODELS")
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    assert planner.plan_models(store) == []  # no keys: DeepSeek
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    store.set("settings", "ai", {"monthly_usd": 1})
    planner.tutor.charge_board(store, 1.5)
    assert planner.plan_models(store) == []  # the board's monthly cap: DeepSeek


def test_paid_plan_is_recorded_and_charged_to_the_board(monkeypatch, tmp_path):
    req, owner, store = _prod(monkeypatch, tmp_path)
    plan = {"title": "Graphs", "days": [{"title": "BFS", "steps": [2, 1]}]}
    calls = []

    def complete(p, system, prompt, **kw):
        calls.append((p.id, kw["effort"], kw["max_tokens"]))
        return _reply(p, "```json\n" + json.dumps(plan) + "\n```")

    monkeypatch.setattr(planner.llm, "complete", complete)
    monkeypatch.setattr(planner, "run", lambda *_: pytest.fail("DeepSeek must not run when a paid model answered"))
    out = planner.generate(req, planner.Goal(goal="graphs", provider="claude-haiku"), store, owner)
    assert out["days"][0]["steps"] == ["gym/b", "gym/a"]
    assert out["model"]["provider"] == "claude-haiku" and out["model"]["label"] == "Claude Haiku 5.5"
    assert calls == [("claude-haiku", "fast", planner.OUTPUT_TOKENS)]
    assert planner.tutor.board_usage(store)["usd"] == pytest.approx(out["model"]["usd"], abs=1e-4)
    runs = [doc for _, doc in store.recent("plan_runs", "at", 10)]
    assert len(runs) == 1 and runs[0]["ok"] and runs[0]["goal"] == "graphs" and "uid" not in runs[0]
    assert json.loads(runs[0]["plan"])["title"] == "Graphs" and runs[0]["expire_at"]
    summary = planner.plan_summary(store)
    assert summary["models"] == [{"id": "claude-haiku", "label": "Claude Haiku 5.5", "model": "claude-haiku-5-5",
                                  "plans": 1, "failed": 0, "seconds": 12.5, "usd": round(out["model"]["usd"], 4), "days": 1.0}]
    assert set(summary["choices"]) == {"claude", "claude-opus", "claude-haiku", "openai"}


def test_failed_paid_models_fall_back_to_deepseek(monkeypatch, tmp_path):
    req, owner, store = _prod(monkeypatch, tmp_path)
    tried = []

    def complete(p, system, prompt, **kw):
        tried.append(p.id)
        if len(tried) == 1:
            raise planner.llm.ProviderError("busy", 529)
        return _reply(p, "not a plan")

    monkeypatch.setattr(planner.llm, "complete", complete)
    monkeypatch.setattr(planner, "run", lambda config, prompt: json.dumps(
        {"type": "text", "part": {"text": json.dumps({"title": "T", "days": [{"title": "D", "steps": [1]}]})}}))
    out = planner.generate(req, planner.Goal(goal="graphs"), store, owner)
    assert len(tried) == planner.PLAN_TRIES and len(set(tried)) == len(tried)
    assert out["model"]["provider"] == "planner" and out["days"][0]["steps"] == ["gym/a"]
    runs = sorted((doc for _, doc in store.recent("plan_runs", "at", 10)), key=lambda d: d["at"])
    assert [(r["ok"], r["error"]) for r in runs] == [(False, "ProviderError"), (False, "unusable plan"), (True, "")]
    assert runs[-1]["fallback"] is True
    rows = {r["id"]: r for r in planner.plan_summary(store)["models"]}
    assert rows["planner"]["plans"] == 1 and rows["planner"]["usd"] is None
    assert sum(r["failed"] for r in rows.values()) == 2


def test_deepseek_only_without_keys(monkeypatch, tmp_path):
    req, owner, store = _prod(monkeypatch, tmp_path)
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    monkeypatch.delenv("OPENAI_API_KEY")
    monkeypatch.setattr(planner.llm, "complete", lambda *a, **k: pytest.fail("no paid model without keys"))
    monkeypatch.setattr(planner, "run", lambda config, prompt: json.dumps(
        {"type": "text", "part": {"text": json.dumps({"title": "T", "days": [{"title": "D", "steps": [2]}]})}}))
    out = planner.generate(req, planner.Goal(goal="graphs"), store, owner)
    assert out["model"]["label"] == planner.PLANNER_LABEL and out["days"][0]["steps"] == ["gym/b"]


def test_member_grants_do_not_allow_premium_models(monkeypatch, production_planner, board, people):
    from tests.test_board_auth import H
    from tests.test_gym_access import UIDS, _gym

    _gym(board, visibility="public")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    board.store.set("settings", "ai", {"chat_provider": "claude-opus", "tutor_provider": "claude-opus"})
    member = people["bob"]
    assert member.get("/api/ai/models").json()["defaults"] == {"chat": "planner", "tutor": "claude-haiku"}
    headers = {**H, "Origin": "https://testserver", "Accept": "application/x-ndjson"}
    for path, data in (
        ("/api/plans/chat", {"gym": "g1", "context": "example", "question": "Why?"}),
        ("/api/plans/generate", {"goal": "Study algorithms"}),
        ("/api/gyms/g1/problems/p/tutor", {"action": "review", "code": "my draft"}),
    ):
        reply = member.post(path, json={**data, "provider": "claude-opus"}, headers=headers)
        assert reply.status_code == 403 and "model" in reply.text, reply.text
    assert member.get("/api/my/tutor").json()["usage"]["requests"] == 0
