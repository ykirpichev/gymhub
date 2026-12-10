"""Bounded, board-internal publication discovery. No scheduler, execution or provider calls.

The caller owns durable continuation/backoff and operator alerts. Never feed public input to
this helper. A slice's time limit is cooperative between storage calls, not a backend RPC timeout.

The one query returns accepted, pending jobs of every schema. Each record is dispatched by its own
`schema`: 1 to `completion` and 2 to `completion_v2` (reader and publisher both); anything else,
including a bool or float schema, stops the slice for an operator. Only publication of already
accepted evidence is recovered here; expiry, teardown and non-accepted jobs are separate gates.
"""
from __future__ import annotations

import json
import time

from . import admission as a, completion as q, completion_v2 as w, contracts as c, persistence as p

FILTERS = {"status": "benchmark_finishing", "publication.state": "pending"}
DUE = "publication.next_at"
MAX_ITEMS = 100
MAX_FAILURES = 8


class RecoveryInterrupted(RuntimeError):
    """Operator stop with safe partial progress; the private cause must not enter public logs."""

    def __init__(self, report):
        super().__init__("benchmark recovery requires operator attention")
        self.report = report


def _handler(snapshot):
    """The completion module owning this record's schema. Looked up per record at call time, so
    `module._job`/`module.publish` (and their own call-time lookups) are never captured early."""
    schema = snapshot.get("schema") if isinstance(snapshot, dict) else None
    if type(schema) is not int or schema not in (1, w.SCHEMA):
        raise c.ContractError("unsupported completion job schema")
    return q if schema == 1 else w


def _state(value, at):
    if value is None:
        return {"schema": 1, "kind": "benchmark_recovery_scan", "cutoff": at, "after": None,
                "failures": 0, "next_at": 0, "failed_at": None}
    value = json.loads(c.canonical_json(value))
    c._keys(value, "schema kind cutoff after failures next_at failed_at", "recovery continuation")
    c._header(value, "benchmark_recovery_scan")
    for key in ("cutoff", "next_at", "failures"):
        a._time(value[key])
    if value["cutoff"] > at or value["failures"] > MAX_FAILURES:
        raise c.ContractError("invalid recovery clock or failure count")
    if (value["failures"] == 0) != (value["next_at"] == 0):
        raise c.ContractError("inconsistent recovery backoff")
    if value["failures"]:
        a._time(value["failed_at"])
        if (not value["cutoff"] <= value["failed_at"] <= at
                or value["next_at"] != min(value["failed_at"] + 2 ** value["failures"], 2**63 - 1)):
            raise c.ContractError("recovery backoff differs from failure time")
    elif value["failed_at"] is not None:
        raise c.ContractError("unexpected recovery failure time")
    cursor = value["after"]
    if cursor is not None:
        c._keys(cursor, "scope due id", "recovery cursor")
        c._match(a.HEX, cursor["scope"], "cursor scope")
        c._match(q.JOB_ID, cursor["id"], "cursor job")
        a._time(cursor["due"])
        if cursor["due"] > value["cutoff"]:
            raise c.ContractError("cursor exceeds recovery cutoff")
    return value


def run_slice(store, *, at, continuation=None, max_items=20, max_seconds=5, clock=time.monotonic):
    """Return bounded counts and continuation; use a new scan only after `exhausted`.

    One-document query pages allow checkpointing every completed item without holding a stale
    page or skipping unprocessed work on a time limit. Each slice queries at most max_items pages
    and invokes publish at most max_items times. Each record is validated and published by its own
    schema's module (1: completion, 2: completion_v2); full context validation remains in publish.
    Unexpected failures raise RecoveryInterrupted with safe partial progress; storage interruptions stop
    this slice and return capped backoff. Persist that continuation before calling again.
    """
    a._time(at)
    if type(max_items) is not int or not 1 <= max_items <= MAX_ITEMS:
        raise c.ContractError("recovery item limit must be 1..100")
    if type(max_seconds) is not int or not 1 <= max_seconds <= 30:
        raise c.ContractError("recovery time limit must be 1..30 seconds")
    state = _state(continuation, at)
    counts = {"queries": 0, "attempted": 0, "published": 0, "pending": 0, "blocked": 0, "changed": 0}
    blocked = []
    oldest_due = None

    def finish(reason):
        return {"reason": reason, "continuation": state, "counts": counts, "blocked": blocked,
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
            page = store.due_page(q.JOBS, FILTERS, DUE, state["cutoff"], limit=1, after=state["after"])
            if not page["items"]:
                state = None
                return finish("exhausted")
            identity, snapshot = page["items"][0]
            # Validate with the record's own schema before publishing and before exposing any
            # identity/metadata in the result. The publisher rereads with that schema's reader, so
            # a record replaced by another schema in between also stops for an operator.
            module = _handler(snapshot)
            snapshot = module._job(snapshot, identity)
            if snapshot["status"] != FILTERS["status"] or snapshot["publication"]["state"] != "pending":
                raise c.ContractError("recovery query returned unrelated work")
            due = snapshot["publication"]["next_at"]
            oldest_due = due if oldest_due is None else min(oldest_due, due)
            if clock() >= deadline:
                return finish("time_limit")  # Keep the prior cursor: this fetched item was not processed.
            counts["attempted"] += 1
            current = module.publish(store, identity, at=at)
        except Exception as exc:
            if not isinstance(exc, p.TransientPublicationError) and not p._transient(exc):
                raise RecoveryInterrupted(finish("operator_required")) from exc
            state["failures"] += 1
            state["failed_at"] = at
            state["next_at"] = min(at + 2 ** state["failures"], 2**63 - 1)
            return finish("retry_limit" if state["failures"] == MAX_FAILURES else "storage_unavailable")
        meta = current["publication"]
        if meta["state"] == "published":
            counts["published"] += 1
        elif meta["state"] == "pending":
            counts["pending"] += 1
        elif meta["state"] in {"conflict", "invalid"}:
            counts["blocked"] += 1
            blocked.append({"job_id": identity, "code": meta["code"]})
        else:
            counts["changed"] += 1
        state.update(after=page["next"], failures=0, next_at=0, failed_at=None)
    return finish("item_limit")
