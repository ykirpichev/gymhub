"""Explicit, one-paper repair for an untouched machine draft. No public HTTP entry point."""
from __future__ import annotations

import json
import os
import re
import sys

from gymhub.board import paper_budget, paper_release as release, papers
from gymhub.store import now, open_store


def eligible(doc, pid, doc_id, *, focused=False, correcting=False, teaching=False, simulate=False):
    if (not doc or doc.get("status") != "draft" or doc.get("kind") != "paper" or doc.get("arxiv") != pid
            or doc.get("requested_by") or doc.get("edited") or "before_multicast" in doc
            or ("before_simulation" in doc and not simulate)
            or ("before_teaching" in doc) != simulate or (simulate and not teaching)
            or (not teaching and "before_correction" in doc)
            or not doc.get("created_at") or not doc.get("updated_at")
            or (not teaching and not correcting and (("before_repair" in doc) != focused or "before_focus" in doc))
            or (not teaching and not correcting and not focused and doc["created_at"] != doc["updated_at"])):
        raise release.AlreadyHandled
    path = papers._path(doc)
    origin = path.get("drafted") or {}
    if (path.get("id") != doc_id or path.get("arxiv") != pid or path.get("published_at")
            or origin.get("automatic") is not True or origin.get("verified") is not False):
        raise release.AlreadyHandled
    report = doc["report"]
    reasons = report.get("review") or []
    if (focused or correcting or teaching) and origin.get("at") != doc["updated_at"]:
        raise release.AlreadyHandled
    if teaching:
        criteria = report.get("repair_criteria")
        if (not criteria or not set(criteria) <= release.TEACHING
                or len(reasons) != 1 or not reasons[0].startswith("Check " + ", ".join(criteria) + ". ")
                or report.get("claims_kept") != 4 or any(report.get(k) != [] for k in
                                                         ("claims_dropped", "steps_dropped", "links_dropped"))
                or release.issues(path, report) or release.evidence_defects(path)):
            raise release.AlreadyHandled
        advice = release.repair_context(path, criteria, reasons[0])
        if simulate:
            # Only a first simulation, or a verified single-receiver draft with a new
            # title and transfer critique. Never repeat a multi-recipient verdict.
            legacy = "before_simulation" in doc
            if (report.get("simulation") != ("relay" if legacy else None)
                    or report.get("contrast_verified") is not True
                    or (legacy and not release.prediction_repair.title_cue(advice))
                    or not release.relay_exercise.applies(path["steps"], set(criteria) - {"prediction"})):
                raise release.AlreadyHandled
        return path, advice
    if correcting:
        # An exact results correction is only for a source-format failure or a specific
        # conditions critique from a completed safe review. No incomplete or split decisions.
        coverage = ["Check source coverage"] + ["Verify the quoted result on page " + str(item["page"])
                                                for item in release.evidence_defects(path)]
        conditions = (len(reasons) == 1 and reasons[0].startswith("Check conditions. ")
                      and report.get("repair_criteria") == ["conditions"])
        if (report.get("claims_kept") != 4 or any(report.get(field) != [] for field in
                                                   ("claims_dropped", "links_dropped", "steps_dropped"))
                or (not conditions and (reasons != coverage or len(path["steps"][2].get("read", [])) < 2))):
            raise release.AlreadyHandled
        return path, None
    if focused:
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


def repair(store, pid, *, focus=None, correction=None, teaching=False, simulate=False):
    teaching = teaching or simulate
    if not re.fullmatch(r"\d{4}\.\d{4,5}", pid):
        raise ValueError("Expected arXiv ID")
    doc_id = "arxiv-" + pid.replace(".", "-")
    snapshot = store.get(papers.COLLECTION, doc_id)
    correcting = correction is not None
    if teaching and (focus is not None or correcting):
        raise ValueError("Automatic teaching repairs take no external edits")
    prior, advice = eligible(snapshot, pid, doc_id, focused=focus is not None, correcting=correcting,
                             teaching=teaching, simulate=simulate)
    if correcting:
        if (focus is not None or correction["id"] != doc_id or correction["at"] != snapshot["updated_at"]
                or not isinstance(correction["results"].get("aid"), str)):
            raise release.AlreadyHandled
        correction = correction["results"]
    paper = release.fetch_source(pid)
    if paper.arxiv != pid or paper.title != prior["full"]:
        raise ValueError("Source identity changed")
    if focus is not None or correcting or teaching:
        if len(focus or "") > 2200 or snapshot["report"].get("source_hash") != release.source_hash(paper):
            raise ValueError("Invalid suggestion or changed source")
    papers._take_slot(store)
    path, report = release.assess(paper, None, paper_budget.completion(store), held=(prior, advice),
                                  focus=focus, correction=correction, teaching=teaching)
    if simulate and (report.get("simulation") != "multicast"
                     or ("before_simulation" in snapshot and not report.get("reframed"))):
        raise ValueError("Expected computed exercise")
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
        archive = "before_correction" if correcting else ("before_focus" if focus is not None else "before_repair")
        if teaching:
            archive = "before_multicast" if simulate else "before_teaching"
        return {**doc, archive: {"path": doc["path"], "report": doc["report"]},
                "status": status, "updated_at": stamp, "path": papers.encode_path(path), "report": report}

    store.transact(papers.COLLECTION, doc_id, replace)
    papers._forget()
    return {"paper": pid, "outcome": status, "cost": report["usd"], "claims": report["claims_kept"]}


if __name__ == "__main__":
    if len(sys.argv) != 2 and not (len(sys.argv) == 3 and sys.argv[2] in {"focus", "correct", "teach", "simulate"}):
        raise SystemExit("Expected one arXiv ID and optional focus, correct, teach or simulate")
    mode = sys.argv[2] if len(sys.argv) == 3 else None
    focus = os.environ.get("GYMHUB_EDITOR_NOTE", "") if mode == "focus" else None
    try:
        edit = json.loads(os.environ["GYMHUB_RESULT_EDIT"]) if mode == "correct" else None
        if mode == "correct" and not isinstance(edit, dict):
            raise ValueError("Expected an exact edit")
        result = repair(open_store(), sys.argv[1], focus=focus, correction=edit, teaching=mode == "teach", simulate=mode == "simulate")
    except paper_budget.BudgetReached as exc:
        result = {"outcome": "budget_reached", "limit": str(exc)}
    except release.AlreadyHandled:
        result = {"outcome": "skipped"}
    except Exception as exc:
        print(json.dumps({"outcome": "failed", "error": type(exc).__name__, "status": getattr(exc, "status", None)}))
        raise SystemExit(1) from None
    print(json.dumps(result), flush=True)
