"""Single-name ledger inventory (pool/executions.py `inventory`) and DB.transaction lock timeouts.

SQLite here; Postgres in CI's pool-postgres job (POOL_TEST_POSTGRES). Concurrency tests use two
independent DB instances (their own connections and process locks) on one database, hold the first
transaction open with a clock that blocks inside it, see the second caller waiting on a database lock
(Postgres: pg_stat_activity; SQLite: blocked in begin immediate), then release; every barrier is
released and every thread joined in `finally` (tests.test_pool_executions.held).
"""

import sqlite3
from contextlib import contextmanager

import pytest

from pool import executions as ex
from pool.db import TransactionActive, open_db
from pool.executions import Conflict, CorruptLedger, GateUnavailable, InvalidRequest, LockTimeout, NameClosed, QuotaExceeded

from tests.test_pool import db_url  # noqa: F401  (fixture)
from tests.test_pool_executions import (EMPTY, QUOTA, SCOPE, T0, Background, Clock, counts, held, job_status, make_request,  # noqa: F401
                                        never, pair, pins, used, wait_until_blocked)

CB = T0 + 60_000_000  # make_request's default create_by
FIELDS = {"pool", "submitter", "name", "complete", "reason", "request_digest", "spec_digest", "state", "origin",
          "accepted_at_us", "closed_at_us", "as_of_us", "evidence", "clock"}


class Seq:
    """A clock returning the given readings in order; an exception instance is raised instead."""

    def __init__(self, *readings):
        self.readings, self.calls = list(readings), 0

    def __call__(self, db):
        value = self.readings[min(self.calls, len(self.readings) - 1)]
        self.calls += 1
        if isinstance(value, BaseException):
            raise value
        return value


def inv(db, clock, name="run-1", request=None, quota=QUOTA, **kw):
    return ex.inventory(db, SCOPE, name, request or make_request(), quota=quota, clock=clock, **kw)


def raw(db, name="run-1") -> dict | None:
    return db.one("select state, origin, closed_at, accepted_at from executions where pool='p1' and submitter='m1' and name=?", name)


def assert_marked(answer) -> None:
    assert answer.evidence == "ledger_only_unqualified" and answer.clock == "unmeasured"
    assert set(answer.as_dict()) == FIELDS, "bounded: no spec, terms, token or credentials"


# ---- deadlines ------------------------------------------------------------------------------------------


@pytest.mark.parametrize("at", [CB - 1, CB, CB + 1])
def test_an_absent_name_around_create_by(pair, at):
    a, b = pair
    answer = inv(a, Clock(at))
    assert_marked(answer)
    if at < CB:
        assert not answer.complete and answer.reason == "before_create_by" and answer.as_of_us is None
        assert answer.state is None and answer.request_digest is None
        assert counts(a) == EMPTY, "the provisional tombstone and its quota were rolled back"
        return
    assert answer.complete and answer.reason is None and answer.as_of_us == at
    assert (answer.state, answer.origin, answer.closed_at_us, answer.accepted_at_us) == ("closed", "absent", at, None)
    assert answer.request_digest == ex.Terms.parse(make_request()).digest
    assert used(a) == 1 and counts(a)["jobs"] == 0 and pins(a) == []
    with pytest.raises(NameClosed):
        ex.create(b, SCOPE, "run-1", make_request(), quota=QUOTA, clock=never)


def test_a_pending_create_closes_at_create_by_and_replays(pair):
    a, b = pair
    created = ex.create(a, SCOPE, "run-1", make_request(), quota=QUOTA, clock=Clock(T0))
    early = inv(b, Clock(CB - 1))
    assert not early.complete and early.reason == "before_create_by" and early.as_of_us is None
    assert early.state == "pending" and ex.get(a, SCOPE, "run-1") == created, "nothing changed before create_by"
    done = inv(b, Clock(CB))
    assert done.complete and (done.state, done.origin, done.accepted_at_us, done.closed_at_us, done.as_of_us) == \
        ("closed", "create", T0, CB, CB)
    again = inv(a, Clock(CB + 100))
    assert again.complete and again.closed_at_us == CB and again.as_of_us == CB + 100, "replay: same record, new as_of"
    assert job_status(a, created.job) == ex.HELD and pins(a) == sorted(created.terms.artifacts), "no pin released"
    assert used(a) == 1 and counts(a)["executions"] == 1
    with pytest.raises(NameClosed):
        ex.create(b, SCOPE, "run-1", make_request(), quota=QUOTA, clock=never)


def test_a_record_closed_early_is_incomplete_until_create_by(pair):
    a, b = pair
    ex.close(a, SCOPE, "run-1", make_request(), quota=QUOTA, clock=Clock(T0))
    early = inv(b, Clock(CB - 1))
    assert not early.complete and early.state == "closed" and early.as_of_us is None
    late = inv(b, Clock(CB + 5))
    assert late.complete and late.closed_at_us == T0 and late.as_of_us == CB + 5 and used(a) == 1


@pytest.mark.parametrize("readings,existing", [((CB + 5, CB - 1), False), ((CB + 5, CB - 1), True),
                                               ((CB + 60, CB + 10), True)])
def test_a_final_clock_that_moves_back_is_never_complete(pair, readings, existing):
    a, b = pair
    if existing:
        ex.create(a, SCOPE, "run-1", make_request(), quota=QUOTA, clock=Clock(T0))
        if readings[0] == CB + 60:  # closed at CB + 50; an as_of before that is not a consistent view
            inv(a, Clock(CB + 50))
    before = raw(a)
    answer = inv(b, Seq(*readings))
    assert not answer.complete and answer.reason == "clock_regressed" and answer.as_of_us is None
    assert raw(a) == before and used(a) == (1 if existing else 0), "everything this call wrote rolled back"


# ---- refusals ---------------------------------------------------------------------------------------------


def test_wrong_terms_and_exhausted_quota_refuse(pair):
    a, b = pair
    ex.create(a, SCOPE, "run-1", make_request(), quota=1, clock=Clock(T0))
    for other in (make_request(deployment="deploy-2"), make_request(create_by=CB + 1)):
        with pytest.raises(Conflict):
            inv(b, Clock(CB + 1), request=other, quota=1)
    with pytest.raises(QuotaExceeded):
        inv(b, Clock(CB), name="other", quota=1)
    assert counts(a)["executions"] == 1 and used(a) == 1 and raw(a)["state"] == "pending"
    assert inv(b, Clock(CB), quota=1).complete, "an existing name is inventoried at the limit"
    with pytest.raises(InvalidRequest):
        inv(b, Clock(CB), lock_timeout_ms=0)
    with pytest.raises(InvalidRequest):
        inv(b, Clock(CB), lock_timeout_ms=True)


@pytest.mark.parametrize("damage", ["update jobs set status='queued'", "update jobs set machine='a1'",
                                    "update executions set state='dispatched'", "delete from execution_pins"])
def test_a_corrupt_record_or_held_job_refuses(pair, damage):
    a, b = pair
    ex.create(a, SCOPE, "run-1", make_request(), quota=QUOTA, clock=Clock(T0))
    a.run(damage)
    before = raw(a)
    with pytest.raises(CorruptLedger):
        inv(b, never)
    assert raw(a) == before


def test_failures_before_and_after_closure_and_at_commit_answer_nothing(pair):
    a, b = pair
    ex.create(a, SCOPE, "run-1", make_request(), quota=QUOTA, clock=Clock(T0))
    for clock in (lambda: Seq(RuntimeError("before")), lambda: Seq(CB, RuntimeError("after"))):
        for name in ("run-1", "absent"):  # after: the closure (or tombstone) was written, then the as_of read failed
            with pytest.raises(RuntimeError):  # unexpected errors are not turned into timeouts or answers
                inv(b, clock(), name=name)
    assert raw(a)["state"] == "pending" and raw(a, "absent") is None and used(a) == 1

    class FailingCommit:
        """The transaction fails as it ends (after the closure was written)."""

        def __init__(self, db):
            self._db, self.dialect = db, db.dialect

        def __getattr__(self, name):
            return getattr(self._db, name)

        @contextmanager
        def transaction(self, lock_timeout_ms=None):
            with self._db.transaction(lock_timeout_ms=lock_timeout_ms):
                yield
                raise RuntimeError("commit failed")

    with pytest.raises(RuntimeError, match="commit failed"):
        inv(FailingCommit(b), Clock(CB))
    assert raw(a)["state"] == "pending", "no answer and no closure without a successful commit"


def test_unexpected_database_errors_are_not_timeouts(pair, monkeypatch):
    a, _ = pair

    def broken(*args):
        raise sqlite3.OperationalError("disk I/O error")

    monkeypatch.setattr(ex, "_claim_key", broken)
    with pytest.raises(sqlite3.OperationalError, match="disk I/O"):
        inv(a, never)


def test_the_production_gate_stays_closed():
    with pytest.raises(GateUnavailable):
        ex.production_gate()


# ---- races on two instances ------------------------------------------------------------------------------


def test_inventory_waiting_on_a_create_closes_what_it_committed(pair):
    a, b = pair
    first = Clock(T0, hold=True)
    one, two = held(first, lambda: ex.create(a, SCOPE, "run-1", make_request(), quota=QUOTA, clock=first),
                    lambda: inv(b, Clock(CB)), a)
    assert one.error is None and one.result.state == "pending"
    assert two.error is None and two.result.complete and two.result.origin == "create" and two.result.closed_at_us == CB
    assert raw(a)["state"] == "closed" and used(a) == 1


def test_a_create_waiting_on_inventory_after_create_by_is_fenced(pair):
    a, b = pair
    first = Clock(CB, hold=True)
    one, two = held(first, lambda: inv(a, first), lambda: ex.create(b, SCOPE, "run-1", make_request(), quota=QUOTA,
                                                                       clock=Clock(T0)), a)
    assert one.error is None and one.result.complete and one.result.origin == "absent"
    assert isinstance(two.error, NameClosed) and counts(a)["jobs"] == 0


def test_a_create_waiting_on_inventory_before_create_by_proceeds(pair):
    a, b = pair
    first = Clock(CB - 1, hold=True)
    one, two = held(first, lambda: inv(a, first), lambda: ex.create(b, SCOPE, "run-1", make_request(), quota=QUOTA,
                                                                       clock=Clock(T0)), a)
    assert one.error is None and not one.result.complete
    assert two.error is None and two.result.new and two.result.state == "pending", "the rolled-back tombstone fenced nothing"
    assert used(a) == 1


def test_a_create_that_rolls_back_while_inventory_waits(pair):
    a, b = pair
    first = Clock(CB, hold=True)  # the create's own clock is at its deadline: it rolls back
    one, two = held(first, lambda: ex.create(a, SCOPE, "run-1", make_request(), quota=QUOTA, clock=first),
                    lambda: inv(b, Clock(CB + 1)), a)
    assert isinstance(one.error, ex.DeadlineReached)
    assert two.error is None and two.result.complete and two.result.origin == "absent" and two.result.as_of_us == CB + 1
    assert used(a) == 1 and counts(a)["jobs"] == 0


def test_as_of_is_read_after_the_wait(pair):
    a, b = pair
    first = Clock(T0, hold=True)
    shared = Clock(CB)
    one = two = None
    try:
        one = Background(lambda: ex.create(a, SCOPE, "run-1", make_request(), quota=QUOTA, clock=first))
        assert first.entered.wait(20)
        two = Background(lambda: inv(b, shared))
        wait_until_blocked(a, two)
        shared.value = CB + 77  # time passes while the inventory waits for the key
    finally:
        first.release.set()
        for task in (one, two):
            if task:
                task.join()
    assert two.error is None and two.result.complete
    assert two.result.closed_at_us == CB + 77 and two.result.as_of_us == CB + 77


# ---- lock timeouts --------------------------------------------------------------------------------------------


def session_timeout(db) -> str:
    """This thread's connection's lock wait setting, as the database reports it."""
    if db.dialect == "postgres":
        return db.one("show lock_timeout")["lock_timeout"]
    return str(list(db.one("pragma busy_timeout").values())[0])


def test_a_lock_wait_past_the_timeout_refuses_and_writes_nothing(pair):
    a, b = pair
    before = session_timeout(b)
    first = Clock(T0, hold=True)
    holder = None
    try:
        holder = Background(lambda: ex.create(a, SCOPE, "run-1", make_request(), quota=QUOTA, clock=first))
        assert first.entered.wait(20)
        with pytest.raises(LockTimeout) as refused:
            inv(b, never, lock_timeout_ms=200)  # on this thread, so its connection's setting can be read after
        assert "sha256" not in str(refused.value)
        assert session_timeout(b) == before, "the bounded wait does not leak into later calls"
    finally:
        first.release.set()
        if holder:
            holder.join()
    assert holder.error is None and raw(a)["state"] == "pending" and raw(a)["closed_at"] is None and used(a) == 1
    assert inv(b, Clock(CB), lock_timeout_ms=200).complete and session_timeout(b) == before


def test_transaction_lock_timeout_settings_are_scoped(pair):
    a, _ = pair
    before = session_timeout(a)
    with a.transaction(lock_timeout_ms=1234):
        assert session_timeout(a) in ("1234", "1234ms", "1234 ms", "1234 ms") or session_timeout(a).startswith("1234")
    assert session_timeout(a) == before
    with pytest.raises(RuntimeError):
        with a.transaction(lock_timeout_ms=50):
            raise RuntimeError("body")
    assert session_timeout(a) == before
    with a.transaction():
        assert session_timeout(a) == before, "no timeout given: unchanged behaviour"
    for bad in (0, -1, True, 1.5, 600_001, "100"):
        with pytest.raises(ValueError):
            with a.transaction(lock_timeout_ms=bad):
                pass
        assert session_timeout(a) == before


# ---- top-level only -------------------------------------------------------------------------------------------


class Rollback(Exception):
    pass


def meta(db, key):
    row = db.one("select value from meta where key=?", key)
    return row["value"] if row else None


@pytest.mark.parametrize("outer_ends", ["commit", "rollback"])
def test_inventory_inside_an_outer_transaction_refuses_without_touching_it(pair, outer_ends):
    """A complete answer must follow a real commit, never a savepoint release the caller can undo."""
    a, b = pair
    ex.create(a, SCOPE, "run-1", make_request(), quota=QUOTA, clock=Clock(T0))  # a pending name it would close
    before = session_timeout(a)
    try:
        with a.transaction():
            a.run("insert into meta (key, value) values ('outer', 'first')")
            for name in ("run-1", "absent"):
                with pytest.raises(ex.AmbientTransaction):
                    inv(a, never, name=name)
            assert session_timeout(a) == before, "no setting changed inside the outer transaction"
            a.run("update meta set value='second' where key='outer'")  # the outer transaction is still usable
            if outer_ends == "rollback":
                raise Rollback
    except Rollback:
        pass
    assert meta(b, "outer") == ("second" if outer_ends == "commit" else None)
    assert raw(b)["state"] == "pending" and raw(b, "absent") is None and used(b) == 1, "no ledger write at all"
    assert session_timeout(a) == before
    assert inv(a, Clock(CB)).complete, "top-level inventory still works afterwards"


@pytest.mark.parametrize("failed", [False, True])
def test_a_raw_begin_counts_as_an_ambient_transaction(pair, failed):
    a, b = pair
    conn = a.conn()
    conn.execute("begin")
    try:
        a.run("insert into meta (key, value) values ('raw', '1')")
        if failed:  # Postgres: the transaction is now aborted (INERROR), still not idle
            with pytest.raises(Exception):
                a.run("select * from no_such_table")
        with pytest.raises(ex.AmbientTransaction):
            inv(a, never)
        with pytest.raises(TransactionActive):
            with a.transaction(lock_timeout_ms=100):
                raise AssertionError("never entered")
    finally:
        conn.execute("rollback")
    assert meta(b, "raw") is None and counts(b) == EMPTY
    assert inv(a, Clock(CB)).complete


def test_a_timed_transaction_refuses_to_nest_and_leaks_nothing(pair):
    a, b = pair
    before = session_timeout(a)
    with a.transaction():
        a.run("insert into meta (key, value) values ('outer', '1')")
        with pytest.raises(TransactionActive):
            with a.transaction(lock_timeout_ms=100):
                raise AssertionError("never entered")
        assert session_timeout(a) == before, "refused before any setting changed"
        a.run("update meta set value='2' where key='outer'")
    assert meta(b, "outer") == "2" and session_timeout(a) == before


def test_untimed_nesting_keeps_its_old_behaviour(pair):
    a, b = pair
    if a.dialect == "postgres":  # a savepoint inside the outer transaction, as before
        with a.transaction():
            a.run("insert into meta (key, value) values ('outer', '1')")
            with a.transaction():
                a.run("insert into meta (key, value) values ('inner', '1')")
        assert meta(b, "outer") == "1" and meta(b, "inner") == "1"
    else:  # SQLite never nested: begin inside begin fails and the outer transaction rolls back, as before
        with pytest.raises(sqlite3.OperationalError):
            with a.transaction():
                a.run("insert into meta (key, value) values ('outer', '1')")
                with a.transaction():
                    pass
        assert meta(b, "outer") is None


def test_a_failed_begin_restores_the_sqlite_busy_timeout(tmp_path):
    path = str(tmp_path / "pool.db")
    a, b = open_db(path), open_db(path)
    before = session_timeout(b)
    holder = sqlite3.connect(path, isolation_level=None)
    holder.execute("begin immediate")
    try:
        with pytest.raises(sqlite3.OperationalError, match="locked"):
            with b.transaction(lock_timeout_ms=100):
                pass
        assert session_timeout(b) == before
    finally:
        holder.execute("rollback")
        holder.close()
    with b.transaction(lock_timeout_ms=100):
        pass
    assert a.one("select 1 as x")["x"] == 1
