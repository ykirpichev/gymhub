"""What an attempt achieved and what it cost (#290), for the people on its roster.

One view that answers two questions after a practice attempt: which decisions improved correctness, and what
the attempt cost. Built from records the board already keeps (the session, its graded result and usage, the
team board summary and the merge queue); nothing new is stored and nothing is estimated that the usage block
does not already estimate.

Rules:
  - checks, wall time and each kind of spend are reported separately, each with its state: `settled`
    (metered and final), `pending` (settled so far; more may arrive), `estimate` (the board's rate times time),
    `declared` (what the team said its own agents cost) or `unknown`. An unknown is never shown as zero, and
    the total is marked incomplete whenever any part is pending or unknown;
  - changes are attributed to people or agents from the merge queue: who proposed, who reviewed, how many
    requests were sent back, and whether the part passed. Counts are context, never a grade: no skill score is
    derived from them, and the view says so;
  - a baseline is shown only when it is comparable: same task version, same grading tier, same scope (practice,
    or the same competition), same budget, a graded result, and a different roster type. Otherwise the view
    says why there is none. Each session counts once, however often it was restarted or re-graded;
  - only readers of the session (its roster, its team owner, admins) get it; no message, ask or chat text, no
    file contents and no hidden test is included.

Route: GET /api/env/sessions/{id}/outcome
"""

from __future__ import annotations

from fastapi import APIRouter, Depends

from gymhub.envtasks import contracts, rosters, service
from gymhub.envtasks.teams import Principal, principal

router = APIRouter()

NOTE = ("Counts describe what the board recorded, not ability or total contribution. Work outside the board "
        "(local edits, other tools, conversations) is not measured.")


# ---- spend ----------------------------------------------------------------------------------------------

def spend(usage: dict | None, agents: int) -> dict:
    """Each kind of spend with its state, and a total that is complete only when every part is known."""
    usage = usage or {}
    lines = []
    if "usd_sandbox" in usage:
        state = "pending" if usage.get("sandbox_pending") else "settled" if usage.get("sandbox_metered") else "estimate"
        lines.append({"key": "workspace", "label": "Workspaces and merge checks", "usd": usage["usd_sandbox"], "state": state})
    hosted = "usd_hosted" in usage
    if hosted:
        value = usage["usd_hosted"]
        state = "unknown" if value is None else "pending" if usage.get("hosted_pending") else "settled"
        lines.append({"key": "inference", "label": "Hosted model inference", "usd": value, "state": state})
    for key, label in (("usd_worker", "Hosted agent compute"), ("usd_controller", "Agent controller compute")):
        if key in usage:
            lines.append({"key": key.removeprefix("usd_"), "label": label, "usd": usage[key], "state": "estimate"})
    declared = usage.get("usd_declared")
    if declared is not None:
        lines.append({"key": "declared", "label": "Model spend you declared for your own agents", "usd": declared, "state": "declared"})
    elif agents and not hosted:
        lines.append({"key": "declared", "label": "Model spend for your own agents", "usd": None, "state": "unknown"})
    known = round(sum(line["usd"] for line in lines if line["usd"] is not None), 6)
    states = {line["state"] for line in lines}
    complete = usage.get("cost_usd") is not None and not states & {"pending", "unknown"}
    return {"lines": lines, "known_usd": known, "complete": complete,
            "state": "unknown" if "unknown" in states else "pending" if "pending" in states else "complete",
            "over": list(usage.get("over") or [])}


# ---- checks ---------------------------------------------------------------------------------------------

def checks(session: dict, result: dict | None, team: dict | None) -> dict:
    if not result:
        state = session.get("state")
        return {"status": "canceled" if state == "cancelled" else state or "unknown", "scored": False}
    scored = result.get("status") in ("passed", "failed") and contracts.valid_reward(result.get("reward"))
    out = {"status": result.get("status"), "scored": scored, "reward": result.get("reward"),
           "verified": result.get("tier") == "trusted_worker", "tier": result.get("tier"),
           "wall_min": round((result.get("elapsed_ms") or 0) / 60000, 1) if result.get("elapsed_ms") is not None else None}
    components = result.get("components") or {}
    parts = (team or {}).get("parts") or []
    if parts:
        out["parts"] = [{"id": p["id"], "title": p.get("title", p["id"]),
                         "passed": components.get(f"part_{p['id']}") == 1 if f"part_{p['id']}" in components else None}
                        for p in parts]
        if "system" in components:
            out["system_passed"] = components["system"] == 1
    return out


# ---- who proposed and reviewed what ---------------------------------------------------------------------

def attribution(summary: dict | None, names: dict[str, str]) -> dict:
    """Per card: who landed it, who approved it, how many requests and rejections, and whether it is done.
    One example of a review decision and its outcome, only when the records show one."""
    if not summary:
        return {"available": False, "changes": [], "example": None}
    kinds = {m["id"]: m["kind"] for m in summary.get("members") or []}
    name = lambda mid: names.get(mid) or mid  # noqa: E731
    changes = []
    for card in summary.get("cards") or []:
        changes.append({"title": card["title"], "kind": card["kind"], "done": card["state"] == "done",
                        "proposed_by": name(card["landed_by"]) if card["landed_by"] else None,
                        "proposed_by_kind": card["landed_by_kind"] or None,
                        "reviewed_by": name(card["approved_by"]) if card["approved_by"] else None,
                        "reviewed_by_kind": kinds.get(card["approved_by"]) if card["approved_by"] else None,
                        "requests": card["requests"], "sent_back": card["rejected"]})
    example = None
    for change in changes:
        if change["sent_back"] and change["proposed_by"] and change["done"]:
            example = (f"{change['title']}: {change['sent_back']} request{'' if change['sent_back'] == 1 else 's'} sent back"
                       f"{' by ' + change['reviewed_by'] if change['reviewed_by'] else ''} before "
                       f"{change['proposed_by']}'s accepted revision; the part now passes.")
            break
    if example is None:
        for change in changes:
            if change["reviewed_by"] and change["proposed_by"] and change["reviewed_by"] != change["proposed_by"] and change["done"]:
                example = (f"{change['title']}: proposed by {change['proposed_by']}, reviewed and approved by "
                           f"{change['reviewed_by']}; the part passes.")
                break
    return {"available": True, "changes": changes, "example": example}


# ---- baseline -------------------------------------------------------------------------------------------

REASONS = {
    "not_scored": "This attempt has no graded result, so nothing is compared.",
    "no_other_attempt": "You have no other graded attempt on this task to compare with.",
    "different_version": "Your other attempts were on a different version of this task.",
    "different_tier": "Your other attempts were graded differently (trusted worker vs self-reported).",
    "different_scope": "Your other attempts were in a different competition, or this one is in a competition and they were practice.",
    "different_budget": "Your other attempts had a different budget, so cost and time are not comparable.",
    "same_roster": "Your other comparable attempts used the same kind of roster. Try it solo or with an agent to get a baseline.",
}


def _graded(session: dict, result: dict | None) -> bool:
    return bool(result and result.get("status") in ("passed", "failed") and contracts.valid_reward(result.get("reward"))
                and result.get("session_id", session.get("session_id")) == session.get("session_id"))


def baseline(session: dict, result: dict | None, others: list[tuple[dict, dict | None]]) -> dict:
    """The most recent comparable attempt with a different roster type, or the reason there is none.
    `others` are the person's other sessions of this task with their results; each session counts once."""
    if not _graded(session, result):
        return {"available": False, "reason": "not_scored", "explanation": REASONS["not_scored"]}
    view = rosters.public_roster(session.get("entrant") or {})["view"]
    budget = (result.get("usage") or {}).get("budget")
    seen, reason = set(), "no_other_attempt"
    order = ["no_other_attempt", "different_version", "different_tier", "different_scope", "different_budget", "same_roster"]
    best = None
    for other, other_result in sorted(others, key=lambda pair: -(pair[0].get("created_at") or 0)):
        sid = other.get("session_id")
        if sid in seen or sid == session.get("session_id") or not _graded(other, other_result):
            continue
        seen.add(sid)
        if other.get("task_version_id") != session.get("task_version_id"):
            failed = "different_version"
        elif other_result.get("tier") != result.get("tier"):
            failed = "different_tier"
        elif (other.get("competition_id") or "") != (session.get("competition_id") or ""):
            failed = "different_scope"
        elif (other_result.get("usage") or {}).get("budget") != budget:
            failed = "different_budget"
        elif rosters.public_roster(other.get("entrant") or {})["view"] == view:
            failed = "same_roster"
        else:
            best = (other, other_result)
            break
        if order.index(failed) > order.index(reason):
            reason = failed  # the closest miss explains best
    if not best:
        return {"available": False, "reason": reason, "explanation": REASONS[reason]}
    other, other_result = best
    agents = int(rosters.public_roster(other.get("entrant") or {})["agents"])
    return {"available": True, "session_id": other["session_id"],
            "roster": rosters.public_roster(other.get("entrant") or {})["view"],
            "checks": checks(other, other_result, None), "spend": spend(other_result.get("usage"), agents),
            "conditions": "Same task version, grading tier, scope and budget; a different roster type."}


# ---- the view -------------------------------------------------------------------------------------------

def outcome(store, session: dict, uid: str, who=None) -> dict:
    from gymhub.envtasks import budget as budgets
    from gymhub.envtasks import teamboard

    result = store.get("results", session["submission_id"]) if session.get("submission_id") else None
    if result and result.get("usage"):
        usage = budgets.result_usage(store, session, result)
    else:
        usage = budgets.ungraded_usage(store, session) or (result or {}).get("usage")
    roster = rosters.public_roster(session.get("entrant") or {})
    version = store.get("task_versions", session.get("task_version_id") or "") or {}
    summary = None
    if session.get("team") and who is not None:
        from gymhub.envtasks import teamwork

        try:  # the summary a member of the team sees; people outside the roster get no attribution
            mid = teamwork.member_id(session, who)
            merges = [doc for _id, doc in store.where("merges", "session_id", session["session_id"])]
            summary = teamboard.summary(store, session, mid, merges)
        except (teamboard.BoardError, teamwork.TeamError):
            summary = None
    names = {m.get("id"): m.get("name") or m.get("id") for m in (session.get("entrant") or {}).get("members") or []}
    names[uid] = "You"
    others = []
    if result:
        found = {doc["session_id"]: doc for _id, doc in store.where_contains("sessions", "member_uids", uid)
                 if doc.get("gym") == session.get("gym") and doc.get("slug") == session.get("slug")
                 and service.may_read(doc, uid=uid, agent=None)}
        for doc in found.values():
            other = store.get("results", doc["submission_id"]) if doc.get("submission_id") else None
            others.append((doc, other))
    return {"session_id": session["session_id"], "roster": roster["view"], "humans": roster["humans"], "agents": roster["agents"],
            "practice": not session.get("competition_id"),
            "checks": checks(session, result, version.get("team")),
            "spend": spend(usage, roster["agents"]),
            "attribution": attribution(summary, names),
            "baseline": baseline(session, result, others),
            "note": NOTE}


def _store():
    from gymhub.board import app

    return app.store


@router.get("/api/env/sessions/{session_id}/outcome")
def session_outcome(session_id: str, who: Principal = Depends(principal)):
    from gymhub.envtasks.routes import _own_session

    store = _store()
    session = _own_session(store, session_id, who, refresh=False)
    return outcome(store, session, who.user.uid if not who.agent else "", who)
