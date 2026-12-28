"""Paper paths an admin imports from arXiv links (gymhub/paperpaths.py drafts and checks them).

    paper_paths/{id}   kind "paper", arxiv, status (draft | fresh | published | hidden), path (what papers.js renders),
                       report (what the checks dropped, model, cost), requested_by (uid of a member's on-demand read),
                       created_at, updated_at
    paper_paths_meta/daily   day, count: drafts made today (DAILY_DRAFTS caps model spend)
    paper_paths_meta/m_{uid}  day, count: one member's on-demand drafts today (MEMBER_DAILY)

On the fly: any signed-in member can paste an arXiv link on Papers ("Read any paper"). If the board has a path for
that paper they open it; otherwise the board drafts one there and then (same checks) with status "fresh": readable
by signed-in members who have the link, marked "not reviewed yet", not listed until an admin publishes it.

An admin pastes links (one paper, a list, or a whole Hugging Face digest) on the Papers page. The page drafts
them one by one (one request per paper: fetch the PDF, one model call, the checks), then the admin reads each
draft and publishes it, edits its JSON or hides it. Published paths are public: members and guests read them
from /api/guest/papers, which each board instance caches for CACHE_SECONDS, so readers cost no Firestore reads
per request. FlashAttention's hand-written path stays in papers.js.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
import time
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field

from gymhub import llm, paperpaths
from gymhub.board.auth import User, current_user, require_admin
from gymhub.store import now

router = APIRouter()

COLLECTION = "paper_paths"
META = "paper_paths_meta"
CHAPTERS = "paper_chapters"
BUNDLED_CHAPTERS = frozenset(
    p.name.split("-")[-1].split("v")[0]
    for p in Path(__file__).with_name("static").glob("paper-summary-*.json")
)
DAILY_DRAFTS = int(os.environ.get("GYMHUB_PAPER_DRAFTS_PER_DAY", "40"))
MEMBER_DAILY = int(os.environ.get("GYMHUB_PAPER_MEMBER_DRAFTS_PER_DAY", "3"))
CACHE_SECONDS = 300
MODELS = ("claude", "openai", "deepseek")  # first configured one drafts; GYMHUB_PAPER_MODEL picks another
RESERVED = {"flash-attention"}  # hand-written paths in papers.js

_cache: dict = {}
_practice_cache: dict = {}
PRACTICE = {row["key"]: row for row in json.loads(Path(__file__).with_name("practice.json").read_text())}
BUNDLED = Path(__file__).with_name("paper_paths")  # reviewed paths shipped with the board: <id>.json, published


def bundled() -> dict[str, dict]:
    """Paths reviewed in a pull request and shipped in the image (gymhub/board/paper_paths/*.json). They are
    published on every board without a store write; an imported path with the same id or arXiv id wins."""
    found = {}
    for file in sorted(BUNDLED.glob("*.json")):
        try:
            path = json.loads(file.read_text())
        except (OSError, ValueError):
            continue
        if isinstance(path, dict) and path.get("id") and path.get("steps"):
            found[path["id"]] = path
    return found


def _board():
    from gymhub.board import app

    return app


def _store():
    return _board().store


def model(*, is_admin: bool = True):
    wanted = os.environ.get("GYMHUB_PAPER_MODEL")
    if not is_admin:
        models = llm.member_models()
        return next((p for p in models if p.id == wanted), models[0] if models else None)
    for pid in ((wanted,) if wanted else MODELS):
        provider = llm.get(pid)
        if provider and provider.configured():
            return provider
    return None


def encode_path(path):
    # Firestore cannot store the nested arrays in choices, claims and page links.
    return json.dumps(path, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def _path(doc):
    value = doc.get("path")
    return json.loads(value) if isinstance(value, str) else value


def _published(store) -> dict[str, dict]:
    key = id(store)
    hit = _cache.get(key)
    if hit and time.monotonic() - hit[0] < CACHE_SECONDS:
        return hit[1]
    stored = {doc_id: _path(doc) for doc_id, doc in store.where(COLLECTION, "status", "published") if isinstance(doc.get("path"), (dict, str))}
    seen = {p.get("arxiv") for p in stored.values()}
    found = {k: v for k, v in bundled().items() if k not in stored and v.get("arxiv") not in seen}
    found.update(stored)
    _cache.clear()
    _cache[key] = (time.monotonic(), found)
    return found


def _forget():
    _cache.clear()
    _practice_cache.clear()


def card(path: dict) -> dict:
    steps = path.get("steps") or []
    return {"id": path["id"], "title": path.get("title"), "full": path.get("full"), "arxiv": path.get("arxiv"),
            "submitted": path.get("submitted"), "prediction": any(s.get("prediction") for s in steps),
            "tags": [t for t in path["tags"] if isinstance(t, str)] if isinstance(path.get("tags"), list) else [],
            "topic": path.get("topic"), "blurb": path.get("blurb"), "steps": len(steps),
            "minutes": sum(s.get("minutes", 0) for s in steps)}


# ---- readers -----------------------------------------------------------------------------------------------

def _published_at(path: dict) -> float:
    """Sort key: store-published paths carry a timestamp, bundled ones none (they sort last)."""
    try:
        return float(path.get("published_at") or 0)
    except (TypeError, ValueError):
        return 0.0


@router.get("/api/guest/papers")
def published_papers():
    papers = sorted(_published(_store()).values(),
                    key=lambda path: (str(path.get("submitted") or ""), _published_at(path)), reverse=True)
    return {"papers": [card(p) for p in papers]}


@router.get("/api/guest/paper-practice")
def published_practice():
    """Extend the static deck with public challenges added between board deployments."""
    deck = []
    for path in _published(_store()).values():
        if not isinstance(path.get("drafted"), dict) or not path["drafted"].get("automatic"):
            continue
        if not re.fullmatch(r"\d{4}\.\d{4,5}", path.get("arxiv", "")):
            continue
        pred = next((s for s in path["steps"] if s.get("prediction") and s.get("read")), None)
        recall = next((s for s in path["steps"] if s.get("recall")), None)
        if not pred or not recall:
            continue
        pages = [n for _, n in pred["read"] if type(n) is int and n > 0]
        if pages:
            deck.append({**card(path), "prediction": {**pred["prediction"], "pages": pages},
                         "transfer": recall["check"]})
    store = _store()
    hit = _practice_cache.get(id(store))
    if not hit or time.monotonic() - hit[0] >= CACHE_SECONDS:
        hit = time.monotonic(), store.get(META, "practice") or {}
        _practice_cache.clear()
        _practice_cache[id(store)] = hit
    return {"papers": deck, "exercises": [PRACTICE[k] for k in hit[1].get("keys", []) if k in PRACTICE]}


def with_chapters(store, path):
    """Attach only the publisher's copy after checking access to this path."""
    result = dict(path)
    result.pop("chapterData", None)
    pid = result.get("arxiv")
    if isinstance(pid, str) and pid not in BUNDLED_CHAPTERS and re.fullmatch(r"\d{4}\.\d{4,5}", pid):
        doc = store.get(CHAPTERS, pid)
        if doc and doc.get("data"):
            data = json.loads(doc["data"])
            if re.fullmatch(re.escape(pid) + r"v[1-9]\d*", data["version"]):
                result["chapterData"] = data
    return result


@router.get("/api/guest/papers/{paper_id}")
def published_paper(paper_id: str):
    path = _published(_store()).get(paper_id)
    if not path:
        raise HTTPException(404, "No such paper")
    return with_chapters(_store(), path)


# ---- admins ------------------------------------------------------------------------------------------------

class Links(BaseModel):
    text: str = Field(max_length=20000)


class Draft(BaseModel):
    arxiv: str = Field(max_length=300)  # an id or a link
    replace: bool = False


class Decision(BaseModel):
    action: str = Field(pattern="^(publish|hide|draft)$")


class Edit(BaseModel):
    path: dict


def _by_arxiv(store, arxiv: str) -> tuple[str, dict] | None:
    found = store.where(COLLECTION, "arxiv", arxiv)
    return found[0] if found else None


def _available(store, arxiv: str) -> tuple[str, dict] | None:
    # Stored moderation decisions take priority. Avoid creating a second path or charging a draft slot.
    existing = _by_arxiv(store, arxiv)
    if existing:
        return existing
    if arxiv == "2205.14135":
        return "flash-attention", {"status": "published"}
    for doc_id, path in _published(store).items():
        if path.get("arxiv") == arxiv:
            return doc_id, {"status": "published", "path": path}
    return None


def _row(doc_id: str, doc: dict) -> dict:
    report = doc.get("report") or {}
    return {**card(_path(doc)), "id": doc_id, "status": doc.get("status"), "updated_at": doc.get("updated_at"),
            "report": {k: report.get(k) for k in ("claims_kept", "claims_dropped", "links_dropped", "steps_dropped",
                                                  "model", "usd", "pages", "review")}}


@router.get("/api/admin/papers")
def admin_papers(_admin: User = Depends(require_admin)):
    store = _store()
    rows = [_row(doc_id, doc) for doc_id, doc in store.where(COLLECTION, "kind", "paper") if isinstance(doc.get("path"), (dict, str))]
    rows.sort(key=lambda r: (bool(r["status"] == "draft" and r["report"].get("review")), r.get("updated_at") or 0), reverse=True)
    provider = model()
    return {"papers": rows, "model": provider.public() if provider else None, "daily_limit": DAILY_DRAFTS,
            "drafted_today": _today_count(store)}


@router.post("/api/admin/papers/links")
def admin_links(body: Links, _admin: User = Depends(require_admin)):
    """The arXiv ids in pasted text, and which of them already have a path."""
    store = _store()
    ids = paperpaths.parse_ids(body.text)[:40]
    return {"papers": [{"arxiv": a, "id": (_available(store, a) or (None,))[0]} for a in ids]}


def _today() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def _today_count(store) -> int:
    doc = store.get(META, "daily") or {}
    return doc.get("count", 0) if doc.get("day") == _today() else 0


def _take_slot(store):
    def apply(doc):
        doc = doc or {}
        count = doc.get("count", 0) if doc.get("day") == _today() else 0
        if count >= DAILY_DRAFTS:
            raise HTTPException(429, f"{DAILY_DRAFTS} paper drafts a day is the limit (GYMHUB_PAPER_DRAFTS_PER_DAY). Try again tomorrow.")
        return {"day": _today(), "count": count + 1}

    store.transact(META, "daily", apply)


def _take_member_slot(store, uid: str):
    def apply(doc):
        doc = doc or {}
        count = doc.get("count", 0) if doc.get("day") == _today() else 0
        if count >= MEMBER_DAILY:
            raise HTTPException(429, f"You can open {MEMBER_DAILY} new papers a day. Papers already on the board stay free to read.")
        return {"day": _today(), "count": count + 1}

    store.transact(META, f"m_{uid}", apply)


def _free_id(store, wanted: str, arxiv: str) -> str:
    doc_id = wanted if re.fullmatch(r"[a-z0-9][a-z0-9-]{0,60}", wanted or "") else "arxiv-" + arxiv.replace(".", "-")
    other = store.get(COLLECTION, doc_id)
    shipped = bundled().get(doc_id)
    if doc_id in RESERVED or any(p and p.get("arxiv") != arxiv for p in (other, shipped)):
        doc_id = f"{doc_id}-{arxiv.replace('.', '-')}"
    return doc_id


def make_draft(store, arxiv: str, replace: bool = False, *, status: str = "draft", uid: str | None = None) -> tuple[str, dict]:
    existing = _by_arxiv(store, arxiv) if replace else _available(store, arxiv)
    if existing and existing[0] == "flash-attention":
        raise HTTPException(409, "FlashAttention already has a hand-written path.")
    if existing and not replace:
        return existing
    provider = model(is_admin=uid is None)
    if provider is None:
        raise HTTPException(503, "No model is configured to draft paper paths (set ANTHROPIC_API_KEY or OPENAI_API_KEY).")
    if uid:
        _take_member_slot(store, uid)
    _take_slot(store)
    try:
        paper = paperpaths.fetch(arxiv)
    except LookupError as error:
        raise HTTPException(404, str(error)) from error
    except Exception as error:  # noqa: BLE001 - arXiv down, PDF too big, no text
        raise HTTPException(502, f"Could not read arXiv {arxiv}: {error}") from error
    try:
        path, report = paperpaths.draft(paper, provider)
    except llm.ProviderError as error:
        raise HTTPException(502, f"The model failed: {error}") from error
    except ValueError as error:
        raise HTTPException(422, f"The draft did not pass the checks: {error}") from error
    return store_path(store, arxiv, path, report, status, uid)


@router.post("/api/admin/papers/draft")
async def admin_draft(body: Draft, _admin: User = Depends(require_admin)):
    ids = paperpaths.parse_ids(body.arxiv)
    if len(ids) != 1:
        raise HTTPException(400, "Give one arXiv id, such as 2205.14135")
    doc_id, doc = await run_in_threadpool(make_draft, _store(), ids[0], body.replace)
    return _row(doc_id, doc)


class Submitted(BaseModel):
    arxiv: str = Field(max_length=300)
    draft: dict  # the spec's shape (python -m gymhub.paperpaths spec), written by an agent or a person


def store_path(store, arxiv: str, path: dict, report: dict, status: str = "draft", uid: str | None = None) -> tuple[str, dict]:
    existing = _by_arxiv(store, arxiv)
    doc_id = existing[0] if existing else _free_id(store, path["id"], arxiv)
    path["id"] = doc_id
    path["drafted"] = {"model": report.get("model") or "submitted", "at": now()}
    doc = {"kind": "paper", "arxiv": arxiv, "status": existing[1].get("status", status) if existing else status, "path": path,
           "report": report, "updated_at": now(), **({"requested_by": uid} if uid else {}),
           "created_at": (existing[1].get("created_at") if existing else None) or now()}
    store.set(COLLECTION, doc_id, {**doc, "path": encode_path(path)})
    _forget()
    return doc_id, doc


@router.post("/api/admin/papers/submit")
async def admin_submit(body: Submitted, _admin: User = Depends(require_admin)):
    """A draft an agent wrote itself (no model call here): the board fetches the PDF and runs the same checks."""
    ids = paperpaths.parse_ids(body.arxiv)
    if len(ids) != 1:
        raise HTTPException(400, "Give one arXiv id")

    def run():
        try:
            paper = paperpaths.fetch(ids[0])
        except LookupError as error:
            raise HTTPException(404, str(error)) from error
        except Exception as error:  # noqa: BLE001
            raise HTTPException(502, f"Could not read arXiv {ids[0]}: {error}") from error
        try:
            path, report = paperpaths.verify(paper, body.draft)
        except ValueError as error:
            raise HTTPException(422, f"The draft did not pass the checks: {error}") from error
        return store_path(_store(), ids[0], path, report)

    doc_id, doc = await run_in_threadpool(run)
    return _row(doc_id, doc)


@router.get("/api/admin/papers/{paper_id}")
def admin_paper(paper_id: str, _admin: User = Depends(require_admin)):
    doc = _store().get(COLLECTION, paper_id)
    if not doc:
        raise HTTPException(404, "No such paper")
    return {**_path(doc), "status": doc.get("status"), "report": doc.get("report")}


@router.post("/api/admin/papers/{paper_id}")
def admin_decide(paper_id: str, body: Decision, _admin: User = Depends(require_admin)):
    store = _store()
    doc = store.get(COLLECTION, paper_id)
    if not doc:
        raise HTTPException(404, "No such paper")
    status = {"publish": "published", "hide": "hidden", "draft": "draft"}[body.action]
    path = dict(_path(doc))
    if status == "published" and not path.get("published_at"):
        path["published_at"] = now()
    store.set(COLLECTION, paper_id, {"status": status, "path": encode_path(path), "updated_at": now()}, merge=True)
    _forget()
    return {"id": paper_id, "status": status}


def _shape_ok(path: dict) -> str | None:
    steps = path.get("steps")
    if not isinstance(steps, list) or len(steps) < 2:
        return "a path needs steps"
    for step in steps:
        if not isinstance(step, dict) or not step.get("id") or not isinstance(step.get("check"), dict):
            return "every step needs an id and a check"
        if any(not (isinstance(c, list) and len(c) >= 2 and isinstance(c[1], int)) for c in step.get("claims") or []):
            return "claims are [text, page, quote]"
        if any(not (isinstance(r, list) and len(r) == 2 and isinstance(r[1], int)) for r in step.get("read") or []):
            return "reading links are [label, page]"
    return None


@router.put("/api/admin/papers/{paper_id}")
def admin_edit(paper_id: str, body: Edit, _admin: User = Depends(require_admin)):
    """An admin's correction of a draft or published path (the JSON papers.js renders). The PDF checks are not
    re-run: an admin who edits a quote is vouching for it."""
    store = _store()
    doc = store.get(COLLECTION, paper_id)
    if not doc:
        raise HTTPException(404, "No such paper")
    problem = _shape_ok(body.path)
    if problem:
        raise HTTPException(400, problem)
    path = {**body.path, "id": paper_id, "arxiv": doc["arxiv"], "pdf": f"https://arxiv.org/pdf/{doc['arxiv']}"}
    if isinstance(path.get("drafted"), dict):
        path["drafted"]["verified"] = False
    store.set(COLLECTION, paper_id, {"path": encode_path(path), "updated_at": now(), "edited": True}, merge=True)
    _forget()
    return {"id": paper_id}


# ---- members: read any paper on the fly ------------------------------------------------------------------------

@router.post("/api/papers/read")
async def read_any(body: Draft, user: User = Depends(current_user)):
    """A member's "Read any paper": the board's path for this arXiv paper, drafted now if there is none yet."""
    ids = paperpaths.parse_ids(body.arxiv)
    if len(ids) != 1:
        raise HTTPException(400, "Paste one arXiv or Hugging Face paper link, such as https://arxiv.org/abs/2205.14135")
    store = _store()
    existing = await run_in_threadpool(_available, store, ids[0])
    if existing:
        doc_id, doc = existing
        if doc.get("status") == "hidden" or (doc.get("status") == "draft" and not user.is_admin):
            raise HTTPException(409, "This paper's path is waiting for an admin's review. Try again later.")
        return {"id": doc_id, "status": doc.get("status"), "new": False}
    doc_id, doc = await run_in_threadpool(lambda: make_draft(store, ids[0], status="fresh", uid=None if user.is_admin else user.uid))
    return {"id": doc_id, "status": doc["status"], "new": True}


@router.get("/api/papers/{paper_id}")
def member_paper(paper_id: str, user: User = Depends(current_user)):
    """A path for a signed-in reader: published ones, fresh on-demand ones (by link), and drafts for admins."""
    doc = _store().get(COLLECTION, paper_id)
    allowed = {"published", "fresh"} | ({"draft", "hidden"} if user.is_admin else set())
    if not doc or doc.get("status") not in allowed:
        raise HTTPException(404, "No such paper")
    return {**with_chapters(_store(), _path(doc)), "status": doc.get("status")}
