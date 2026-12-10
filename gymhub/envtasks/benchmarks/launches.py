"""Board-internal Arena launch record `benchmark_launches/{job_id}`; no route, provider or enablement.

Implements the launch record of docs/design/arena/execution-authorization.md: the frozen
authorization, the single permit (provider create), the single start decision, the launch fence and
the stop (`never_permitted`, or `inventory_complete` from `confirm_stop`). It is the only linearization
point for create and start: every transition is one `Store.transact` on this document whose callback
reads only that document and precomputed arguments (no other document, clock or provider), so SDK
retries and delayed calls are safe.

    authorize     pre-reads, then writes the frozen authorization (job_id in the profile's control)
    permit        the single provider-create permit; create_by = min(S, issued_at + 300)
    begin         the single start decision {lease_id, started_at}; worker and grant checked first
    fence         first fence wins, records whether a permit/start existed; unpermitted -> stopped
    revoke_fence  the revocation sweep's per-job step; a record bound to another profile is a no-op
    expire        discovery's fence(expired), only if the current record is unfenced and due
    confirm_stop  first-wins `inventory_complete` from a normalized, scoped, complete inventory
    reschedule    a fenced, stop-pending record's next discovery time, never earlier
    read          strict read; launch_request builds the only provider request, from the record alone

Nothing here calls a provider: `launch_stop` drives the (injected) adapter and `launch_discovery` the
bounded reconciliation scan.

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
`{schema, kind: benchmark_launch_tombstone, job_id}` refuse authorize/permit/begin and make fence,
revoke_fence, confirm_stop and reschedule return without writing; nothing here writes, deletes or
compacts to a tombstone (`launch_retention.compact` does, under its proven preconditions).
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
STOP_EVIDENCE = ("never_permitted", "inventory_complete")
INVENTORY = "benchmark_provider_inventory"
INVENTORY_KEYS = "schema kind provider destination_id deployment_digest name complete continuation as_of entries"
INVENTORY_STATES = ("pending", "running", "terminated")
MAX_INVENTORY_ENTRIES = 16  # a conservative accepted-response bound, not a provider completeness claim
MAX_RESCHEDULE_SEC = 3600


class Fenced(Conflict):
    """The launch record is fenced (or a tombstone): no authorization, permit or start can commit."""


class InventoryRefused(c.ContractError):
    """A provider inventory reply that is not a complete, well-formed, correctly scoped normalized
    inventory; it proves nothing. `code` is a fixed slug, safe to report (never provider text)."""

    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


class StopUnproven(Conflict):
    """A valid inventory that does not (yet) prove the stop: `code` is unfenced, horizon, clock or
    active. Nothing was written; discovery stops the resource and/or reschedules."""

    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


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


def horizon(record) -> int:
    """H = permit.create_by + create_deadline_sec of a permitted record, refused beyond 2^53 - 1."""
    return p._bound(record["permit"]["create_by"] + record["authorization"]["create_deadline_sec"],
                    0, p.MAX_INT, "stop horizon")


def _stop(value, record):
    """Exact keys and typed fields, then the binding to the fence (and, for inventory, the permit).

    `inventory_complete` is checked against the weaker bound `as_of <= checked_at + create_deadline_sec`
    the record can carry; `confirm_stop` enforced the profile's exact `clock_skew_sec` when it wrote it."""
    fence = record["fence"]
    c._keys(value, "evidence checked_at as_of inventory_digest", "launch stop")
    if type(value["evidence"]) is not str or value["evidence"] not in STOP_EVIDENCE:
        raise c.ContractError("unknown launch stop evidence")
    checked = _time(value["checked_at"], "stop time")
    if value["evidence"] == "never_permitted":
        if value["as_of"] is not None or value["inventory_digest"] is not None:
            raise c.ContractError("a never_permitted stop has no inventory")
        if fence is None or fence["permitted"] or checked != fence["at"]:
            raise c.ContractError("a never_permitted stop must be written by its unpermitted fence")
        return
    as_of = _time(value["as_of"], "inventory as_of")
    c._match(c.SHA256, value["inventory_digest"], "inventory digest")
    if fence is None or not fence["permitted"] or record["permit"] is None:
        raise c.ContractError("an inventory stop needs a fenced, permitted launch")
    edge = horizon(record)
    ahead = p._bound(checked + record["authorization"]["create_deadline_sec"], 0, p.MAX_INT, "inventory bound")
    if checked < fence["at"] or checked < edge or not edge <= as_of <= ahead:
        raise c.ContractError("inventory stop is outside its horizon")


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
    if stop is not None:
        _stop(stop, value)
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


def expire(store, job_id: str, *, at: int) -> dict:
    """Discovery's expiry step: fence `expired` only if the CURRENT record is unfenced and due.

    The due check runs inside the launch transaction (like `completion_v2.expire`), so a stale snapshot
    cannot fence early: a permit that committed after the snapshot moved `due_at` from S to VD, and
    `at < due_at` then returns the record unwritten. An existing fence (any reason) or a tombstone is
    returned as it is; an absent record refuses (expiry never creates one)."""
    _job_id(job_id)
    _time(at)

    def decide(current):
        if current is None:
            raise Conflict("expiry needs a launch record")
        if current["kind"] == TOMBSTONE or current["fence"] is not None or at < current["due_at"]:
            raise _Settled(current)
        return _fence(current, "expired", at)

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


# Stop confirmation (execution-authorization.md "Stop confirmation") and discovery backoff.

def scope(record) -> dict:
    """The provider scope of an authorized record: provider, destination, deployment and the name
    (`resource_id`). Every provider call and inventory reply is bound to exactly this."""
    auth = record["authorization"]
    return {"provider": auth["spec"]["provider"], "destination_id": auth["destination_id"],
            "deployment_digest": auth["deployment_digest"], "name": auth["resource_id"]}


def _refusing(code, check, *args):
    try:
        return check(*args)
    except c.ContractError as exc:
        raise InventoryRefused(code, f"inventory reply refused ({code})") from exc


def inventory(value) -> dict:
    """Pure: validate and copy the trusted adapter's NORMALIZED inventory reply; entries sorted by ID.

        {schema: 1, kind: benchmark_provider_inventory, provider, destination_id, deployment_digest,
         name, complete: true, continuation: null, as_of, entries: [{id, state}]}

    `state` is exactly pending, running or terminated (terminated means billing has ended). Mapping a
    provider's raw states onto these, conservatively, is the reviewed adapter's job (the descriptor
    binds its code); this is NOT independent attestation, and a lying adapter or provider (a complete
    reply that omits a resource, a false `terminated`) cannot be detected here. Refuses with a typed
    `InventoryRefused`: anything but exact keys and types, `complete` not true, a continuation, more
    than MAX_INVENTORY_ENTRIES entries (a conservative bound, treated as truncation), duplicate IDs
    or an unknown state. Scope (`scope(record)`) is checked by the caller that knows the record."""
    try:
        value = p._copy(value)
    except (TypeError, ValueError) as exc:
        raise InventoryRefused("shape", "inventory reply refused (shape)") from exc
    _refusing("shape", c._keys, value, INVENTORY_KEYS, "provider inventory")
    if type(value["schema"]) is not int or value["schema"] != 1 or value["kind"] != INVENTORY:
        raise InventoryRefused("shape", "inventory reply refused (shape)")
    _refusing("shape", p._opaque, value["provider"], "provider", 64)
    _refusing("shape", p._opaque, value["destination_id"], "destination")
    _refusing("shape", c._match, c.SHA256, value["deployment_digest"], "deployment digest")
    _refusing("shape", p._opaque, value["name"], "resource name")
    if value["complete"] is not True:
        raise InventoryRefused("incomplete" if value["complete"] is False else "shape",
                               "inventory reply is not complete")
    if value["continuation"] is not None:
        raise InventoryRefused("continuation", "inventory reply carries a continuation")
    _refusing("as_of", _time, value["as_of"], "inventory as_of")
    entries = value["entries"]
    if type(entries) is not list:
        raise InventoryRefused("shape", "inventory reply refused (shape)")
    if len(entries) > MAX_INVENTORY_ENTRIES:
        raise InventoryRefused("oversize", "inventory reply exceeds its accepted bound")
    for entry in entries:
        _refusing("shape", c._keys, entry, "id state", "inventory entry")
        _refusing("shape", p._opaque, entry["id"], "provider resource ID")
        if type(entry["state"]) is not str or entry["state"] not in INVENTORY_STATES:
            raise InventoryRefused("state", "inventory entry has an unknown state")
    if len({entry["id"] for entry in entries}) != len(entries):
        raise InventoryRefused("duplicate", "inventory reply repeats a resource")
    value["entries"] = sorted(entries, key=lambda entry: entry["id"])
    return value


def scoped_inventory(value, record) -> dict:
    """`inventory(value)`, refused unless it is scoped to exactly this authorized record."""
    value = inventory(value)
    if {key: value[key] for key in ("provider", "destination_id", "deployment_digest", "name")} != scope(record):
        raise InventoryRefused("scope", "inventory reply is for another provider scope")
    return value


def _skew(store, record):
    """Safety pre-read: the record's immutable profile (a tombstone or broken link refuses) must still
    bind every authorization field it froze; returns the exact `clock_skew_sec`."""
    auth = record["authorization"]
    profile = registry.read_profile(store, record["profile_id"])
    contract = profile["contract"]
    if ((profile["provider"], profile["destination_id"], profile["deployment_digest"], profile["not_after"])
            != (auth["spec"]["provider"], auth["destination_id"], auth["deployment_digest"], auth["not_after"])
            or any(contract[flag] is not True for flag in CONTRACT_FLAGS)
            or contract["clock_skew_sec"] + contract["visibility_sec"] != auth["create_deadline_sec"]):
        raise c.ContractError("the stored profile does not bind this launch authorization")
    return contract["clock_skew_sec"]


def _proves(record, value, checked_at, skew):
    """The stop rule over the current record (pure); refuses with StopUnproven."""
    fence = record["fence"]
    if fence is None:
        raise StopUnproven("unfenced", "stop confirmation needs a fenced launch")
    edge = horizon(record)
    if checked_at < fence["at"] or checked_at < edge or value["as_of"] < edge:
        raise StopUnproven("horizon", "inventory precedes the stop horizon")
    if value["as_of"] > p._bound(checked_at + skew, 0, p.MAX_INT, "inventory clock bound"):
        raise StopUnproven("clock", "inventory as_of is ahead of the board clock beyond the skew")
    if any(entry["state"] != "terminated" for entry in value["entries"]):
        raise StopUnproven("active", "inventory lists a pending or running resource")


def confirm_stop(store, job_id: str, reply, *, checked_at: int) -> dict:
    """Write `stop = inventory_complete` once the rule holds; return the record.

    `reply` is the adapter's normalized inventory for `scope(record)`; `checked_at` is the board clock
    read AFTER the reply was received. Checks (execution-authorization.md "Stop confirmation"): fence
    and permit set; the stored profile still binds the authorization (pre-read, immutable: exact
    `clock_skew_sec`); with H = create_by + create_deadline_sec: `checked_at >= max(H, fence.at)`,
    `H <= as_of <= checked_at + clock_skew_sec`; every entry terminated. An empty complete inventory
    is accepted, which is sound only under the provider contract. Refusals: `InventoryRefused`
    (malformed or wrong scope), `StopUnproven` (valid but not proof), or Conflict/ContractError.

    Readback contract. Stop is first-wins and monotonic. Arguments are ALWAYS validated first: job ID,
    `checked_at` and the reply's shape, then its scope against the stored authorization (a placeholder
    without one has no scope to compare). Then a record that already has a stop (never_permitted, or
    an earlier inventory whose response was lost) or a tombstone is returned as saved: no profile or
    evidence read, no write, and the reply's entries and times are not compared with the saved stop.
    That return is a read-back of the earlier proof, never new proof; a profile corrupted or retired
    after the stop cannot block it. Recovery that has no fresh reply uses `read`, which needs no
    inventory and no profile."""
    _job_id(job_id)
    _time(checked_at, "checked_at")
    value = inventory(reply)  # shape first, before any read
    saved = read(store, job_id)
    if saved is None:
        raise Conflict("stop confirmation needs a launch record")
    if saved["kind"] == TOMBSTONE:
        return saved
    if saved["authorization"] is not None:
        value = scoped_inventory(value, saved)
    if saved["stop"] is not None:
        return saved
    skew = _skew(store, saved)
    stop = {"evidence": "inventory_complete", "checked_at": checked_at, "as_of": value["as_of"],
            "inventory_digest": c.digest(value)}

    def decide(current):
        if current is None:
            raise Conflict("launch record disappeared")
        if current["kind"] == TOMBSTONE or current["stop"] is not None:
            raise _Settled(current)
        if (current["profile_id"], current["authorization"]) != (saved["profile_id"], saved["authorization"]):
            raise Conflict("launch authorization differs from its pre-read")
        _proves(current, value, checked_at, skew)
        return {**current, "stop": stop, "due_at": None}

    return _transact(store, job_id, decide)


def reschedule(store, job_id: str, *, due_at: int, at: int) -> dict:
    """Move a fenced, stop-pending record's `due_at` later, to `at < due_at <= at + 3600`; never earlier.

    Refuses an unfenced record (its due time belongs to authorize/permit) and `at < fence.at`. A stop
    or a tombstone, or a stored `due_at >= due_at` (a newer reschedule, or this one replayed after a
    lost response), returns the saved record unwritten. Because `due_at > at >= cutoff`, a rescheduled
    record always leaves the current discovery pass."""
    _job_id(job_id)
    _time(at)
    _time(due_at, "due time")
    if not at < due_at <= at + MAX_RESCHEDULE_SEC:
        raise c.ContractError("a reschedule must be within (at, at + 3600]")

    def decide(current):
        if current is None:
            raise Conflict("reschedule needs a launch record")
        if current["kind"] == TOMBSTONE or current["stop"] is not None:
            raise _Settled(current)
        if current["fence"] is None:
            raise Conflict("reschedule needs a fenced launch")
        if at < current["fence"]["at"]:
            raise Conflict("board time precedes the fence")
        if current["due_at"] >= due_at:
            raise _Settled(current)
        return {**current, "due_at": due_at}

    return _transact(store, job_id, decide)
