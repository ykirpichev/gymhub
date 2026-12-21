"""Exercise coaching and independent checks. No real model, runner or paid requests."""
import subprocess
import threading
from concurrent.futures import ThreadPoolExecutor

from gymhub import jobqueue, reviews
from gymhub.store import SqliteStore
from tests.test_board_auth import H, board  # noqa: F401
from tests.test_gym_access import UIDS, _gym, people  # noqa: F401
from tests.test_tutor import claude  # noqa: F401
from tests.test_ui import REPO, live_board  # noqa: F401


def test_exercise_coach_ui(live_board, tmp_path):
    base, _ = live_board
    store = SqliteStore(tmp_path / "board.sqlite")
    stop = threading.Event()

    def worker():
        while not stop.wait(0.1):
            for key, job in store.where("jobs", "status", "queued"):
                if jobqueue.comparison(job):
                    assert job["isolated"] and job["options"] == {"comparison": True, "runs": 7}
                    store.set("jobs", key, {"status": "running", "runner": "box", "host": "box", "hardware": "CPU"}, merge=True)
                    ms = "2.0000" if "my draft" in job["code"] else "1.0000"
                    ok = "broken" not in job["code"]
                    output = f"  time    {ms} ms median   min {ms}  max {ms}  7 runs" if ok else "Wrong result"
                    output += f"\n  peak    rss 33554432 bytes\n  peak    python {4096 if ms == '2.0000' else 8192} bytes"
                    assert jobqueue.complete(store, key, "box", {"status": "done", "ok": ok, "output": output})
                    continue
                if job["action"] not in ("test", "run"):
                    continue
                if job["action"] == "test":
                    if "my draft" in job["code"]:
                        assert not job.get("check") and not job["options"].get("review")
                    else:
                        assert job["isolated"] and job["check"] and job["code"] in ("a scratch attempt", "try again")
                ok = job["action"] == "run" or job["code"] != "try again"
                store.set("jobs", key, {"status": "running", "runner": "box"}, merge=True)
                assert jobqueue.complete(store, key, "box", {"status": "done", "ok": ok, "output": "Passed" if ok else "Failed"})

    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(worker)
        try:
            subprocess.run(["node", str(REPO / "tests/ui/check_exercise_coach.cjs"), base], cwd=REPO, check=True, timeout=100)
        finally:
            stop.set()
            future.result()


def start(c, slug="p"):
    response = c.post(f"/api/gyms/g1/problems/{slug}/independent-check", headers=H, json={})
    assert response.status_code == 200, response.text
    return response.json()


def submit(c, data):
    return c.post("/api/jobs", headers=H, json={
        "gym": "g1", "slug": data["problem"]["slug"], "lang": "python", "action": "test", "code": "scratch",
        "options": {"review": True, "check_id": data["check_id"], "mastery": True},
    })


def grade(board, c, data, ok=True):
    response = submit(c, data)
    assert response.status_code == 200, response.text
    job_id = response.json()["id"]
    job = board.store.get("jobs", job_id)
    assert job["isolated"] and job["options"] == {"review": True}
    board.store.set("jobs", job_id, {"status": "running", "runner": "w"}, merge=True)
    assert jobqueue.complete(board.store, job_id, "w", {"status": "done", "ok": ok})
    return c.get("/api/jobs/" + job_id).json().get("mastery")


def test_independent_then_mastery(board, people):
    _gym(board, visibility="public")
    eve = people["eve"]
    store = board.store
    store.set("problems", "g1__p", {"hints": ["hint"], "track": "Sorting", "editorial": "solution",
                                    "current": {"python": "other code"}}, merge=True)
    store.set("problems", "g1__q", {"gym": "g1", "slug": "q", "order": 1, "track": "Sorting", "langs": ["python"]})
    key = f"{UIDS['eve']}__g1__p"
    store.set("workspaces", key + "__python", {"code": "saved"})
    check = start(eve)
    assert not check["mastery_check"] and not check["jobs"]
    assert not ({"hints", "editorial", "current"} & check["problem"].keys())
    assert not check["gym"]["tutor"] and "starters" in check["problem"]
    assert submit(people["bob"], check).status_code == 409
    assert grade(board, eve, check, ok=False) is None
    assert not eve.get("/api/gyms/g1").json()["mastery"]
    first = grade(board, eve, check)
    assert first["independent_at"] and not first["ready"] and not first["mastered_at"]
    assert submit(eve, check).status_code == 409
    assert grade(board, eve, start(eve)) == first
    assert store.get("workspaces", key + "__python")["code"] == "saved"
    assert eve.get("/api/home").json()["reviews"]["upcoming"] == 1
    store.set("reviews", key, {"independent_at": first["independent_at"] - 2 * reviews.DAY,
                               "due_at": first["due_at"] - 2 * reviews.DAY}, merge=True)
    assert eve.get("/api/home").json()["reviews"]["due"][0]["mastery_check"]
    challenge = start(eve)
    assert challenge["mastery_check"] and challenge["problem"]["slug"] == "q"
    final = grade(board, eve, challenge)
    assert final["mastered_at"] and final["challenge"] == "q" and not final["ready"]
    assert store.get("reviews", key)["stage"] == 1
    records = eve.get("/api/gyms/g1").json()["mastery"]
    assert records["p"] == final and not records["q"]["mastered_at"]
    assert people["bob"].get("/api/gyms/g1").json()["mastery"] == {}


def test_check_chat_respects_gym_settings_and_preserves_credit(board, people, claude):
    from tests.test_tutor import _ask

    _gym(board, visibility="public")
    eve = people["eve"]
    check = start(eve)
    assert not check["gym"]["tutor"] and check["tutor_after_pass"]
    earned = grade(board, eve, check)
    assert _ask(eve, "ask", code="scratch", question="Can I simplify this?").is_success
    assert eve.get("/api/gyms/g1").json()["mastery"]["p"] == earned
    board.store.set("gyms", "g1", {"tutor": False}, merge=True)
    disabled = start(eve)
    assert not disabled["tutor_after_pass"] and disabled["problem"]["study_chat_disabled"]


def test_guidance_and_fresh_retry(board, people):
    _gym(board, visibility="public")
    eve = people["eve"]
    key = f"{UIDS['eve']}__g1__p"
    first = start(eve)
    second = start(eve)
    assert submit(eve, first).status_code == 409
    assert eve.post("/api/jobs", headers=H, json={"gym": "g1", "slug": "p", "action": "hint", "options": {"count": 1}}).is_success
    assert submit(eve, second).status_code == 409
    assert grade(board, eve, start(eve))["independent_at"]
    board.store.set("reviews", key, {"independent_at": 1, "due_at": 2}, merge=True)
    retry = start(eve)
    assert retry["mastery_check"] and retry["problem"]["slug"] == "p"
    assert grade(board, eve, retry)["mastered_at"]
    assert board.store.get("reviews", key)["stage"] == 1
    assert grade(board, eve, start(eve))["mastered_at"]
    assert board.store.get("reviews", key)["stage"] == 1


def test_coach_interview_and_guard(board, people, monkeypatch):
    from gymhub import tutor
    from tests.test_tutor import FakeClaude, _ask

    _gym(board, visibility="public")
    eve = people["eve"]
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    model = FakeClaude(text="What is the smallest input that reaches the last branch?")
    monkeypatch.setattr(tutor, "_client", lambda: model)
    check = start(eve)
    assert _ask(eve, "interview", code="my attempt").json()["text"].startswith("What")
    assert submit(eve, check).status_code == 409
    model.reply.content[0].text = "Here is the fix.\n```python\ndef solve(): return 42\n```"
    reply = _ask(eve, "feedback", previous="Why?", code="my attempt", question="Because the array is empty.")
    assert "42" not in reply.json()["text"] and reply.json()["usage"]["requests"] == 2
    prompt = model.calls[-1]["messages"][0]["content"]
    assert "Why?" in prompt and "array is empty" in prompt and "Evaluate" in prompt
    assert _ask(eve, "ask", question="How does coalescing work?").is_success
    assert _ask(eve, "ask", question="   ").status_code == 400
    assert "solve" not in tutor.coaching_reply("def solve(a): return a", action="hint")
    assert "solve" not in tutor.coaching_reply("void solve(int i) { out[i] = i; }", action="interview")
    assert "threads" in tutor.coaching_reply("Which threads read the same value?", action="feedback")


def test_coach_can_show_a_simplification(board, people, claude):
    from tests.test_tutor import _ask

    _gym(board, visibility="public")
    answer = "Avoid a temporary list.\n```python\nreturn sum(values)\n```"
    claude.reply.content[0].text = answer
    for action in ("review", "ask"):
        reply = _ask(people["eve"], action, code="return sum(list(values))", question="Can I simplify this?")
        assert reply.json()["text"] == answer
        assert "simplification" in claude.calls[-1]["system"][0]["text"]
        if action == "review":
            prompt = claude.calls[-1]["messages"][0]["content"]
            assert "one concrete alternative" in prompt and "time and extra space" in prompt
            assert "Never invent speedups" in prompt


def test_coding_selection_and_review_keep_code_and_mark_assistance(board, people, monkeypatch):
    import contextlib
    import json

    from gymhub.board import planner

    _gym(board, visibility="public")
    c = people["owner"]
    check = start(c)

    answer = "Avoid copying rows.\n```cpp\nfor (const auto& row : kernels) { /* ... */ }\n```"
    prompts = []

    class Reply:
        status_code = 200

        def iter_lines(self):
            yield 'data: {"choices":[{"delta":{"reasoning_content":"private"}}]}'
            for text in (answer[:23], answer[23:]):
                yield "data: " + json.dumps({"choices": [{"delta": {"content": text}}]})
            yield "data: [DONE]"

    monkeypatch.setattr(planner, "connection", lambda *a, **k: contextlib.nullcontext({"endpoint": "test"}))
    monkeypatch.setattr(planner, "token", lambda config: "test")
    def stream(*args, **kwargs):
        prompts.append(kwargs["json"]["messages"][0]["content"])
        return contextlib.nullcontext(Reply())

    monkeypatch.setattr(planner, "_upstream", lambda payload, headers, timeout: stream("POST", planner.UPSTREAM, json=payload, headers=headers, timeout=timeout))
    body = {"gym": "g1", "exercise": "p", "context": "for (auto row : kernels)", "question": "How can I optimize it?"}
    headers = {**H, "Accept": "application/x-ndjson"}
    events = [{"text": answer[:23]}, {"text": answer[23:]}, {"done": True}]
    response = c.post("/api/plans/chat", headers=headers, json={**body, "selection": True})
    assert response.headers["content-type"].startswith("application/x-ndjson")
    assert [json.loads(line) for line in response.iter_lines()] == events
    assert "only the selection" in prompts[-1]
    assert submit(c, check).status_code == 409
    assert c.post("/api/plans/chat", headers=H, json={**body, "coach_action": "review"}).json()["text"] == answer
    assert "Prioritize simplification" in prompts[-1]
    for action in ("ask", "review", "explain"):
        response = c.post("/api/plans/chat", headers=headers, json={**body, "coach_action": action})
        assert [json.loads(line) for line in response.iter_lines()] == events
    for action in ("hint", "feedback", "interview"):
        response = c.post("/api/plans/chat", headers=headers, json={**body, "coach_action": action})
        assert "implementation yours" in response.json()["text"] and "kernels" not in response.text
    assert c.post("/api/plans/chat", headers=H, json={**body, "coach_action": "invalid"}).status_code == 400

    # Empty streams leave the independent check intact. Partial help counts even
    # if the model fails before finishing, and no provider error reaches the UI.
    check = start(c)
    monkeypatch.setattr(Reply, "iter_lines", lambda self: iter(["data: [DONE]"]))
    empty = c.post("/api/plans/chat", headers=headers, json=body)
    assert "error" in empty.json()
    key = f"{UIDS['owner']}__g1__p"
    assert board.store.get("reviews", key)["check"]["id"] == check["check_id"]

    def interrupted(self):
        yield 'data: {"choices":[{"delta":{"content":"Start here"}}]}'
        assert not board.store.get("reviews", key)["check"]
        yield 'data: {"error":"private"}'

    monkeypatch.setattr(Reply, "iter_lines", interrupted)
    response = c.post("/api/plans/chat", headers=headers, json=body)
    first, last = map(json.loads, response.iter_lines())
    assert first == {"text": "Start here"} and "error" in last and "private" not in response.text
    assert submit(c, check).status_code == 409


def test_tutor_stream_charges_once_and_checks_guided_replies(board, people, claude, monkeypatch):
    import json
    from gymhub import tutor

    _gym(board, visibility="public")
    eve = people["eve"]
    check = start(eve)
    url = "/api/gyms/g1/problems/p/tutor"
    headers = {**H, "Accept": "application/x-ndjson"}
    body = {"action": "review", "code": "my draft"}
    claude.reply.content[0].text = "Use a generator."
    reply = eve.post(url, headers=headers, json=body)
    first, final = map(json.loads, reply.iter_lines())
    assert first == {"text": "Use a generator."}
    assert final["done"] and final["text"] == first["text"]
    assert final["model"]["output_tokens"] == 500 and final["usage"]["requests"] == 1
    assert tutor.board_usage(board.store)["requests"] == 1
    assert submit(eve, check).status_code == 409
    claude.reply.content[0].text = "def solve(a): return 42"
    guided = eve.post(url, headers=headers, json={"action": "hint"})
    assert "implementation yours" in guided.json()["text"] and "42" not in guided.text
    monkeypatch.setenv("GYMHUB_TUTOR_MONTHLY_USD", "0.0008")
    assert eve.post(url, headers=headers, json=body).status_code == 429
    assert len(claude.calls) == 2


def test_disconnected_coach_still_records_final_usage(board, claude):
    import asyncio
    from gymhub import tutor
    from gymhub.board.gyms import _tutor_stream

    async def disconnect():
        chunks = tutor.ask(board.store, "learner", False, "ask", "Why?", stream=True)
        response = _tutor_stream(chunks, lambda: None)
        assert "loop bound" in await anext(response.body_iterator)
        await response.background()

    asyncio.run(disconnect())
    assert tutor.usage(board.store, "learner")["requests"] == 1
