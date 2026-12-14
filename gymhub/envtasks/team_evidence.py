"""Read-only evidence for a team debrief. No names, messages, run IDs or worker configuration."""
from __future__ import annotations

import math

from gymhub.envtasks import contracts, hosted_runs, service, session_identity


def _number(value):
    return value if type(value) in (int, float) and math.isfinite(value) and value >= 0 else None


def _hosted(doc):
    """Count only settled calls. Uncertain usage must never look like a free attempt."""
    runs = doc.get("runs") or {}
    if not runs:
        return None
    requests = list((doc.get("requests") or {}).values())
    settled = []
    for request in requests:
        usage = request.get("usage") or {}
        if (request.get("run") in runs and request.get("state") == "settled"
                and all(type(n) is int and n >= 0 for n in
                        (request.get("charged_nano"), usage.get("input"), usage.get("output")))):
            settled.append(request)
    spent = sum(r["charged_nano"] for r in settled)
    cap = _number(doc.get("budget_nano"))
    reconciled = (len(settled) == len(requests) and doc.get("reserved_nano") == 0 and not doc.get("blocked")
                  and doc.get("spent_nano") == spent and not doc.get("open", True)
                  and all(r.get("reserved_nano") == 0 and r.get("spent_nano") ==
                          sum(q["charged_nano"] for q in settled if q["run"] == rid) for rid, r in runs.items()))
    return {"runs": len(runs), "cleanup_reports": sum(r.get("cleaned") is True for r in runs.values()),
            "models": sorted({r["model"] for r in runs.values() if r.get("model")}),
            "harness_versions": sorted({r["harness_version"] for r in runs.values() if r.get("harness_version")}),
            "calls": len(settled), "unresolved_calls": len(requests) - len(settled),
            "input_tokens": sum(q["usage"]["input"] for q in settled),
            "output_tokens": sum(q["usage"]["output"] for q in settled),
            "budget_usd": cap / hosted_runs.NANO if cap is not None else None,
            "inference_usd": spent / hosted_runs.NANO if reconciled else None,
            "within_budget": spent <= cap if reconciled and cap is not None else None}


def report(store, session):
    sid, vid = session["session_id"], session["task_version_id"]
    gym, slug = session["gym"], session["slug"]
    version = store.get("task_versions", vid) or {}
    digest, image = version.get("digest") or "", version.get("image") or ""
    pinned = bool(contracts.SHA256.fullmatch(digest) and contracts.SHA256.fullmatch(image.partition("@")[2])
                  and version.get("gym_id") == gym and version.get("task_id") == slug
                  and version.get("id") == vid == contracts.task_version_id(gym, slug, digest))
    team = session["team"]
    main = team.get("main") or {}
    mid = main.get("merge_id")
    last = (store.get("merges", mid) or {}) if mid else {}
    sub_id = session.get("submission_id")
    sub = (store.get("submissions", sub_id) or {}) if sub_id else {}
    result = (store.get("results", sub_id) or {}) if sub_id else {}
    linked = bool(sub_id and all(d.get("submission_id") == sub_id and d.get("session_id") == sid
                                 and d.get("gym") == gym and d.get("slug") == slug for d in (sub, result)))
    if not linked:
        sub, result = {}, {}
    source = result.get("provenance") or {}
    snapshot = sub.get("snapshot") or ""
    submitter = sub.get("submitted_by") or {}
    lead = submitter.get("id")
    parts = [p["id"] for p in (version.get("team") or {}).get("parts", [])] if pinned else []
    components = result.get("components") or {}
    scores = {key: _number(components.get(key)) for key in ["part_" + p for p in parts] + ["system"]}
    status = result.get("status")
    reward = _number(result.get("reward"))
    checks = {
        "task": pinned and result.get("verifier_version") == digest and source.get("image") == image,
        "snapshot": bool(contracts.SHA256.fullmatch(snapshot) and sub.get("snapshot_ref") == service.snapshot_key(snapshot)
                         and source.get("snapshot") == snapshot and last.get("session_id") == sid
                         and last.get("merge_id") == mid and last.get("state") == "merged"
                         and last.get("candidate") == snapshot and last.get("candidate_key") == main.get("snapshot_key")),
        "human_lead": bool(submitter.get("kind") == "human" and session_identity.member(session, "human", lead)
                           and "lead" in team["roles"].get(lead, [])),
        "trusted_worker": result.get("tier") == "trusted_worker",
        "scored": bool(parts and status in ("passed", "failed") and reward is not None and reward <= 1
                       and all(v is not None and v <= 1 for v in scores.values())
                       and (status != "passed" or (reward == 1 and all(v == 1 for v in scores.values())))),
    }
    ledger = store.get(hosted_runs.COLLECTION, sid) or {}
    return {"schema": 1, "ranked": False, "task": f"{gym}/{slug}", "revision": main.get("rev", 0),
            "task_digest": digest if pinned else None, "snapshot": snapshot if checks["snapshot"] else None,
            "checks": checks, "verified": all(checks.values()),
            "status": status if status in contracts.RESULT_STATUSES else None, "reward": reward, "scores": scores,
            "elapsed_ms": _number(result.get("elapsed_ms")),
            "sandbox_estimate_usd": _number((result.get("usage") or {}).get("usd_sandbox")),
            "hosted": _hosted(ledger) if ledger.get("session_id") == sid else None}
