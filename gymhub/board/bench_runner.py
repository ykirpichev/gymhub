"""Free agent practice, opt-in Arena scores and the owner's optional live model runs."""

import hashlib
import json
import secrets
import time
from contextlib import ExitStack
from typing import Annotated, Literal

import httpx
from fastapi import HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, Field
from starlette.background import BackgroundTask

from gymhub import agent_bench as bench
from gymhub.board import planner


class Trial(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    seed: int = Field(ge=1, le=999999)


class Practice(Trial):
    task: Literal["flash", "scale", "canary", "beacon", "reward", "dispatch", "buzzer", "forecast", "prefix"]
    commands: list[Annotated[str, Field(max_length=180)]] = Field(
        max_length=max(m["limit"] for m in bench.MISSIONS.values()) + bench.LAB_EXTRA_TURNS)


def practice(body: Practice):
    if len(body.commands) > bench.practice_limit(body.task, body.commands):
        raise HTTPException(422, "Too many commands for this trial.")
    try:
        return bench.practice(body.task, body.seed, body.commands)
    except ValueError as exc:
        raise HTTPException(422, "This trial already ended.") from exc


ArenaTask = Literal["flash", "scale", "canary", "beacon", "reward", "dispatch"]


class Entry(Practice):
    task: ArenaTask
    seed: int = Field(ge=1, le=3)


def standings(store, uid, task, seed):
    """Group equal scores so even the full table discloses no member identifiers."""
    return case_standings(store, uid, f"{bench.VERSION}:{task}:{seed}")


def case_standings(store, uid, case):
    groups = {}
    for _, row in store.where("arena_scores", "case", case):
        group = groups.setdefault(row["score"], {"score": row["score"], "count": 0, "mine": False})
        group["count"] += 1
        if row["uid"] == uid:
            group["mine"] = True
    return {"groups": [groups[key] for key in sorted(groups, reverse=True)]}


def enter(store, uid, body: Entry):
    """Replay commands with the same scorer as practice. Keep only the best score per case."""
    result = practice(body)["result"]
    if not result:
        raise HTTPException(422, "Finish the trial before entering Arena.")
    case = f"{bench.VERSION}:{body.task}:{body.seed}"

    return _enter(store, uid, case, result["score"])


def _enter(store, uid, case, score):
    def best(old):
        return {"case": case, "uid": uid, "score": max((old or {}).get("score", 0), score)}

    store.transact("arena_scores", f"{case}:{uid}", best)
    return case_standings(store, uid, case)


ReviewTask = Literal["buzzer", "forecast", "prefix"]
HumanMode = Literal["solo", "pair", "team"]


class Review(Trial):
    task: ReviewTask
    mode: Literal["solo", "pair", "team", "agent"]
    commands: list[Annotated[str, Field(max_length=50)]] = Field(max_length=16)


class ArenaReview(Review):
    mode: HumanMode
    seed: int = Field(ge=1, le=3)


class ReviewTurn(ArenaReview):
    receipt: str | None = Field(default=None, pattern=r"^[0-9a-f]{48}$")


class ReviewEntry(ArenaReview):
    receipt: str = Field(pattern=r"^[0-9a-f]{48}$")


def review(body):
    try:
        return bench.collaboration(body.task, body.seed, body.mode, body.commands)
    except ValueError as exc:
        raise HTTPException(422, "That action is unavailable for this review.") from exc


def review_case(task, seed, mode):
    # Keep legacy, unreceipted entries out of the board-checked standings.
    return f"turns-1:{bench.COLLAB_VERSION}:{task}:{seed}:{mode}"


def _fingerprint(commands):
    return hashlib.sha256(json.dumps(commands, separators=(",", ":")).encode()).hexdigest()


def review_turn(store, uid, body):
    """One head per account and case. A retry cannot spend a second turn or branch the run."""
    case = review_case(body.task, body.seed, body.mode)
    key = f"{case}:{uid}"
    outcome = review(body)
    at = time.time()
    fingerprint = _fingerprint(body.commands)
    token = secrets.token_hex(24)

    def advance(head):
        if body.receipt is None:
            if body.commands:
                raise HTTPException(422, "Start with an empty review.")
            return {"uid": uid, "case": case, "started": at, "updated": at, "receipt": token,
                    "turns": 0, "fingerprint": fingerprint, "complete": False}
        if head and head["uid"] == uid and head["case"] == case:
            # Resume an exact state or recover an identical write whose reply was lost.
            if head["fingerprint"] == fingerprint and body.receipt in (head["receipt"], head.get("previous")):
                return head
            if (not head["complete"] and body.receipt == head["receipt"]
                    and len(body.commands) == head["turns"] + 1
                    and _fingerprint(body.commands[:-1]) == head["fingerprint"]):
                return {**head, "updated": at, "previous": head["receipt"], "receipt": token,
                        "turns": len(body.commands), "fingerprint": fingerprint,
                        "complete": outcome["result"] is not None}
        raise HTTPException(409, "Another turn or restart replaced this attempt. Reload or start over.")

    head = store.transact("review_attempts", key, advance)
    return {**outcome, "receipt": head["receipt"], "elapsed": max(0, round(head["updated"] - head["started"]))}


def enter_review(store, uid, body):
    case = review_case(body.task, body.seed, body.mode)
    head = store.get("review_attempts", f"{case}:{uid}")
    if (not head or not head["complete"] or head["uid"] != uid or head["case"] != case
            or head["receipt"] != body.receipt or head["fingerprint"] != _fingerprint(body.commands)):
        raise HTTPException(409, "Enter a completed, current Arena attempt.")
    result = review(body)["result"]
    if not result:
        raise HTTPException(422, "Complete the release review first.")
    return _enter(store, uid, case, result["score"])


class Advice(Review):
    mode: Literal["pair", "team"]
    role: str = Field(max_length=12)
    confirm_paid: Literal[True]


def advice(request, body, store, user):
    """Ask for one bounded recommendation. Never execute a model's text as a command."""
    current = review(body)
    role = body.role
    if current["team"]["owner"].get(role) not in {"iris", "theo"} or current["result"]:
        raise HTTPException(422, "Select an assigned agent on an active review.")
    allowed = [cmd for cmd in current["actions"] if cmd == f"probe {role}" or cmd.startswith(f"revise {role} ")]
    brief = {"requirement": current["team"]["contract"], "role": role,
             "choices": bench.MISSIONS[body.task]["choices"][role], "patch": current["team"]["patches"][role],
             "history": [e["observation"] for e in current["trace"] if e["role"] in (role, None)],
             "allowed": allowed}
    messages = [{"role": "system", "content": "Review your patch. Reproduce a failure before revising. "
                 "Reply with one exact allowed command on the first line and no other text."},
                {"role": "user", "content": json.dumps(brief)}]
    with planner.connection(request, store, user) as config:
        try:
            response = httpx.post(planner.UPSTREAM, trust_env=False, timeout=75,
                                  headers={"Authorization": "Bearer " + planner.token(config)},
                                  json={"model": config["endpoint"], "messages": messages,
                                        "max_tokens": bench.MAX_OUTPUT, "temperature": 0})
            response.raise_for_status()
            output, tokens = bench.parse_completion(response.json())
            action = output.strip().splitlines()[0].strip()
            if action not in allowed:
                raise ValueError
        except (ValueError, KeyError, TypeError, AttributeError, IndexError, OSError, httpx.HTTPError):
            raise HTTPException(502, "No valid recommendation returned. No turn used. Provider charges may apply.") from None
    return {"action": action, "model": planner.MODEL, "tokens": tokens if type(tokens) is int else None}


class Run(Trial):
    task: ArenaTask
    guidance: str = Field(default="", max_length=500)
    confirm_paid: Literal[True]


def run(request, body, store, user):
    episode = bench.Episode(body.task, body.seed, body.guidance)
    with ExitStack() as stack:
        config = stack.enter_context(planner.connection(request, store, user))
        headers = {"Authorization": "Bearer " + planner.token(config)}
        resources = stack.pop_all()

    async def stream():
        started = time.monotonic()
        tokens = 0
        try:
            async with httpx.AsyncClient(trust_env=False, timeout=httpx.Timeout(75, connect=10)) as client:
                while not episode.done:
                    if await request.is_disconnected():
                        return
                    if time.monotonic() - started > 240:
                        raise TimeoutError
                    payload = {"model": config["endpoint"], "messages": episode.messages(),
                               "max_tokens": bench.MAX_OUTPUT, "temperature": 0}
                    reply = await client.post(planner.UPSTREAM, json=payload, headers=headers)
                    reply.raise_for_status()
                    output, count = bench.parse_completion(reply.json())
                    tokens = tokens + count if tokens is not None and isinstance(count, int) else None
                    yield json.dumps({"step": episode.step(output)}) + "\n"
                result = episode.report(planner.MODEL, time.monotonic() - started, tokens)
                yield json.dumps({"result": result}) + "\n"
        except (ValueError, TypeError, AttributeError, KeyError, IndexError, OSError, httpx.HTTPError):
            yield json.dumps({"error": "The provider stopped responding. This trial is incomplete."}) + "\n"
        finally:
            resources.close()

    return StreamingResponse(stream(), media_type="application/x-ndjson", background=BackgroundTask(resources.close),
                             headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})
