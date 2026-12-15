"""Serve the bundled public Study edition without a session or database lookup."""

import gzip
import hashlib
from pathlib import Path

from fastapi import HTTPException, Request, Response

from gymhub import guard

PATH = "/study/flash-attention"
FILE = Path(__file__).with_name("flash-study.html")
PAGE = FILE.read_bytes() if FILE.is_file() else b""
COMPRESSED = gzip.compress(PAGE, mtime=0)
ETAG = 'W/"' + hashlib.sha256(PAGE).hexdigest() + '"'


PAPERS_PATH = "/study/papers"
PAPERS_FILE = Path(__file__).with_name("papers-study.html")
PAPERS = PAPERS_FILE.read_bytes() if PAPERS_FILE.is_file() else b""
PAPERS_GZIP = gzip.compress(PAPERS, mtime=0)
PAPERS_ETAG = 'W/"' + hashlib.sha256(PAPERS).hexdigest() + '"'


def available(fuse) -> bool:
    """Only a database limit permits continued reading. Respect traffic and transfer caps."""
    if not PAGE or not fuse.reason.startswith("Firestore"):
        return False
    totals = fuse.totals
    limits = guard.daily_limits()
    for key in ("requests", "egress"):
        limit = limits[key] * (1 + totals.get("extra", 0))
        if limit and totals.get(key, 0) + fuse.pending[key] + (max(len(PAGE), len(PAPERS)) if key == "egress" else 0) >= limit:
            return False
    return True


def reader(request: Request) -> Response:
    page, compressed, etag = ((PAPERS, PAPERS_GZIP, PAPERS_ETAG) if request.url.path == PAPERS_PATH
                              else (PAGE, COMPRESSED, ETAG))
    if not page:
        raise HTTPException(404)
    headers = {"Cache-Control": "public, max-age=3600", "Vary": "Accept-Encoding", "ETag": etag}
    if request.headers.get("if-none-match") == etag:
        return Response(status_code=304, headers=headers)
    body = page
    if "gzip" in (part.strip() for part in request.headers.get("accept-encoding", "").split(",")):
        headers["Content-Encoding"] = "gzip"
        body = compressed
    return Response(body, media_type="text/html", headers=headers)


def pause_page(message: str, show_reader: bool) -> str:
    # URL fragments never reach the server. Preserve the bookmarked chapter on a cold visit.
    link = """
    <p><a href="/study/papers">Read the December 15 papers →</a></p>
    <p><a href="/study/flash-attention">Study FlashAttention →</a></p>
    <p>All 11 chapters and interactive diagrams are available. Progress sync and grading are paused.</p>
    <script>
    const match = location.hash.match(/^#\\/gym\\/flash-attention\\/study(?:\\/(\\w+))?$/);
    if (match) location.replace("/study/flash-attention#" + (match[1] || "attention_basics"));
    </script>""" if show_reader else ""
    return f"""<!doctype html><html lang=en><meta charset=utf-8><title>GymHub</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>body{{font:17px/1.6 system-ui;max-width:34em;margin:12vh auto;padding:20px;color:#203441}}
    a{{display:inline-block;background:#145e47;color:white;border-radius:10px;padding:10px 18px;text-decoration:none}}</style>
    <main><b>GymHub</b><h1>Practice is paused</h1><p>{message}</p>{link}</main></html>"""
