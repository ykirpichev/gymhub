"""The execution ledger (pool/executions.py, #131 step 1): named, non-dispatchable executions.

Database tests run on SQLite, or on a fresh Postgres database when POOL_TEST_POSTGRES is set (CI's
pool-postgres job). Concurrency tests open two independent DB instances on the same database, each
with its own connections and process lock, so only the database orders them. A transaction is held
open by a clock that blocks inside it (the clock is read after the key and quota locks); the other
caller is seen waiting (Postgres: pg_stat_activity; SQLite: still blocked in begin immediate) before
the first is released. Every barrier is released and every thread joined in `finally`.
"""

import copy
import dataclasses
import json
import threading
import time

import pytest
from fastapi.testclient import TestClient

from pool import executions as ex, metrics, scheduler, spec as specs
from pool.artifacts import ChunkStore
from pool.db import load_machine, now, open_db
from pool.executions import (Conflict, CorruptLedger, DeadlineReached, GateUnavailable, InvalidRequest, NameClosed,
                             QuotaExceeded, Scope)
from pool.server import collect_garbage, create_app

from tests.test_pool import db_url  # noqa: F401  (fixture)

T0 = 1_900_000_000_000_000  # 2030, in microseconds
IMAGE = "registry.example/arena/task@sha256:" + "a" * 64
DATA = "sha256:" + "b" * 64
CODE = "sha256:" + "c" * 64
SCOPE = Scope("p1", "m1")
QUOTA = 10


def make_spec(**over) -> dict:
    raw = {"name": "task", "image": IMAGE, "command": ["python", "run.py"], "retries": 0, "code": CODE,
           "inputs": [{"path": "data", "artifact": DATA}], "resources": {"cpus": 2, "memory_gb": 8}}
    raw.update(over)
    return specs.normalize(raw)


def make_request(create_by=T0 + 60_000_000, spec=None, **over) -> dict:
    spec = spec or make_spec()
    request = {"contract_version": ex.CONTRACT_VERSION, "deployment": "deploy-1", "destination": "pool:p1",
               "create_by_us": create_by, "expires_at_us": create_by + 3_600_000_000, "retention": "indefinite",
               "spec": spec, "spec_digest": ex.sha256(ex.canonical(spec))}
    request.update(over)
    return request


class Clock:
    """An injected provider clock. With `hold`, the first call blocks (inside the caller's
    transaction, after its locks) until released."""

    def __init__(self, value=T0, hold=False):
        self.value, self.calls = value, 0
        self.entered, self.release = threading.Event(), threading.Event()
        if not hold:
            self.release.set()

    def __call__(self, db):
        self.calls += 1
        self.entered.set()
        assert self.release.wait(30), "test barrier never released"
        return self.value


def never(db):
    raise AssertionError("the clock must not be read")


class Background:
    def __init__(self, fn):
        self.result = self.error = None
        self.thread = threading.Thread(target=self._run, args=(fn,), daemon=True)
        self.thread.start()

    def _run(self, fn):
        try:
            self.result = fn()
        except BaseException as exc:  # noqa: BLE001
            self.error = exc

    def join(self):
        self.thread.join(30)
        assert not self.thread.is_alive(), "a ledger call never finished"


def wait_until_blocked(db, task: Background) -> None:
    """The other caller is waiting on a database lock (not merely not started yet)."""
    if db.dialect == "postgres":
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline:
            waiting = db.one("select count(*) as n from pg_stat_activity where datname=current_database() "
                             "and wait_event_type='Lock'")["n"]
            if waiting:
                return
            assert task.thread.is_alive(), f"finished without waiting: {task.error or task.result}"
            time.sleep(0.02)
        raise AssertionError("the second caller never waited on a lock")
    task.thread.join(0.5)
    assert task.thread.is_alive(), f"finished without waiting: {task.error or task.result}"


def held(first: Clock, start_first, start_second, db):
    """Run start_first until it holds its locks (blocked in its clock), start the second, see it wait,
    then release. Returns both Background tasks, joined."""
    one = two = None
    try:
        one = Background(start_first)
        assert first.entered.wait(20), f"first caller never reached its clock: {one.error}"
        two = Background(start_second)
        wait_until_blocked(db, two)
    finally:
        first.release.set()
        for task in (one, two):
            if task:
                task.join()
    return one, two


def own(db, member: str, artifacts=(DATA, CODE), at: float | None = None, pool: str = "p1") -> None:
    """Uploaded artifacts (metadata only) owned by `member`."""
    for artifact in artifacts:
        db.run("insert into artifacts (id, kind, size, files, manifest, created_at) values (?, 'data', 1, 1, '{}', ?) "
               "on conflict do nothing", artifact, at or now())
        db.run("insert into artifact_owners (artifact, member, pool, pinned, created_at) values (?, ?, ?, 0, ?)",
               artifact, member, pool, at or now())


@pytest.fixture()
def pair(db_url):
    """Two independent DB instances (separate connections and process locks) on one database, where
    members m1 and m2 own the spec's artifacts."""
    a, b = open_db(db_url), open_db(db_url)
    own(a, "m1")
    own(a, "m2")
    return a, b


EMPTY = {"executions": 0, "execution_quota": 0, "jobs": 0, "execution_pins": 0}


def counts(db) -> dict:
    return {table: db.one(f"select count(*) as n from {table}")["n"]
            for table in ("executions", "execution_quota", "jobs", "execution_pins")}


def pins(db, name="run-1", scope=SCOPE) -> list[str]:
    return [row["artifact"] for row in db.all("select artifact from execution_pins where pool=? and submitter=? and name=? "
                                              "order by artifact", scope.pool, scope.submitter, name)]


def used(db, scope=SCOPE) -> int:
    row = db.one("select used from execution_quota where pool=? and submitter=?", scope.pool, scope.submitter)
    return row["used"] if row else 0


def job_status(db, job_id) -> str:
    return db.one("select status from jobs where id=?", job_id)["status"]


# ---- create, read back, conflict ------------------------------------------------------------------


def test_create_holds_one_job_and_a_lost_response_reads_back_on_another_instance(pair):
    a, b = pair
    request = make_request()
    first = ex.create(a, SCOPE, "run-1", copy.deepcopy(request), quota=QUOTA, clock=Clock())
    assert first.new and first.state == "pending" and first.origin == "create" and first.accepted_at_us == T0
    assert job_status(a, first.job) == ex.HELD
    again = ex.create(b, SCOPE, "run-1", copy.deepcopy(request), quota=QUOTA, clock=never)
    assert not again.new and again == first, "the retry returns the same record and job"
    assert used(a) == 1 and counts(a) == {"executions": 1, "execution_quota": 1, "jobs": 1, "execution_pins": 2}, \
        "a retry counts once"
    assert pins(a) == sorted([CODE, DATA]) and first.terms.artifacts == tuple(sorted([CODE, DATA]))
    found = ex.get(b, SCOPE, "run-1")
    assert found == first and found.terms.as_request() == request, "the retained terms are exactly what was sent"
    stored = a.one("select spec from jobs where id=?", first.job)["spec"]
    assert json.loads(stored) == request["spec"] and stored == ex.canonical(request["spec"])
    assert ex.get(a, Scope("p1", "m2"), "run-1") is None and ex.get(a, Scope("p2", "m1"), "run-1") is None, \
        "names are scoped by pool and submitter"


@pytest.mark.parametrize("change", ["deadline", "spec", "destination", "deployment", "expiry"])
def test_a_retry_with_different_terms_conflicts(pair, change):
    a, b = pair
    request = make_request()
    first = ex.create(a, SCOPE, "run-1", request, quota=QUOTA, clock=Clock())
    other = {"deadline": lambda: make_request(create_by=T0 + 60_000_001),
             "spec": lambda: make_request(spec=make_spec(env={"SEED": "2"})),
             "destination": lambda: make_request(destination="pool:p9"),
             "deployment": lambda: make_request(deployment="deploy-2"),
             "expiry": lambda: make_request(expires_at_us=request["expires_at_us"] + 1)}[change]()
    with pytest.raises(Conflict):
        ex.create(b, SCOPE, "run-1", other, quota=QUOTA, clock=never)
    with pytest.raises(Conflict):
        ex.close(b, SCOPE, "run-1", other, quota=QUOTA, clock=never)
    assert ex.get(a, SCOPE, "run-1") == first and used(a) == 1


def test_the_create_deadline_is_exact_and_checked_on_the_provider_clock(pair):
    a, b = pair
    request = make_request(create_by=T0)
    with pytest.raises(DeadlineReached):
        ex.create(a, SCOPE, "late", request, quota=QUOTA, clock=Clock(T0))
    assert counts(a) == EMPTY, "at create_by nothing is written"
    accepted = ex.create(b, SCOPE, "late", request, quota=QUOTA, clock=Clock(T0 - 1))
    assert accepted.new and accepted.accepted_at_us == T0 - 1
    later = Clock(T0 + 10_000_000)
    assert ex.create(a, SCOPE, "late", request, quota=QUOTA, clock=later) == accepted and later.calls == 0, \
        "reading back after create_by re-creates nothing and needs no clock"
    assert used(a) == 1 and counts(a)["jobs"] == 1


@pytest.mark.parametrize("where", ["before the job", "after the job"])
def test_a_failure_between_ledger_and_job_rolls_both_back_and_returns_capacity(pair, monkeypatch, where):
    a, b = pair
    real = ex._insert_job

    def broken(*args):
        if where == "after the job":
            real(*args)
        raise RuntimeError("injected")

    monkeypatch.setattr(ex, "_insert_job", broken)
    with pytest.raises(RuntimeError, match="injected"):
        ex.create(a, SCOPE, "run-1", make_request(), quota=1, clock=Clock())
    assert counts(b) == EMPTY
    monkeypatch.setattr(ex, "_insert_job", real)
    created = ex.create(b, SCOPE, "run-1", make_request(), quota=1, clock=Clock())
    assert created.new and used(a) == 1, "the failed attempt held no capacity"


# ---- concurrency on two instances ---------------------------------------------------------------------


@pytest.mark.parametrize("same_terms", [True, False])
def test_concurrent_creates_of_one_name(pair, same_terms):
    a, b = pair
    first = Clock(hold=True)
    second_clock = Clock()
    other = make_request() if same_terms else make_request(spec=make_spec(command=["python", "other.py"]))
    one, two = held(first, lambda: ex.create(a, SCOPE, "run-1", make_request(), quota=QUOTA, clock=first),
                    lambda: ex.create(b, SCOPE, "run-1", other, quota=QUOTA, clock=second_clock), a)
    assert one.error is None and one.result.new
    if same_terms:
        assert two.error is None and not two.result.new and two.result.job == one.result.job
    else:
        assert isinstance(two.error, Conflict)
    assert second_clock.calls == 0 and used(a) == 1 and counts(a)["jobs"] == 1 and counts(a)["executions"] == 1


def test_the_clock_is_read_after_waiting_for_the_lock(pair):
    a, b = pair
    first = Clock(hold=True)
    shared = Clock(T0)
    request = make_request(create_by=T0 + 10)

    def second():
        return ex.create(b, SCOPE, "run-2", request, quota=QUOTA, clock=shared)

    one = two = None
    try:
        one = Background(lambda: ex.create(a, SCOPE, "run-1", make_request(), quota=QUOTA, clock=first))
        assert first.entered.wait(20)
        two = Background(second)
        wait_until_blocked(a, two)
        shared.value = T0 + 10  # time passes while the second caller waits
    finally:
        first.release.set()
        for task in (one, two):
            if task:
                task.join()
    assert one.error is None and isinstance(two.error, DeadlineReached), "a clock read before the wait would accept"
    assert ex.get(a, SCOPE, "run-2") is None and used(a) == 1 and counts(a)["jobs"] == 1


def test_the_quota_holds_across_instances_and_only_new_names_use_it(pair):
    a, b = pair
    first = Clock(hold=True)
    one, two = held(first, lambda: ex.create(a, SCOPE, "run-1", make_request(), quota=1, clock=first),
                    lambda: ex.create(b, SCOPE, "run-2", make_request(), quota=1, clock=Clock()), a)
    assert one.error is None and isinstance(two.error, QuotaExceeded)
    assert used(a) == 1 and counts(a) == {"executions": 1, "execution_quota": 1, "jobs": 1, "execution_pins": 2}
    assert ex.create(b, SCOPE, "run-1", make_request(), quota=1, clock=never) == one.result, "a retry at the limit reads back"
    with pytest.raises(QuotaExceeded):
        ex.close(b, SCOPE, "absent", make_request(), quota=1, clock=Clock())
    closed = ex.close(b, SCOPE, "run-1", make_request(), quota=1, clock=Clock(T0 + 5))
    assert closed.state == "closed" and closed.closed_at_us == T0 + 5, "an existing name closes at the limit"
    assert ex.create(a, Scope("p1", "m2"), "run-2", make_request(), quota=1, clock=Clock()).new, "quota is per submitter"
    assert used(a) == 1 and counts(a)["executions"] == 2
    # An operator raising the quota makes room; nothing was evicted to make it.
    assert ex.create(a, SCOPE, "run-2", make_request(), quota=2, clock=Clock()).new and used(a) == 2


def test_quota_races_between_tombstones_and_creates(pair):
    a, b = pair
    first = Clock(hold=True)
    one, two = held(first, lambda: ex.close(a, SCOPE, "gone", make_request(), quota=1, clock=first),
                    lambda: ex.create(b, SCOPE, "run-1", make_request(), quota=1, clock=Clock()), a)
    assert one.error is None and one.result.origin == "absent" and isinstance(two.error, QuotaExceeded)
    assert used(a) == 1 and counts(a) == {"executions": 1, "execution_quota": 1, "jobs": 0, "execution_pins": 0}


# ---- closure ----------------------------------------------------------------------------------------------


def test_cancel_before_create_fences_the_name(pair):
    a, b = pair
    request = make_request()
    tomb = ex.close(a, SCOPE, "run-1", request, quota=QUOTA, clock=Clock(T0 + 1))
    assert tomb.new and tomb.state == "closed" and tomb.origin == "absent" and tomb.job is None
    assert tomb.closed_at_us == T0 + 1 and tomb.closed_reason == "never_dispatched" and tomb.terms.as_request() == request
    with pytest.raises(NameClosed) as refused:
        ex.create(b, SCOPE, "run-1", request, quota=QUOTA, clock=never)
    assert refused.value.record == tomb
    with pytest.raises(Conflict):
        ex.create(b, SCOPE, "run-1", make_request(deployment="deploy-2"), quota=QUOTA, clock=never)
    assert ex.close(b, SCOPE, "run-1", request, quota=QUOTA, clock=never) == tomb
    assert used(a) == 1 and counts(a)["jobs"] == 0 and counts(a)["execution_pins"] == 0, "a tombstone pins nothing"


@pytest.mark.parametrize("winner", ["create", "close"])
def test_create_and_cancel_race_on_one_key(pair, winner):
    a, b = pair
    first = Clock(hold=True)
    create = lambda db, clock: ex.create(db, SCOPE, "run-1", make_request(), quota=QUOTA, clock=clock)  # noqa: E731
    close = lambda db, clock: ex.close(db, SCOPE, "run-1", make_request(), quota=QUOTA, clock=clock)  # noqa: E731
    starts = (create, close) if winner == "create" else (close, create)
    late = Clock(T0 + 7)
    one, two = held(first, lambda: starts[0](a, first), lambda: starts[1](b, late), a)
    assert one.error is None
    record = ex.get(a, SCOPE, "run-1")
    assert record.state == "closed" and used(a) == 1
    if winner == "create":
        assert two.error is None and two.result.closed_at_us == T0 + 7 and record.job == one.result.job
        assert job_status(a, record.job) == ex.HELD, "closure never invents a running or terminal job state"
    else:
        assert isinstance(two.error, NameClosed) and late.calls == 0
        assert record.origin == "absent" and counts(a)["jobs"] == 0


def test_a_closed_name_replays_and_never_reopens(pair):
    a, b = pair
    request = make_request()
    created = ex.create(a, SCOPE, "run-1", request, quota=QUOTA, clock=Clock())
    closed = ex.close(b, SCOPE, "run-1", request, quota=QUOTA, clock=Clock(T0 + 3))
    assert closed.new and closed.state == "closed" and closed.job == created.job and closed.closed_at_us == T0 + 3
    for db in (a, b):
        again = ex.close(db, SCOPE, "run-1", request, quota=QUOTA, clock=never)
        assert again == closed and not again.new
        with pytest.raises(NameClosed):
            ex.create(db, SCOPE, "run-1", request, quota=QUOTA, clock=never)
    with pytest.raises(Conflict):
        ex.close(a, SCOPE, "run-1", make_request(deployment="deploy-2"), quota=QUOTA, clock=never)
    assert ex.get(a, SCOPE, "run-1") == closed and job_status(a, created.job) == ex.HELD and used(a) == 1


def test_retained_terms_read_back_after_request_rules_change(pair, monkeypatch):
    a, _ = pair
    created = ex.create(a, SCOPE, "run-1", make_request(), quota=QUOTA, clock=Clock())
    monkeypatch.setattr(ex.specs, "normalize", lambda spec: {**spec, "new_default": 1})  # a later server's rules
    assert ex.get(a, SCOPE, "run-1") == created, "retained records are read structurally, not by today's rules"
    with pytest.raises(InvalidRequest):  # a new request is checked by today's rules (documented limitation)
        ex.create(a, SCOPE, "run-1", make_request(), quota=QUOTA, clock=never)


KEY = "pool='p1' and submitter='m1' and name='run-1'"
CORRUPT = {
    # the record itself
    "unknown state": f"update executions set state='dispatched' where {KEY}",
    "pending with a closure": f"update executions set closed_at=1, closed_reason='never_dispatched' where {KEY}",
    "pending without acceptance": f"update executions set accepted_at=null where {KEY}",
    "accepted after create_by": f"update executions set accepted_at={T0 + 60_000_000} where {KEY}",
    "created without a job": f"update executions set job=null where {KEY}",
    "tombstone with a job": f"update executions set origin='absent' where {KEY}",
    "closed without a reason": f"update executions set state='closed', closed_at=1 where {KEY}",
    "tampered terms": f"update executions set terms=replace(terms, 'deploy-1', 'deploy-9') where {KEY}",
    "terms and digest both rewritten": "REWRITE",
    # its pins
    "a pin removed": f"delete from execution_pins where {KEY} and artifact='{CODE}'",
    "a pin added": f"insert into execution_pins (pool, submitter, name, artifact) values ('p1', 'm1', 'run-1', 'sha256:{'e' * 64}')",
    # its job
    "job deleted": "delete from jobs",
    "job made dispatchable": "update jobs set status='queued'",
    "job moved to another owner": "update jobs set owner='m2'",
    "job moved to another pool": "update jobs set pool='p2'",
    "job spec changed": "update jobs set spec=replace(spec, 'run.py', 'evil.py')",
    "job leased": "update jobs set machine='a1', lease_expires=1",
    "job started": "update jobs set started_at=1, tries=1",
}


@pytest.mark.parametrize("damage", list(CORRUPT))
def test_inconsistent_records_and_jobs_refuse(pair, damage):
    a, b = pair
    ex.create(a, SCOPE, "run-1", make_request(), quota=QUOTA, clock=Clock())
    if CORRUPT[damage] == "REWRITE":  # a self-consistent digest over terms whose pins no longer match
        other = ex.Terms.parse(make_request(spec=make_spec(inputs=[])))
        a.run(f"update executions set terms=?, request_digest=? where {KEY}", other.canonical(), other.digest)
    else:
        a.run(CORRUPT[damage])
    with pytest.raises(CorruptLedger):
        ex.get(b, SCOPE, "run-1")
    with pytest.raises((CorruptLedger, Conflict)):
        ex.create(b, SCOPE, "run-1", make_request(), quota=QUOTA, clock=never)
    with pytest.raises((CorruptLedger, Conflict)):
        ex.close(b, SCOPE, "run-1", make_request(), quota=QUOTA, clock=never)
    assert used(a) == 1


def test_a_corrupt_closed_record_refuses(pair):
    a, b = pair
    ex.create(a, SCOPE, "run-1", make_request(), quota=QUOTA, clock=Clock())
    ex.close(a, SCOPE, "run-1", make_request(), quota=QUOTA, clock=Clock(T0 + 1))
    a.run("update jobs set status='cancelled'")  # a closed record's job must still be the never-dispatched held job
    with pytest.raises(CorruptLedger):
        ex.close(b, SCOPE, "run-1", make_request(), quota=QUOTA, clock=never)
    with pytest.raises(CorruptLedger):
        ex.get(b, SCOPE, "run-1")


def test_constructed_terms_are_validated_like_requests(pair):
    a, _ = pair
    valid = ex.Terms.parse(make_request())
    assert ex.Terms.parse(valid) == valid
    evil_spec = {**make_spec(), "retries": 3}
    forged = [
        dataclasses.replace(valid, spec_json=ex.canonical(evil_spec), spec_digest=ex.sha256(ex.canonical(evil_spec))),
        dataclasses.replace(valid, spec_json=ex.canonical({**make_spec(), "code": None})),  # digest not updated
        dataclasses.replace(valid, create_by_us=float(valid.create_by_us)),
        dataclasses.replace(valid, deployment="deploy-1\n"),
        dataclasses.replace(valid, spec_json="not json"),
    ]
    for terms in forged:
        with pytest.raises(InvalidRequest):
            ex.create(a, SCOPE, "run-1", terms, quota=QUOTA, clock=never)
    with pytest.raises(dataclasses.FrozenInstanceError):
        valid.artifacts = ()  # derived from the spec, never a stored field that could be forged
    assert counts(a) == EMPTY
    created = ex.create(a, SCOPE, "run-1", valid, quota=QUOTA, clock=Clock())
    assert pins(a) == sorted([CODE, DATA]) and created.terms.artifacts == tuple(sorted([CODE, DATA]))


def test_inputs_must_exist_and_be_owned_by_the_submitter_at_acceptance(pair):
    a, b = pair
    gone = "sha256:" + "9" * 64
    theirs = "sha256:" + "8" * 64
    own(a, "m7", artifacts=(theirs,))
    for artifact in (gone, theirs):
        request = make_request(spec=make_spec(inputs=[{"path": "data", "artifact": artifact}]))
        with pytest.raises(ex.MissingArtifact) as refused:
            ex.create(b, SCOPE, "run-1", request, quota=QUOTA, clock=never)
        assert artifact not in str(refused.value), "refusals never name the artifact"
    assert counts(a) == EMPTY


# ---- input bounds -------------------------------------------------------------------------------------------


class Untouchable:
    """A DB that fails the test on any use: validation must refuse before the database."""

    dialect = "sqlite"

    def __getattr__(self, name):
        raise AssertionError(f"the database was used ({name}) for a request that must be refused first")


def bad_requests():
    deep: dict = {}
    node = deep
    for _ in range(12):
        node["x"] = {}
        node = node["x"]
    with_spec = lambda **over: make_request(spec={**make_spec(), **over})  # noqa: E731
    yield "unknown field", {**make_request(), "priority": 1}
    yield "missing field", {k: v for k, v in make_request().items() if k != "retention"}
    yield "version", make_request(contract_version="pool-execution/2")
    yield "float deadline", make_request(create_by_us=float(T0))
    yield "bool deadline", {**make_request(), "create_by_us": True}
    yield "deadline order", {**make_request(), "expires_at_us": T0}
    yield "window", {**make_request(create_by=T0), "expires_at_us": T0 + ex.MAX_WINDOW_US + 1}
    yield "far future", make_request(create_by=ex.MAX_US + 1)
    yield "retention", make_request(retention="30d")
    yield "deployment", make_request(deployment="deploy 1")
    yield "destination", make_request(destination="x" * 200)
    yield "digest", make_request(spec_digest="sha256:" + "0" * 64)
    yield "mutable tag", with_spec(image="registry.example/arena/task:latest")
    yield "unresolved defaults", make_request(spec={k: v for k, v in make_spec().items() if k != "timeout_minutes"})
    yield "normalized away", with_spec(command="python run.py")
    yield "float", with_spec(timeout_minutes=60.0)
    yield "gang", make_request(spec=make_spec(gang={"size": 2}))
    yield "retries", make_request(spec=make_spec(retries=1))
    yield "images", make_request(spec=make_spec(images={"gpu=tegra": IMAGE}))
    yield "unresolved model", make_request(spec=make_spec(inputs=[{"path": "base", "model": "qwen"}]))
    yield "share gpu", make_request(spec=make_spec(resources={"gpus": 1, "gpu_memory_gb": 8, "share_gpu": True}))
    yield "own machines", make_request(spec=make_spec(resources={"machines": "own"}))
    yield "deep", with_spec(env=deep)
    yield "huge", with_spec(env={f"K{i}": "v" * 4000 for i in range(20)})
    yield "long string", with_spec(name="n" * 5000)
    yield "not a dict", ["spec"]
    yield "deployment newline", make_request(deployment="deploy-1\n")
    yield "image newline", with_spec(image=IMAGE + "\n")
    yield "input path newline", make_request(spec=make_spec(inputs=[{"path": "data\n", "artifact": DATA}]))
    yield "spec name newline", make_request(spec=make_spec(name="task\n"))
    yield "env key newline", make_request(spec=make_spec(env={"SEED\n": "1"}))
    yield "artifact newline", make_request(spec=make_spec(code=CODE + "\n"))


@pytest.mark.parametrize("label,request_", list(bad_requests()), ids=[label for label, _ in bad_requests()])
def test_bad_requests_are_refused_before_the_database(label, request_):
    for call in (ex.create, ex.close):
        with pytest.raises(InvalidRequest):
            call(Untouchable(), SCOPE, "run-1", request_, quota=QUOTA, clock=never)


@pytest.mark.parametrize("name", ["", " run", "run 1", "a" * 129, "ｒｕｎ", "run/1", "run-1\n", None, 7])
def test_bad_names_scopes_and_quotas_are_refused_before_the_database(name):
    for call in (ex.create, ex.close):
        with pytest.raises(InvalidRequest):
            call(Untouchable(), SCOPE, name, make_request(), quota=QUOTA, clock=never)
    for quota in (None, 0, -1, True, 1.0, ex.MAX_QUOTA + 1):
        with pytest.raises(InvalidRequest):
            ex.create(Untouchable(), SCOPE, "run-1", make_request(), quota=quota, clock=never)
    with pytest.raises(TypeError):
        ex.create(Untouchable(), SCOPE, "run-1", make_request(), clock=never)  # no default quota
    for pool, member in (("", "m1"), ("p1", "m 1"), ("p1", None), ("p1\n", "m1"), ("p1", "m1\n")):
        with pytest.raises(InvalidRequest):
            Scope(pool, member)


def test_refused_requests_leave_a_real_database_untouched(pair):
    a, _ = pair
    for _label, request in bad_requests():
        with pytest.raises(InvalidRequest):
            ex.create(a, SCOPE, "run-1", request, quota=QUOTA, clock=never)
    assert counts(a) == EMPTY


# ---- ordinary paths -------------------------------------------------------------------------------------------


def big_machine(db) -> dict:
    profile = {"cpus": 64, "memory_gb": 512, "gpus": [{"index": i, "memory_gb": 80} for i in range(8)]}
    db.run("insert into pools (id, name, settings, created_at) values ('p1', 'lab', '{}', ?)", now())
    db.run("insert into machines (id, pool, name, owner, profile, created_at, last_seen, free_at) "
           "values ('a1', 'p1', 'big', 'm9', ?, ?, ?, ?)", json.dumps(profile), now(), now(), now())
    return load_machine(db.one("select * from machines where id='a1'"))


def test_ordinary_scheduler_paths_never_take_a_held_job(pair):
    a, _ = pair
    machine = big_machine(a)
    free = {"gpus": list(range(8)), "cpus": 64, "memory_gb": 512}
    record = ex.create(a, SCOPE, "run-1", make_request(), quota=QUOTA, clock=Clock(int(now() * 1e6)))
    a.run("update jobs set created_at=? where id=?", now() - 3600, record.job)
    # A control: an ordinary queued job with the same spec is claimable by this machine.
    a.run("insert into jobs (id, pool, owner, priority, spec, status, created_at) values ('jq', 'p1', 'm1', 0, ?, 'queued', ?)",
          ex.canonical(make_spec()), now() - 3600)
    assert [job["id"] for job in scheduler.fair_order(a, "p1")] == ["jq"]
    assert scheduler.claim(a, machine, free)["id"] == "jq"
    assert scheduler.claim(a, machine, free) is None, "the held job is never claimed"
    # Even with stale lease fields on it, lease expiry, preemption and gang paths leave it alone.
    a.run("update jobs set machine='a1', lease_expires=0 where id=?", record.job)
    scheduler.expire_leases(a)
    assert not scheduler.requeue_preempted(a, record.job, "a1", "owner needs it")
    assert scheduler.fail_siblings(a, {"id": record.job, "spec": make_spec()}, "x") == 0
    assert job_status(a, record.job) == ex.HELD
    with pytest.raises(CorruptLedger):  # a held job with lease fields is not the job the ledger created
        ex.get(a, SCOPE, "run-1")
    a.run("update jobs set machine=null, lease_expires=null where id=?", record.job)
    assert ex.get(a, SCOPE, "run-1").state == "pending"
    assert 'state="ledger_held"' in metrics.render(a), "metrics show it as its own state, not queued"


def test_the_ordinary_cancel_route_does_not_close_a_ledger_execution(tmp_path, db_url):
    app = create_app(tmp_path / "server", db_url=db_url, gc_seconds=None)
    db = app.state.db
    client = TestClient(app)
    token = client.post("/v1/login", json={"code": app.state.bootstrap_code, "name": "ann"}).json()["token"]
    member = db.one("select id from members where name='ann'")["id"]
    pool_id = db.one("select id from pools order by created_at limit 1")["id"]
    scope = Scope(pool_id, member)
    own(db, member, pool=pool_id)
    record =ex.create(db, scope, "run-1", make_request(), quota=QUOTA, clock=Clock())
    reply = client.post(f"/v1/jobs/{record.job}/cancel", headers={"Authorization": f"Bearer {token}"})
    assert reply.status_code == 200 and reply.json()["job"]["status"] == ex.HELD
    assert job_status(db, record.job) == ex.HELD and ex.get(db, scope, "run-1") == record, \
        "only the contract path closes a ledger execution"


LOOSE = "sha256:" + "d" * 64


def expiring(db) -> None:
    """Pool p1 keeps unpinned artifacts 1 day; DATA is owned only by m1, 10 days ago (GC would delete
    it); LOOSE likewise, as a control that GC really runs."""
    db.run("insert into pools (id, name, settings, created_at) values ('p1', 'lab', ?, ?)", json.dumps({"retention_days": 1}), now())
    db.run("delete from artifact_owners where artifact=? and member='m2'", DATA)
    own(db, "m1", artifacts=(LOOSE,))
    db.run("update artifact_owners set created_at=? where member='m1' and artifact in (?, ?)", now() - 10 * 86400, DATA, LOOSE)


def artifact_ids(db) -> set[str]:
    return {row["id"] for row in db.all("select id from artifacts")}


class PausingDB:
    """Delegates to a DB; the first statement containing `marker` blocks until released."""

    def __init__(self, db, marker: str):
        self._db, self.marker, self.dialect = db, marker, db.dialect
        self.entered, self.release = threading.Event(), threading.Event()

    def __getattr__(self, name):
        return getattr(self._db, name)

    def _gate(self, sql: str) -> None:
        if self.marker in sql and not self.entered.is_set():
            self.entered.set()
            assert self.release.wait(30), "test barrier never released"

    def one(self, sql, *args):
        self._gate(sql)
        return self._db.one(sql, *args)

    def all(self, sql, *args):
        self._gate(sql)
        return self._db.all(sql, *args)

    def run(self, sql, *args):
        self._gate(sql)
        return self._db.run(sql, *args)


def test_garbage_collection_keeps_the_artifacts_of_held_executions(pair, tmp_path):
    a, _ = pair
    expiring(a)
    record = ex.create(a, SCOPE, "run-1", make_request(), quota=QUOTA, clock=Clock())
    ex.close(a, SCOPE, "run-1", make_request(), quota=QUOTA, clock=Clock())  # closed, never dispatched: still retained
    result = collect_garbage(a, ChunkStore(tmp_path / "chunks"))
    assert artifact_ids(a) == {DATA, CODE}, "the past-retention control artifact went; the ledger's stayed"
    assert result["artifacts_deleted"] == 1 and result["expired_owners"] == 1
    assert ex.get(a, SCOPE, "run-1").job == record.job, "the record and its pins are intact"


def test_an_execution_accepted_after_the_gc_snapshot_keeps_its_inputs(pair, tmp_path):
    """The reported race: GC reads which artifacts are in use, then an execution is accepted on
    another instance, then GC deletes. The per-artifact pin check under lock keeps its inputs."""
    a, b = pair
    expiring(a)
    gc_db = PausingDB(a, "from models")
    gc = None
    try:
        gc = Background(lambda: collect_garbage(gc_db, ChunkStore(tmp_path / "chunks")))
        assert gc_db.entered.wait(20)
        record = ex.create(b, SCOPE, "run-1", make_request(), quota=QUOTA, clock=Clock())
    finally:
        gc_db.release.set()
        if gc:
            gc.join()
    assert gc.error is None and artifact_ids(a) == {DATA, CODE}
    assert a.one("select 1 as x from artifact_owners where artifact=? and member='m1'", DATA), "ownership not expired"
    assert ex.get(a, SCOPE, "run-1") == record


def test_gc_holding_an_artifact_first_makes_the_create_refuse(pair, tmp_path):
    a, b = pair
    expiring(a)
    a.run("delete from artifact_owners where artifact=?", LOOSE)  # only DATA's expiry: the first pin check is DATA's
    a.run("delete from artifacts where id=?", LOOSE)
    gc_db = PausingDB(a, "from execution_pins")  # paused holding DATA's row lock, before reading its pins
    gc = creating = None
    try:
        gc = Background(lambda: collect_garbage(gc_db, ChunkStore(tmp_path / "chunks")))
        assert gc_db.entered.wait(20)
        creating = Background(lambda: ex.create(b, SCOPE, "run-1", make_request(), quota=QUOTA, clock=Clock()))
        wait_until_blocked(a, creating)
    finally:
        gc_db.release.set()
        for task in (gc, creating):
            if task:
                task.join()
    assert gc.error is None and DATA not in artifact_ids(a), "GC went ahead"
    assert isinstance(creating.error, ex.MissingArtifact), "the create waiting on the artifact saw it gone"
    assert counts(a) == EMPTY and used(a) == 0


def test_a_create_holding_an_artifact_first_keeps_it_from_gc(pair, tmp_path):
    a, b = pair
    expiring(a)
    first = Clock(hold=True)
    creating = gc = None
    try:
        creating = Background(lambda: ex.create(b, SCOPE, "run-1", make_request(), quota=QUOTA, clock=first))
        assert first.entered.wait(20)  # holding its key, quota and artifact locks
        gc = Background(lambda: collect_garbage(a, ChunkStore(tmp_path / "chunks")))
        wait_until_blocked(a, gc)
    finally:
        first.release.set()
        for task in (creating, gc):
            if task:
                task.join()
    assert creating.error is None and gc.error is None
    assert artifact_ids(a) == {DATA, CODE}, "GC waited, then saw the committed pins"
    assert a.one("select 1 as x from artifact_owners where artifact=? and member='m1'", DATA)
    assert ex.get(a, SCOPE, "run-1") == creating.result


# ---- clock and gate ------------------------------------------------------------------------------------------


def test_provider_time_and_the_production_gate(pair):
    a, _ = pair
    with a.transaction():
        t = ex.provider_time(a)
    assert type(t) is int and abs(t - time.time_ns() // 1000) < 60_000_000
    with pytest.raises(GateUnavailable):
        ex.production_gate()
    with pytest.raises(CorruptLedger):  # a clock that is not integer microseconds refuses, and writes nothing
        ex.create(a, SCOPE, "run-1", make_request(), quota=QUOTA, clock=lambda db: float(T0))
    assert counts(a) == EMPTY


def test_the_migration_is_appended(db_url):
    from pool import migrations

    db = open_db(db_url)
    assert migrations.latest() == 4 and migrations.MIGRATIONS[3].name.startswith("#131")
    assert {"executions", "execution_quota"} <= migrations.tables(db)
