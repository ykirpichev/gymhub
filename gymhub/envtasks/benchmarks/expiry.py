"""Bounded, board-internal expiry discovery for unfinished schema-2 completion jobs (Arena C2).

No scheduler, maintenance hook, route, provider, executor, ledger or result access; nothing here
enables schema 2 (`editions.freeze` and admission still refuse it). The caller owns the trusted
board clock, the durable per-phase checkpoint, backoff scheduling and operator alerts. Never feed
public input to this helper. The time limit is cooperative between storage calls, not an RPC timeout.

One slice scans exactly one phase, named by the caller:

    queued   status benchmark_queued,  requires.benchmark completion@2, due grant.start_by (S)
    running  status benchmark_running, requires.benchmark completion@2, due lease.expires_at

Every discovered record must pass the strict schema-2 reader (`completion_v2._job`) and still be in
the queried phase with the queried due time before its identity enters a cursor or report. The
transition itself is `completion_v2.expire` by job ID, unchanged: it rereads the job in its own
transaction, so a concurrently accepted completion (finishing) or a renewed future lease is left as
it is. Both `_job` and `expire` are looked up on the module at call time.

This discovers only records the backend query can see. Missing or malformed due fields can evade the range query; a non-integer that does
match is refused by the store. The read-only `integrity.run_slice` (phase `jobs`) reports such records and
repairs nothing; discovery of terminal jobs or
sessions past VD with open holds (teardown, settlement, provider cleanup) is a separate gate.
"""
from __future__ import annotations

import json
import time

from . import admission as a, completion as q, completion_v2 as w, contracts as c, persistence as p

PHASES = {
    "queued": {"status": "benchmark_queued", "due": ("grant", "start_by"), "stopped": "benchmark_cancelled"},
    "running": {"status": "benchmark_running", "due": ("lease", "expires_at"), "stopped": "benchmark_cleanup"},
}
KIND = "benchmark_expiry_scan"
STATE_KEYS = "schema kind phase cutoff after failures next_at failed_at"
MAX_ITEMS = 100
MAX_SECONDS = 30
MAX_FAILURES = 8


class ExpiryInterrupted(RuntimeError):
    """Operator stop with safe partial progress; the private cause must not enter public logs."""

    def __init__(self, report):
        super().__init__("benchmark expiry requires operator attention")
        self.report = report


def _phase(phase):
    if type(phase) is not str or phase not in PHASES:
        raise c.ContractError("expiry phase must be 'queued' or 'running'")
    return PHASES[phase]


def query(phase):
    """(filters, due field) of one phase's backend query; the cursor scope derives from both."""
    spec = _phase(phase)
    return {"status": spec["status"], "requires.benchmark": w.REQUIRES["benchmark"]}, ".".join(spec["due"])


def _state(value, phase, at):
    if value is None:
        return {"schema": 1, "kind": KIND, "phase": phase, "cutoff": at, "after": None,
                "failures": 0, "next_at": 0, "failed_at": None}
    value = json.loads(c.canonical_json(value))
    c._keys(value, STATE_KEYS, "expiry continuation")
    c._header(value, KIND)
    if value["phase"] != phase:
        raise c.ContractError("expiry continuation belongs to another phase")
    for key in ("cutoff", "next_at", "failures"):
        a._time(value[key])
    if value["cutoff"] > at or value["failures"] > MAX_FAILURES:
        raise c.ContractError("invalid expiry clock or failure count")
    if (value["failures"] == 0) != (value["next_at"] == 0):
        raise c.ContractError("inconsistent expiry backoff")
    if value["failures"]:
        a._time(value["failed_at"])
        if (not value["cutoff"] <= value["failed_at"] <= at
                or value["next_at"] != min(value["failed_at"] + 2 ** value["failures"], 2**63 - 1)):
            raise c.ContractError("expiry backoff differs from failure time")
    elif value["failed_at"] is not None:
        raise c.ContractError("unexpected expiry failure time")
    cursor = value["after"]
    if cursor is not None:
        c._keys(cursor, "scope due id", "expiry cursor")
        c._match(a.HEX, cursor["scope"], "cursor scope")
        c._match(q.JOB_ID, cursor["id"], "cursor job")
        a._time(cursor["due"])
        if cursor["due"] > value["cutoff"]:
            raise c.ContractError("cursor exceeds expiry cutoff")
    return value


def _item(page, state, spec):
    """The page's single (identity, validated snapshot, due), or None when exhausted."""
    if type(page) is not dict or set(page) != {"items", "next"} or type(page["items"]) is not list:
        raise c.ContractError("malformed expiry page")
    if not page["items"]:
        if page["next"] is not None:
            raise c.ContractError("empty expiry page carries a cursor")
        return None
    if len(page["items"]) != 1 or not isinstance(page["items"][0], (list, tuple)) or len(page["items"][0]) != 2:
        raise c.ContractError("expiry page exceeds one item")
    identity, snapshot = page["items"][0]
    schema = snapshot.get("schema") if isinstance(snapshot, dict) else None
    if type(schema) is not int or schema != w.SCHEMA:
        raise c.ContractError("expiry query returned a job of another schema")
    snapshot = w._job(snapshot, identity)
    if snapshot["status"] != spec["status"]:
        raise c.ContractError("expiry query returned a job in another phase")
    holder, field = spec["due"]
    due = snapshot[holder][field]  # running implies a lease (validated by the reader)
    cursor = state["after"]
    if due > state["cutoff"] or (cursor is not None and (due, identity) <= (cursor["due"], cursor["id"])):
        raise c.ContractError("expiry query returned work outside its cutoff or cursor")
    following = page["next"]
    c._keys(following, "scope due id", "expiry page cursor")
    c._match(a.HEX, following["scope"], "cursor scope")
    a._time(following["due"])
    if cursor is not None and following["scope"] != cursor["scope"]:
        raise c.ContractError("expiry page cursor changed scope")
    if (following["due"], following["id"]) != (due, identity):
        raise c.ContractError("expiry page cursor differs from its item")
    return identity, due


def run_slice(store, *, phase, at, continuation=None, max_items=20, max_seconds=5, clock=time.monotonic):
    """Expire due work of one phase; return bounded counts and the phase's continuation.

    Each slice makes at most `max_items` one-document queries and at most that many `expire`
    calls. Use a new scan (continuation None) only after `exhausted`. Outcomes observed after each
    `expire`: `stopped` (cancelled/cleanup), `not_due` (a renewed lease outlived `at`), `changed`
    (accepted, started or otherwise moved on concurrently). Recognized storage interruptions return
    capped backoff with the last consumed cursor; anything else raises ExpiryInterrupted.
    """
    spec = _phase(phase)
    a._time(at)
    if type(max_items) is not int or not 1 <= max_items <= MAX_ITEMS:
        raise c.ContractError("expiry item limit must be 1..100")
    if type(max_seconds) is not int or not 1 <= max_seconds <= MAX_SECONDS:
        raise c.ContractError("expiry time limit must be 1..30 seconds")
    state = _state(continuation, phase, at)
    filters, due_field = query(phase)
    counts = {"queries": 0, "attempted": 0, "stopped": 0, "not_due": 0, "changed": 0}
    oldest_due = None

    def finish(reason):
        return {"reason": reason, "phase": phase, "continuation": state, "counts": counts,
                "oldest_due_age_sec": None if oldest_due is None else at - oldest_due}

    if state["failures"] == MAX_FAILURES:
        return finish("retry_limit")
    if at < state["next_at"]:
        return finish("backoff")
    deadline = clock() + max_seconds
    for _ in range(max_items):
        if clock() >= deadline:
            return finish("time_limit")
        try:
            counts["queries"] += 1
            page = store.due_page(q.JOBS, filters, due_field, state["cutoff"], limit=1, after=state["after"])
            found = _item(page, state, spec)
            if found is None:
                state = None
                return finish("exhausted")
            identity, due = found
            oldest_due = due if oldest_due is None else min(oldest_due, due)
            if clock() >= deadline:
                return finish("time_limit")  # Keep the prior cursor: this fetched item was not processed.
            counts["attempted"] += 1
            current = w.expire(store, identity, at=at)
            if type(current) is not dict or current.get("id") != identity:
                raise c.ContractError("expiry returned another job")
        except Exception as exc:
            if not p._transient(exc):
                raise ExpiryInterrupted(finish("operator_required")) from exc
            state["failures"] += 1
            state["failed_at"] = at
            state["next_at"] = min(at + 2 ** state["failures"], 2**63 - 1)
            return finish("retry_limit" if state["failures"] == MAX_FAILURES else "storage_unavailable")
        if current["status"] == spec["stopped"]:
            counts["stopped"] += 1
        elif current["status"] == spec["status"]:
            counts["not_due"] += 1
        else:
            counts["changed"] += 1
        state.update(after=page["next"], failures=0, next_at=0, failed_at=None)
    return finish("item_limit")
