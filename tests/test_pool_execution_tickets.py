"""Single-dispatch execution tickets (pool/executions.py, migration 6): database bookkeeping only.

SQLite here; Postgres in CI's pool-postgres job (POOL_TEST_POSTGRES). Concurrency tests use two
independent DB instances (their own connections and process locks) on one database: one side holds
its transaction open (a clock that blocks after its locks, or a removal paused after its machine
lock), the other is seen waiting on a database lock, then the first is released. Every barrier is
released and every thread joined in `finally`.

Only invented records and machines are used. Nothing here runs an executor, a container or a provider,
and nothing here is evidence that anything started or stopped: a ticket is a ledger row.
"""

import json
import re
import threading

import pytest

from pool import credentials, execution_access as acc, executions as ex, migrations, scheduler
from pool.artifacts import ChunkStore
from pool.db import NoTransaction, load_machine, now, open_db
from pool.executions import (AmbientTransaction, ClockRegressed, Conflict, CorruptLedger, DeadlineReached, GateUnavailable,
                             InvalidRequest, LockTimeout, MachineHasTicket, NameClosed, NotDispatchable)
from pool.server import collect_garbage

from tests.test_pool import db_url  # noqa: F401  (fixture)
from tests.test_pool_execution_access import (CB, CONFIG, LATE, TOKENS, access_rows, owner, recover, submit, transitions,
                                              world)  # noqa: F401  (world: fixture)
from tests.test_pool_executions import (CODE, DATA, QUOTA, SCOPE, T0, Background, Clock, Untouchable, make_request,
                                        make_spec, never, own, used, wait_until_blocked)

MACHINE_TOKENS = {m: "pa_ticket-" + m for m in ("a1", "a2", "a3", "a4", "a5")}
REG = T0 - 1  # registrations happen before the name is accepted (at T0)
EXPIRES = CB + 3_600_000_000  # make_request's default expires_at_us
TABLES = ("executions", "execution_transitions", "execution_tickets", "execution_executors", "execution_pins",
          "execution_quota", "execution_access", "jobs", "machines")


def add_machine(db, machine, pool="p1", owner_="m9", token=None, created_at=0.0, drain=0):
    db.run("insert into machines (id, pool, name, owner, token_hash, created_at, last_seen, drain) "
           "values (?, ?, ?, ?, ?, ?, 0, ?)", machine, pool, machine, owner_,
           None if token is False else credentials.token_hash(token or MACHINE_TOKENS[machine]), created_at, drain)


def register(db, machine="a1", pool="p1", deployment="deploy-1", destination="pool:p1", clock=None, **kw):
    return ex.register_executor(db, pool=pool, machine=machine, deployment=deployment, destination=destination,
                                clock=clock or Clock(REG), **kw)


def grant(db, machine="a1", clock=None, name="run-1", request=None, scope=SCOPE, **kw):
    return ex.dispatch(db, scope, name, request or make_request(), machine=machine, clock=clock or Clock(T0 + 1), **kw)


@pytest.fixture()
def ready(world):
    """world, plus machines a1, a2 (pool p1, both registered for deploy-1 / pool:p1) and a3 (pool p2,
    unregistered), and m1's pending run-1 (accepted at T0)."""
    a, b = world
    add_machine(a, "a1")
    add_machine(a, "a2")
    add_machine(a, "a3", pool="p2")
    register(a, "a1")
    register(a, "a2")
    submit(a)
    return a, b


def snapshot(db) -> dict:
    """Every row of the tables a ticket path could touch, ordered: for "nothing was written"."""
    return {table: sorted((json.dumps(row, sort_keys=True, default=str) for row in db.all(f"select * from {table}")))
            for table in TABLES}


def row(db, table, where="1=1", *args):
    return db.one(f"select * from {table} where {where}", *args)


def held_job(db):
    return row(db, "jobs", "status=?", ex.HELD)


# ---- the grant -------------------------------------------------------------------------------------------------


def test_a_grant_writes_one_ticket_and_leaves_the_held_job_and_quota_untouched(ready):
    a, b = ready
    job, quota, pins = held_job(a), used(a), a.all("select * from execution_pins order by artifact")
    answer = grant(a)
    assert answer.new and not answer.stop_requested and answer.stop_requested_at_us is None
    assert answer.stop_requested_by is None
    t = answer.ticket
    assert re.fullmatch(r"t[0-9a-f]{32}", t.ticket), "128 random bits"
    assert (t.pool, t.submitter, t.name, t.machine, t.job) == ("p1", "m1", "run-1", "a1", job["id"])
    assert (t.deployment, t.destination, t.create_by_us, t.expires_at_us) == ("deploy-1", "pool:p1", CB, EXPIRES)
    assert t.granted_at_us == T0 + 1 and t.executor_registered_at_us == REG
    executor = row(a, "execution_executors", "machine='a1'")
    assert (t.executor_identity, t.executor_digest) == (executor["identity"], executor["digest"]), "registration snapshot"
    assert t.request_digest == ex.Terms.parse(make_request()).digest
    assert t.digest == ex.sha256(ex.canonical(t.body()))
    record = answer.record
    assert record.state == "dispatched" and record.closed_at_us is None and record.closed_reason is None
    assert record.ticket == t and ex.ticket(b, SCOPE, "run-1") == t and ex.get(b, SCOPE, "run-1") == record
    assert held_job(a) == job, "the HELD job's bytes are unchanged: machine stays null"
    assert used(a) == quota == 1 and a.all("select * from execution_pins order by artifact") == pins
    assert transitions(a) == {"accepted": ("owner", "m1", T0), "dispatched": ("trusted_internal", None, T0 + 1)}
    assert a.one("select count(*) as n from execution_tickets")["n"] == 1


def test_ticket_ids_are_128_bit_random_and_unique(ready):
    a, _ = ready
    seen = set()
    for i in range(8):
        submit(a, name=f"n{i}")
        seen.add(grant(a, name=f"n{i}").ticket.ticket)
    assert len(seen) == 8 and all(re.fullmatch(r"t[0-9a-f]{32}", t) for t in seen)
    one = row(a, "execution_tickets", "name='n0'")
    clone = dict(one, name="n-clone", job="j-clone")
    with pytest.raises(Exception):  # the unique constraint backs the random id
        with a.transaction():
            a.run(f"insert into execution_tickets ({', '.join(clone)}) values ({', '.join('?' * len(clone))})",
                  *clone.values())
    assert row(a, "execution_tickets", "name='n-clone'") is None


def test_an_absent_name_is_not_dispatchable_and_dispatch_creates_nothing(ready):
    a, _ = ready
    before = snapshot(a)
    with pytest.raises(NotDispatchable):
        grant(a, name="never-created")
    assert snapshot(a) == before


# ---- replay -------------------------------------------------------------------------------------------------------


def test_a_lost_response_replays_on_another_instance_without_machine_registration_or_clock(ready):
    a, b = ready
    first = grant(a)
    # Everything a fresh grant would look at changes or goes; the replay looks at none of it.
    a.run("update machines set drain=1, owner='someone-else', token_hash=? where id='a1'", credentials.token_hash("pa_new"))
    a.run("update execution_executors set deployment='deploy-2', pool='p2' where machine='a1'")
    again = grant(b, clock=never)
    assert not again.new and again.ticket == first.ticket and again.record == first.record
    a.run("delete from execution_executors where machine='a1'")
    a.run("delete from machines where id='a1'")
    third = grant(b, clock=never)
    assert not third.new and third.ticket == first.ticket, "the ticket is checked only against itself"


@pytest.mark.parametrize("late", [CB, EXPIRES + 1])
def test_a_replay_after_create_by_or_expiry_returns_the_same_ticket(ready, late):
    a, b = ready
    first = grant(a)
    again = grant(b, clock=Clock(late))
    assert not again.new and again.ticket == first.ticket and again.record.state == "dispatched"


def test_another_machine_or_other_terms_never_get_the_ticket(ready):
    a, b = ready
    first = grant(a)
    before = snapshot(a)
    with pytest.raises(Conflict):
        grant(b, machine="a2", clock=never)
    with pytest.raises(Conflict):
        grant(b, request=make_request(create_by=CB + 1), clock=never)
    assert snapshot(a) == before and ex.ticket(a, SCOPE, "run-1") == first.ticket


@pytest.mark.parametrize("same_machine", [True, False])
def test_concurrent_grants_on_two_instances_decide_once(ready, same_machine):
    a, b = ready
    first = Clock(T0 + 1, hold=True)
    one = two = None
    try:
        one = Background(lambda: grant(a, clock=first))
        assert first.entered.wait(20), one.error
        two = Background(lambda: grant(b, machine="a1" if same_machine else "a2", clock=never))
        wait_until_blocked(a, two)
    finally:
        first.release.set()
        for task in (one, two):
            if task:
                task.join()
    assert one.error is None and one.result.new
    if same_machine:
        assert two.error is None and not two.result.new and two.result.ticket == one.result.ticket
    else:
        assert isinstance(two.error, Conflict)
    assert a.one("select count(*) as n from execution_tickets")["n"] == 1


# ---- deadline and clock ---------------------------------------------------------------------------------------------


def test_create_by_is_exact_and_a_late_first_grant_commits_the_closure_before_refusing(ready):
    a, b = ready
    submit(a, name="early")
    assert grant(a, name="early", clock=Clock(CB - 1)).new
    machine, executor = row(a, "machines", "id='a1'"), row(a, "execution_executors", "machine='a1'")
    with pytest.raises(DeadlineReached) as late:
        grant(b, clock=Clock(CB))
    closed = late.value.record
    assert closed.state == "closed" and closed.closed_reason == ex.CLOSED_REASON and closed.closed_at_us == CB
    assert ex.get(a, SCOPE, "run-1") == closed, "committed before the refusal"
    assert transitions(a)["closed"] == ("trusted_internal", None, CB)
    assert row(a, "execution_tickets", "name='run-1'") is None
    assert row(a, "machines", "id='a1'") == machine and row(a, "execution_executors", "machine='a1'") == executor
    with pytest.raises(NameClosed):
        grant(b, clock=never)


def test_the_clock_floor_is_the_later_of_acceptance_and_registration(ready):
    a, _ = ready
    add_machine(a, "a4")
    register(a, "a4", clock=Clock(T0 + 10))
    before = snapshot(a)
    with pytest.raises(ClockRegressed):  # after acceptance, before a4's registration
        grant(a, machine="a4", clock=Clock(T0 + 9))
    with pytest.raises(ClockRegressed):  # before acceptance
        grant(a, clock=Clock(T0 - 1))
    assert snapshot(a) == before
    assert grant(a, machine="a4", clock=Clock(T0 + 10)).ticket.granted_at_us == T0 + 10, "the floor itself is allowed"


def test_the_floor_is_checked_before_the_deadline_closure(ready):
    a, _ = ready
    add_machine(a, "a4")
    register(a, "a4", clock=Clock(CB + 10))  # registered after the name's create_by
    before = snapshot(a)
    with pytest.raises(ClockRegressed):  # past create_by, but before the registration: nothing closes
        grant(a, machine="a4", clock=Clock(CB + 5))
    assert snapshot(a) == before and ex.get(a, SCOPE, "run-1").state == "pending"
    with pytest.raises(DeadlineReached):
        grant(a, machine="a4", clock=Clock(CB + 10))
    assert ex.get(a, SCOPE, "run-1").closed_reason == ex.CLOSED_REASON


@pytest.mark.parametrize("value", [float(T0 + 1), str(T0 + 1), True, ex.MIN_US - 1, ex.MAX_US + 1])
def test_clock_values_are_type_and_range_checked(ready, value):
    a, _ = ready
    add_machine(a, "a4")
    before = snapshot(a)
    with pytest.raises(CorruptLedger):
        grant(a, clock=lambda db: value)
    with pytest.raises(CorruptLedger):
        register(a, "a4", clock=lambda db: value)
    assert snapshot(a) == before


# ---- eligibility of a fresh grant -----------------------------------------------------------------------------------


ELIGIBILITY = {
    "unregistered machine": ("a3", None),
    "machine in another pool, registered there": ("a3", "register-p2"),
    "missing machine": ("a9", None),
    "drained machine": ("a1", "update machines set drain=1 where id='a1'"),
    "registered for another deployment": ("a1", ("deployment", "deploy-2")),
    "registered for another destination": ("a1", ("destination", "pool:p9")),
    "credential changed": ("a1", "update machines set token_hash='rotated' where id='a1'"),
    "owner changed": ("a1", "update machines set owner='m2' where id='a1'"),
    "machine re-created later": ("a1", "update machines set created_at=1 where id='a1'"),
    "machine moved pools": ("a1", "update machines set pool='p2' where id='a1'"),
    "machine without a token": ("a1", "update machines set token_hash=null where id='a1'"),
}


def reseal_executor(db, machine="a1"):
    r = row(db, "execution_executors", "machine=?", machine)
    return ex._executor_digest(machine, r["pool"], r["deployment"], r["destination"], r["identity"], r["registered_at_us"])


@pytest.mark.parametrize("case", list(ELIGIBILITY))
def test_a_fresh_grant_needs_an_eligible_registered_machine(ready, case):
    a, b = ready
    machine, change = ELIGIBILITY[case]
    if change == "register-p2":
        register(a, "a3", pool="p2", destination="pool:p2")
    elif type(change) is tuple:  # a consistent registration (digest resealed) for other terms
        field, value = change
        a.run(f"update execution_executors set {field}=? where machine='a1'", value)
        a.run("update execution_executors set digest=? where machine='a1'", reseal_executor(a))
    elif change:
        a.run(change)
    before = snapshot(a)
    with pytest.raises(NotDispatchable):
        grant(b, machine=machine)
    assert snapshot(a) == before and ex.get(a, SCOPE, "run-1").state == "pending"


def test_a_corrupt_registration_refuses_a_fresh_grant(ready):
    a, b = ready
    a.run("update execution_executors set registered_at_us=registered_at_us+1 where machine='a1'")
    with pytest.raises(CorruptLedger):
        grant(b)
    assert ex.get(a, SCOPE, "run-1").state == "pending"


def test_a_removed_ticketless_identity_cannot_be_inherited(ready):
    a, b = ready
    with a.transaction():  # what pool.server's guarded removal does for a ticketless machine
        ex.refuse_ticketed_machine(a, "a1")
        a.run("delete from execution_executors where machine='a1'")
        a.run("delete from machines where id='a1'")
    add_machine(a, "a1", owner_="m2", token="pa_replacement", created_at=5.0)  # the id comes back
    with pytest.raises(NotDispatchable):
        grant(b)
    # Even a stale registration left behind (if removal had not deleted it) does not carry over.
    stale = row(a, "execution_executors", "machine='a2'")
    a.run("insert into execution_executors (machine, pool, deployment, destination, identity, registered_at_us, digest) "
          "values ('a1', 'p1', 'deploy-1', 'pool:p1', ?, ?, ?)", stale["identity"], REG,
          ex._executor_digest("a1", "p1", "deploy-1", "pool:p1", stale["identity"], REG))
    with pytest.raises(NotDispatchable):
        grant(b)
    a.run("delete from execution_executors where machine='a1'")
    assert register(a, "a1").new, "the new machine needs its own explicit registration"
    assert grant(b).new


# ---- registration -------------------------------------------------------------------------------------------------


def test_registration_replays_and_conflicts(ready):
    a, b = ready
    first = row(a, "execution_executors", "machine='a1'")
    again = register(b, "a1", clock=never)
    assert not again.new and again.registered_at_us == REG and again.digest == first["digest"]
    with pytest.raises(Conflict):
        register(b, "a1", deployment="deploy-2", clock=never)
    with pytest.raises(Conflict):
        register(b, "a1", destination="pool:p9", clock=never)
    a.run("update machines set token_hash='rotated' where id='a1'")
    with pytest.raises(Conflict):  # the registration was for the machine's old identity
        register(b, "a1", clock=never)
    assert row(a, "execution_executors", "machine='a1'") == first
    with pytest.raises(NotDispatchable):
        register(b, "a3")  # in p2, not p1
    with pytest.raises(NotDispatchable):
        register(b, "a9")  # missing
    add_machine(a, "a5", token=False)
    with pytest.raises(NotDispatchable):
        register(b, "a5")  # no token: no identity


def test_registration_keeps_no_credential_material(ready):
    a, _ = ready
    executor = register(a, "a1", clock=never)
    token_hash = credentials.token_hash(MACHINE_TOKENS["a1"])
    stored = json.dumps(row(a, "execution_executors", "machine='a1'")) + json.dumps(row(a, "execution_tickets") or {})
    assert token_hash not in repr(executor) and token_hash not in stored and MACHINE_TOKENS["a1"] not in stored
    assert executor.identity == ex.machine_identity(row(a, "machines", "id='a1'"))


@pytest.mark.parametrize("same, created_at", [(True, 0), (True, -0.0), (True, 0.0), (False, 1e-9), (False, 1.0)])
def test_created_at_is_hashed_by_its_exact_float_value(same, created_at):
    base = {"id": "a1", "pool": "p1", "owner": "m9", "token_hash": "h", "created_at": 0.0}
    assert (ex.machine_identity(base) == ex.machine_identity(dict(base, created_at=created_at))) is same


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), True, "0", None, 2 ** 60])
def test_an_unusable_created_at_is_not_an_identity(bad):
    with pytest.raises(NotDispatchable):
        ex.machine_identity({"id": "a1", "pool": "p1", "owner": "m9", "token_hash": "h", "created_at": bad})


def test_concurrent_registrations_decide_once(world):
    a, b = world
    add_machine(a, "a1")
    first = Clock(REG, hold=True)
    one = two = None
    try:
        one = Background(lambda: register(a, "a1", clock=first))
        assert first.entered.wait(20), one.error
        two = Background(lambda: register(b, "a1", clock=Clock(REG + 5)))
        wait_until_blocked(a, two)
    finally:
        first.release.set()
        for task in (one, two):
            if task:
                task.join()
    assert one.error is None and two.error is None
    assert one.result.new and not two.result.new and two.result.registered_at_us == REG
    assert a.one("select count(*) as n from execution_executors")["n"] == 1


# ---- machine removal (the database part of pool.server's guard; root covers the HTTP routes) -------------------------


def remove(db, machine="a1", pause: threading.Event | None = None, resume: threading.Event | None = None):
    """pool.server's guarded removal, reduced to its database steps."""
    with ex._top_level(db, ex.DEFAULT_LOCK_TIMEOUT_MS):
        ex.refuse_ticketed_machine(db, machine)  # takes the machine row (for update), then reads tickets
        if pause:
            pause.set()
            assert resume.wait(30), "removal barrier never released"
        db.run("delete from execution_executors where machine=?", machine)
        db.run("delete from machines where id=?", machine)
        db.run("delete from chunk_locations where machine=?", machine)


def test_a_ticket_blocks_removal_of_exactly_its_machine(ready):
    a, b = ready
    grant(a)
    owner("close", a, clock=Clock(T0 + 2))  # a stop request does not release it either
    before = snapshot(a)
    with pytest.raises(MachineHasTicket):
        remove(b, "a1")
    assert snapshot(a) == before
    remove(b, "a2")  # another machine of the same pool is unaffected
    assert row(a, "machines", "id='a2'") is None and row(a, "execution_executors", "machine='a2'") is None


def test_any_ticket_row_blocks_removal_even_one_that_does_not_parse(ready):
    a, b = ready
    a.run("insert into execution_tickets (pool, submitter, name, ticket, request_digest, job, machine, deployment, "
          "destination, executor_identity, executor_registered_at_us, executor_digest, create_by_us, expires_at_us, "
          "granted_at_us, digest) values ('p9', 'nobody', 'orphan', 'garbage', 'x', 'jx', 'a2', 'd', 'd', 'x', 0, 'x', 0, 0, "
          "0, 'x')")
    with pytest.raises(MachineHasTicket):
        remove(b, "a2")
    assert row(a, "machines", "id='a2'")


def test_the_removal_guard_needs_the_callers_transaction(ready):
    a, _ = ready
    with pytest.raises(NoTransaction):
        ex.refuse_ticketed_machine(a, "a1")
    with pytest.raises(InvalidRequest):
        with a.transaction():
            ex.refuse_ticketed_machine(a, None)


def test_a_grant_holding_the_machine_first_makes_removal_refuse(ready):
    a, b = ready
    first = Clock(T0 + 1, hold=True)
    granting = removing = None
    try:
        granting = Background(lambda: grant(a, clock=first))
        assert first.entered.wait(20), granting.error
        removing = Background(lambda: remove(b, "a1"))
        wait_until_blocked(a, removing)
    finally:
        first.release.set()
        for task in (granting, removing):
            if task:
                task.join()
    assert granting.error is None and granting.result.new
    assert isinstance(removing.error, MachineHasTicket)
    assert row(a, "machines", "id='a1'") and row(a, "execution_executors", "machine='a1'")


def test_a_removal_holding_the_machine_first_makes_the_grant_refuse(ready):
    a, b = ready
    pause, resume = threading.Event(), threading.Event()
    removing = granting = None
    try:
        removing = Background(lambda: remove(a, "a1", pause, resume))
        assert pause.wait(20), removing.error
        granting = Background(lambda: grant(b, clock=Clock(T0 + 1)))
        wait_until_blocked(a, granting)
    finally:
        resume.set()
        for task in (removing, granting):
            if task:
                task.join()
    assert removing.error is None
    assert isinstance(granting.error, NotDispatchable)
    assert ex.get(a, SCOPE, "run-1").state == "pending" and a.one("select 1 as x from execution_tickets") is None


def test_a_registration_holding_the_machine_first_is_removed_with_it(world):
    a, b = world
    add_machine(a, "a1")
    first = Clock(REG, hold=True)
    registering = removing = None
    try:
        registering = Background(lambda: register(a, "a1", clock=first))
        assert first.entered.wait(20), registering.error
        removing = Background(lambda: remove(b, "a1"))
        wait_until_blocked(a, removing)
    finally:
        first.release.set()
        for task in (registering, removing):
            if task:
                task.join()
    assert registering.error is None and removing.error is None
    assert row(a, "machines", "id='a1'") is None and row(a, "execution_executors", "machine='a1'") is None


def test_a_removal_holding_the_machine_first_makes_the_registration_refuse(world):
    a, b = world
    add_machine(a, "a1")
    pause, resume = threading.Event(), threading.Event()
    removing = registering = None
    try:
        removing = Background(lambda: remove(a, "a1", pause, resume))
        assert pause.wait(20), removing.error
        registering = Background(lambda: register(b, "a1"))
        wait_until_blocked(a, registering)
    finally:
        resume.set()
        for task in (removing, registering):
            if task:
                task.join()
    assert removing.error is None and isinstance(registering.error, NotDispatchable)
    assert row(a, "execution_executors", "machine='a1'") is None


def test_a_grant_during_an_uncommitted_registration_waits_for_it(world):
    """Registration holds the machine row for update (SQLite: the whole database), so a grant waits for
    its commit and then uses it."""
    a, b = world
    add_machine(a, "a1")
    submit(a)
    first = Clock(REG, hold=True)
    registering = granting = None
    try:
        registering = Background(lambda: register(a, "a1", clock=first))
        assert first.entered.wait(20), registering.error
        granting = Background(lambda: grant(b))
        wait_until_blocked(a, granting)
    finally:
        first.release.set()
        for task in (registering, granting):
            if task:
                task.join()
    assert registering.error is None and granting.error is None and granting.result.new


# ---- cancellation against the grant ----------------------------------------------------------------------------------


def closer(kind, db, clock):
    if kind == "owner":
        return owner("close", db, clock=clock)
    if kind == "recovery":
        return recover("close", db, clock=clock)
    if kind == "pool_admin":
        return acc.close(db, TOKENS["padm"], "p1", "run-1", make_request(), config=CONFIG, target="m1",
                         authority="pool_admin", clock=clock)
    return ex.close(db, SCOPE, "run-1", make_request(), quota=QUOTA, clock=clock)


KINDS = {"owner": "owner", "recovery": "recovery", "pool_admin": "pool_admin", "trusted": "trusted_internal"}


@pytest.mark.parametrize("kind", list(KINDS))
def test_a_grant_holding_the_key_first_turns_the_close_into_a_stop_request(ready, kind):
    a, b = ready
    first = Clock(T0 + 1, hold=True)
    granting = closing = None
    try:
        granting = Background(lambda: grant(a, clock=first))
        assert first.entered.wait(20), granting.error
        closing = Background(lambda: closer(kind, b, Clock(T0 + 2)))
        wait_until_blocked(a, closing)
    finally:
        first.release.set()
        for task in (granting, closing):
            if task:
                task.join()
    assert granting.error is None and closing.error is None
    view = closing.result
    assert view.state == "dispatched" and view.closed_reason is None and view.closed_at_us is None
    assert view.stop_requested and view.stop_requested_at_us == T0 + 2 and view.stop_requested_by == KINDS[kind]
    found = transitions(a)
    assert set(found) == {"accepted", "dispatched", "stop_requested"} and "closed" not in found


@pytest.mark.parametrize("kind", list(KINDS))
def test_a_close_holding_the_key_first_fences_the_grant(ready, kind):
    a, b = ready
    first = Clock(T0 + 1, hold=True)
    closing = granting = None
    try:
        closing = Background(lambda: closer(kind, a, first))
        assert first.entered.wait(20), closing.error
        granting = Background(lambda: grant(b, clock=never))
        wait_until_blocked(a, granting)
    finally:
        first.release.set()
        for task in (closing, granting):
            if task:
                task.join()
    assert closing.error is None and closing.result.state == "closed"
    assert closing.result.closed_reason == ex.CLOSED_REASON
    assert isinstance(granting.error, NameClosed) and a.one("select 1 as x from execution_tickets") is None


# ---- stop requests and inventory through every access path ---------------------------------------------------------


@pytest.mark.parametrize("kind", ["owner", "recovery", "pool_admin"])
def test_a_close_of_a_dispatched_name_records_one_stop_request_and_never_closes(ready, kind):
    a, b = ready
    granted = grant(a)
    quota, pins = used(a), a.all("select * from execution_pins order by artifact")
    view = closer(kind, b, Clock(LATE))
    assert view.new and view.state == "dispatched" and view.closed_reason is None and view.closed_at_us is None
    assert (view.stop_requested, view.stop_requested_at_us, view.stop_requested_by) == (True, LATE, kind)
    shown = view.as_dict()
    assert {"stop_requested", "stop_requested_at_us", "stop_requested_by"} <= set(shown)
    assert "ticket" not in shown and "machine" not in json.dumps(shown), "no ticket or machine in a member's view"
    again = closer(kind, b, Clock(LATE + 5))
    assert not again.new and again.stop_requested_at_us == LATE, "one stop request, kept as first recorded"
    assert used(a) == quota and a.all("select * from execution_pins order by artifact") == pins
    if kind != "owner":
        assert {(r["action"], r["outcome"], r["count"]) for r in access_rows(a)} == {
            ("close" if kind == "recovery" else "pool_admin_close", "ok", 2)}
    replay = grant(b, clock=never)
    assert not replay.new and replay.ticket == granted.ticket
    assert (replay.stop_requested, replay.stop_requested_at_us, replay.stop_requested_by) == (True, LATE, kind)
    assert ex.get(a, SCOPE, "run-1").closed_reason is None and "closed" not in transitions(a)


@pytest.mark.parametrize("at", [T0 + 2, CB, LATE, EXPIRES + 1])
@pytest.mark.parametrize("who", ["trusted", "owner", "recovery"])
def test_inventory_of_a_dispatched_name_is_never_complete_and_writes_nothing(ready, at, who):
    a, b = ready
    grant(a)
    before = snapshot(a)
    if who == "trusted":
        answer = ex.inventory(b, SCOPE, "run-1", make_request(), quota=QUOTA, clock=Clock(at))
    else:
        answer = (owner if who == "owner" else recover)("inventory", b, clock=Clock(at))
    assert not answer.complete and answer.reason == "dispatched_stop_unknown" and answer.as_of_us is None
    assert answer.state == "dispatched" and answer.closed_at_us is None and not answer.stop_requested
    assert set(answer.as_dict()) >= {"stop_requested", "stop_requested_at_us", "stop_requested_by"}
    after = snapshot(a)
    if who == "recovery":  # only its bounded counter
        assert [r["outcome"] for r in access_rows(a)] == ["incomplete"]
        after["execution_access"] = before["execution_access"]
    assert after == before


def test_inventory_after_a_stop_request_shows_it_and_stays_incomplete(ready):
    a, b = ready
    grant(a)
    recover("close", a, clock=Clock(T0 + 3))
    answer = ex.inventory(b, SCOPE, "run-1", make_request(), quota=QUOTA, clock=Clock(EXPIRES + 1))
    assert not answer.complete and answer.reason == "dispatched_stop_unknown"
    assert (answer.stop_requested, answer.stop_requested_at_us, answer.stop_requested_by) == (True, T0 + 3, "recovery")


def test_views_of_names_that_were_never_dispatched_keep_their_shape(ready):
    a, _ = ready
    view = submit(a, name="other")
    assert "stop_requested" not in view.as_dict()
    answer = ex.inventory(a, SCOPE, "other", make_request(), quota=QUOTA, clock=Clock(LATE))
    assert answer.complete and "stop_requested" not in answer.as_dict()


def test_a_submit_replay_of_a_dispatched_name_reads_it_back(ready):
    a, b = ready
    grant(a)
    jobs = a.one("select count(*) as n from jobs")["n"]
    view = submit(b, clock=never)
    assert not view.new and view.state == "dispatched" and a.one("select count(*) as n from jobs")["n"] == jobs


# ---- failures roll back -----------------------------------------------------------------------------------------------


@pytest.mark.parametrize("where", ["update executions set state='dispatched'", "insert into execution_transitions"])
def test_a_failure_inside_the_grant_rolls_everything_back(ready, monkeypatch, where):
    a, b = ready
    run = b.run

    def broken(sql, *args):
        if sql.startswith(where):
            raise RuntimeError("invented failure inside the grant")
        return run(sql, *args)

    monkeypatch.setattr(b, "run", broken)
    before = snapshot(a)
    with pytest.raises(RuntimeError, match="invented failure"):
        grant(b)
    assert snapshot(a) == before and ex.get(a, SCOPE, "run-1").state == "pending"


def test_a_lock_wait_past_the_timeout_refuses_and_writes_nothing(ready):
    a, b = ready
    first = Clock(T0 + 1, hold=True)  # a grant holding the key, the machine row (for share) and the registration
    holder = None
    try:
        holder = Background(lambda: grant(a, clock=first))
        assert first.entered.wait(20), holder.error
        with pytest.raises(LockTimeout):  # waits on the key
            grant(b, clock=never, lock_timeout_ms=200)
        with pytest.raises(LockTimeout):  # waits on the machine row
            register(b, "a1", clock=never, lock_timeout_ms=200)
        with pytest.raises(LockTimeout):  # waits on the machine row
            with ex._top_level(b, 200):  # as pool.server's removal runs it
                ex.refuse_ticketed_machine(b, "a1")
    finally:
        first.release.set()
        if holder:
            holder.join()
    assert holder.error is None and holder.result.new
    assert a.one("select count(*) as n from execution_tickets")["n"] == 1 and row(a, "machines", "id='a1'")


def test_ticket_calls_inside_another_transaction_refuse_without_touching_it(ready):
    a, _ = ready
    before = snapshot(a)
    with a.transaction():
        with pytest.raises(AmbientTransaction):
            grant(a, clock=never)
        with pytest.raises(AmbientTransaction):
            register(a, "a1", clock=never)
    assert snapshot(a) == before


BAD_CALLS = {
    "machine id": lambda: ex.dispatch(Untouchable(), SCOPE, "run-1", make_request(), machine="a 1"),
    "machine type": lambda: ex.dispatch(Untouchable(), SCOPE, "run-1", make_request(), machine=None),
    "scope": lambda: ex.dispatch(Untouchable(), ("p1", "m1"), "run-1", make_request(), machine="a1"),
    "name": lambda: ex.dispatch(Untouchable(), SCOPE, "bad name", make_request(), machine="a1"),
    "terms": lambda: ex.dispatch(Untouchable(), SCOPE, "run-1", dict(make_request(), retention="never"), machine="a1"),
    "lock timeout": lambda: ex.dispatch(Untouchable(), SCOPE, "run-1", make_request(), machine="a1", lock_timeout_ms=0),
    "register pool": lambda: ex.register_executor(Untouchable(), pool="", machine="a1", deployment="d", destination="d"),
    "register machine": lambda: ex.register_executor(Untouchable(), pool="p1", machine="a\n", deployment="d",
                                                     destination="d"),
    "register deployment": lambda: ex.register_executor(Untouchable(), pool="p1", machine="a1", deployment=" ",
                                                        destination="d"),
    "register lock timeout": lambda: ex.register_executor(Untouchable(), pool="p1", machine="a1", deployment="d",
                                                          destination="d", lock_timeout_ms=10 ** 9),
}


@pytest.mark.parametrize("case", list(BAD_CALLS))
def test_bad_ticket_calls_are_refused_before_the_database(case):
    with pytest.raises(InvalidRequest):
        BAD_CALLS[case]()


# ---- readers refuse contradictions ----------------------------------------------------------------------------------


def reseal_ticket(db):
    """Recompute the ticket's digests after a test edit, so a check other than the digest must refuse."""
    k = row(db, "execution_tickets")
    executor = ex._executor_digest(k["machine"], k["pool"], k["deployment"], k["destination"], k["executor_identity"],
                                   k["executor_registered_at_us"])
    ticket = ex.Ticket(*(k[c] for c in ("ticket", "pool", "submitter", "name", "request_digest", "job", "machine",
                                        "deployment", "destination", "executor_identity", "executor_registered_at_us")),
                       executor, k["create_by_us"], k["expires_at_us"], k["granted_at_us"], "")
    db.run("update execution_tickets set executor_digest=?, digest=?", executor, ex.sha256(ex.canonical(ticket.body())))


TICKET_DAMAGE = {
    "back to pending with its ticket": ["update executions set state='pending'"],
    "closed with a ticket": ["update executions set state='closed', closed_at=accepted_at+2, closed_reason='never_dispatched'",
                             "insert into execution_transitions (pool, submitter, name, transition, actor_kind, actor, at_us) "
                             "select pool, submitter, name, 'closed', 'trusted_internal', null, at_us+1 "
                             "from execution_transitions where transition='dispatched'"],
    "dispatched without its ticket": ["delete from execution_tickets"],
    "an unknown state": ["update executions set state='stopped'"],
    "a never_dispatched reason on a dispatched record": ["update executions set closed_reason='never_dispatched'"],
    "ticket id": ["update execution_tickets set ticket='t" + "0" * 32 + "'"],
    "short ticket id": ["update execution_tickets set ticket='t0123'", "reseal"],
    "request digest": ["update execution_tickets set request_digest='sha256:" + "e" * 64 + "'", "reseal"],
    "job": ["update execution_tickets set job='j-other'", "reseal"],
    "machine": ["update execution_tickets set machine='a2'"],
    "deployment": ["update execution_tickets set deployment='deploy-2'", "reseal"],
    "destination": ["update execution_tickets set destination='pool:p9'", "reseal"],
    "identity": ["update execution_tickets set executor_identity='sha256:" + "f" * 64 + "'"],
    "registration time": ["update execution_tickets set executor_registered_at_us=executor_registered_at_us-1"],
    "registered after the grant": ["update execution_tickets set executor_registered_at_us=granted_at_us+1", "reseal"],
    "granted before acceptance": ["update execution_tickets set granted_at_us=granted_at_us-2",
                                  "update execution_transitions set at_us=at_us-2 where transition='dispatched'", "reseal"],
    "granted at create_by": ["update execution_tickets set granted_at_us=create_by_us",
                             "update execution_transitions set at_us=? where transition='dispatched'", "reseal"],
    "executor digest": ["update execution_tickets set executor_digest='sha256:" + "0" * 64 + "'"],
    "create_by": ["update execution_tickets set create_by_us=create_by_us+1", "reseal"],
    "expires_at": ["update execution_tickets set expires_at_us=expires_at_us+1", "reseal"],
    "granted_at vs transition": ["update execution_tickets set granted_at_us=granted_at_us+1", "reseal"],
    "digest": ["update execution_tickets set digest='sha256:" + "0" * 64 + "'"],
    "dispatched transition missing": ["delete from execution_transitions where transition='dispatched'"],
    "dispatched by an owner": ["update execution_transitions set actor_kind='owner', actor='m1' where transition='dispatched'"],
    "dispatched by pre_audit": ["update execution_transitions set actor_kind='pre_audit' where transition='dispatched'"],
    "stop request by pre_audit": ["stop", "update execution_transitions set actor_kind='pre_audit', actor=null "
                                          "where transition='stop_requested'"],
    "stop request by another owner": ["stop", "update execution_transitions set actor='m2' where transition='stop_requested'"],
    "held job given a machine": ["update jobs set machine='a1' where status='ledger_held'"],
    "held job queued": ["update jobs set status='queued' where status='ledger_held'"],
}


@pytest.mark.parametrize("damage", list(TICKET_DAMAGE))
def test_inconsistent_tickets_and_states_refuse_on_every_path(ready, damage):
    a, b = ready
    grant(a)
    for step in TICKET_DAMAGE[damage]:
        if step == "reseal":
            reseal_ticket(a)
        elif step == "stop":
            owner("close", a, clock=Clock(T0 + 3))
        else:
            a.run(step, *([CB] if "?" in step else []))
    with pytest.raises(CorruptLedger):
        ex.get(b, SCOPE, "run-1")
    with pytest.raises(CorruptLedger):
        grant(b, clock=never)
    with pytest.raises(CorruptLedger):
        ex.close(b, SCOPE, "run-1", make_request(), quota=QUOTA, clock=Clock(LATE))
    with pytest.raises(CorruptLedger):
        ex.inventory(b, SCOPE, "run-1", make_request(), quota=QUOTA, clock=Clock(LATE))
    assert "closed" not in transitions(a) or damage == "closed with a ticket"


def test_a_ticket_on_a_name_that_was_never_dispatched_refuses(ready):
    a, b = ready
    submit(a, name="other")
    grant(a)
    a.run("update execution_tickets set name='other'")  # moved onto a pending record
    for name in ("run-1", "other"):
        with pytest.raises(CorruptLedger):
            ex.get(b, SCOPE, name)
    a.run("update execution_tickets set name='run-1'")
    ex.close(a, SCOPE, "other", make_request(), quota=QUOTA, clock=Clock(T0 + 5))
    a.run("update execution_tickets set name='other'")  # moved onto a closed record
    with pytest.raises(CorruptLedger):
        ex.get(b, SCOPE, "other")


def test_a_stop_request_on_a_pending_record_refuses(ready):
    a, b = ready
    a.run("insert into execution_transitions (pool, submitter, name, transition, actor_kind, actor, at_us) "
          "values ('p1', 'm1', 'run-1', 'stop_requested', 'owner', 'm1', ?)", T0 + 1)
    with pytest.raises(CorruptLedger):
        ex.get(b, SCOPE, "run-1")


def test_a_reader_that_does_not_see_tickets_refuses_a_dispatched_record(ready):
    """Code from before migration 6 never joins execution_tickets: to it a dispatched record is an
    unknown state. _load without a ticket stands for that reader (it is the same check)."""
    a, _ = ready
    grant(a)
    record = row(a, "executions", "name='run-1'")
    found = a.all("select transition, actor_kind, actor, at_us from execution_transitions where name='run-1'")
    with pytest.raises(CorruptLedger):
        ex._load(a, record, found)


def test_the_dispatched_transition_is_trusted_internal_only(ready):
    a, _ = ready
    with a.transaction():
        for actor in (("owner", "m1"), ("recovery", "adm"), ("pool_admin", "padm")):
            with pytest.raises(InvalidRequest):
                ex._transition(a, SCOPE, "run-1", "dispatched", actor, T0 + 1)


# ---- migration 6 --------------------------------------------------------------------------------------------------------


def test_migration_6_adds_tables_only_and_leaves_existing_rows_byte_identical(db_url):
    db = open_db(db_url)
    own(db, "m1")
    ex.create(db, SCOPE, "pending", make_request(), quota=QUOTA, clock=Clock(T0))
    ex.create(db, SCOPE, "closed", make_request(), quota=QUOTA, clock=Clock(T0 + 1))
    ex.close(db, SCOPE, "closed", make_request(), quota=QUOTA, clock=Clock(T0 + 2))
    ex.close(db, SCOPE, "tomb", make_request(), quota=QUOTA, clock=Clock(T0 + 3))
    reads = {name: ex.get(db, SCOPE, name) for name in ("pending", "closed", "tomb")}
    with db.transaction():  # back to a database at migration 5
        db.run("drop table execution_tickets")
        db.run("drop table execution_executors")
        db.run("delete from schema_version where version=6")
        db.run("update meta set value='6' where key='schema_version'")
    old = ("executions", "execution_transitions", "execution_pins", "execution_quota", "execution_access", "jobs")
    before = {t: snapshot_of(db, t) for t in old}
    columns = {t: column_names(db, t) for t in old}
    assert migrations.migrate(db) == [6] and migrations.latest() == 6
    assert migrations.MIGRATIONS[5].name.startswith("#131")
    assert {t: snapshot_of(db, t) for t in old} == before, "no backfill: every existing row keeps its bytes"
    assert {t: column_names(db, t) for t in old} == columns, "no existing table changes"
    assert {"execution_tickets", "execution_executors"} <= migrations.tables(db)
    assert {name: ex.get(db, SCOPE, name) for name in reads} == reads, "and reads the same"
    with pytest.raises(migrations.MigrationError):  # a server that knows only up to 5 refuses the database
        migrations.migrate(db, migrations.MIGRATIONS[:5])


def snapshot_of(db, table):
    return sorted(json.dumps(r, sort_keys=True, default=str) for r in db.all(f"select * from {table}"))


def column_names(db, table):
    return sorted(r["name"] for r in db.all(f"pragma table_info({table})")) if db.dialect == "sqlite" else sorted(
        r["column_name"] for r in db.all("select column_name from information_schema.columns where "
                                         "table_schema=current_schema() and table_name=?", table))


# ---- ordinary paths never see a dispatched name ----------------------------------------------------------------------


def test_ordinary_scheduler_paths_never_take_a_dispatched_held_job(ready):
    a, _ = ready
    profile = {"cpus": 64, "memory_gb": 512, "gpus": [{"index": i, "memory_gb": 80} for i in range(8)]}
    a.run("update machines set profile=?, last_seen=?, free_at=? where id='a1'", json.dumps(profile), now(), now())
    machine = load_machine(row(a, "machines", "id='a1'"))
    free = {"gpus": list(range(8)), "cpus": 64, "memory_gb": 512}
    granted = grant(a)
    a.run("update jobs set created_at=? where id=?", now() - 3600, granted.ticket.job)
    job = held_job(a)
    a.run("insert into jobs (id, pool, owner, priority, spec, status, created_at) values ('jq', 'p1', 'm1', 0, ?, 'queued', ?)",
          ex.canonical(make_spec()), now() - 3600)
    assert [j["id"] for j in scheduler.fair_order(a, "p1")] == ["jq"]
    assert scheduler.claim(a, machine, free)["id"] == "jq"
    assert scheduler.claim(a, machine, free) is None, "the dispatched machine is not handed the held job"
    scheduler.expire_leases(a)
    assert not scheduler.requeue_preempted(a, job["id"], "a1", "owner needs it")
    held = {"id": job["id"], "spec": make_spec()}
    assert scheduler.requeue_siblings(a, held, "x") == 0 and scheduler.fail_siblings(a, held, "x") == 0
    assert held_job(a) == job, "byte-identical"
    assert ex.get(a, SCOPE, "run-1").state == "dispatched"


LOOSE = "sha256:" + "d" * 64


def test_garbage_collection_keeps_the_pins_of_dispatched_names(ready, tmp_path):
    a, _ = ready
    a.run("update pools set settings=? where id='p1'", json.dumps({"retention_days": 1}))
    own(a, "m1", artifacts=(LOOSE,))
    a.run("update artifact_owners set created_at=?", now() - 10 * 86400)
    grant(a)
    owner("close", a, clock=Clock(T0 + 2))
    pins = a.all("select * from execution_pins order by artifact")
    collect_garbage(a, ChunkStore(tmp_path / "chunks"))
    ids = {r["id"] for r in a.all("select id from artifacts")}
    assert ids == {DATA, CODE}, "the control went; the dispatched name's pins kept theirs"
    assert a.all("select * from execution_pins order by artifact") == pins
    assert ex.get(a, SCOPE, "run-1").state == "dispatched"


def test_the_production_gate_stays_closed():
    with pytest.raises(GateUnavailable):
        ex.production_gate()
    assert not hasattr(ex, "qualified") and not hasattr(ex, "receipt")
    assert ex.CLOCK == "unmeasured" and ex.EVIDENCE == "ledger_only_unqualified"


def test_tickets_have_no_route_or_consumer_yet():
    import pathlib

    root = pathlib.Path(__file__).resolve().parents[1]
    calls = re.compile(r"\b(ex|executions)\.(dispatch|register_executor)\(")
    users = sorted(p.relative_to(root).as_posix() for folder in ("pool", "gymhub") for p in (root / folder).rglob("*.py")
                   if calls.search(p.read_text()))
    assert users == [], "only tests grant tickets or register executors"


@pytest.mark.parametrize("value", [0, -1, ex.MIN_US - 1, ex.MAX_US + 1, True, 1.5])
def test_stop_request_clock_values_are_bounded_before_any_transition(ready, value):
    a, _ = ready
    grant(a)
    before = snapshot(a)
    with pytest.raises(CorruptLedger):
        ex.close(a, SCOPE, "run-1", make_request(), quota=QUOTA, clock=Clock(value))
    assert snapshot(a) == before
    assert not ex.get(a, SCOPE, "run-1").stop_requested


@pytest.mark.parametrize("value", [0, -1, ex.MIN_US - 1, ex.MAX_US + 1])
def test_stored_stop_request_outside_time_bounds_refuses_every_reader(ready, value):
    a, b = ready
    grant(a)
    owner("close", a, clock=Clock(T0 + 2))
    a.run("update execution_transitions set at_us=? where transition='stop_requested'", value)
    before = snapshot(a)
    calls = (lambda: ex.get(b, SCOPE, "run-1"), lambda: grant(b, clock=never),
             lambda: ex.close(b, SCOPE, "run-1", make_request(), quota=QUOTA, clock=never),
             lambda: ex.inventory(b, SCOPE, "run-1", make_request(), quota=QUOTA, clock=never))
    for call in calls:
        with pytest.raises(CorruptLedger):
            call()
    assert snapshot(a) == before
