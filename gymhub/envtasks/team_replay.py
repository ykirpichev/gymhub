"""A read-only, redacted replay of a team board's retained event history (Arena C3, #132; design in
docs/design/arena/team-replay.md).

What it is: one member's view of the coordination events the board already keeps (teamboard.MAX_EVENTS,
the newest 300), as kinds, pseudonymous actor and entity labels and elapsed seconds. What it is not: the
attempt's complete activity (most board actions emit no event, and the oldest events are dropped), a
state-machine replay, a public or anonymous export, evidence of causation, of a result's correctness or of
anyone's ability. Labels are local pseudonyms, not anonymity: participants know who their teammates are.

Rules:
  - one read of the board document; nothing is seeded, swept, renewed or marked read (no teamboard.load or
    inbox), and the route skips service.refresh; a missing or malformed history is reported unavailable,
    never synthesized (absent `events`/`seq` fields are not an empty history);
  - "board" is the legacy system sentinel; if a roster member has that id, events by "board" are omitted
    (ambiguous_actor) rather than attributed to either;
  - a member sees an event addressed to the team ("*"), addressed to them, or written by them; nobody (the
    lead or a sponsor included) sees others' direct events through this route;
  - only allowlisted kinds are projected, and each output field is built here from typed, bounded source
    values: no text, files, titles, recipients, raw ids, wall-clock times or extra source fields;
  - labels (card-1, agent-2, ...) are assigned in order of first appearance among the projected events
    only, so hidden events never shift them, and are fresh per response (nothing links two sessions).
"""

from __future__ import annotations

import math

from gymhub.envtasks import teamboard

SCHEMA = "gymhub.team_replay.v1"
KIND = "team_board_event_projection"
VISIBILITY = "team_wide_or_addressed_to_viewer_or_authored_by_viewer"

# kind -> (who may author it, required entity refs, optional entity refs), from teamboard's emitters.
MEMBER, BOARD = "member", "board"
EVENT_KINDS: dict[str, tuple[str, tuple[str, ...], tuple[str, ...]]] = {
    "card_added": (MEMBER, ("card",), ()),
    "claimed": (MEMBER, ("card",), ()),
    "released": (MEMBER, ("card",), ()),
    "handed": (MEMBER, ("card",), ()),
    "card_done": (MEMBER, ("card",), ()),
    "lease_expired": (BOARD, ("card",), ()),
    "decision": (MEMBER, ("record",), ("card",)),
    "finding": (MEMBER, ("record",), ("card",)),
    "handoff": (MEMBER, ("record",), ("card",)),
    "ask": (MEMBER, ("ask",), ("card",)),
    "answered": (MEMBER, ("ask",), ("card",)),
    "overturned": (MEMBER, ("ask",), ("card",)),
    "review_needed": (MEMBER, ("merge",), ("card",)),
    "conflict": (BOARD, ("merge",), ("card",)),
    "rejected": (BOARD, ("merge",), ("card",)),
    "regressed": (BOARD, ("merge",), ("card",)),
    "merged": (BOARD, ("merge",), ("card",)),
    "message": (MEMBER, ("message",), ()),
    "directed": (MEMBER, (), ()),
    "autonomous": (MEMBER, (), ()),
}
REF_ORDER = ("card", "ask", "record", "message", "merge")

MAX_SEQ = 2 ** 53  # beyond this a number is not a sequence the board wrote
MAX_ID = 128  # an entity or member id longer than this is malformed
MAX_TO = 64  # recipients per event
MAX_ELAPSED = 366 * 86400.0  # an elapsed time beyond a year is not believed

LIMITATIONS = (
    "Only coordination events the board emits are kept; many board actions (edits, pins, withdrawals, status lines, "
    "role changes, merge requests before review) emit none.",
    f"The board keeps only its newest {teamboard.MAX_EVENTS} events; older ones are gone.",
    "Only events addressed to the whole team or to you, and events you wrote, are shown.",
    "Event kinds outside a fixed list, and malformed events, are omitted and counted.",
    "Labels are pseudonyms local to this response, not anonymity; teammates can tell who is who.",
    "Elapsed seconds are differences of stored board clock values, not a verified timeline.",
    "This is not a complete history, a state replay, a measure of anyone's contribution or ability, or evidence "
    "about a result's correctness or its causes.",
)


class _Unavailable(Exception):
    pass


def _int(value) -> int | None:
    """A non-negative integer the board could have written (no bool, float or huge value)."""
    return value if type(value) is int and 0 <= value <= MAX_SEQ else None


def _id(value) -> str | None:
    return value if type(value) is str and 0 < len(value) <= MAX_ID else None


def _time(value) -> float | None:
    """A stored clock reading: a finite, non-negative float, or an int bounded before conversion (no bool,
    and float() of a huge int would raise OverflowError)."""
    if type(value) is int:
        return float(value) if 0 <= value <= MAX_SEQ else None
    if type(value) is float and math.isfinite(value) and 0 <= value <= MAX_SEQ:
        return value
    return None


def _roster(session: dict) -> tuple[dict[str, str], set[str], set[str]]:
    """From the session's frozen roster: (id -> human | agent for each unambiguous member with a role,
    ids that appear more than once, every id the roster names at all).

    Agent ids are name slugs deduplicated only among agents (rosters._agent) and human ids are uids, so one
    string can be both a person and an agent. Such an id (or any repeated id) identifies nobody here: it is
    never a viewer and never an attributed actor. The legacy roles map is keyed by id alone and is not
    changed."""
    roles = (session.get("team") or {}).get("roles") or {}
    members = (session.get("entrant") or {}).get("members") or []
    ids = [m.get("id") if isinstance(m, dict) else None for m in members]
    ambiguous = {i for i in ids if _id(i) and ids.count(i) > 1}
    named = {i for i in ids if _id(i)} | {r for r in roles if _id(r)}
    kinds = {m["id"]: m["kind"] for m in members
             if isinstance(m, dict) and _id(m.get("id")) and m["id"] not in ambiguous and m["id"] in roles
             and m.get("kind") in ("human", "agent")}
    return kinds, ambiguous, named


def _unavailable(reason: str, viewer_kind: str) -> dict:
    return {"schema": SCHEMA, "kind": KIND, "status": "unavailable", "unavailable_reason": reason,
            "viewer": {"ref": "you", "kind": viewer_kind}, "visibility": VISIBILITY, "events": [],
            "time": {"unit": "seconds", "reference": None},
            "coverage": {"complete_history": False, "retained_limit": teamboard.MAX_EVENTS, "history": "unavailable",
                         "limitations": list(LIMITATIONS)}}


def _sponsor_bound(session: dict, mid: str, token_owner) -> bool:
    """Does the agent token's owner match the sponsor the session retained for this agent at creation
    (session["sponsors"], service.create_session)? Missing, non-string or conflicting evidence refuses; there
    is no fallback to the member's or the entrant's current owner (unlike teamboard.sponsor_of)."""
    sponsors = session.get("sponsors")
    retained = sponsors.get(mid) if isinstance(sponsors, dict) else None
    if not _id(retained) or not _id(token_owner) or retained != token_owner:
        return False
    frozen = [m for m in (session.get("entrant") or {}).get("members") or [] if isinstance(m, dict) and m.get("id") == mid]
    return all(m.get("sponsor_uid") in (None, retained) for m in frozen)  # a frozen entry may not disagree


def replay(store, session: dict, mid: str, acting_as: dict, token_owner: str | None = None) -> dict:
    """The replay for roster member `mid`. `acting_as` is the principal's own identity (Principal.started_by,
    {kind, id}): both must match one unambiguous member of the frozen roster. So the owner's lead stand-in
    (teamwork.member_id), admins off the roster, an agent token whose id is also a person's uid (or the
    reverse), and any duplicated id are refused: nobody borrows another's view. `token_owner` is the
    authenticated agent token's maker (Principal.agent.owner_uid, never request input): an agent must also
    match the sponsor frozen with the session; a person passes None."""
    kinds, ambiguous, named = _roster(session)
    if (not isinstance(acting_as, dict) or acting_as.get("id") != mid or mid not in kinds
            or acting_as.get("kind") != kinds[mid]
            or (not _sponsor_bound(session, mid, token_owner) if kinds[mid] == "agent" else token_owner is not None)):
        raise teamboard.BoardError(403, "Only the team's members replay its board")
    doc = store.get(teamboard.COLLECTION, session["session_id"])  # the one read
    if not doc:
        return _unavailable("no_board", kinds[mid])
    if not isinstance(doc, dict) or doc.get("session_id") != session["session_id"]:
        return _unavailable("binding_mismatch", kinds[mid])
    try:
        return _project(doc, kinds, ambiguous, named, mid)
    except _Unavailable as exc:
        return _unavailable(str(exc), kinds[mid])


def _project(doc: dict, kinds: dict[str, str], ambiguous: set[str], named: set[str], mid: str) -> dict:
    if "events" not in doc or "seq" not in doc:  # absent, not empty: never synthesized as an empty history
        raise _Unavailable("missing_history")
    events, head = doc["events"], _int(doc["seq"])
    if type(events) is not list or len(events) > teamboard.MAX_EVENTS or head is None:
        raise _Unavailable("malformed_history")
    seqs = []
    for event in events:
        seq = _int(event.get("seq")) if isinstance(event, dict) else None
        if not seq or (seqs and seq <= seqs[-1]):  # unordered or duplicated: not repaired into a history
            raise _Unavailable("inconsistent_sequence")
        seqs.append(seq)
    if seqs and head < seqs[-1]:
        raise _Unavailable("inconsistent_sequence")

    omitted = {"not_visible": 0, "ambiguous_actor": 0, "unknown_kind": 0, "malformed": 0}
    actors: dict[str, str] = {mid: "you"}
    counters: dict[str, int] = {}
    refs_seen: dict[tuple[str, str], str] = {}
    out, times = [], []

    def label(space: str, raw: str) -> str:
        if (space, raw) not in refs_seen:
            counters[space] = counters.get(space, 0) + 1
            refs_seen[(space, raw)] = f"{space}-{counters[space]}"
        return refs_seen[(space, raw)]

    for event in events:
        to, by = event.get("to"), event.get("by")
        if type(to) is not list or len(to) > MAX_TO or not all(_id(r) for r in to) or not _id(by):
            omitted["malformed"] += 1  # whom it was for is unknown: never shown
            continue
        visible_as = "team" if "*" in to else "addressed" if mid in to else "authored" if by == mid else None
        if not visible_as:
            omitted["not_visible"] += 1
            continue
        if by in ambiguous or (by == "board" and "board" in named):
            # a repeated roster id, or the legacy system sentinel when the roster also names "board": unknowable
            omitted["ambiguous_actor"] += 1
            continue
        kind = event.get("kind")
        if type(kind) is not str or kind not in EVENT_KINDS:
            omitted["unknown_kind"] += 1
            continue
        author, required, optional = EVENT_KINDS[kind]
        board_made = by == "board"
        if (author == BOARD) != board_made or (not board_made and by not in kinds):
            omitted["malformed"] += 1  # an unknown or unexpected actor
            continue
        raw_refs, ok = {}, True
        for space in required + optional:
            value = event.get(space, "")
            if value == "" and space in optional:
                continue
            if not _id(value):
                ok = False
                break
            raw_refs[space] = value
        if not ok:
            omitted["malformed"] += 1
            continue
        actor = "board" if board_made else actors.get(by) or actors.setdefault(by, label(kinds[by], by))
        refs = {space: label(space, raw_refs[space]) for space in REF_ORDER if space in raw_refs}
        out.append({"index": len(out) + 1, "kind": kind, "actor": {"ref": actor, "kind": "board" if board_made else kinds[by]},
                    "visible_as": visible_as, "refs": refs, "elapsed_s": None})
        times.append(_time(event.get("at")))

    reference = next((t for t in times if t is not None), None)
    for row, at in zip(out, times):
        if at is not None and reference is not None and abs(at - reference) <= MAX_ELAPSED:
            row["elapsed_s"] = round(at - reference, 3)

    first, last = (seqs[0], seqs[-1]) if seqs else (None, None)
    dropped = (first - 1) if seqs else head
    within = (last - first + 1 - len(seqs)) if seqs else 0
    after = (head - last) if seqs else 0
    history = "empty" if head == 0 else "prefix_dropped" if dropped else "no_prefix_dropped"
    return {"schema": SCHEMA, "kind": KIND, "status": "available", "unavailable_reason": None,
            "viewer": {"ref": "you", "kind": kinds[mid]}, "visibility": VISIBILITY, "events": out,
            "time": {"unit": "seconds", "reference": "first_projected_event_with_a_time" if reference is not None else None},
            "coverage": {"complete_history": False, "retained_limit": teamboard.MAX_EVENTS, "history": history,
                         "board_seq": head, "retained": len(seqs), "contiguous": not (within or after),
                         "dropped_before_window": dropped,
                         "missing_within_window": within, "missing_after_window": after,
                         "projected": len(out), "omitted": omitted, "projected_kinds": sorted(EVENT_KINDS),
                         "limitations": list(LIMITATIONS)}}
