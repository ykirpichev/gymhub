"""Board-internal receipt and result persistence; no public routes or worker dispatch.

Callers must authenticate/authorize the entrant or verifier, supply trusted board time, and
validate artifact/verifier/evidence attestations. Matching an entrant ID is scope checking,
not authentication. This module never promotes a supplied evidence claim to trusted status.

One bounded document owns the receipt and the complete revision history. A transaction either
commits all of them or none; there is no separate head/index write to repair after a crash.
"""

from __future__ import annotations

import copy
import sqlite3

from . import admission as a, contracts as c, editions as e, results as r

JOURNALS = "benchmark_result_journals"


class ClockAhead(e.Conflict):
    """The saved proposal needs a later board clock; retry its exact bytes."""
    code = "clock_ahead"


class HeadConflict(e.Conflict):
    """Another proposal owns the expected parent; never automatically rebase."""
    code = "head_conflict"


class InvalidPublication(e.Conflict):
    """Invalid proposal, admission/context or stored journal; operator resolution required."""
    code = "invalid_publication"


class TransientPublicationError(RuntimeError):
    """Recognized storage interruption; commit may have happened. Retry exact identity."""
    code = "storage_unavailable"


def _transient(exc):
    # Classify backend error types/codes only. An exception's text is neither a protocol nor
    # safe durable/public metadata. Unknown errors propagate, rather than being hot-retried.
    if isinstance(exc, sqlite3.OperationalError):
        code = getattr(exc, "sqlite_errorcode", None)
        return isinstance(code, int) and (code & 255) in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED)
    try:
        from google.api_core.exceptions import Aborted, DeadlineExceeded, ServiceUnavailable
    except ImportError:  # SQLite-only installs need no Firestore dependency.
        return False
    if isinstance(exc, (Aborted, DeadlineExceeded, ServiceUnavailable)):
        return True
    # Firestore's transactional wrapper raises ValueError after its ABORTED retries expire.
    return isinstance(exc, ValueError) and isinstance(exc.__cause__, Aborted)


def _context(store, ledger_id, reservation_id):
    c._match(a.HEX, ledger_id, "ledger ID")
    c._match(a.HEX, reservation_id, "reservation ID")
    ledger = a._ledger(store.get(a.LEDGERS, ledger_id), ledger_id)
    entry = ledger["entries"].get(reservation_id)
    if entry is None or entry["state"] != "bound":
        raise e.Conflict("reservation is not bound")
    context = ledger["context"]
    current = a._context(store, context["edition_id"], context["entrant_id"], context["task_version_id"])
    if c.canonical_json(context) != c.canonical_json(current):
        raise c.ContractError("admission context differs from its frozen edition")
    policy = store.get(e.EDITIONS, context["edition_id"])["policy"]
    manifest = store.get(e.TASKS, context["task_version_id"])["manifest"]
    return ledger, entry, policy, manifest


def _context_v2(store, ledger_id, reservation_id):
    """Private schema-2 READ context for `completion_v2` publication only.

    `_context` (and so `receive`, `append` and `read`) still refuses schema 2. This reader refuses
    schema 1, re-checks the task's window bound and never reserves, binds or receives anything.
    """
    c._match(a.HEX, ledger_id, "ledger ID")
    c._match(a.HEX, reservation_id, "reservation ID")
    ledger = a._ledger(store.get(a.LEDGERS, ledger_id), ledger_id)
    entry = ledger["entries"].get(reservation_id)
    if entry is None or entry["state"] != "bound":
        raise e.Conflict("reservation is not bound")
    context = ledger["context"]
    current, policy, manifest = a._frozen_context(
        store, context["edition_id"], context["entrant_id"], context["task_version_id"], schema=2)
    if c.canonical_json(context) != c.canonical_json(current):
        raise c.ContractError("admission context differs from its frozen edition")
    return ledger, entry, policy, manifest


def _empty(ledger, entry, reservation_id):
    return {"schema": 1, "kind": "benchmark_result_journal", "session_id": entry["session_id"],
            "ledger_id": ledger["id"], "reservation_id": reservation_id,
            "receipt": None, "head": None, "records": []}


def _journal(current, ledger, entry, reservation_id, policy, manifest):
    doc = copy.deepcopy(current) if current is not None else _empty(ledger, entry, reservation_id)
    c._keys(doc, "schema kind session_id ledger_id reservation_id receipt head records", "result journal")
    c._header(doc, "benchmark_result_journal")
    if any(doc[key] != value for key, value in (
            ("session_id", entry["session_id"]), ("ledger_id", ledger["id"]), ("reservation_id", reservation_id))):
        raise c.ContractError("journal admission binding mismatch")
    receipt = doc["receipt"]
    if receipt is not None:
        c._keys(receipt, "artifact_digest submitted_at", "submission receipt")
        c._match(c.SHA256, receipt["artifact_digest"], "artifact digest")
        a._time(receipt["submitted_at"])
        if not entry["bound_at"] <= receipt["submitted_at"] < entry["deadline"]:
            raise c.ContractError("receipt is outside the admitted attempt window")
    records = r.result_history(doc["records"])
    if records != doc["records"]:
        raise c.ContractError("journal must contain ordered unique revisions")
    head = r.revision_id(records[-1]) if records else None
    if doc["head"] != head:
        raise c.ContractError("journal head does not match its complete history")
    for record in records:
        if record["session_id"] != entry["session_id"]:
            raise c.ContractError("journal contains another session's result")
        if {key: record[key] for key in ("artifact_digest", "submitted_at")} != (
                receipt or {"artifact_digest": None, "submitted_at": None}):
            raise c.ContractError("result does not match the accepted submission receipt")
        if record["outcome"]["status"] == "unfinished" and record["recorded_at"] < entry["deadline"]:
            raise c.ContractError("unfinished result requires the attempt deadline to pass")
    r.replay(ledger, policy, records, manifest=manifest)
    c.canonical_json(doc)  # includes all revisions; never evict old records to make room
    return doc


def receive(store, ledger_id, reservation_id, artifact_digest, *, entrant_id, at):
    """Accept the first artifact receipt; retries preserve its original board timestamp.

    The caller must authenticate entrant_id and validate/store the artifact before calling.
    A lost reply can be retried after the deadline, but cannot change the artifact or receipt.
    A no-artifact terminal result closes submission permanently.
    """
    a._time(at)
    a._opaque(entrant_id, "entrant ID")
    c._match(c.SHA256, artifact_digest, "artifact digest")
    ledger, entry, policy, manifest = _context(store, ledger_id, reservation_id)
    if ledger["context"]["entrant_id"] != entrant_id:
        raise e.Conflict("entrant does not own this admission")

    def accept(current):
        doc = _journal(current, ledger, entry, reservation_id, policy, manifest)
        if doc["receipt"] is not None:
            if doc["receipt"]["artifact_digest"] != artifact_digest:
                raise e.Conflict("submission receipt is immutable")
            return doc
        if doc["records"]:
            raise e.Conflict("result already closed submission")
        if not entry["bound_at"] <= at < entry["deadline"]:
            raise e.Conflict("submission is outside the admitted attempt window")
        doc["receipt"] = {"artifact_digest": artifact_digest, "submitted_at": at}
        return _journal(doc, ledger, entry, reservation_id, policy, manifest)

    return store.transact(JOURNALS, entry["session_id"], accept)["receipt"]


def append(store, ledger_id, reservation_id, record, *, expected_head, at):
    """Append an authorized, board-stamped result with optimistic head fencing.

    The caller authenticates the verifier and validates all evidence/cost claims and the
    supersession reason, and supplies trusted board time as at. New results cannot be future-dated.
    This storage primitive alone must not be exposed as an entrant API.
    An identical committed revision is an idempotent retry, even after a later append.
    """
    return _typed(_context, store, ledger_id, reservation_id, record, expected_head=expected_head, at=at)


def _append_v2(store, ledger_id, reservation_id, record, *, expected_head, at):
    """Private schema-2 publication entry for `completion_v2` only; same typed errors as `append`.

    Reads the admission through `_context_v2`, which refuses schema 1; `append` keeps refusing
    schema 2. Not an entrant or worker API.
    """
    return _typed(_context_v2, store, ledger_id, reservation_id, record, expected_head=expected_head, at=at)


def _typed(reader, store, ledger_id, reservation_id, record, *, expected_head, at):
    try:
        return _append(store, ledger_id, reservation_id, record, expected_head=expected_head, at=at, reader=reader)
    except (ClockAhead, HeadConflict):
        raise
    except c.ContractError as exc:
        # Keep the diagnostic cause for local investigation; only `code` is durable metadata.
        raise InvalidPublication("invalid result publication") from exc
    except Exception as exc:
        if _transient(exc):
            raise TransientPublicationError("result publication storage interrupted") from exc
        raise


def _append(store, ledger_id, reservation_id, record, *, expected_head, at, reader=None):
    a._time(at)
    record = r.result_revision(record)
    identity = r.revision_id(record)
    if expected_head is not None:
        c._match(r.REVISION_ID, expected_head, "expected head")
    if record["previous"] != expected_head:
        raise HeadConflict("expected head differs from the proposed parent")
    ledger, entry, policy, manifest = (reader or _context)(store, ledger_id, reservation_id)

    def commit(current):
        doc = _journal(current, ledger, entry, reservation_id, policy, manifest)
        if any(r.revision_id(saved) == identity for saved in doc["records"]):
            return doc
        if record["recorded_at"] > at:
            raise ClockAhead("result timestamp is ahead of board time")
        if doc["head"] != expected_head:
            raise HeadConflict("result head changed; read before retrying")
        doc["records"].append(record)
        doc["head"] = identity
        return _journal(doc, ledger, entry, reservation_id, policy, manifest)

    saved = store.transact(JOURNALS, entry["session_id"], commit)
    return {"revision_id": identity, "head": saved["head"]}


def read(store, ledger_id, reservation_id):
    """Read one complete point-in-time journal; no separately fetched head can race it.

    Missing journals represent admitted, unfinished attempts, not missing admission slots.
    A read may precede a concurrent append; use its head as the optimistic write precondition.
    """
    ledger, entry, policy, manifest = _context(store, ledger_id, reservation_id)
    return _journal(store.get(JOURNALS, entry["session_id"]), ledger, entry, reservation_id, policy, manifest)
