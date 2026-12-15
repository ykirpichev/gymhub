"""Private learner reports. Only the author and board admins can read them."""

import hashlib
import json
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from gymhub.board.auth import User, current_user, require_admin
from gymhub.store import now

router = APIRouter()
REPORTS = "learner_reports"
DAILY = 10


def _store():
    from gymhub.board import app

    return app.store


def version(gym, problem):
    """Fingerprint the delivered revision before any learner-specific substitutions."""
    fields = ("title", "statement", "hints", "editorial", "choices", "options", "starters", "tests_hash", "version")
    snapshot = [gym.get("version"), *(problem.get(field) for field in fields)]
    return hashlib.sha256(json.dumps(snapshot, sort_keys=True, default=str).encode()).hexdigest()[:24]


class Report(BaseModel, extra="forbid"):
    activity: str = Field(max_length=220, pattern=(
        r"^(gym/[a-zA-Z0-9_.-]+/[a-zA-Z0-9_.-]+|plan/[0-9]+/[0-9]+|"
        r"paper/[a-z0-9-]+/(quick|full)/[a-z0-9_-]+)$"
    ))
    version: str = Field(pattern=r"^[a-f0-9]{1,64}$")
    category: Literal["unclear", "solution", "grader", "too_easy", "too_hard"]
    note: str = Field(default="", max_length=2000)


def _receipt(key, doc):
    return {"id": key, **{k: v for k, v in doc.items() if k != "uid"}}


@router.post("/api/learner-reports")
def submit(body: Report, user: User = Depends(current_user)):
    store = _store()
    payload = body.model_dump()
    payload["note"] = body.note.strip()
    key = hashlib.sha256(json.dumps([user.uid, payload], sort_keys=True).encode()).hexdigest()
    previous = store.get(REPORTS, key)
    if previous:
        return _receipt(key, previous)
    created = now()

    def reserve(day):
        # One atomic counter per account. Retrying a lost write costs no extra slot.
        today = int(created // 86400)
        keys = day["keys"] if day and day["day"] == today else []
        if key not in keys:
            if len(keys) >= DAILY:
                raise HTTPException(429, "Daily report limit reached. Try again tomorrow.")
            keys = [*keys, key]
        return {"uid": user.uid, "day": today, "keys": keys}

    store.transact("learner_report_limits", user.uid, reserve)
    report = dict(payload, uid=user.uid, status="open", created_at=created)
    return _receipt(key, store.transact(REPORTS, key, lambda old: old or report))


@router.get("/api/learner-reports")
def mine(user: User = Depends(current_user)):
    rows = _store().where(REPORTS, "uid", user.uid)
    return [_receipt(k, d) for k, d in sorted(rows, key=lambda row: -row[1]["created_at"])]


@router.get("/api/admin/learner-reports")
def pending(_admin: User = Depends(require_admin)):
    return [_receipt(k, d) for k, d in _store().where(REPORTS, "status", "open")]


class Resolution(BaseModel, extra="forbid"):
    resolution: str = Field(min_length=1, max_length=1000)


@router.post("/api/admin/learner-reports/{key}")
def resolve(key: str, body: Resolution, _admin: User = Depends(require_admin)):
    message = body.resolution.strip()
    if not message:
        raise HTTPException(400, "Describe the resolution for the learner.")
    resolved = now()

    def finish(doc):
        if not doc:
            raise HTTPException(404, "Report not found")
        if doc["status"] != "open":
            raise HTTPException(409, "Already resolved. Refresh the queue.")
        return dict(doc, status="resolved", resolution=message, resolved_at=resolved)

    return _receipt(key, _store().transact(REPORTS, key, finish))
