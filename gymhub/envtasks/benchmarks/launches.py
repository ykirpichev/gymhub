"""Board-internal Arena launch record `benchmark_launches/{job_id}`; no route, provider or enablement.

Implements the launch record of docs/design/arena/execution-authorization.md: the frozen
authorization, the single permit (provider create), the single start decision, the launch fence and
(for now only) the `never_permitted` stop. It is the only linearization point for create and start:
every transition is one `Store.transact` on this document whose callback reads only that document and
precomputed arguments (no other document, clock or provider), so SDK retries and delayed calls are safe.

    authorize     pre-reads, then writes the frozen authorization (job_id in the profile's control)
    permit        the single provider-create permit; create_by = min(S, issued_at + 300)
    begin         the single start decision {lease_id, started_at}; worker and grant checked first
    fence         first fence wins, records whether a permit/start existed; unpermitted -> stopped
    revoke_fence  the revocation sweep's per-job step; a record bound to another profile is a no-op
    read          strict read; launch_request builds the only provider request, from the record alone

Pre-read inputs are of two kinds. Safety inputs may justify a decision: the profile, its evidence,
approvals and deployment descriptor (immutable, content-addressed; a tombstone refuses), the task
manifest (content-addressed, rechecked against the job binding), the job's grant and binding
(immutable job bytes) and control membership (monotonic until compaction, which follows the sweep).
Advisory inputs only refuse early: job status, the live hold, the ledger fence and the verdict head.
They can go stale before the launch transaction commits; safety then rests on the launch fence, which
every cancelling path commits first (`launch_flow.cancel_session`), and on the clock checks below.

Replays (same profile, same launcher, same lease) return the saved record WITH ITS CURRENT FENCE, also
after S, expiry or cancellation: recovery, never authority. Callers must refuse to act on a returned
record whose `fence` is set. Conflicting inputs refuse. No stage is backdated: `permit` needs
`at >= authorized_at`, `begin` needs `at >= permit.issued_at`. Times are board-clock arguments.

`session_id` is null only on a placeholder created by `revoke_fence` (control members are job IDs);
it is filled by a later `fence` and must then map to the job ID. Tombstones
`{schema, kind: benchmark_launch_tombstone, job_id}` refuse authorize/permit/begin and make fence and
revoke_fence return without writing; nothing here writes, deletes or compacts to a tombstone.
"""

from __future__ import annotations

import re

from . import (budgets_v2 as v, completion as q, completion_v2 as w, contracts as c, persistence as ps,
               pricing as p, pricing_registry as registry, profile_controls as pc)
from .admission import _opaque
from .editions import Conflict

LAUNCHES = "benchmark_launches"
KIND = "benchmark_launch"
TOMBSTONE = "benchmark_launch_tombstone"
CREATE_WINDOW_SEC = p.CREATE_WINDOW_SEC
FENCE_REASONS = ("account_deleted", "cancelled", "expired", "finished", "operator", "profile_revoked",
                 "worker_revoked")
RECORD_KEYS = "schema kind job_id session_id profile_id authorization permit start fence stop due_at"
AUTHORIZATION_KEYS = ("grant_id window_id start_by deadline hold_id resource_id worker_id destination_id "
                      "deployment_digest profile_id envelope_micro_usd not_after create_deadline_sec "
                      "authorized_at spec")
WINDOW_ID = re.compile(r"bw_[0-9a-f]{64}\Z")
CONTRACT_FLAGS = ("create_deadline", "inventory_by_name", "absolute_expiry")


class Fenced(Conflict):
    """The launch record is fenced (or a tombstone): no authorization, permit or start can commit."""


class _Settled(Exception):
    """Ends a transaction without writing and hands back the stored, validated record."""

    def __init__(self, value):
        super().__init__("settled")
        self.value = value


def _time(value, field="board time"):
    return p._bound(value, 0, p.MAX_INT, field)


def _job_id(value):
    c._match(q.JOB_ID, value, "job ID")
    return value


def _authorization(value, ids):
    c._keys(value, AUTHORIZATION_KEYS, "launch authorization")
    c._match(c.SHA256, value["grant_id"], "grant ID")
    c._match(WINDOW_ID, value["window_id"], "window ID")
    c._match(registry.PROFILE_ID, value["profile_id"], "profile ID")
    if value["hold_id"] != ids["hold_id"] or value["resource_id"] != ids["resource"]:
        raise c.ContractError("authorization is not bound to the session's hold and resource")
    _opaque(value["worker_id"], "worker ID")
    for key in ("start_by", "deadline", "not_after", "authorized_at", "envelope_micro_usd"):
        _time(value[key], key)
    p._bound(value["create_deadline_sec"], 0, 1200, "create deadline")
    spec = p.launch_spec(value["spec"])
    if (spec["destination_id"], spec["deployment_digest"]) != (value["destination_id"], value["deployment_digest"]):
        raise c.ContractError("launch spec differs from the authorization")
    # VD + K <= not_after with K >= 0 (cleanup_sec may be 0), so VD may equal not_after.
    if not value["authorized_at"] < value["start_by"] < value["deadline"] <= value["not_after"]:
        raise c.ContractError("authorization times out of order")


def _never_permitted(at):
    return {"evidence": "never_permitted", "checked_at": at, "as_of": None, "inventory_digest": None}


def _stop(value, fence):
    """Only the never_permitted stop exists until confirm_stop: exact keys, typed fields, then binding."""
    c._keys(value, "evidence checked_at as_of inventory_digest", "launch stop")
    if type(value["evidence"]) is not str or value["evidence"] != "never_permitted":
        raise c.ContractError("only never_permitted stop is supported")
    _time(value["checked_at"], "stop time")
    if value["as_of"] is not None or value["inventory_digest"] is not None:
        raise c.ContractError("a never_permitted stop has no inventory")
    if fence is None or fence["permitted"] or value["checked_at"] != fence["at"]:
        raise c.ContractError("a never_permitted stop must be written by its unpermitted fence")


def _record(value):
    session, auth, permit, start, fence, stop = (value[key] for key in (
        "session_id", "authorization", "permit", "start", "fence", "stop"))
    ids = None
    if session is not None:
        ids = v.verification_identity(session)
        if ids["job_id"] != value["job_id"]:
            raise c.ContractError("launch record session does not derive its job ID")
    if value["profile_id"] is not None:
        c._match(registry.PROFILE_ID, value["profile_id"], "profile ID")
    if auth is not None:
        if ids is None:
            raise c.ContractError("authorization needs its session")
        _authorization(auth, ids)  # shape and types first, then the binding
        if value["profile_id"] != auth["profile_id"]:
            raise c.ContractError("authorization differs from the bound profile")
    if permit is not None:
        c._keys(permit, "launcher_id issued_at create_by", "launch permit")
        _opaque(permit["launcher_id"], "launcher ID")
        _time(permit["issued_at"], "permit time")
        _time(permit["create_by"], "create deadline")
        if (auth is None or not auth["authorized_at"] <= permit["issued_at"] < min(auth["start_by"], auth["not_after"])
                or permit["create_by"] != min(auth["start_by"], permit["issued_at"] + CREATE_WINDOW_SEC)):
            raise c.ContractError("permit is not bound to its authorization")
    if start is not None:
        c._keys(start, "lease_id started_at", "launch start")
        _opaque(start["lease_id"], "lease ID")
        _time(start["started_at"], "start time")
        if permit is None or not permit["issued_at"] <= start["started_at"] < auth["start_by"]:
            raise c.ContractError("start is not bound to its permit")
    if fence is not None:
        c._keys(fence, "reason at permitted started", "launch fence")
        if type(fence["reason"]) is not str or fence["reason"] not in FENCE_REASONS:
            raise c.ContractError("unknown launch fence reason")
        _time(fence["at"], "fence time")
        if fence["permitted"] is not (permit is not None) or fence["started"] is not (start is not None):
            raise c.ContractError("fence does not record the permit and start it closed over")
    elif auth is None:
        raise c.ContractError("an unfenced launch record needs its session and authorization")
    if stop is not None:  # confirm_stop (inventory_complete) is a later slice: fail closed on it
        _stop(stop, fence)
    elif fence is not None and not fence["permitted"]:
        raise c.ContractError("an unpermitted fence must record never_permitted")
    due = value["due_at"]
    if stop is not None:
        expected = due is None
    elif fence is not None:
        expected = type(due) is int and fence["at"] <= due <= p.MAX_INT
    else:
        expected = due == (auth["deadline"] if permit is not None else auth["start_by"]) and type(due) is int
    if not expected:
        raise c.ContractError("launch due time is inconsistent")


def launch(value, job_id: str) -> dict:
    """Strictly validate and copy a stored launch record (or its tombstone) for `job_id`."""
    _job_id(job_id)
    try:
        value = p._copy(value)
    except (TypeError, ValueError) as exc:  # custom objects, NaN and the like
        raise c.ContractError("launch record: unsupported value") from exc
    if type(value.get("schema")) is not int or value["schema"] != 1:
        raise c.ContractError("launch record: expected schema 1")
    if value.get("kind") == TOMBSTONE:
        c._keys(value, "schema kind job_id", "launch tombstone")
    else:
        c._keys(value, RECORD_KEYS, "launch record")
        if value["kind"] != KIND:
            raise c.ContractError("launch record: unknown kind")
        _record(value)
    if value["job_id"] != job_id:
        raise c.ContractError("launch record: stored for a different job")
    return value


def _transact(store, job_id, decide):
    """Run `decide(validated or None)`; it returns a record to write (validated here, inside the
    pure callback) or raises `_Settled` to keep the stored one. Corrupt data refuses unwritten."""
    def callback(current):
        return launch(decide(None if current is None else launch(current, job_id)), job_id)
    try:
        return p._copy(store.transact(LAUNCHES, job_id, callback))
    except _Settled as settled:
        return p._copy(settled.value)


def read(store, job_id: str) -> dict | None:
    """The validated launch record, its tombstone, or None. Corrupt or unknown data refuses."""
    stored = store.get(LAUNCHES, _job_id(job_id))
    return None if stored is None else launch(stored, job_id)


def check_profile(profile, descriptor, manifest, *, queue_sec, verify_sec, grant_micro_usd, deadline, at):
    """Pure: the frozen spec, E and create deadline if `profile` may authorize this task at `at`.

    Refuses on any task mismatch (`pricing.match_task`), a destination the grant could not carry, any
    false contract flag, `at` outside
    `[valid_from, not_after)`, `VD + cleanup_sec > not_after`, a `verify_sec` other than the
    manifest's, or `E > H`."""
    profile = p.profile(profile)
    spec = p.match_task(profile, manifest, descriptor)
    _opaque(profile["destination_id"], "profile destination (must also be a valid grant destination)")
    contract = profile["contract"]
    if any(contract[flag] is not True for flag in CONTRACT_FLAGS):
        raise c.ContractError("the profile's provider contract is not complete")
    if verify_sec != c.task_manifest(manifest)["environment"]["limits"]["verify_sec"]:
        raise c.ContractError("verify_sec differs from the task manifest")
    if not profile["valid_from"] <= _time(at) < profile["not_after"]:
        raise Conflict("the profile is not valid at this board time")
    if p._bound(_time(deadline, "deadline") + profile["headroom"]["cleanup_sec"], 0, p.MAX_INT, "VD + K") > profile["not_after"]:
        raise Conflict("the verification window and cleanup outlive the profile")
    reserve = p.reservation(profile, queue_sec=queue_sec, verify_sec=verify_sec, grant_micro_usd=grant_micro_usd)
    return {"spec": spec, "envelope_micro_usd": reserve["envelope_micro_usd"],
            "create_deadline_sec": contract["clock_skew_sec"] + contract["visibility_sec"]}


def _plan(store, session_id, profile_id, at):
    """Pre-reads for a fresh authorization (see the module docstring for safety vs advisory)."""
    ids = v.verification_identity(session_id)
    job = w._snapshot(store, session_id)
    if job is None or job["status"] != "benchmark_queued" or job["lease"] is not None or job["cancel"]:
        raise Conflict("authorization needs the session's queued verification job")  # advisory
    binding, grant = job["binding"], job["grant"]
    source = w._source(store, binding["ledger_id"], binding["reservation_id"])
    w._bound(job, source)
    w._runnable(source, at)  # advisory: no verdict, unfenced ledger, live hold
    manifest = ps._context_v2(store, binding["ledger_id"], binding["reservation_id"])[3]
    if (c.task_id(manifest) != binding["task_version_id"]
            or c.digest(manifest["verifier"]) != binding["verifier_digest"]):
        raise c.ContractError("task manifest differs from the job binding")
    profile = registry.read_profile(store, profile_id)
    descriptor = registry.read_deployment(store, profile["deployment_digest"])
    span = binding["window"]
    checked = check_profile(profile, descriptor, manifest, queue_sec=span["queue_sec"],
                            verify_sec=binding["verify_sec"], grant_micro_usd=span["grant_micro_usd"],
                            deadline=span["deadline"], at=at)
    if (grant["deployment_digest"], grant["destination_id"]) != (profile["deployment_digest"], profile["destination_id"]):
        raise c.ContractError("the grant's deployment or destination differs from the profile")
    if not grant["issued_at"] <= at < grant["start_by"]:
        raise Conflict("authorization must follow the grant and precede S")
    control = pc.read_control(store, profile_id)
    if (control is None or control["kind"] == pc.TOMBSTONE or control["closed"] is not None
            or ids["job_id"] not in control["members"]):
        raise Conflict("the job is not registered under an open profile control")
    return {"grant_id": grant["id"], "window_id": span["window_id"], "start_by": span["start_by"],
            "deadline": span["deadline"], "hold_id": ids["hold_id"], "resource_id": ids["resource"],
            "worker_id": grant["worker_id"], "destination_id": grant["destination_id"],
            "deployment_digest": grant["deployment_digest"], "profile_id": profile_id,
            "envelope_micro_usd": checked["envelope_micro_usd"], "not_after": profile["not_after"],
            "create_deadline_sec": checked["create_deadline_sec"], "authorized_at": at, "spec": checked["spec"]}


def authorize(store, session_id: str, profile_id: str, *, at: int) -> dict:
    """Freeze the session's authorization under `profile_id` and return the record.

    If the record already holds an authorization, no pre-read is made: the same profile returns the
    saved record with its current fence (also after S, cancellation or expiry), another profile
    refuses. Otherwise the pre-reads of `_plan` run and the transaction refuses a tombstone, a fence,
    a record bound to another profile and `at >= S`."""
    ids = v.verification_identity(session_id)
    c._match(registry.PROFILE_ID, profile_id, "profile ID")
    _time(at)
    saved = read(store, ids["job_id"])
    replay = saved is not None and saved["kind"] == KIND and saved["authorization"] is not None
    plan = None if replay else _plan(store, session_id, profile_id, at)

    def decide(current):
        if current is not None and current["kind"] == TOMBSTONE:
            raise Fenced("launch record is a tombstone")
        if current is not None and current["authorization"] is not None:
            if current["profile_id"] != profile_id:
                raise Conflict("launch record is bound to another profile")
            if plan is not None and {**current["authorization"], "authorized_at": at} != plan:
                raise Conflict("stored authorization differs from the re-derived one")
            raise _Settled(current)
        if current is not None and current["fence"] is not None:
            raise Fenced("launch record is fenced")
        if plan is None:  # unreachable: an authorization is never removed
            raise Conflict("launch authorization disappeared")
        if current is not None and current["profile_id"] not in (None, profile_id):
            raise Conflict("launch record is bound to another profile")
        if at >= plan["start_by"]:
            raise Conflict("verification start allowance has passed")
        return {"schema": 1, "kind": KIND, "job_id": ids["job_id"], "session_id": session_id,
                "profile_id": profile_id, "authorization": plan, "permit": None, "start": None,
                "fence": None, "stop": None, "due_at": plan["start_by"]}

    return _transact(store, ids["job_id"], decide)


def _live_record(current, what):
    if current is None:
        raise Conflict(f"{what} needs an authorized launch record")
    if current["kind"] == TOMBSTONE:
        raise Fenced("launch record is a tombstone")
    return current


def permit(store, job_id: str, *, launcher_id: str, at: int) -> dict:
    """The single provider-create permit. Same launcher -> the saved record with its current fence
    (a lost response; not permission to call the provider again unless unfenced and before create_by)."""
    _job_id(job_id)
    _opaque(launcher_id, "launcher ID")
    _time(at)

    def decide(current):
        current = _live_record(current, "a permit")
        auth, saved = current["authorization"], current["permit"]
        if saved is not None:
            if saved["launcher_id"] != launcher_id:
                raise Conflict("the launch is already permitted to another launcher")
            raise _Settled(current)
        if current["fence"] is not None:
            raise Fenced("launch record is fenced")
        if at < auth["authorized_at"]:
            raise Conflict("board time precedes the authorization")
        if at >= auth["start_by"] or at >= auth["not_after"]:
            raise Conflict("start allowance or profile validity has passed")
        return {**current, "due_at": auth["deadline"],
                "permit": {"launcher_id": launcher_id, "issued_at": at,
                           "create_by": min(auth["start_by"], at + CREATE_WINDOW_SEC)}}

    return _transact(store, job_id, decide)


def begin(store, job_id: str, *, worker_id: str, grant_id: str, lease_id: str, at: int) -> dict:
    """The single start decision. Worker and grant are checked against the authorization before
    anything else, so a wrong grant never consumes the decision. Same lease -> the saved record with
    its current fence; another lease refuses."""
    _job_id(job_id)
    _opaque(worker_id, "worker ID")
    c._match(c.SHA256, grant_id, "grant ID")
    _opaque(lease_id, "lease ID")
    _time(at)

    def decide(current):
        current = _live_record(current, "a start")
        auth, saved = current["authorization"], current["permit"]
        if auth is None:
            raise Fenced("launch record is fenced")
        if (worker_id, grant_id) != (auth["worker_id"], auth["grant_id"]):
            raise Conflict("worker or execution grant differs from the authorization")
        if current["start"] is not None:
            if current["start"]["lease_id"] != lease_id:
                raise Conflict("the launch already started under another lease")
            raise _Settled(current)
        if current["fence"] is not None:
            raise Fenced("launch record is fenced")
        if saved is None:
            raise Conflict("a start needs the launch permit")
        if at < saved["issued_at"]:
            raise Conflict("board time precedes the permit")
        if at >= auth["start_by"]:
            raise Conflict("verification start allowance has passed")
        return {**current, "start": {"lease_id": lease_id, "started_at": at}}

    return _transact(store, job_id, decide)


def _fence(current, reason, at):
    permitted = current["permit"] is not None
    return {**current, "fence": {"reason": reason, "at": at, "permitted": permitted,
                                 "started": current["start"] is not None},
            "stop": None if permitted else _never_permitted(at), "due_at": at if permitted else None}


def _placeholder(job_id, session_id, profile_id):
    return {"schema": 1, "kind": KIND, "job_id": job_id, "session_id": session_id, "profile_id": profile_id,
            "authorization": None, "permit": None, "start": None, "fence": None, "stop": None, "due_at": None}


def fence(store, session_id: str, reason: str, *, at: int) -> dict:
    """Close admission for the session's launch; needs only the session ID. Creates the record if
    absent. The first fence wins; later calls and a tombstone return the stored record. Fences an
    unpermitted launch as stopped (`never_permitted`); a permitted one stays stop pending."""
    job_id = v.verification_identity(session_id)["job_id"]
    if type(reason) is not str or reason not in FENCE_REASONS:
        raise c.ContractError("unknown launch fence reason")
    _time(at)

    def decide(current):
        if current is None:
            return _fence(_placeholder(job_id, session_id, None), reason, at)
        if current["kind"] == TOMBSTONE:
            raise _Settled(current)
        if current["fence"] is not None:
            if current["session_id"] is None:  # fill a revoke_fence placeholder once
                return {**current, "session_id": session_id}
            raise _Settled(current)
        return _fence(current, reason, at)

    return _transact(store, job_id, decide)


def revoke_fence(store, job_id: str, profile_id: str, *, at: int) -> dict:
    """The revocation sweep's step for one member of `profile_id`'s closed control.

    A record bound to another profile, already fenced, or a tombstone is returned unchanged (it can
    never hold a `profile_id` authorization later). Otherwise it is bound to `profile_id` and fenced
    (`profile_revoked`); an absent record becomes a fenced placeholder with a null session."""
    _job_id(job_id)
    c._match(registry.PROFILE_ID, profile_id, "profile ID")
    _time(at)

    def decide(current):
        if current is None:
            return _fence(_placeholder(job_id, None, profile_id), "profile_revoked", at)
        if (current["kind"] == TOMBSTONE or current["fence"] is not None
                or current["profile_id"] not in (None, profile_id)):
            raise _Settled(current)
        return _fence({**current, "profile_id": profile_id}, "profile_revoked", at)

    return _transact(store, job_id, decide)


def request(record, *, launcher_id: str, now: int) -> dict:
    """Pure: the provider create request a permitted, unfenced record allows at board time `now`.

    `{name: resource_id, create_by, expires_at: VD, **spec}`; no task or request input can change it.
    Refuses a tombstone, no permit, another launcher, a fence, `now < issued_at` or `now >= create_by`."""
    _opaque(launcher_id, "launcher ID")
    _time(now)
    if record is None or (type(record) is dict and record.get("kind") == TOMBSTONE):
        raise Fenced("no live launch record")
    record = launch(record, record.get("job_id") if type(record) is dict else None)
    auth, permitted = record["authorization"], record["permit"]
    if record["fence"] is not None:
        raise Fenced("launch record is fenced")
    if permitted is None or permitted["launcher_id"] != launcher_id:
        raise Conflict("no permit for this launcher")
    if not permitted["issued_at"] <= now < permitted["create_by"]:
        raise Conflict("provider create deadline has passed or the clock precedes the permit")
    return {"name": auth["resource_id"], "create_by": permitted["create_by"], "expires_at": auth["deadline"],
            **auth["spec"]}


def launch_request(store, job_id: str, *, launcher_id: str, now: int) -> dict:
    """`request` over a fresh strict read. Call the provider only with this, only right away: a fence
    committed after the read is not seen, so the create deadline is the backstop."""
    return request(read(store, job_id), launcher_id=launcher_id, now=now)
