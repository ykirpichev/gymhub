"""The reading partner: the agent (gymhub/paperagent.py), tool-calling turns (gymhub/llm.py) and its API."""

import io
import json
from types import SimpleNamespace

import httpx
import pytest

from gymhub import llm, paperagent, paperpaths, tutor
from gymhub.board import paper_agent
from tests.test_board_auth import H, board, client, sign_in  # noqa: F401  (fixture)

PAGES = [
    "Speculative Widgets\nAbstract\nWe present Widgets, a method that cuts decode latency for large language models.\n" * 3,
    "3 Method\nThe draft model proposes k tokens and the target model verifies them in one pass.\nTable 1: 30 of 77 requests, or 38.96%.",
    "5 Related work\nSpeculative decoding was introduced by prior work; our contri-\nbution is the adaptive draft length.",
]
QUOTE = "the target model verifies them in one pass"
STOP = {"title": "Verify in one pass", "page": 2, "quote": QUOTE, "question": "Why is one pass enough?"}
READER = {"goal": "build", "background": "I know transformers", "gaps": []}


def source():
    return paperagent.Source(paperpaths.Paper("2612.00001v1", "Speculative Widgets", ["A. One"], "We present Widgets.", "2026-12-14", list(PAGES)))


def turn(text="", calls=(), stop="end", usd=0.01):
    return llm.Turn(llm.Reply(text, "fake", "fake-1", stop=stop, usd=usd),
                    [{"id": f"c{i}", "name": name, "input": args} for i, (name, args) in enumerate(calls)], raw={"n": 1})


def script(*turns, seen=None):
    left = list(turns)

    def model(system, messages, tools):
        if seen is not None:
            seen.append(list(messages))
        reply = left.pop(0)
        if reply.reply.text:
            yield reply.reply.text
        return reply
    return model


def last(events):
    events = list(events)
    assert events[-1]["done"]
    return events[-1], events[:-1]


# ---- calculate -------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("code, result", [
    ("7*6", "42"), ("n = 77\nround(0.3896*n)", "30"), ("sum(comb(23, k) for k in range(16, 24)) / 2**23", "0.0465698"),
    ("[x*2 for x in range(4) if x > 1]", "[4, 6]"), ("max([1, 5, 3]) - min(2, 9)", "3"), ("1 if 2 > 1 else 0", "1"), ("2**-1", "0.5"),
])
def test_calculate(code, result):
    assert paperagent.calculate(code) == result


@pytest.mark.parametrize("code", [
    "__import__('os')", "().__class__", "open('x')", "9**9**9", "2**100000", "comb(100000, 5)", "range(10**9)", "'a'*10**9", "[0]*10**9",
    "[1 for a in range(9999) if [1 for b in range(9999)]]", "lambda: 1", "1/0", "x", "", "import os", "(-8)**0.5", "x = [1]\nx[0]", "exp(9999)",
    "range(-10**30, 10**30)", "round([1])", "a=b=1", "f(*[1])", "-" * 5000 + "1", "+".join(["[1]"] * 3), "10**399*10**399",
])
def test_calculate_refuses_everything_else(code):
    with pytest.raises(paperagent.CalculationError):
        paperagent.calculate(code)


# ---- sources ---------------------------------------------------------------------------------------------------


def test_sources_are_checked_against_the_page_and_moved_to_the_right_one():
    text = (f'One pass [p. 2: "{QUOTE}"]. Wrong page [p. 1: "our contribution is the adaptive draft length"]. '
            'Invented [p. 2: "widgets are ten times faster on every GPU"]. See [p. 3]. Outside [p. 99].')
    body, found = paperagent.cite(text, source())
    assert body == "One pass [[1]]. Wrong page [[2]]. Invented [[3]]. See [[4]]. Outside ."
    assert [(s["page"], s["ok"]) for s in found] == [(2, True), (3, True), (2, False), (3, False)]


def test_a_sentence_that_ends_in_its_quote_still_reads_complete():
    # Readers see [[1]] as "p. 2", so "the paper says p. 2" would say nothing.
    body, _ = paperagent.cite(f'The paper says [p. 2: "{QUOTE}"]. It is small [p. 2: "{QUOTE}"].', source())
    assert body == f"The paper says “{QUOTE}” [[1]]. It is small [[1]]."
    body, _ = paperagent.cite('The paper says [p. 2: "words that are not on any page"].', source())
    assert body == "The paper says [[1]]."


def test_a_source_in_another_paper_is_checked_in_that_paper():
    other = paperagent.Source(paperpaths.Paper("2301.00001", "Other", [], "", "", ["nothing here", "Blocks are swapped to host memory on eviction."]))
    text = '[arXiv 2301.00001 p. 1: "swapped to host memory on eviction"] [arXiv 2401.00009 p. 1: "never opened this one at all"]'
    _, found = paperagent.cite(text, source(), {"2301.00001": other})
    assert found[0] == {"arxiv": "2301.00001", "page": 2, "quote": "swapped to host memory on eviction", "ok": True}
    assert found[1]["ok"] is False


# ---- the loop --------------------------------------------------------------------------------------------------


def test_ask_uses_tools_then_answers_with_checked_sources():
    seen = []
    run = paperagent.Run(source(), script(
        turn("Let me check.", [("calculate", {"code": "30/77*100", "what": "Share of requests"}), ("look_at_page", {"page": 2}), ("look_at_page", {"page": 9})]),
        turn(f'It is 38.96% [p. 2: "{QUOTE}"].'), seen=seen))
    done, events = last(paperagent.ask(run, READER, "How many?", selection={"quote": "30 of 77", "page": 2},
                                       history=[{"question": "Before?", "answer": "Yes."}]))
    assert done["text"] == "It is 38.96% [[1]]." and done["sources"][0]["ok"]
    assert done["calculations"] == [{"what": "Share of requests", "code": "30/77*100", "result": "38.961"}]
    assert [e["step"]["kind"] for e in events if "step" in e] == ["calculate", "look"]
    assert {"reset": True} in events  # the note before the tool call is not part of the answer
    task = seen[0][0]["text"]
    assert "implement the core idea" in task and "I know transformers" in task and "30 of 77" in task and "Before?" in task
    assert [m["role"] for m in seen[1]] == ["user", "assistant", "tool", "tool", "tool"]
    assert "pages are 1 to 3" in seen[1][-1]["text"]


def test_a_number_from_nowhere_or_a_wrong_quote_goes_back_once():
    seen = []
    run = paperagent.Run(source(), script(turn("The gain is 41.7%."), turn("", [("calculate", {"code": "0.417", "what": "x"})]), turn("The gain is 41.7%."), seen=seen))
    done, events = last(paperagent.ask(run, READER, "Gain?"))
    assert "41.7" in seen[1][-1]["text"] and done["text"] == "The gain is 41.7%." and len(run.replies) == 3
    assert {"reset": True} in events
    seen.clear()
    run = paperagent.Run(source(), script(*[turn('Fast [p. 2: "widgets are ten times faster"].')] * 2, seen=seen))
    done, _ = last(paperagent.ask(run, READER, "Fast?"))
    assert "word for word" in seen[1][-1]["text"] and done["sources"][0]["ok"] is False  # shown, and marked


def test_the_loop_ends():
    endless = [turn("", [("calculate", {"code": "1", "what": ""})])] * 50
    with pytest.raises(paperagent.AgentError):
        list(paperagent.ask(paperagent.Run(source(), script(*endless)), READER, "?"))
    for stop in ("refusal", "length"):
        with pytest.raises(paperagent.AgentError):
            list(paperagent.ask(paperagent.Run(source(), script(turn("", stop=stop))), READER, "?"))


def test_plan_keeps_only_stops_tied_to_a_real_passage():
    stop = {**STOP, "why": "Core idea", "minutes": 4}
    good = {"gist": "It drafts tokens.", "know_first": [{"term": "KV cache", "plain": "Saved keys."}],
            "stops": [stop, {**stop, "title": "Length", "page": 1, "quote": "our contribution is the adaptive draft length"}, {**stop, "quote": "not in the paper at all"}]}
    seen = []
    run = paperagent.Run(source(), script(turn("no json"), turn("```json\n" + json.dumps(good) + "\n```"), seen=seen))
    done, events = last(paperagent.plan(run, READER))
    assert [(s["title"], s["page"]) for s in done["plan"]["stops"]] == [("Verify in one pass", 2), ("Length", 3)]
    assert not any("text" in e for e in events) and "JSON" in seen[1][-1]["text"]


def test_feedback_needs_a_gap_and_shows_where_to_look():
    reply = {"verdict": "partly", "right": "One pass.", "gap": "Why order matters.", "look": {"page": 1, "quote": QUOTE}, "idea": "acceptance rule", "next": "What if token 2 fails?"}
    done, _ = last(paperagent.check(paperagent.Run(source(), script(turn(json.dumps(reply)))), READER, STOP, "It checks all", STOP["question"]))
    assert done["feedback"]["look"] == {"page": 2, "quote": QUOTE} and done["feedback"]["idea"] == "acceptance rule"
    fine = {**reply, "verdict": "got_it"}
    done, _ = last(paperagent.check(paperagent.Run(source(), script(turn(json.dumps(fine)))), READER, STOP, "x", "q"))
    assert done["feedback"]["gap"] == "" and done["feedback"]["idea"] == ""


def _finding(**more):
    return {"claim": "Widgets is faster", "verdict": "shaky", "why": "Only 77 requests.", "page": 2, "quote": QUOTE, **more}


def test_audit_runs_specialists_and_an_editor_that_cannot_add_sources():
    row = {"from": [1, 2, 99], "claim": "Faster", "verdict": "shaky", "why": "Small sample.", "quote": "invented", "page": 1}
    edited = {"summary": "Trust it for small loads.", "rows": [row, {**row, "from": []}, {**row, "verdict": "great"}], "settle_it": "More requests."}

    def make_run(name):
        if name == "Editor":
            return paperagent.Run(source(), script(turn(json.dumps(edited))), name)
        if name == "Skeptic":
            def broken(*_):
                raise httpx.ConnectError("down")
                yield
            return paperagent.Run(source(), broken, name)
        made_up = _finding(quote="this sentence does not exist")
        return paperagent.Run(source(), script(turn("", [("calculate", {"code": "30/77", "what": "Share"})]),
                                               *[turn(json.dumps({"findings": [_finding(calculation="share"), made_up]}))] * 2), name)

    done, events = last(paperagent.audit(make_run))
    audit = done["audit"]
    assert len(audit["rows"]) == 1 and audit["findings"] == 2 and audit["incomplete"] is True
    assert audit["rows"][0]["sources"] == [{"page": 2, "quote": QUOTE, "ok": True}]
    assert audit["rows"][0]["agents"] == ["Comparisons", "Numbers"] and audit["rows"][0]["calculations"][0]["result"] == "0.38961"
    assert {e["step"]["agent"] for e in events if "step" in e} == {"Numbers", "Comparisons", "Skeptic", "Editor"}


def test_one_page_is_cut_from_the_pdf():
    pypdf = pytest.importorskip("pypdf")
    writer = pypdf.PdfWriter()
    for size in (100, 200, 300):
        writer.add_blank_page(size, size)
    out = io.BytesIO()
    writer.write(out)
    src = source()
    src.pdf = out.getvalue()
    page = pypdf.PdfReader(io.BytesIO(paperagent.page_pdf(src, 2)))
    assert len(page.pages) == 1 and page.pages[0].mediabox.width == 200
    assert paperagent.page_pdf(src, 9) == b""


# ---- the wire formats ------------------------------------------------------------------------------------------

TOOLS = [{"name": "calculate", "description": "Do arithmetic", "parameters": {"type": "object", "properties": {}}}]


def drain(gen):
    texts = []
    try:
        while True:
            texts.append(next(gen))
    except StopIteration as done:
        return texts, done.value


def test_openai_tool_turns(monkeypatch):
    sent = []
    chunks = [
        {"choices": [{"delta": {"content": "Checking"}}], "model": "gpt-x"},
        {"choices": [{"delta": {"tool_calls": [{"index": 0, "id": "call_a", "function": {"name": "calculate", "arguments": '{"co'}}]}}]},
        {"choices": [{"delta": {"tool_calls": [{"index": 0, "function": {"arguments": 'de":"1+1"}'}}, {"index": 1, "id": "call_b", "function": {"name": "calculate", "arguments": "{bad"}}]}}]},
        {"choices": [{"delta": {}, "finish_reason": "tool_calls"}], "usage": {"prompt_tokens": 100, "completion_tokens": 9}},
    ]

    def handle(request):
        sent.append(json.loads(request.content))
        return httpx.Response(200, text="".join(f"data: {json.dumps(c)}\n\n" for c in chunks) + "data: [DONE]\n\n")

    monkeypatch.setenv("OPENAI_API_KEY", "test")
    http = httpx.Client(transport=httpx.MockTransport(handle))
    texts, first = drain(llm.converse(llm.get("openai"), "Rules", [{"role": "user", "text": "Hi"}], TOOLS, client=http))
    assert texts == ["Checking"] and first.reply.output_tokens == 9
    assert first.calls == [{"id": "call_a", "name": "calculate", "input": {"code": "1+1"}}, {"id": "call_b", "name": "calculate", "input": None}]
    drain(llm.converse(llm.get("openai"), "Rules", [{"role": "user", "text": "Hi"}, {"role": "assistant", "turn": first},
                                                    {"role": "tool", "id": "call_a", "text": "2"}, {"role": "tool", "id": "call_b", "text": "Error"}], TOOLS, client=http))
    messages = sent[1]["messages"]
    assert [m["role"] for m in messages] == ["system", "user", "assistant", "tool", "tool"]
    assert messages[2]["tool_calls"][0]["function"] == {"name": "calculate", "arguments": '{"code":"1+1"}'}
    assert messages[3] == {"role": "tool", "tool_call_id": "call_a", "content": "2"}
    assert sent[0]["tools"][0]["function"]["name"] == "calculate"


def test_claude_tool_turns_through_the_real_sdk():
    """The SDK parses a recorded-shape stream, and the thinking and tool blocks go back as they came."""
    anthropic = pytest.importorskip("anthropic")
    try:
        import httpx2 as http  # what newer SDKs are built on
    except ImportError:
        http = httpx
    sent = []
    usage = {"input_tokens": 50, "output_tokens": 1, "cache_read_input_tokens": 900, "cache_creation_input_tokens": 0}
    events = [
        {"type": "message_start", "message": {"id": "m", "type": "message", "role": "assistant", "model": "claude-haiku-5-5", "content": [], "stop_reason": None, "stop_sequence": None, "usage": usage}},
        {"type": "content_block_start", "index": 0, "content_block": {"type": "thinking", "thinking": "", "signature": ""}},
        {"type": "content_block_delta", "index": 0, "delta": {"type": "signature_delta", "signature": "sig"}},
        {"type": "content_block_stop", "index": 0},
        {"type": "content_block_start", "index": 1, "content_block": {"type": "tool_use", "id": "toolu_1", "name": "look_at_page", "input": {}}},
        {"type": "content_block_delta", "index": 1, "delta": {"type": "input_json_delta", "partial_json": '{"page": 2}'}},
        {"type": "content_block_stop", "index": 1},
        {"type": "message_delta", "delta": {"stop_reason": "tool_use", "stop_sequence": None}, "usage": {"output_tokens": 20}},
        {"type": "message_stop"},
    ]

    def handle(request):
        sent.append(json.loads(request.content))
        return http.Response(200, headers={"content-type": "text/event-stream"}, text="".join(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in events))

    sdk = anthropic.Anthropic(api_key="test", http_client=http.Client(transport=http.MockTransport(handle)))
    p = llm.get("claude-haiku")
    _, first = drain(llm.converse(p, "Rules", [{"role": "user", "text": "Hi"}], TOOLS, client=sdk))
    assert first.calls == [{"id": "toolu_1", "name": "look_at_page", "input": {"page": 2}}]
    assert first.reply.cache_read_tokens == 900 and first.reply.usd > 0
    drain(llm.converse(p, "Rules", [{"role": "user", "text": "Hi"}, {"role": "assistant", "turn": first},
                                    {"role": "tool", "id": "toolu_1", "text": "Attached", "pdf": b"%PDF-1"}, {"role": "user", "text": "Answer now."}], TOOLS, client=sdk))
    assistant, user = sent[1]["messages"][1:]
    assert assistant["content"][0] == {"type": "thinking", "thinking": "", "signature": "sig"}
    assert assistant["content"][1] == {"type": "tool_use", "id": "toolu_1", "name": "look_at_page", "input": {"page": 2}}
    result, note = user["content"]
    assert result["type"] == "tool_result" and result["content"][1]["source"]["media_type"] == "application/pdf" and note["text"] == "Answer now."
    assert sent[1]["system"] == sent[0]["system"] and sent[1]["tools"] == sent[0]["tools"]


# ---- the API ---------------------------------------------------------------------------------------------------


@pytest.fixture
def agent(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test")
    monkeypatch.setattr(paperagent, "load", lambda version: source())
    replies = []

    def converse(p, system, messages, tools, **_):
        reply = replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        yield reply.reply.text
        return reply

    monkeypatch.setattr(llm, "converse", converse)
    return replies


@pytest.fixture
def people(board):  # noqa: F811
    owner, ann = client(board), client(board)
    sign_in(owner, "owner")
    code = owner.post("/api/admin/invites", json={}, headers=H).json()["code"]
    assert sign_in(ann, "ann", invite=code).status_code == 200
    return SimpleNamespace(owner=owner, ann=ann, uid=ann.get("/api/me").json()["user"]["uid"], store=board.store)


def post(c, **body):
    reply = c.post("/api/papers/agent", json={"arxiv": "2612.00001v1", **body}, headers=H)
    return reply, [json.loads(line) for line in reply.text.splitlines()] if reply.status_code == 200 else None


def test_an_answer_is_streamed_and_paid_by_the_reader(people, agent):
    assert people.ann.get("/api/me").json()["paper_agent"] is True
    agent.append(turn(f'In one pass [p. 2: "{QUOTE}"].', usd=0.02))
    reply, events = post(people.ann, task="ask", question="Why?")
    assert reply.headers["content-type"].startswith("application/x-ndjson")
    assert events[-1]["text"] == "In one pass [[1]]." and events[-1]["model"]["label"]
    assert tutor.usage(people.store, people.uid)["usd"] == 0.02 and tutor.board_usage(people.store)["usd"] == 0.02


def test_signed_out_bad_ids_and_empty_questions(board, people, agent):  # noqa: F811
    assert client(board).post("/api/papers/agent", json={"arxiv": "2612.00001", "task": "ask", "question": "?"}, headers=H).status_code == 401
    assert client(board).get("/api/papers/agent/2612.00001").status_code == 401
    assert post(people.ann, arxiv="../etc/passwd", task="ask", question="?")[0].status_code == 400
    assert people.ann.get("/api/papers/agent/nope").status_code == 400
    for body in ({"task": "ask"}, {"task": "teach"}, {"task": "check", "stop": STOP}):
        assert post(people.ann, **body)[0].status_code == 400
    assert post(people.ann, task="shell", question="?")[0].status_code == 422


def test_limits_stop_a_member_before_the_model_is_asked(people, agent, monkeypatch):
    monkeypatch.setattr(paper_agent, "REQUESTS_PER_DAY", 1)
    agent.extend([turn("One."), turn("Two.")])
    assert post(people.ann, task="ask", question="?")[0].status_code == 200
    assert post(people.ann, task="ask", question="?")[0].status_code == 429
    assert post(people.owner, task="ask", question="?")[0].status_code == 200  # no daily limit for an admin
    monkeypatch.setattr(paper_agent, "REQUESTS_PER_DAY", 99)
    people.store.set("tutor_usage", f"{people.uid}__{tutor.month()}", {"usd": 10.0})
    assert post(people.ann, task="ask", question="?")[0].status_code == 429
    people.store.set("tutor_usage", f"{people.uid}__{tutor.month()}", {"usd": 0.0})
    people.store.set("study_chat_access", people.uid, {"study_chat": False})
    assert post(people.ann, task="ask", question="?")[0].status_code == 403
    assert not agent


def test_a_failure_is_reported_without_the_providers_words_and_frees_the_reader(people, agent):
    agent.extend([llm.ProviderError("secret upstream detail"), turn("Fine.")])
    _, events = post(people.ann, task="ask", question="?")
    assert "did not finish" in events[-1]["error"] and "secret" not in json.dumps(events)
    assert post(people.ann, task="ask", question="?")[1][-1]["text"] == "Fine."


def test_an_expensive_answer_stops(people, agent):
    agent.extend([turn("", [("calculate", {"code": "1", "what": "x"})], usd=5.0), turn("Never.")])
    _, events = post(people.owner, task="ask", question="?")
    assert "narrower" in events[-1]["error"] and len(agent) == 1
    assert tutor.board_usage(people.store)["usd"] == 5.0  # what was used is still charged


def test_the_evidence_check_is_shared_and_only_an_admin_repeats_it(people, agent, monkeypatch):
    done = {"done": True, "audit": {"summary": "Fine", "rows": [], "at": 1.0}}
    runs = []

    def audit(make_run):
        runs.append(1)
        yield json.loads(json.dumps(done))

    monkeypatch.setattr(paperagent, "audit", audit)
    assert post(people.ann, task="audit")[1][-1]["audit"]["summary"] == "Fine"
    assert post(people.ann, task="audit", again=True)[1][-1]["audit"]["model"] and len(runs) == 1
    post(people.owner, task="audit", again=True)
    assert len(runs) == 2
    info = people.ann.get("/api/papers/agent/2612.00001v1").json()
    assert info["evidence"]["summary"] == "Fine" and info["title"] == "Speculative Widgets"


def test_a_hidden_paper_is_not_read(people, agent):
    people.store.set("paper_paths", "widgets", {"arxiv": "2612.00001", "status": "hidden", "path": "{}"})
    assert post(people.ann, task="ask", question="?")[0].status_code == 409


def test_members_never_get_a_premium_model(monkeypatch):
    for name in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY"):
        monkeypatch.setenv(name, "test")
    monkeypatch.setenv("GYMHUB_PAPER_AGENT_MODEL", "claude-opus")
    assert paper_agent.model_for(SimpleNamespace(is_admin=True)).id == "claude-opus"
    assert paper_agent.model_for(SimpleNamespace(is_admin=False)).id == "claude-haiku"
