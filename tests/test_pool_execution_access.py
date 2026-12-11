"""Authenticated internal ledger access (pool/execution_access.py), DB.savepoint, and migration 5.

SQLite here; Postgres in CI's pool-postgres job (POOL_TEST_POSTGRES). Concurrency tests use two
independent DB instances (their own connections and process locks) on one database. One side holds
its transaction open (a clock that blocks after the ledger's locks, or a revocation paused before its
commit), the other is seen waiting on a database lock (Postgres: pg_stat_activity; SQLite: blocked in
begin immediate), then the first is released. Every barrier is released and every thread joined in
`finally`.
"""

import dataclasses
import random
import threading
from contextlib import contextmanager

import pytest

from pool import credentials, execution_access as acc, executions as ex, migrations
from pool.db import NoTransaction, open_db
from pool.execution_access import ClosedName, LedgerConfig, NotPermitted, Unauthenticated
from pool.executions import (AmbientTransaction, Conflict, CorruptLedger, GateUnavailable, InvalidRequest, LockTimeout,
                             QuotaExceeded, Scope)

from tests.test_pool import db_url  # noqa: F401  (fixture)
from tests.test_pool_executions import (EMPTY, QUOTA, SCOPE, T0, Background, Clock, counts, make_request, make_spec, never,
                                        own, used, wait_until_blocked)

CB = T0 + 60_000_000  # make_request's default create_by
LATE = CB + 1_000_000
CONFIG = LedgerConfig("deploy-1", "pool:p1", QUOTA)
TOKENS = {"m1": "pm_m1-secret", "m2": "pm_m2-secret", "adm": "pm_adm-secret", "padm": "pm_padm-secret",
          "v1": "pm_v1-secret", "out": "pm_out-secret", "adm2": "pm_adm2-secret"}
VIEW_FIELDS = {"pool", "submitter", "name", "request_digest", "spec_digest", "state", "origin", "accepted_at_us",
               "closed_at_us", "closed_reason", "new", "evidence", "clock"}
ACCESS_COLUMNS = "actor, pool, submitter, name_key, action, outcome, min_observed_at_us, max_observed_at_us, count, saturated"


def add_member(db, member, is_admin=0, roles=()) -> None:
    db.run("insert into members (id, name, is_admin, token_hash, created_at) values (?, ?, ?, ?, 0)",
           member, member, is_admin, credentials.token_hash(TOKENS[member]))
    for pool, role in roles:
        db.run("insert into pool_members (pool, member, role, created_at) values (?, ?, ?, 0)", pool, member, role)


@pytest.fixture()
def world(db_url):
    """Two independent instances on one database. Pool p1: m1 and m2 members, padm its pool admin, v1
    a viewer; adm and adm2 server admins with no pool role; out a member of no pool. m1 and m2 own the
    spec's artifacts."""
    a, b = open_db(db_url), open_db(db_url)
    a.run("insert into pools (id, name, created_at) values ('p1', 'lab', 0)")
    a.run("insert into pools (id, name, created_at) values ('p2', 'other', 0)")
    add_member(a, "m1", roles=[("p1", "member")])
    add_member(a, "m2", roles=[("p1", "member")])
    add_member(a, "padm", roles=[("p1", "admin")])
    add_member(a, "v1", roles=[("p1", "viewer")])
    add_member(a, "adm", is_admin=1)
    add_member(a, "adm2", is_admin=1)
    add_member(a, "out")
    own(a, "m1")
    own(a, "m2")
    own(a, "padm")
    own(a, "adm")
    return a, b


def submit(db, who="m1", name="run-1", request=None, clock=None, config=CONFIG, pool="p1"):
    return acc.submit(db, TOKENS.get(who, who), pool, name, request or make_request(), config=config,
                      clock=clock or Clock(T0))


def recover(op, db, name="run-1", target="m1", who="adm", clock=None, config=CONFIG, pool="p1", request=None):
    token = TOKENS.get(who, who)
    if op == "read":
        return acc.read(db, token, pool, name, config=config, target=target, clock=clock or Clock(LATE))
    fn = acc.close if op == "close" else acc.inventory
    return fn(db, token, pool, name, request or make_request(), config=config, target=target, clock=clock or Clock(LATE))


def owner(op, db, name="run-1", who="m1", clock=None, config=CONFIG, pool="p1", request=None):
    token = TOKENS.get(who, who)
    if op == "read":
        return acc.read(db, token, pool, name, config=config, clock=clock or Clock(LATE))
    fn = acc.close if op == "close" else acc.inventory
    return fn(db, token, pool, name, request or make_request(), config=config, clock=clock or Clock(LATE))


def access_rows(db) -> list[dict]:
    return db.all(f"select {ACCESS_COLUMNS} from execution_access order by actor, pool, submitter, name_key, action, outcome")


def transitions(db, name="run-1", submitter="m1") -> dict:
    return {r["transition"]: (r["actor_kind"], r["actor"], r["at_us"]) for r in db.all(
        "select transition, actor_kind, actor, at_us from execution_transitions where pool='p1' and submitter=? and name=?",
        submitter, name)}


def state(db, name="run-1", submitter="m1"):
    row = db.one("select state from executions where pool='p1' and submitter=? and name=?", submitter, name)
    return row and row["state"]


def nothing_written(db) -> None:
    assert counts(db) == EMPTY and access_rows(db) == [] and db.one("select count(*) as n from execution_transitions")["n"] == 0


def assert_bounded(view) -> None:
    assert set(view.as_dict()) == VIEW_FIELDS
    assert view.evidence == "ledger_only_unqualified" and view.clock == "unmeasured"
    text = repr(view) + repr(view.as_dict())
    assert "registry.example" not in text and "pm_" not in text and "run.py" not in text, "no spec, token or credential"


# ---- owner ------------------------------------------------------------------------------------------------


def test_the_owner_submits_reads_closes_and_inventories(world):
    a, b = world
    view = submit(a)
    assert view.new and view.state == "pending" and view.submitter == "m1" and view.accepted_at_us == T0
    assert_bounded(view)
    again = submit(b, clock=never)
    assert not again.new and again.request_digest == view.request_digest
    assert owner("read", b) == dataclasses.replace(view, new=False)
    assert transitions(a) == {"accepted": ("owner", "m1", T0)}
    closed = owner("close", b, clock=Clock(T0 + 5))
    assert closed.state == "closed" and closed.new and transitions(a)["closed"] == ("owner", "m1", T0 + 5)
    answer = owner("inventory", a, clock=Clock(LATE))
    assert answer.complete and answer.state == "closed" and answer.as_of_us == LATE and answer.evidence == ex.EVIDENCE
    with pytest.raises(ClosedName) as refused:
        submit(b, clock=never)
    assert refused.value.view.state == "closed" and refused.value.__cause__ is None
    assert_bounded(refused.value.view)
    assert access_rows(a) == [], "owner calls are not counted"


@pytest.mark.parametrize("who", ["v1", "adm", "out"])
def test_submit_needs_an_explicit_member_or_admin_role(world, who):
    a, b = world
    with pytest.raises(NotPermitted) as refused:
        submit(b, who=who, clock=never)
    assert str(refused.value) == "not permitted", "one message: a server admin gets no role fallback"
    nothing_written(a)
    assert submit(b, who="padm").new, "a pool admin's explicit role submits"


@pytest.mark.parametrize("token", ["pm_unknown", "pa_machine-token", "", None, 7, "pm_" + "x" * 600, "pm_\ud800"])
def test_unknown_tokens_refuse_with_one_message(world, token):
    a, b = world
    for call in (lambda: submit(b, who=token, clock=never), lambda: owner("read", b, who=token, clock=never),
                 lambda: owner("close", b, who=token, clock=never), lambda: recover("read", b, who=token, clock=never)):
        with pytest.raises(Unauthenticated) as refused:
            call()
        assert str(refused.value) == "unknown or revoked member token"
    nothing_written(a)


def test_submit_needs_this_deployment_and_destination(world):
    a, b = world
    for request in (make_request(deployment="deploy-2"), make_request(destination="pool:p9")):
        with pytest.raises(InvalidRequest):
            submit(b, request=request, clock=never)
    nothing_written(a)


def test_an_obsolete_deployment_keeps_retained_names_readable_and_closable(world):
    a, b = world
    view = submit(a)
    moved = LedgerConfig("deploy-2", "pool:p1", QUOTA)
    with pytest.raises(InvalidRequest):
        submit(b, config=moved, clock=never)
    assert owner("read", b, config=moved).request_digest == view.request_digest
    assert owner("close", b, config=moved).state == "closed", "closing needs the retained terms, not today's deployment"
    assert recover("read", b, config=moved).state == "closed"


def test_a_former_owner_keeps_read_and_close_of_retained_names(world):
    a, b = world
    submit(a)
    a.run("delete from pool_members where member='m1'")
    with pytest.raises(NotPermitted):
        submit(b, name="run-2", clock=never)
    assert owner("read", b).state == "pending"
    assert owner("read", b, name="never-made") is None, "fenced by the names it retained"
    assert owner("close", b).state == "closed"
    assert owner("inventory", b, name="other", clock=Clock(LATE)).origin == "absent", "a tombstone in its own scope"
    assert used(a) == 2 and transitions(a, "other") == {"closed": ("owner", "m1", LATE)}
    a.run("delete from pools where id='p1'")
    assert owner("read", b).state == "closed", "even with the pool gone"


@pytest.mark.parametrize("who", ["out", "v1", "adm"])
def test_an_unfenced_scope_refuses_reads_and_closes_before_writing(world, who):
    a, b = world
    for op in ("read", "close", "inventory"):
        with pytest.raises(NotPermitted):
            owner(op, b, who=who, clock=never)
    nothing_written(a)


def test_an_owner_with_a_role_closes_an_absent_name_against_its_own_quota(world):
    a, b = world
    assert owner("read", b, name="x") is None
    view = owner("close", b, name="x", clock=Clock(T0 + 3))
    assert view.origin == "absent" and view.state == "closed" and used(a) == 1
    assert transitions(a, "x") == {"closed": ("owner", "m1", T0 + 3)}


def test_owner_incomplete_inventory_rolls_back_entirely(world):
    a, b = world
    answer = owner("inventory", b, name="early", clock=Clock(CB - 1))
    assert not answer.complete and answer.reason == "before_create_by" and answer.as_of_us is None
    nothing_written(a)


# ---- server-admin recovery -------------------------------------------------------------------------------


def test_a_server_admin_recovers_the_original_key(world):
    a, b = world
    view = submit(a)
    found = recover("read", b, clock=Clock(T0 + 1))
    assert found.submitter == "m1" and found.request_digest == view.request_digest
    assert_bounded(found)
    closed = recover("close", b, clock=Clock(T0 + 2))
    assert closed.state == "closed" and transitions(a)["closed"] == ("recovery", "adm", T0 + 2)
    answer = recover("inventory", b, clock=Clock(LATE))
    assert answer.complete and answer.submitter == "m1"
    rows = access_rows(a)
    assert [(r["actor"], r["submitter"], r["name_key"], r["action"], r["outcome"], r["count"]) for r in rows] == [
        ("adm", "m1", "run-1", "close", "ok", 1), ("adm", "m1", "run-1", "inventory", "ok", 1),
        ("adm", "m1", "run-1", "read", "ok", 1)]
    assert used(a) == 1 and counts(a)["executions"] == 1


@pytest.mark.parametrize("who", ["padm", "m2", "v1", "out"])
def test_only_server_admins_recover(world, who):
    a, b = world
    submit(a)
    for op in ("read", "close", "inventory"):
        with pytest.raises(NotPermitted):
            recover(op, b, who=who, clock=never)
    assert access_rows(a) == [] and state(a) == "pending", "pool-admin recovery is not implemented"


@pytest.mark.parametrize("pool, target", [("p1", "ghost"), ("p1", "v1"), ("p1", "out"), ("p9", "m1"), ("p2", "m1"),
                                          ("p1", "adm")])
def test_recovery_of_an_unrelated_scope_refuses_before_any_audit(world, pool, target):
    a, b = world
    submit(a)
    for op in ("read", "close", "inventory"):
        for name in ("run-1", "fresh"):
            with pytest.raises(NotPermitted) as refused:
                recover(op, b, pool=pool, target=target, name=name, clock=never)
            assert str(refused.value) == "not permitted"
    assert access_rows(a) == [] and counts(a)["executions"] == 1 and used(a) == 1


def test_recovery_of_a_deleted_target_and_quota_ownership(world):
    a, b = world
    submit(a)
    a.run("delete from pool_members where member='m1'")
    a.run("delete from members where id='m1'")
    assert recover("read", b).state == "pending", "a deleted target's retained names stay recoverable"
    assert recover("close", b, clock=Clock(T0 + 9)).state == "closed"
    tomb = recover("close", b, name="fence", clock=Clock(T0 + 10))
    assert tomb.origin == "absent" and tomb.submitter == "m1"
    assert used(a) == 2 and used(a, Scope("p1", "adm")) == 0, "the tombstone counts against the target, not the admin"
    assert transitions(a, "fence") == {"closed": ("recovery", "adm", T0 + 10)}
    a.run("delete from pools where id='p1'")
    with pytest.raises(NotPermitted):
        recover("read", b, clock=never)


def test_recovery_of_a_live_member_with_no_names_yet(world):
    a, b = world
    assert recover("read", b, name="x") is None
    assert recover("close", b, name="x", target="m2", clock=Clock(T0 + 4)).origin == "absent"
    assert used(a, Scope("p1", "m2")) == 1 and transitions(a, "x", "m2") == {"closed": ("recovery", "adm", T0 + 4)}


# ---- recovery audit: savepoints, refusals, failures ---------------------------------------------------------


def test_an_incomplete_recovery_inventory_rolls_back_its_ledger_work_and_commits_its_counter(world):
    a, b = world
    answer = recover("inventory", b, name="early", clock=Clock(CB - 1))
    assert not answer.complete and answer.reason == "before_create_by" and answer.submitter == "m1"
    assert counts(a) == EMPTY, "the provisional tombstone and its quota were rolled back"
    rows = access_rows(a)
    assert len(rows) == 1 and rows[0]["name_key"] == "" and rows[0]["outcome"] == "incomplete" and rows[0]["count"] == 1
    submit(a)
    answer = recover("inventory", b, clock=Clock(CB - 1))
    assert not answer.complete and state(a) == "pending" and "closed" not in transitions(a)
    assert {(r["name_key"], r["outcome"]) for r in access_rows(a)} == {("", "incomplete"), ("run-1", "incomplete")}


def test_a_defined_ledger_refusal_commits_its_counter_then_raises(world):
    a, b = world
    submit(a)
    other = make_request(spec=make_spec(env={"SEED": "2"}))
    with pytest.raises(Conflict):
        recover("close", b, request=other, clock=Clock(T0 + 1))
    assert state(a) == "pending" and transitions(a) == {"accepted": ("owner", "m1", T0)}
    assert [(r["name_key"], r["action"], r["outcome"]) for r in access_rows(a)] == [("run-1", "close", "refused")]
    full = LedgerConfig("deploy-1", "pool:p1", 1)
    with pytest.raises(QuotaExceeded):
        recover("close", b, name="tomb", config=full, clock=Clock(T0 + 2))
    assert state(a, "tomb") is None and used(a) == 1
    assert ("", "close", "refused") in [(r["name_key"], r["action"], r["outcome"]) for r in access_rows(a)]


class FailingCommit:
    """The transaction fails as it ends, after all its work (the same injection as the inventory tests)."""

    def __init__(self, db):
        self._db, self.dialect = db, db.dialect

    def __getattr__(self, name):
        return getattr(self._db, name)

    @contextmanager
    def transaction(self, lock_timeout_ms=None):
        with self._db.transaction(lock_timeout_ms=lock_timeout_ms):
            yield
            raise RuntimeError("commit failed")


@pytest.mark.parametrize("damage", ["count 0", "count negative", "saturated without the cap", "saturated 2", "min above max",
                                    "count above the cap", "commit failure"])
def test_a_counter_or_commit_failure_rolls_back_the_closure_and_the_counter(world, damage):
    a, b = world
    submit(a)
    recover("read", b, clock=Clock(T0 + 2))
    a.run("insert into execution_access (actor, pool, submitter, name_key, action, outcome, min_observed_at_us, "
          "max_observed_at_us, count, saturated) values ('adm', 'p1', 'm1', 'run-1', 'close', 'ok', 5, 5, 3, 0)")
    sql = {"count 0": "count=0", "count negative": "count=-1", "saturated without the cap": "saturated=1",
           "saturated 2": "saturated=2", "min above max": "min_observed_at_us=9", "count above the cap": f"count={2 ** 53}",
           "commit failure": None}[damage]
    if sql:
        a.run(f"update execution_access set {sql} where name_key='run-1' and action='close'")
    before = access_rows(a)
    db = FailingCommit(b) if damage == "commit failure" else b
    with pytest.raises(RuntimeError if damage == "commit failure" else CorruptLedger):
        recover("close", db, clock=Clock(T0 + 3))
    assert state(a) == "pending" and "closed" not in transitions(a), "no closure without its counter"
    assert access_rows(a) == before


def test_counters_saturate_instead_of_failing_a_closure(world):
    a, b = world
    submit(a)
    recover("read", b, clock=Clock(T0 + 1))
    cap = acc.MAX_COUNT
    a.run(f"update execution_access set count={cap - 1} where name_key='run-1'")
    seen = []
    for _ in range(3):  # CAP-1 -> CAP (counted, not saturated), then CAP + saturated for every omitted call
        assert recover("read", b, clock=Clock(T0 + 2)).state == "pending"
        row = access_rows(a)[0]
        seen.append((row["count"], row["saturated"]))
    assert seen == [(cap, 0), (cap, 1), (cap, 1)]
    a.run("insert into execution_access (actor, pool, submitter, name_key, action, outcome, min_observed_at_us, "
          f"max_observed_at_us, count, saturated) values ('adm', 'p1', 'm1', 'run-1', 'close', 'ok', 1, 1, {acc.MAX_COUNT}, 1)")
    assert recover("close", b, clock=Clock(T0 + 3)).state == "closed", "a saturated counter never blocks a closure"
    closing = [r for r in access_rows(a) if r["action"] == "close"][0]
    assert (closing["count"], closing["saturated"], closing["min_observed_at_us"], closing["max_observed_at_us"]) == \
        (cap, 1, 1, T0 + 3), "the closure's call is omitted from the count but still observed"
    assert transitions(a)["closed"] == ("recovery", "adm", T0 + 3)


def test_the_counters_keep_the_observed_clock_range(world):
    a, b = world
    submit(a)
    for at in (T0 + 50, T0 + 10, T0 + 90, T0 + 30):  # an unmeasured clock may move backwards
        recover("read", b, clock=Clock(at))
    row = access_rows(a)[0]
    assert (row["min_observed_at_us"], row["max_observed_at_us"], row["count"]) == (T0 + 10, T0 + 90, 4)
    for bad in (-1, 2 ** 62 + 1):
        with pytest.raises(CorruptLedger):
            recover("read", b, clock=Clock(bad))
    assert access_rows(a)[0]["count"] == 4


def test_a_thousand_random_absent_reads_share_one_bucket(world):
    a, b = world
    rng = random.Random(131)
    for _ in range(1000):
        name = "".join(rng.choice("abcdefghijklmnopqrstuvwxyz0123456789") for _ in range(24))
        assert recover("read", b, name=name, clock=Clock(T0 + rng.randrange(1000))) is None
    rows = access_rows(a)
    assert len(rows) == 1 and rows[0]["name_key"] == "" and rows[0]["count"] == 1000
    assert counts(a) == EMPTY


def test_a_former_admins_counters_are_kept(world):
    a, b = world
    submit(a)
    recover("read", b, who="adm2")
    a.run("update members set is_admin=0 where id='adm2'")
    with pytest.raises(NotPermitted):
        recover("read", b, who="adm2", clock=never)
    a.run("delete from members where id='adm2'")
    with pytest.raises(Unauthenticated):
        recover("read", b, who="adm2", clock=never)
    assert [(r["actor"], r["count"]) for r in access_rows(a)] == [("adm2", 1)]


# ---- revocation races on two instances --------------------------------------------------------------------

REVOCATIONS = {
    "token cleared": ("owner", "update members set token_hash=null where id='m1'", Unauthenticated),
    "member deleted": ("owner", "delete from members where id='m1'", Unauthenticated),
    "role deleted": ("owner", "delete from pool_members where pool='p1' and member='m1'", NotPermitted),
    "role demoted": ("owner", "update pool_members set role='viewer' where pool='p1' and member='m1'", NotPermitted),
    "pool deleted": ("owner", "delete from pools where id='p1'", NotPermitted),
    "admin flag removed": ("recovery", "update members set is_admin=0 where id='adm'", NotPermitted),
    "admin token cleared": ("recovery", "update members set token_hash=null where id='adm'", Unauthenticated),
}


def revocation_call(kind, db, clock):
    if kind == "owner":
        return lambda: submit(db, name="run-2", clock=clock)
    return lambda: recover("close", db, clock=clock)


class Revocation:
    """A direct database revocation in its own transaction, paused before its commit until released."""

    def __init__(self, db, sql):
        self.entered, self.release = threading.Event(), threading.Event()

        def run():
            with db.transaction():
                db.run(sql)
                self.entered.set()
                assert self.release.wait(30), "test barrier never released"

        self.task = Background(run)


@pytest.mark.parametrize("revocation", list(REVOCATIONS))
def test_a_call_holding_its_authority_first_finishes_before_the_revocation(world, revocation):
    a, b = world
    kind, sql, refusal = REVOCATIONS[revocation]
    submit(a)
    first = Clock(T0 + 1, hold=True)
    call = revoke = None
    try:
        call = Background(revocation_call(kind, b, first))
        assert first.entered.wait(20), f"the call never reached its clock: {call.error}"
        revoke = Background(lambda: _revoke(a, sql))
        wait_until_blocked(b, revoke)
    finally:
        first.release.set()
        for task in (call, revoke):
            if task:
                task.join()
    assert call.error is None and revoke.error is None
    if kind == "owner":
        assert call.result.new and state(a, "run-2") == "pending"
    else:
        assert call.result.state == "closed" and access_rows(a)[0]["count"] == 1
    with pytest.raises(refusal):
        revocation_call(kind, b, never)()


def _revoke(db, sql):
    with db.transaction():
        db.run(sql)


@pytest.mark.parametrize("revocation", list(REVOCATIONS))
def test_a_call_waiting_on_an_uncommitted_revocation_sees_it(world, revocation):
    a, b = world
    kind, sql, refusal = REVOCATIONS[revocation]
    submit(a)
    revoke = Revocation(a, sql)
    call = None
    try:
        assert revoke.entered.wait(20), f"the revocation never ran: {revoke.task.error}"
        call = Background(revocation_call(kind, b, never))
        wait_until_blocked(a, call)
    finally:
        revoke.release.set()
        for task in (revoke.task, call):
            if task:
                task.join()
    assert revoke.task.error is None and isinstance(call.error, refusal), call.error or call.result
    assert state(a, "run-2") is None and state(a) == "pending" and access_rows(a) == []


class PauseAfter:
    """Delegates to a DB (transactions and savepoints too); after the first statement whose SQL holds
    `marker` has returned its rows, blocks until released. Matches any query shape that reads the
    marked table, so a reader is paused between that read and everything it reads afterwards."""

    def __init__(self, db, marker: str):
        self._db, self.marker, self.dialect = db, marker, db.dialect
        self.entered, self.release = threading.Event(), threading.Event()

    def __getattr__(self, name):
        return getattr(self._db, name)

    def _after(self, sql: str) -> None:
        if self.marker in sql and not self.entered.is_set():
            self.entered.set()
            assert self.release.wait(30), "test barrier never released"

    def all(self, sql, *args):
        rows = self._db.all(sql, *args)
        self._after(sql)
        return rows

    def one(self, sql, *args):
        rows = self.all(sql, *args)
        return rows[0] if rows else None

    def run(self, sql, *args):
        count = self._db.run(sql, *args)
        self._after(sql)
        return count


READERS = {
    "plain get": lambda db: ex.get(db, SCOPE, "run-1"),
    "owner read": lambda db: owner("read", db, clock=Clock(LATE)),
    "recovery read": lambda db: recover("read", db, clock=Clock(LATE)),
}


@pytest.mark.parametrize("reader", list(READERS))
def test_a_read_racing_a_close_answers_from_one_snapshot(world, reader):
    """The reader is paused right after it reads the record; a close then runs on another instance.
    Where nothing holds it back (a plain get on either database; owner and recovery reads on Postgres,
    which lock authority rows but not the key) the close commits during the pause, so every later
    statement of the reader sees the closed state: the answer must still be the pending snapshot, not
    a false CorruptLedger. On SQLite an access-layer read holds the database (begin immediate), so the
    close is seen waiting instead, and runs after the read commits."""
    a, b = world
    submit(a)
    paused = PauseAfter(b, "from executions")
    read = closing = None
    interleaved = reader == "plain get" or a.dialect == "postgres"
    try:
        read = Background(lambda: READERS[reader](paused))
        assert paused.entered.wait(20), f"the reader never read the record: {read.error}"
        closing = Background(lambda: owner("close", a, clock=Clock(T0 + 7)))
        if interleaved:
            closing.join()
            assert closing.error is None and state(a) == "closed", "the close committed while the reader was paused"
        else:
            wait_until_blocked(a, closing)
    finally:
        paused.release.set()
        for task in (read, closing):
            if task:
                task.join()
    assert read.error is None, read.error
    assert read.result.state == "pending" and read.result.closed_at_us is None, "one snapshot: the record as it was read"
    assert closing.error is None and state(a) == "closed" and transitions(a)["closed"] == ("owner", "m1", T0 + 7)
    assert ex.get(b, SCOPE, "run-1").state == "closed"


@pytest.mark.parametrize("bucket", ["existing", "new"])
def test_concurrent_increments_of_one_bucket_lose_nothing(world, bucket):
    """Two independent instances count into one bucket: the first is paused right after writing its
    counter row (uncommitted), the second is seen waiting on it, then both commit."""
    a, b = world
    submit(a)
    if bucket == "existing":
        recover("read", a, clock=Clock(T0))
    paused = PauseAfter(a, "update execution_access" if bucket == "existing" else "insert into execution_access")
    first = second = None
    try:
        first = Background(lambda: recover("read", paused, clock=Clock(T0 + 1)))
        assert paused.entered.wait(20), f"the first call never wrote its counter: {first.error}"
        second = Background(lambda: recover("read", b, clock=Clock(T0 + 2)))
        wait_until_blocked(a, second)
    finally:
        paused.release.set()
        for task in (first, second):
            if task:
                task.join()
    assert first.error is None and second.error is None
    row = access_rows(a)
    assert len(row) == 1
    expected = (3, T0) if bucket == "existing" else (2, T0 + 1)
    assert (row[0]["count"], row[0]["min_observed_at_us"], row[0]["max_observed_at_us"], row[0]["saturated"]) == \
        (expected[0], expected[1], T0 + 2, 0)


def test_many_concurrent_increments_on_two_instances_are_all_counted(world):
    a, b = world
    submit(a)
    tasks = [Background(lambda db=db: [recover("read", db, clock=Clock(T0 + i)) for i in range(25)]) for db in (a, b)]
    for task in tasks:
        task.join()
    assert all(task.error is None for task in tasks), [task.error for task in tasks]
    row = access_rows(a)
    assert len(row) == 1 and row[0]["count"] == 50


def test_a_lock_wait_past_the_timeout_refuses_and_writes_nothing(world):
    a, b = world
    submit(a)
    hold = Revocation(a, "update members set name='m1' where id='m1'")  # holds m1's row (SQLite: the database)
    quick = LedgerConfig("deploy-1", "pool:p1", QUOTA, lock_timeout_ms=200)
    try:
        assert hold.entered.wait(20)
        for call in (lambda: submit(b, name="run-2", config=quick, clock=never),
                     lambda: owner("close", b, config=quick, clock=never),
                     lambda: recover("close", b, config=quick, clock=never)):
            with pytest.raises(LockTimeout):
                call()
    finally:
        hold.release.set()
        hold.task.join()
    assert state(a) == "pending" and state(a, "run-2") is None and access_rows(a) == []


def test_calls_inside_another_transaction_refuse_without_touching_it(world):
    a, _ = world
    submit(a)
    with a.transaction():
        for call in (lambda: submit(a, name="run-2", clock=never), lambda: owner("read", a, clock=never),
                     lambda: recover("read", a, clock=never), lambda: recover("close", a, clock=never)):
            with pytest.raises(AmbientTransaction):
                call()
    assert state(a, "run-2") is None and state(a) == "pending" and access_rows(a) == []


# ---- config ------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("bad", [dict(names_per_submitter=0), dict(names_per_submitter=ex.MAX_QUOTA + 1),
                                 dict(names_per_submitter=True), dict(names_per_submitter=2.0), dict(lock_timeout_ms=0),
                                 dict(lock_timeout_ms=ex.MAX_INVENTORY_LOCK_TIMEOUT_MS + 1), dict(deployment="deploy-1\n"),
                                 dict(destination=""), dict(deployment=None)])
def test_config_is_validated_even_when_built_around_its_checks(world, bad):
    a, b = world
    with pytest.raises(InvalidRequest):
        dataclasses.replace(CONFIG, **bad)
    forged = LedgerConfig("deploy-1", "pool:p1", QUOTA)
    for key, value in bad.items():
        object.__setattr__(forged, key, value)
    for call in (lambda: submit(b, config=forged, clock=never), lambda: owner("read", b, config=forged, clock=never),
                 lambda: recover("close", b, config=forged, clock=never)):
        with pytest.raises(InvalidRequest):
            call()
    with pytest.raises(InvalidRequest):
        submit(b, config={"deployment": "deploy-1"}, clock=never)
    nothing_written(a)


def test_the_production_gate_stays_closed_and_nothing_serves_this_layer():
    with pytest.raises(GateUnavailable):
        ex.production_gate()
    import pathlib
    import re

    root = pathlib.Path(__file__).resolve().parents[1]
    imports = re.compile(r"^\s*(from|import)\s[^\n]*\bexecution_access\b", re.M)
    users = [p.name for folder in ("pool", "gymhub") for p in (root / folder).rglob("*.py") if imports.search(p.read_text())]
    assert users == [], "no route, CLI or consumer imports the access layer yet"


# ---- trusted helpers keep their behaviour ----------------------------------------------------------------------


def test_trusted_helpers_keep_their_signatures_and_record_an_unnamed_actor(world):
    a, b = world
    record = ex.create(a, SCOPE, "run-1", make_request(), quota=QUOTA, clock=Clock(T0))
    assert transitions(a) == {"accepted": ("trusted_internal", None, T0)}
    with b.transaction():  # get stays a plain read: it runs inside a caller's transaction
        assert ex.get(b, SCOPE, "run-1") == record
    ex.close(a, SCOPE, "run-1", make_request(), quota=QUOTA, clock=Clock(T0 + 1))
    assert transitions(a)["closed"] == ("trusted_internal", None, T0 + 1)
    assert ex.inventory(b, SCOPE, "absent", make_request(), quota=QUOTA, clock=Clock(LATE)).complete
    assert transitions(a, "absent") == {"closed": ("trusted_internal", None, LATE)}


TRANSITION_DAMAGE = {
    "accepted missing": "delete from execution_transitions where transition='accepted'",
    "closed missing": "delete from execution_transitions where transition='closed'",
    "accepted at another time": "update execution_transitions set at_us=at_us+1 where transition='accepted'",
    "unknown actor kind": "update execution_transitions set actor_kind='someone'",
    "owner without an actor": "update execution_transitions set actor_kind='owner', actor=null",
    "pre_audit with an actor": "update execution_transitions set actor_kind='pre_audit', actor='m1'",
    "unknown transition": "update execution_transitions set transition='dispatched' where transition='closed'",
    "accepted by another member as owner": "update execution_transitions set actor='m2' where transition='accepted'",
    "closed by another member as owner": "update execution_transitions set actor='m2' where transition='closed'",
    "accepted by recovery": "update execution_transitions set actor_kind='recovery', actor='adm' where transition='accepted'",
    "recovery without an actor": "update execution_transitions set actor_kind='recovery', actor=null where transition='closed'",
}


@pytest.mark.parametrize("damage", list(TRANSITION_DAMAGE))
def test_missing_or_inconsistent_transitions_refuse(world, damage):
    a, b = world
    submit(a)
    owner("close", a, clock=Clock(T0 + 1))
    a.run(TRANSITION_DAMAGE[damage])
    with pytest.raises(CorruptLedger):
        ex.get(b, SCOPE, "run-1")
    with pytest.raises(CorruptLedger):
        owner("read", b, clock=never)


def test_transition_history_stays_valid_after_its_actors_lose_their_roles(world):
    a, b = world
    submit(a)
    submit(a, name="run-2")
    recover("close", a, clock=Clock(T0 + 1))
    owner("close", a, name="run-2", clock=Clock(T0 + 2))
    assert transitions(a)["closed"] == ("recovery", "adm", T0 + 1), "a recovery closure names the admin, not the owner"
    for sql in ("delete from pool_members", "delete from members where id in ('m1', 'adm')", "delete from pools"):
        a.run(sql)
    assert ex.get(b, SCOPE, "run-1").state == "closed" and ex.get(b, SCOPE, "run-2").state == "closed", \
        "validation never consults today's members or roles"


def test_transitions_are_written_only_with_their_allowed_actors(world):
    a, _ = world
    for actor, transition in ((("owner", "m2"), "closed"), (("recovery", "adm"), "accepted"), (("someone", "m1"), "closed"),
                              (("trusted_internal", "m1"), "closed")):
        with pytest.raises(InvalidRequest):
            with a.transaction():
                ex._transition(a, SCOPE, "run-1", transition, actor, T0)
    assert a.one("select count(*) as n from execution_transitions")["n"] == 0


def test_a_closed_transition_on_a_pending_record_refuses(world):
    a, b = world
    submit(a)
    a.run("insert into execution_transitions (pool, submitter, name, transition, actor_kind, actor, at_us) "
          "values ('p1', 'm1', 'run-1', 'closed', 'owner', 'm1', 5)")
    with pytest.raises(CorruptLedger):
        ex.get(b, SCOPE, "run-1")


# ---- migration 5 -------------------------------------------------------------------------------------------------


def test_migration_5_backfills_only_recorded_transitions(db_url):
    db = open_db(db_url)
    own(db, "m1")
    ex.create(db, SCOPE, "pending", make_request(), quota=QUOTA, clock=Clock(T0))
    ex.create(db, SCOPE, "closed", make_request(), quota=QUOTA, clock=Clock(T0 + 1))
    ex.close(db, SCOPE, "closed", make_request(), quota=QUOTA, clock=Clock(T0 + 2))
    ex.close(db, SCOPE, "tomb", make_request(), quota=QUOTA, clock=Clock(T0 + 3))
    with db.transaction():  # back to a database at migration 4
        db.run("drop table execution_transitions")
        db.run("drop table execution_access")
        db.run("delete from schema_version where version=5")
    assert migrations.migrate(db) == [5] and migrations.latest() == 6  # 6 (tickets) stays applied
    assert migrations.MIGRATIONS[4].name.startswith("#131") and len(migrations.MIGRATIONS) == 6
    assert transitions(db, "pending") == {"accepted": ("pre_audit", None, T0)}
    assert transitions(db, "closed") == {"accepted": ("pre_audit", None, T0 + 1), "closed": ("pre_audit", None, T0 + 2)}
    assert transitions(db, "tomb") == {"closed": ("pre_audit", None, T0 + 3)}
    assert db.one("select count(*) as n from execution_access")["n"] == 0
    for name in ("pending", "closed", "tomb"):
        assert ex.get(db, SCOPE, name) is not None, "backfilled records read back"


# ---- DB.savepoint ---------------------------------------------------------------------------------------------------


class Boom(Exception):
    pass


def meta(db, key):
    row = db.one("select value from meta where key=?", key)
    return row and row["value"]


def put(db, key):
    db.run("insert into meta (key, value) values (?, 'x')", key)


def test_a_savepoint_rolls_back_only_its_own_work(world):
    a, b = world
    with a.transaction():
        put(a, "outer-1")
        with pytest.raises(Boom):
            with a.savepoint():
                put(a, "inner")
                raise Boom()
        with pytest.raises(Exception):  # a failed statement: Postgres aborts it, the savepoint recovers
            with a.savepoint():
                put(a, "outer-1")  # duplicate key
        with a.savepoint():
            put(a, "kept")
        put(a, "outer-2")
        assert meta(b, "outer-1") is None, "a release is not a commit"
    assert [meta(b, k) for k in ("outer-1", "inner", "kept", "outer-2")] == ["x", None, "x", "x"]


def test_nested_savepoints_and_a_callers_own_savepoint_do_not_collide(world):
    a, b = world
    with a.transaction():
        a.run("savepoint mine")
        put(a, "caller")
        with a.savepoint():
            put(a, "outer")
            with pytest.raises(Boom):
                with a.savepoint():
                    put(a, "inner")
                    raise Boom()
        a.run("rollback to savepoint mine")  # the caller's savepoint still exists and still works
        put(a, "after")
    assert [meta(b, k) for k in ("caller", "outer", "inner", "after")] == [None, None, None, "x"]


def test_a_savepoint_needs_a_valid_active_transaction(world):
    a, b = world
    with pytest.raises(NoTransaction):
        with a.savepoint():
            put(a, "never")
    assert meta(b, "never") is None
    if a.dialect != "postgres":
        return
    with pytest.raises(Boom):
        with a.transaction():
            put(a, "doomed")
            with pytest.raises(Exception):
                a.run("select 1/0")  # the transaction is now aborted
            with pytest.raises(NoTransaction):
                with a.savepoint():
                    pass
            raise Boom()
    assert meta(b, "doomed") is None
