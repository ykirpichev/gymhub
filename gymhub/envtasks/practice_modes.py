"""Four ways of working with agents on a team attempt (#288): Coach, Pair programmer, Autonomous, Team lead.

The human lead picks the mode before or during an attempt. A mode only narrows what the attempt's agents may
do; it never widens it beyond the roles they already have, never changes who may launch a paid run, and
choosing or changing it starts nothing. With no mode chosen, the attempt behaves as it always did.

    coach        agents explain and hint: read files, message, ask, answer, note. They cannot take a card,
                 run commands, write files, sync or request a merge, so the repository is never changed by them.
    pair         agents propose edits: take cards, run, write and request merges. Every agent change needs an
                 approval from a person who did not write it before it lands; agents do not review.
    autonomous   agents work on delegated cards under the attempt's time, spending and stop controls, and may
                 review each other where the roles allow it.
    team_lead    autonomous, for two or more agent seats: the lead assigns cards and messages one seat at a time.

In every mode only a person submits the attempt's main (the final submission stays with the human lead).
Enforced here, on the board, for every path an agent has (MCP tools, the REST team routes): `require`.
"""

from __future__ import annotations

from gymhub.envtasks import teamwork

MODES = ("coach", "pair", "autonomous", "team_lead")
RANK = {mode: i for i, mode in enumerate(MODES)}
LABELS = {"coach": "Coach", "pair": "Pair programmer", "autonomous": "Autonomous", "team_lead": "Team lead"}
SUMMARY = {
    "coach": "Agents explain and give hints. They read the code but cannot change it, run commands or merge.",
    "pair": "Agents propose edits. Every agent change needs a person's approval before it reaches main.",
    "autonomous": "Agents work on delegated cards under the attempt's time and spending limits. You can stop them at any time.",
    "team_lead": "You route work across two or more agent seats: assign cards and message one seat at a time.",
}
COST = {
    "coach": "Lowest: agents read and answer, with no workspace runs or merge checks of their own.",
    "pair": "Medium: agents run commands and request merge checks; your reviews pace the spending.",
    "autonomous": "Higher: agents run and request merge checks without waiting for you, up to the attempt's budget.",
    "team_lead": "Highest: several agents run in parallel, up to the attempt's budget.",
}
REVIEW = {
    "coach": "Nothing to review: agents do not change the code.",
    "pair": "You (or another person) approve every agent change.",
    "autonomous": "Review follows the team's roles and risk lanes.",
    "team_lead": "Review follows the team's roles and risk lanes.",
}

# What an agent seat may do in each mode. "lead" actions (add_card, assign, decide) keep their own role checks.
AGENT = {
    "coach": {"read", "message", "ask", "answer", "note"},
    "pair": {"read", "message", "ask", "answer", "note", "claim", "run", "write", "merge", "sync"},
    "autonomous": {"read", "message", "ask", "answer", "note", "claim", "run", "write", "merge", "sync", "review"},
    "team_lead": {"read", "message", "ask", "answer", "note", "claim", "run", "write", "merge", "sync", "review"},
}
ACTIONS = ("read", "message", "ask", "answer", "note", "claim", "run", "write", "merge", "sync", "review", "submit")
WHY = {
    "claim": "take cards", "run": "run commands", "write": "write files", "merge": "request merges",
    "sync": "sync main into a workspace", "review": "review changes", "submit": "submit the attempt",
}


def current(session: dict) -> str | None:
    mode = (session.get("team") or {}).get("practice_mode")
    return mode if mode in MODES else None


def agent_seats(session: dict) -> int:
    return sum(1 for m in (session.get("entrant") or {}).get("members") or [] if isinstance(m, dict) and m.get("kind") == "agent")


def unsupported(session: dict, mode: str) -> str | None:
    """Why `mode` cannot be used on this attempt, or None."""
    seats = agent_seats(session)
    if seats == 0:
        return "This attempt has no agent seats, so there is no way of working with agents to choose."
    if mode == "team_lead" and seats < 2:
        return "Team lead needs two or more agent seats."
    return None


def allowed(session: dict, mid: str, action: str) -> bool:
    from gymhub.envtasks import teamboard

    if teamboard.member_kind(session, mid) != "agent":
        return True
    if action == "submit":
        return False if current(session) else True
    mode = current(session)
    return mode is None or action in AGENT[mode]


def require(session: dict, mid: str, action: str, error=None) -> None:
    """Refuse an agent's action its mode does not allow (`error`: the caller's exception type, status first)."""
    if not allowed(session, mid, action):
        mode = current(session) or "coach"
        raise (error or teamwork.TeamError)(403, f"In {LABELS[mode]} mode agents do not {WHY.get(action, action)}. "
                                      f"{SUMMARY[mode]} The lead can change the mode on the team page.")


def needs_person_review(session: dict, merge: dict) -> bool:
    """Pair: an agent's change lands only after a person who did not write it approves it."""
    from gymhub.envtasks import teamboard

    return current(session) == "pair" and teamboard.member_kind(session, merge.get("author", "")) == "agent"


def matrix() -> dict:
    """The capability table shown before choosing, and used by the tests."""
    return {mode: {"label": LABELS[mode], "summary": SUMMARY[mode], "cost": COST[mode], "review": REVIEW[mode],
                   "agents": {a: (a in AGENT[mode]) for a in ACTIONS}} for mode in MODES}


def describe(session: dict) -> dict:
    return {"mode": current(session), "modes": [{"id": m, **matrix()[m], "unsupported": unsupported(session, m)} for m in MODES]}


def choose(store, session: dict, mid: str, mode: str | None, confirm: bool = False) -> dict:
    """The human lead sets the mode. Moving to a mode that gives agents more power needs `confirm`. Nothing
    starts: no workspace, no agent and no model call."""
    from gymhub.envtasks import teamboard

    teamwork._team(session)
    teamwork._open(session)
    if teamboard.member_kind(session, mid) == "agent" or "lead" not in teamwork.roles_of(session, mid):
        raise teamwork.TeamError(403, "Only the team's human lead chooses how to work with agents")
    if mode is not None and mode not in MODES:
        raise teamwork.TeamError(400, f"Choose one of {', '.join(MODES)}")
    if mode is not None and (why := unsupported(session, mode)):
        raise teamwork.TeamError(409, why)
    before = current(session)
    escalates = mode is not None and (before is None or RANK[mode] > RANK[before]) and before != mode
    if escalates and before is not None and not confirm:
        raise teamwork.TeamError(409, f"{LABELS[mode]} gives agents more permissions than {LABELS[before]}. "
                                      "Confirm the change to apply it.")
    written = store.transact("sessions", session["session_id"],
                             lambda doc: {**doc, "team": {**doc["team"], "practice_mode": mode}})
    session["team"] = written["team"]
    teamwork.log(store, session["session_id"], mid, "mode", f"way of working: {LABELS[mode] if mode else 'not set'}")
    return describe(session)


# ---- routes ---------------------------------------------------------------------------------------------

from fastapi import APIRouter, Depends, HTTPException, Request  # noqa: E402

from gymhub.envtasks.teams import Principal, principal  # noqa: E402

router = APIRouter()


@router.get("/api/env/sessions/{session_id}/team/mode")
def get_mode(session_id: str, who: Principal = Depends(principal)):
    from gymhub.envtasks import team_routes

    _store, session, _mid = team_routes._ctx(session_id, who, refresh=False)
    return describe(session)


@router.post("/api/env/sessions/{session_id}/team/mode")
async def set_mode(session_id: str, request: Request, who: Principal = Depends(principal)):
    from gymhub.envtasks import team_routes

    try:
        body = await request.json()
    except ValueError:
        body = None
    if not isinstance(body, dict):
        raise HTTPException(400, 'Send {"mode": "coach" | "pair" | "autonomous" | "team_lead" | null, "confirm": bool}')
    store, session, mid = team_routes._ctx(session_id, who, write=True, refresh=False)
    try:
        return choose(store, session, mid, body.get("mode"), bool(body.get("confirm")))
    except teamwork.TeamError as exc:
        raise HTTPException(exc.status, str(exc)) from None
