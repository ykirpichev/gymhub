"""Schema-2 compute-budget ledger for rule post-submission-window@1 (Arena C2); board-internal only.

Implements the budget-ledger slice of docs/design/arena/verification-window.md. There is no route,
scheduler, dispatcher, provider or executor call here: nothing in this module can launch, stop or
discover a resource, and nothing enables schema 2. Every existing gate stays: `editions.freeze` and
`admission._context` refuse schema 2, so real v2 sessions cannot be admitted, and the v1 helpers in
`budgets`, `persistence` and `completion` refuse v2 sessions. Only synthetic test fixtures create v2
admission records today.

One ledger per bound schema-2 session, in `benchmark_budgets/{session_id}` (schema 2; schema-1 ledgers
are refused here and schema-2 ledgers are refused by `budgets`; nothing is migrated):

    hold_workspace     a workspace resource; I1: K + a + H*(1 - n_v) <= C, before D, 63 slots
    hold_verification  the single verification hold: exactly H, opens the receipt window, before S,
                       expires at VD; I2: K + H <= C
    fence              cancellation/account deletion: monotonic, first reason and time win, refuses
                       every new hold; works before any hold exists
    settle             workspace: as schema 1. Verification before VD: only with a stopped job (below)
    teardown           what an executor must stop now, by hold kind
    declare_model      as schema 1; unknown model spend stays null
    usage / read       schema-1 totals plus a breakdown by kind and per-hold overruns

Context. Each call re-derives the frozen schema-2 policy/task context through the private read
validator `admission._frozen_context(schema=2)`, checks the bound admission and immutable intent
(`budgets._admitted`), derives `terms` from the policy and task, and, before the transaction, takes a
validated snapshot of the result journal's immutable receipt (`persistence._journal`). The callback
is a pure function of that snapshot and the budget document; it does not read other documents and this
module does not claim cross-document atomicity. A ledger whose terms or window differ from the
re-derived ones is refused, never repaired.

Trust boundary. Callers authenticate the entrant/worker/operator and pass trusted board time. No
pricing profile or execution-authorization registry exists yet: `hold_verification` takes a
caller-validated executor envelope and only checks `envelope <= H`; the value is not stored and is not
evidence of anything. A hold (new or replayed) is accounting, never launch authorization. `settle`
requires the caller to assert that the resource stopped or never launched; that assertion is not
verified here.

Early verification settlement (before VD) needs a validated schema-2 completion job snapshot
(`completion_v2`) that can never execute again: cancelled, cleanup, finishing with accepted
evidence, or terminal, plus the caller's stop assertion. Without such a job (none committed, queued,
running or corrupt) the hold stays reserved until VD and late settlement then replaces the full
expiry charge. The job snapshot is a cross-document read, not a fence/create/start barrier.
Provider cleanup by resource ID (the hold key) must not depend on this ledger, whose reads fail
closed on corrupt context.
"""

from __future__ import annotations

import copy

from . import admission as a, budgets as b, completion as q, contracts as c, editions as e, persistence as p

BUDGETS = b.BUDGETS
SCHEMA = 2
RULE = "post-submission-window@1"
MAX_HOLDS = b.MAX_HOLDS  # 64, one slot kept for the verification hold
MAX_WORKSPACE_HOLDS = MAX_HOLDS - 1
MAX_LEASE_SEC = b.MAX_LEASE_SEC  # workspace holds only; the verification hold expires at VD
KINDS = ("workspace", "verification")
FENCE_REASONS = ("cancelled", "account_deleted")
STOP_EVIDENCE = ("stopped", "never_launched")
LEDGER_KEYS = "schema kind session_id caps admitted_at deadline terms window fence holds model"
HOLD_KEYS = "state kind job_id resource micro_usd held_at expires_at settled_at measured charged"
TERM_KEYS = "rule verify_sec queue_sec max_grants grant_micro_usd"
WINDOW_KEYS = "window_id artifact_digest submitted_at start_by deadline"


def _bound(value, name):
    """A derived integer that will be stored must fit before it is written."""
    if type(value) is not int or not 0 <= value < 2**63:
        raise c.ContractError(f"{name} does not fit a signed 64-bit integer")
    return value


def verification_identity(session_id):
    """Deterministic (job ID, hold key, hold ID, resource ID) of the session's single verification.
    The resource ID is exactly the hold key; no caller can choose it."""
    b._session(session_id)
    job = q.job_id(session_id, None)
    key = q.hold_key(job)
    return {"job_id": job, "hold_key": key, "hold_id": a._hash({"hold_key": key}), "resource": key}


def window(session_id, terms, receipt):
    """The immutable window derived from a validated receipt: S = s + Q, VD = s + Q + V."""
    s = receipt["submitted_at"]
    return {"window_id": "bw_" + a._hash({"session_id": session_id, "artifact_digest": receipt["artifact_digest"],
                                          "submitted_at": s}),
            "artifact_digest": receipt["artifact_digest"], "submitted_at": s,
            "start_by": _bound(s + terms["queue_sec"], "verification start deadline"),
            "deadline": _bound(s + terms["queue_sec"] + terms["verify_sec"], "verification window deadline")}


def _context(store, session_id):
    """The session's frozen schema-2 budget context, validated before any transaction.

    Reads (not atomically with each other or with the budget transaction): intent, admission ledger,
    frozen edition, immutable task and result journal. Returns the base ledger fields plus the
    receipt-derived window (None before a receipt)."""
    b._session(session_id)
    frozen = {}

    def derive(edition_id, entrant_id, task_version_id):
        context, frozen["policy"], frozen["manifest"] = a._frozen_context(
            store, edition_id, entrant_id, task_version_id, schema=2)
        return context

    ledger, entry = b._admitted(store, session_id, derive)
    context = ledger["context"]
    terms = c.verification_terms(frozen["policy"], frozen["manifest"])
    if terms["rule"] != RULE or terms["max_grants"] != 1:
        raise c.ContractError("unsupported verification rule")
    # The session ID is derived from the reservation ID, so exactly one bound entry names it.
    reservation_id = next(key for key, value in ledger["entries"].items() if value is entry)
    journal = p._journal(store.get(p.JOURNALS, session_id), ledger, entry, reservation_id,
                         frozen["policy"], frozen["manifest"])
    receipt = journal["receipt"]
    return {"session_id": session_id,
            "caps": {"compute_micro_usd": context["constraints"]["compute_micro_usd"],
                     "model_micro_usd": context["constraints"]["model_micro_usd"]},
            "admitted_at": entry["bound_at"], "deadline": entry["deadline"], "terms": terms,
            "window": None if receipt is None else window(session_id, terms, receipt)}


def _ledger(doc, session_id):
    """Validate/copy a persisted schema-2 ledger before every transaction; never mutate its input."""
    c._keys(doc, LEDGER_KEYS, "budget ledger v2")
    if type(doc["schema"]) is not int or doc["schema"] != SCHEMA or doc["kind"] != "benchmark_budget":
        raise c.ContractError("expected benchmark_budget schema 2")
    if doc["session_id"] != session_id:
        raise c.ContractError("budget ledger identity mismatch")
    c._keys(doc["caps"], "compute_micro_usd model_micro_usd", "budget caps")
    for key, value in doc["caps"].items():
        b._amount(value, key)
    cap = doc["caps"]["compute_micro_usd"]
    a._time(doc["admitted_at"])
    a._time(doc["deadline"])
    if doc["deadline"] <= doc["admitted_at"]:
        raise c.ContractError("attempt deadline precedes admission")

    terms = doc["terms"]
    c._keys(terms, TERM_KEYS, "verification terms")
    if terms["rule"] != RULE:
        raise c.ContractError("unsupported verification rule")
    for key in ("verify_sec", "queue_sec", "max_grants", "grant_micro_usd"):
        c._integer(terms[key], 1, key)
    if (not 60 <= terms["queue_sec"] <= 3600 or terms["max_grants"] != 1
            or terms["queue_sec"] + terms["verify_sec"] > c.MAX_WINDOW_SEC
            or not terms["grant_micro_usd"] <= cap <= c.MAX_MICRO_USD):
        raise c.ContractError("invalid verification terms")
    grant = terms["grant_micro_usd"]

    span = doc["window"]
    if span is not None:
        c._keys(span, WINDOW_KEYS, "verification window")
        c._match(c.SHA256, span["artifact_digest"], "artifact digest")
        for key in ("submitted_at", "start_by", "deadline"):
            a._time(span[key])
        if not doc["admitted_at"] <= span["submitted_at"] < doc["deadline"]:
            raise c.ContractError("receipt outside the admitted attempt")
        if span != window(session_id, terms, span):
            raise c.ContractError("verification window is not derived from its receipt")

    fence = doc["fence"]
    if fence is not None:
        c._keys(fence, "reason at", "budget fence")
        if type(fence["reason"]) is not str or fence["reason"] not in FENCE_REASONS:
            raise c.ContractError("unknown fence reason")
        a._time(fence["at"])
        if fence["at"] < doc["admitted_at"]:
            raise c.ContractError("fence predates admission")

    holds = doc["holds"]
    if type(holds) is not dict or len(holds) > MAX_HOLDS:
        raise c.ContractError("invalid hold history")
    verification = verification_identity(session_id)
    counts = {kind: 0 for kind in KINDS}
    for hold_id, hold in holds.items():
        c._match(a.HEX, hold_id, "hold ID")
        c._keys(hold, HOLD_KEYS, "hold")
        if hold["state"] not in b.STATES:
            raise c.ContractError("unknown hold state")
        if type(hold["kind"]) is not str or hold["kind"] not in KINDS:
            raise c.ContractError("unknown hold kind")
        counts[hold["kind"]] += 1
        a._opaque(hold["resource"], "resource ID")
        b._amount(hold["micro_usd"], "hold amount")
        for key in ("held_at", "expires_at", "settled_at"):
            a._time(hold[key])
        if hold["kind"] == "workspace":
            if hold["job_id"] is not None:
                raise c.ContractError("workspace hold cannot name a job")
            if hold_id == verification["hold_id"] or hold["resource"] == verification["resource"]:
                raise c.ContractError("workspace hold uses the verification identity")
            if not doc["admitted_at"] <= hold["held_at"] < hold["expires_at"] <= doc["deadline"]:
                raise c.ContractError("hold outside the attempt")
        else:
            if (span is None or hold_id != verification["hold_id"] or hold["job_id"] != verification["job_id"]
                    or hold["resource"] != verification["resource"] or hold["micro_usd"] != grant):
                raise c.ContractError("verification hold is not bound to the session's window and job")
            if not span["submitted_at"] <= hold["held_at"] < span["start_by"] or hold["expires_at"] != span["deadline"]:
                raise c.ContractError("verification hold outside its window")
        if hold["measured"] is not None:
            b._amount(hold["measured"], "measured cost")
        b._amount(hold["charged"], "charged cost")
        if hold["state"] == "held" and (hold["settled_at"] or hold["measured"] is not None or hold["charged"]):
            raise c.ContractError("open hold has a settlement")
        if hold["state"] == "expired" and (hold["settled_at"] or hold["measured"] is not None
                                           or hold["charged"] != hold["micro_usd"]):
            raise c.ContractError("expired hold must be unsettled and charged in full")
        if hold["state"] == "settled":
            if hold["settled_at"] < hold["held_at"]:
                raise c.ContractError("settlement predates its hold")
            if hold["charged"] != (hold["micro_usd"] if hold["measured"] is None else hold["measured"]):
                raise c.ContractError("settled charge must be the measured cost, else the hold")
            # A verification hold may be settled before VD only through `settle`'s job-snapshot check;
            # a privileged rewrite of this document is not detectable here (see the design, test 12).
    if counts["workspace"] > MAX_WORKSPACE_HOLDS or counts["verification"] > 1:
        raise c.ContractError("hold slots exceeded")

    if (span is not None) != (counts["verification"] == 1):
        raise c.ContractError("verification window requires its single hold")

    model = doc["model"]
    if type(model) is not dict or len(model) > b.MAX_MEMBERS:
        raise c.ContractError("invalid model declarations")
    for member, value in model.items():
        a._opaque(member, "member ID")
        b._amount(value, "declared model cost")
    c.canonical_json(doc)
    usage(doc)  # Refuse unrepresentable reported totals before a transaction can commit.
    return copy.deepcopy(doc)


def _open(current, base, create=True):
    """The validated ledger for this snapshot. Pure: depends only on `current` and `base`."""
    if current is None:
        if not create:
            raise e.Conflict("no budget ledger")
        return _ledger({"schema": SCHEMA, "kind": "benchmark_budget", "session_id": base["session_id"],
                        **{key: copy.deepcopy(base[key]) for key in ("caps", "admitted_at", "deadline", "terms")},
                        "window": None, "fence": None, "holds": {}, "model": {}}, base["session_id"])
    doc = _ledger(current, base["session_id"])
    if any(doc[key] != base[key] for key in ("caps", "admitted_at", "deadline", "terms")):
        raise e.Conflict("session context changed under its budget ledger")
    if doc["window"] is not None and doc["window"] != base["window"]:
        raise e.Conflict("verification window no longer matches the accepted receipt")
    return doc


def _expire(doc, at):
    return b._expire(doc, at)


def _committed(doc):
    """K: every open or expired hold at its amount, every settled hold at its charge (exact ints)."""
    return b._committed(doc)


def _verification_holds(doc):
    return sum(hold["kind"] == "verification" for hold in doc["holds"].values())


def _result(doc, hold_id):
    return {"session_id": doc["session_id"], "hold_id": hold_id, **doc["holds"][hold_id],
            "window": doc["window"], "fence": doc["fence"]}


def hold_workspace(store, session_id, hold_key, resource, micro_usd, *, at, lease_sec=600):
    """Reserve a workspace resource's worst case, keeping H free until the verification hold exists.

    A replayed key returns the same hold, also after a fence (the result carries `fence`; a replay
    is accounting recovery, not permission to launch)."""
    b._session(session_id)
    a._opaque(hold_key, "hold key")
    a._opaque(resource, "resource ID")
    b._amount(micro_usd, "hold amount")
    a._time(at)
    if type(lease_sec) is not int or not 1 <= lease_sec <= MAX_LEASE_SEC:
        raise c.ContractError(f"hold lease must be 1..{MAX_LEASE_SEC} seconds")
    hold_id = a._hash({"hold_key": hold_key})
    reserved = verification_identity(session_id)
    if hold_id == reserved["hold_id"] or resource == reserved["resource"]:
        raise e.Conflict("the verification hold key and resource are reserved")
    base = _context(store, session_id)

    def claim(current):
        doc = _expire(_open(current, base), at)
        existing = doc["holds"].get(hold_id)
        if existing is not None:
            if (existing["kind"], existing["resource"], existing["micro_usd"]) != ("workspace", resource, micro_usd):
                raise e.Conflict("hold key already used for a different kind, resource or amount")
            return _ledger(doc, session_id)
        if doc["fence"] is not None:
            raise e.Conflict("budget ledger is fenced")
        if not doc["admitted_at"] <= at < doc["deadline"]:
            raise e.Conflict("attempt deadline has passed or board time is before admission")
        if sum(h["kind"] == "workspace" for h in doc["holds"].values()) >= MAX_WORKSPACE_HOLDS:
            raise e.Conflict("workspace hold slots are full")
        reserve = doc["terms"]["grant_micro_usd"] * (1 - _verification_holds(doc))
        if _committed(doc) + micro_usd + reserve > doc["caps"]["compute_micro_usd"]:
            raise e.Conflict("compute budget exhausted (verification reserve kept)")
        doc["holds"][hold_id] = {"state": "held", "kind": "workspace", "job_id": None, "resource": resource,
                                 "micro_usd": micro_usd, "held_at": at,
                                 "expires_at": min(at + lease_sec, doc["deadline"]),
                                 "settled_at": 0, "measured": None, "charged": 0}
        return _ledger(doc, session_id)

    return _result(store.transact(BUDGETS, session_id, claim), hold_id)


def hold_verification(store, session_id, *, envelope_micro_usd, at):
    """Reserve exactly H for the session's single verifier and open its receipt window.

    `envelope_micro_usd` is the billable envelope E for the executor the caller has ALREADY
    authorized from a reviewed, immutable pricing profile. No such registry exists yet: this only
    refuses E > H; it neither stores nor authenticates E. Job, hold key and resource are derived.
    A replay returns the same hold, also after S or a fence; that is not launch authorization."""
    b._session(session_id)
    b._amount(envelope_micro_usd, "executor envelope")
    a._time(at)
    ids = verification_identity(session_id)
    base = _context(store, session_id)
    if base["window"] is None:
        raise e.Conflict("verification requires an accepted artifact receipt")
    if envelope_micro_usd > base["terms"]["grant_micro_usd"]:
        raise e.Conflict("executor envelope exceeds the verification reserve")

    def claim(current):
        doc = _expire(_open(current, base), at)
        existing = doc["holds"].get(ids["hold_id"])
        if existing is not None:
            return _ledger(doc, session_id)  # identity, amount and window are checked by _ledger
        if doc["fence"] is not None:
            raise e.Conflict("budget ledger is fenced")
        if _verification_holds(doc):
            raise e.Conflict("verification hold already exists")
        span = doc["window"] or base["window"]
        if not span["submitted_at"] <= at < span["start_by"]:
            raise e.Conflict("verification start allowance has passed or board time precedes the receipt")
        amount = doc["terms"]["grant_micro_usd"]
        if _committed(doc) + amount > doc["caps"]["compute_micro_usd"]:
            raise e.Conflict("compute budget cannot fit the verification hold")
        doc["window"] = copy.deepcopy(span)
        doc["holds"][ids["hold_id"]] = {"state": "held", "kind": "verification", "job_id": ids["job_id"],
                                        "resource": ids["resource"], "micro_usd": amount, "held_at": at,
                                        "expires_at": span["deadline"], "settled_at": 0, "measured": None,
                                        "charged": 0}
        return _ledger(doc, session_id)

    return _result(store.transact(BUDGETS, session_id, claim), ids["hold_id"])


def fence(store, session_id, reason, *, at):
    """Cancellation or account deletion: refuse every new hold from now on. Materializes the ledger
    if absent. Monotonic: the first reason and time are kept; later requests never change them.
    It does not cancel a job, stop a resource or settle anything."""
    b._session(session_id)
    if type(reason) is not str or reason not in FENCE_REASONS:
        raise c.ContractError("fence reason must be cancelled or account_deleted")
    a._time(at)
    base = _context(store, session_id)

    def write(current):
        doc = _open(current, base)
        if doc["fence"] is None:
            if at < doc["admitted_at"]:
                raise e.Conflict("board time is before admission")
            doc["fence"] = {"reason": reason, "at": at}
        return _ledger(_expire(doc, at), session_id)

    return store.transact(BUDGETS, session_id, write)["fence"]


def settle(store, session_id, hold_id, measured, *, stop_evidence, at):
    """Close a hold. `measured` micro-USD, or None (the hold is charged in full). An overrun is kept.

    `stop_evidence` is the caller's trusted confirmation that the provider resource "stopped" or
    "never_launched"; it is required, not stored and not verified here, at any time.

    The verification hold before VD additionally needs a validated schema-2 completion job snapshot
    (`completion_v2._snapshot`, read before the budget transaction) in a state that can never execute
    again: cancelled, cleanup, finishing with accepted evidence, or terminal. A missing, queued,
    running or corrupt job refuses, and the hold stays reserved until VD. "never_launched" is refused
    for a job that started. At or after VD, late settlement needs no job snapshot."""
    b._session(session_id)
    c._match(a.HEX, hold_id, "hold ID")
    if measured is not None:
        b._amount(measured, "measured cost")
    if type(stop_evidence) is not str or stop_evidence not in STOP_EVIDENCE:
        raise c.ContractError("settlement requires stopped or never_launched provider evidence")
    a._time(at)
    base = _context(store, session_id)
    job = None
    early = (hold_id == verification_identity(session_id)["hold_id"] and base["window"] is not None
             and at < base["window"]["deadline"])
    if early:
        from . import completion_v2  # lazy: completion_v2 imports this module
        job = completion_v2._snapshot(store, session_id)

    def close(current):
        doc = _expire(_open(current, base, create=False), at)
        entry = doc["holds"].get(hold_id)
        if entry is None:
            raise e.Conflict("unknown hold")
        if entry["state"] == "settled":
            if entry["measured"] != measured:
                raise e.Conflict("hold already settled with a different cost")
            return _ledger(doc, session_id)
        if at < entry["held_at"]:
            raise e.Conflict("board time went backwards")
        if entry["kind"] == "verification" and at < entry["expires_at"]:
            if not early:  # unreachable for a ledger validated against `base`; fail closed anyway
                raise e.Conflict("early verification settlement needs a job snapshot")
            from . import completion_v2
            completion_v2._settleable(job, doc, hold_id, stop_evidence)
        entry.update(state="settled", settled_at=at, measured=measured,
                     charged=entry["micro_usd"] if measured is None else measured)
        return _ledger(doc, session_id)

    return _result(store.transact(BUDGETS, session_id, close), hold_id)


def declare_model(store, session_id, member, micro_usd, *, at):
    """An entrant member's cumulative own-model spend, as in schema 1 (highest value counts)."""
    b._session(session_id)
    a._opaque(member, "member ID")
    b._amount(micro_usd, "declared model cost")
    a._time(at)
    base = _context(store, session_id)

    def add(current):
        doc = _expire(_open(current, base), at)
        if at < doc["admitted_at"]:
            raise e.Conflict("board time is before admission")
        if member not in doc["model"] and len(doc["model"]) >= b.MAX_MEMBERS:
            raise e.Conflict("too many declaring members")
        doc["model"][member] = max(doc["model"].get(member, 0), micro_usd)
        return _ledger(doc, session_id)

    return usage(store.transact(BUDGETS, session_id, add))


def teardown(store, session_id, *, at):
    """Holds whose resources must be stopped now: expired holds, held workspace holds once at >= D,
    the verification hold once at >= VD (it is then expired), and every held hold once fenced.
    Listing is not cleanup: the executor stops each resource by its ID, then settles it."""
    b._session(session_id)
    a._time(at)
    base = _context(store, session_id)

    def sweep(current):
        doc = _open(current, base, create=False)
        if at < doc["admitted_at"]:
            raise e.Conflict("board time is before admission")
        return _ledger(_expire(doc, at), session_id)

    doc = store.transact(BUDGETS, session_id, sweep)
    fenced = doc["fence"] is not None

    def due(hold):
        if hold["state"] == "expired":
            return True
        if hold["state"] != "held":
            return False
        return fenced or (hold["kind"] == "workspace" and at >= doc["deadline"])

    return [{"hold_id": hold_id, "kind": h["kind"], "job_id": h["job_id"], "resource": h["resource"],
             "state": h["state"]} for hold_id, h in sorted(doc["holds"].items()) if due(h)]


def usage(doc):
    """Schema-1 totals (over = aggregate K > C, model over its cap) plus the reserve still kept, a
    breakdown by kind and `overrun_micro_usd` = sum(max(0, measured - micro_usd)). A per-hold overrun
    does not set `over` unless the aggregate exceeds C. Model spend is None until declared."""
    totals = b.usage(doc)
    kinds = {}
    for kind in KINDS:
        holds = [h for h in doc["holds"].values() if h["kind"] == kind]
        kinds[kind] = {"compute_micro_usd": sum(h["charged"] for h in holds if h["state"] != "held"),
                       "held_micro_usd": sum(h["micro_usd"] for h in holds if h["state"] == "held"),
                       "holds": len(holds)}
    overrun = sum(max(0, h["measured"] - h["micro_usd"]) for h in doc["holds"].values()
                  if h["state"] == "settled" and h["measured"] is not None)
    result = {**totals, "by_kind": kinds, "overrun_micro_usd": overrun,
            "reserved_micro_usd": doc["terms"]["grant_micro_usd"] * (1 - _verification_holds(doc)),
            "window": copy.deepcopy(doc["window"]), "fence": copy.deepcopy(doc["fence"])}
    c.canonical_json(result)  # Every reported integer must fit the signed 64-bit contract.
    return result


def read(store, session_id):
    """usage() of the session's schema-2 ledger, None before its first write; fully re-validated."""
    base = _context(store, session_id)
    current = store.get(BUDGETS, session_id)
    return None if current is None else usage(_open(current, base, create=False))
