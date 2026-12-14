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
from tests.test_gym_access import _gym, people  # noqa: F401  (fixture)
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
    assert llm.get("qwen4").model == "Qwen/Qwen4-35B-A3B"  # Modal's Model API by name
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
    assert [p.id for p in llm.providers()][:5] == ["claude", "openai", "qwen4", "deepseek", "kimi"]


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


def test_admin_picks_the_tutor_model_and_can_compare_per_request(board, people, openai, monkeypatch):
    claude = FakeClaude()
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    monkeypatch.setattr(tutor, "_client", lambda: claude)
    _setup(board)
    owner, eve = people["owner"], people["eve"]
    ai = owner.get("/api/admin/users").json()["ai"]
    assert ai["tutor_provider"] == "claude" and [p["id"] for p in ai["providers"]] == ["claude", "openai"]
    assert ai["chat_provider"] == "planner"
    # Members get Claude and see no per-answer stats; they may not choose a model.
    reply = _ask(eve)
    assert reply.status_code == 200 and "model" not in reply.json() and len(claude.calls) == 1
    assert _ask(eve, provider="openai").status_code == 403
    assert eve.get("/api/my/tutor").json()["provider_label"] == "Claude (Anthropic API)"
    assert "providers" not in eve.get("/api/my/tutor").json()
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
    calls = len(openai)
    assert _ask(eve).json()["text"] == "Check the bound." and len(openai) == calls + 1 and len(claude.calls) == 1
    assert eve.get("/api/my/tutor").json()["usage"]["usd"] == pytest.approx(0.009 + 2.05)
    # Saving only the cap keeps the model.
    assert owner.put("/api/admin/ai", json={"monthly_usd": 30}, headers=H).status_code == 200
    assert tutor.provider_id(board.store) == "openai" and tutor.board_budget(board.store) == 30
    # Without OpenAI's key the tutor is off rather than silently on another model.
    monkeypatch.delenv("OPENAI_API_KEY")
    assert eve.get("/api/gyms/g1").json()["gym"]["tutor"] is False
    assert _ask(eve).status_code == 503


def test_study_chat_can_use_another_provider(monkeypatch, tmp_path, board, openai):
    monkeypatch.setenv("GYMHUB_AUTH", "dev")
    monkeypatch.setattr(planner, "CONFIG", tmp_path / "planner.json")
    monkeypatch.setattr(planner, "BINARY", tmp_path)
    planner.CONFIG.write_text('{"endpoint":"test.us-west.modal.direct"}')
    monkeypatch.setattr(planner, "_upstream", lambda *a, **k: pytest.fail("the planner endpoint was used"))
    store = board.store
    store.set("settings", "ai", {"chat_provider": "openai"})
    body = planner.Question(context="Transpose axes", question="How big is float32?")
    assert planner.chat(request(), body, store, None) == {"text": "Check the bound."}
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

    assert asyncio.run(read()) == [{"text": "Check "}, {"text": "the bound."}, {"done": True}]
    assert not planner.BUSY.locked()
