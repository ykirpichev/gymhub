"""Paper paths drafted from arXiv papers (gymhub/paperpaths.py) and the admin import (gymhub/board/papers.py)."""

import json
import re
from types import SimpleNamespace

import httpx
import pytest

from gymhub import paperpaths
from gymhub.board import papers as board_papers
from tests.test_board_auth import H, board, client, sign_in  # noqa: F401  (fixture)

PAGES = [
    "Speculative Widgets\nAbstract\nWe present Widgets, a method that cuts decode latency.\n1 Introduction\n"
    "Large models are slow to decode because each token waits for the previous one.",
    "3 Method\nThe draft model proposes k tokens and the target model verifies them in one pass.\n"
    "Figure 2: Accepted tokens per verification step.\n4 Results\n"
    "Widgets reduces end-to-end latency by 2.4x on an H100 compared with greedy decoding.",
    "5 Related work\nSpeculative decoding was introduced by prior work; our contri-\nbution is the adaptive draft length.",
]


def paper():
    return paperpaths.Paper("2612.00001", "Speculative Widgets: Faster Decoding", ["A. One", "B. Two", "C. Three", "D. Four"],
                            "We present Widgets.", "2026-12-14", list(PAGES))


def choice(right="It verifies several draft tokens in one pass."):
    return {"kind": "choice", "prompt": "Why is it faster?", "why": "One target pass checks k tokens.",
            "choices": [[right, True], ["It skips layers.", False], ["It uses a smaller vocabulary.", False]]}


def raw():
    return {
        "short": "Speculative Widgets", "topic": "llm", "blurb": "Faster decoding with a draft model.",
        "steps": [
            {"id": "problem", "title": "Why decoding is slow", "minutes": 5,
             "read": [{"label": "Section 1", "page": 1, "find": "1 Introduction"}],
             "aid": "Each token waits for the last.", "claims": [], "check": choice()},
            {"id": "method", "title": "Draft and verify", "minutes": 10,
             "read": [{"label": "Figure 2", "page": 2, "find": "Figure 2: Accepted tokens"},
                      {"label": "Section 9", "page": 2, "find": "9 Nowhere"}],
             "aid": "Draft k, verify once.", "check": {"kind": "number", "prompt": "k = 4, all accepted: tokens per pass?",
                                                      "answer": 4, "tolerance": 0, "why": "All four.", "hint": "Count accepted."}},
            {"id": "results", "title": "What they measured", "minutes": 6,
             "read": [{"label": "Section 4", "page": 2, "find": "4 Results"}],
             "aid": "2.4x on H100.",
             "claims": [
                 {"text": "2.4x lower latency than greedy decoding on an H100.", "page": 2,
                  "quote": "Widgets reduces end-to-end latency by 2.4x on an H100 compared with greedy decoding"},
                 {"text": "3.1x lower latency on an A100.", "page": 2,
                  "quote": "Widgets reduces end-to-end latency by 2.4x on an H100 compared with greedy decoding"},
                 {"text": "Faster decoding.", "page": 1, "quote": "Widgets reduces end-to-end latency by 2.4x"},
             ],
             "check": choice("Latency, against greedy decoding.")},
            {"id": "new", "title": "What is new", "minutes": 4,
             "read": [{"label": "Related work", "page": 3, "find": "5 Related work"}],
             "aid": "The adaptive length.",
             "claims": [{"text": "The contribution is the adaptive draft length.", "page": 3,
                         "quote": "our contribution is the adaptive draft length"}],
             "check": choice("The adaptive draft length.")},
            {"id": "recall", "title": "Recall", "minutes": 4, "recall": True, "aid": "No notes.",
             "check": {"kind": "number", "prompt": "k=3, 2 accepted plus the bonus token?", "answer": 3, "tolerance": 0, "why": "2 + 1."}},
        ],
    }


def test_parse_ids_reads_links_digests_and_bare_ids():
    text = """* [Lento](https://huggingface.co/papers/2612.18627?utm_source=digest-papers&utm_medium=email)
    https://arxiv.org/abs/2205.14135v2 and arxiv.org/pdf/2612.18627 again, 2309.06180, version 1.2.3, 12345.678901"""
    assert paperpaths.parse_ids(text) == ["2612.18627", "2205.14135", "2309.06180"]


def test_verify_keeps_only_what_the_pdf_backs():
    path, report = paperpaths.verify(paper(), raw())
    assert path["id"] == "speculative-widgets" and path["authors"].startswith("A. One, B. Two et al.")
    assert path["pdf"] == "https://arxiv.org/pdf/2612.00001"
    steps = {s["id"]: s for s in path["steps"]}
    assert list(steps) == ["problem", "method", "results", "new", "recall"]
    # The made-up section link is dropped; a quote on the wrong page and a number not on the page are dropped.
    assert steps["method"]["read"] == [["Figure 2", 2]]
    assert [c[0] for c in steps["results"]["claims"]] == ["2.4x lower latency than greedy decoding on an H100."]
    whys = sorted(d["why"] for d in report["claims_dropped"])
    assert whys == ["numbers not on the page: 3.1", "quote not found on page 1"]
    # A word hyphenated across a line break in the PDF still matches.
    assert steps["new"]["claims"][0][2] == "our contribution is the adaptive draft length"
    assert "read" not in steps["recall"] and steps["recall"]["recall"] is True
    assert steps["method"]["check"]["hint"] == "Count accepted."
    right = [c for c in steps["problem"]["check"]["choices"] if c[1]]
    assert len(right) == 1 and report["claims_kept"] == 2


def test_verify_drops_broken_checks_and_refuses_thin_drafts():
    draft = raw()
    draft["steps"][1]["check"]["choices"] = None
    draft["steps"][1]["check"]["kind"] = "choice"
    path, report = paperpaths.verify(paper(), draft)
    assert report["steps_dropped"] == [{"step": "method", "why": "a choice check needs 3-5 choices"}]
    draft["steps"][2]["check"]["choices"][1][1] = True  # two right answers
    draft["steps"][3]["read"] = []
    with pytest.raises(ValueError):
        paperpaths.verify(paper(), draft)


def test_draft_sends_page_numbered_text_and_records_cost():
    seen = {}

    def complete(provider, system, prompt, **kwargs):
        seen["prompt"] = prompt
        return SimpleNamespace(text="Here it is:\n" + json.dumps(raw()), stop="end", model="claude-sonnet-5-5", usd=0.21,
                               input_tokens=9000, output_tokens=3000)

    path, report = paperpaths.draft(paper(), SimpleNamespace(id="claude"), complete=complete)
    assert "[Page 2]\n3 Method" in seen["prompt"] and "Title: Speculative Widgets" in seen["prompt"]
    assert report["usd"] == 0.21 and report["model"] == "claude-sonnet-5-5" and path["title"] == "Speculative Widgets"


def _pdf(pages: list[str]) -> bytes:
    """A minimal text PDF, one Helvetica line per page."""
    objects = ["<< /Type /Catalog /Pages 2 0 R >>", None, "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    kids = []
    for text in pages:
        stream = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET"
        objects.append(f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream")
        objects.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents {len(objects)} 0 R "
                       "/Resources << /Font << /F1 3 0 R >> >> >>")
        kids.append(f"{len(objects)} 0 R")
    objects[1] = f"<< /Type /Pages /Kids [{' '.join(kids)}] /Count {len(kids)} >>"
    out, offsets = b"%PDF-1.4\n", []
    for n, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += f"{n} 0 obj\n{body}\nendobj\n".encode()
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode()
    out += "".join(f"{o:010d} 00000 n \n" for o in offsets).encode()
    out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode()
    return out


def test_fetch_reads_metadata_and_page_texts():
    atom = """<feed xmlns="http://www.w3.org/2005/Atom"><entry><id>http://arxiv.org/abs/2612.00001v1</id>
      <title>Speculative  Widgets:
       Faster Decoding</title><summary> We present Widgets. </summary><published>2026-12-14T00:00:00Z</published>
      <author><name>A. One</name></author><author><name>B. Two</name></author></entry></feed>"""
    long = "word " * 300
    pdf = _pdf([f"Page one {long}", f"Page two {long}"])

    def handler(request):
        if request.url.host == "export.arxiv.org":
            assert request.url.params["id_list"] == "2612.00001"
            return httpx.Response(200, text=atom)
        assert request.url.path == "/pdf/2612.00001" and request.headers["user-agent"] == paperpaths.USER_AGENT
        return httpx.Response(200, content=pdf)

    got = paperpaths.fetch("2612.00001", httpx.Client(transport=httpx.MockTransport(handler), headers={"User-Agent": paperpaths.USER_AGENT}))
    assert got.title == "Speculative Widgets: Faster Decoding" and got.authors == ["A. One", "B. Two"]
    assert len(got.pages) == 2 and got.pages[1].startswith("Page two")


# ---- the board ---------------------------------------------------------------------------------------------

@pytest.fixture()
def drafting(monkeypatch, tmp_path):
    calls = []
    monkeypatch.setattr(board_papers, "BUNDLED", tmp_path / "no-bundled-paths")  # only what each test imports

    def fake_fetch(arxiv):
        calls.append(arxiv)
        if arxiv == "2612.99999":
            raise LookupError("arXiv has no paper 2612.99999")
        return paper()

    def fake_draft(p, provider):
        return paperpaths.verify(p, raw())[0], {"claims_kept": 2, "model": "claude-sonnet-5-5", "usd": 0.2}

    monkeypatch.setattr(board_papers, "model", lambda **kwargs: SimpleNamespace(id="claude", public=lambda: {"id": "claude"}))
    monkeypatch.setattr(paperpaths, "fetch", fake_fetch)
    monkeypatch.setattr(paperpaths, "draft", fake_draft)
    board_papers._forget()
    return calls


def _people(board):
    board.store.set("settings", "auth", {"allowed_domains": ["example.com"]})
    owner, ann = client(board), client(board)
    assert sign_in(owner, "owner").status_code == 200
    assert sign_in(ann, "ann").status_code == 200
    return owner, ann


def test_admin_drafts_reviews_and_publishes_a_paper_for_everyone(board, drafting):
    owner, ann = _people(board)
    assert ann.post("/api/admin/papers/draft", json={"arxiv": "2612.00001"}, headers=H).status_code == 403
    links = owner.post("/api/admin/papers/links", json={"text": "https://huggingface.co/papers/2612.00001?utm=x 2612.99999"}, headers=H).json()
    assert links["papers"] == [{"arxiv": "2612.00001", "id": None}, {"arxiv": "2612.99999", "id": None}]
    made = owner.post("/api/admin/papers/draft", json={"arxiv": "https://arxiv.org/abs/2612.00001"}, headers=H)
    assert made.status_code == 200, made.text
    assert made.json()["status"] == "draft" and made.json()["id"] == "speculative-widgets"
    assert owner.post("/api/admin/papers/draft", json={"arxiv": "2612.99999"}, headers=H).status_code == 404
    # A second draft of the same paper reuses it unless replaced; drafts are not public.
    assert owner.post("/api/admin/papers/draft", json={"arxiv": "2612.00001"}, headers=H).json()["id"] == "speculative-widgets"
    assert drafting == ["2612.00001", "2612.99999"]
    guest = client(board)
    assert guest.get("/api/guest/papers").json() == {"papers": []}
    assert guest.get("/api/guest/papers/speculative-widgets").status_code == 404
    assert owner.get("/api/admin/papers/speculative-widgets").json()["status"] == "draft"
    listed = owner.get("/api/admin/papers").json()
    assert [p["id"] for p in listed["papers"]] == ["speculative-widgets"] and listed["drafted_today"] == 2
    assert owner.post("/api/admin/papers/speculative-widgets", json={"action": "publish"}, headers=H).json()["status"] == "published"
    cards = guest.get("/api/guest/papers").json()["papers"]
    assert cards[0]["id"] == "speculative-widgets" and cards[0]["steps"] == 5
    path = ann.get("/api/guest/papers/speculative-widgets").json()
    assert path["steps"][2]["claims"][0][1] == 2
    # An admin's edit is shape-checked and shows up for readers.
    path["blurb"] = "Edited."
    assert owner.put("/api/admin/papers/speculative-widgets", json={"path": {"steps": []}}, headers=H).status_code == 400
    assert owner.put("/api/admin/papers/speculative-widgets", json={"path": path}, headers=H).status_code == 200
    assert guest.get("/api/guest/papers/speculative-widgets").json()["blurb"] == "Edited."
    owner.post("/api/admin/papers/speculative-widgets", json={"action": "hide"}, headers=H)
    assert guest.get("/api/guest/papers").json() == {"papers": []}


def test_daily_draft_limit(board, drafting, monkeypatch):
    owner, _ann = _people(board)
    monkeypatch.setattr(board_papers, "DAILY_DRAFTS", 1)
    assert owner.post("/api/admin/papers/draft", json={"arxiv": "2612.00001"}, headers=H).status_code == 200
    reply = owner.post("/api/admin/papers/draft", json={"arxiv": "2612.00001", "replace": True}, headers=H)
    assert reply.status_code == 429


def test_no_model_means_no_drafts(board, monkeypatch):
    owner, _ann = _people(board)
    monkeypatch.setattr(board_papers, "model", lambda **kwargs: None)
    assert owner.post("/api/admin/papers/draft", json={"arxiv": "2612.00001"}, headers=H).status_code == 503


def test_members_read_any_paper_on_the_fly_within_a_daily_cap(board, drafting, monkeypatch):
    owner, ann = _people(board)
    monkeypatch.setattr(board_papers, "MEMBER_DAILY", 1)
    assert client(board).post("/api/papers/read", json={"arxiv": "2612.00001"}, headers=H).status_code == 401
    made = ann.post("/api/papers/read", json={"arxiv": "https://huggingface.co/papers/2612.00001"}, headers=H).json()
    assert made == {"id": "speculative-widgets", "status": "fresh", "new": True}
    # Readable by members with the link, labelled; not listed for everyone until an admin publishes it.
    assert ann.get("/api/papers/speculative-widgets").json()["status"] == "fresh"
    assert client(board).get("/api/guest/papers").json() == {"papers": []}
    # The same paper again costs nothing; a new one is over the cap.
    assert ann.post("/api/papers/read", json={"arxiv": "2612.00001"}, headers=H).json()["new"] is False
    assert ann.post("/api/papers/read", json={"arxiv": "2612.00002"}, headers=H).status_code == 429
    assert owner.get("/api/admin/papers").json()["papers"][0]["status"] == "fresh"
    owner.post("/api/admin/papers/speculative-widgets", json={"action": "hide"}, headers=H)
    assert ann.get("/api/papers/speculative-widgets").status_code == 404
    assert ann.post("/api/papers/read", json={"arxiv": "2612.00001"}, headers=H).status_code == 409


def test_admin_submits_an_agent_written_draft_checked_on_the_board(board, drafting):
    owner, ann = _people(board)
    bad = raw()
    bad["steps"][2]["claims"][0]["quote"] = "Widgets reduces latency by 9x everywhere on every GPU"
    assert ann.post("/api/admin/papers/submit", json={"arxiv": "2612.00001", "draft": bad}, headers=H).status_code == 403
    row = owner.post("/api/admin/papers/submit", json={"arxiv": "2612.00001", "draft": bad}, headers=H).json()
    assert row["status"] == "draft" and row["report"]["claims_kept"] == 1
    assert any("not found" in d["why"] for d in row["report"]["claims_dropped"])


def test_cli_checks_an_agent_written_draft(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(paperpaths, "fetch", lambda arxiv: paper())
    (tmp_path / "draft.json").write_text(json.dumps(raw()))
    assert paperpaths.main(["check", "https://arxiv.org/abs/2612.00001", str(tmp_path / "draft.json"), "--out", str(tmp_path / "out")]) == 0
    path = json.loads((tmp_path / "out" / "speculative-widgets.json").read_text())
    assert path["arxiv"] == "2612.00001" and "2 claims kept" in capsys.readouterr().out


def test_bundled_paths_are_published_and_valid(board, monkeypatch, tmp_path):
    assert len(board_papers.bundled()) >= 12  # the 2026-12-14 digest batch
    shipped = board_papers.bundled()
    for pid, path in shipped.items():  # every reviewed path in the repository renders and links to its own PDF
        assert board_papers._shape_ok(path) is None, pid
        assert path["pdf"] == f"https://arxiv.org/pdf/{path['arxiv']}"
        assert path["steps"][-1].get("recall") is True
        assert path["drafted"]["model"], pid  # readers are told when a model wrote the guide
        # Text extracted from a PDF can lose its spaces. A quote is there to be read.
        for step in path["steps"]:
            for _, _, quote in step.get("claims", []):
                assert not re.search(r"[A-Za-z]{22}", quote), (pid, quote)
    folder = tmp_path / "paper_paths"
    folder.mkdir()
    one = paperpaths.verify(paper(), raw())[0]
    (folder / "speculative-widgets.json").write_text(json.dumps(one))
    monkeypatch.setattr(board_papers, "BUNDLED", folder)
    board_papers._forget()
    guest = client(board)
    assert [c["id"] for c in guest.get("/api/guest/papers").json()["papers"]] == ["speculative-widgets"]
    assert guest.get("/api/guest/papers/speculative-widgets").json()["arxiv"] == "2612.00001"


def test_stored_and_bundled_papers_list_together(board, monkeypatch, tmp_path):
    """A store-published path has a numeric published_at, a bundled one has none: the list must still sort."""
    folder = tmp_path / "paper_paths"
    folder.mkdir()
    shipped = dict(paperpaths.verify(paper(), raw())[0], id="bundled-one", arxiv="2612.00002")
    (folder / "bundled-one.json").write_text(json.dumps(shipped))
    monkeypatch.setattr(board_papers, "BUNDLED", folder)
    stored = dict(paperpaths.verify(paper(), raw())[0], published_at=1765790000.0)
    board.store.set(board_papers.COLLECTION, stored["id"], {"kind": "paper", "arxiv": stored["arxiv"], "status": "published", "path": stored})
    board_papers._forget()
    reply = client(board).get("/api/guest/papers")
    assert reply.status_code == 200
    assert [c["id"] for c in reply.json()["papers"]] == [stored["id"], "bundled-one"]


def test_pasting_shipped_papers_is_free(board, drafting, monkeypatch, tmp_path):
    owner, ann = _people(board)
    shipped = paperpaths.verify(paper(), raw())[0]
    (tmp_path / "one.json").write_text(json.dumps(shipped))
    monkeypatch.setattr(board_papers, "BUNDLED", tmp_path)
    board_papers._forget()
    for pid, slug in [(shipped["arxiv"], shipped["id"]), ("2205.14135", "flash-attention")]:
        reply = ann.post("/api/papers/read", json={"arxiv": pid}, headers=H)
        assert reply.json() == {"id": slug, "status": "published", "new": False}
        assert owner.post("/api/admin/papers/links", json={"text": pid}, headers=H).json()["papers"][0]["id"] == slug
    assert not drafting and board_papers._today_count(board.store) == 0


def test_team_papers_name_the_team_without_arxivs_separator():
    # arXiv's API lists "DeepSeek-AI: Anyi Xu, ..." as the authors "DeepSeek-AI", ":", "Anyi Xu", ...
    assert paperpaths._authors(["DeepSeek-AI", ":", "Anyi Xu", "B. Li", "Bangcai Lin"]) == "DeepSeek-AI, Anyi Xu et al."
