"""The read-only reader on a paused production board."""

import base64
import gzip
import hashlib
import html
import json
import os
import re
import subprocess

import pytest

from gymhub import courses
from gymhub.board import build_study, study
from tests.test_guard import H, REPO, _member, board, client  # noqa: F401
from tests.test_ui import _playwright_ready


@pytest.fixture()
def reader(tmp_path):
    for name in build_study.PUBLIC:
        course, = courses.courses(only=[name])
        (tmp_path / f"{name}.tar.gz").write_bytes(courses._pack(course))
    return build_study.build(tmp_path, REPO / "gymhub/board/static")


def test_only_public_chapters_in_reader(reader):
    fallback = reader.split("<main>")[1].split("</main>")[0]
    assert "<h1>FlashAttention</h1>" in fallback
    pages = dict(re.findall(r'<section data-chapter id="(\w+)">(.*?)</section>', fallback, re.S))
    assert len(pages) == 11 and set(pages) == {slug for group in build_study.PUBLIC.values() for slug in group}
    assert 'href="#memory_traffic"' in fallback and 'href="#/gym/' not in fallback
    assert sum("language-widget" in body for body in pages.values()) == 6
    assert "### Answer" not in fallback and "### Solution" not in fallback
    # Diagrams survive as SVG; any other HTML in a chapter stays escaped.
    assert pages["attention_basics"].count('<figure class="diagram">') == 2
    assert "<svg" in pages["version_map"] and 'id="d-arrow"' in reader


def test_reader_rejects_unsafe_diagram():
    from markdown_it import MarkdownIt
    md = MarkdownIt("commonmark", {"html": False})
    safe = '<figure class="diagram">\n<svg role="img" viewBox="0 0 10 10"><rect x="1" y="1" width="2" height="2" class="d-a"/></svg>\n</figure>'
    assert build_study.render(md, "Hi\n\n" + safe).count("<rect") == 1
    assert "&lt;script" in build_study.render(md, "<script>x</script>")
    for bad in ('<svg><script>alert(1)</script></svg>', '<svg onload="x()"></svg>',
                '<svg><a href="javascript:x">y</a></svg>'):
        with pytest.raises(ValueError):
            build_study.render(md, f'<figure class="diagram">\n{bad}\n</figure>')


def test_reader_during_database_pause(board, monkeypatch):
    owner, ann = _member(board)
    monkeypatch.setattr(study, "PAGE", b"Study")
    monkeypatch.setattr(study, "COMPRESSED", gzip.compress(study.PAGE))
    monkeypatch.setenv("GYMHUB_DAILY_READS", "1")
    board.fuse.flush()
    assert board.fuse.resting
    assert study.PATH in ann.get("/").text
    assert ann.get("/api/home").json()["study"]
    assert ann.post("/api/jobs", headers=H, json={}).status_code == 503
    assert ann.get("/static/app.js").status_code == 503
    assert ann.get(study.PATH + "/extra").status_code == 503
    assert ann.post(study.PATH, headers=H).status_code == 503
    assert owner.get("/api/me").status_code == 200
    monkeypatch.setattr(board, "_is_admin_request", lambda *_: pytest.fail("unexpected account lookup"))
    pending = board.fuse.pending.copy()
    for caller in (ann, client(board)):
        page = caller.get(study.PATH, headers={"Accept-Encoding": "gzip"})
        assert page.status_code == 200 and page.content == study.PAGE
        assert page.headers["content-encoding"] == "gzip"
        assert caller.get(study.PATH, headers={"If-None-Match": page.headers["etag"]}).status_code == 304
    assert board.fuse.pending["reads"] == pending["reads"]
    assert board.fuse.pending["writes"] == pending["writes"]
    assert board.fuse.pending["requests"] == pending["requests"] + 4
    assert board.fuse.pending["egress"] == pending["egress"] + 2 * len(study.COMPRESSED)
    monkeypatch.setattr(board, "_is_admin_request", lambda *_: False)
    monkeypatch.setenv("GYMHUB_DAILY_EGRESS_MB", "1")
    board.fuse.add("egress", 1_000_001)
    assert ann.get(study.PATH).status_code == 503
    assert study.PATH not in ann.get("/").text


def test_reader_offline(tmp_path, reader):
    reason = _playwright_ready()
    if reason:
        if os.environ.get("GYMHUB_UI_CHECKS") == "required":
            pytest.fail(reason)
        pytest.skip(reason)
    path = tmp_path / "reader.html"
    path.write_text(reader)
    subprocess.run(["node", str(REPO / "tests/ui/check_flash_reader.cjs"), path.as_uri() + "#tile_bounds"],
                   cwd=REPO, check=True, timeout=60)


def test_paper_reader_has_static_content_and_an_authorized_script():
    page = study.PAPERS.decode()
    [script] = re.findall(r"<script>(.*?)</script>", page, re.S)
    digest = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
    assert f"script-src 'sha256-{digest}'" in page.split("<body")[0]
    catalog, _ = json.JSONDecoder().raw_decode(script.split("const catalog=", 1)[1])
    fallback = page.split('<main id="view">')[1].split("</main>")[0]
    assert catalog and "<h1>" in fallback
    for paper in catalog:
        assert f'<h2>{html.escape(paper["title"])}</h2>' in fallback
        assert f'href="{html.escape(paper["pdf"])}"' in fallback


def test_paper_reader_during_database_pause(board, monkeypatch):
    _owner, ann = _member(board)
    monkeypatch.setattr(study, "PAGE", b"Study")
    monkeypatch.setenv("GYMHUB_DAILY_READS", "1")
    board.fuse.flush()
    assert study.PAPERS_PATH in ann.get("/").text
    assert ann.post(study.PAPERS_PATH, headers=H).status_code == 503
    assert ann.get(study.PAPERS_PATH + "/extra").status_code == 503
    assert ann.get("/api/guest/papers").status_code == 503
    monkeypatch.setattr(board, "_is_admin_request", lambda *_: pytest.fail("unexpected account lookup"))
    before = board.fuse.pending.copy()
    guest = client(board)
    page = guest.get(study.PAPERS_PATH, headers={"Accept-Encoding": "gzip"})
    assert page.status_code == 200 and page.content == study.PAPERS
    assert page.headers["etag"] != study.ETAG
    assert guest.get(study.PAPERS_PATH, headers={"If-None-Match": page.headers["etag"]}).status_code == 304
    assert board.fuse.pending["reads"] == before["reads"]
    assert board.fuse.pending["writes"] == before["writes"]
    assert board.fuse.pending["egress"] == before["egress"] + len(study.PAPERS_GZIP)
    catalog = json.loads(page.text.split("const catalog=")[1].split(";\n")[0])
    assert len({p["arxiv"] for p in catalog}) == 22
    assert all(len(p["steps"]) == 5 for p in catalog)
    monkeypatch.setattr(board, "_is_admin_request", lambda *_: False)
    monkeypatch.setenv("GYMHUB_DAILY_EGRESS_MB", "1")
    board.fuse.add("egress", 1_000_001)
    assert guest.get(study.PAPERS_PATH).status_code == 503


def test_architecture_study_edition(tmp_path, board, monkeypatch):
    course, = courses.courses(only=["computer-architecture"])
    (tmp_path / "computer-architecture.tar.gz").write_bytes(courses._pack(course))
    page = build_study.build_cpu(tmp_path, REPO / "gymhub/board/static")
    chapters = json.loads(page.split('id="pages" type="application/json">')[1].split("</script>")[0])
    assert len(chapters) == 22
    assert list(chapters) == list(build_study.CPU_LESSONS)
    assert len({unit for _, _, unit in chapters.values()}) == 7
    assert all(body.count('<details class="cpu-check">') == 1 for _, body, _ in chapters.values())
    assert "&lt;details" not in page and "&lt;/details" not in page
    assert "rv-pipeline" in chapters["pipeline"][1] and "rv-core" in chapters["first_loop"][1]
    assert "data:application/zip;base64," in page
    assert "### Solution" not in page and "### Tests" not in page
    owner, ann = _member(board)
    monkeypatch.setenv("GYMHUB_DAILY_READS", "1")
    board.fuse.flush()
    assert board.fuse.resting and study.CPU_PATH in ann.get("/").text
    guest = client(board)
    before = board.fuse.pending.copy()
    response = guest.get(study.CPU_PATH, headers={"Accept-Encoding": "gzip"})
    assert response.status_code == 200 and response.content == study.CPU
    assert board.fuse.pending["reads"] == before["reads"]
    assert board.fuse.pending["egress"] == before["egress"] + len(study.CPU_GZIP)
    assert guest.get(study.CPU_PATH + "/extra").status_code == 503
    assert ann.post(study.CPU_PATH, headers=H).status_code == 503
