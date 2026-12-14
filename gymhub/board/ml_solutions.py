"""Opt-in solution exchange for public ML courses. Shares reference a specific graded job."""

import hashlib
import uuid
from collections import Counter
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field

from gymhub import gymaccess
from gymhub.board.auth import User, current_user, require_admin
from gymhub.store import now, problem_id

router = APIRouter(prefix="/api/ml100/solutions")
COURSES = {"pytorch-numpy", "ml-fundamentals", "ml-coding", "llm-fundamentals"}
COLLECTION = "ml_solutions"
REPORTS = "ml_solution_reports"
REASONS = {
    "personal": "Personal information or secrets",
    "harmful": "Unsafe code",
    "offensive": "Harassment or offensive content",
    "spam": "Spam or advertising",
    "copyright": "Copied without permission",
    "other": "Other concern",
}
MAX_CODE = 32_000


class Publication(BaseModel):
    job: str = Field(min_length=1, max_length=100)
    note: str = Field(min_length=1, max_length=600)


class Report(BaseModel):
    publication: str = Field(pattern=r"^[0-9a-f]{32}$")
    reason: str = Field(max_length=20)


class Decision(BaseModel):
    action: Literal["dismiss", "hide"]


def _key(uid, gym, slug):
    return hashlib.sha256(f"{uid}\0{gym}\0{slug}".encode()).hexdigest()


def _exercise(store, gym, slug):
    if gym in COURSES and gymaccess.public(store.get("gyms", gym)):
        problem = store.get("problems", problem_id(gym, slug))
        if (problem and problem.get("gym") == gym and problem.get("slug") == slug
                and (problem.get("kind") or "code") == "code" and not problem.get("warmup")
                and "python" in problem.get("langs", []) and problem.get("tests_hash")):
            return problem["tests_hash"]
    raise HTTPException(404, "Solutions are unavailable for this exercise")


def _submission(store, job_id, uid, gym, slug, tests):
    job = store.get("jobs", job_id) if job_id else None
    if (job and job.get("uid") == uid and job.get("gym") == gym and job.get("slug") == slug
            and job.get("tests_hash") == tests and job.get("lang") == "python"
            and job.get("action") == "test" and job.get("status") == "done" and job.get("ok") is True
            and isinstance(job.get("code"), str) and job["code"].strip()):
        return job["code"]
    return None


def _latest(store, uid, gym, slug, tests):
    solve = store.get("solves", f"{uid}__{gym}__{slug}__python") or {}
    job_id = solve.get("job")
    code = _submission(store, job_id, uid, gym, slug, tests)
    return {"job": job_id, "code": code} if code else None


@router.get("")
def shared_by_me(response: Response, user: User = Depends(current_user)):
    from gymhub.board.app import store

    response.headers["Cache-Control"] = "private, no-store"
    rows = store.where(COLLECTION, "uid", user.uid)
    return [{"gym": doc["gym"], "slug": doc["slug"], "note": doc["note"], "hidden": bool(doc.get("hidden"))}
            for _, doc in sorted(rows, key=lambda row: row[1]["published"], reverse=True)]


@router.get("/{gym}/{slug}")
def solutions(gym: str, slug: str, response: Response, user: User = Depends(current_user)):
    from gymhub.board.app import store

    response.headers["Cache-Control"] = "private, no-store"
    tests = _exercise(store, gym, slug)
    latest = _latest(store, user.uid, gym, slug, tests)
    mine = store.get(COLLECTION, _key(user.uid, gym, slug))
    result = {"passed": bool(latest), "shared": bool(mine), "mine": None, "others": [], "candidate": None}
    if not latest:
        return result
    result["reasons"] = REASONS
    if len(latest["code"]) <= MAX_CODE:
        result["candidate"] = latest
    if mine:
        code = _submission(store, mine["job"], user.uid, gym, slug, tests)
        if code:
            result["mine"] = {"note": mine["note"], "code": code, "latest": mine["job"] == latest["job"],
                              "hidden": bool(mine.get("hidden"))}
    # Bound the size of the response and never return job IDs, names or output to peers.
    feed = problem_id(gym, slug) + ":" + tests
    blocked = {r["publication"] for _, r in store.where_all(REPORTS, {"uid": user.uid, "gym": gym, "slug": slug})}
    for _, item in store.recent_where(COLLECTION, "feed", feed, "published", min(7 + len(blocked), 30)):
        if item["uid"] == user.uid or item.get("hidden") or not item.get("publication") or item["publication"] in blocked:
            continue
        code = _submission(store, item["job"], item["uid"], gym, slug, tests)
        if code and len(code) <= MAX_CODE:
            result["others"].append({"note": item["note"], "code": code, "publication": item["publication"]})
            if len(result["others"]) == 6:
                break
    return result


@router.post("/{gym}/{slug}")
def publish(gym: str, slug: str, body: Publication, user: User = Depends(current_user)):
    from gymhub.board.app import store

    tests = _exercise(store, gym, slug)
    latest = _latest(store, user.uid, gym, slug, tests)
    if not latest:
        raise HTTPException(403, "Pass the current Python tests before sharing.")
    if latest["job"] != body.job:
        raise HTTPException(409, "Your passing submission changed. Reload and preview it again.")
    if not body.note.strip():
        raise HTTPException(400, "Add an explanation before sharing.")
    if len(latest["code"]) > MAX_CODE:
        raise HTTPException(400, "Only solutions up to 32,000 characters can be shared.")
    entry = {
        "uid": user.uid, "gym": gym, "slug": slug, "feed": problem_id(gym, slug) + ":" + tests,
        "job": body.job, "note": body.note.strip(), "published": now(), "publication": uuid.uuid4().hex,
        "code_hash": hashlib.sha256(latest["code"].encode()).hexdigest(), "tests_hash": tests,
    }

    def replace(previous):
        # Retries and resubmitting identical code must not reset reports or boost its position.
        if previous and all(previous.get(k) == entry[k] for k in ("code_hash", "tests_hash", "note")):
            if previous.get("hidden"):
                raise HTTPException(409, "An admin hid this version. Revise the code or explanation before sharing.")
            return previous
        return entry

    store.transact(COLLECTION, _key(user.uid, gym, slug), replace)
    return {"shared": True}


@router.delete("/{gym}/{slug}")
def withdraw(gym: str, slug: str, user: User = Depends(current_user)):
    from gymhub.board.app import store

    # Withdrawal remains available when a course goes private or its tests change.
    store.delete(COLLECTION, _key(user.uid, gym, slug))
    return {"shared": False}


def _reported_version(store, publication, gym, slug):
    """Reports follow a single publication, never the author's next post or a private job."""
    matches = store.where(COLLECTION, "publication", publication)
    if len(matches) != 1:
        return None
    key, doc = matches[0]
    if doc["gym"] != gym or doc["slug"] != slug or doc.get("hidden"):
        return None
    try:
        tests = _exercise(store, gym, slug)
    except HTTPException as error:
        if error.status_code == 404:
            return None
        raise
    code = _submission(store, doc["job"], doc["uid"], gym, slug, tests)
    if not code or doc.get("feed") != problem_id(gym, slug) + ":" + tests:
        return None
    return key, doc, code


@router.post("/{gym}/{slug}/report")
def report_solution(gym: str, slug: str, body: Report, user: User = Depends(current_user)):
    from gymhub.board.app import store

    if body.reason not in REASONS:
        raise HTTPException(400, "Choose a reason for reporting this solution.")
    tests = _exercise(store, gym, slug)
    if not _latest(store, user.uid, gym, slug, tests):
        raise HTTPException(403, "Pass the current Python tests to view community solutions.")
    version = _reported_version(store, body.publication, gym, slug)
    if not version or version[1]["uid"] == user.uid:
        raise HTTPException(404, "This approach is no longer available. Refresh the page.")
    # Only the reporter owns this record. It contains no copy of anyone's solution.
    key = _key(user.uid, REPORTS, body.publication)
    entry = {"uid": user.uid, "gym": gym, "slug": slug, "publication": body.publication,
             "reason": body.reason, "created_at": now(), "status": "open"}
    store.transact(REPORTS, key, lambda existing: existing or entry)
    return {"reported": True}


@router.get("/reports")
def reported_solutions(response: Response, _admin: User = Depends(require_admin)):
    from gymhub.board.app import store

    response.headers["Cache-Control"] = "private, no-store"
    grouped = {}
    for _, report in store.where(REPORTS, "status", "open"):
        grouped.setdefault(report["publication"], []).append(report)
    rows = []
    for publication, reports in grouped.items():
        first = reports[0]
        reasons = Counter(REASONS[r["reason"]] for r in reports)
        rows.append({"publication": publication, "gym": first["gym"], "slug": first["slug"],
                     "reasons": reasons, "count": len(reports), "first_at": min(r["created_at"] for r in reports)})
    return sorted(rows, key=lambda row: (-row["count"], row["first_at"]))


def _open_reports(store, publication):
    reports = store.where_all(REPORTS, {"publication": publication, "status": "open"})
    if not reports:
        raise HTTPException(409, "These reports are already closed. Refresh the queue.")
    sample = reports[0][1]
    return reports, _reported_version(store, publication, sample["gym"], sample["slug"])


@router.get("/reports/{publication}/review")
def review_report(publication: str, response: Response, _admin: User = Depends(require_admin)):
    from gymhub.board.app import store

    response.headers["Cache-Control"] = "private, no-store"
    _, version = _open_reports(store, publication)
    if not version:
        return {"available": False}
    _, doc, code = version
    return {"available": True, "note": doc["note"], "code": code}


@router.post("/reports/{publication}/resolve")
def resolve_reports(publication: str, body: Decision, _admin: User = Depends(require_admin)):
    from gymhub.board.app import store

    reports, version = _open_reports(store, publication)
    if body.action == "hide":
        # Compare the publication again in the write transaction in case of a simultaneous edit.
        if not version or not store.claim(COLLECTION, version[0], {"publication": publication, "feed": version[1]["feed"]},
                                          {"hidden": True, "feed": None}):
            raise HTTPException(409, "That version is no longer shared. Refresh and dismiss its reports.")
    for key, _ in reports:
        store.claim(REPORTS, key, {"status": "open"}, {"status": body.action, "resolved_at": now()})
    return {"action": body.action}
