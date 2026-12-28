"""Offline checks for the scheduled chapter publisher and the reader boundary."""
from collections import Counter
import json
import time

import pytest

from gymhub import llm
from gymhub.board import paper_budget, paper_chapters as chapters, paper_release, papers
from tests.test_board_auth import board, client, sign_in  # noqa: F401

PID = "2612.00001"
TEXT = "The two proposed designs use different queue lengths."
DRAFT = "Queue length distinguishes the two designs."


def source(pid=PID, version=None):
    sub = dict(page=2, top=.3, title="Results", children=[])
    return dict(version=version or pid + "v3", sha256="a" * 64,
                tree=[dict(page=1, top=.2, title="Method", children=[sub])], sections=[TEXT, TEXT])


@pytest.fixture
def catalog(board, monkeypatch):
    papers._forget()
    monkeypatch.setattr(papers, "bundled", lambda: {})
    monkeypatch.setattr(chapters.time, "sleep", lambda _: None)
    monkeypatch.setattr(chapters, "extract", source)
    monkeypatch.setenv("OPENAI_API_KEY", "test")
    path = {"id": "test", "arxiv": PID, "chapterData": {"tree": ["forged"]}}
    board.store.set(papers.COLLECTION, "test", dict(arxiv=PID, status="published", path=papers.encode_path(path)))
    return board.store


def response(model, data):
    return llm.Reply(json.dumps(data), "openai", model, input_tokens=200, output_tokens=100, usd=.00007)


def test_cycle_checks_nested_sections_without_ever_sending_readers_data(catalog, board, monkeypatch):
    calls = Counter()
    for status in ("draft", "hidden"):
        catalog.set(papers.COLLECTION, status, dict(arxiv="2612.00002", status=status))
    monkeypatch.setattr(paper_release, "main", lambda store, window: False)

    def complete(provider, system, prompt, **kw):
        assert provider.model == "gpt-6-luna" and provider.base_url == llm.OPENAI_URL
        assert provider.request_params(kw["effort"]) == dict(
            store=False, service_tier="default", reasoning_effort="low", response_format={"type": "json_object"})
        data = json.loads(prompt)
        assert data["source"]["1"].endswith(TEXT) and "forged" not in prompt
        if system == chapters.WRITE:
            calls[data["section"]] += 1
            return response(provider.model, {"full": DRAFT, "brief": "This is an unsupported summary."})
        assert system == chapters.VERIFY and data["candidates"]["full"] == DRAFT
        return response(provider.model, {"full": {"approved": True, "passages": [1]}})

    monkeypatch.setattr(llm, "complete", complete)
    guest = client(board)
    assert "chapterData" not in guest.get("/api/guest/papers/test").json()
    paper_budget.publish(catalog)
    data = guest.get("/api/guest/papers/test").json()["chapterData"]
    assert data["version"] == PID + "v3"
    assert [n["summary"] for n in chapters.summaries.flatten(data["tree"])] == [DRAFT, DRAFT]
    assert TEXT not in json.dumps(data) and "unsupported" not in json.dumps(data)
    monkeypatch.setattr(chapters, "extract", lambda *a: pytest.fail("duplicate PDF fetch"))
    paper_budget.publish(catalog, chapters_only=True)
    assert calls == {"Method": 1, "Results": 1}
    assert catalog.get(papers.META, "automatic-cost-" + papers._today()[:7])["micro_usd"] == 280


def test_reject_retry_and_resume_only_unfinished_sections(catalog, monkeypatch):
    calls = Counter()
    allowed = False

    def complete(provider, system, prompt, **kw):
        data = json.loads(prompt)
        name = data["section"]
        if system == chapters.WRITE:
            calls[name] += 1
            if name == "Method" and calls[name] == 1:
                raise TimeoutError
            return response(provider.model, {"brief": DRAFT})
        ok = name == "Method" or allowed
        return response(provider.model, {"brief": {"approved": True, "passages": [1 if ok else 999]}})

    monkeypatch.setattr(llm, "complete", complete)
    paper_budget.publish(catalog, chapters_only=True)
    assert calls == {"Method": 2, "Results": chapters.PASSES}
    doc = catalog.get(papers.CHAPTERS, PID)
    assert doc["remaining"] == 1
    tree = json.loads(doc["data"])["tree"]
    assert tree[0]["summary"] == DRAFT and "summary" not in tree[0]["children"][0]
    allowed = True
    catalog.set(papers.CHAPTERS, PID, {"retry_at": 0}, merge=True)
    monkeypatch.setattr(chapters, "extract", lambda pid, version: source(pid, version or pid+"v4"))
    paper_budget.publish(catalog, chapters_only=True)
    assert calls == {"Method": 2, "Results": chapters.PASSES + 1}
    assert catalog.get(papers.CHAPTERS, PID)["remaining"] == 0
    assert papers.published_paper("test")["chapterData"]["version"] == PID + "v3"


@pytest.mark.parametrize("verdict", [
    {"approved": False, "passages": [1]}, {"approved": "true", "passages": [1]},
    {"approved": True, "passages": []}, {"approved": True, "passages": [True]},
    {"approved": True, "passages": [1, 9]}, {"approved": True, "quote": "invented"},
])
def test_invalid_approval_never_publishes(verdict):
    def ask(provider, system, *_args, **_kw):
        return response(provider.model, {"full": DRAFT if system == chapters.WRITE else verdict})

    assert chapters.summarize(ask, ("gpt-6-luna",)*2, "section", TEXT, 0, "")[0] is None


def test_import_visibility_budget_and_overlap(catalog, board, monkeypatch):
    catalog.set(papers.COLLECTION, "test", {"status": "fresh"}, merge=True)
    monkeypatch.setattr(llm, "complete", lambda *a, **kw: pytest.fail("over budget"))
    ledger = "automatic-cost-" + papers._today()[:7]
    catalog.set(papers.META, ledger, {"micro_usd": 5_000_000})
    catalog.set(papers.META, "chapter-job", {"until": time.time() + 100})
    paper_budget.publish(catalog, chapters_only=True)
    assert not catalog.get(papers.CHAPTERS, PID)
    catalog.set(papers.META, "chapter-job", {"until": 0})
    paper_budget.publish(catalog, chapters_only=True)
    doc = catalog.get(papers.CHAPTERS, PID)
    assert doc["remaining"] == 2
    assert catalog.get(papers.META, ledger)["micro_usd"] == 5_000_000
    assert client(board).get("/api/guest/papers/test").status_code == 404
    reader = client(board)
    sign_in(reader, "owner")
    assert reader.get("/api/papers/test").json()["chapterData"]["version"] == PID + "v3"
    with pytest.raises(ValueError, match="Source or model"):
        chapters.fill(catalog, PID, dict(source(), sha256="d"*64), doc, time.monotonic()+10)


def test_empty_or_invalid_results_and_source_selection():
    assert chapters.passages("only a title") == {}
    text = ("A long section with explanations and numbers. " * 90).strip()
    spans = chapters.passages(text)
    assert len(spans) > 2 and all(len(p) >= 20 and p in text for p in spans.values())
    models = ("gpt-6-luna", "gpt-6-luna")
    for reply in (response("other", {"full": DRAFT}), response(models[0], {"full": ""}),
                  llm.Reply("{}", "openai", models[0], stop="length")):
        assert chapters.summarize(lambda *a, **kw: reply, models, "title", TEXT, 0, "")[0] is None


def test_selects_exact_arxiv_revision_and_checks_extracted_pdf(monkeypatch):
    import hashlib
    from pathlib import Path

    import httpx

    def handler(request):
        assert request.url.path == "/abs/" + PID
        return httpx.Response(200, text=f'<meta property="og:url" content="https://arxiv.org/abs/{PID}v3">')

    def run(command, **kwargs):
        path = Path(command[-1])
        assert path.name == PID + "v3.pdf" and not kwargs["env"]
        doc = dict(source(), sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        path.with_suffix(".json").write_text(json.dumps(doc))

    monkeypatch.setattr(chapters.paperpaths, "_client", lambda: httpx.Client(transport=httpx.MockTransport(handler)))
    monkeypatch.setattr(chapters.paperpaths, "download", lambda version, client: b"pdf")
    monkeypatch.setattr(chapters.subprocess, "run", run)
    monkeypatch.setattr(chapters.time, "sleep", lambda _: None)
    assert chapters.extract(PID, None)["version"] == PID + "v3"
    with pytest.raises(ValueError, match="revision"):
        chapters.extract(PID, "2612.00002v1")
