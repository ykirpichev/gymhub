"""Hosted lifecycle + inference contracts. No Modal resources or paid model requests."""

import asyncio
import json
from concurrent.futures import ThreadPoolExecutor

import httpx
import pytest

from gymhub.envtasks import hosted, hosted_gateway as gateway, hosted_runs as runs
from tests.test_board_auth import H, board, client, sign_in  # noqa: F401
from tests.test_envtasks_mcp import Attempt
from tests.test_envtasks_remote import _env  # noqa: F401

pytestmark = pytest.mark.workers_only


@pytest.fixture
def live(board, tmp_path, monkeypatch):
    t = Attempt(board, tmp_path, monkeypatch)
    t.store = board.store
    t.uid = t.store.get("sessions", t.sid)["uid"]
    monkeypatch.setenv("GYMHUB_HOSTED_AGENTS", "pilot")
    monkeypatch.setenv("GYMHUB_HOSTED_SPONSORS", t.uid)
    monkeypatch.setenv("GYMHUB_HOSTED_BOARD_URL", "https://board.example.com")
    monkeypatch.setenv("GYMHUB_OPENCODE_IMAGE", "registry.example/agent@sha256:" + "a" * 64)
    monkeypatch.setenv("GYMHUB_HOSTED_DISPATCH_KEY", "test-dispatch-" + "x" * 32)
    monkeypatch.setenv("GYMHUB_MODAL_PROXY_TOKEN", "test-provider-secret")
    monkeypatch.setenv("GYMHUB_HOSTED_MODEL_ENDPOINTS", json.dumps({
        hosted.DEFAULT_MODEL: "deepseek.us-west.modal.direct", "kimi-k3-1-pro": "kimi.us-west.modal.direct"}))
    monkeypatch.setenv("GYMHUB_HOSTED_VALIDATED", "opencode-" + runs.OPENCODE_VERSION)
    t.body = {"agents": [{"seat": "claude"}, {"seat": "codex"}],
              "limits": {"inference_budget_usd": 5, "max_parallel": 2}}
    t.path = f"/api/env/sessions/{t.sid}/hosted-agents/runs"
    return t


def launched(t):
    return runs.launch(t.store, t.sid, t.uid, t.body, "test-launch")["runs"]


def running(t, rid):
    claim = runs.claim(t.store, t.sid, rid)
    assert not runs.heartbeat(t.store, t.sid, rid, sandbox_id="sb-" + rid)["stop"]
    return claim


def request_body(text="hi", stream=False):
    return {"model": hosted.DEFAULT_MODEL, "messages": [{"role": "user", "content": text}],
            "max_tokens": 100, "stream": stream}


def test_iap_board_queues_without_gateway_secrets_only_for_its_worker(live, monkeypatch):
    monkeypatch.setenv("GYMHUB_AUTH", "iap")
    monkeypatch.setenv("GYMHUB_WORKER_URL", "https://board.example.com")
    monkeypatch.setenv("GYMHUB_OPENCODE_IMAGE", "im-" + "a" * 22)
    monkeypatch.delenv("GYMHUB_HOSTED_DISPATCH_KEY")
    monkeypatch.delenv("GYMHUB_MODAL_PROXY_TOKEN")
    assert runs.settings()["image"] == "im-" + "a" * 22
    assert launched(live)[0]["state"] == "queued"
    monkeypatch.setenv("GYMHUB_WORKER_URL", "https://other.example.com")
    with pytest.raises(runs.Error):
        runs.settings()
    monkeypatch.setenv("GYMHUB_WORKER_URL", "https://board.example.com")
    monkeypatch.setenv("GYMHUB_SURFACE", "workers")
    with pytest.raises(runs.Error):
        runs.settings()


def test_launch_is_idempotent_and_claim_is_single_use(live):
    t = live
    first = t.ann.post(t.path, json=t.body, headers={**H, "Idempotency-Key": "one"})
    assert first.status_code == 200, first.text
    assert first.json() == t.ann.post(t.path, json=t.body, headers={**H, "Idempotency-Key": "one"}).json()
    changed = {**t.body, "limits": {"inference_budget_usd": 10}}
    assert t.ann.post(t.path, json=changed, headers={**H, "Idempotency-Key": "one"}).status_code == 409
    assert t.ann.post(t.path, json=t.body, headers={**H, "Idempotency-Key": "two"}).status_code == 409
    rid = first.json()["runs"][0]["id"]
    def attempt(_):
        try: return runs.claim(t.store, t.sid, rid)
        except runs.Error as exc: return exc.status
    with ThreadPoolExecutor(2) as pool:
        claimed = list(pool.map(attempt, range(2)))
    assert sum(isinstance(x, dict) for x in claimed) == 1 and 409 in claimed
    claim = next(x for x in claimed if isinstance(x, dict))
    stored = json.dumps(t.store.get(runs.COLLECTION, t.sid))
    assert all(token not in stored for token in claim["tokens"].values())
    public = t.ann.get(t.path, headers=H).text
    assert "credentials" not in public and "endpoint" not in public and "image" not in public


def test_ui_catalog_and_separate_launches_share_the_same_limits(live, monkeypatch):
    t = live
    catalog = t.ann.get("/api/me").json()["hosted_agents"]
    assert catalog["launch_available"]
    assert [m["id"] for m in catalog["models"] if m["default"]] == [hosted.DEFAULT_MODEL]
    assert [m["reservation_nano"] for m in catalog["models"]] == [270336000]
    premium = {"agents": [{"seat": "claude", "model": "kimi-k3-1-pro"}]}
    assert t.ann.post(t.path, json=premium, headers={**H, "Idempotency-Key": "blocked"}).status_code == 403
    assert not t.store.get(runs.COLLECTION, t.sid)
    for seat in ("claude", "codex"):
        body = {**t.body, "agents": [{"seat": seat}]}
        reply = t.ann.post(t.path, json=body, headers={**H, "Idempotency-Key": seat})
        assert reply.status_code == 200
    doc = t.ann.get(t.path).json()
    assert doc["max_parallel"] == 2 and len(doc["runs"]) == 2
    assert doc["budget_nano"] == 5_000_000_000
    monkeypatch.delenv("GYMHUB_HOSTED_SPONSORS")
    assert not t.ann.get("/api/me").json()["hosted_agents"]["launch_available"]
    monkeypatch.delenv("GYMHUB_HOSTED_AGENTS")
    assert "hosted_agents" not in t.ann.get("/api/me").json()


def test_global_and_attempt_capacity_fail_closed(live):
    t = live
    t.body["limits"]["max_parallel"] = 1
    rs = launched(t)
    running(t, rs[0]["id"])
    with pytest.raises(runs.Error, match="concurrency"):
        runs.claim(t.store, t.sid, rs[1]["id"])
    # Global limits count leases, not just whichever workers one process knows about.
    t.store.set("hosted_capacity", "pilot", {"slots": {str(i): {"sponsor": t.uid, "until": runs.now() + 60} for i in range(4)}})
    with pytest.raises(runs.Error, match="capacity"):
        runs.claim(t.store, t.sid, rs[1]["id"])


def test_full_attempt_never_takes_an_extra_global_slot_and_waits_for_cleanup(live):
    t = live
    t.body["limits"]["max_parallel"] = 1
    first, second = launched(t)
    rid, waiting = first["id"], second["id"]
    assert len([r for r in runs.sweep(t.store) if r["state"] == "queued"]) == 1
    running(t, rid)
    for _ in range(2):
        with pytest.raises(runs.Error, match="concurrency"):
            runs.claim(t.store, t.sid, waiting)
        assert set(t.store.get("hosted_capacity", "pilot")["slots"]) == {rid}
    runs.stop(t.store, t.sid, rid)
    assert [r["id"] for r in runs.sweep(t.store)] == [rid]
    with pytest.raises(runs.Error, match="concurrency"):
        runs.claim(t.store, t.sid, waiting)
    runs.heartbeat(t.store, t.sid, rid, finished=True)
    assert [r["id"] for r in runs.sweep(t.store)] == [waiting]
    running(t, waiting)
    assert set(t.store.get("hosted_capacity", "pilot")["slots"]) == {waiting}


def test_cancel_between_reservation_and_claim_returns_unused_slot(live, monkeypatch):
    t = live
    rid = launched(t)[0]["id"]
    allocate = runs._capacity

    def reserve_then_cancel(*args):
        allocate(*args)
        runs.stop(t.store, t.sid, rid)

    monkeypatch.setattr(runs, "_capacity", reserve_then_cancel)
    with pytest.raises(runs.Error):
        runs.claim(t.store, t.sid, rid)
    assert not t.store.get("hosted_capacity", "pilot")["slots"]


def test_next_claim_recovers_a_lost_capacity_release(live, monkeypatch):
    t = live
    t.body["limits"]["max_parallel"] = 1
    first, second = launched(t)
    running(t, first["id"])
    monkeypatch.setattr(runs, "_release_capacity", lambda *_: None)
    runs.heartbeat(t.store, t.sid, first["id"], finished=True)
    assert first["id"] in t.store.get("hosted_capacity", "pilot")["slots"]
    running(t, second["id"])
    assert set(t.store.get("hosted_capacity", "pilot")["slots"]) == {second["id"]}


def test_racing_claims_only_reserve_one_slot_for_one_allowed_worker(live, monkeypatch):
    import threading

    t = live
    t.body["limits"]["max_parallel"] = 1
    seats = launched(t)
    barrier = threading.Barrier(2)
    allocate = runs._capacity

    def simultaneous(*args):
        barrier.wait(timeout=5)
        return allocate(*args)

    monkeypatch.setattr(runs, "_capacity", simultaneous)

    def claim(row):
        try:
            return runs.claim(t.store, t.sid, row["id"])["id"]
        except runs.Error as exc:
            assert exc.status == 429
            return None

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(claim, seats))
    assert results.count(None) == 1
    assert set(t.store.get("hosted_capacity", "pilot")["slots"]) == set(results) - {None}


def test_disappearing_claim_cannot_free_a_possibly_running_worker(live, monkeypatch):
    t = live
    t.body["limits"]["max_parallel"] = 1
    first, second = launched(t)
    runs.claim(t.store, t.sid, first["id"])
    at = runs.now()
    monkeypatch.setattr(runs, "now", lambda: at + runs.LEASE_SECONDS + 1)
    assert not runs.sweep(t.store)
    with pytest.raises(runs.Error, match="concurrency"):
        runs.claim(t.store, t.sid, second["id"])
    assert set(t.store.get("hosted_capacity", "pilot")["slots"]) == {first["id"]}


def test_concurrent_reservations_cannot_each_spend_the_shared_budget(live):
    t = live
    t.body["limits"]["inference_budget_usd"] = 0.3
    rs = launched(t)
    for r in rs: running(t, r["id"])
    def reserve(r):
        try: return runs.reserve(t.store, t.sid, r["id"], r["id"], 100)
        except runs.Error as exc: return exc.status
    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(reserve, rs))
    assert sum(isinstance(x, str) for x in results) == 1 and 402 in results
    ledger = t.store.get(runs.COLLECTION, t.sid)
    assert ledger["reserved_nano"] <= ledger["budget_nano"]
    req = next(x for x in results if isinstance(x, str))
    usage = {"prompt_tokens": 1000, "completion_tokens": 100, "prompt_tokens_details": {"cached_tokens": 500}}
    runs.settle(t.store, t.sid, req, usage)
    runs.settle(t.store, t.sid, req, usage)
    ledger = t.store.get(runs.COLLECTION, t.sid)
    assert ledger["spent_nano"] == 227500 and ledger["reserved_nano"] == 0
    rid = ledger["requests"][req]["run"]
    with pytest.raises(runs.Error, match="already accepted"):
        runs.reserve(t.store, t.sid, rid, rid, 100)


@pytest.mark.parametrize("usage", [None, {}, {"prompt_tokens": -1, "completion_tokens": 1},
                                  {"prompt_tokens": 1, "completion_tokens": True},
                                  {"prompt_tokens": 1, "completion_tokens": 1, "prompt_tokens_details": {"cached_tokens": 2}}])
def test_unknown_usage_is_retained_and_cannot_be_retried(live, usage):
    t = live
    rid = launched(t)[0]["id"]
    running(t, rid)
    req = runs.reserve(t.store, t.sid, rid, "request", 100)
    before = t.store.get(runs.COLLECTION, t.sid)["reserved_nano"]
    runs.settle(t.store, t.sid, req, usage)
    assert t.store.get(runs.COLLECTION, t.sid)["reserved_nano"] == before
    with pytest.raises(runs.Error):
        runs.reserve(t.store, t.sid, rid, "different-retry", 100)


def test_provider_bound_violation_freezes_the_attempt_without_hiding_cost(live):
    t = live
    rs = launched(t)
    for run in rs: running(t, run["id"])
    req = runs.reserve(t.store, t.sid, rs[0]["id"], "request", 100)
    runs.settle(t.store, t.sid, req, {"prompt_tokens": 1_048_577, "completion_tokens": 101})
    ledger = t.store.get(runs.COLLECTION, t.sid)
    assert ledger["blocked"] and ledger["spent_nano"] > 0
    with pytest.raises(runs.Error):
        runs.reserve(t.store, t.sid, rs[1]["id"], "another", 100)


def test_scopes_stop_and_lease_expiry_are_enforced(live, monkeypatch):
    t = live
    rid = launched(t)[0]["id"]
    claim = running(t, rid)
    for scope in ("control", "mcp"):
        with pytest.raises(runs.Error):
            runs.authenticate(t.store, claim["tokens"][scope], "inference", t.sid, rid)
    with pytest.raises(runs.Error):
        runs.authenticate(t.store, claim["tokens"]["inference"], "inference", "another-attempt", rid)
    stop = t.ann.post(t.path + f"/{rid}/stop", headers=H)
    assert stop.status_code == 200
    with pytest.raises(runs.Error):
        runs.authenticate(t.store, claim["tokens"]["inference"], "inference", t.sid, rid)
    assert runs.heartbeat(t.store, t.sid, rid)["stop"]
    # A restart cannot reset either the spent amount or original deadline.
    original = t.store.get(runs.COLLECTION, t.sid)
    t.body["agents"] = [{"seat": "claude"}, {"seat": "cursor"}]
    runs.launch(t.store, t.sid, t.uid, t.body, "restart")
    assert t.store.get(runs.COLLECTION, t.sid)["deadline"] == original["deadline"]
    monkeypatch.setattr(runs, "now", lambda: original["deadline"] + 1)
    outbox = runs.sweep(t.store)
    assert all(r["state"] not in runs.ACTIVE for r in outbox)


@pytest.mark.parametrize("change", ["account", "roster", "role", "attempt", "kill_switch"])
def test_running_authority_is_fresh(live, monkeypatch, change):
    t = live
    rid = launched(t)[0]["id"]
    claim = running(t, rid)
    if change == "account": t.store.set("users", t.uid, {"status": "disabled"}, merge=True)
    if change == "roster":
        entrant = t.store.get("entrants", t.tid)
        entrant["members"] = [m for m in entrant["members"] if m["id"] != "claude"]
        t.store.set("entrants", t.tid, entrant)
    if change == "role":
        session = t.store.get("sessions", t.sid)
        session["team"]["roles"]["claude"] = ["lead", "worker"]
        t.store.set("sessions", t.sid, session)
    if change == "attempt": t.store.set("sessions", t.sid, {"state": "cancelled"}, merge=True)
    if change == "kill_switch": monkeypatch.setenv("GYMHUB_HOSTED_AGENTS", "preview")
    with pytest.raises(runs.Error):
        runs.authenticate(t.store, claim["tokens"]["inference"], "inference", t.sid, rid)
    assert runs.heartbeat(t.store, t.sid, rid)["stop"]


def test_hosted_mcp_cannot_submit_or_impersonate_and_worker_surface_is_scoped(live, monkeypatch):
    t = live
    rid = launched(t)[0]["id"]
    claim = running(t, rid)
    agent = client(t.board)
    agent.headers["Authorization"] = "Bearer " + claim["tokens"]["mcp"]
    path = f"/api/env/hosted/{t.sid}/{rid}/mcp"
    monkeypatch.setenv("GYMHUB_SURFACE", "workers")
    def rpc(name, args=None):
        return agent.post(path, json={"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                     "params": {"name": name, "arguments": args or {}}})
    assert rpc("submit_main").json()["result"]["isError"]
    assert rpc("team", {"as": "codex"}).json()["result"]["isError"]
    assert not rpc("team").json()["result"]["isError"]
    assert agent.get(t.path).status_code == 404
    assert agent.post(f"/api/env/mcp/{t.sid}", json={}, headers=H).status_code == 404
    assert agent.post("/api/env/hosted-worker/poll", headers=H).status_code == 404
    listed = agent.post(path, json={"jsonrpc": "2.0", "id": 2, "method": "tools/list"}).json()["result"]["tools"]
    assert "submit_main" not in {tool["name"] for tool in listed}
    assert all("as" not in tool["inputSchema"]["properties"] for tool in listed)


def mock_provider(monkeypatch, handler):
    monkeypatch.setattr(gateway, "client", lambda: httpx.AsyncClient(transport=httpx.MockTransport(handler)))


def test_gateway_rewrites_upstream_and_meters_cached_usage(live, monkeypatch):
    t = live
    rid = launched(t)[0]["id"]
    claim = running(t, rid)
    calls = []
    def upstream(request):
        calls.append(request)
        assert request.url == gateway.UPSTREAM
        assert request.headers["authorization"] == "Bearer test-provider-secret"
        sent = json.loads(request.content)
        assert sent["model"] == "deepseek.us-west.modal.direct" and sent["max_tokens"] == 100
        return httpx.Response(200, json={"model": sent["model"], "choices": [],
                                       "usage": {"prompt_tokens": 1000, "completion_tokens": 100}})
    mock_provider(monkeypatch, upstream)
    path = f"/api/env/hosted/{t.sid}/{rid}/v1/chat/completions"
    headers = {"Authorization": "Bearer " + claim["tokens"]["inference"]}
    c = client(t.board)
    reply = c.post(path, json=request_body(), headers=headers)
    assert reply.status_code == 200, reply.text
    assert reply.json()["model"] == hosted.DEFAULT_MODEL
    assert c.post(path, json=request_body(), headers=headers).status_code == 409
    assert len(calls) == 1
    assert t.store.get(runs.COLLECTION, t.sid)["spent_nano"] == 350000
    status = t.ann.get(t.path).json()
    visible = {r["id"]: (r["calls"], r["tokens"]) for r in status["runs"]}
    assert visible[rid] == (1, 1100) and sum(c for c, _ in visible.values()) == 1
    assert "requests" not in status
    for extra in ({"model": "kimi-k3-1-pro"}, {"n": 2}, {"max_tokens": 100000}, {"base_url": "https://evil.example"}):
        assert c.post(path, json={**request_body("other"), **extra}, headers=headers).status_code == 400
    assert len(calls) == 1


@pytest.mark.parametrize("complete", [True, False])
def test_stream_requires_final_usage_and_done(live, monkeypatch, complete):
    t = live
    rid = launched(t)[0]["id"]
    claim = running(t, rid)
    content = 'data: {"model":"internal","choices":[{"delta":{"content":"hi"}}]}\n\n'
    if complete:
        content += 'data: {"choices":[],"usage":{"prompt_tokens":100,"completion_tokens":2}}\n\ndata: [DONE]\n\n'
    mock_provider(monkeypatch, lambda request: httpx.Response(200, text=content))
    async def exercise():
        reply = await gateway.response(t.store, t.sid, rid, claim["tokens"]["inference"], request_body(stream=True))
        return "".join([part async for part in reply.body_iterator])
    output = asyncio.run(exercise())
    doc = t.store.get(runs.COLLECTION, t.sid)
    if complete:
        assert doc["reserved_nano"] == 0 and doc["spent_nano"] == 27000
        assert "gateway_error" not in output
    else:
        assert doc["reserved_nano"] > 0 and doc["runs"][rid]["state"] == "failed"
        assert "gateway_error" in output


def test_stop_interrupts_a_provider_waiting_for_headers(live, monkeypatch):
    t = live
    rid = launched(t)[0]["id"]
    claim = running(t, rid)
    cancelled = []
    async def hanging(request):
        runs.stop(t.store, t.sid, rid)
        try:
            await asyncio.sleep(60)
        finally:
            cancelled.append(True)
    mock_provider(monkeypatch, hanging)
    async def exercise():
        with pytest.raises(runs.Error):
            await gateway.response(t.store, t.sid, rid, claim["tokens"]["inference"], request_body())
    asyncio.run(exercise())
    assert cancelled and t.store.get(runs.COLLECTION, t.sid)["reserved_nano"] > 0


def test_gateway_does_not_contact_provider_without_reservation(live, monkeypatch):
    t = live
    t.body["limits"]["inference_budget_usd"] = 0.01
    rid = launched(t)[0]["id"]
    claim = running(t, rid)
    monkeypatch.setattr(gateway, "client", lambda: pytest.fail("No provider access without budget"))
    async def exercise():
        with pytest.raises(runs.Error) as exc:
            await gateway.response(t.store, t.sid, rid, claim["tokens"]["inference"], request_body())
        assert exc.value.status == 402
    asyncio.run(exercise())


def test_lost_dispatch_claim_is_never_reissued_and_capacity_is_retained(live, monkeypatch):
    t = live
    rid = launched(t)[0]["id"]
    claim = runs.claim(t.store, t.sid, rid)
    at = runs.now()
    monkeypatch.setattr(runs, "now", lambda: at + runs.LEASE_SECONDS + 1)
    runs.sweep(t.store)
    with pytest.raises(runs.Error):
        runs.claim(t.store, t.sid, rid)
    assert rid in t.store.get("hosted_capacity", "pilot")["slots"]
    assert runs.authenticate(t.store, claim["tokens"]["control"], "control", t.sid, rid, active=False)


def test_unidentified_creation_failure_cannot_certify_cleanup(live):
    t = live
    rid = launched(t)[0]["id"]
    runs.claim(t.store, t.sid, rid)
    runs.heartbeat(t.store, t.sid, rid, finished=True, failed=True)
    run = t.store.get(runs.COLLECTION, t.sid)["runs"][rid]
    assert run["state"] == "failed" and not run.get("cleaned") and "cleaned_at" not in run
    assert rid in t.store.get("hosted_capacity", "pilot")["slots"]


def test_cleanup_releases_capacity_but_never_refunds_a_late_charge(live):
    t = live
    rid = launched(t)[0]["id"]
    running(t, rid)
    req = runs.reserve(t.store, t.sid, rid, "in-flight", 100)
    runs.stop(t.store, t.sid, rid)
    runs.heartbeat(t.store, t.sid, rid, finished=True)
    assert rid not in t.store.get("hosted_capacity", "pilot")["slots"]
    runs.settle(t.store, t.sid, req, {"prompt_tokens": 100, "completion_tokens": 100})
    run = t.store.get(runs.COLLECTION, t.sid)["runs"][rid]
    assert run["state"] == "stopped" and run["spent_nano"] == 125000 and run["reserved_nano"] == 0


def test_client_disconnect_during_stream_retains_charge(live, monkeypatch):
    t = live
    rid = launched(t)[0]["id"]
    claim = running(t, rid)
    mock_provider(monkeypatch, lambda request: httpx.Response(200, text='data: {"choices":[]}\n\n'))
    async def exercise():
        response = await gateway.response(t.store, t.sid, rid, claim["tokens"]["inference"], request_body(stream=True))
        await anext(response.body_iterator)
        await response.body_iterator.aclose()
    asyncio.run(exercise())
    doc = t.store.get(runs.COLLECTION, t.sid)
    assert doc["reserved_nano"] > 0 and doc["runs"][rid]["billing_state"] == "usage_unknown"


def test_unterminated_sse_line_is_bounded_before_decoding(live, monkeypatch):
    t = live
    rid = launched(t)[0]["id"]
    claim = running(t, rid)
    mock_provider(monkeypatch, lambda request: httpx.Response(200, text="x" * (gateway.MAX_FRAME + 1)))
    async def exercise():
        reply = await gateway.response(t.store, t.sid, rid, claim["tokens"]["inference"], request_body(stream=True))
        return "".join([part async for part in reply.body_iterator])
    assert "gateway_error" in asyncio.run(exercise())
    assert t.store.get(runs.COLLECTION, t.sid)["reserved_nano"] > 0


def test_provider_error_and_dispatcher_secrets_never_reach_user(live, monkeypatch):
    t = live
    rid = launched(t)[0]["id"]
    claim = running(t, rid)
    mock_provider(monkeypatch, lambda request: httpx.Response(500, text="test-provider-secret"))
    path = f"/api/env/hosted/{t.sid}/{rid}/v1/chat/completions"
    reply = client(t.board).post(path, json=request_body(), headers={"Authorization": "Bearer " + claim["tokens"]["inference"]})
    assert reply.status_code == 502 and "test-provider-secret" not in reply.text
    assert t.store.get(runs.COLLECTION, t.sid)["reserved_nano"] > 0
    assert t.ann.post("/api/env/hosted-worker/poll", headers=H).status_code == 401


@pytest.mark.parametrize("setting,value", [
    ("GYMHUB_HOSTED_AGENTS", "preview"), ("GYMHUB_OPENCODE_IMAGE", "agent:latest"),
    ("GYMHUB_HOSTED_VALIDATED", ""), ("GYMHUB_HOSTED_BOARD_URL", "https://board.example.com:bad"),
    ("GYMHUB_HOSTED_MODEL_ENDPOINTS", '{}'), ("GYMHUB_HOSTED_SPONSORS", "someone-else"),
])
def test_unconfigured_launch_fails_before_any_run_exists(live, monkeypatch, setting, value):
    t = live
    monkeypatch.setenv(setting, value)
    with pytest.raises(runs.Error): launched(t)
    assert t.store.get(runs.COLLECTION, t.sid) is None


@pytest.mark.parametrize("pending", [False, True])
def test_merge_completes_only_the_hosted_author_after_approval(live, pending):
    from tests.test_envtasks_remote import _complete, _lease, _started
    from tests.test_envtasks_teamwork import _check, _tar

    t = live
    author, peer = launched(t)
    rid = author["id"]
    claim = running(t, rid)
    running(t, peer["id"])
    agent = client(t.board)
    agent.headers["Authorization"] = "Bearer " + claim["tokens"]["mcp"]

    def tool(name, **args):
        return agent.post(f"/api/env/hosted/{t.sid}/{rid}/mcp",
                          json={"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                "params": {"name": name, "arguments": args}})

    assert not tool("take_card", card="limiter").json()["result"]["isError"]
    tool("run", command="pytest")
    _started(t.host, _lease(t.host), "sb-claude")
    # The client cannot substitute another agent's id in tool arguments.
    assert not tool("request_merge", card="limiter", changed="fix", hosted_run_id=peer["id"]).json()["result"]["isError"]
    job = _lease(t.host)
    assert t.store.get("jobs", job["id"])["hosted_run_id"] == rid
    up = t.host.post(f"/v1/worker/jobs/{job['id']}/workspace",
                     content=_tar({**t.base, "ratelimit/limiter.py": b"BURST = 20\n"}),
                     headers={"Content-Type": "application/x-tar"})
    assert up.status_code == 200
    _complete(t.host, job, {"status": "done", "ok": True, "output": "saved"})
    _check(t.host, {"part_limiter": 1, "part_smoke": 0, "system": 0})
    merge = t.ann.get(t.url, headers=H).json()["team"]["merges"][-1]
    assert merge["state"] == "awaiting_review"
    assert not runs.heartbeat(t.store, t.sid, rid)["stop"]
    if pending:
        req = runs.reserve(t.store, t.sid, rid, "before merge", 100)
    review = t.ann.post(f"{t.url}/merges/{merge['merge_id']}/review", json={"approve": True}, headers=H)
    assert review.status_code == 200, review.text
    assert tool("team").status_code == 409
    with pytest.raises(runs.Error):
        runs.reserve(t.store, t.sid, rid, "after merge", 100)
    if pending:
        assert not runs.heartbeat(t.store, t.sid, rid)["stop"]
        runs.settle(t.store, t.sid, req, {"prompt_tokens": 50, "completion_tokens": 10})
    assert runs.heartbeat(t.store, t.sid, rid) == {"stop": True, "state": "completed"}
    runs.heartbeat(t.store, t.sid, rid, finished=True, failed=True)
    assert not runs.heartbeat(t.store, t.sid, peer["id"])["stop"]
    original = t.store.get(runs.COLLECTION, t.sid)
    assert original["runs"][rid]["reason"] == "merged" and not original["reserved_nano"]
    t.body["agents"] = [{"seat": author["seat"]}]
    new = runs.launch(t.store, t.sid, t.uid, t.body, "restart")["runs"][0]
    running(t, new["id"])
    runs.complete_merge(t.store, t.store.get("merges", merge["merge_id"]))
    assert not runs.heartbeat(t.store, t.sid, new["id"])["stop"]


def test_historical_cost_counts_only_settled_calls_and_preserves_unreported_seats(live, monkeypatch):
    from gymhub.envtasks import budget, routes

    t = live
    session = t.store.get("sessions", t.sid)
    seats = [m["id"] for m in session["entrant"]["members"] if m["kind"] == "agent"]
    start = runs.now()
    monkeypatch.setattr(runs, "now", lambda: start)
    t.body["agents"] = [{"seat": seat} for seat in seats]
    agents = launched(t)
    rid = agents[0]["id"]
    running(t, rid)
    req = runs.reserve(t.store, t.sid, rid, "paid", 100)
    pending = budget.summary(t.store, session, 60000, None)
    assert pending["cost_usd"] is None and pending["usd_hosted"] == 0 and pending["hosted_pending"]
    runs.settle(t.store, t.sid, req, {"prompt_tokens": 1000, "completion_tokens": 100})
    final = budget.summary(t.store, session, 60000, None)
    assert final["usd_hosted"] == 0.00035 and final["usd_declared"] is None
    assert final["cost_usd"] == 0.00135 and not final["hosted_pending"]
    session["submission_id"] = "historical"
    for usage in (pending, {"cost_usd": None, "budget": budget.DEFAULT}):
        t.store.set("results", "historical", {"elapsed_ms": 60000, "usage": usage})
        assert routes._session_view(t.store, session)["result"]["usage"] == final
    session["entrant"]["members"].append({"kind": "agent", "id": "self_run"})
    assert budget.summary(t.store, session, 60000, None)["cost_usd"] is None
    mixed = budget.summary(t.store, session, 60000, 2, original_budget={**budget.DEFAULT, "usd": 2.001349999})
    assert mixed["cost_usd"] == 2.00135 and mixed["usd_declared"] == 2 and mixed["over"] == ["usd"]


def test_compute_excludes_queue_tracks_cleanup_and_preserves_inference_cap(live, monkeypatch):
    from gymhub.envtasks import budget

    t = live
    clock = int(runs.now())
    monkeypatch.setattr(runs, "now", lambda: clock)
    session = t.store.get("sessions", t.sid)
    t.body["agents"] = [{"seat": m["id"]} for m in session["entrant"]["members"] if m["kind"] == "agent"]
    first, second, queued = launched(t)
    rid = first["id"]

    def status():
        return t.ann.get(t.path, headers=H).json()

    clock += 40
    before = status()
    assert before["usage"]["usd_worker"] == before["usage"]["usd_controller"] == 0
    runs.claim(t.store, t.sid, rid)
    clock += 10
    assert status()["usage"]["usd_controller"] == 0.000021925
    runs.heartbeat(t.store, t.sid, rid, sandbox_id="sb-one")
    clock += 20
    runs.heartbeat(t.store, t.sid, rid, sandbox_id="sb-one")
    running(t, second["id"])
    clock += 30
    runs.stop(t.store, t.sid, rid)
    runs.stop(t.store, t.sid, queued["id"])
    clock += 2
    runs.heartbeat(t.store, t.sid, rid, finished=True, failed=True)
    clock += 6
    runs.heartbeat(t.store, t.sid, rid, finished=True, failed=True)
    runs.heartbeat(t.store, t.sid, second["id"], finished=True)
    later = status()
    # 52 + 38 worker seconds, 62 + 38 supervisor seconds. No time from the queue.
    assert later["usage"]["usd_worker"] == 0.0047484
    assert later["usage"]["usd_controller"] == 0.00021925
    assert later["spent_nano"] == later["reserved_nano"] == 0
    assert before["budget_nano"] == later["budget_nano"]
    t.body["agents"] = [{"seat": first["seat"]}]
    retry = runs.launch(t.store, t.sid, t.uid, t.body, "retry")["runs"][0]
    runs.claim(t.store, t.sid, retry["id"])
    clock += 10
    runs.heartbeat(t.store, t.sid, retry["id"], finished=True, failed=True)
    # Failed provisioning uses controller time only. Compare the exact sum before rounding.
    usage = budget.summary(t.store, session, 60000, None, original_budget={**budget.DEFAULT, "usd": 0.00598955})
    assert usage["usd_controller"] == 0.000241175
    assert usage["usd_worker"] == 0.0047484
    assert usage["cost_usd"] == 0.00599 and usage["over"] == ["usd"]
    exact = budget.summary(t.store, session, 60000, None, original_budget={**budget.DEFAULT, "usd": 0.005989575})
    assert not exact["over"]


def test_legacy_compute_uses_recorded_worker_interval_without_counting_mirrored_spend(live):
    from gymhub.envtasks import budget, routes, spend

    t = live
    session = t.store.get("sessions", t.sid)
    session["submission_id"] = "legacy"
    session["state"] = "completed"
    session["entrant"]["members"] = [m for m in session["entrant"]["members"] if m["id"] in ("claude", t.uid)]
    t.store.set("sessions", t.sid, session)
    t.store.set(runs.COLLECTION, t.sid, {"spent_nano": 5_000_000, "reserved_nano": 0, "runs": {
        "unclaimed": {"seat": "claude", "created_at": 1, "finished_at": 60, "deadline": 100},
        "old": {"seat": "claude", "created_at": 1, "started_at": 60, "finished_at": 135, "deadline": 200}}})
    old = {"session_id": t.sid, "submission_id": "legacy", "agent_cost_usd": 0.005, "elapsed_ms": 60000,
           "finished_at": 120, "usage": {"usd_hosted": 0.005, "usd_declared": None, "cost_usd": 0.006}}
    t.store.set("results", "legacy", old)
    usage = routes._session_view(t.store, session)["result"]["usage"]
    assert usage["usd_worker"] == 0.0031656 and usage["usd_controller"] == 0.00013155
    assert usage["usd_declared"] is None and usage["cost_usd"] == 0.009297
    assert t.store.get("results", "legacy") == old
    row = next(r for r in spend.report(t.store)["session_costs"] if r["roster"] == "mixed")
    assert row["total"]["mean_usd"] == usage["cost_usd"]
    assert row["worker"]["subtotal_usd"] == usage["usd_worker"]
    assert row["controller"]["subtotal_usd"] == usage["usd_controller"]
    assert budget.result_usage(t.store, session, {"usage": usage}) is usage


def test_cancelled_attempt_keeps_its_cost_and_runtime_stops_at_deadline(live, monkeypatch):
    from gymhub.envtasks import routes, spend

    t = live
    session = t.store.get("sessions", t.sid)
    session.update(state="cancelled", started_at=10, history=[{"to": "cancelled", "at": 70}])
    t.store.set("sessions", t.sid, session)
    t.store.set(runs.COLLECTION, t.sid, {"spent_nano": 0, "reserved_nano": 0, "runs": {
        "lost": {"seat": "claude", "claimed_at": 15, "registered_at": 20, "deadline": 60}}})
    monkeypatch.setattr(runs, "now", lambda: 500)
    view = routes._session_view(t.store, session)
    assert view["result"] is None and view["usage"]["usd_worker"] == 0.0021104
    assert view["usage"]["usd_controller"] == pytest.approx(45 * 0.0000021925, abs=1e-9)
    assert view["usage"]["sandbox_min"] == 1
    assert view["usage"]["cost_usd"] is None  # no declaration for the two self-run agents
    row = next(r for r in spend.report(t.store)["session_costs"] if r["roster"] == "mixed")
    assert row["worker"]["subtotal_usd"] == view["usage"]["usd_worker"]
    assert row["total"]["recorded"] == 0


def test_team_panel_shares_reads_without_caching_status_or_permissions(live, monkeypatch):
    from tests.test_poll_cost import CountingStore

    t = live
    # Both responses include the live cost of the workspace at the instant of the read.
    instant = runs.now()
    monkeypatch.setattr(runs, "now", lambda: instant)
    rid = launched(t)[0]["id"]
    t.ann.get(t.url + "/board")  # initialize the team board
    counter = CountingStore(t.store)
    monkeypatch.setattr(t.board, "store", counter)
    team = t.ann.get(t.url).json()
    panel = t.ann.get(t.url + "/board").json()
    hosted = t.ann.get(t.path).json()
    separate = counter.reads
    counter.reads = 0
    url = t.url + "?panel=true&hosted=true"
    combined = t.ann.get(url).json()
    assert combined == {**team, "panel": panel, "hosted": hosted}
    assert counter.reads <= separate - 3
    assert counter.reads <= 6
    runs.stop(t.store, t.sid, rid)
    current = t.ann.get(url).json()["hosted"]
    assert next(r for r in current["runs"] if r["id"] == rid)["state"] == "stopped"
    assert "hosted" not in t.ann.get(t.url + "?panel=true").json()
    assert t.agent("claude").get(url).status_code == 403
    outsider = client(t.board)
    assert sign_in(outsider, "eve").status_code == 200
    assert outsider.get(url).status_code == 404


def test_watchdog_reserves_once_and_releases_queued_runs_on_stop(live):
    t = live
    rows = launched(t)
    before = t.store.get("attempt_spend", t.sid)["holds"]
    assert len(runs.sweep(t.store)) == 2
    assert len(t.store.get("attempt_spend", t.sid)["holds"]) == len(before) + 2
    writes = t.board.fuse.pending["writes"]
    assert len(runs.sweep(t.store)) == 2
    assert t.board.fuse.pending["writes"] == writes
    for run in rows:
        runs.stop(t.store, t.sid, run["id"])
    assert runs.sweep(t.store) == []
    assert t.store.get(runs.COLLECTION, t.sid)["open"] is False
    assert t.store.get("attempt_spend", t.sid)["holds"] == before


@pytest.mark.request_limits
def test_hosted_posts_share_a_bounded_run_limit_without_bypassing_auth(live, monkeypatch):
    from gymhub import guard

    t = live
    first, second = launched(t)
    tokens = running(t, first["id"])["tokens"]
    other = running(t, second["id"])["tokens"]
    agent = client(t.board)
    monkeypatch.setenv("GYMHUB_AUTH", "iap")
    monkeypatch.setenv("GYMHUB_SURFACE", "workers")
    monkeypatch.setenv("GYMHUB_ANON_WRITES_PER_MINUTE", "30")
    monkeypatch.setattr(t.board, "limiter", guard.Limiter())
    monkeypatch.setattr(t.board, "WRITES_PER_MINUTE", 40)

    def post(token, run=first, path="mcp"):
        return agent.post(f"/api/env/hosted/{t.sid}/{run['id']}/{path}",
                          headers={**H, "Authorization": "Bearer " + token},
                          json={} if path == "control" else {"jsonrpc": "2.0", "method": "ping", "id": 1}).status_code

    mock_provider(monkeypatch, lambda request: httpx.Response(200, json={
        "choices": [], "usage": {"prompt_tokens": 1000, "completion_tokens": 100}}))

    def inference(n):
        return agent.post(f"/api/env/hosted/{t.sid}/{first['id']}/v1/chat/completions",
                          headers={"Authorization": "Bearer " + tokens["inference"]},
                          json=request_body(str(n))).status_code

    assert inference(0) == post(tokens["mcp"]) == 200
    for i in range(1, 21):
        assert inference(i) == post(tokens["mcp"]) == 200
    assert inference(21) == 429
    assert t.store.get(runs.COLLECTION, t.sid)["spent_nano"] == 21 * 350000
    assert post(tokens["mcp"]) == 429
    assert post(tokens["control"], path="control") == 200
    assert post(other["mcp"], second) == 200
    assert post(tokens["mcp"], second) == 401
    assert post(tokens["control"]) == 401
    # Rotating fake tokens cannot buy fresh anonymous buckets.
    assert post(tokens["mcp"] + "x") == 401
    for n in range(30):
        last = post(tokens["mcp"] + str(n))
    assert last == 429
    assert post(other["mcp"], second) == 200
    runs.stop(t.store, t.sid, second["id"])
    assert post(other["mcp"], second) == 409
    assert all(token not in repr(t.board.limiter.__dict__) for token in tokens.values())


def _remaining(t, nano):
    meter = t.store.get("attempt_spend", t.sid)
    session = t.store.get("sessions", t.sid)
    session["attempt_budget"]["usd"] = (sum(meter["holds"].values()) + nano) / runs.NANO
    t.store.set("sessions", t.sid, session)


def test_workspace_and_compute_limit_inference_across_seats(live):
    t = live
    ids = [row["id"] for row in launched(t)]
    for rid in ids:
        running(t, rid)
    doc = t.store.get(runs.COLLECTION, t.sid)
    amount = runs.cost(doc["runs"][ids[0]], runs.CONTEXT_TOKENS, 100)
    _remaining(t, amount)

    def reserve(rid):
        try:
            return runs.reserve(t.store, t.sid, rid, "same", 100)
        except runs.Error as exc:
            assert exc.status == 402
            return None

    with ThreadPoolExecutor(2) as pool:
        requests = list(pool.map(reserve, ids))
    assert requests.count(None) == 1
    ledger = t.store.get(runs.COLLECTION, t.sid)
    assert ledger["reserved_nano"] == amount and len(ledger["requests"]) == 1
    winner = next(key for key in requests if key)
    loser = ids[requests.index(None)]
    assert "inflight" not in ledger["runs"][loser]
    # A verifier cannot spend the same funds while a provider response is uncertain.
    from gymhub.envtasks import spend
    with pytest.raises(spend.LimitReached):
        spend.reserve_job(t.store, {"action": "verify_env", "session_id": t.sid, "lease_id": "check"})
    runs.settle(t.store, t.sid, winner, {"prompt_tokens": 10, "completion_tokens": 2})
    runs.settle(t.store, t.sid, winner, {"prompt_tokens": 20, "completion_tokens": 4})
    meter = t.store.get("attempt_spend", t.sid)
    assert meter["hosted_nano"] == t.store.get(runs.COLLECTION, t.sid)["spent_nano"] > 0
    assert "model_" + winner not in meter["holds"]
    assert reserve(loser) is None  # settled dollars still count
    spend.reserve_job(t.store, {"action": "verify_env", "session_id": t.sid, "lease_id": "check"})
    assert "lease_check" in t.store.get("attempt_spend", t.sid)["holds"]


def test_no_dispatch_or_claim_above_the_attempt_cap(live):
    t = live
    ids = [row["id"] for row in launched(t)]
    _remaining(t, 1)
    with pytest.raises(runs.Error) as error:
        runs.claim(t.store, t.sid, ids[0])
    assert error.value.status == 402
    assert runs.sweep(t.store) == []
    assert not t.store.get("hosted_capacity", "pilot")["slots"]
    assert all(row.get("reason") == "attempt_budget" for row in t.store.get(runs.COLLECTION, t.sid)["runs"].values())


def test_unknown_provider_usage_and_missing_cleanup_keep_holds(live):
    t = live
    rid = launched(t)[0]["id"]
    running(t, rid)
    request = runs.reserve(t.store, t.sid, rid, "lost", 100)
    runs.settle(t.store, t.sid, request, None)
    holds = t.store.get("attempt_spend", t.sid)["holds"]
    assert "model_" + request in holds and "run_" + rid in holds
    runs.heartbeat(t.store, t.sid, rid, finished=True, failed=True)
    meter = t.store.get("attempt_spend", t.sid)
    assert "model_" + request in meter["holds"] and "run_" + rid not in meter["holds"]
    runs.heartbeat(t.store, t.sid, rid, finished=True, failed=True)
    assert t.store.get("attempt_spend", t.sid) == meter


def test_stop_racing_first_poll_cannot_leave_a_new_hold(live, monkeypatch):
    from gymhub.envtasks import spend

    t = live
    rid = launched(t)[0]["id"]
    original = spend.reserve

    def stop_before_hold(store, session, key, amount):
        if key == "run_" + rid:
            runs.stop(store, t.sid, rid)
        return original(store, session, key, amount)

    monkeypatch.setattr(spend, "reserve", stop_before_hold)
    assert all(row["id"] != rid for row in runs.sweep(t.store))
    assert "run_" + rid not in t.store.get("attempt_spend", t.sid)["holds"]


def test_editor_messages_follow_the_selected_worker_only(live):
    t = live
    rid = launched(t)[0]["id"]
    path = f"{t.path}/{rid}/messages"

    def send(text):
        return t.ann.post(path, headers=H, json={"text": text})

    assert send("too early").status_code == 409
    claim = running(t, rid)
    assert send(" " * 3).status_code == 400
    assert send("x" * 501).status_code == 400
    assert t.ann.post(path, headers=H, json={"text": "help", "to": "codex"}).status_code == 400
    assert send("Review lines 8–12").json()["message"]["to"] == "claude"

    def inbox(claim):
        reply = client(t.board).post(f"/api/env/hosted/{t.sid}/{claim['id']}/mcp",
                                     headers={"Authorization": "Bearer " + claim["tokens"]["mcp"]},
                                     json={"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                           "params": {"name": "inbox", "arguments": {}}})
        return json.loads(reply.json()["result"]["content"][0]["text"].split("\n", 1)[1])["todo"]

    todo = inbox(claim)
    assert todo[0]["text"] == "Review lines 8–12" and todo[0]["instruction"]
    assert send("Old draft").status_code == 200
    runs.stop(t.store, t.sid, rid)
    assert send("too late").status_code == 409
    t.body["agents"] = [{"seat": "claude", "model": "kimi-k3-1-pro"}]
    t.store.set("users", t.uid, {"role": "admin"}, merge=True)
    new = runs.launch(t.store, t.sid, t.uid, t.body, "another")["runs"][0]
    replacement = running(t, new["id"])
    assert not any(item["kind"] == "message" for item in inbox(replacement))
    assert t.ann.post(t.url + "/directed", headers=H, json={"on": True}).status_code == 200
    from gymhub.envtasks import teamboard
    session = t.store.get("sessions", t.sid)
    with pytest.raises(teamboard.BoardError, match="Wait for instructions"):
        teamboard.claim(t.store, session, "claude", "unassigned", hosted_run_id=new["id"])


def test_team_lead_plan_is_bounded_and_revalidates_authority(live):
    t = live
    preview = t.path.removesuffix("/runs") + "/preview"
    body = {**t.body, "mode": "team_lead"}
    headers = {**H, "Idempotency-Key": "lead"}
    assert t.ann.post(preview, headers=H, json=body).status_code == 409
    assert t.ann.post(t.url + "/directed", headers=H, json={"on": True}).is_success
    assert t.ann.post(preview, headers=H, json=body).status_code == 409  # second agent can review
    assert t.ann.post(t.url + "/roles", headers=H, json={"roles": {"codex": ["worker"], t.uid: ["lead"]}}).is_success
    assert t.ann.post(t.path, headers=headers, json=body).status_code == 403
    assert t.ann.post(t.url + "/roles", headers=H, json={"roles": {t.uid: ["lead", "reviewer"]}}).is_success
    for patch, status in [({"agents": body["agents"][:1]}, 400), ({"limits": {"max_parallel": 1}}, 400),
                          ({"limits": {"inference_budget_usd": 0.54}}, 402)]:
        for endpoint in [preview, t.path]:
            assert t.ann.post(endpoint, headers=headers, json={**body, **patch}).status_code == status
    assert t.ann.post(preview, headers=H, json=body).is_success
    assert not t.store.get(runs.COLLECTION, t.sid)
    reply = t.ann.post(t.path, headers=headers, json=body)
    assert reply.is_success, reply.text
    assert t.ann.post(t.path, headers=headers, json=body).json() == reply.json()
    assert t.ann.post(t.path, headers={**H, "Idempotency-Key": "extra"}, json=body).status_code == 409
    workers = reply.json()["runs"]
    assert len(workers) == 2 and all(r["review_by"] == t.uid for r in workers)
    for r in workers:
        running(t, r["id"])
    assert t.ann.post(t.url + "/directed", headers=H, json={"on": False}).is_success
    for r in workers:
        assert runs.heartbeat(t.store, t.sid, r["id"])["stop"]


def test_hosted_chat_wakes_independently_of_browser_and_other_seats(live):
    from gymhub.envtasks import teamboard

    t = live
    rid = launched(t)[0]["id"]
    claim = running(t, rid)
    session = t.store.get("sessions", t.sid)
    def rpc(name=None, **args):
        result = client(t.board).post(f"/api/env/hosted/{t.sid}/{rid}/mcp",
                                      headers={"Authorization": "Bearer " + claim["tokens"]["mcp"]},
                                      json={"jsonrpc": "2.0", "id": 1, "method": "tools/call" if name else "gymhub/wake",
                                            "params": {"name": name, "arguments": args}})
        body = result.json()["result"]
        if not name:
            return body
        assert not body["isError"]
        return body["content"][0]["text"]

    assert not rpc()["message"]
    teamboard.message(t.store, session, t.ann_id, "codex", "private for other agent")
    assert not rpc()["message"]
    teamboard.message(t.store, session, t.ann_id, "team", "first question")
    teamboard.inbox(t.store, session, "claude")
    signal = rpc()
    assert signal["message"] and rpc() == signal
    assert "Call inbox" in rpc("message", to="team", text="checking")
    first = rpc("inbox")
    assert "first question" in first and "private for other agent" not in first
    assert not rpc()["message"]
    rpc("message", to="team", text="answer")
    assert not rpc()["message"]
    teamboard.message(t.store, session, t.ann_id, "claude", "follow up")
    assert rpc()["message"] > signal["message"]
    second = rpc("inbox")
    assert "follow up" in second and "first question" not in second
    assert not rpc()["message"]


def test_hosted_followup_resumes_after_answer_without_idle_model_calls(live, monkeypatch):
    """Drive the sandbox loop against the real board, substituting only the model and clock."""
    from types import SimpleNamespace
    from gymhub.envtasks import hosted_worker as worker, teamboard

    t = live
    rid = launched(t)[0]["id"]
    claim = running(t, rid)
    session = t.store.get("sessions", t.sid)
    board_client = client(t.board)

    def rpc(method, **params):
        response = board_client.post(f"/api/env/hosted/{t.sid}/{rid}/mcp",
                                     headers={"Authorization": "Bearer " + claim["tokens"]["mcp"]},
                                     json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params})
        assert response.status_code == 200
        return response.json()["result"]

    def model_turn(deadline, resume):
        result = rpc("tools/call", name="inbox", arguments={})
        todo = json.loads(result["content"][0]["text"].split("\n", 1)[1])["todo"]
        question, = [item for item in todo if item["kind"] == "message"]
        turns.append((clock[0], resume, question["text"]))
        reply = rpc("tools/call", name="message", arguments={"to": "team", "text": "Reply " + question["text"]})
        assert not reply["isError"]
        return 0

    def sleep(seconds):
        clock[0] += seconds
        if clock[0] == 10:
            teamboard.message(t.store, session, t.ann_id, "team", "Follow-up?")

    turns, clock = [], [0]
    monkeypatch.setattr(worker, "wake", lambda timeout: rpc("gymhub/wake"))
    monkeypatch.setattr(worker, "turn", model_turn)
    monkeypatch.setattr(worker, "time", SimpleNamespace(time=lambda: clock[0], sleep=sleep))
    teamboard.message(t.store, session, t.ann_id, "team", "First?")
    assert worker.serve(24) == 0
    assert turns == [(0, False, "First?"), (10, True, "Follow-up?")]
    messages = teamboard.chat(session, teamboard.load(t.store, session), t.ann_id)
    assert [m["text"] for m in messages if m["by"] == "claude"] == ["Reply First?", "Reply Follow-up?"]


def test_prefix_check_only_uses_current_members_practice_sandbox(live):
    t = live
    check = t.url + "/workspace/check"
    assert t.ann.post(check, headers=H).status_code == 404
    session = t.store.get("sessions", t.sid)
    session.update(gym="teams", slug="prefix_cache_serving", mode="practice")
    session["team"]["workspaces"] = {"claude": {"state": "ready", "sandbox_id": "sb-other"}}
    t.store.set("sessions", t.sid, session)
    assert t.ann.post(check, headers=H).status_code == 409
    other = client(t.board)
    sign_in(other, "eve")
    assert other.post(check, headers=H).status_code in (403, 404)
    session["team"]["workspaces"][t.ann_id] = {"state": "ready", "sandbox_id": "sb-mine"}
    t.store.set("sessions", t.sid, session)
    response = t.ann.post(check, headers=H, json={"command": "ignored", "sandbox_id": "sb-other"})
    assert response.json() == {"exit": 0, "output": "5 passed\n"}
    call, = t.calls
    assert call["sandbox_id"] == "sb-mine" and call["op"] == "run"
    assert call["args"] == {"command": "python3 /app/check.py", "timeout": 45}
    session["mode"] = "competition"
    t.store.set("sessions", t.sid, session)
    assert t.ann.post(check, headers=H).status_code == 404
    assert len(t.calls) == 1


def test_empty_dispatcher_backs_off_and_launch_wakes_next_tick(live, monkeypatch):
    from gymhub.envtasks import hosted_execution

    t = live
    queries = []
    where = t.store.where
    def counted(*args):
        if args == (runs.COLLECTION, "open", True):
            queries.append(tick)
        return where(*args)
    monkeypatch.setattr(t.store, "where", counted)
    monkeypatch.setattr(runs.time, "monotonic", lambda: tick)
    monkeypatch.setattr(t.store, "_work_until", 0.0)  # reset pre-fixture monotonic time
    for tick in range(0, 360, 60):
        assert hosted_execution.poll() == {"runs": []}
    assert queries == [0]  # five-minute shared marker was unchanged
    t.store.inner.set("hosted_attempts", "changed-elsewhere", {"open": False})
    tick = 600
    assert hosted_execution.poll() == {"runs": []}
    assert queries == [0, 600]
    launched(t)
    for tick in (660, 720):
        assert len(hosted_execution.poll()["runs"]) == 2
    assert queries == [0, 600, 660, 720]


def test_staging_dispatcher_checks_remote_stop_before_work(live, board, monkeypatch):
    from gymhub import guard
    from gymhub.envtasks import hosted_execution

    launched(live)
    monkeypatch.setenv("GYMHUB_STORE_PREFIX", "staging-")
    board.fuse.flush()
    live.store.set(guard.USAGE, guard.today(), {"reads": 10001, "resting": True})
    board.fuse.flushed_at -= 61
    assert not board.fuse.due()
    assert hosted_execution.poll() == {"runs": []}
    assert board.fuse.staging_paused()
    monkeypatch.setattr(guard, "today", lambda: "29990101")
    assert len(hosted_execution.poll()["runs"]) == 2


def test_launch_during_empty_query_cannot_be_lost(live, monkeypatch):
    t = live
    where = t.store.where
    def racing(*args):
        rows = where(*args)
        if args == (runs.COLLECTION, "open", True):
            monkeypatch.setattr(t.store, "where", where)
            launched(t)
        return rows
    monkeypatch.setattr(t.store, "where", racing)
    assert runs.sweep(t.store, idle_backoff=True) == []
    assert len(runs.sweep(t.store, idle_backoff=True)) == 2


def _single_run(t):
    t.body["agents"] = t.body["agents"][:1]
    t.body["limits"]["max_parallel"] = 1
    return launched(t)[0]["id"]


def _meter(t):
    return t.store.get("attempt_spend", t.sid)


@pytest.mark.parametrize("lost", ["capacity", "before_charge", "after_charge"])
def test_sweep_finishes_interrupted_cleanup_once(live, monkeypatch, lost):
    t = live
    rid = _single_run(t)
    running(t, rid)
    # Termination was confirmed. Interrupt each cross-document handoff in turn.
    original = runs.spend.settle_hosted

    def fail(*args, **kwargs):
        if lost == "after_charge":
            original(*args, **kwargs)
        raise TimeoutError("lost cleanup acknowledgement")

    with monkeypatch.context() as patch:
        if lost == "capacity":
            patch.setattr(runs, "_release_capacity", fail)
        else:
            patch.setattr(runs.spend, "settle_hosted", fail)
        with pytest.raises(TimeoutError):
            runs.heartbeat(t.store, t.sid, rid, finished=True)
    doc = t.store.get(runs.COLLECTION, t.sid)
    assert doc["open"] and doc["runs"][rid]["cleaned"]
    assert runs.sweep(t.store) == []
    assert not t.store.get("hosted_capacity", "pilot")["slots"]
    assert not t.store.get(runs.COLLECTION, t.sid)["open"]
    meter = _meter(t)
    assert "run_" + rid not in meter["holds"]
    import math
    due = sum(runs.compute(doc, doc["runs"][rid]["cleaned_at"]))
    assert meter["hosted_nano"] == math.ceil(due * runs.NANO)
    runs.heartbeat(t.store, t.sid, rid, finished=True)
    assert runs.sweep(t.store) == [] and _meter(t) == meter


def test_sweep_releases_cancelled_unclaimed_hold_after_interruption(live, monkeypatch):
    t = live
    rid = _single_run(t)
    before = _meter(t)["holds"]
    assert len(runs.sweep(t.store)) == 1
    with monkeypatch.context() as patch:
        def interrupted(*args, **kwargs):
            raise TimeoutError
        patch.setattr(runs.spend, "settle_hosted", interrupted)
        with pytest.raises(TimeoutError):
            runs.stop(t.store, t.sid, rid)
    assert runs.sweep(t.store) == []
    assert _meter(t)["holds"] == before
    assert not t.store.get(runs.COLLECTION, t.sid)["open"]


@pytest.mark.parametrize("overrun", [False, True])
def test_interrupted_late_model_settlement_reopens_watchdog(live, monkeypatch, overrun):
    t = live
    rid = _single_run(t)
    running(t, rid)
    request = runs.reserve(t.store, t.sid, rid, "late", 100)
    runs.stop(t.store, t.sid, rid)
    runs.heartbeat(t.store, t.sid, rid, finished=True)
    initial = _meter(t)["hosted_nano"]
    assert not t.store.get(runs.COLLECTION, t.sid)["open"]
    with monkeypatch.context() as patch:
        def interrupted(*args, **kwargs):
            raise TimeoutError
        patch.setattr(runs.spend, "settle_hosted", interrupted)
        with pytest.raises(TimeoutError):
            runs.settle(t.store, t.sid, request, {"prompt_tokens": 8, "completion_tokens": 101 if overrun else 2})
    assert "model_" + request in _meter(t)["holds"]
    assert runs.sweep(t.store) == []
    doc = t.store.get(runs.COLLECTION, t.sid)
    meter = _meter(t)
    assert not doc["open"] and "model_" + request not in meter["holds"]
    assert meter["hosted_nano"] == initial + doc["spent_nano"] > initial
    assert bool(meter.get("blocked")) is overrun
    runs.settle(t.store, t.sid, request, {"prompt_tokens": 1, "completion_tokens": 1})
    assert _meter(t) == meter


@pytest.mark.parametrize("claimed", [False, True])
def test_stale_poll_cannot_recreate_a_closed_run_hold(live, claimed):
    t = live
    rid = _single_run(t)
    session = t.store.get("sessions", t.sid)
    stale = t.store.get(runs.COLLECTION, t.sid)["runs"][rid]
    if claimed:
        running(t, rid)
        runs.heartbeat(t.store, t.sid, rid, finished=True)
    else:
        runs.stop(t.store, t.sid, rid)
    final = _meter(t)
    with pytest.raises(runs.Error) as error:
        runs._reserve_compute(t.store, session, stale)
    assert error.value.status == 402
    assert _meter(t) == final and "run_" + rid not in final["holds"]


def test_ack_does_not_discard_concurrent_cleanup(live, monkeypatch):
    t = live
    a, b = [r["id"] for r in launched(t)]
    running(t, a)
    running(t, b)
    original = runs.spend.settle_hosted

    def interleave(*args, **kw):
        original(*args, **kw)
        # The second worker records its exit while the first receipt awaits acknowledgement.
        with monkeypatch.context() as pause:
            pause.setattr(runs, "_flush_charges", lambda *_: None)
            runs.heartbeat(t.store, t.sid, b, finished=True)

    with monkeypatch.context() as patch:
        patch.setattr(runs.spend, "settle_hosted", interleave)
        runs.heartbeat(t.store, t.sid, a, finished=True)
    doc = t.store.get(runs.COLLECTION, t.sid)
    assert doc["open"] and set(doc["pending_spend"]) == {"run_" + b}
    assert "run_" + b in _meter(t)["holds"]
    assert runs.sweep(t.store) == []
    assert "run_" + b not in _meter(t)["holds"]
    assert not t.store.get(runs.COLLECTION, t.sid)["open"]


def test_sweep_replays_identified_cleanup_but_never_invents_usage(live, monkeypatch):
    t = live
    rid = _single_run(t)
    running(t, rid)
    request = runs.reserve(t.store, t.sid, rid, "unknown", 100)
    runs.settle(t.store, t.sid, request, None)
    held = _meter(t)["holds"]["model_" + request]
    with monkeypatch.context() as patch:
        patch.setattr(runs, "_flush_charges", lambda *_: None)
        runs.heartbeat(t.store, t.sid, rid, finished=True, failed=True)
    stale = t.store.get(runs.COLLECTION, t.sid)
    assert set(stale["pending_spend"]) == {"run_" + rid}
    assert runs.sweep(t.store) == []
    final = _meter(t)
    runs._flush_charges(t.store, t.sid, stale)
    assert _meter(t) == final
    assert "run_" + rid not in final["holds"] and final["holds"]["model_" + request] == held
    assert "pending_spend" not in runs.view(stale)


def test_stop_before_first_budget_record_fences_a_stale_poll(live):
    t = live
    # A team may launch while the workspace itself is still queued.
    t.store.transact("sessions", t.sid, lambda session: {**session, "state": "queued"})
    t.store.delete("attempt_spend", t.sid)
    rid = _single_run(t)
    session = t.store.get("sessions", t.sid)
    stale = t.store.get(runs.COLLECTION, t.sid)["runs"][rid]
    runs.stop(t.store, t.sid, rid)
    with pytest.raises(runs.Error) as error:
        runs._reserve_compute(t.store, session, stale)
    assert error.value.status == 402
    assert not _meter(t).get("holds") and not _meter(t).get("hosted_nano")


def test_cleanup_does_not_recreate_deleted_attempt_spend(live):
    t = live
    rid = _single_run(t)
    t.store.delete("sessions", t.sid)
    t.store.delete("attempt_spend", t.sid)
    runs.stop(t.store, t.sid, rid)
    assert _meter(t) is None
