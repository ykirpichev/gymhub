"""Bounded, board-internal, READ-ONLY integrity audit of Arena records the due queries can miss (Arena C2).

`expiry.run_slice` and `launch_discovery.run_slice` find work only through `Store.due_page`, whose
equality filters and integer range on a due field can skip malformed records. Other malformed
records match the query but fail its strict reader. This audit walks one collection in document-ID order
(`Store.id_page`: no filter, no due field) and strictly validates every target record it sees, so
such a record is reported instead of silently waiting forever.

No scheduler, route, provider, flag or enablement; never feed public input to this helper. It makes
no state write and no repair: no expiry, fence, reschedule, confirmation, job lease, result,
publication or settlement call, and its only storage call is `id_page`. The caller owns the trusted
board clock, the durable per-phase continuation, backoff scheduling, operator alerts and any repair.

One slice audits exactly one caller-named phase:

    launches  benchmark_launches: every document is a target; `launches.launch` must accept it
              (a live record or a tombstone).
    jobs      jobs: benchmark targets are recognised by unmistakable signals (a `bj_` ID, a
              `benchmark_*` kind, action or status, `requires.benchmark`, or exact integer schema 2);
              schema 2 must pass `completion_v2._job` and schema 1 `completion._job`. Other jobs are
              counted as ordinary and not read further. Conflicting signals are reported as ambiguous.

Reports carry fixed codes, counts and job IDs that match the benchmark job-ID pattern, never raw
documents, exception text, sessions, entrants or other payload. An ID that does not match the
pattern is only counted. A corrupt record is reported and the cursor moves past it, so it cannot
stall the pass. The continuation holds the last consumed document ID verbatim (it must, to resume):
it is private durable state, not a report, and must not be logged or published.

Coverage limits. One slice covers at most `max_items` documents. `exhausted` means the cursor
reached the end of the ID order, not that the collection is healthy: pages are not a snapshot, so a
record inserted (or rewritten) behind the cursor during a pass is seen only by a later pass from
the start. Neither a slice nor a pass is a collection-wide integrity claim (`snapshot` is always
false). Documents whose IDs the store cannot page from (`store._page_id`; possible only in SQLite)
stop the audit for an operator.
"""
from __future__ import annotations

import time

from . import (admission as a, completion as q, completion_v2 as w, contracts as c, launches as l,
               persistence as ps)

PHASES = {"launches": l.LAUNCHES, "jobs": q.JOBS}
KIND = "benchmark_integrity_scan"
STATE_KEYS = frozenset("schema kind phase started_at after failures next_at failed_at".split())
MAX_ITEMS = 500
MAX_PAGE = 100
MAX_SECONDS = 30
MAX_FAILURES = 8
CODES = ("not_object", "schema", "kind", "identity", "status", "requires", "due_field", "invalid",
         "validator_error", "ambiguous")  # finding codes: fixed slugs, never reader messages
_REQUIRES = {1: {"benchmark": "completion@1"}, 2: w.REQUIRES}


class IntegrityInterrupted(RuntimeError):
    """Operator stop with safe partial progress; the private cause must not enter public logs."""

    def __init__(self, report):
        super().__init__("benchmark integrity audit requires operator attention")
        self.report = report


def _phase(phase):
    if type(phase) is not str or phase not in PHASES:
        raise c.ContractError("integrity phase must be 'launches' or 'jobs'")
    return PHASES[phase]


def _cursor(value):
    if value is None:
        return None
    if type(value) is not dict or set(value) != {"scope", "id"}:
        raise c.ContractError("integrity cursor: expected exactly scope id")
    c._match(a.HEX, value["scope"], "cursor scope")
    if type(value["id"]) is not str or not value["id"]:
        raise c.ContractError("integrity cursor: invalid document ID")  # the store checks the rest
    return {"scope": value["scope"], "id": value["id"]}


def _state(value, phase, at):
    """A fresh copy of a valid continuation. Not via canonical JSON: a stored ID may be non-NFC."""
    if value is None:
        return {"schema": 1, "kind": KIND, "phase": phase, "started_at": at, "after": None,
                "failures": 0, "next_at": 0, "failed_at": None}
    if type(value) is not dict or set(value) != STATE_KEYS:
        raise c.ContractError("integrity continuation: unexpected keys")
    if type(value["schema"]) is not int or value["schema"] != 1 or value["kind"] != KIND:
        raise c.ContractError(f"expected {KIND} schema 1")
    if value["phase"] != phase:
        raise c.ContractError("integrity continuation belongs to another phase")
    for key in ("started_at", "next_at", "failures"):
        a._time(value[key])
    if value["started_at"] > at or value["failures"] > MAX_FAILURES:
        raise c.ContractError("invalid integrity clock or failure count")
    if (value["failures"] == 0) != (value["next_at"] == 0):
        raise c.ContractError("inconsistent integrity backoff")
    if value["failures"]:
        a._time(value["failed_at"])
        if (not value["started_at"] <= value["failed_at"] <= at
                or value["next_at"] != min(value["failed_at"] + 2 ** value["failures"], 2**63 - 1)):
            raise c.ContractError("integrity backoff differs from failure time")
    elif value["failed_at"] is not None:
        raise c.ContractError("unexpected integrity failure time")
    return {**{key: value[key] for key in STATE_KEYS}, "after": _cursor(value["after"])}


def _page(page, state, limit):
    """The page's items, checked against the request; raises ContractError on a misbehaving store."""
    if type(page) is not dict or set(page) != {"items", "next"} or type(page["items"]) is not list:
        raise c.ContractError("malformed integrity page")
    items = page["items"]
    if len(items) > limit:
        raise c.ContractError("integrity page exceeds its limit")
    cursor = state["after"]
    last = None if cursor is None else cursor["id"].encode("utf-8")
    for item in items:
        if not isinstance(item, (list, tuple)) or len(item) != 2 or type(item[0]) is not str:
            raise c.ContractError("malformed integrity page item")
        try:
            key = item[0].encode("utf-8")
        except UnicodeEncodeError as exc:
            raise c.ContractError("integrity page holds an unencodable ID") from exc
        if last is not None and key <= last:
            raise c.ContractError("integrity page is not after its cursor in ID order")
        last = key
    following = page["next"]
    if len(items) < limit:
        if following is not None:
            raise c.ContractError("short integrity page carries a cursor")
        return items, None
    following = _cursor(following)
    if following is None or following["id"] != items[-1][0]:
        raise c.ContractError("integrity page cursor differs from its last item")
    if cursor is not None and following["scope"] != cursor["scope"]:
        raise c.ContractError("integrity page cursor changed scope")
    return items, following


def _exact(value, expected):
    return type(value) is int and value == expected


def _time_ok(value):
    return type(value) is int and 0 <= value < 2**63


def _validated(check, *args):
    """Run a pure strict reader: None if it accepts, else a fixed code (never its message)."""
    try:
        check(*args)
    except c.ContractError:
        return "invalid"
    except Exception:  # noqa: BLE001 - a reader bug on hostile data must be reported, not stall the pass
        return "validator_error"
    return None


def _launch(identity, doc):
    """(outcome, code) of one launch document whose ID is a valid job ID."""
    if type(doc) is not dict:
        return "invalid", "not_object"
    if not _exact(doc.get("schema"), 1):
        return "invalid", "schema"
    if doc.get("kind") not in (l.KIND, l.TOMBSTONE):
        return "invalid", "kind"
    if doc.get("job_id") != identity:
        return "invalid", "identity"
    code = _validated(l.launch, doc, identity)
    if code is None:
        return ("tombstone" if doc["kind"] == l.TOMBSTONE else "valid"), None
    if doc["kind"] == l.KIND and code == "invalid":
        # The record is valid with some other due time derived from its own fields: only `due_at`
        # is wrong (missing, malformed or inconsistent), which is what evades discovery's query.
        fence, auth = doc.get("fence"), doc.get("authorization")
        candidates = [None] + [holder.get(key) for holder, key in (
            (fence, "at"), (auth, "deadline"), (auth, "start_by")) if type(holder) is dict]
        for due in candidates:
            if (due is None or _time_ok(due)) and _validated(l.launch, {**doc, "due_at": due}, identity) is None:
                return "invalid", "due_field"
    return "invalid", code


def _signals(doc):
    """Benchmark signals of a job document (any one makes it an audit target)."""
    if type(doc) is not dict:
        return False
    requires = doc.get("requires")
    return (any(isinstance(doc.get(key), str) and doc[key].startswith("benchmark_")
                for key in ("kind", "action", "status"))
            or (isinstance(requires, dict) and "benchmark" in requires)
            or _exact(doc.get("schema"), 2))


def _job(identity, doc):
    """(outcome, code) of one benchmark-target job document whose ID is a valid job ID."""
    if type(doc) is not dict:
        return "invalid", "not_object"
    if not _signals(doc):
        return "ambiguous", "ambiguous"  # a benchmark job ID holding something that is not a benchmark job
    schema = doc.get("schema")
    if not (_exact(schema, 1) or _exact(schema, 2)):
        return "invalid", "schema"
    if doc.get("kind") != "benchmark_completion_job":
        return "invalid", "kind"
    if doc.get("id") != identity:
        return "invalid", "identity"
    code = _validated(w._job if schema == 2 else q._job, doc, identity)  # looked up at call time
    if code is None:
        return ("valid" if schema == 2 else "valid_v1"), None
    if code != "invalid":
        return "invalid", code
    # Name the field that keeps the record out of a due query when that is visible from the document.
    status = doc.get("status")
    if type(status) is not str or status not in q.STATES:
        return "invalid", "status"
    if doc.get("requires") != _REQUIRES[schema]:
        return "invalid", "requires"
    if schema == 2:
        holder, field = {"benchmark_queued": ("grant", "start_by"),
                         "benchmark_running": ("lease", "expires_at")}.get(status, (None, None))
        value = doc.get(holder) if holder else None
        if holder and (type(value) is not dict or not _time_ok(value.get(field))):
            return "invalid", "due_field"
    return "invalid", code


def _classify(phase, identity, doc):
    """(outcome, code, reportable ID or None) of one document; pure, never raises on stored data.

    `outcome` names the count it adds to; `code` is set for invalid and ambiguous documents."""
    valid_id = type(identity) is str and q.JOB_ID.fullmatch(identity) is not None
    if phase == "launches":
        if not valid_id:
            return "malformed_id", None, None
        outcome, code = _launch(identity, doc)
        return outcome, code, identity
    named = type(identity) is str and identity.startswith("bj_")
    if not named:
        # Benchmark content under an ordinary job ID, or a document too broken to tell, is ambiguous.
        if _signals(doc) or type(doc) is not dict:
            return "ambiguous", "ambiguous", None
        return "ordinary", None, None
    if not valid_id:
        return "malformed_id", None, None
    outcome, code = _job(identity, doc)
    return outcome, code, identity


def run_slice(store, *, phase, at, continuation=None, max_items=100, page_size=20, max_seconds=5,
              clock=time.monotonic):
    """Audit at most `max_items` documents of one phase's collection; return counts, findings and the
    continuation. READ-ONLY: the only storage call is `store.id_page`.

    Each query asks for `min(page_size, items left)` documents, so a slice makes at most
    `ceil(max_items / page_size) + 1` queries. `max_seconds` is cooperative, checked before each
    query (validation of a fetched page is pure and bounded by its size, and always completes, so
    a fetched page is always consumed). Reasons: `exhausted` (end of the ID order; start the next
    pass with continuation None), `item_limit`, `time_limit`, `backoff`, `storage_unavailable` and
    `retry_limit` (persistence._transient errors keep the last consumed cursor, backoff 2..128 s,
    the eighth consecutive failure stops; no I/O before `next_at` or after the limit). A malformed
    page, an unpageable ID or any other error raises IntegrityInterrupted with the partial report.
    `findings` lists `{job_id, code}` for records with a valid job ID; corrupt IDs only count.
    """
    collection = _phase(phase)
    a._time(at)
    if type(max_items) is not int or not 1 <= max_items <= MAX_ITEMS:
        raise c.ContractError("integrity item limit must be 1..500")
    if type(page_size) is not int or not 1 <= page_size <= MAX_PAGE:
        raise c.ContractError("integrity page size must be 1..100")
    if type(max_seconds) is not int or not 1 <= max_seconds <= MAX_SECONDS:
        raise c.ContractError("integrity time limit must be 1..30 seconds")
    state = _state(continuation, phase, at)
    outcomes = ("valid", "tombstone") if phase == "launches" else ("valid", "valid_v1", "ordinary")
    counts = {"queries": 0, "inspected": 0, **{key: 0 for key in outcomes},
              "invalid": 0, "malformed_id": 0, "ambiguous": 0}
    findings = []

    def finish(reason):
        return {"reason": reason, "phase": phase, "snapshot": False, "continuation": state,
                "counts": dict(counts), "findings": list(findings)}

    if state["failures"] == MAX_FAILURES:
        return finish("retry_limit")
    if at < state["next_at"]:
        return finish("backoff")
    deadline = clock() + max_seconds
    while counts["inspected"] < max_items:
        if clock() >= deadline:
            return finish("time_limit")
        limit = min(page_size, max_items - counts["inspected"])
        try:
            counts["queries"] += 1
            items, following = _page(store.id_page(collection, limit=limit, after=state["after"]), state, limit)
        except Exception as exc:
            if not ps._transient(exc):
                raise IntegrityInterrupted(finish("operator_required")) from exc
            state["failures"] += 1
            state["failed_at"] = at
            state["next_at"] = min(at + 2 ** state["failures"], 2**63 - 1)
            return finish("retry_limit" if state["failures"] == MAX_FAILURES else "storage_unavailable")
        for identity, doc in items:
            outcome, code, reported = _classify(phase, identity, doc)
            counts["inspected"] += 1
            counts[outcome] += 1
            if code is not None and reported is not None:
                findings.append({"job_id": reported, "code": code})
        state.update(failures=0, next_at=0, failed_at=None)
        if following is None:
            state = None
            return finish("exhausted")
        state["after"] = following
    return finish("item_limit")
