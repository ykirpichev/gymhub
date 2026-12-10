"""Board-internal Arena launch ordering over the launch record; no route, provider or enablement.

Composes the existing helpers in the order of docs/design/arena/execution-authorization.md:

    prepare             E from the STORED profile -> hold_verification(E) -> completion_v2.create
                        -> profile_controls.register -> launches.authorize
    start_verification  the start wrapper: launches.begin -> completion_v2.start at the frozen
                        started_at -> a fresh board-clock check before a lease is returned
    cancel_session      launches.fence -> budgets_v2.fence -> completion_v2.cancel, reported per step
    finish              launches.fence(finished) once the job can never execute again
    revoke_profile      close registration -> revoke_fence over the frozen member list
    settle_verification budgets_v2.settle with stop_evidence derived from the launch record's stop

Nothing here calls a provider, stops a resource, confirms a stop or compacts a record (provider stop
and confirmation are `launch_stop`/`launch_discovery`).
Every acknowledgement is exactly what its steps prove (see each function). Callers pass trusted board
time; `clock` is the board's clock, read twice by the start wrapper. Workers, entrants and request
bodies never choose a profile, price, shape or time.
"""

from __future__ import annotations

from . import (admission as a, budgets_v2 as v, completion as q, completion_v2 as w, contracts as c,
               launches as l, persistence as ps, pricing_registry as registry, profile_controls as pc)
from .editions import Conflict

FINISHED = frozenset({"benchmark_done", "benchmark_error", "benchmark_cleanup", "benchmark_cancelled"})


def _recovered(store, record, profile_id, worker_id, artifact_ref):
    """A delivery retry after the authorization exists: read back, never re-hold or re-grant."""
    if record["profile_id"] != profile_id:
        raise Conflict("the launch is authorized under another profile")
    job = w._snapshot(store, record["session_id"])
    if job is None or (job["grant"]["worker_id"], job["grant"]["artifact_ref"]) != (worker_id, artifact_ref):
        raise Conflict("the authorized job has a different worker or artifact")
    return {"job_id": record["job_id"], "envelope_micro_usd": record["authorization"]["envelope_micro_usd"],
            "launch": record}


def prepare(store, ledger_id, reservation_id, profile_id, *, worker_id, artifact_ref, at):
    """Hold, create, register and authorize the session's single verification under `profile_id`.

    `E` is derived from the stored profile, its deployment descriptor and the task (never a caller
    number) before the hold, and every profile check that `authorize` repeats runs first, so a
    mismatched profile creates no hold or job. A retry after a lost response returns the stored
    authorization (also after S or a fence: recovery, not authority; check `launch.fence`). A retry
    before authorization replays the same hold and job (keyed; never a second hold or grant).
    Refuses if the launch record is already fenced. Returns `{job_id, envelope_micro_usd, launch}`."""
    a._opaque(worker_id, "worker ID")
    a._opaque(artifact_ref, "artifact reference")
    a._time(at)
    c._match(registry.PROFILE_ID, profile_id, "profile ID")
    _, entry, _, manifest = ps._context_v2(store, ledger_id, reservation_id)
    session_id = entry["session_id"]
    ids = v.verification_identity(session_id)
    record = l.read(store, ids["job_id"])
    if record is not None and record["kind"] == l.KIND and record["authorization"] is not None:
        return _recovered(store, record, profile_id, worker_id, artifact_ref)
    if record is not None:  # an unauthorized record is always fenced (or a tombstone)
        raise l.Fenced("the session's launch is fenced")
    profile = registry.read_profile(store, profile_id)
    descriptor = registry.read_deployment(store, profile["deployment_digest"])
    # Everything `create`, `register` and `authorize` would refuse after the hold is refused first
    # (advisory where it can change; the later steps still decide), so no check strands a hold.
    source = w._source(store, ledger_id, reservation_id)
    if source["head"] is not None:
        raise Conflict("the session already has a verdict")
    if source["budget"] is not None and source["budget"]["fence"] is not None:
        raise Conflict("budget ledger is fenced")
    binding = source["binding"]
    span = binding["window"]
    checked = l.check_profile(profile, descriptor, manifest, queue_sec=span["queue_sec"],
                              verify_sec=binding["verify_sec"], grant_micro_usd=span["grant_micro_usd"],
                              deadline=span["deadline"], at=at)
    control = pc.read_control(store, profile_id)
    if control is not None and (control["kind"] == pc.TOMBSTONE or control["closed"] is not None):
        raise pc.RegistrationClosed("the profile is closed to registration")
    if (control is not None and ids["job_id"] not in control["members"]
            and len(control["members"]) >= pc.MAX_MEMBERS):
        raise Conflict("the profile control is full; publish a new epoch")
    v.hold_verification(store, session_id, envelope_micro_usd=checked["envelope_micro_usd"], at=at)
    w.create(store, ledger_id, reservation_id, at=at, authorization={
        "worker_id": worker_id, "destination_id": profile["destination_id"],
        "deployment_digest": profile["deployment_digest"], "artifact_ref": artifact_ref,
        "hold_id": ids["hold_id"], "expires_at": span["deadline"]})
    pc.register(store, profile_id, ids["job_id"])
    record = l.authorize(store, session_id, profile_id, at=at)
    return {"job_id": ids["job_id"], "envelope_micro_usd": record["authorization"]["envelope_micro_usd"],
            "launch": record}


def _now(clock):
    now = clock()
    a._time(now)
    return now


def _startable(store, job_id, worker_id, grant_id, now):
    """Advisory early refusals before the irreversible start decision (what completion_v2.start
    would refuse on a fresh start); stale by commit time, so never the safety argument."""
    current = store.get(w.JOBS, job_id)
    if current is None:
        raise Conflict("no verification job")
    job = w._job(current, job_id)
    if job["status"] != "benchmark_queued" or job["lease"] is not None:
        raise Conflict("job cannot start or replace its lease")
    q._live(job, worker_id, grant_id, now)
    if now >= job["grant"]["start_by"]:
        raise Conflict("verification start allowance has passed")
    source = w._source_of(store, job_id)
    w._bound(job, source)
    w._runnable(source, now)


def start_verification(store, job_id, *, worker_id, grant_id, lease_id, clock, lease_sec=30):
    """The start wrapper, `completion_v2.start`'s only intended caller. Returns `{job, lease, launch}`.

    1. `launches.begin(at=clock())`; worker, grant and lease are checked before it commits. A saved
       start for this lease is replayed (no advisory reads); a returned fence refuses.
    2. Projection: `completion_v2.start(at=start.started_at)`, so its R equals started_at + V.
    3. Read the clock again: a lease is returned only if the job is running with this lease and
       `now' < lease.expires_at`. Otherwise the job is expired at `now'` and nothing is returned.

    This does not bind a response delayed after step 3: `renew`/`accept` check the board's current
    time, and the provider create deadline and absolute expiry <= VD bound physical execution."""
    a._opaque(worker_id, "worker ID")
    a._opaque(lease_id, "lease ID")
    c._match(c.SHA256, grant_id, "grant ID")
    c._integer(lease_sec, 1, "lease duration")
    now = _now(clock)
    record = l.read(store, job_id)
    if record is None or record["kind"] != l.KIND or record["start"] is None:
        _startable(store, job_id, worker_id, grant_id, now)
    record = l.begin(store, job_id, worker_id=worker_id, grant_id=grant_id, lease_id=lease_id, at=now)
    if record["fence"] is not None:
        raise l.Fenced("the launch is fenced; no lease is issued")
    started_at = record["start"]["started_at"]
    job = w.start(store, job_id, worker_id=worker_id, grant_id=grant_id, lease_id=lease_id, at=started_at,
                  lease_sec=lease_sec)
    later = _now(clock)
    if later < started_at:
        raise Conflict("board clock went backwards; no lease is returned")
    lease = job["lease"]
    if job["status"] == "benchmark_running" and lease["id"] == lease_id and later < lease["expires_at"]:
        return {"job": job, "lease": lease, "launch": record}
    w.expire(store, job_id, at=later)
    raise Conflict("the lease is not live at the current board time; none is returned")


def cancel_session(store, session_id, reason, *, at):
    """Cancellation or account deletion, in the design's order, reporting each step honestly.

    1. `launches.fence` (authoritative; needs only the session ID). If it raises, nothing is claimed.
    2. `budgets_v2.fence`: refuses new holds; needs a valid context, a failure is reported, not undone.
    3. `completion_v2.cancel` if the job exists; a failure is reported.

    `admission_closed`: no authorization, permit or start commits later. `lease_closed` only after
    step 3 succeeded (or found no job): no job lease is issued or renewed and no fresh completion
    accepted; it is NOT execution stop. `stopped` only for a recorded stop (`never_permitted` or
    `inventory_complete`) or a tombstone; a permitted launch is `stop_pending` until `confirm_stop`. Accepted
    evidence stays publishable. Every step is idempotent: a retry after an error is safe."""
    if type(reason) is not str or reason not in v.FENCE_REASONS:
        raise c.ContractError("cancellation reason must be cancelled or account_deleted")
    record = l.fence(store, session_id, reason, at=at)
    tombstone = record["kind"] == l.TOMBSTONE
    report = {"admission_closed": True, "fence": None if tombstone else record["fence"],
              "stopped": tombstone or record["stop"] is not None,
              "stop_pending": not tombstone and record["stop"] is None,
              "budget_fenced": False, "budget_error": None, "job": None, "job_error": None, "lease_closed": False}
    try:
        v.fence(store, session_id, reason, at=at)
        report["budget_fenced"] = True
    except c.ContractError as exc:
        report["budget_error"] = str(exc)
    job_id = v.verification_identity(session_id)["job_id"]
    try:
        if store.get(w.JOBS, job_id) is None:
            report["job"] = "absent"
        else:
            report["job"] = w.cancel(store, job_id, at=at)["status"]
        report["lease_closed"] = True
    except c.ContractError as exc:
        report["job_error"] = str(exc)
    return report


def finish(store, session_id, *, at):
    """`launches.fence(finished)` once the job is done, error, cleanup or cancelled (states it never
    leaves for queued/running). A permitted launch stays stop pending; nothing is stopped here."""
    job = w._snapshot(store, session_id)
    if job is None or job["status"] not in FINISHED:
        raise Conflict("finish needs a job that can never execute again")
    return l.fence(store, session_id, "finished", at=at)


class StopPending(Conflict):
    """No provider stop is recorded for the session's launch: settlement is refused, nothing written."""


def settle_verification(store, session_id, hold_id, measured, *, at):
    """Settle the session's verification hold with `stop_evidence` DERIVED from its launch record.

    `measured` stays the trusted board's input (micro-USD, or None to charge in full); it is not a
    provider invoice. The record is read strictly before the budget transaction; `stop` is written
    once and never cleared, so a snapshot showing it stays true:

        stop never_permitted       -> budgets_v2.settle(stop_evidence="never_launched")
        stop inventory_complete    -> budgets_v2.settle(stop_evidence="stopped")
        no record, stop null       -> StopPending, also after VD (the hold stays reserved, or expired
                                      and charged in full, until a stop is confirmed)
        tombstone                  -> only the replay of an ALREADY settled hold (pre-read: settled
                                      is final); a held or expired hold refuses

    Everything `budgets_v2.settle` checks still applies, unchanged: before VD the hold needs a job
    that can never execute again (a job-less early settlement stays refused) and `never_launched`
    refuses a job that holds a lease; a settled hold replays only with the same `measured`.
    `hold_id` must be the session's verification hold. `budgets_v2.settle` itself stays an unrouted
    trusted helper; this wrapper is meant to be its only caller for verification holds."""
    ids = v.verification_identity(session_id)
    c._match(a.HEX, hold_id, "hold ID")
    if hold_id != ids["hold_id"]:
        raise c.ContractError("hold is not the session's verification hold")
    record = l.read(store, ids["job_id"])
    if record is None:
        raise StopPending("no launch record: the provider stop is unknown")
    if record["kind"] == l.TOMBSTONE:
        doc = store.get(v.BUDGETS, session_id)
        hold = None if doc is None else v._ledger(doc, session_id)["holds"].get(hold_id)
        if hold is None or hold["state"] != "settled":
            raise Conflict("a compacted launch replays only an already settled hold")
        evidence = "stopped"
    else:
        if record["session_id"] not in (None, session_id):
            raise c.ContractError("launch record is bound to another session")
        if record["authorization"] is not None and record["authorization"]["hold_id"] != hold_id:
            raise c.ContractError("launch authorization is bound to another hold")
        stop = record["stop"]
        if stop is None:
            raise StopPending("the launch is stop pending")
        evidence = "never_launched" if stop["evidence"] == "never_permitted" else "stopped"
    return {"stop_evidence": evidence,
            "hold": v.settle(store, session_id, hold_id, measured, stop_evidence=evidence, at=at)}


def revoke_profile(store, profile_id, *, operator_id, at):
    """Close `profile_id`'s registration, then `revoke_fence` every frozen member (restartable).

    `revocation_closed` (no error) means: no authorization, permit or start under this profile can
    commit for any job, ever. It does NOT mean leases are closed or compute stopped: `started` jobs
    may hold leases (cancel them separately) and `stop_pending` jobs had a permit and need a provider
    stop. `launch_discovery` later stops their compute (provider stop, then `confirm_stop`) but never
    closes a job lease. A compacted control (tombstone) means an earlier sweep already returned for
    every member.
    A member whose record refuses validation is reported in `errors` as `{error, detail}` and the
    sweep continues; any other exception propagates (a retry is safe)."""
    control = pc.close_registration(store, profile_id, "revoked", operator_id=operator_id, at=at)
    report = {"profile_id": profile_id, "members": None, "fenced": [], "bound_elsewhere": [], "started": [],
              "stop_pending": [], "errors": {}, "revocation_closed": True}
    if control["kind"] == pc.TOMBSTONE:
        return report
    report["members"] = list(control["members"])
    for job_id in control["members"]:
        try:
            record = l.revoke_fence(store, job_id, profile_id, at=at)
        except c.ContractError as exc:  # corrupt or unknown record: reported, never overwritten
            report["errors"][job_id] = {"error": type(exc).__name__, "detail": str(exc)}
            continue
        if record["kind"] == l.TOMBSTONE:
            continue
        if record["profile_id"] not in (None, profile_id):  # can never hold this profile's authorization
            report["bound_elsewhere"].append(job_id)
            continue
        report["fenced"].append(job_id)
        if record["fence"]["started"]:
            report["started"].append(job_id)
        if record["stop"] is None:
            report["stop_pending"].append(job_id)
    report["revocation_closed"] = not report["errors"]
    return report
