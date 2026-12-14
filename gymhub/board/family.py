"""Opt-in, single-viewer snapshots. Both accounts must have course access."""

import hashlib
import hmac
import secrets
import time
from typing import Annotated

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field

# Only rounds with the seven-topic, 20-question and eight-task snapshot schema.
COURSES = frozenset({"usaaio-round-1", "usaaio-round-2"})
Count = Annotated[int, Field(ge=0, le=500)]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Topic(Strict):
    attempted: Count
    solved: Count


class Mock(Strict):
    questions: int = Field(ge=0, le=20)
    coding: int = Field(ge=0, le=8)


class Snapshot(Strict):
    days: int = Field(ge=0, le=7)
    topics: list[Topic] = Field(min_length=7, max_length=7)
    mocks: list[Mock] = Field(max_length=5)


class Viewer(Strict):
    code: str = Field(pattern=r"^[a-f0-9]{32}$")


class Share(Viewer):
    snapshot: Snapshot


class Link(Strict):
    token: str = Field(pattern=r"^[a-f0-9]{64}$")


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def check(gym):
    if gym not in COURSES:
        raise HTTPException(404, "Sharing unavailable.")


def key(gym, user):
    check(gym)
    return digest(gym + "/" + user.uid)


def make_code(store, gym, user):
    code = secrets.token_hex(16)
    store.set("round_viewers", key(gym, user), {
        "uid": user.uid, "gym": gym, "hash": digest(code), "until": time.time() + 1800})
    return {"code": code}


def viewer(store, gym, body, user):
    check(gym)
    for _, row in store.where("round_viewers", "hash", digest(body.code)):
        account = store.get("users", row["uid"]) or {}
        if (row["gym"] == gym and row["until"] > time.time() and row["uid"] != user.uid
                and account.get("status") == "active"):
            return row["uid"], account.get("name") or "Viewer"
    raise HTTPException(404, "Ask the viewer for a fresh code from their own account.")


def share(store, gym, body, user):
    uid, _ = viewer(store, gym, body, user)
    snapshot = body.snapshot
    if (any(t.solved > t.attempted for t in snapshot.topics)
            or not 0 < sum(t.attempted for t in snapshot.topics) <= 500):
        raise HTTPException(400, "Complete a graded activity before sharing.")
    token = secrets.token_hex(32)
    until = time.time() + 7 * 86400
    store.set("round_shares", key(gym, user), {
        "uid": user.uid, "gym": gym, "viewer": digest(uid), "token_hash": digest(token),
        "until": until, "snapshot": snapshot.model_dump()})
    return {"token": token, "until": until}


def read(store, gym, body, user, require_gym):
    from gymhub.board.auth import User

    check(gym)
    for _, row in store.where("round_shares", "token_hash", digest(body.token)):
        owner = store.get("users", row["uid"]) or {}
        target = store.get("users", user.uid) or {}
        if (row["gym"] != gym or row["until"] <= time.time() or owner.get("status") != "active"
                or target.get("status") != "active" or not hmac.compare_digest(row["viewer"], digest(user.uid))):
            break
        require_gym(User(uid=row["uid"], email=owner["email"], role=owner.get("role", "member")), gym)
        return {"until": row["until"], "snapshot": Snapshot.model_validate(row["snapshot"]).model_dump()}
    raise HTTPException(404, "This link is unavailable for this account.")
