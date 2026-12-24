"""Serve bundled Study editions, respecting course preview settings."""

import gzip
import hashlib
from pathlib import Path

from fastapi import HTTPException, Request, Response
from fastapi.responses import RedirectResponse

from gymhub import guard
from gymhub.board import previews, seo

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


CPU_PATH = "/study/computer-architecture"
CPU_FILE = Path(__file__).with_name("cpu-study.html")
CPU = CPU_FILE.read_bytes() if CPU_FILE.is_file() else b""
CPU_GZIP = gzip.compress(CPU, mtime=0)
CPU_ETAG = 'W/"' + hashlib.sha256(CPU).hexdigest() + '"'


MEMORY_PATH = "/study/memory-systems"
MEMORY_FILE = Path(__file__).with_name("memory-study.html")
MEMORY = MEMORY_FILE.read_bytes() if MEMORY_FILE.is_file() else b""
MEMORY_GZIP = gzip.compress(MEMORY, mtime=0)
MEMORY_ETAG = 'W/"' + hashlib.sha256(MEMORY).hexdigest() + '"'


def available(fuse) -> bool:
    """Only a database limit permits continued reading. Respect traffic and transfer caps."""
    if not PAGE or not fuse.reason.startswith("Firestore"):
        return False
    totals = fuse.totals
    limits = guard.daily_limits()
    for key in ("requests", "egress"):
        limit = limits[key] * (1 + totals.get("extra", 0))
        if limit and totals.get(key, 0) + fuse.pending[key] + (max(len(PAGE), len(PAPERS), len(CPU), len(MEMORY)) if key == "egress" else 0) >= limit:
            return False
    return True


def reader(request: Request) -> Response:
    gym = request.url.path.removeprefix("/study/")
    restricted = request.url.path != PAPERS_PATH and previews.limited(gym)
    if restricted:
        from gymhub.board.auth import current_user

        try:
            current_user(request)
        except HTTPException as error:
            if error.status_code != 401:
                raise
            return RedirectResponse(f"/?signin=1#/gym/{gym}", headers={"Cache-Control": "private, no-store"})
    page, compressed, etag = {
        PATH: (PAGE, COMPRESSED, ETAG),
        MEMORY_PATH: (MEMORY, MEMORY_GZIP, MEMORY_ETAG),
        CPU_PATH: (CPU, CPU_GZIP, CPU_ETAG),
        PAPERS_PATH: (PAPERS, PAPERS_GZIP, PAPERS_ETAG),
    }[request.url.path]
    if not page:
        raise HTTPException(404)
    headers = {"Cache-Control": "public, max-age=3600", "Vary": "Accept-Encoding", "ETag": etag}
    if restricted:
        headers.update({"Cache-Control": "private, no-store", "X-Robots-Tag": "noindex"})
    elif seo.indexable(request):
        headers["Link"] = f'<{seo.public_url()}{request.url.path}>; rel="canonical"'
    if request.headers.get("if-none-match") == etag:
        return Response(status_code=304, headers=headers)
    body = page
    if "gzip" in (part.strip() for part in request.headers.get("accept-encoding", "").split(",")):
        headers["Content-Encoding"] = "gzip"
        body = compressed
    return Response(body, media_type="text/html", headers=headers)


def pause_page(message: str, show_reader: bool, show_guest: bool = False) -> str:
    # URL fragments never reach the server. Preserve the bookmarked chapter on a cold visit.
    link = """
    <p><a href="/study/papers">Read the December 15 papers →</a></p>
    <p><a href="/study/flash-attention">Study FlashAttention →</a></p>
    <p><a href="/study/computer-architecture">Study Computer Architecture →</a></p>
    <p><a href="/study/memory-systems">Study Memory Systems →</a></p>
    <p>Lessons and interactive diagrams are available. Progress sync and grading are paused.</p>
    <script>
    const match = location.hash.match(/^#\\/gym\\/flash-attention\\/study(?:\\/(\\w+))?$/);
    if (match) location.replace("/study/flash-attention#" + (match[1] || "attention_basics"));
    </script>""" if show_reader else ""
    title = "Account practice is paused" if show_guest else "Practice is paused"
    if show_guest:
        message = "You can keep practicing in this browser. Account progress and grading resume at 00:00 UTC."
        link = '<p><a href="/guest">Practice as a guest →</a></p>' + link
    return f"""<!doctype html><html lang=en><meta charset=utf-8><title>GymHub</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>body{{font:17px/1.6 system-ui;max-width:34em;margin:12vh auto;padding:20px;color:#203441}}
    a{{display:inline-block;background:#145e47;color:white;border-radius:10px;padding:10px 18px;text-decoration:none}}</style>
    <main><b>GymHub</b><h1>{title}</h1><p>{message}</p>{link}</main></html>"""
