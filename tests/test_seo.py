"""Search indexing (gymhub/board/seo.py): only a public production board, and only at its own domain."""

import importlib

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
