"""Atomic receipt/history persistence across retries, races, corruption and process loss."""

import copy
from concurrent.futures import ThreadPoolExecutor

import pytest

from gymhub.envtasks.benchmarks import admission as a, contracts as c, editions as e, persistence as p, results as r
from gymhub.store import SqliteStore
from tests.test_benchmark_results import arena, next_revision  # noqa: F401


def setup(arena):
    store, ledger, policy, records = arena(starts=1)
    record = records[0]
    key = next(key for key, item in ledger["entries"].items() if item["session_id"] == record["session_id"])
    return store, ledger["id"], key, record


def receive(store, ledger, key, record, **kwargs):
    return p.receive(store, ledger, key, record["artifact_digest"],
                     **{"entrant_id": "entrant", "at": record["submitted_at"], **kwargs})


def append(store, ledger, key, record):
    return p.append(store, ledger, key, record, expected_head=record["previous"], at=record["recorded_at"])


def test_receive_retry_preserves_original_receipt_after_deadline(arena):
    store, ledger, key, record = setup(arena)
    receipt = receive(store, ledger, key, record)
    assert receive(store, ledger, key, record, at=999) == receipt
    assert p.read(store, ledger, key)["receipt"] == receipt
    with pytest.raises(e.Conflict, match="immutable"):
        receive(store, ledger, key, {**record, "artifact_digest": "sha256:" + "f" * 64})


@pytest.mark.parametrize("kwargs", [{"entrant_id": "another"}, {"at": 110}, {"at": 171}, {"at": True}])
def test_invalid_or_foreign_receipt_does_not_create_journal(arena, kwargs):
    store, ledger, key, record = setup(arena)
    with pytest.raises(c.ContractError):
        receive(store, ledger, key, record, **kwargs)
    assert store.get(p.JOURNALS, record["session_id"]) is None


def test_unbound_and_forged_admissions_cannot_write(arena):
    store, ledger, key, record = setup(arena)
    raw = store.get(a.LEDGERS, ledger)
    unbound = next(k for k, item in raw["entries"].items() if item["state"] == "reserved")
    with pytest.raises(e.Conflict, match="not bound"):
        receive(store, ledger, unbound, record)
    raw["context"]["constraints"]["max_bytes"] += 1
    store.set(a.LEDGERS, ledger, raw)
    with pytest.raises(c.ContractError, match="frozen edition"):
        receive(store, ledger, key, record)


def test_complete_history_and_retried_old_revision_never_rewind_head(arena):
    store, ledger, key, first = setup(arena)
    receive(store, ledger, key, first)
    original = copy.deepcopy(first)
    first_id = append(store, ledger, key, first)["revision_id"]
    second = next_revision(first, outcome={"status": "passed", "reward": None}, recorded_at=250)
    second_id = append(store, ledger, key, second)["revision_id"]
    assert append(store, ledger, key, first) == {"revision_id": first_id, "head": second_id}
    assert append(store, ledger, key, second)["head"] == second_id
    saved = p.read(store, ledger, key)
    assert saved["records"] == [first, second] and first == original
    saved["records"].clear()
    assert len(p.read(store, ledger, key)["records"]) == 2


@pytest.mark.parametrize("change", [
    {"artifact_digest": "sha256:" + "f" * 64}, {"submitted_at": 116},
    {"session_id": "bs_" + "f" * 64}, {"verifier_digest": "sha256:" + "f" * 64},
    {"policy_digest": "sha256:" + "f" * 64}, {"recorded_at": 114},
])
def test_result_is_bound_to_persisted_receipt_and_frozen_scope(arena, change):
    store, ledger, key, record = setup(arena)
    receive(store, ledger, key, record)
    before = p.read(store, ledger, key)
    with pytest.raises(c.ContractError):
        append(store, ledger, key, {**record, **change})
    assert p.read(store, ledger, key) == before


def test_result_cannot_invent_a_submission_receipt(arena):
    store, ledger, key, record = setup(arena)
    with pytest.raises(p.InvalidPublication):
        append(store, ledger, key, record)
    assert store.get(p.JOURNALS, record["session_id"]) is None


def test_terminal_result_fences_late_receipt_and_early_unfinished_is_refused(arena):
    store, ledger, key, record = setup(arena)
    terminal = {**record, "artifact_digest": None, "submitted_at": None,
                "outcome": {"status": "unfinished", "reward": None}}
    with pytest.raises(p.InvalidPublication):
        append(store, ledger, key, terminal)
    append(store, ledger, key, {**terminal, "recorded_at": 171})
    with pytest.raises(e.Conflict, match="closed submission"):
        receive(store, ledger, key, record)


def test_receipt_and_null_artifact_result_race_cannot_both_commit(arena):
    store, ledger, key, record = setup(arena)
    no_artifact = {**record, "artifact_digest": None, "submitted_at": None,
                   "outcome": {"status": "infra_error", "reward": None}}

    def attempt(operation):
        other = SqliteStore(store.path)
        try:
            return operation(other)
        except c.ContractError:
            return None

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(attempt, [lambda s: receive(s, ledger, key, record),
                                           lambda s: append(s, ledger, key, no_artifact)]))
    assert sum(item is not None for item in outcomes) == 1
    saved = p.read(store, ledger, key)
    assert bool(saved["receipt"]) != bool(saved["records"])


def test_competing_appends_allow_one_winner_without_fork(arena):
    store, ledger, key, first = setup(arena)
    receive(store, ledger, key, first)
    append(store, ledger, key, first)
    choices = [next_revision(first, recorded_at=121+i) for i in range(8)]

    def attempt(record):
        try:
            return append(SqliteStore(store.path), ledger, key, record)
        except p.HeadConflict:
            return None

    with ThreadPoolExecutor(max_workers=8) as pool:
        outcomes = list(pool.map(attempt, choices))
    assert sum(item is not None for item in outcomes) == 1
    assert len(p.read(store, ledger, key)["records"]) == 2
    with pytest.raises(e.Conflict, match="proposed parent"):
        p.append(store, ledger, key, choices[0], expected_head=None, at=125)


def test_competing_receipts_allow_one_immutable_artifact(arena):
    store, ledger, key, record = setup(arena)

    def attempt(number):
        try:
            return receive(SqliteStore(store.path), ledger, key,
                           {**record, "artifact_digest": "sha256:" + str(number) * 64})
        except e.Conflict:
            return None

    with ThreadPoolExecutor(max_workers=8) as pool:
        outcomes = list(pool.map(attempt, range(8)))
    winner, = [item for item in outcomes if item is not None]
    assert p.read(store, ledger, key)["receipt"] == winner


@pytest.mark.parametrize("after_commit", [False, True])
@pytest.mark.parametrize("operation", ["receipt", "result"])
def test_crash_and_lost_reply_are_recoverable_without_partial_history(arena, after_commit, operation):
    store, ledger, key, record = setup(arena)
    if operation == "result":
        receive(store, ledger, key, record)
    before = p.read(store, ledger, key)
    transact = store.transact

    def crash(collection, identity, fn):
        if collection != p.JOURNALS:
            return transact(collection, identity, fn)
        if after_commit:
            transact(collection, identity, fn)
        else:
            def abort(current):
                fn(current)
                raise RuntimeError("process lost")
            return transact(collection, identity, abort)
        raise RuntimeError("reply lost")

    store.transact = crash
    action = receive if operation == "receipt" else append
    with pytest.raises(RuntimeError):
        action(store, ledger, key, record)
    store.transact = transact
    if not after_commit:
        assert p.read(store, ledger, key) == before
    action(store, ledger, key, record)
    saved = p.read(store, ledger, key)
    assert saved["receipt"]["submitted_at"] == record["submitted_at"]
    assert len(saved["records"]) == (operation == "result")


def test_transaction_callbacks_are_pure_under_repeated_invocation(arena):
    store, ledger, key, record = setup(arena)
    transact = store.transact

    def retry(collection, identity, fn):
        def repeated(current):
            before = copy.deepcopy(current)
            once = fn(current)
            assert current == before
            assert fn(current) == once
            return fn(current)
        return transact(collection, identity, repeated)

    store.transact = retry
    receive(store, ledger, key, record)
    append(store, ledger, key, record)
    append(store, ledger, key, next_revision(record))


@pytest.mark.parametrize("damage", ["head", "missing", "duplicate", "reordered", "receipt", "scope", "unknown"])
def test_corrupted_or_incomplete_journal_is_not_silently_repaired(arena, damage):
    store, ledger, key, record = setup(arena)
    receive(store, ledger, key, record)
    append(store, ledger, key, record)
    append(store, ledger, key, next_revision(record))
    saved = p.read(store, ledger, key)
    if damage == "head":
        saved["head"] = r.revision_id(record)
    elif damage == "missing":
        saved["records"].pop(0)
    elif damage == "duplicate":
        saved["records"].append(record)
    elif damage == "reordered":
        saved["records"].reverse()
    elif damage == "receipt":
        saved["receipt"]["submitted_at"] += 1
    elif damage == "scope":
        saved["reservation_id"] = "f" * 64
    else:
        saved["unexpected"] = True
    store.set(p.JOURNALS, record["session_id"], saved)
    for action in (lambda: p.read(store, ledger, key), lambda: receive(store, ledger, key, record),
                   lambda: append(store, ledger, key, record)):
        with pytest.raises(c.ContractError):
            action()
    assert store.get(p.JOURNALS, record["session_id"]) == saved


def test_revision_limit_preserves_complete_existing_history(arena):
    store, ledger, key, record = setup(arena)
    receive(store, ledger, key, record)
    for _ in range(r.MAX_REVISIONS):
        append(store, ledger, key, record)
        record = next_revision(record)
    before = p.read(store, ledger, key)
    with pytest.raises(c.ContractError):
        append(store, ledger, key, record)
    assert p.read(store, ledger, key) == before


def test_empty_read_preserves_admission_and_does_not_create_storage(arena):
    store, ledger, key, record = setup(arena)
    before = store.get(a.LEDGERS, ledger)
    empty = p.read(store, ledger, key)
    assert empty["receipt"] is empty["head"] is None and empty["records"] == []
    assert store.get(p.JOURNALS, record["session_id"]) is None
    assert store.get(a.LEDGERS, ledger) == before


def test_receipt_retry_with_clock_skew_returns_original_timestamp(arena):
    store, ledger, key, record = setup(arena)
    receipt = receive(store, ledger, key, record)
    assert receive(store, ledger, key, record, at=114) == receipt


@pytest.mark.parametrize("status", ["failed", "unfinished"])
def test_future_dated_result_cannot_poison_history_or_close_submission_early(arena, status):
    store, ledger, key, record = setup(arena)
    if status == "failed":
        receive(store, ledger, key, record)
    else:
        record.update(artifact_digest=None, submitted_at=None, outcome={"status": status, "reward": None})
    record["recorded_at"] = 10**15
    with pytest.raises(e.Conflict, match="ahead of board time"):
        p.append(store, ledger, key, record, expected_head=None, at=120)
    assert p.read(store, ledger, key)["records"] == []


def test_result_retry_on_slow_clock_does_not_modify_committed_history(arena):
    store, ledger, key, record = setup(arena)
    receive(store, ledger, key, record)
    saved = append(store, ledger, key, record)
    assert p.append(store, ledger, key, record, expected_head=None, at=119) == saved


def test_publication_clock_and_head_have_distinct_retry_rules(arena):
    store, ledger, key, first = setup(arena)
    receive(store, ledger, key, first)
    before = p.read(store, ledger, key)
    with pytest.raises(p.ClockAhead) as caught:
        p.append(store, ledger, key, first, expected_head=None, at=first["recorded_at"] - 1)
    assert caught.value.code == "clock_ahead"
    assert p.read(store, ledger, key) == before
    append(store, ledger, key, first)
    second = next_revision(first)
    append(store, ledger, key, second)
    conflicting = next_revision(first, recorded_at=second["recorded_at"] + 1)
    before = p.read(store, ledger, key)
    with pytest.raises(p.HeadConflict) as caught:
        append(store, ledger, key, conflicting)
    assert caught.value.code == "head_conflict"
    # Already committed identities bypass the clock and latest-head checks.
    assert p.append(store, ledger, key, first, expected_head=None, at=0)["head"] == r.revision_id(second)
    assert p.read(store, ledger, key) == before


@pytest.mark.parametrize("damage", ["admission", "edition", "task", "unbound", "journal", "proposal"])
def test_invalid_publication_is_permanent_and_preserves_storage(arena, damage):
    store, ledger, key, record = setup(arena)
    receive(store, ledger, key, record)
    context = store.get(a.LEDGERS, ledger)["context"]
    if damage == "admission":
        store.delete(a.LEDGERS, ledger)
    elif damage == "edition":
        store.delete(e.EDITIONS, context["edition_id"])
    elif damage == "task":
        store.delete(e.TASKS, context["task_version_id"])
    elif damage == "unbound":
        key = next(k for k, item in store.get(a.LEDGERS, ledger)["entries"].items() if item["state"] == "reserved")
    elif damage == "journal":
        store.set(p.JOURNALS, record["session_id"], {"head": "broken"})
    else:
        record = {**record, "unknown": "private-value"}
    before = store.get(p.JOURNALS, record["session_id"])
    with pytest.raises(p.InvalidPublication) as caught:
        append(store, ledger, key, record)
    assert caught.value.code == "invalid_publication"
    assert str(caught.value) == "invalid result publication"
    assert isinstance(caught.value.__cause__, c.ContractError)
    assert store.get(p.JOURNALS, record["session_id"]) == before


@pytest.mark.parametrize("after_commit", [False, True])
@pytest.mark.parametrize("failure", ["aborted", "wrapped_aborted", "deadline", "unavailable"])
def test_known_backend_interruptions_retry_the_same_record(arena, failure, after_commit):
    errors = pytest.importorskip("google.api_core.exceptions")
    store, ledger, key, record = setup(arena)
    receive(store, ledger, key, record)
    transact = store.transact
    exc = {"aborted": errors.Aborted, "wrapped_aborted": ValueError,
           "deadline": errors.DeadlineExceeded, "unavailable": errors.ServiceUnavailable}[failure]("private-detail")
    if failure == "wrapped_aborted":
        exc.__cause__ = errors.Aborted("private-cause")

    def interrupted(*args):
        if after_commit:
            transact(*args)
        raise exc

    store.transact = interrupted
    with pytest.raises(p.TransientPublicationError) as caught:
        append(store, ledger, key, record)
    assert caught.value.code == "storage_unavailable" and caught.value.__cause__ is exc
    assert "private" not in str(caught.value)
    store.transact = transact
    assert append(store, ledger, key, record)["revision_id"] == r.revision_id(record)
    assert p.read(store, ledger, key)["records"] == [record]


def test_actual_sqlite_lock_is_retryable(arena):
    import sqlite3
    store, ledger, key, record = setup(arena)
    receive(store, ledger, key, record)
    transact = store.transact
    with sqlite3.connect(store.path, isolation_level=None) as lock:
        lock.execute("BEGIN IMMEDIATE")
        def blocked(*args):
            with sqlite3.connect(store.path, timeout=0, isolation_level=None) as other:
                other.execute("BEGIN IMMEDIATE")
        store.transact = blocked
        with pytest.raises(p.TransientPublicationError) as caught:
            append(store, ledger, key, record)
        assert caught.value.__cause__.sqlite_errorcode == sqlite3.SQLITE_BUSY
        lock.rollback()
    store.transact = transact
    append(store, ledger, key, record)
    assert p.read(store, ledger, key)["records"] == [record]


@pytest.mark.parametrize("exc", [RuntimeError("process lost"), ValueError("retry ABORTED"),
                                 TypeError("programming error")])
def test_unexpected_errors_are_never_silently_classified_as_transient(arena, exc):
    store, ledger, key, record = setup(arena)
    def failed(*args):
        raise exc
    store.get = failed
    with pytest.raises(type(exc)) as caught:
        append(store, ledger, key, record)
    assert caught.value is exc


def test_sqlite_messages_do_not_determine_retryability(arena):
    import sqlite3
    store, ledger, key, record = setup(arena)
    for exc in (sqlite3.OperationalError("database is locked"), sqlite3.DatabaseError("database is locked")):
        def failed(*args):
            raise exc
        store.get = failed
        with pytest.raises(type(exc)) as caught:
            append(store, ledger, key, record)
        assert caught.value is exc


@pytest.mark.parametrize("name", ["PermissionDenied", "InvalidArgument", "FailedPrecondition"])
def test_backend_configuration_and_permission_errors_are_not_transient(arena, name):
    errors = pytest.importorskip("google.api_core.exceptions")
    store, ledger, key, record = setup(arena)
    exc = getattr(errors, name)("private-detail")
    def failed(*args):
        raise exc
    store.get = failed
    with pytest.raises(type(exc)) as caught:
        append(store, ledger, key, record)
    assert caught.value is exc
