"""Pool-admin contract-path close (pool/execution_access.py `close(..., authority="pool_admin")`).

SQLite here; Postgres in CI's pool-postgres job (POOL_TEST_POSTGRES). Built on the access suite's world:
pool p1 with m1 and m2 members, padm its pool admin, v1 a viewer; adm and adm2 server admins; out in no
pool. Here p2 gets its own admin p2adm, and adm2 is also p1's pool admin (both kinds of admin at once).
Concurrency tests use two independent DB instances, hold one side open with a barrier and see the other
wait on a database lock (Postgres: pg_stat_activity; SQLite: blocked in begin immediate) before
releasing; every barrier is released and every thread joined in `finally`. Timeouts stay on.
"""

import threading

import pytest
from fastapi.testclient import TestClient

from pool import credentials, execution_access as acc, executions as ex
from pool.execution_access import LedgerConfig, NotPermitted, Unauthenticated
from pool.executions import (AmbientTransaction, Conflict, CorruptLedger, GateUnavailable, InvalidRequest, LockTimeout,
                             QuotaExceeded, Scope)
from pool.server import create_app

from tests.test_pool import db_url  # noqa: F401  (fixture)
from tests.test_pool_execution_access import (CONFIG, LATE, TOKENS, FailingCommit, access_rows, nothing_written, owner,
                                              recover, state, submit, transitions, world)  # noqa: F401  (world: fixture)
from tests.test_pool_executions import (QUOTA, SCOPE, T0, Background, Clock, counts, make_request, make_spec, never, used,
                                        wait_until_blocked)

P2ADM = "pm_p2adm-secret"
TOKEN = {**TOKENS, "p2adm": P2ADM}


@pytest.fixture()
def pools(world):
    a, b = world
    a.run("insert into members (id, name, is_admin, token_hash, created_at) values ('p2adm', 'p2adm', 0, ?, 0)",
          credentials.token_hash(P2ADM))
    a.run("insert into pool_members (pool, member, role, created_at) values ('p2', 'p2adm', 'admin', 0)")
    a.run("insert into pool_members (pool, member, role, created_at) values ('p1', 'adm2', 'admin', 0)")
    return a, b


def pclose(db, name="run-1", target="m1", who="padm", clock=None, pool="p1", request=None, config=CONFIG):
    return acc.close(db, TOKEN.get(who, who), pool, name, request or make_request(), config=config, target=target,
                     authority="pool_admin", clock=clock or Clock(LATE))


def buckets(db) -> list[tuple]:
    return [(r["actor"], r["submitter"], r["name_key"], r["action"], r["outcome"], r["count"]) for r in access_rows(db)]


# ---- allowed ---------------------------------------------------------------------------------------------


def test_a_pool_admin_closes_a_members_pending_name(pools):
    a, b = pools
    view = submit(a)
    closed = pclose(b, clock=Clock(T0 + 5))
    assert closed.state == "closed" and closed.submitter == "m1" and closed.request_digest == view.request_digest
    assert transitions(a) == {"accepted": ("owner", "m1", T0), "closed": ("pool_admin", "padm", T0 + 5)}
    again = pclose(b, clock=Clock(T0 + 9))  # the clock is read only for the counter
    assert again.closed_at_us == T0 + 5 and not again.new, "an already closed name is returned unchanged"
    assert buckets(a) == [("padm", "m1", "run-1", "pool_admin_close", "ok", 2)]
    assert used(a) == 1 and used(a, Scope("p1", "padm")) == 0


def test_a_pool_admin_tombstones_an_absent_name_against_the_targets_quota(pools):
    a, b = pools
    tomb = pclose(b, name="fence", target="m2", clock=Clock(T0 + 3))
    assert tomb.origin == "absent" and tomb.submitter == "m2" and tomb.state == "closed"
    assert used(a, Scope("p1", "m2")) == 1 and used(a, Scope("p1", "padm")) == 0, "the target's capacity, never the admin's"
    assert transitions(a, "fence", "m2") == {"closed": ("pool_admin", "padm", T0 + 3)}
    assert buckets(a) == [("padm", "m2", "fence", "pool_admin_close", "ok", 1)]
    with pytest.raises(acc.ClosedName):  # the tombstone fences the member's own later create
        submit(a, who="m2", name="fence", clock=never)


def test_a_pool_admin_may_close_their_own_name_under_the_chosen_authority(pools):
    a, b = pools
    submit(a, who="padm")
    assert pclose(b, target="padm", clock=Clock(T0 + 1)).state == "closed"
    assert transitions(a, submitter="padm")["closed"] == ("pool_admin", "padm", T0 + 1)
    assert buckets(a) == [("padm", "padm", "run-1", "pool_admin_close", "ok", 1)]


def test_a_member_who_is_both_kinds_of_admin_is_audited_by_the_authority_chosen(pools):
    a, b = pools
    submit(a)
    submit(a, name="run-2")
    recover("close", b, who="adm2", clock=Clock(T0 + 1))  # default explicit-target authority: server admin
    acc.close(b, TOKEN["adm2"], "p1", "run-2", make_request(), config=CONFIG, target="m1", authority="server_admin",
              clock=Clock(T0 + 2))
    pclose(b, name="run-3", who="adm2", clock=Clock(T0 + 3))
    assert transitions(a)["closed"] == ("recovery", "adm2", T0 + 1)
    assert transitions(a, "run-2")["closed"] == ("recovery", "adm2", T0 + 2)
    assert transitions(a, "run-3") == {"closed": ("pool_admin", "adm2", T0 + 3)}
    assert buckets(a) == [("adm2", "m1", "run-1", "close", "ok", 1), ("adm2", "m1", "run-2", "close", "ok", 1),
                          ("adm2", "m1", "run-3", "pool_admin_close", "ok", 1)]


def test_a_deleted_or_removed_target_with_retained_names_stays_closable(pools):
    a, b = pools
    submit(a)
    a.run("delete from pool_members where pool='p1' and member='m1'")
    assert pclose(b, clock=Clock(T0 + 1)).state == "closed"
    a.run("delete from members where id='m1'")
    tomb = pclose(b, name="fence", clock=Clock(T0 + 2))
    assert tomb.origin == "absent" and used(a) == 2


# ---- denied ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("who, pool, target", [
    ("m2", "p1", "m1"), ("v1", "p1", "m1"), ("out", "p1", "m1"),
    ("adm", "p1", "m1"),  # a server admin with no pool role: no fallback to is_admin
    ("p2adm", "p1", "m1"),  # another pool's admin
    ("padm", "p2", "m1"),  # p1's admin in p2
    ("padm", "p1", "ghost"), ("padm", "p1", "v1"), ("padm", "p1", "out"), ("padm", "p1", "adm"),  # unfenced targets
    ("padm", "p9", "m1"),  # no such pool
])
def test_pool_admin_close_refuses_outside_its_authority_before_any_audit(pools, who, pool, target):
    a, b = pools
    submit(a)
    for name in ("run-1", "fresh"):
        with pytest.raises(NotPermitted) as refused:
            pclose(b, who=who, pool=pool, target=target, name=name, clock=never)
        assert str(refused.value) == "not permitted"
    assert access_rows(a) == [] and state(a) == "pending" and counts(a)["executions"] == 1 and used(a) == 1
    assert used(a, Scope(pool, target)) == (1 if (pool, target) == ("p1", "m1") else 0)


@pytest.mark.parametrize("token", ["pm_unknown", "pa_machine-token", None, 7])
def test_pool_admin_close_with_an_unknown_token_is_unauthenticated(pools, token):
    a, b = pools
    with pytest.raises(Unauthenticated):
        pclose(b, who=token, clock=never)
    nothing_written(a)


@pytest.mark.parametrize("authority", ["POOL_ADMIN", "pool-admin", "owner", "", ["pool_admin"], {"pool_admin": 1},
                                       ("pool_admin",), 1, b"pool_admin"])
def test_invalid_authorities_refuse_before_the_database(pools, authority):
    a, b = pools
    for target in ("m1", None):
        with pytest.raises(InvalidRequest):
            acc.close(b, TOKEN["padm"], "p1", "run-1", make_request(), config=CONFIG, target=target, authority=authority,
                      clock=never)
    nothing_written(a)


@pytest.mark.parametrize("authority", ["pool_admin", "server_admin"])
def test_an_authority_without_a_target_refuses_before_the_database(pools, authority):
    a, b = pools
    with pytest.raises(InvalidRequest):
        acc.close(b, TOKEN["padm"], "p1", "run-1", make_request(), config=CONFIG, authority=authority, clock=never)
    nothing_written(a)


def test_read_and_inventory_grant_pool_admins_nothing(pools):
    a, b = pools
    submit(a)
    for op in ("read", "close", "inventory"):  # explicit target, default authority: server admins only
        with pytest.raises(NotPermitted):
            recover(op, b, who="padm", clock=never)
    with pytest.raises(TypeError):  # no authority keyword was added to read or inventory
        acc.read(b, TOKEN["padm"], "p1", "run-1", config=CONFIG, target="m1", authority="pool_admin")
    with pytest.raises(TypeError):
        acc.inventory(b, TOKEN["padm"], "p1", "run-1", make_request(), config=CONFIG, target="m1", authority="pool_admin")
    assert access_rows(a) == [] and state(a) == "pending"
    assert owner("close", b, who="padm", name="x").origin == "absent", "a pool admin's own owner path is unchanged"


# ---- counted refusals and rollbacks -------------------------------------------------------------------------


def test_defined_ledger_refusals_commit_their_counter(pools):
    a, b = pools
    submit(a)
    with pytest.raises(Conflict):
        pclose(b, request=make_request(spec=make_spec(env={"SEED": "2"})), clock=Clock(T0 + 1))
    with pytest.raises(QuotaExceeded):
        pclose(b, name="tomb", config=LedgerConfig("deploy-1", "pool:p1", 1), clock=Clock(T0 + 2))
    assert state(a) == "pending" and state(a, "tomb") is None and used(a) == 1
    assert buckets(a) == [("padm", "m1", "", "pool_admin_close", "refused", 1),
                          ("padm", "m1", "run-1", "pool_admin_close", "refused", 1)]


@pytest.mark.parametrize("damage", ["corrupt counter", "commit failure"])
def test_a_counter_or_commit_failure_rolls_back_the_closure(pools, damage):
    a, b = pools
    submit(a)
    a.run("insert into execution_access (actor, pool, submitter, name_key, action, outcome, min_observed_at_us, "
          "max_observed_at_us, count, saturated) values ('padm', 'p1', 'm1', 'run-1', 'pool_admin_close', 'ok', 5, 5, "
          f"{0 if damage == 'corrupt counter' else 3}, 0)")
    before = access_rows(a)
    with pytest.raises(CorruptLedger if damage == "corrupt counter" else RuntimeError):
        pclose(FailingCommit(b) if damage == "commit failure" else b, clock=Clock(T0 + 1))
    assert state(a) == "pending" and "closed" not in transitions(a) and access_rows(a) == before


# ---- authority revocation, timeouts and ambient transactions on two instances -------------------------------

REVOCATIONS = {
    "actor demoted": ("update pool_members set role='member' where pool='p1' and member='padm'", NotPermitted),
    "actor role deleted": ("delete from pool_members where pool='p1' and member='padm'", NotPermitted),
    "actor token cleared": ("update members set token_hash=null where id='padm'", Unauthenticated),
    "actor deleted": ("delete from members where id='padm'", Unauthenticated),
    "pool deleted": ("delete from pools where id='p1'", NotPermitted),
    # both role rows, changed in member-id order ('m1' < 'padm'): the order of the sorted lock statement
    "both roles, member-id order": ("update pool_members set role='viewer' where pool='p1' and member='m1';"
                                    "update pool_members set role='viewer' where pool='p1' and member='padm'", NotPermitted),
    # the target loses its role but keeps its retained name: the close is still allowed
    "target role deleted": ("delete from pool_members where pool='p1' and member='m1'", None),
}


def revoke_in_order(db, sql):
    with db.transaction():
        for statement in sql.split(";"):
            db.run(statement)


class Revoking:
    """A direct revocation of one or more statements, in its own transaction, paused before its commit."""

    def __init__(self, db, sql):
        self.entered, self.release = threading.Event(), threading.Event()

        def run():
            with db.transaction():
                for statement in sql.split(";"):
                    db.run(statement)
                self.entered.set()
                assert self.release.wait(30), "test barrier never released"

        self.task = Background(run)


@pytest.mark.parametrize("revocation", list(REVOCATIONS))
def test_a_close_holding_its_authority_first_finishes_before_the_revocation(pools, revocation):
    a, b = pools
    sql, refusal = REVOCATIONS[revocation]
    submit(a)
    first = Clock(T0 + 1, hold=True)
    call = revoke = None
    try:
        call = Background(lambda: pclose(b, clock=first))
        assert first.entered.wait(20), f"the close never reached its clock: {call.error}"
        revoke = Background(lambda: revoke_in_order(a, sql))
        wait_until_blocked(b, revoke)
    finally:
        first.release.set()
        for task in (call, revoke):
            if task:
                task.join()
    assert call.error is None and revoke.error is None
    assert call.result.state == "closed" and transitions(a)["closed"] == ("pool_admin", "padm", T0 + 1)
    if refusal:
        with pytest.raises(refusal):
            pclose(b, name="later", clock=never)


@pytest.mark.parametrize("revocation", list(REVOCATIONS))
def test_a_close_waiting_on_an_uncommitted_revocation_sees_it(pools, revocation):
    a, b = pools
    sql, refusal = REVOCATIONS[revocation]
    submit(a)
    revoke = Revoking(a, sql)
    call = None
    try:
        assert revoke.entered.wait(20), f"the revocation never ran: {revoke.task.error}"
        call = Background(lambda: pclose(b, clock=Clock(T0 + 1)))
        wait_until_blocked(a, call)
    finally:
        revoke.release.set()
        for task in (revoke.task, call):
            if task:
                task.join()
    assert revoke.task.error is None
    if refusal:
        assert isinstance(call.error, refusal), call.error or call.result
        assert state(a) == "pending" and access_rows(a) == []
    else:
        assert call.error is None and call.result.state == "closed", "fenced by the target's retained name"


def test_the_servers_role_change_route_waits_for_a_close_holding_the_role(pools, db_url, tmp_path):
    """The real single-row role change (PUT /v1/pools/{pool}/members/{member}, by a server admin) on its
    own server instance, against a close that already locked the actor's role row."""
    a, b = pools
    submit(a)
    client = TestClient(create_app(tmp_path / "server", db_url=db_url, gc_seconds=None))
    first = Clock(T0 + 1, hold=True)
    call = route = None
    try:
        call = Background(lambda: pclose(b, clock=first))
        assert first.entered.wait(20), f"the close never reached its clock: {call.error}"
        route = Background(lambda: client.put("/v1/pools/p1/members/padm", json={"role": "member"},
                                              headers={"Authorization": f"Bearer {TOKEN['adm']}"}))
        wait_until_blocked(b, route)
    finally:
        first.release.set()
        for task in (call, route):
            if task:
                task.join()
    assert route.error is None and route.result.status_code == 200, route.error or route.result.text
    assert call.error is None and call.result.state == "closed"
    assert a.one("select role from pool_members where pool='p1' and member='padm'")["role"] == "member"
    with pytest.raises(NotPermitted):
        pclose(b, name="later", clock=never)


def test_a_lock_wait_past_the_timeout_refuses_and_writes_nothing(pools):
    a, b = pools
    submit(a)
    hold = Revoking(a, "update pool_members set quota='{}' where pool='p1' and member='padm'")
    quick = LedgerConfig("deploy-1", "pool:p1", QUOTA, lock_timeout_ms=200)
    try:
        assert hold.entered.wait(20)
        with pytest.raises(LockTimeout):
            pclose(b, config=quick, clock=never)
    finally:
        hold.release.set()
        hold.task.join()
    assert state(a) == "pending" and access_rows(a) == []


def test_a_close_inside_another_transaction_refuses(pools):
    a, _ = pools
    submit(a)
    with a.transaction():
        with pytest.raises(AmbientTransaction):
            pclose(a, clock=never)
    assert state(a) == "pending" and access_rows(a) == []


# ---- history ---------------------------------------------------------------------------------------------------


def test_a_former_pool_admins_history_is_kept_and_still_valid(pools):
    a, b = pools
    submit(a)
    pclose(b, clock=Clock(T0 + 1))
    a.run("update pool_members set role='member' where pool='p1' and member='padm'")
    with pytest.raises(NotPermitted):
        pclose(b, name="later", clock=never)
    a.run("delete from pool_members where member='padm'")
    a.run("delete from members where id='padm'")
    assert ex.get(b, SCOPE, "run-1").state == "closed", "validation never consults today's roles"
    assert transitions(a)["closed"] == ("pool_admin", "padm", T0 + 1)
    assert buckets(a) == [("padm", "m1", "run-1", "pool_admin_close", "ok", 1)]


@pytest.mark.parametrize("damage", [
    "update execution_transitions set actor_kind='pool_admin', actor='padm' where transition='accepted'",
    "update execution_transitions set actor=null where transition='closed'",
    "update execution_transitions set actor='bad id!' where transition='closed'",
])
def test_inconsistent_pool_admin_transitions_refuse(pools, damage):
    a, b = pools
    submit(a)
    pclose(b, clock=Clock(T0 + 1))
    a.run(damage)
    with pytest.raises(CorruptLedger):
        ex.get(b, SCOPE, "run-1")


def test_pool_admin_transitions_are_written_only_as_closures(pools):
    a, _ = pools
    for actor, transition in ((("pool_admin", "padm"), "accepted"), (("pool_admin", None), "closed"),
                              (("pool_admin", "bad id!"), "closed")):
        with pytest.raises(InvalidRequest):
            with a.transaction():
                ex._transition(a, SCOPE, "run-1", transition, actor, T0)
    assert a.one("select count(*) as n from execution_transitions")["n"] == 0


def test_the_production_gate_stays_closed():
    with pytest.raises(GateUnavailable):
        ex.production_gate()
