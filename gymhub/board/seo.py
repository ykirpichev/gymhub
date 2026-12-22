"""What search engines may index: robots.txt, sitemap.xml, the canonical link and X-Robots-Tag.

Only a public production board is indexed: in-app Google sign-in (GYMHUB_AUTH=app), a public URL
(GYMHUB_PUBLIC_URL, which `deploy/gcp.sh domain` sets) and no store prefix (staging has one). Even
then only requests to that URL's host are: the board's run.app address answers the same pages, and
search engines should list them once, at the domain. Everything else (staging, local boards, IAP)
tells crawlers to stay away and marks every response noindex.

The public library serves HTML at stable paths. The member and guest workspaces keep their #/ routes.
"""

from __future__ import annotations

import html
import os
from urllib.parse import urlsplit

from fastapi import APIRouter, Request
from fastapi.responses import PlainTextResponse, Response

router = APIRouter()

SITEMAP_PATHS = ("/", "/static/try.html", "/privacy", "/terms")
TITLE = "GymHub · Programming, Machine Learning and GPU Practice"
DESCRIPTION = ("Understand an AI paper, then build its key idea in code. Practice Rust, Go and Rattle, "
               "debug PyTorch code and benchmark CUDA and Triton kernels with a personal study plan.")


def public_url() -> str:
    """The public production URL without a trailing slash, or "" when this board is not indexed."""
    url = os.environ.get("GYMHUB_PUBLIC_URL", "").strip().rstrip("/")
    if not url.startswith("https://") or os.environ.get("GYMHUB_AUTH") != "app":
        return ""
    if os.environ.get("GYMHUB_STORE_PREFIX"):  # staging shares production's settings; it is never indexed
        return ""
    return url


def indexable(request: Request) -> bool:
    url = public_url()
    if not url:
        return False
    host = (request.headers.get("host") or "").split(":")[0].lower()
    return host == (urlsplit(url).hostname or "").lower()


def head_tags(path, title, description, *, index=True) -> str:
    """Keep the document and link preview titles in sync. Omit canonicals on excluded pages."""
    tags = [f'<title>{html.escape(title)}</title>']
    if not index:
        return "\n  ".join([*tags, '<meta name="robots" content="noindex">'])
    tags.append(f'<meta name="description" content="{html.escape(description)}">')
    url = public_url()
    if url:
        quoted = html.escape(url + path)
        tags += [
            f'<link rel="canonical" href="{quoted}">',
            '<meta property="og:type" content="website">',
            f'<meta property="og:title" content="{html.escape(title)}">',
            f'<meta property="og:description" content="{html.escape(description)}">',
            f'<meta property="og:url" content="{quoted}">',
        ]
    return "\n  ".join(tags)


@router.get("/robots.txt", response_class=PlainTextResponse)
def robots(request: Request):
    if not indexable(request):
        return PlainTextResponse("User-agent: *\nDisallow: /\n")
    return PlainTextResponse(
        "User-agent: *\n"
        "Disallow: /api/\n"
        "Disallow: /v1/\n"
        f"Sitemap: {public_url()}/sitemap.xml\n"
    )


@router.get("/sitemap.xml")
def sitemap(request: Request):
    if not indexable(request):
        return Response("Not found", status_code=404, media_type="text/plain")
    from gymhub.board.library import public_paths

    base = public_url()
    urls = "".join(f"  <url><loc>{html.escape(base + path)}</loc></url>\n" for path in (*SITEMAP_PATHS, *public_paths()))
    body = ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + urls + "</urlset>\n")
    return Response(body, media_type="application/xml")
