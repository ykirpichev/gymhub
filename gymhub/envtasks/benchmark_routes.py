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


async def _body(request):
    data = bytearray()
    async for chunk in request.stream():
        if len(data) + len(chunk) > MAX_BODY_BYTES:
            raise _error(413, "Preview request is too large")
        data.extend(chunk)
    try:
        return json.loads(data.decode("utf-8"), object_pairs_hook=_object)
    except (ValueError, UnicodeError, RecursionError):
        raise _error(400, "Invalid preview request") from None


@router.post("/api/admin/arena/editions-preview")
async def editions_preview(request: Request, _admin: User = Depends(require_admin)):
    if os.environ.get("GYMHUB_ARENA_PREVIEW") != "1":
        raise _error(404, "Not found")
    body = await _body(request)
    try:
        c._keys(body, "after", "edition page")
        after = body["after"]
        if after is not None:
            c._keys(after, "scope id", "edition cursor")
            e._id(after["id"])
            c._match(a.HEX, after["scope"], "cursor scope")
    except c.ContractError:
        raise _error(400, "Invalid edition page cursor") from None
    from gymhub.board import app

    try:
        page = app.store.id_page(e.EDITIONS, limit=20, after=after)
    except ValueError:
        raise _error(400, "Invalid edition page cursor") from None
    try:
        editions, unreadable = [], 0
        for identity, doc in page["items"]:
            try:
                e._id(identity)
                e._record(doc, identity)
                policy = c.edition_policy(doc["policy"])
            except c.ContractError:
                unreadable += 1
                continue
            editions.append({"id": identity, "state": doc["state"], "policy_digest": doc["policy_digest"],
                             "policy": policy})
        output = {"editions": editions, "next": page["next"], "consistency": "per-page",
                  "execution_enabled": False, "unreadable": unreadable}
        c.canonical_json(output)
    except (c.ContractError, ValueError):
        raise _error(409, "Edition page cannot be displayed; no partial page was returned") from None
    return JSONResponse(output, headers={"Cache-Control": "no-store"})


@router.post("/api/admin/arena/editions/{edition_id}/standings-preview")
async def standings_preview(edition_id: str, request: Request, _admin: User = Depends(require_admin)):
    if os.environ.get("GYMHUB_ARENA_PREVIEW") != "1":
        raise _error(404, "Not found")
    try:
        e._id(edition_id)
    except c.ContractError:
        raise _error(400, "Invalid edition ID") from None
    body = await _body(request)
    try:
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
