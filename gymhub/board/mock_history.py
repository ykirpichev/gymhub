"""Private, opt-in practice summaries. Never use these client reports for official scores."""

import hashlib
import secrets
import time
from typing import Annotated, Literal

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field

from gymhub.board import mocks

COLLECTION = "mock_history"
Stamp = Annotated[int, Field(gt=0, le=8_640_000_000_000_000)]
Outcome = Literal["pass", "miss", "blank", "pending"]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Attempt(Strict):
    paper: str = Field(pattern=r"^[a-z]$")
    version: int = Field(gt=0, le=2**31 - 1)
    started: Stamp
    at: Stamp
    results: dict[str, Outcome] = Field(max_length=128)


class Retry(Strict):
    at: Stamp
    ok: bool


class Account(Strict):
    # A stale tab must never transfer its previous user's results after a session switch.
    uid: str = Field(min_length=1, max_length=256)


class Sync(Account):
    # Only an explicit opt-in sends null. Deletion invalidates old automatic syncs.
    epoch: str | None = Field(pattern=r"^[0-9a-f]{32}$")
    history: list[Attempt] = Field(max_length=12)
    practice: dict[str, Retry] = Field(max_length=512)


def key(gym, user, body):
    if gym not in mocks.FORMS:
        raise HTTPException(404, "No mock available.")
    if body.uid != user.uid:
        raise HTTPException(403, "The signed-in account changed. Reload before syncing.")
    return hashlib.sha256(f"{gym}/{user.uid}".encode()).hexdigest()


def _summary(attempt, spec, old):
    row = attempt.model_dump()
    results = row["results"]
    if old:
        # Only pending code can change once a paper is graded. A browser with
        # an older draft must never undo grading from another device.
        row["at"] = old["at"]
        for slug, mark in old["results"].items():
            if mark != "pending" or results[slug] not in ("pass", "miss"):
                results[slug] = mark
    points = {"pass": spec.correct, "blank": spec.blank, "miss": 0}
    row["points"] = sum(points[results[s]] for s in spec.questions)
    row["passed"] = sum(results[s] == "pass" for s in spec.coding)
    return row


def sync(store, gym, user, body):
    doc_id = key(gym, user, body)
    papers = mocks.papers(gym)
    allowed = {s for spec in papers.values() for s in spec.questions + spec.coding}
    latest = int(time.time() * 1000) + 300_000
    for a in body.history:
        spec = papers.get(a.paper)
        if not spec or spec.version != a.version:
            raise HTTPException(400, "This paper has changed. Reload the course.")
        if (not a.started <= a.at <= latest or set(a.results) != set(spec.questions + spec.coding)
                or any(a.results[s] == "pending" for s in spec.questions)):
            raise HTTPException(400, "Invalid practice results or device time.")
    if any(s not in allowed or retry.at > latest for s, retry in body.practice.items()):
        raise HTTPException(400, "Invalid retry or device time.")
    new_epoch = secrets.token_hex(16)

    def update(doc):
        doc = doc or {}
        if body.epoch is not None and body.epoch != doc.get("epoch"):
            raise HTTPException(409, "Sync ended on another device.")
        records = {(x["paper"], x["started"]): x for x in doc.get("history", [])
                   if x["paper"] in papers and x["version"] == papers[x["paper"]].version}
        for attempt in body.history:
            identity = (attempt.paper, attempt.started)
            records[identity] = _summary(attempt, papers[attempt.paper], records.get(identity))
        history = sorted(records.values(), key=lambda x: (x["at"], x["started"], x["paper"]), reverse=True)[:12]
        practice = dict(doc.get("practice", {}))
        for slug, retry in body.practice.items():
            if retry.at > practice.get(slug, {}).get("at", 0):
                practice[slug] = retry.model_dump()
        relevant = {s for a in history for s in a["results"] if practice.get(s, {}).get("at", 0) > a["at"]}
        return {"uid": user.uid, "gym": gym, "epoch": doc.get("epoch", new_epoch),
                "history": history, "practice": {s: practice[s] for s in relevant}}

    merged = store.transact(COLLECTION, doc_id, update)
    return {k: merged[k] for k in ("epoch", "history", "practice")}


def remove(store, gym, user, body):
    store.delete(COLLECTION, key(gym, user, body))
    return {"ok": True}
