"""Private learner reports. Only the author and board admins can read them."""

import hashlib
import json
from statistics import median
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


@router.get("/api/admin/learner-reports/outcomes")
def outcomes(_admin: User = Depends(require_admin)):
    """Use one bounded cohort, even if a previously resolved report is now open again."""
    recent = _store().recent(REPORTS, "created_at", 100)
    resolved = [doc for _, doc in recent if "resolved_at" in doc]
    elapsed = [doc["first_verified_at"] - doc["created_at"] for doc in resolved if "first_verified_at" in doc]
    reopened = sum(bool(doc.get("reopen_count")) for doc in resolved)
    return {
        "reports": len(recent), "ever_resolved": len(resolved), "reopened": reopened,
        "reopen_rate": reopened / len(resolved) if resolved else None,
        "currently_verified": sum(doc["status"] == "verified" for doc in resolved),
        "ever_verified": len(elapsed), "median_seconds_to_first_verification": median(elapsed) if elapsed else None,
    }


class Resolution(BaseModel, extra="forbid"):
    resolution: str = Field(min_length=1, max_length=1000)
    # Existing receipts and first responses from older clients have revision zero.
    receipt_revision: int = Field(default=0, ge=0, strict=True)


@router.post("/api/admin/learner-reports/{key}")
def resolve(key: str, body: Resolution, _admin: User = Depends(require_admin)):
    message = body.resolution.strip()
    if not message:
        raise HTTPException(400, "Describe the resolution for the learner.")
    resolved = now()

    def finish(doc):
        if not doc:
            raise HTTPException(404, "Report not found")
        if doc["status"] != "open" or doc.get("receipt_revision", 0) != body.receipt_revision:
            raise HTTPException(409, "Report changed. Refresh the queue.")
        return dict(doc, status="resolved", resolution=message, resolved_at=resolved,
                    receipt_revision=body.receipt_revision + 1)

    return _receipt(key, _store().transact(REPORTS, key, finish))


class Verification(BaseModel, extra="forbid"):
    action: Literal["verify"]
    receipt_revision: int = Field(ge=0, strict=True)
    checked_version: str = Field(pattern=r"^[a-f0-9]{1,64}$")


class Reopen(BaseModel, extra="forbid"):
    action: Literal["reopen"]
    receipt_revision: int = Field(ge=0, strict=True)
    note: str = Field(default="", max_length=1000)


@router.post("/api/learner-reports/{key}")
def review(key: str, body: Verification | Reopen, user: User = Depends(current_user)):
    """A learner's confirmation is distinct from the maintainer's resolution and from grading."""
    reviewed = now()

    def update(doc):
        if not doc or doc["uid"] != user.uid:
            raise HTTPException(404, "Report not found")
        if doc.get("receipt_revision", 0) != body.receipt_revision:
            raise HTTPException(409, "Report changed. Reload My reports.")
        result = dict(doc, receipt_revision=body.receipt_revision + 1)
        if isinstance(body, Verification):
            if doc["status"] != "resolved":
                raise HTTPException(409, "Only a resolved report can be verified.")
            return dict(result, status="verified", checked_version=body.checked_version,
                        verified_at=reviewed, first_verified_at=doc.get("first_verified_at", reviewed))
        if doc["status"] not in ("resolved", "verified"):
            raise HTTPException(409, "This report is already open.")
        result.pop("verified_at", None)
        result.pop("checked_version", None)
        return dict(result, status="open", reopened_at=reviewed, reopen_note=body.note.strip(),
                    reopen_count=doc.get("reopen_count", 0) + 1)

    return _receipt(key, _store().transact(REPORTS, key, update))
