"""Explicit, one-paper repair for an untouched machine draft. No public HTTP entry point."""
from __future__ import annotations

import json
import re
import sys

from gymhub.board import paper_release as release, papers
from gymhub.store import now, open_store


def eligible(doc, pid, doc_id):
    if (not doc or doc.get("status") != "draft" or doc.get("kind") != "paper" or doc.get("arxiv") != pid
            or doc.get("requested_by") or doc.get("edited") or "before_repair" in doc
            or not doc.get("created_at") or doc["created_at"] != doc.get("updated_at")):
        raise release.AlreadyHandled
    path = papers._path(doc)
    origin = path.get("drafted") or {}
    if (path.get("id") != doc_id or path.get("arxiv") != pid or path.get("published_at")
            or origin.get("automatic") is not True or origin.get("verified") is not False):
        raise release.AlreadyHandled
    report = doc["report"]
    reasons = report.get("review") or []
    if len(reasons) != 1:
        raise release.AlreadyHandled
    # Legacy automatic drafts predate structured reasons. Missing votes and safety failures
    # appear in the criteria list. Blind disagreements and malformed verdicts have other prefixes.
    reason = reasons[0]
    match = re.fullmatch(r"Check ([a-z, ]+)\. (.+)", reason, re.S)
    if match:
        criteria = match[1].split(", ")
        if not set(criteria) <= set(release.CRITERIA) - {"safe"}:
            raise release.AlreadyHandled
    elif re.fullmatch(r"Verify the quoted result on page \d+", reason) and release.evidence_defects(path):
        criteria = ["evidence"]
    else:
        raise release.AlreadyHandled
    if report.get("repair_criteria", criteria) != criteria:
        raise release.AlreadyHandled
    return path, release.repair_context(path, criteria, reason)


def repair(store, pid):
    if not re.fullmatch(r"\d{4}\.\d{4,5}", pid):
        raise ValueError("Expected arXiv ID")
    doc_id = "arxiv-" + pid.replace(".", "-")
    snapshot = store.get(papers.COLLECTION, doc_id)
    prior, advice = eligible(snapshot, pid, doc_id)
    paper = release.fetch_source(pid)
    if paper.arxiv != pid or paper.title != prior["full"]:
        raise ValueError("Source identity changed")
    papers._take_slot(store)
    path, report = release.assess(paper, None, held=(prior, advice))
    approved = report["review"] == []
    stamp = now()
    path.update(id=doc_id, submitted=paper.published,
                drafted={"model": report["model"], "at": stamp, "automatic": True, "verified": approved})
    if approved:
        path["published_at"] = stamp
    status = "published" if approved else "draft"

    def replace(doc):
        if doc != snapshot:
            raise release.AlreadyHandled
        # The previous version is private. Only the current path is served to guests.
        return {**doc, "before_repair": {"path": doc["path"], "report": doc["report"]},
                "status": status, "updated_at": stamp, "path": papers.encode_path(path), "report": report}

    store.transact(papers.COLLECTION, doc_id, replace)
    papers._forget()
    return {"paper": pid, "outcome": status, "cost": report["usd"], "claims": report["claims_kept"]}


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Expected one arXiv ID")
    try:
        result = repair(open_store(), sys.argv[1])
    except release.AlreadyHandled:
        result = {"outcome": "skipped"}
    except Exception as exc:
        print(json.dumps({"outcome": "failed", "error": type(exc).__name__, "status": getattr(exc, "status", None)}))
        raise SystemExit(1) from None
    print(json.dumps(result), flush=True)
