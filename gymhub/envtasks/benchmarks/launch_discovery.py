"""Bounded, board-internal launch-record discovery (Arena C2): fences, provider stops, confirmations.

No scheduler, route, credential, flag or real adapter; nothing here enables schema 2. The caller owns
the trusted board clocks (`at`, the fixed time of this slice, and `now`, read after each inventory
reply), the durable continuation, backoff scheduling, operator alerts and the adapters (`providers`
maps `(provider, destination_id)` to a `launch_stop.Provider`). Never feed public input to this helper.

One query: `benchmark_launches` with `kind == benchmark_launch` and `due_at <= cutoff`, one document per
page, exactly like `expiry.run_slice`: each returned record passes the strict reader and its due
time and identity must stay inside the cutoff and after the cursor before anything is called. Each
item is `launch_stop.cleanup` by job ID, which rereads the record and decides from it. A rescheduled
record moves past `at >= cutoff`, so it leaves the pass; a later pass (repeat from the start after
`exhausted`) finds it. Every transition here is also an owner-path transition (`fence(expired)`,
`reschedule`, `confirm_stop`), each one transaction with its own preconditions.

Known gates, unchanged by this slice: records whose `due_at` is missing or malformed evade the range
query (the read-only `integrity.run_slice`, phase `launches`, reports them; nothing repairs them),
and Firestore needs the composite index (kind, due_at, __name__), which is not deployed. A stop that never becomes provable stays stop pending and is reported in `overdue`.
"""
from __future__ import annotations

import json
import time

from . import admission as a, completion as q, contracts as c, launch_stop as s, launches as l, persistence as ps

FILTERS = {"kind": l.KIND}
DUE = "due_at"
KIND = "benchmark_launch_scan"
STATE_KEYS = "schema kind cutoff after failures next_at failed_at"
MAX_ITEMS = 100
MAX_SECONDS = 30
MAX_FAILURES = 8
OVERDUE_SEC = 86400
OUTCOMES = ("done", "not_due", "never_permitted", "confirmed", "pending_horizon", "stopping", "unproven",
            "blocked")


class LaunchDiscoveryInterrupted(RuntimeError):
    """Operator stop with safe partial progress; the private cause must not enter public logs."""

    def __init__(self, report):
        super().__init__("benchmark launch discovery requires operator attention")
        self.report = report


def _state(value, at):
    if value is None:
        return {"schema": 1, "kind": KIND, "cutoff": at, "after": None, "failures": 0, "next_at": 0,
                "failed_at": None}
    value = json.loads(c.canonical_json(value))
    c._keys(value, STATE_KEYS, "launch discovery continuation")
    c._header(value, KIND)
    for key in ("cutoff", "next_at", "failures"):
        a._time(value[key])
    if value["cutoff"] > at or value["failures"] > MAX_FAILURES:
        raise c.ContractError("invalid launch discovery clock or failure count")
    if (value["failures"] == 0) != (value["next_at"] == 0):
        raise c.ContractError("inconsistent launch discovery backoff")
    if value["failures"]:
        a._time(value["failed_at"])
        if (not value["cutoff"] <= value["failed_at"] <= at
                or value["next_at"] != min(value["failed_at"] + 2 ** value["failures"], 2**63 - 1)):
            raise c.ContractError("launch discovery backoff differs from failure time")
    elif value["failed_at"] is not None:
        raise c.ContractError("unexpected launch discovery failure time")
    cursor = value["after"]
    if cursor is not None:
        c._keys(cursor, "scope due id", "launch discovery cursor")
        c._match(a.HEX, cursor["scope"], "cursor scope")
        c._match(q.JOB_ID, cursor["id"], "cursor job")
        a._time(cursor["due"])
        if cursor["due"] > value["cutoff"]:
            raise c.ContractError("cursor exceeds launch discovery cutoff")
    return value


def _item(page, state):
    """The page's single (job ID, due), validated, or None when exhausted."""
    if type(page) is not dict or set(page) != {"items", "next"} or type(page["items"]) is not list:
        raise c.ContractError("malformed launch discovery page")
    if not page["items"]:
        if page["next"] is not None:
            raise c.ContractError("empty launch discovery page carries a cursor")
        return None
    if len(page["items"]) != 1 or not isinstance(page["items"][0], (list, tuple)) or len(page["items"][0]) != 2:
        raise c.ContractError("launch discovery page exceeds one item")
    identity, snapshot = page["items"][0]
    snapshot = l.launch(snapshot, identity)  # strict; a tombstone or other kind never has due_at
    if snapshot["kind"] != l.KIND or type(snapshot["due_at"]) is not int:
        raise c.ContractError("launch discovery returned a record without a due time")
    due = snapshot["due_at"]
    cursor = state["after"]
    if due > state["cutoff"] or (cursor is not None and (due, identity) <= (cursor["due"], cursor["id"])):
        raise c.ContractError("launch discovery returned work outside its cutoff or cursor")
    following = page["next"]
    c._keys(following, "scope due id", "launch discovery page cursor")
    c._match(a.HEX, following["scope"], "cursor scope")
    a._time(following["due"])
    if cursor is not None and following["scope"] != cursor["scope"]:
        raise c.ContractError("launch discovery page cursor changed scope")
    if (following["due"], following["id"]) != (due, identity):
        raise c.ContractError("launch discovery page cursor differs from its item")
    return identity, due


def run_slice(store, providers, *, at, now, continuation=None, max_items=20, max_seconds=5,
              clock=time.monotonic):
    """Advance due launch records; return bounded counts, item reports and the continuation.

    At most `max_items` one-document queries and that many `cleanup` calls, each with at most two
    provider calls. `max_seconds` is cooperative (between storage and provider calls; every provider
    call gets at most the remaining whole seconds as `timeout_sec`). An item the budget cannot finish
    keeps the prior cursor. Recognized storage interruptions return capped backoff with the last
    consumed cursor; a corrupt record, a malformed page, an adapter error other than
    `ProviderUnavailable` or anything unexpected raises LaunchDiscoveryInterrupted with the same.
    `counts.fenced` counts expiry fences this slice requested; `unproven`/`blocked` list
    `{job_id, code}`; `overdue` lists stop-pending records fenced more than a day before `at`.
    """
    a._time(at)
    if type(max_items) is not int or not 1 <= max_items <= MAX_ITEMS:
        raise c.ContractError("launch discovery item limit must be 1..100")
    if type(max_seconds) is not int or not 1 <= max_seconds <= MAX_SECONDS:
        raise c.ContractError("launch discovery time limit must be 1..30 seconds")
    if type(providers) is not dict:
        raise c.ContractError("providers must map (provider, destination_id) to an adapter")
    if not callable(now):
        raise c.ContractError("now must be the board clock")
    state = _state(continuation, at)
    counts = {"queries": 0, "attempted": 0, "fenced": 0, **{outcome: 0 for outcome in OUTCOMES}}
    unproven, blocked, overdue = [], [], []
    oldest_due = None

    def finish(reason):
        return {"reason": reason, "continuation": state, "counts": counts, "unproven": unproven,
                "blocked": blocked, "overdue": overdue,
                "oldest_due_age_sec": None if oldest_due is None else at - oldest_due}

    if state["failures"] == MAX_FAILURES:
        return finish("retry_limit")
    if at < state["next_at"]:
        return finish("backoff")
    budget = s.Budget(max_seconds, clock)
    for _ in range(max_items):
        if budget.expired():
            return finish("time_limit")
        try:
            counts["queries"] += 1
            page = store.due_page(l.LAUNCHES, FILTERS, DUE, state["cutoff"], limit=1, after=state["after"])
            found = _item(page, state)
            if found is None:
                state = None
                return finish("exhausted")
            identity, due = found
            oldest_due = due if oldest_due is None else min(oldest_due, due)
            if budget.expired():
                return finish("time_limit")  # Keep the prior cursor: this fetched item was not processed.
            counts["attempted"] += 1
            item = s.cleanup(store, identity, providers, at=at, now=now, budget=budget)
            if type(item) is not dict or item.get("job_id") != identity:
                raise c.ContractError("cleanup returned another record")
        except Exception as exc:
            if not ps._transient(exc):
                raise LaunchDiscoveryInterrupted(finish("operator_required")) from exc
            state["failures"] += 1
            state["failed_at"] = at
            state["next_at"] = min(at + 2 ** state["failures"], 2**63 - 1)
            return finish("retry_limit" if state["failures"] == MAX_FAILURES else "storage_unavailable")
        counts["fenced"] += item["fenced"]
        if item["outcome"] == "time_limit":
            return finish("time_limit")  # Keep the prior cursor: a rerun repeats this item idempotently.
        counts[item["outcome"]] += 1
        if item["outcome"] == "unproven":
            unproven.append({"job_id": identity, "code": item["code"]})
        elif item["outcome"] == "blocked":
            blocked.append({"job_id": identity, "code": item["code"]})
        if (item["outcome"] in ("pending_horizon", "stopping", "unproven", "blocked")
                and item["fence_at"] is not None and at - item["fence_at"] > OVERDUE_SEC):
            overdue.append(identity)
        state.update(after=page["next"], failures=0, next_at=0, failed_at=None)
    return finish("item_limit")
