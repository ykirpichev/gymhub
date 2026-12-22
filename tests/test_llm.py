"""Pluggable tutor models (gymhub/llm.py): OpenAI-compatible streaming, costs, provider choice on the board.
No network or keys: OpenAI-compatible servers are an httpx MockTransport, Claude is the tutor tests' fake."""

import asyncio
import json

import httpx
import pytest
from fastapi import HTTPException

from gymhub import llm, tutor
from gymhub.board import planner
from tests.test_board_auth import H, board, client, sign_in  # noqa: F401  (fixture)
from tests.test_gym_access import UIDS, _gym, people  # noqa: F401  (fixture)
from tests.test_planner import request
from tests.test_tutor import FakeClaude


def _server(seen, text=("Check ", "the bound."), model="gpt-6.2-sol", status=200):
    def handle(req: httpx.Request):
        seen.append({"url": str(req.url), "auth": req.headers.get("authorization"), "body": json.loads(req.content),
                     "affinity": req.headers.get("modal-routing-affinity-key")})
        if status != 200:
            return httpx.Response(status, text="no")
        events = [{"model": model, "choices": [{"delta": {"reasoning_content": "secret plan"}}]}]
        events += [{"model": model, "choices": [{"delta": {"content": part}}]} for part in text]
        events += [{"model": model, "choices": [{"delta": {}, "finish_reason": "stop"}]},
                   {"model": model, "choices": [], "usage": {"prompt_tokens": 1_000_000, "completion_tokens": 100_000,
                                                             "prompt_tokens_details": {"cached_tokens": 500_000}}}]
        body = "".join(f"data: {json.dumps(e)}\n\n" for e in events) + "data: [DONE]\n\n"
        return httpx.Response(200, text=body, headers={"content-type": "text/event-stream"})
    return httpx.Client(transport=httpx.MockTransport(handle))


@pytest.fixture()
def openai(monkeypatch):
    seen = []
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    monkeypatch.setattr(llm, "shared_client", lambda: _server(seen))
    return seen


def test_openai_streams_visible_text_and_prices_cached_input(openai):
    p = llm.get("openai")
    gen = llm.stream(p, "Be brief.", "Why does it fail?", max_tokens=300)
    assert list(gen) == ["Check ", "the bound."]  # reasoning is never shown
    reply = llm.complete(p, "Be brief.", "Why does it fail?", max_tokens=300)
    assert reply.text == "Check the bound." and reply.stop == "end" and reply.first_token_seconds is not None
    # gpt-6.2-sol: 0.5M uncached * $2 + 0.5M cached * $0.10 + 0.1M output * $10 = 1 + 0.05 + 1
    assert reply.usd == pytest.approx(2.05)
    sent = openai[-1]
    assert sent["url"] == "https://api.openai.com/v1/chat/completions" and sent["auth"] == "Bearer sk-test"
    body = sent["body"]
    assert body["model"] == "gpt-6.2-sol" and body["max_completion_tokens"] == 300 and body["reasoning_effort"] == "low"
    assert body["messages"] == [{"role": "system", "content": "Be brief."}, {"role": "user", "content": "Why does it fail?"}]


def test_modal_models_are_built_in_and_answer_without_thinking(monkeypatch):
    seen = []
    monkeypatch.setattr(llm, "shared_client", lambda: _server(seen, model="x"))
    for name in ("GYMHUB_MODAL_DIRECT_TOKEN", "GYMHUB_MODAL_PROXY_TOKEN", "GYMHUB_QWEN4_ENDPOINT", "GYMHUB_DEEPSEEK_ENDPOINT",
                 "GYMHUB_PLANNER_ENDPOINT", "GYMHUB_HOSTED_MODEL_ENDPOINTS", "GYMHUB_KIMI_ENDPOINT"):
        monkeypatch.delenv(name, raising=False)
    assert not {"qwen4", "deepseek"} & {p.id for p in llm.available()}
    # The hosted agents' DeepSeek endpoint and their token are enough; Qwen4 needs its endpoint named.
    monkeypatch.setenv("GYMHUB_HOSTED_MODEL_ENDPOINTS", json.dumps({"deepseek-v4-1-flash-1017": "ds-1.us-west.modal.direct",
                                                                  "kimi-k3-1-pro": "km-1.us-west.modal.direct"}))
    monkeypatch.setenv("GYMHUB_MODAL_PROXY_TOKEN", "id.agents")
    assert [p.id for p in llm.available() if p.modal()] == ["qwen4", "deepseek", "kimi"]
    assert llm.get("kimi").model == "km-1.us-west.modal.direct"
    # Qwen4 is the shared gymhub-qwen4 endpoint; a bare endpoint name works too. The gateway does not know the
    # Model APIs name "Qwen/Qwen4-35B-A3B" (HTTP 404), so that, or "off", turns it off.
    assert llm.get("qwen4").model == "gymhub-qwen4.us-west.modal.direct"
    monkeypatch.setenv("GYMHUB_QWEN4_ENDPOINT", "my-qwen")
    assert llm.get("qwen4").model == "my-qwen.us-west.modal.direct"
    for value in ("off", "Qwen/Qwen4-35B-A3B"):  # the gateway answers 404 for the model's name
        monkeypatch.setenv("GYMHUB_QWEN4_ENDPOINT", value)
        assert not llm.get("qwen4").configured()
    monkeypatch.setenv("GYMHUB_QWEN4_ENDPOINT", "not a host")
    assert llm.get("qwen4").model == "" and not llm.get("qwen4").configured()
    monkeypatch.setenv("GYMHUB_QWEN4_ENDPOINT", "qw-4.us-west.modal.direct")
    monkeypatch.setenv("GYMHUB_MODAL_DIRECT_TOKEN", "id.tutor")  # the tutor's own token wins
    qwen = llm.get("qwen4")
    reply = llm.complete(qwen, "s", "p", conversation="u1:algo:two-sum")
    sent = seen[-1]
    assert sent["url"] == llm.MODAL_GATEWAY + "/chat/completions" and sent["auth"] == "Bearer id.tutor"
    assert sent["body"]["model"] == "qw-4.us-west.modal.direct"
    assert sent["body"]["chat_template_kwargs"] == {"thinking": False, "enable_thinking": False}
    assert len(sent["affinity"]) == 32 and "u1" not in sent["affinity"]
    llm.complete(qwen, "s", "p", conversation="u1:algo:two-sum")
    assert seen[-1]["affinity"] == sent["affinity"]
    # $0.06/M uncached in, $0.003/M cached, $0.36/M out
    assert reply.usd == pytest.approx(0.5 * 0.06 + 0.5 * 0.003 + 0.1 * 0.36)
    monkeypatch.setenv("GYMHUB_DEEPSEEK_ENDPOINT", "ds-2.us-west.modal.direct")
    assert llm.get("deepseek").model == "ds-2.us-west.modal.direct"
    # An explicit GYMHUB_LLM_PROVIDERS entry replaces a built-in of the same id.
    monkeypatch.setenv("GYMHUB_LLM_PROVIDERS", json.dumps([{"id": "qwen4", "base_url": "https://x.example/v1", "model": "m",
                                                            "key_env": "GYMHUB_QWEN_KEY"}]))
    assert llm.get("qwen4").base_url == "https://x.example/v1"
    assert [p.id for p in llm.providers()][:7] == ["claude", "claude-opus", "claude-haiku", "openai", "openai-astra", "openai-luna", "qwen4"]


def test_chat_gate_serves_several_learners_but_one_reply_each():
    gate = planner._Gate(2)
    assert gate.enter("a") and not gate.enter("a") and gate.enter("b") and not gate.enter("c")
    gate.leave("a")
    assert gate.enter("c") and gate.locked()
    gate.leave("b"), gate.leave("c"), gate.leave("c")
    assert not gate.locked() and gate.enter("a") and gate.enter("b")


def test_dated_snapshots_use_their_models_price():
    p = llm.get("openai")
    reply = llm.Reply("x", "openai", "gpt-6.2-sol-2026-11-01", input_tokens=1_000_000)
    assert llm.cost(p, reply) == pytest.approx(2.0)
    assert llm.cost(p, llm.Reply("x", "openai", "gpt-9", input_tokens=1_000_000)) == pytest.approx(10.0)  # unknown: highest


def test_extra_providers_name_their_key_never_hold_it(monkeypatch):
    good = [{"id": "qwen4", "label": "Qwen4 (Modal)", "base_url": "https://x--qwen.modal.run/v1", "model": "Qwen/Qwen4-35B-A3B-FP8",
             "key_env": "GYMHUB_QWEN_KEY", "gpu_usd_per_hour": 3.6, "params": {"reasoning_effort": "low"}},
            {"id": "deepseek", "base_url": "https://inference.us-west.modal.direct/v1", "model": "deepseek.us-west.modal.direct",
             "key_file": "/var/run/gymhub-planner/inference", "price": {"input": 0.3, "output": 1.0}}]
    qwen, deepseek = llm.from_config(good)
    assert qwen.kind == "openai" and not qwen.configured()
    monkeypatch.setenv("GYMHUB_QWEN_KEY", "k")
    assert qwen.configured() and qwen.key() == "k"
    # A self-hosted model is charged by wall time (100 s on a $3.60/h GPU = $0.10), whatever the tokens.
    assert llm.cost(qwen, llm.Reply("x", "qwen4", qwen.model, input_tokens=10**6, seconds=100)) == pytest.approx(0.10)
    assert llm.cost(deepseek, llm.Reply("x", "deepseek", deepseek.model, input_tokens=10**6, output_tokens=10**6)) == pytest.approx(1.3)
    for bad in ({"id": "x", "base_url": "https://a.b/v1", "model": "m", "api_key": "sk-inline"},  # no key_env/key_file
                {"id": "x", "base_url": "https://a.b/v1", "model": "m", "key_env": "HOME"},
                {"id": "x", "base_url": "https://a.b/v1", "model": "m", "key_file": "/etc/passwd"},
                {"id": "x", "base_url": "http://evil.example/v1", "model": "m", "key_env": "GYMHUB_K"},
                {"id": "Bad Id", "base_url": "https://a.b/v1", "model": "m", "key_env": "GYMHUB_K"},
                {"id": "x", "base_url": "https://a.b/v1", "model": "m", "key_env": "GYMHUB_K", "params": {"model": "other"}}):
        with pytest.raises(ValueError):
            llm.from_config([bad])
    monkeypatch.setenv("GYMHUB_LLM_PROVIDERS", json.dumps(good))
    assert [p.id for p in llm.available()] == ["qwen4"]  # deepseek's key file does not exist here


def test_provider_errors_are_not_answers(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    monkeypatch.setattr(llm, "shared_client", lambda: _server([], status=429))
    with pytest.raises(llm.ProviderError):
        llm.complete(llm.get("openai"), "s", "p")


def _setup(board):
    _gym(board, visibility="public")
    board.store.set("problems", "g1__p", {"statement": "Return the sum.", "hints": ["Use a loop."]}, merge=True)


def _ask(c, **body):
    return c.post("/api/gyms/g1/problems/p/tutor", json={"action": "review", "lang": "python", "code": "def solve(a): return a", **body}, headers=H)


def test_admin_defaults_and_members_only_use_low_cost_models(board, people, openai, monkeypatch):
    claude = FakeClaude()
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    monkeypatch.setattr(tutor, "_client", lambda: claude)
    _setup(board)
    owner, eve = people["owner"], people["eve"]
    ai = owner.get("/api/admin/users").json()["ai"]
    assert ai["tutor_provider"] == "claude"
    assert [p["id"] for p in ai["providers"]] == ["claude", "claude-opus", "claude-haiku", "openai", "openai-astra", "openai-luna"]
    assert ai["chat_provider"] == "planner"
    # A premium default must not leak into member calls, even before the picker loads.
    reply = _ask(eve)
    assert reply.status_code == 200 and reply.json()["model"]["provider"] == "claude-haiku" and len(claude.calls) == 1
    assert claude.calls[-1]["output_config"] == {"effort": "low"} and claude.calls[-1]["model"] == "claude-haiku-5-5"
    assert eve.get("/api/my/tutor").json()["provider_label"] == "Claude Haiku 5.5"
    assert [p["id"] for p in eve.get("/api/my/tutor").json()["providers"]] == ["claude-haiku", "openai-luna"]
    # They pick another model and a deeper effort per request, paid from their own budget.
    spent = eve.get("/api/my/tutor").json()["usage"]["usd"]
    for pid in ("claude", "claude-opus", "openai", "openai-astra", "kimi"):
        assert _ask(eve, provider=pid, effort="deep").status_code == 403
    assert len(claude.calls) == 1 and not openai
    assert _ask(owner, provider="claude-opus", effort="deep").status_code == 200
    assert claude.calls[-1]["model"] == "claude-opus-5-6"
    assert _ask(eve, provider="claude-haiku", effort="deep").status_code == 200
    assert claude.calls[-1]["model"] == "claude-haiku-5-5" and claude.calls[-1]["output_config"] == {"effort": "high"}
    assert claude.calls[-1]["max_tokens"] == llm.THINKING_TOKENS
    assert eve.get("/api/my/tutor").json()["usage"]["usd"] > spent
    assert _ask(eve, effort="extreme").status_code == 422
    mine = _ask(eve, provider="openai-luna", effort="balanced").json()
    assert mine["text"] == "Check the bound." and openai[-1]["body"]["reasoning_effort"] == "medium"
    # A member over their monthly budget is stopped before the call.
    board.store.set("tutor_usage", f"{UIDS['eve']}__{tutor.month()}", {"usd": 10.0})
    assert _ask(eve, provider="openai-luna").status_code == 429
    board.store.set("tutor_usage", f"{UIDS['eve']}__{tutor.month()}", {"usd": 0.0})
    # An admin compares: the same exercise on OpenAI, with speed and cost.
    mine = _ask(owner, provider="openai").json()
    assert mine["text"] == "Check the bound." and mine["model"]["provider"] == "openai" and mine["model"]["usd"] > 0
    assert "def solve(a): return a" in openai[-1]["body"]["messages"][1]["content"]
    assert "patient programming tutor" in openai[-1]["body"]["messages"][0]["content"]
    assert _ask(owner, provider="nope").status_code == 503
    # Switching the board's tutor to OpenAI: every member's request goes there and is charged at its price.
    assert eve.put("/api/admin/ai", json={"monthly_usd": 20, "tutor_provider": "openai"}, headers=H).status_code == 403
    assert owner.put("/api/admin/ai", json={"monthly_usd": 20, "tutor_provider": "missing"}, headers=H).status_code == 400
    assert owner.put("/api/admin/ai", json={"monthly_usd": 20, "tutor_provider": "openai"}, headers=H).status_code == 200
    calls, asked = len(openai), len(claude.calls)
    assert _ask(eve).json()["model"]["provider"] == "claude-haiku"
    assert len(openai) == calls and len(claude.calls) == asked + 1
    assert _ask(owner).json()["model"]["provider"] == "openai"
    # Saving only the cap keeps the model.
    assert owner.put("/api/admin/ai", json={"monthly_usd": 30}, headers=H).status_code == 200
    assert tutor.provider_id(board.store) == "openai" and tutor.board_budget(board.store) == 30
    # Without OpenAI's key the tutor is off rather than silently on another model.
    monkeypatch.delenv("OPENAI_API_KEY")
    assert owner.get("/api/gyms/g1").json()["gym"]["tutor"] is False
    assert _ask(owner).status_code == 503
    assert _ask(eve).json()["model"]["provider"] == "claude-haiku"


def test_study_chat_can_use_another_provider(monkeypatch, tmp_path, board, openai):
    monkeypatch.setenv("GYMHUB_AUTH", "dev")
    monkeypatch.setattr(planner, "CONFIG", tmp_path / "planner.json")
    monkeypatch.setattr(planner, "BINARY", tmp_path)
    planner.CONFIG.write_text('{"endpoint":"test.us-west.modal.direct"}')
    monkeypatch.setattr(planner, "_upstream", lambda *a, **k: pytest.fail("the planner endpoint was used"))
    store = board.store
    store.set("settings", "ai", {"chat_provider": "openai"})
    body = planner.Question(context="Transpose axes", question="How big is float32?")
    assert planner.chat(request(), body, store, None)["text"] == "Check the bound."
    sent = openai[-1]["body"]["messages"]
    assert "math and programming tutor" in sent[0]["content"] and json.loads(sent[1]["content"])["question"] == "How big is float32?"
    assert tutor.board_usage(store)["usd"] == pytest.approx(2.05)
    with pytest.raises(HTTPException) as err:  # the planner's access checks still apply
        planner.chat(request("https://wrong.example"), body, store, None)
    assert err.value.status_code == 403
    req = request()
    req.scope["headers"].append((b"accept", b"application/x-ndjson"))

    async def read():
        reply = planner.chat(req, body, store, None)
        lines = [json.loads(line) async for line in reply.body_iterator]
        await reply.background()
        return lines

    lines = asyncio.run(read())
    assert lines[:2] == [{"text": "Check "}, {"text": "the bound."}] and lines[2]["done"] is True
    assert lines[2]["model"]["provider"] == "openai"
    assert not planner.BUSY.locked()


def test_effort_maps_onto_each_providers_own_control(openai, monkeypatch):
    p = llm.get("openai")
    assert p.efforts == ("fast", "balanced", "deep")
    llm.complete(p, "s", "p", max_tokens=300, effort="deep")
    body = openai[-1]["body"]
    assert body["reasoning_effort"] == "high" and body["max_completion_tokens"] == llm.THINKING_TOKENS
    llm.complete(p, "s", "p", max_tokens=300)  # no effort named: Fast, as before the picker
    assert openai[-1]["body"]["reasoning_effort"] == "low" and openai[-1]["body"]["max_completion_tokens"] == 300
    # The open models on Modal have only thinking off (Fast) or on (Deep); Balanced answers at Fast.
    monkeypatch.setenv("GYMHUB_MODAL_PROXY_TOKEN", "id.agents")
    monkeypatch.setenv("GYMHUB_QWEN4_ENDPOINT", "qw-4.us-west.modal.direct")
    qwen = llm.get("qwen4")
    assert qwen.efforts == ("fast", "deep") and qwen.effort("balanced") == "fast"
    assert qwen.request_params("deep")["chat_template_kwargs"] == {"thinking": True, "enable_thinking": True}
    assert qwen.request_params("balanced")["chat_template_kwargs"] == {"thinking": False, "enable_thinking": False}
    # A model from GYMHUB_LLM_PROVIDERS has one fixed setting and keeps its own params.
    monkeypatch.setenv("GYMHUB_KEY", "k")
    monkeypatch.setenv("GYMHUB_LLM_PROVIDERS", json.dumps([{"id": "local", "base_url": "http://localhost:1/v1", "model": "m",
                                                            "key_env": "GYMHUB_KEY", "params": {"temperature": 0}}]))
    local = llm.get("local")
    assert local.efforts == () and local.request_params("deep") == {"temperature": 0} and not local.thinks("deep")
    # The picker's cost hint grows with effort; an unpriced model shows none.
    hint = p.describe()["usd_per_answer"]
    assert hint["fast"] < hint["balanced"] < hint["deep"]
    assert local.describe()["usd_per_answer"] == {"fast": None}
    assert llm.get("claude").label == "Claude Sonnet 5.6" and p.label == "GPT-6.2 Sol"


def test_picker_lists_models_per_surface_and_members_pay_for_their_pick(monkeypatch, tmp_path, board, openai, people):
    monkeypatch.setattr(planner, "CONFIG", tmp_path / "planner.json")
    monkeypatch.setattr(planner, "BINARY", tmp_path)
    eve = people["eve"]
    found = eve.get("/api/ai/models").json()
    assert [m["id"] for m in found["models"]] == ["openai-luna"] and found["defaults"] == {"chat": "openai-luna", "tutor": "openai-luna"}
    assert found["budget"] == tutor.monthly_budget() and [e["id"] for e in found["efforts"]] == ["fast", "balanced", "deep"]
    assert people["owner"].get("/api/ai/models").json()["budget"] is None
    # With the planner's endpoint, DeepSeek answers the chat (free to members) and the per-token DeepSeek is tutor-only.
    monkeypatch.setenv("GYMHUB_AUTH", "dev")
    planner.CONFIG.write_text('{"endpoint":"test.us-west.modal.direct"}')
    monkeypatch.setenv("GYMHUB_MODAL_PROXY_TOKEN", "id.agents")
    monkeypatch.setenv("GYMHUB_DEEPSEEK_ENDPOINT", "ds-1.us-west.modal.direct")
    found = planner.picker(request(), board.store, is_admin=True)
    surfaces = {m["id"]: m["surfaces"] for m in found["models"]}
    assert surfaces["planner"] == ["chat"] and surfaces["deepseek"] == ["tutor"] and surfaces["openai"] == ["chat", "tutor"]
    assert found["defaults"]["chat"] == "planner"
    # The free DeepSeek shows what an answer costs the board too, at Modal's DeepSeek price.
    free = next(m for m in found["models"] if m["id"] == "planner")
    assert free["included"] and free["usd_per_answer"]["fast"] == pytest.approx(0.00174)
    assert free["usd_per_answer"]["deep"] > free["usd_per_answer"]["fast"]


def test_study_chat_uses_the_learners_pick_and_effort(monkeypatch, tmp_path, board, openai):
    monkeypatch.setenv("GYMHUB_AUTH", "dev")
    monkeypatch.setattr(planner, "CONFIG", tmp_path / "planner.json")
    monkeypatch.setattr(planner, "BINARY", tmp_path)
    planner.CONFIG.write_text('{"endpoint":"test.us-west.modal.direct"}')
    sent = []

    class Upstream:
        status_code = 200

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def iter_lines(self):
            yield 'data: {"choices":[{"delta":{"content":"Deep answer."}}]}'
            yield "data: [DONE]"

    def upstream(payload, headers, timeout):
        sent.append(payload)
        return Upstream()

    monkeypatch.setattr(planner, "_upstream", upstream)
    monkeypatch.setattr(planner, "token", lambda config: "test")
    store = board.store
    deep = planner.Question(context="Transpose axes", question="Why?", effort="deep")
    assert planner.chat(request(), deep, store, None)["text"] == "Deep answer."
    assert sent[-1]["chat_template_kwargs"]["thinking"] is True and sent[-1]["max_tokens"] == planner.OUTPUT_TOKENS
    assert "effort" not in json.loads(sent[-1]["messages"][0]["content"].splitlines()[-1])
    planner.chat(request(), planner.Question(context="Transpose axes", question="Why?"), store, None)
    assert sent[-1]["chat_template_kwargs"]["thinking"] is False and sent[-1]["max_tokens"] == 4096
    # Another model by name, at its own effort.
    picked = planner.Question(context="Transpose axes", question="Why?", provider="openai", effort="balanced")
    assert planner.chat(request(), picked, store, None)["model"]["provider"] == "openai"
    assert openai[-1]["body"]["reasoning_effort"] == "medium"
    with pytest.raises(HTTPException) as err:
        planner.chat(request(), planner.Question(context="x", question="y", provider="kimi"), store, None)
    assert err.value.status_code == 400
    # A member pays for a paid pick from their own budget; over it, they are told to switch.
    member = type("U", (), {"uid": "m1", "is_admin": False, "role": "member"})()
    monkeypatch.setattr(planner, "connection", lambda *a, **k: __import__("contextlib").nullcontext({"endpoint": "e"}))
    with pytest.raises(HTTPException) as err:
        planner.chat(request(), picked, store, member)
    assert err.value.status_code == 403 and tutor.usage(store, "m1")["requests"] == 0
    picked = picked.model_copy(update={"provider": "openai-luna"})
    planner.chat(request(), picked, store, member)
    assert openai[-1]["body"]["model"] == "gpt-6-luna"
    assert tutor.usage(store, "m1")["usd"] > 0
    monkeypatch.setenv("GYMHUB_TUTOR_MONTHLY_USD", "0.01")
    with pytest.raises(HTTPException) as err:
        planner.chat(request(), picked, store, member)
    assert err.value.status_code == 429 and "DeepSeek" in err.value.detail


def test_a_model_that_refuses_says_so_in_the_chat(monkeypatch, tmp_path, board):
    """Modal answered HTTP 404 "unknown inference model" for Qwen4: the learner reads that the model is not
    available and to pick another, both streamed and not, instead of a reply that just vanishes."""
    import contextlib

    monkeypatch.setenv("GYMHUB_AUTH", "dev")
    monkeypatch.setattr(planner, "connection", lambda *a, **k: contextlib.nullcontext({"endpoint": "e"}))
    monkeypatch.setenv("GYMHUB_MODAL_PROXY_TOKEN", "id.agents")
    monkeypatch.setenv("GYMHUB_QWEN4_ENDPOINT", "qw-4.us-west.modal.direct")

    def refuse(*args, **kwargs):
        raise llm.ProviderError('Qwen4 35B-A3B (Modal) answered HTTP 404: {"error":"unknown inference model"}', 404)
        yield  # a generator, like llm.stream

    monkeypatch.setattr(llm, "stream", refuse)
    monkeypatch.setattr(llm, "complete", lambda *a, **k: next(refuse()))
    body = planner.Question(context="Transpose axes", question="Why?", provider="qwen4")
    with pytest.raises(HTTPException) as err:
        planner.chat(request(), body, board.store, None)
    assert err.value.status_code == 502 and "not available right now (HTTP 404)" in err.value.detail
    req = request()
    req.scope["headers"].append((b"accept", b"application/x-ndjson"))
    reply = planner.chat(req, body, board.store, None)

    async def lines():
        return [json.loads(line) async for line in reply.body_iterator]

    [event] = asyncio.run(lines())
    assert "Pick another model" in event["error"] and "HTTP 404" in event["error"]


def test_gpt_models_the_key_can_use_appear_by_themselves(monkeypatch):
    """GPT-6.3 Astra and GPT-6 Luna are built in next to the default GPT-6.2 Sol; any other current GPT model the
    key lists (GET /v1/models) joins them without a code change, priced when the table knows it."""
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    assert {"openai", "openai-astra", "openai-luna"} <= {p.id for p in llm.available()}
    assert llm.get("openai-astra").label == "GPT-6.3 Astra" and llm.get("openai-astra").model == "gpt-6.3-astra"
    assert llm.get("openai-astra").describe()["usd_per_answer"]["fast"] == pytest.approx(0.052)
    listed = ["gpt-6.3-astra", "gpt-6.2-sol", "gpt-6.1-terra", "gpt-6.4-sol", "gpt-6.2-astra-law", "gpt-6.1-terra-2026-10-01",
              "gpt-4.1-mini", "text-embedding-4", "gpt-7-nova"]
    calls = []
    monkeypatch.setattr(llm, "_openai_models", lambda key: calls.append(key) or listed)
    monkeypatch.setattr(llm, "_DISCOVERED", {})
    monkeypatch.setenv("GYMHUB_OPENAI_DISCOVER", "1")
    extra = [p for p in llm.available() if p.id not in ("openai", "openai-astra", "openai-luna") and p.base_url == llm.OPENAI_URL]
    assert [(p.id, p.label) for p in extra] == [("openai-7-nova", "GPT-7 Nova"), ("openai-6-4-sol", "GPT-6.4 Sol"),
                                               ("openai-6-1-terra", "GPT-6.1 Terra")]
    assert llm.get("openai-6-1-terra").describe()["usd_per_answer"]["fast"] == pytest.approx(0.0065)
    assert llm.get("openai-6-4-sol").describe()["usd_per_answer"]["fast"] is None  # not priced yet: no hint
    assert calls == ["sk-test"]  # one listing an hour, whatever the number of pages asking
    monkeypatch.setattr(llm, "_openai_models", lambda key: (_ for _ in ()).throw(httpx.ConnectError("down")))
    monkeypatch.setattr(llm, "_DISCOVERED", {})
    assert [p.id for p in llm.available() if p.base_url == llm.OPENAI_URL] == ["openai", "openai-astra", "openai-luna"]


def test_model_access_requires_a_live_session(board, people, openai):
    _setup(board)
    anon = client(board)
    paths = ("/api/ai/models", "/api/my/tutor")
    for path in paths:
        assert anon.get(path).status_code == 401
    assert _ask(anon, provider="openai-luna").status_code == 401
    for path, data in (("/api/plans/chat", {"context": "sort", "question": "why?"}),
                       ("/api/plans/generate", {"goal": "practice"}),
                       ("/api/papers/read", {"arxiv": "2205.14135"})):
        assert anon.post(path, json=data, headers=H).status_code == 401
    owner = people["owner"]
    assert owner.post("/api/auth/logout", headers=H).status_code == 200
    assert owner.get(paths[0]).status_code == 401
    assert _ask(owner, provider="openai").status_code == 401
    assert not openai


def test_model_allowlist_applies_to_defaults_and_custom_providers(board, people, openai, monkeypatch):
    from gymhub.board import papers

    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    monkeypatch.setenv("GYMHUB_MODAL_PROXY_TOKEN", "test")
    monkeypatch.setenv("GYMHUB_DEEPSEEK_ENDPOINT", "ds")
    monkeypatch.setenv("GYMHUB_KIMI_ENDPOINT", "kimi")
    monkeypatch.setenv("GYMHUB_PLAN_MODELS", "openai,claude-opus,claude-haiku,deepseek")
    board.store.set("settings", "ai", {"chat_provider": "kimi", "tutor_provider": "claude-opus"})
    member, admin = people["ann"], people["owner"]
    expected = {"openai-luna", "claude-haiku", "deepseek", "qwen4"}
    choices = member.get("/api/ai/models").json()
    assert {m["id"] for m in choices["models"]} == expected
    assert set(choices["defaults"].values()) <= expected
    assert {p["id"] for p in member.get("/api/my/tutor").json()["providers"]} == expected
    assert {"kimi", "claude-opus", "openai-astra"} <= {m["id"] for m in admin.get("/api/ai/models").json()["models"]}
    assert planner.chat_provider(board.store, is_admin=False) is None
    assert {p.id for p in planner.plan_models(board.store, is_admin=False)} == {"claude-haiku", "deepseek"}
    assert papers.model(is_admin=False).id in expected
    for pick in (planner.plan_models, planner.chat_provider):
        with pytest.raises(HTTPException) as error:
            pick(board.store, "claude-opus", is_admin=False)
        assert error.value.status_code == 403
    # Custom endpoints cannot take over a low-cost id or claim to be cheap.
    monkeypatch.setenv("GYMHUB_LLM_PROVIDERS", json.dumps([
        {"id": pid, "model": "costly", "base_url": "https://example.com/v1", "key_env": "OPENAI_API_KEY"}
        for pid in expected | {"custom"}]))
    _setup(board)
    assert member.get("/api/ai/models").json()["models"] == []
    assert member.get("/api/my/tutor").json()["provider"] is None
    assert not member.get("/api/gyms/g1").json()["gym"]["tutor"]
    assert _ask(member).status_code == 503
    assert _ask(member, provider="openai-luna").status_code == 403
    assert not openai
