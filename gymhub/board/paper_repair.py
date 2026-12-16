"""Explicit, one-paper repair for an untouched machine draft. No public HTTP entry point."""
from __future__ import annotations

import json
import os
import re
import sys

from gymhub.board import paper_release as release, papers
from gymhub.store import now, open_store


def eligible(doc, pid, doc_id, *, focused=False):
    if (not doc or doc.get("status") != "draft" or doc.get("kind") != "paper" or doc.get("arxiv") != pid
            or doc.get("requested_by") or doc.get("edited") or "before_focus" in doc
            or not doc.get("created_at") or not doc.get("updated_at")
            or ("before_repair" in doc) != focused
            or (not focused and doc["created_at"] != doc["updated_at"])):
        raise release.AlreadyHandled
    path = papers._path(doc)
    origin = path.get("drafted") or {}
    if (path.get("id") != doc_id or path.get("arxiv") != pid or path.get("published_at")
            or origin.get("automatic") is not True or origin.get("verified") is not False):
        raise release.AlreadyHandled
    report = doc["report"]
    reasons = report.get("review") or []
    if focused:
        if origin.get("at") != doc["updated_at"]:
            raise release.AlreadyHandled
        # Only a lost reading target, never a lost claim, answer disagreement or missing vote.
        dropped = report.get("links_dropped") or []
        if (len(dropped) == 1 and report.get("claims_kept") == 4
                and report.get("claims_dropped") == [] and report.get("steps_dropped") == []
                and reasons == ["Source verification dropped evidence or an exercise",
                                dropped[0]["step"] + " needs page evidence and an explanation"]):
            return path, release.repair_context(path, ["transfer"], "Restore the reading and strengthen the application task.")
        if len(reasons) == 1 and reasons[0].startswith("Reviewer raised a concern. "):
            return path, release.repair_context(path, ["clarify"], reasons[0])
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
    if focused and (not set(criteria) <= {"transfer", "conditions", "prediction"}
                    or report.get("repair_criteria") != criteria):
        raise release.AlreadyHandled
    if report.get("repair_criteria", criteria) != criteria:
        raise release.AlreadyHandled
    return path, release.repair_context(path, criteria, reason)


def repair(store, pid, *, focus=None):
    if not re.fullmatch(r"\d{4}\.\d{4,5}", pid):
        raise ValueError("Expected arXiv ID")
    doc_id = "arxiv-" + pid.replace(".", "-")
    snapshot = store.get(papers.COLLECTION, doc_id)
    prior, advice = eligible(snapshot, pid, doc_id, focused=focus is not None)
    paper = release.fetch_source(pid)
    if paper.arxiv != pid or paper.title != prior["full"]:
        raise ValueError("Source identity changed")
    if focus is not None:
        if len(focus) > 2200 or snapshot["report"].get("source_hash") != release.source_hash(paper):
            raise ValueError("Invalid suggestion or changed source")
    papers._take_slot(store)
    path, report = release.assess(paper, None, held=(prior, advice), focus=focus)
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
        archive = "before_focus" if focus is not None else "before_repair"
        return {**doc, archive: {"path": doc["path"], "report": doc["report"]},
                "status": status, "updated_at": stamp, "path": papers.encode_path(path), "report": report}

    store.transact(papers.COLLECTION, doc_id, replace)
    papers._forget()
    return {"paper": pid, "outcome": status, "cost": report["usd"], "claims": report["claims_kept"]}


if __name__ == "__main__":
    if len(sys.argv) != 2 and not (len(sys.argv) == 3 and sys.argv[2] == "focus"):
        raise SystemExit("Expected one arXiv ID and optional focus")
    focus = os.environ.get("GYMHUB_EDITOR_NOTE", "") if len(sys.argv) == 3 else None
    try:
        result = repair(open_store(), sys.argv[1], focus=focus)
    except release.AlreadyHandled:
        result = {"outcome": "skipped"}
    except Exception as exc:
        print(json.dumps({"outcome": "failed", "error": type(exc).__name__, "status": getattr(exc, "status", None)}))
        raise SystemExit(1) from None
    print(json.dumps(result), flush=True)
