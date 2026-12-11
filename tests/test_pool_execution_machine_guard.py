"""Machine removal must serialize with a single execution ticket, on SQLite and Postgres.

Only invented ledger records are used. No executor, Docker, provider or physical stop is involved.
On Postgres, self-removal may wait in authentication's existing liveness update; owner-route races
exercise the deletion transaction's own row lock. The timeout test starts its race after authentication.
"""
from contextlib import contextmanager
import json
import threading

import pytest
from fastapi.testclient import TestClient

from pool import credentials, executions as ex
from pool.server import create_app
from tests.test_pool import db_url  # noqa: F401
from tests.test_pool_execution_access import TOKENS, owner, submit, world  # noqa: F401
from tests.test_pool_executions import Background, Clock, SCOPE, T0, make_request, make_spec, wait_until_blocked

MACHINE_TOKEN = "pa_invented-ticket-machine"


def headers(token):
    return {"Authorization": "Bearer " + token}


@pytest.fixture
def service(world, tmp_path, db_url):
    a, b = world
    for machine, token in (("a1", MACHINE_TOKEN), ("a2", "pa_invented-other-machine")):
        a.run("insert into machines (id,pool,name,owner,token_hash,labels,profile,created_at,last_seen) "
              "values (?,'p1',?,'m1',?,'{}','{}',0,0)", machine, machine, credentials.token_hash(token))
        a.run("insert into chunk_locations (chunk,machine,seen_at) values (?,?,0)", machine + "-chunk", machine)
    app = create_app(tmp_path / "server", db_url=db_url, gc_seconds=None)
    return a, b, app, TestClient(app)


def registered(a):
    submit(a)
    ex.register_executor(a, pool="p1", machine="a1", deployment="deploy-1", destination="pool:p1",
                         clock=Clock(T0 - 1))


def dispatched(a):
    registered(a)
    return ex.dispatch(a, SCOPE, "run-1", make_request(), machine="a1", clock=Clock(T0 + 1))


def remove(client, route):
    if route == "self":
        return client.delete("/v1/agent/me", headers=headers(MACHINE_TOKEN))
    return client.delete("/v1/machines/a1", headers=headers(TOKENS["m1"]))


@pytest.mark.parametrize("route", ["owner", "self"])
@pytest.mark.parametrize("cancelled", [False, True])
def test_ticket_blocks_both_removal_routes_even_after_cancellation(service, route, cancelled):
    a, _, _, client = service
    dispatched(a)
    if cancelled:
        owner("close", a, clock=Clock(T0 + 2))
    machine = a.one("select * from machines where id='a1'")
    job = a.one("select * from jobs where status=?", ex.HELD)
    reply = remove(client, route)
    assert reply.status_code == 409
    assert "stop is unconfirmed" in reply.json()["detail"]
    current = a.one("select * from machines where id='a1'")
    # The existing machine authentication dependency updates these liveness fields even on refusal.
    assert {k: v for k, v in current.items() if k not in ("last_seen", "public_ip")} == {
        k: v for k, v in machine.items() if k not in ("last_seen", "public_ip")}
    assert a.one("select * from jobs where id=?", job["id"]) == job
    assert a.one("select 1 as x from chunk_locations where machine='a1'")
    assert ex.get(a, SCOPE, "run-1").state == "dispatched"
    # Retention concerns exactly the ticketed machine, not every machine in its pool.
    assert client.delete("/v1/machines/a2", headers=headers(TOKENS["m1"])).status_code == 200
    assert a.one("select 1 as x from machines where id='a2'") is None


@pytest.mark.parametrize("route", ["owner", "self"])
def test_machine_without_ticket_keeps_ordinary_removal_and_lease_recovery(service, route):
    a, _, _, client = service
    registered(a)  # registration alone is not an outstanding ticket
    a.run("insert into jobs (id,pool,owner,spec,status,machine,lease_expires,tries,created_at) "
          "values ('ordinary','p1','m1',?,'running','a1',9999999999,0,0)", json.dumps(make_spec()))
    reply = remove(client, route)
    assert reply.status_code == 200
    assert a.one("select 1 as x from machines where id='a1'") is None
    assert a.one("select 1 as x from chunk_locations where machine='a1'") is None
    assert a.one("select status,machine from jobs where id='ordinary'") == {"status": "queued", "machine": None}
    assert ex.get(a, SCOPE, "run-1").state == "pending"
    assert client.get("/v1/agent/me", headers=headers(MACHINE_TOKEN)).status_code == 401


def test_ticket_does_not_give_an_unrelated_member_machine_removal_authority(service):
    a, _, _, client = service
    dispatched(a)
    assert client.delete("/v1/machines/a1", headers=headers(TOKENS["m2"])).status_code == 404
    assert client.delete("/v1/agent/me", headers=headers(TOKENS["m1"])).status_code == 401
    assert a.one("select 1 as x from machines where id='a1'")


def test_deletion_rolls_back_all_machine_mutations_on_failure(service, monkeypatch):
    a, _, app, client = service
    from pool import scheduler
    registered(a)
    a.run("insert into jobs (id,pool,owner,spec,status,machine,lease_expires,tries,created_at) "
          "values ('ordinary','p1','m1',?,'running','a1',9999999999,0,0)", json.dumps(make_spec()))
    before = {table: a.all("select * from " + table) for table in
              ("machines", "execution_executors", "chunk_locations", "jobs")}
    run = app.state.db.run

    def broken(sql, *args):
        if sql.startswith("update jobs set lease_expires=0"):
            raise RuntimeError("invented final mutation failure")
        return run(sql, *args)

    def unexpected(_db):
        raise AssertionError("rolled-back deletion cannot run lease recovery")

    monkeypatch.setattr(app.state.db, "run", broken)
    monkeypatch.setattr(scheduler, "expire_leases", unexpected)
    with pytest.raises(RuntimeError, match="invented final mutation failure"):
        remove(client, "owner")
    for table, rows in before.items():
        order = lambda row: json.dumps(row, sort_keys=True)
        assert sorted(a.all("select * from " + table), key=order) == sorted(rows, key=order)


@pytest.mark.parametrize("route", ["owner", "self"])
def test_dispatch_wins_machine_lock_then_removal_refuses(service, route):
    a, b, _, client = service
    registered(a)
    clock = Clock(T0 + 1, hold=True)
    grant = removal = None
    try:
        grant = Background(lambda: ex.dispatch(b, SCOPE, "run-1", make_request(), machine="a1", clock=clock))
        assert clock.entered.wait(20), grant.error
        removal = Background(lambda: remove(client, route))
        wait_until_blocked(a, removal)
    finally:
        clock.release.set()
        for task in (grant, removal):
            if task:
                task.join()
    assert grant.error is None and removal.error is None
    assert removal.result.status_code == 409
    assert ex.get(a, SCOPE, "run-1").state == "dispatched"
    assert a.one("select 1 as x from machines where id='a1'")
    assert a.one("select 1 as x from execution_executors where machine='a1'")
    assert a.one("select 1 as x from chunk_locations where machine='a1'")
    assert a.one("select machine from execution_tickets")["machine"] == "a1"


@pytest.mark.parametrize("route", ["owner", "self"])
def test_removal_wins_machine_lock_then_dispatch_refuses(service, monkeypatch, route):
    a, b, _, client = service
    registered(a)
    entered, release = threading.Event(), threading.Event()
    original = ex.refuse_ticketed_machine

    def held(db, machine):
        entered.set()
        assert release.wait(30), "machine removal barrier was not released"
        return original(db, machine)

    monkeypatch.setattr(ex, "refuse_ticketed_machine", held)
    grant = removal = None
    try:
        removal = Background(lambda: remove(client, route))
        assert entered.wait(20), removal.error
        grant = Background(lambda: ex.dispatch(b, SCOPE, "run-1", make_request(), machine="a1", clock=Clock(T0 + 1)))
        wait_until_blocked(a, grant)
    finally:
        release.set()
        for task in (removal, grant):
            if task:
                task.join()
    assert removal.error is None and removal.result.status_code == 200
    assert isinstance(grant.error, ex.NotDispatchable)
    assert ex.get(a, SCOPE, "run-1").state == "pending"
    assert a.one("select 1 as x from execution_tickets") is None
    assert a.one("select 1 as x from machines where id='a1'") is None
    assert a.one("select 1 as x from execution_executors where machine='a1'") is None


def test_removed_ticketless_identity_cannot_inherit_executor_registration(service):
    a, b, _, client = service
    registered(a)
    assert remove(client, "owner").status_code == 200
    assert a.one("select 1 as x from execution_executors where machine='a1'") is None
    # Simulate a later machine ID collision. It needs a fresh explicit registration.
    a.run("insert into machines (id,pool,name,owner,token_hash,created_at,last_seen) "
          "values ('a1','p1','replacement','m2',?,1,1)", credentials.token_hash("pa_replacement"))
    with pytest.raises(ex.NotDispatchable):
        ex.dispatch(b, SCOPE, "run-1", make_request(), machine="a1", clock=Clock(T0 + 1))
    assert ex.get(a, SCOPE, "run-1").state == "pending"


def test_ordinary_recovery_failure_does_not_undo_committed_deletion(service, monkeypatch):
    a, _, _, client = service
    from pool import scheduler

    def fail(_db):
        raise RuntimeError("invented lease recovery failure")

    monkeypatch.setattr(scheduler, "expire_leases", fail)
    with pytest.raises(RuntimeError, match="invented lease recovery failure"):
        remove(client, "owner")
    assert a.one("select 1 as x from machines where id='a1'") is None
    assert a.one("select 1 as x from chunk_locations where machine='a1'") is None


def test_ticket_refusal_never_runs_ordinary_lease_recovery(service, monkeypatch):
    a, _, _, client = service
    from pool import scheduler
    dispatched(a)

    def unexpected(_db):
        raise AssertionError("refused removal must not run lease recovery")

    monkeypatch.setattr(scheduler, "expire_leases", unexpected)
    assert remove(client, "owner").status_code == 409


@pytest.mark.parametrize("route", ["owner", "self"])
def test_removal_lock_timeout_returns_retryable_failure_without_deletion(service, monkeypatch, route):
    a, b, app, client = service
    entered, release = threading.Event(), threading.Event()
    authorized, proceed = threading.Event(), threading.Event()
    monkeypatch.setattr(ex, "DEFAULT_LOCK_TIMEOUT_MS", 100)
    original = ex._top_level

    @contextmanager
    def after_auth(db, timeout):
        if db is app.state.db:
            authorized.set()
            assert proceed.wait(30), "authorized removal was not released"
        with original(db, timeout):
            yield

    monkeypatch.setattr(ex, "_top_level", after_auth)

    def hold():
        with b.transaction():
            lock = " for update" if b.dialect == "postgres" else ""
            b.one("select id from machines where id='a1'" + lock)
            entered.set()
            assert release.wait(30), "lock timeout fixture was not released"

    task = removal = None
    try:
        # Machine authentication has its own preexisting liveness update. Exercise the bounded
        # deletion transaction after authentication, rather than blocking that earlier update.
        removal = Background(lambda: remove(client, route))
        assert authorized.wait(20), removal.error
        task = Background(hold)
        assert entered.wait(20), task.error
        proceed.set()
        removal.join()
        assert removal.error is None and removal.result.status_code == 503
    finally:
        proceed.set()
        release.set()
        for pending in (task, removal):
            if pending:
                pending.join()
    assert task.error is None
    assert a.one("select 1 as x from machines where id='a1'")
    assert a.one("select 1 as x from chunk_locations where machine='a1'")


@pytest.mark.parametrize("stop_requested", [False, True])
def test_ticketed_held_job_is_invisible_to_ordinary_http_execution_paths(service, stop_requested):
    a, _, _, client = service
    dispatched(a)
    if stop_requested:
        owner("close", a, clock=Clock(T0 + 2))
    record = ex.get(a, SCOPE, "run-1")
    job = a.one("select * from jobs where id=?", record.job)
    ticket = a.one("select * from execution_tickets")
    machine_headers = headers(MACHINE_TOKEN)
    profile = {"cpus": 8, "memory_gb": 32, "gpus": []}
    free = {"cpus": 8, "memory_gb": 32, "gpus": []}
    heartbeat = client.post("/v1/agent/heartbeat", headers=machine_headers,
                            json={"running": [record.job], "profile": profile, "free": free})
    assert heartbeat.status_code == 200 and record.job in heartbeat.json()["cancel"]
    # A valid ordinary control is leased, proving the machine and endpoint are usable.
    a.run("insert into jobs (id,pool,owner,spec,status,created_at) "
          "values ('ordinary-control','p1','m1',?,'queued',0)", json.dumps(make_spec()))
    lease = client.post("/v1/agent/lease", headers=machine_headers, json={"free": free, "wait": 0})
    assert lease.status_code == 200 and [j["id"] for j in lease.json()["jobs"]] == ["ordinary-control"]
    assert client.post("/v1/agent/lease", headers=machine_headers, json={"free": free, "wait": 0}).json() == {"jobs": []}
    assert client.post("/v1/agent/progress", headers=machine_headers,
                       json={"job": record.job, "text": "invented progress"}).json() == {"stop": True}
    for completion in ({"exit_code": 0}, {"preempted": "invented preemption"}):
        assert client.post(f"/v1/agent/jobs/{record.job}/complete", headers=machine_headers,
                           json=completion).json() == {"ok": False}
    cancelled = client.post(f"/v1/jobs/{record.job}/cancel", headers=headers(TOKENS["m1"]))
    assert cancelled.status_code == 200 and cancelled.json()["job"]["status"] == ex.HELD
    assert a.one("select * from jobs where id=?", record.job) == job
    assert a.one("select * from execution_tickets") == ticket
    assert ex.get(a, SCOPE, "run-1") == record
    assert a.one("select count(*) as n from logs where job=?", record.job)["n"] == 0


@pytest.mark.parametrize("route", ["owner", "self"])
@pytest.mark.parametrize("changed", ["owner", "token_hash", "created_at", "all"])
def test_stale_authorized_identity_cannot_delete_a_replacement_machine(service, monkeypatch, route, changed):
    a, b, app, client = service
    registered(a)
    previous_machine = a.one("select * from machines where id='a1'")
    identity = {key: previous_machine[key] for key in ("owner", "token_hash", "created_at")}
    changes = {"owner": "m2", "token_hash": credentials.token_hash("pa_replacement"), "created_at": 1}
    identity.update(changes if changed == "all" else {changed: changes[changed]})
    entered, release = threading.Event(), threading.Event()
    original = ex._top_level

    @contextmanager
    def delayed(db, timeout):
        if db is app.state.db:
            entered.set()  # route authorization has finished; the machine lock has not been taken
            assert release.wait(30), "authorization gap barrier was not released"
        with original(db, timeout):
            yield

    monkeypatch.setattr(ex, "_top_level", delayed)
    removal = None
    try:
        removal = Background(lambda: remove(client, route))
        assert entered.wait(20), removal.error
        with b.transaction():
            b.run("delete from execution_executors where machine='a1'")
            b.run("delete from machines where id='a1'")
            b.run("insert into machines (id,pool,name,owner,token_hash,created_at,last_seen) "
                  "values ('a1','p1','replacement',?,?,?,1)",
                  identity["owner"], identity["token_hash"], identity["created_at"])
        ex.register_executor(b, pool="p1", machine="a1", deployment="deploy-1", destination="pool:p1",
                             clock=Clock(T0 - 1))
        replacement = b.one("select * from machines where id='a1'")
        registration = b.one("select * from execution_executors where machine='a1'")
    finally:
        release.set()
        if removal:
            removal.join()
    assert removal.error is None and removal.result.status_code == 404
    assert a.one("select * from machines where id='a1'") == replacement
    assert a.one("select * from execution_executors where machine='a1'") == registration
    assert a.one("select 1 as x from chunk_locations where machine='a1'")


@pytest.mark.parametrize("route", ["owner", "self"])
def test_registration_wins_machine_lock_then_removal_removes_its_registration(service, route):
    a, b, _, client = service
    clock = Clock(T0 - 1, hold=True)
    registration = removal = None
    try:
        registration = Background(lambda: ex.register_executor(
            b, pool="p1", machine="a1", deployment="deploy-1", destination="pool:p1", clock=clock))
        assert clock.entered.wait(20), registration.error
        removal = Background(lambda: remove(client, route))
        wait_until_blocked(a, removal)
    finally:
        clock.release.set()
        for task in (registration, removal):
            if task:
                task.join()
    assert registration.error is None and removal.error is None
    assert removal.result.status_code == 200
    assert a.one("select 1 as x from machines where id='a1'") is None
    assert a.one("select 1 as x from execution_executors where machine='a1'") is None


@pytest.mark.parametrize("route", ["owner", "self"])
def test_removal_wins_machine_lock_then_registration_refuses(service, monkeypatch, route):
    a, b, _, client = service
    entered, release = threading.Event(), threading.Event()
    original = ex.refuse_ticketed_machine

    def held(db, machine):
        entered.set()
        assert release.wait(30), "registration race barrier was not released"
        return original(db, machine)

    monkeypatch.setattr(ex, "refuse_ticketed_machine", held)
    registration = removal = None
    try:
        removal = Background(lambda: remove(client, route))
        assert entered.wait(20), removal.error
        registration = Background(lambda: ex.register_executor(
            b, pool="p1", machine="a1", deployment="deploy-1", destination="pool:p1", clock=Clock(T0 - 1)))
        wait_until_blocked(a, registration)
    finally:
        release.set()
        for task in (removal, registration):
            if task:
                task.join()
    assert removal.error is None and removal.result.status_code == 200
    assert isinstance(registration.error, ex.NotDispatchable)
    assert a.one("select 1 as x from execution_executors where machine='a1'") is None
