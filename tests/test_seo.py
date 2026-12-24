"""Search indexing (gymhub/board/seo.py): only a public production board, and only at its own domain."""

import importlib
import xml.etree.ElementTree as ET

import pytest
from fastapi.testclient import TestClient


def _board(tmp_path, monkeypatch, auth="app", public_url="https://gymhub.dev", prefix=""):
    monkeypatch.setenv("GYMHUB_STORE", f"sqlite:{tmp_path / 'db.sqlite'}")
    monkeypatch.setenv("GYMHUB_AUTH", auth)
    monkeypatch.setenv("GYMHUB_GOOGLE_CLIENT_ID", "test-client")
    monkeypatch.setenv("GYMHUB_SESSION_KEY", "k" * 48)
    monkeypatch.setenv("GYMHUB_ADMIN_EMAILS", "owner@example.com")
    if public_url:
        monkeypatch.setenv("GYMHUB_PUBLIC_URL", public_url)
    else:
        monkeypatch.delenv("GYMHUB_PUBLIC_URL", raising=False)
    if prefix:
        monkeypatch.setenv("GYMHUB_STORE_PREFIX", prefix)
    else:
        monkeypatch.delenv("GYMHUB_STORE_PREFIX", raising=False)
    import gymhub.board.app as app_module

    return importlib.reload(app_module).app


def test_public_board_is_indexed_at_its_domain(tmp_path, monkeypatch):
    c = TestClient(_board(tmp_path, monkeypatch), base_url="https://gymhub.dev")
    robots = c.get("/robots.txt")
    assert robots.status_code == 200
    assert "Sitemap: https://gymhub.dev/sitemap.xml" in robots.text
    assert "Disallow: /api/" in robots.text and "Disallow: /\n" not in robots.text
    sitemap = c.get("/sitemap.xml")
    assert sitemap.headers["content-type"].startswith("application/xml")
    for loc in ("https://gymhub.dev/", "https://gymhub.dev/privacy", "https://gymhub.dev/terms"):
        assert f"<loc>{loc}</loc>" in sitemap.text
    page = c.get("/")
    assert '<link rel="canonical" href="https://gymhub.dev/">' in page.text
    assert '<meta name="description"' in page.text and 'og:url" content="https://gymhub.dev/"' in page.text
    assert "x-robots-tag" not in page.headers
    assert "x-robots-tag" not in c.get("/privacy").headers


def test_sitemap_targets_are_canonical_public_pages(tmp_path, monkeypatch):
    """Follow the sitemap as a signed-out reader, including the bundled paper guides."""
    from gymhub.board import papers
    from tests.test_guest import guest_course

    monkeypatch.setenv("GYMHUB_OPEN_COURSES", "flash-attention")
    monkeypatch.setattr(papers, "_cache", {})
    c = TestClient(_board(tmp_path, monkeypatch), base_url="https://gymhub.dev", follow_redirects=False)
    from gymhub.board import app

    guest_course(app.store, "flash-attention")
    guest_course(app.store, "basics")
    root = ET.fromstring(c.get("/sitemap.xml").content)
    urls = [node.text for node in root.findall(".//{*}loc")]
    assert len(urls) == len(set(urls))
    assert "https://gymhub.dev/study/flash-attention" in urls
    assert 'href="/study/flash-attention"' in c.get("/gyms/flash-attention").text
    assert 'href="/study/papers"' in c.get("/papers").text
    assert "https://gymhub.dev/gyms/basics/essay" not in urls
    for url in urls:
        assert url.startswith("https://gymhub.dev/") and "#" not in url and "?" not in url
        page = c.get(url)
        assert page.status_code == 200 and page.headers["content-type"].startswith("text/html"), url
        assert "noindex" not in page.headers.get("x-robots-tag", "").lower(), url
        assert 'name="robots" content="noindex' not in page.text, url
        assert (f'<link rel="canonical" href="{url}">' in page.text
                or page.headers.get("link") == f'<{url}>; rel="canonical"'), url

    monkeypatch.setenv("GYMHUB_OPEN_COURSES", "")
    assert "/study/flash-attention" not in c.get("/sitemap.xml").text
    assert 'href="/study/flash-attention"' not in c.get("/gyms/flash-attention").text


def test_home_and_workspace_have_separate_metadata(tmp_path, monkeypatch):
    c = TestClient(_board(tmp_path, monkeypatch), base_url="https://gymhub.dev")
    home = c.get("/").text
    assert "<title>GymHub · Programming" in home and 'og:title" content="GymHub · Programming' in home
    assert "Rust, Go and Rattle" in home.split("</head>")[0]
    intro = home.split('<main id="view">')[1].split("</main>")[0]
    assert 'href="/gyms"' in intro and 'href="/papers"' in intro and "Rust, Go and Rattle" in intro
    for path in ("/guest", "/guest/", "/?signin=1", "/static/index.html", "/unknown"):
        page = c.get(path)
        assert page.headers["x-robots-tag"] == "noindex"
        assert 'rel="canonical"' not in page.text and 'id="home-intro"' not in page.text


@pytest.mark.parametrize("auth", ["app", "iap", "dev"])
def test_only_google_sign_in_sends_the_board_origin(tmp_path, monkeypatch, auth):
    c = TestClient(_board(tmp_path, monkeypatch, auth=auth), base_url="https://gymhub.dev")
    expected = "strict-origin-when-cross-origin" if auth == "app" else "same-origin"
    assert c.get("/").headers["referrer-policy"] == expected
    for path in ("/guest", "/api/auth/config", "/privacy", "/static/app.js"):
        assert c.get(path).headers["referrer-policy"] == "same-origin"


def test_run_app_address_of_the_same_board_is_not_indexed(tmp_path, monkeypatch):
    c = TestClient(_board(tmp_path, monkeypatch), base_url="https://gymhub-board-abc-uc.a.run.app")
    assert c.get("/robots.txt").text == "User-agent: *\nDisallow: /\n"
    assert c.get("/sitemap.xml").status_code == 404
    page = c.get("/")
    assert page.headers["x-robots-tag"] == "noindex, nofollow"
    assert '<link rel="canonical" href="https://gymhub.dev/">' in page.text  # points crawlers at the domain


@pytest.mark.parametrize("kind", ["staging", "iap", "no-domain"])
def test_private_boards_are_never_indexed(tmp_path, monkeypatch, kind):
    options = {"staging": {"prefix": "staging-"}, "iap": {"auth": "iap"}, "no-domain": {"public_url": ""}}[kind]
    c = TestClient(_board(tmp_path, monkeypatch, **options), base_url="https://gymhub.dev")
    assert c.get("/robots.txt").text == "User-agent: *\nDisallow: /\n"
    assert c.get("/sitemap.xml").status_code == 404
    assert c.get("/privacy").headers["x-robots-tag"] == "noindex, nofollow"
    assert "canonical" not in c.get("/").text
