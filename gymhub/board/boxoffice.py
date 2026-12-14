"""A low-stakes weekly simulation. The board owns the case, action sequence and cutoff."""
from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone
from typing import Annotated, Literal

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field

from gymhub import boxoffice as game

COLLECTION = "boxoffice_entries"
CASES = "boxoffice_cases"
Mode = Literal["solo", "pair", "team"]
Command = Annotated[str, Field(min_length=1, max_length=25)]


class Practice(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    seed: int = Field(ge=1, le=999999)
    mode: Literal["solo", "pair", "team", "agent"]
    commands: list[Command] = Field(max_length=game.LIMIT)


class Decision(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    edition: str = Field(max_length=50)
    mode: Mode
    turn: int = Field(ge=0, le=game.LIMIT)
    command: Command


def practice(body):
    try:
        return game.practice(body.seed, body.mode, body.commands)
    except ValueError as exc:
        raise HTTPException(422, "That decision is unavailable.") from exc


def now():
    return datetime.now(timezone.utc)


def edition(previous=False):
    at = now()
    monday = (at - timedelta(days=at.weekday() + 7 * int(previous))).replace(hour=0, minute=0, second=0, microsecond=0)
    key = f"{game.VERSION}-{monday.date()}"
    return dict(id=key, opens=monday.isoformat(), closes=(monday + timedelta(days=7)).isoformat(),
                closed=previous)


def _state(doc, case, closed=False):
    if closed:
        return game.practice(case["seed"], doc["mode"], doc["commands"])
    # Hold back both the case and the counterfactual solutions until the round closes.
    state = game.replay(case["seed"], doc["mode"], doc["commands"]).snapshot()
    del state["seed"]
    return state


def board(store, uid, previous=False):
    week = edition(previous)
    case = store.get(CASES, week["id"])
    if case:
        week["commitment"] = game.commitment(week["id"], case["seed"])
        if previous:
            week["seed"] = case["seed"]
    mine = None
    groups = {mode: {} for mode in game.MODES}
    starts = {mode: 0 for mode in game.MODES}
    for _, doc in (store.where(COLLECTION, "edition", week["id"]) if case else []):
        own = doc["uid"] == uid
        if own:
            mine = _state(doc, case, previous)
        mode = doc["mode"]
        starts[mode] += 1
        if doc["points"] is None and not previous:
            continue
        points = doc["points"] or 0
        row = groups[mode].setdefault(points, {"points": points, "count": 0, "mine": False})
        row["count"] += 1
        row["mine"] |= own
    return dict(edition=week, mine=mine, starts=starts,
                standings={m: [g[p] for p in sorted(g, reverse=True)] for m, g in groups.items()})


def decide(store, uid, body):
    week = edition()
    conflict = "This run changed or closed. Reload to see the current standings."
    if week["id"] != body.edition:
        raise HTTPException(409, conflict)
    case = store.get(CASES, week["id"])
    if not case:
        if body.command != "enter" or body.turn != 0:
            raise HTTPException(409, "Join this week's challenge first.")
        case = store.transact(CASES, week["id"], lambda existing: existing or {"seed": secrets.token_hex(16)})

    def update(doc):
        if edition()["id"] != week["id"]:
            raise HTTPException(409, conflict)
        if doc and (doc["mode"] != body.mode or doc["uid"] != uid):
            raise HTTPException(409, "You already entered this week in another mode.")
        if body.command == "enter" and body.turn == 0:
            return doc or {"uid": uid, "edition": body.edition, "mode": body.mode,
                           "commands": [], "points": None}
        if not doc:
            raise HTTPException(409, "Join this week's challenge first.")
        commands = doc["commands"]
        if len(commands) == body.turn + 1 and commands[-1] == body.command:
            return doc  # Lost response. A repeated request cannot create an extra turn.
        if len(commands) != body.turn or doc["points"] is not None:
            raise HTTPException(409, conflict)
        commands = [*commands, body.command]
        try:
            sale = game.replay(case["seed"], body.mode, commands)
        except ValueError as exc:
            raise HTTPException(422, "That decision is unavailable.") from exc
        return {**doc, "commands": commands, "points": sale.snapshot()["points"] if sale.done else None}

    doc = store.transact(COLLECTION, f"{week['id']}:{uid}", update)
    return _state(doc, case)
