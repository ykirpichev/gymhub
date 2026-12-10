"""Recoverable admission primitives; no route, scheduler or provider calls.

A single ledger transaction owns the attempt cap. Binding is irreversible:
expired unbound reservations can be released, but a bound slot remains counted.
Session intents are immutable, separately materialized records, not runnable
legacy sessions. Future callers must authenticate the entrant, enforce host
limits/deadlines, and provide trusted board time (integer Unix seconds).
"""

from __future__ import annotations

import copy
import re

from . import contracts as c, editions as e

LEDGERS = "benchmark_admissions"
INTENTS = "benchmark_session_intents"
MAX_ENTRIES = 128  # keep tombstones; never silently forget an idempotency key
MAX_LEASE_SEC = 300
HEX = re.compile(r"[0-9a-f]{64}\Z")


def _opaque(value, name):
    if type(value) is not str or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", value):
        raise c.ContractError(f"{name} must be an opaque 1..128 character identifier")


def _time(at):
    c._integer(at, 0, "board time")


def _hash(value):
    return c.digest(value).removeprefix("sha256:")


def _context(store, edition_id, entrant_id, task_version_id):
    """Schema-1 admission context. Every creation path (reserve, persistence, budgets, completion)
    uses this wrapper, so it refuses schema 2 even for manually written frozen records."""
    return _frozen_context(store, edition_id, entrant_id, task_version_id, schema=1)[0]


def _frozen_context(store, edition_id, entrant_id, task_version_id, *, schema):
    """Private schema-explicit READ validator: (context, policy, manifest) of a frozen edition.

    The context has the schema-1 shape for either policy schema. schema=2 also re-checks the
    task's verification window (contracts.verification_terms). It is only for validating records
    that already exist (budgets_v2); no reservation, binding or job creation may call it with 2.
    """
    if type(schema) is not int or schema not in (1, 2):
        raise c.ContractError("unsupported admission context schema")
    e._id(edition_id)
    _opaque(entrant_id, "entrant ID")
    c._match(c.TASK_ID, task_version_id, "task version")
    edition = store.get(e.EDITIONS, edition_id)
    if edition is None:
        raise e.Conflict("edition does not exist")
    e._record(edition, edition_id)
    if edition["state"] != "frozen":
        raise e.Conflict("edition must be frozen before admission")
    policy = edition["policy"]
    if policy["schema"] != schema:
        # Also fence manually written frozen v2 records from legacy budget/job creation.
        raise e.Conflict("schema 2 admission is not enabled" if schema == 1 else "expected a schema-2 edition policy")
    if task_version_id not in policy["task_versions"]:
        raise e.Conflict("task is not in this edition")
    if policy["attempt_limit"] > MAX_ENTRIES:
        raise c.ContractError("attempt limit exceeds the bounded admission ledger")
    task = store.get(e.TASKS, task_version_id)
    if (type(task) is not dict or set(task) != {"schema", "kind", "id", "manifest"}
            or type(task["schema"]) is not int or task["schema"] != 1
            or task["kind"] != "benchmark_task_record" or task["id"] != task_version_id
            or c.task_id(task["manifest"]) != task_version_id):
        raise c.ContractError("missing or inconsistent task version")
    manifest = c.task_manifest(task["manifest"])
    if schema == 2:
        c.verification_terms(policy, manifest)  # Q + V <= MAX_WINDOW_SEC, re-checked on every read
    scope = {"edition_id": edition_id, "entrant_id": entrant_id, "task_version_id": task_version_id}
    constraints = {
        "wall_sec": min(policy["budget"]["wall_sec"], manifest["environment"]["limits"]["wall_sec"]),
        "verify_sec": manifest["environment"]["limits"]["verify_sec"],
        "max_bytes": manifest["artifact"]["max_bytes"], "max_files": manifest["artifact"]["max_files"],
        "resources": manifest["environment"]["resources"],
        "compute_micro_usd": policy["budget"]["compute_micro_usd"],
        "model_micro_usd": policy["budget"]["model_micro_usd"],
    }
    context = {**scope, "policy_digest": edition["policy_digest"], "starts_at": policy["starts_at"],
               "ends_at": policy["ends_at"], "attempt_limit": policy["attempt_limit"], "constraints": constraints}
    return context, policy, manifest


def _ledger_id(context):
    return _hash({key: context[key] for key in ("edition_id", "entrant_id", "task_version_id")})


def _session_id(ledger_id, request_id):
    return "bs_" + _hash({"ledger_id": ledger_id, "request_id": request_id})


def _ledger(doc, identity):
    """Validate/copy persisted state before every transaction; never mutate its input."""
    c._match(HEX, identity, "ledger ID")
    c._keys(doc, "schema kind id context entries", "admission ledger")
    c._header(doc, "benchmark_admission_ledger")
    context = doc["context"]
    c._keys(context, "edition_id entrant_id task_version_id policy_digest starts_at ends_at attempt_limit constraints",
            "admission context")
    e._id(context["edition_id"])
    _opaque(context["entrant_id"], "entrant ID")
    c._match(c.TASK_ID, context["task_version_id"], "task version")
    if doc["id"] != identity or _ledger_id(context) != identity:
        raise c.ContractError("ledger identity mismatch")
    c._match(c.SHA256, context["policy_digest"], "policy digest")
    for name in ("starts_at", "ends_at", "attempt_limit"):
        c._integer(context[name], 1 if name == "attempt_limit" else 0, name)
    if context["ends_at"] <= context["starts_at"] or context["attempt_limit"] > MAX_ENTRIES:
        raise c.ContractError("invalid ledger policy bounds")
    constraints = context["constraints"]
    c._keys(constraints, "wall_sec verify_sec max_bytes max_files resources compute_micro_usd model_micro_usd",
            "admission constraints")
    for key in ("wall_sec", "verify_sec", "max_bytes", "max_files", "compute_micro_usd", "model_micro_usd"):
        c._integer(constraints[key], 0 if key.endswith("micro_usd") else 1, key)
    c._keys(constraints["resources"], "cpus memory_mb storage_mb gpus", "resources")
    for key, value in constraints["resources"].items():
        c._integer(value, 0 if key == "gpus" else 1, key)
    entries = doc["entries"]
    if type(entries) is not dict or len(entries) > MAX_ENTRIES:
        raise c.ContractError("invalid reservation history")
    for request_id, entry in entries.items():
        c._match(HEX, request_id, "reservation ID")
        c._keys(entry, "state reserved_at expires_at bound_at deadline released_at session_id", "reservation")
        if entry["state"] not in ("reserved", "bound", "released"):
            raise c.ContractError("unknown reservation state")
        for key in ("reserved_at", "expires_at", "bound_at", "deadline", "released_at"):
            _time(entry[key])
        if (entry["session_id"] != _session_id(identity, request_id)
                or not context["starts_at"] <= entry["reserved_at"] < entry["expires_at"] <= context["ends_at"]):
            raise c.ContractError("invalid reservation binding")
        if entry["state"] == "bound":
            if (not entry["reserved_at"] <= entry["bound_at"] < entry["expires_at"]
                    or entry["deadline"] != min(entry["bound_at"] + constraints["wall_sec"], context["ends_at"])
                    or entry["released_at"] != 0):
                raise c.ContractError("invalid bound reservation")
        elif entry["bound_at"] != 0 or entry["deadline"] != 0:
            raise c.ContractError("unbound reservation has a session deadline")
        if entry["state"] == "reserved" and entry["released_at"] != 0:
            raise c.ContractError("reserved slot has a release timestamp")
        if entry["state"] == "released" and entry["released_at"] < entry["expires_at"]:
            raise c.ContractError("release predates reservation expiry")
    if sum(entry["state"] != "released" for entry in entries.values()) > context["attempt_limit"]:
        raise c.ContractError("ledger exceeds attempt cap")
    c.canonical_json(doc)
    return copy.deepcopy(doc)


def _expire(doc, at):
    for entry in doc["entries"].values():
        if entry["state"] == "reserved" and at >= entry["expires_at"]:
            entry.update(state="released", released_at=at)
    return doc


def reserve(store, edition_id, entrant_id, task_version_id, request_key, *, at, lease_sec=60):
    """Reserve an attempt atomically. Replayed keys never create a second slot.

    Released keys stay terminal; retry a genuinely new start with a new key.
    Existing bound keys remain readable after the window closes for recovery.
    """
    _time(at)
    _opaque(request_key, "request key")
    if type(lease_sec) is not int or not 1 <= lease_sec <= MAX_LEASE_SEC:
        raise c.ContractError("reservation lease must be 1..300 seconds")
    context = _context(store, edition_id, entrant_id, task_version_id)
    identity = _ledger_id(context)
    request_id = _hash({"request_key": request_key})

    def claim(current):
        doc = (_ledger(current, identity) if current is not None else
               {"schema": 1, "kind": "benchmark_admission_ledger", "id": identity,
                "context": context, "entries": {}})
        if c.canonical_json(doc["context"]) != c.canonical_json(context):
            raise e.Conflict("frozen edition context changed")
        _expire(doc, at)
        entries = doc["entries"]
        if request_id in entries:
            return doc
        if not context["starts_at"] <= at < context["ends_at"]:
            raise e.Conflict("edition is not open")
        if len(entries) >= MAX_ENTRIES:
            raise e.Conflict("reservation history is full; a new edition is required")
        if sum(entry["state"] != "released" for entry in entries.values()) >= context["attempt_limit"]:
            raise e.Conflict("attempt limit reached")
        entries[request_id] = {"state": "reserved", "reserved_at": at,
                               "expires_at": min(at + lease_sec, context["ends_at"]),
                               "bound_at": 0, "deadline": 0, "released_at": 0,
                               "session_id": _session_id(identity, request_id)}
        return _ledger(doc, identity)

    saved = store.transact(LEDGERS, identity, claim)
    return {"ledger_id": identity, "reservation_id": request_id, **saved["entries"][request_id]}


def materialize(store, ledger_id, reservation_id):
    """Recover exactly one immutable intent after binding, even after its deadline.

    Creating an expired intent is bookkeeping only: it must never provision a
    workspace. A future executor must independently enforce its saved deadline.
    """
    c._match(HEX, ledger_id, "ledger ID")
    c._match(HEX, reservation_id, "reservation ID")
    ledger = _ledger(store.get(LEDGERS, ledger_id), ledger_id)
    entry = ledger["entries"].get(reservation_id)
    if entry is None or entry["state"] != "bound":
        raise e.Conflict("reservation is not bound")
    context = ledger["context"]
    intent = {"schema": 1, "kind": "benchmark_session_intent", "session_id": entry["session_id"],
              "ledger_id": ledger_id, "reservation_id": reservation_id,
              **{key: context[key] for key in ("edition_id", "entrant_id", "task_version_id", "policy_digest")},
              "admitted_at": entry["bound_at"], "deadline": entry["deadline"],
              "constraints": context["constraints"]}
    c.canonical_json(intent)

    def create(current):
        if current is not None and c.canonical_json(current) != c.canonical_json(intent):
            raise e.Conflict("session intent already has different contents")
        return intent if current is None else current

    return store.transact(INTENTS, intent["session_id"], create)


def bind(store, ledger_id, reservation_id, *, at):
    """Commit the slot before writing its intent; stale binders cannot resurrect it."""
    _time(at)
    c._match(HEX, ledger_id, "ledger ID")
    c._match(HEX, reservation_id, "reservation ID")

    def commit(current):
        doc = _ledger(current, ledger_id)
        entry = doc["entries"].get(reservation_id)
        if entry is None or entry["state"] == "released":
            raise e.Conflict("reservation is missing or released")
        if entry["state"] == "bound":
            return doc
        if not entry["reserved_at"] <= at < entry["expires_at"]:
            raise e.Conflict("reservation is expired or board time went backwards")
        entry.update(state="bound", bound_at=at,
                     deadline=min(at + doc["context"]["constraints"]["wall_sec"], doc["context"]["ends_at"]))
        return _ledger(doc, ledger_id)

    store.transact(LEDGERS, ledger_id, commit)
    return materialize(store, ledger_id, reservation_id)


def reconcile(store, ledger_id, *, at):
    """Bounded repair of one ledger: expire unbound leases and recreate missing intents.

    Discovering ledgers/scheduling this repair is deliberately not enabled here.
    A crash between intent writes is safe: repeating reconciliation is idempotent.
    """
    _time(at)
    c._match(HEX, ledger_id, "ledger ID")
    saved = store.transact(LEDGERS, ledger_id, lambda current: _expire(_ledger(current, ledger_id), at))
    return {"released": [key for key, entry in saved["entries"].items() if entry["state"] == "released"],
            "intents": [materialize(store, ledger_id, key)
                        for key, entry in saved["entries"].items() if entry["state"] == "bound"]}
