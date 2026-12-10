"""Board-internal launch-record compaction (Arena C2): mechanical eligibility only, no policy.

Implements the launch-record row of docs/design/arena/execution-authorization.md "Tombstones" for the
record forms whose precondition can be proved from monotonic state today:

    compactable(store, job_id)  read-only: {"eligible": bool, "code": None | fixed slug}
    compact(store, job_id)      the same pre-reads, then one launch transaction that writes the
                                permanent tombstone {schema: 1, kind: benchmark_launch_tombstone, job_id}

Whether and WHEN to compact (retention duration, C1), who may ask, scheduling and routes are not here;
eligibility says only that the tombstone cannot lose anything a later call needs. Nothing deletes or
changes the job, the budget ledger, the profile, its control or its evidence: those supporting
records stay, and their deletion and its closure contracts are separate gates. (Deleting a job would
let a delayed `completion_v2.create` whose snapshot saw the held hold commit a new queued job;
recreating a hold would additionally need the budget ledger itself deleted.)

Proof (pre-reads with strict readers; every predicate used is monotonic, so a stale read stays true):

    launch    fenced and stopped (never_permitted or inventory_complete), session known. A stopped
              record WITH a known session never changes again except by compaction (fence,
              revoke_fence, confirm_stop, reschedule and expire return it unwritten; only a
              session-null placeholder is still filled once by fence, and such a record is never
              proven), so the transaction requires the current record to equal the proven one.
    job       present: a sink that can never execute or publish again: cancelled or cleanup without
              accepted evidence, or done/error (accepted evidence published). Bound to the session's
              hold and resource, to the authorization's grant, window, worker, destination and
              deployment, and, if it holds a lease, to the launch's start decision (lease ID and
              started_at). A start without a lease is allowed (interrupted projection, then cancel).
              absent: refused for an authorized record (its authorization pre-read saw the job, and
              jobs are not deleted before compaction).
    ledger    present and valid. With a job, the session's verification hold is settled (final); the
              ledger's admission time, deadline, window, receipt, terms and H equal the job binding's;
              the authorized envelope E only needs E <= H.
              Without a job (never authorized): the ledger is fenced and has never held the
              verification hold. Holds are never removed and a fenced ledger refuses every new hold in
              its own transaction, so no hold, and therefore no `completion_v2.create`, can follow.
              A hold without a job is refused: a create pre-read taken while it was held could still
              commit a job later.

A tombstone replays without any write and without reading the job or ledger. Malformed data is never
overwritten: corrupt launch, job or ledger refuses with a fixed code. Storage errors propagate.
"""
from __future__ import annotations

from . import budgets_v2 as v, completion_v2 as w, contracts as c, launches as l
from .editions import Conflict

CODES = ("absent", "corrupt_launch", "unfenced", "stop_pending", "session_unknown", "corrupt_job",
         "job_missing", "job_active", "unpublished", "unpublishable", "ledger_missing", "corrupt_ledger",
         "ledger_unfenced", "hold_open", "hold_without_job", "binding", "changed")
SINKS = ("benchmark_cancelled", "benchmark_cleanup")
PUBLISHED = ("benchmark_done", "benchmark_error")


class Retained(Conflict):
    """The launch record must be kept (now or until a separate closure proof exists). `code` is one of
    CODES; the message holds only that code, never stored data."""

    def __init__(self, code):
        super().__init__(f"launch record retained ({code})")
        self.code = code


def _read(check, code, *args):
    try:
        return check(*args)
    except c.ContractError as exc:
        raise Retained(code) from exc


def _job(job, record, ids):
    """The job and its bindings to the record (cross-document, every field immutable on the job)."""
    if job["status"] in ("benchmark_queued", "benchmark_running"):
        raise Retained("job_active")
    if job["status"] == "benchmark_finishing":
        raise Retained("unpublished" if job["publication"]["state"] == "pending" else "unpublishable")
    if not ((job["status"] in SINKS and job["accepted"] is None)
            or (job["status"] in PUBLISHED and job["publication"]["state"] == "published")):
        raise Retained("job_active")  # unreachable for a validated job; fail closed
    binding, grant = job["binding"], job["grant"]
    if binding["session_id"] != record["session_id"] or (grant["hold_id"], grant["resource_id"]) != (
            ids["hold_id"], ids["resource"]):
        raise Retained("binding")
    lease, start = job["lease"], record["start"]
    if lease is not None and (start is None or (start["lease_id"], start["started_at"])
                              != (lease["id"], lease["started_at"])):
        # A lease is only the projection of the launch's start decision (and so of its permit; a
        # never_permitted record has neither). A start without a lease is legitimate: the projection
        # was interrupted and the queued job was then cancelled.
        raise Retained("binding")
    auth = record["authorization"]
    if auth is not None:
        span = binding["window"]
        if ((auth["grant_id"], auth["window_id"], auth["start_by"], auth["deadline"])
                != (grant["id"], span["window_id"], span["start_by"], span["deadline"])
                or (auth["worker_id"], auth["destination_id"], auth["deployment_digest"])
                != (grant["worker_id"], grant["destination_id"], grant["deployment_digest"])):
            raise Retained("binding")


def _ledger(ledger, job, record, ids):
    hold = ledger["holds"].get(ids["hold_id"])
    if job is None:
        if ledger["fence"] is None:
            raise Retained("ledger_unfenced")
        if hold is not None or ledger["window"] is not None:
            raise Retained("hold_without_job")
        return
    if hold is None:
        raise Retained("binding")  # a job is created only under its live hold
    if hold["state"] != "settled":
        raise Retained("hold_open")
    binding, span = job["binding"], ledger["window"]
    terms = ledger["terms"]
    if ((ledger["admitted_at"], ledger["deadline"]) != (binding["admitted_at"], binding["deadline"])
            or (span["window_id"], span["start_by"], span["deadline"], span["artifact_digest"], span["submitted_at"])
            != (binding["window"]["window_id"], binding["window"]["start_by"], binding["window"]["deadline"],
                binding["receipt"]["artifact_digest"], binding["receipt"]["submitted_at"])
            or (terms["queue_sec"], terms["verify_sec"], terms["grant_micro_usd"])
            != (binding["window"]["queue_sec"], binding["verify_sec"], binding["window"]["grant_micro_usd"])
            or hold["micro_usd"] != binding["window"]["grant_micro_usd"]):
        raise Retained("binding")
    auth = record["authorization"]
    if auth is not None and auth["envelope_micro_usd"] > hold["micro_usd"]:
        raise Retained("binding")  # E <= H (hold_verification refuses more); E need not equal H


def _proof(store, job_id):
    """The validated launch record (tombstone or proven-eligible record); raises Retained."""
    l._job_id(job_id)
    stored = store.get(l.LAUNCHES, job_id)
    if stored is None:
        raise Retained("absent")
    record = _read(l.launch, "corrupt_launch", stored, job_id)
    if record["kind"] == l.TOMBSTONE:
        return record
    if record["fence"] is None:
        raise Retained("unfenced")
    if record["stop"] is None:
        raise Retained("stop_pending")
    if record["session_id"] is None:
        raise Retained("session_unknown")
    session_id = record["session_id"]
    ids = v.verification_identity(session_id)
    stored = store.get(w.JOBS, job_id)
    job = None if stored is None else _read(w._job, "corrupt_job", stored, job_id)
    if job is None and record["authorization"] is not None:
        raise Retained("job_missing")
    if job is not None:
        _job(job, record, ids)
    stored = store.get(v.BUDGETS, session_id)
    if stored is None:
        raise Retained("ledger_missing")
    ledger = _read(v._ledger, "corrupt_ledger", stored, session_id)
    _ledger(ledger, job, record, ids)
    return record


def compactable(store, job_id: str) -> dict:
    """Read-only mechanical eligibility. A tombstone is `{"eligible": False, "code": None}`: already
    compacted. Says nothing about retention policy; recheck at compaction time (`compact` does)."""
    try:
        record = _proof(store, job_id)
    except Retained as exc:
        return {"eligible": False, "code": exc.code}
    return {"eligible": record["kind"] != l.TOMBSTONE, "code": None}


def compact(store, job_id: str) -> dict:
    """Replace a proven-eligible launch record with its permanent tombstone; return the tombstone.

    Repeats every pre-read of `compactable` (no caller certificate). The transaction callback reads
    only the launch record: a tombstone (already compacted, also concurrently) returns unwritten; a
    record different from the proven one refuses (`changed`); anything malformed refuses unwritten."""
    proven = _proof(store, job_id)
    if proven["kind"] == l.TOMBSTONE:
        return proven
    tombstone = {"schema": 1, "kind": l.TOMBSTONE, "job_id": job_id}

    def decide(current):
        if current is None:
            raise Retained("absent")
        if current["kind"] == l.TOMBSTONE:
            raise l._Settled(current)
        if current != proven:
            raise Retained("changed")
        return dict(tombstone)

    try:
        return l._transact(store, job_id, decide)
    except Retained:
        raise
    except c.ContractError as exc:  # the stored record failed the strict reader inside the transaction
        raise Retained("corrupt_launch") from exc

