"""Opt-in admin-only Arena previews; no admission, artifact or result writes.

Mounted only with environment tasks and GYMHUB_ARENA_PREVIEW=1. Uses the board's
existing admin session/IAP authentication (local-dev mode retains local admin semantics).
"""

from __future__ import annotations

import json
import os

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse

from gymhub.board.auth import User, require_admin
from gymhub.envtasks.benchmarks import admission as a, contracts as c, editions as e, ranking

router = APIRouter()
MAX_BODY_BYTES = 16 * 1024


class _ReadView:
    """Cache immutable task/edition records only for this request; live ledgers stay uncached."""

    def __init__(self, store):
        self.store, self.immutable = store, {}

    def get(self, collection, identity):
        if collection not in (e.TASKS, e.EDITIONS):
            return self.store.get(collection, identity)
        key = (collection, identity)
        if key not in self.immutable:
            self.immutable[key] = self.store.get(collection, identity)
        return self.immutable[key]


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate object key")
        result[key] = value
    return result


def _error(code, message):
    return HTTPException(code, message, headers={"Cache-Control": "no-store"})


@router.post("/api/admin/arena/editions/{edition_id}/standings-preview")
async def standings_preview(edition_id: str, request: Request, _admin: User = Depends(require_admin)):
    if os.environ.get("GYMHUB_ARENA_PREVIEW") != "1":
        raise _error(404, "Not found")
    try:
        e._id(edition_id)
    except c.ContractError:
        raise _error(400, "Invalid edition ID") from None
    data = bytearray()
    async for chunk in request.stream():
        if len(data) + len(chunk) > MAX_BODY_BYTES:
            raise _error(413, "Preview request is too large")
        data.extend(chunk)
    try:
        body = json.loads(data.decode("utf-8"), object_pairs_hook=_object)
        c._keys(body, "entrant_ids", "standings preview")
        roster = body["entrant_ids"]
        if type(roster) is not list or not 1 <= len(roster) <= ranking.MAX_ENTRANTS:
            raise ValueError("bounded roster required")
        for entrant in roster:
            a._opaque(entrant, "entrant ID")
        if len(set(roster)) != len(roster):
            raise ValueError("duplicate entrant")
    except (ValueError, UnicodeError, RecursionError):
        raise _error(400, "Expected a unique, bounded list of entrant IDs") from None
    from gymhub.board import app

    view = _ReadView(app.store)
    if view.get(e.EDITIONS, edition_id) is None:
        raise _error(404, "No such edition")
    try:
        report = ranking.standings(view, edition_id, roster)
    except c.ContractError:
        raise _error(409, "Edition data cannot produce a complete bounded preview") from None
    return JSONResponse({"preview": report}, headers={"Cache-Control": "no-store"})
