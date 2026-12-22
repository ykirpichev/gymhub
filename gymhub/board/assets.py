"""Compressed representations of immutable application assets."""

import gzip
import hashlib
from functools import lru_cache

from fastapi import Request, Response
from fastapi.staticfiles import StaticFiles


@lru_cache(maxsize=128)
def pack_asset(source: bytes):
    data = gzip.compress(source, compresslevel=5, mtime=0)
    return data, '"' + hashlib.sha256(data).hexdigest() + '"'


class BoardAssets(StaticFiles):
    """Compress only the fingerprinted, public JS and CSS shared by all learners."""

    def __init__(self, directory, assets):
        super().__init__(directory=directory)
        self.assets = assets

    async def get_response(self, path, scope):
        request = Request(scope)
        key = request.url.path + "?" + request.url.query
        if key not in self.assets:
            return await super().get_response(path, scope)
        # Keep range handling with StaticFiles. Use distinct validators for each encoding.
        encodings = {e.strip().lower() for e in request.headers.get("accept-encoding", "").split(",")}
        if request.method in ("GET", "HEAD") and "gzip" in encodings and "range" not in request.headers:
            data, etag = self.assets[key]
            headers = {"Vary": "Accept-Encoding", "ETag": etag, "Content-Encoding": "gzip"}
            if request.headers.get("if-none-match") == etag:
                return Response(status_code=304, headers=headers)
            headers["Content-Length"] = str(len(data))
            media = "text/css" if path.endswith(".css") else "text/javascript"
            return Response(data if request.method == "GET" else b"", media_type=media, headers=headers)
        response = await super().get_response(path, scope)
        response.headers.add_vary_header("Accept-Encoding")
        return response
