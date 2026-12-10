"""Compute-budget holds and teardown for one admitted benchmark attempt (Arena C2); no provider calls.

One ledger per bound session intent (`admission.bind`), in `benchmark_budgets/{session_id}`. Its caps
are the intent's frozen edition budget: `compute_micro_usd` is a hard cap on what GymHub pays for;
`model_micro_usd` is the entrant's own (bring-your-own) model spend, which GymHub cannot meter, so it
is declared, compared with the cap and never invented: unknown stays null, never 0.

    hold     before starting anything billable (a sandbox, a verification): reserve its worst-case
             cost atomically. Refused when held + charged + this hold would pass the cap, or the
             attempt's deadline has passed. Idempotent by hold key.
    settle   at teardown: replace the hold with the measured cost (or None: unknown, so the whole
             hold is charged). Late measurements of an expired hold replace its worst-case charge.
    expire   any transaction moves a hold past its lease to "expired" and charges it in full: the
             worker died or never reported; the resource may still be running.
    teardown what an executor must stop now: expired holds, and every open hold after the deadline.

Trust boundary: this is reservation accounting, not a runtime cost limiter by itself. Callers must
authenticate the entrant or worker, pass trusted board time, size each hold at the resource's worst case
(its lease at its price), refuse to start a resource whose hold was refused, and confirm a resource is
stopped before settling it. Every operation re-derives the attempt's context from its bound admission and
the frozen edition and task (`_intent`) and refuses a ledger or intent that does not match.

Transactions are pure and replace the whole document (Firestore may retry them). Nothing here starts,
stops or discovers resources, and nothing schedules `teardown`: an executor calls it when it acts.
"""

from __future__ import annotations

import copy
import re

from . import admission as a, contracts as c, editions as e

BUDGETS = "benchmark_budgets"
MAX_HOLDS = 64
MAX_LEASE_SEC = 3600
MAX_MEMBERS = 16
SESSION_ID = re.compile(r"bs_[0-9a-f]{64}\Z")
STATES = ("held", "settled", "expired")


def _session(value):
    c._match(SESSION_ID, value, "session ID")


def _amount(value, name):
    c._integer(value, 0, name)


def _intent(store, session_id):
    """The attempt's authoritative budget context, fail-closed.

    The stored intent is not trusted by itself: its admission ledger must hold this session as a bound
    reservation, the ledger's context must equal what the frozen edition and immutable task give today
    (admission._context), and the intent must equal, canonically, what admission.materialize would write.
    Only then are its caps, admission time and deadline used."""
    ledger, entry = _admitted(store, session_id, lambda *scope: a._context(store, *scope))
    context = ledger["context"]
    caps = {"compute_micro_usd": context["constraints"]["compute_micro_usd"],
            "model_micro_usd": context["constraints"]["model_micro_usd"]}
    return {"session_id": session_id, "caps": caps, "admitted_at": entry["bound_at"], "deadline": entry["deadline"]}


def _admitted(store, session_id, derive):
    """(admission ledger, bound entry) of a session whose stored intent and admission context match
    `derive(edition_id, entrant_id, task_version_id)`, the schema-specific frozen context reader."""
    intent = store.get(a.INTENTS, session_id)
    if type(intent) is not dict or intent.get("kind") != "benchmark_session_intent" or intent.get("session_id") != session_id:
        raise e.Conflict("no admitted session intent")
    ledger_id, reservation_id = intent.get("ledger_id"), intent.get("reservation_id")
    c._match(a.HEX, ledger_id, "ledger ID")
    c._match(a.HEX, reservation_id, "reservation ID")
    ledger = a._ledger(store.get(a.LEDGERS, ledger_id), ledger_id)
    entry = ledger["entries"].get(reservation_id)
    if entry is None or entry["state"] != "bound" or entry["session_id"] != session_id:
        raise e.Conflict("session is not a bound admission")
    context = ledger["context"]
    fresh = derive(context["edition_id"], context["entrant_id"], context["task_version_id"])
    if c.canonical_json(fresh) != c.canonical_json(context):
        raise e.Conflict("admission context no longer matches the frozen edition and task")
    expected = {"schema": 1, "kind": "benchmark_session_intent", "session_id": session_id,
                "ledger_id": ledger_id, "reservation_id": reservation_id,
                **{key: context[key] for key in ("edition_id", "entrant_id", "task_version_id", "policy_digest")},
                "admitted_at": entry["bound_at"], "deadline": entry["deadline"], "constraints": context["constraints"]}
    if c.canonical_json(intent) != c.canonical_json(expected):
        raise e.Conflict("session intent does not match its admission")
    return ledger, entry


def _ledger(doc, session_id):
    """Validate/copy persisted state before every transaction; never mutate its input."""
    c._keys(doc, "schema kind session_id caps admitted_at deadline holds model", "budget ledger")
    c._header(doc, "benchmark_budget")
    if doc["session_id"] != session_id:
        raise c.ContractError("budget ledger identity mismatch")
    c._keys(doc["caps"], "compute_micro_usd model_micro_usd", "budget caps")
    for key, value in doc["caps"].items():
        _amount(value, key)
    a._time(doc["admitted_at"])
    a._time(doc["deadline"])
    holds = doc["holds"]
    if type(holds) is not dict or len(holds) > MAX_HOLDS:
        raise c.ContractError("invalid hold history")
    for hold_id, hold in holds.items():
        c._match(a.HEX, hold_id, "hold ID")
        c._keys(hold, "state resource micro_usd held_at expires_at settled_at measured charged", "hold")
        if hold["state"] not in STATES:
            raise c.ContractError("unknown hold state")
        a._opaque(hold["resource"], "resource ID")
        _amount(hold["micro_usd"], "hold amount")
        for key in ("held_at", "expires_at", "settled_at"):
            a._time(hold[key])
        if not doc["admitted_at"] <= hold["held_at"] < hold["expires_at"] <= doc["deadline"]:
            raise c.ContractError("hold outside the attempt")
        if hold["measured"] is not None:
            _amount(hold["measured"], "measured cost")
        _amount(hold["charged"], "charged cost")
        if hold["state"] == "held" and (hold["settled_at"] or hold["measured"] is not None or hold["charged"]):
            raise c.ContractError("open hold has a settlement")
        if hold["state"] == "expired" and (hold["settled_at"] or hold["measured"] is not None
                                           or hold["charged"] != hold["micro_usd"]):
            raise c.ContractError("expired hold must be unsettled and charged in full")
        if hold["state"] == "settled" and hold["settled_at"] < hold["held_at"]:
            raise c.ContractError("settlement predates its hold")
        if hold["state"] == "settled" and hold["charged"] != (
                hold["micro_usd"] if hold["measured"] is None else hold["measured"]):
            raise c.ContractError("settled charge must be the measured cost, else the hold")
    model = doc["model"]
    if type(model) is not dict or len(model) > MAX_MEMBERS:
        raise c.ContractError("invalid model declarations")
    for member, value in model.items():
        a._opaque(member, "member ID")
        _amount(value, "declared model cost")
    c.canonical_json(doc)
    return copy.deepcopy(doc)


def _expire(doc, at):
    for hold in doc["holds"].values():
        if hold["state"] == "held" and at >= hold["expires_at"]:
            hold.update(state="expired", charged=hold["micro_usd"])
    return doc


def _committed(doc):
    """Micro-USD the attempt may already cost: charges, plus every hold still open."""
    return sum(h["micro_usd"] if h["state"] == "held" else h["charged"] for h in doc["holds"].values())


def _open(current, base, create=True):
    if current is None:
        if not create:
            raise e.Conflict("no budget ledger")
        return {"schema": 1, "kind": "benchmark_budget", **base, "holds": {}, "model": {}}
    doc = _ledger(current, base["session_id"])
    if any(doc[key] != base[key] for key in ("caps", "admitted_at", "deadline")):
        raise e.Conflict("session intent changed under its budget ledger")
    return doc


def hold(store, session_id, hold_key, resource, micro_usd, *, at, lease_sec=600):
    """Reserve `micro_usd` for one billable resource before it starts. Replayed keys never hold twice."""
    _session(session_id)
    a._opaque(hold_key, "hold key")
    a._opaque(resource, "resource ID")
    _amount(micro_usd, "hold amount")
    a._time(at)
    if type(lease_sec) is not int or not 1 <= lease_sec <= MAX_LEASE_SEC:
        raise c.ContractError(f"hold lease must be 1..{MAX_LEASE_SEC} seconds")
    base = _intent(store, session_id)
    hold_id = a._hash({"hold_key": hold_key})

    def claim(current):
        doc = _expire(_open(current, base), at)
        if hold_id in doc["holds"]:
            existing = doc["holds"][hold_id]
            if existing["resource"] != resource or existing["micro_usd"] != micro_usd:
                raise e.Conflict("hold key already used for a different resource or amount")
            return doc
        if not doc["admitted_at"] <= at < doc["deadline"]:
            raise e.Conflict("attempt deadline has passed or board time is before admission")
        if len(doc["holds"]) >= MAX_HOLDS:
            raise e.Conflict("hold history is full")
        if _committed(doc) + micro_usd > doc["caps"]["compute_micro_usd"]:
            raise e.Conflict("compute budget exhausted")
        doc["holds"][hold_id] = {"state": "held", "resource": resource, "micro_usd": micro_usd, "held_at": at,
                                 "expires_at": min(at + lease_sec, doc["deadline"]), "settled_at": 0,
                                 "measured": None, "charged": 0}
        return _ledger(doc, session_id)

    saved = store.transact(BUDGETS, session_id, claim)
    return {"session_id": session_id, "hold_id": hold_id, **saved["holds"][hold_id]}


def settle(store, session_id, hold_id, measured, *, at):
    """Close a hold at teardown. `measured` micro-USD, or None when the provider reported nothing (the
    whole hold is charged). A measurement above the hold is recorded as is: money already spent is
    never capped away; it shows as an overrun. Repeating the same settlement is a no-op."""
    _session(session_id)
    c._match(a.HEX, hold_id, "hold ID")
    if measured is not None:
        _amount(measured, "measured cost")
    a._time(at)
    base = _intent(store, session_id)

    def close(current):
        doc = _expire(_open(current, base, create=False), at)
        entry = doc["holds"].get(hold_id)
        if entry is None:
            raise e.Conflict("unknown hold")
        if entry["state"] == "settled":
            if entry["measured"] != measured:
                raise e.Conflict("hold already settled with a different cost")
            return doc
        if at < entry["held_at"]:
            raise e.Conflict("board time went backwards")  # also keeps settled_at >= held_at
        entry.update(state="settled", settled_at=at, measured=measured,
                     charged=entry["micro_usd"] if measured is None else measured)
        return _ledger(doc, session_id)

    saved = store.transact(BUDGETS, session_id, close)
    return {"session_id": session_id, "hold_id": hold_id, **saved["holds"][hold_id]}


def declare_model(store, session_id, member, micro_usd, *, at):
    """An entrant member's cumulative own-model spend. The highest value counts, so retries never add."""
    _session(session_id)
    a._opaque(member, "member ID")
    _amount(micro_usd, "declared model cost")
    a._time(at)
    base = _intent(store, session_id)

    def add(current):
        doc = _expire(_open(current, base), at)
        if at < doc["admitted_at"]:
            raise e.Conflict("board time is before admission")
        if member not in doc["model"] and len(doc["model"]) >= MAX_MEMBERS:
            raise e.Conflict("too many declaring members")
        doc["model"][member] = max(doc["model"].get(member, 0), micro_usd)
        return _ledger(doc, session_id)

    return usage(store.transact(BUDGETS, session_id, add))


def teardown(store, session_id, *, at):
    """Holds whose resources must be stopped now, after expiring stale leases. The caller stops each
    resource, then settles it (None when it cannot measure). Bounded: one ledger, at most MAX_HOLDS."""
    _session(session_id)
    a._time(at)
    base = _intent(store, session_id)

    def sweep(current):
        doc = _open(current, base, create=False)
        if at < doc["admitted_at"]:
            raise e.Conflict("board time is before admission")
        return _expire(doc, at)

    doc = store.transact(BUDGETS, session_id, sweep)
    past_deadline = at >= doc["deadline"]
    return [{"hold_id": hold_id, "resource": h["resource"], "state": h["state"]}
            for hold_id, h in sorted(doc["holds"].items())
            if h["state"] == "expired" or (h["state"] == "held" and past_deadline)]


def usage(doc):
    """The result's cost block. compute: charged (settled + expired); held: still open. model: the sum
    of declarations, or None when nobody declared (unknown, never 0). over: caps exceeded."""
    holds = doc["holds"].values()
    compute = sum(h["charged"] for h in holds if h["state"] != "held")
    held = sum(h["micro_usd"] for h in holds if h["state"] == "held")
    model = sum(doc["model"].values()) if doc["model"] else None
    over = []
    if compute + held > doc["caps"]["compute_micro_usd"]:
        over.append("compute_micro_usd")
    if model is not None and model > doc["caps"]["model_micro_usd"]:
        over.append("model_micro_usd")
    return {"compute_micro_usd": compute, "held_micro_usd": held, "model_micro_usd": model,
            "unmeasured_holds": sum(1 for h in holds if h["state"] == "expired"
                                    or (h["state"] == "settled" and h["measured"] is None)),
            "caps": dict(doc["caps"]), "over": over}


def read(store, session_id):
    """usage() of the attempt's ledger, None before its first hold or declaration; the ledger is checked
    against its admission like every other operation."""
    _session(session_id)
    base = _intent(store, session_id)
    current = store.get(BUDGETS, session_id)
    return None if current is None else usage(_open(current, base, create=False))
