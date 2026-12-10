"""Board-internal registration control for one Arena pricing profile.

`benchmark_profile_controls/{profile_id}` lists, in one bounded document, every job that may ever be
authorized under the profile. `close_registration` closes registration: from its commit `register`
refuses, so the closed record's `members` are final. That is all closing means. It is not profile
revocation: it fences no launch, and jobs registered (or already authorized) before the close still
need the later launch fence and revocation sweep. Membership grants no launch authority, and nothing
here permits, launches, deletes, compacts, reopens or removes a member.

`operator_id` and `at` are trusted inputs (the authenticated principal or `board`, and the board's own
clock), never request fields. Every transaction callback reads only its own document and its
precomputed arguments, so SDK retries and delayed calls are safe. Idempotent outcomes (a member
replay, a later close, a tombstone) leave the stored document unwritten.
"""

from __future__ import annotations

from . import contracts as c, pricing as p, pricing_registry as registry
from .completion import JOB_ID
from .editions import Conflict

CONTROLS = "benchmark_profile_controls"
KIND = "benchmark_profile_control"
TOMBSTONE = "benchmark_profile_control_tombstone"
MAX_MEMBERS = 1024
REASONS = ("expired", "retired", "revoked")


class RegistrationClosed(Conflict):
    """The control is closed or a permanent tombstone; no member can ever be added."""


class _Settled(Exception):
    """Ends a transaction without writing and hands back the stored, validated control."""

    def __init__(self, value):
        super().__init__("settled")
        self.value = value


def _profile_id(value):
    c._match(registry.PROFILE_ID, value, "profile ID")
    return value


def _closure(value):
    c._keys(value, "reason at operator_id", "control closure")
    if value["reason"] not in REASONS:
        raise c.ContractError("control closure: unknown reason")
    p._bound(value["at"], 0, p.MAX_INT, "close time")
    p._opaque(value["operator_id"], "operator ID")
    return value


def control(value, profile_id: str) -> dict:
    """Strictly validate and copy a stored control (or its permanent tombstone) for `profile_id`.

    Unknown or missing fields, a different profile ID, unsorted, duplicate, malformed or more than
    MAX_MEMBERS job IDs, malformed closure data, floats, bools and records over 256 KiB all refuse.
    """
    try:
        value = p._copy(value)
    except (TypeError, ValueError) as exc:  # custom objects, NaN and the like
        raise c.ContractError("profile control: unsupported value") from exc
    if type(value.get("schema")) is not int or value["schema"] != 1:
        raise c.ContractError("profile control: expected schema 1")
    if value.get("kind") == TOMBSTONE:
        c._keys(value, "schema kind profile_id", "control tombstone")
    else:
        c._keys(value, "schema kind profile_id members closed", "profile control")
        if value["kind"] != KIND:
            raise c.ContractError("profile control: unknown kind")
        members = value["members"]
        if type(members) is not list or len(members) > MAX_MEMBERS:
            raise c.ContractError("profile control: members must be a list of at most 1024 job IDs")
        for identity in members:
            c._match(JOB_ID, identity, "member job ID")
        if members != sorted(set(members)):
            raise c.ContractError("profile control: members must be sorted and distinct")
        if value["closed"] is not None:
            _closure(value["closed"])
    if value["profile_id"] != _profile_id(profile_id):
        raise c.ContractError("profile control: stored for a different profile")
    return value


def _transact(store, profile_id, decide):
    """Run `decide(validated or None)` on the control. It returns a new document to write or raises
    `_Settled` to keep the stored one; corrupt or unknown stored data refuses without writing."""
    def callback(current):
        return decide(None if current is None else control(current, profile_id))
    try:
        return p._copy(store.transact(CONTROLS, profile_id, callback))
    except _Settled as settled:
        return p._copy(settled.value)


def register(store, profile_id: str, job_id: str) -> dict:
    """Add `job_id` to the open control of a published profile and return the control.

    Pre-reads the profile strictly (bounded: the profile, its two evidence records and two approvals;
    a missing, tombstoned or inconsistent profile refuses). Being a member confers no authority.
    Closed or tombstoned → `RegistrationClosed`, even for an existing member; existing member →
    returned unchanged (also at capacity); full → `Conflict`.
    """
    _profile_id(profile_id)
    c._match(JOB_ID, job_id, "job ID")
    registry.read_profile(store, profile_id)

    def decide(current):
        if current is None:
            return {"schema": 1, "kind": KIND, "profile_id": profile_id, "members": [job_id], "closed": None}
        if current["kind"] == TOMBSTONE or current["closed"] is not None:
            raise RegistrationClosed(f"{CONTROLS}/{profile_id} is closed to registration")
        if job_id in current["members"]:
            raise _Settled(current)
        if len(current["members"]) >= MAX_MEMBERS:
            raise Conflict(f"{CONTROLS}/{profile_id} is full; publish a new epoch")
        return {**current, "members": sorted([*current["members"], job_id])}

    return _transact(store, profile_id, decide)


def close_registration(store, profile_id: str, reason: str, *, operator_id: str, at: int) -> dict:
    """Close registration permanently and return the closed control (or its tombstone).

    Needs no profile: closing before publication creates a closed, empty control that blocks every
    later registration. The first close wins and freezes `members`; later valid calls return it.
    This is registration closure only; it does not revoke the profile or fence any launch.
    """
    _profile_id(profile_id)
    closed = _closure(p._copy({"reason": reason, "at": at, "operator_id": operator_id}))

    def decide(current):
        if current is None:
            return {"schema": 1, "kind": KIND, "profile_id": profile_id, "members": [], "closed": closed}
        if current["kind"] == TOMBSTONE or current["closed"] is not None:
            raise _Settled(current)
        return {**current, "closed": closed}

    return _transact(store, profile_id, decide)


def read_control(store, profile_id: str) -> dict | None:
    """Strictly read the control: None when absent (open, no members), else the validated control
    or its permanent tombstone (closed forever). Corrupt or unknown data refuses."""
    stored = store.get(CONTROLS, _profile_id(profile_id))
    return None if stored is None else control(stored, profile_id)
