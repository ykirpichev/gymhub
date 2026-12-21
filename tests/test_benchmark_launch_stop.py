"""Arena stop confirmation, reschedule, bounded create and per-record cleanup (execution-authorization.md
test 11, and the stop parts of 12 and 14) on SQLite and, in CI, Firestore.

Only fake providers (tests/benchmark_fake_provider.py) with a controlled board clock: no real provider,
SDK, credential or network call. Times follow tests/test_benchmark_launches.py: permit at 13 710, so
create_by = 14 010; create_deadline_sec = 60 + 300, so the horizon H = 14 370; S = 14 199, VD = 15 999.
"""

import copy

import pytest

from gymhub.envtasks.benchmarks import (completion as q, completion_v2 as w, contracts as c, launch_flow as flow,
                                        launch_stop as s, launches as l, pricing as p, pricing_registry as r)
from gymhub.envtasks.benchmarks.editions import Conflict
from gymhub.store import Store
from tests.benchmark_fake_provider import (ActiveNameOnly, Clock, ContractProvider, LyingInventory, NoDeadline,
                                           ProviderClockExpiry, Timer)
from tests.test_benchmark_completion_v2 import HELD, S, VD
from tests.test_benchmark_contracts import task  # noqa: F401
from tests.test_benchmark_firestore import backend  # noqa: F401
from tests.test_benchmark_launch_flow import start
from tests.test_benchmark_launches import (LAUNCHER, PERMITTED, PROVIDER, LossyLaunches, clone, descriptor,  # noqa: F401
                                           world)
from tests.test_benchmark_pricing_registry import independent_rounds, race
from tests.test_benchmark_profile_controls import Probe

CREATE_BY = PERMITTED + 300
HORIZON = CREATE_BY + 60 + 300
FENCED = PERMITTED + 5
SCOPE = {"provider": PROVIDER, "destination_id": "approved_host",
         "deployment_digest": p.deployment_digest(descriptor())}


def inventory(record, *entries, as_of, **change):
    return {"schema": 1, "kind": l.INVENTORY, **l.scope(record), "complete": True, "continuation": None,
            "as_of": as_of, "entries": [{"id": ident, "state": state} for ident, state in entries], **change}


def permitted(world, *, fence_at=FENCED):
    world.prepare()
    world.permit()
    if fence_at is None:
        return world.record()
    return l.fence(world.store, world.sid, "cancelled", at=fence_at)


def confirm(world, reply, checked_at, job_id=None, store=None):
    return l.confirm_stop(store or world.store, job_id or world.job_id, reply, checked_at=checked_at)


def provider(world, clock, kind=ContractProvider, **kw):
    return kind(clock, scope=SCOPE, **kw)


# Normalized inventory (pure).

def _bad_replies(record):
    good = inventory(record, ("r0", "terminated"), as_of=HORIZON)
    entry = good["entries"][0]
    return [
        (None, "shape"), ([], "shape"), ({**good, "extra": 1}, "shape"),
        ({k: x for k, x in good.items() if k != "as_of"}, "shape"), ({**good, "schema": True}, "shape"),
        ({**good, "kind": "other"}, "shape"), ({**good, "provider": ""}, "shape"),
        ({**good, "deployment_digest": "sha256:x"}, "shape"), ({**good, "name": " n"}, "shape"),
        ({**good, "complete": False}, "incomplete"), ({**good, "complete": 1}, "shape"),
        ({**good, "complete": None}, "shape"), ({**good, "continuation": "page-2"}, "continuation"),
        ({**good, "continuation": ""}, "continuation"),
        ({**good, "as_of": None}, "as_of"), ({**good, "as_of": True}, "as_of"), ({**good, "as_of": -1}, "as_of"),
        ({**good, "as_of": 2**53}, "as_of"), ({**good, "as_of": "1"}, "as_of"),
        ({**good, "as_of": float("nan")}, "shape"), ({**good, "as_of": 1.0}, "shape"),
        ({**good, "entries": {}}, "shape"), ({**good, "entries": [{**entry, "extra": 1}]}, "shape"),
        ({**good, "entries": [{"id": "x" * 129, "state": "terminated"}]}, "shape"),
        ({**good, "entries": [{"id": "r0", "state": "STOPPED"}]}, "state"),
        ({**good, "entries": [{"id": "r0", "state": "unknown"}]}, "state"),
        ({**good, "entries": [{"id": "r0", "state": None}]}, "state"),
        ({**good, "entries": [entry, dict(entry)]}, "duplicate"),
        ({**good, "entries": [{"id": f"r{n:02}", "state": "terminated"} for n in range(17)]}, "oversize"),
    ]


def test_inventory_validation_refuses_every_malformed_or_partial_reply(world):
    record = permitted(world)
    for bad, code in _bad_replies(record):
        with pytest.raises(l.InventoryRefused) as caught:
            l.scoped_inventory(bad, record)
        assert caught.value.code == code, (bad, caught.value)
    for key, other in (("provider", "other"), ("destination_id", "elsewhere"),
                       ("deployment_digest", "sha256:" + "0" * 64), ("name", "other-name")):
        with pytest.raises(l.InventoryRefused) as caught:
            l.scoped_inventory(inventory(record, as_of=HORIZON, **{key: other}), record)
        assert caught.value.code == "scope"
    sixteen = inventory(record, *((f"r{n:02}", "terminated") for n in reversed(range(16))), as_of=HORIZON)
    value = l.scoped_inventory(sixteen, record)
    assert [entry["id"] for entry in value["entries"]] == sorted(f"r{n:02}" for n in range(16))
    assert l.scoped_inventory(inventory(record, as_of=0), record)["entries"] == []  # empty and complete
    original = inventory(record, ("b", "terminated"), ("a", "running"), as_of=HORIZON)
    kept = copy.deepcopy(original)
    l.inventory(original)
    assert original == kept  # never mutates its input


# confirm_stop: the rule, its boundaries and first-wins.

def test_horizon_and_clock_skew_boundaries(world):
    template = permitted(world)
    assert l.horizon(template) == HORIZON == 14_370
    cases = [  # (checked_at, as_of, code or None)
        (HORIZON - 1, HORIZON, "horizon"), (HORIZON, HORIZON - 1, "horizon"), (HORIZON, HORIZON, None),
        (HORIZON, HORIZON + 60, None), (HORIZON, HORIZON + 61, "clock"), (HORIZON + 500, HORIZON + 560, None),
        (HORIZON + 500, HORIZON + 561, "clock"), (p.MAX_INT - 360, p.MAX_INT - 300, None),
        # checked_at + create_deadline_sec beyond 2^53 - 1: the record could not carry its bound.
        (p.MAX_INT - 60, p.MAX_INT, "overflow"),
    ]
    for n, (checked_at, as_of, code) in enumerate(cases):
        job_id, record = clone(template, 200 + n)
        world.store.set(l.LAUNCHES, job_id, record)
        reply = inventory(record, ("r0", "terminated"), as_of=as_of)
        if code is None:
            stopped = confirm(world, reply, checked_at, job_id)
            assert stopped["stop"] == {"evidence": "inventory_complete", "checked_at": checked_at, "as_of": as_of,
                                       "inventory_digest": c.digest(l.scoped_inventory(reply, record))}
            assert stopped["due_at"] is None and l.read(world.store, job_id) == stopped
        elif code == "overflow":
            with pytest.raises(c.ContractError) as caught:
                confirm(world, reply, checked_at, job_id)
            assert not isinstance(caught.value, Conflict)
        else:
            with pytest.raises(l.StopUnproven) as caught:
                confirm(world, reply, checked_at, job_id)
            assert caught.value.code == code
        assert code is None or world.store.get(l.LAUNCHES, job_id) == record
    # A fence later than H: checked_at must also follow the fence.
    job_id, record = clone(template, 230, fence={**template["fence"], "at": HORIZON + 100}, due_at=HORIZON + 100)
    world.store.set(l.LAUNCHES, job_id, record)
    with pytest.raises(l.StopUnproven, match="horizon"):
        confirm(world, inventory(record, as_of=HORIZON + 50), HORIZON + 50, job_id)
    assert confirm(world, inventory(record, as_of=HORIZON + 100), HORIZON + 100, job_id)["stop"] is not None
    with pytest.raises(c.ContractError):
        confirm(world, inventory(record, as_of=HORIZON), p.MAX_INT + 1, job_id)


def test_confirm_stop_preconditions_and_first_wins(world):
    absent = {"schema": 1, "kind": l.INVENTORY, **SCOPE, "name": world.ids["resource"], "complete": True,
              "continuation": None, "as_of": HORIZON, "entries": []}
    with pytest.raises(Conflict, match="needs a launch record"):
        confirm(world, absent, HORIZON)
    unfenced = permitted(world, fence_at=None)
    with pytest.raises(l.StopUnproven) as caught:
        confirm(world, inventory(unfenced, as_of=HORIZON), HORIZON)
    assert caught.value.code == "unfenced" and world.record() == unfenced
    record = l.fence(world.store, world.sid, "finished", at=FENCED)
    for state in ("pending", "running"):
        with pytest.raises(l.StopUnproven) as caught:
            confirm(world, inventory(record, ("r0", "terminated"), ("r1", state), as_of=HORIZON), HORIZON)
        assert caught.value.code == "active"
    assert world.record() == record
    first = confirm(world, inventory(record, ("r0", "terminated"), as_of=HORIZON + 5), HORIZON + 5)
    # First wins: a different later reply (a retry after a lost response) reads the saved stop back.
    again = confirm(world, inventory(record, ("r0", "terminated"), ("r1", "terminated"), as_of=HORIZON + 9),
                    HORIZON + 9)
    assert again == first == world.record()
    # ... even one that would not prove anything now; but the reply is always validated and scoped.
    assert confirm(world, inventory(record, ("r0", "running"), as_of=1), 1) == first
    with pytest.raises(l.InventoryRefused):
        confirm(world, inventory(record, as_of=HORIZON, complete=False), HORIZON)
    with pytest.raises(l.InventoryRefused, match="scope"):
        confirm(world, inventory(record, as_of=HORIZON, name="another"), HORIZON)
    with pytest.raises(c.ContractError):
        l.confirm_stop(world.store, "job-x", inventory(record, as_of=HORIZON), checked_at=HORIZON)
    assert world.stored() == first


def test_never_permitted_and_tombstones_are_returned_byte_identical(world):
    world.prepare()
    never = l.fence(world.store, world.sid, "cancelled", at=HELD + 1)
    assert never["stop"]["evidence"] == "never_permitted"
    stored = world.stored()
    assert confirm(world, inventory(never, ("r0", "terminated"), as_of=HORIZON), HORIZON) == never
    assert l.reschedule(world.store, world.job_id, due_at=HORIZON + 1, at=HORIZON) == never
    assert world.stored() == stored
    tombstone = {"schema": 1, "kind": l.TOMBSTONE, "job_id": world.job_id}
    world.store.set(l.LAUNCHES, world.job_id, tombstone)
    assert confirm(world, inventory(never, as_of=HORIZON), HORIZON) == tombstone
    assert l.reschedule(world.store, world.job_id, due_at=HORIZON + 1, at=HORIZON) == tombstone
    assert world.stored() == tombstone


def test_the_stored_profile_must_still_bind_the_authorization(world, monkeypatch):
    record = permitted(world)
    real = r.read_profile
    # The profile ID is its content digest, so a real read cannot differ; these forge the reader.
    for change in ({"contract": {"clock_skew_sec": 61}}, {"contract": {"visibility_sec": 299}},
                   {"contract": {"inventory_by_name": False}}, {"destination_id": "elsewhere"},
                   {"provider": "other"}, {"deployment_digest": "sha256:" + "0" * 64}, {"not_after": 99_999}):
        def forged(store, profile_id, change=change):
            value = real(store, profile_id)
            for key, item in change.items():
                value[key] = {**value[key], **item} if isinstance(item, dict) else item
            return value
        monkeypatch.setattr(r, "read_profile", forged)
        with pytest.raises(c.ContractError, match="does not bind"):
            confirm(world, inventory(record, as_of=HORIZON), HORIZON)
        assert world.record() == record
    monkeypatch.setattr(r, "read_profile", real)
    world.store.set(r.PROFILES, world.profile_id,
                    {"schema": 1, "kind": "benchmark_pricing_profile_tombstone", "profile_id": world.profile_id})
    with pytest.raises(c.ContractError):
        confirm(world, inventory(record, as_of=HORIZON), HORIZON)
    assert world.record() == record


# The validator checks what the record can carry (the weaker skew bound).

def test_validator_enforces_the_inventory_stop_invariants(world):
    record = permitted(world)
    stop = {"evidence": "inventory_complete", "checked_at": HORIZON, "as_of": HORIZON,
            "inventory_digest": "sha256:" + "a" * 64}
    good = {**record, "stop": stop, "due_at": None}
    assert l.launch(good, world.job_id) == good
    # The record only knows create_deadline_sec (360), not the exact skew (60): this passes the
    # validator, though confirm_stop would never have written it.
    assert l.launch({**good, "stop": {**stop, "as_of": HORIZON + 360}}, world.job_id)
    fence = record["fence"]
    for change in ({"stop": {**stop, "checked_at": HORIZON - 1}}, {"stop": {**stop, "as_of": HORIZON - 1}},
                   {"stop": {**stop, "as_of": HORIZON + 361}}, {"stop": {**stop, "as_of": None}},
                   {"stop": {**stop, "as_of": True}}, {"stop": {**stop, "inventory_digest": None}},
                   {"stop": {**stop, "inventory_digest": "sha256:A" + "a" * 63}}, {"stop": {**stop, "evidence": "stopped"}},
                   {"due_at": HORIZON}, {"fence": {**fence, "at": HORIZON + 1}, "due_at": None},
                   {"fence": None}, {"stop": {**stop, "checked_at": p.MAX_INT}}):
        with pytest.raises(c.ContractError):
            l.launch({**good, **change}, world.job_id)
    world.store.set(l.LAUNCHES, world.job_id, {**good, "due_at": HORIZON})
    for call in (lambda: world.record(), lambda: confirm(world, inventory(record, as_of=HORIZON), HORIZON),
                 lambda: l.reschedule(world.store, world.job_id, due_at=HORIZON + 1, at=HORIZON)):
        with pytest.raises(c.ContractError) as caught:
            call()
        assert not isinstance(caught.value, Conflict)
    assert world.stored() == {**good, "due_at": HORIZON}


# reschedule.

def test_reschedule_bounds_monotonic_due_and_replay(world):
    with pytest.raises(Conflict):
        l.reschedule(world.store, world.job_id, due_at=HELD + 1, at=HELD)
    unfenced = permitted(world, fence_at=None)
    with pytest.raises(Conflict, match="fenced"):
        l.reschedule(world.store, world.job_id, due_at=PERMITTED + 60, at=PERMITTED)
    assert world.record() == unfenced
    record = l.fence(world.store, world.sid, "cancelled", at=FENCED)
    for due_at, at in ((FENCED, FENCED), (FENCED - 1, FENCED), (FENCED + 3601, FENCED), (True, FENCED),
                       (FENCED + 1, True), (p.MAX_INT + 1, p.MAX_INT)):
        with pytest.raises(c.ContractError):
            l.reschedule(world.store, world.job_id, due_at=due_at, at=at)
    with pytest.raises(Conflict, match="precedes the fence"):
        l.reschedule(world.store, world.job_id, due_at=FENCED + 10, at=FENCED - 1)
    assert world.record() == record
    later = l.reschedule(world.store, world.job_id, due_at=FENCED + 3600, at=FENCED)
    assert later == {**record, "due_at": FENCED + 3600}
    assert l.reschedule(world.store, world.job_id, due_at=FENCED + 3600, at=FENCED) == later  # replay
    assert l.reschedule(world.store, world.job_id, due_at=FENCED + 100, at=FENCED + 1) == later  # never earlier
    assert l.reschedule(world.store, world.job_id, due_at=FENCED + 3700, at=FENCED + 200)["due_at"] == FENCED + 3700
    near = clone(record, 300, fence={**record["fence"], "at": p.MAX_INT - 1}, due_at=p.MAX_INT - 1)
    world.store.set(l.LAUNCHES, *near)
    assert l.reschedule(world.store, near[0], due_at=p.MAX_INT, at=p.MAX_INT - 1)["due_at"] == p.MAX_INT


# Races, purity and lost responses.

def test_confirm_and_reschedule_races_have_one_order(world):
    template = permitted(world)

    def check(n):
        job_id, record = clone(template, 400 + n)
        world.store.set(l.LAUNCHES, job_id, record)
        first = inventory(record, ("r0", "terminated"), as_of=HORIZON + n)
        second = inventory(record, ("r0", "terminated"), ("r1", "terminated"), as_of=HORIZON + n)
        calls = [lambda: confirm(world, first, HORIZON + n, job_id),
                 lambda: confirm(world, second, HORIZON + n, job_id),
                 lambda: l.reschedule(world.store, job_id, due_at=HORIZON + 100, at=HORIZON + n)]
        if n % 2:
            calls.reverse()
        outcomes = race(calls)
        final = l.read(world.store, job_id)
        assert final["stop"]["evidence"] == "inventory_complete" and final["due_at"] is None
        digests = {c.digest(l.scoped_inventory(reply, record)) for reply in (first, second)}
        assert final["stop"]["inventory_digest"] in digests
        assert all(not isinstance(outcome, Exception) for outcome in outcomes), outcomes
        assert all(outcome["stop"] in (None, final["stop"]) for outcome in outcomes)

    independent_rounds(check)


def test_callbacks_are_pure_and_read_only_their_document(world):
    record = permitted(world)
    probe = Probe(world.store)
    l.reschedule(probe, world.job_id, due_at=HORIZON, at=HORIZON - 10)
    l.reschedule(probe, world.job_id, due_at=HORIZON - 1, at=HORIZON - 10)
    with pytest.raises(l.StopUnproven):
        confirm(world, inventory(record, ("r0", "running"), as_of=HORIZON), HORIZON, store=probe)
    confirm(world, inventory(record, ("r0", "terminated"), as_of=HORIZON), HORIZON, store=probe)
    confirm(world, inventory(record, as_of=HORIZON + 1), HORIZON + 1, store=probe)  # read back, no transaction
    assert len(probe.callbacks) == 4
    tombstone = {"schema": 1, "kind": l.TOMBSTONE, "job_id": world.job_id}
    for callback in probe.callbacks:
        with pytest.raises(l._Settled):
            callback(copy.deepcopy(tombstone))


def test_lost_responses_recover_the_saved_stop_and_due_time(world):
    record = permitted(world)
    lossy = LossyLaunches(world.store)
    lossy.armed = True
    with pytest.raises(ConnectionError):
        l.reschedule(lossy, world.job_id, due_at=FENCED + 600, at=FENCED + 1)
    assert l.reschedule(lossy, world.job_id, due_at=FENCED + 600, at=FENCED + 1)["due_at"] == FENCED + 600
    lossy.armed = True
    with pytest.raises(ConnectionError):
        confirm(world, inventory(record, ("r0", "terminated"), as_of=HORIZON), HORIZON, store=lossy)
    saved = world.record()
    # The retry carries a new inventory (a new provider lookup); it recovers the first stop.
    assert confirm(world, inventory(record, as_of=HORIZON + 30), HORIZON + 30, store=lossy) == saved
    assert saved["stop"]["checked_at"] == HORIZON


# Bounded create (fake provider, controlled clock).

def test_create_retries_the_same_name_only_while_unfenced_and_before_create_by(world):
    world.prepare()
    clock = Clock(PERMITTED)
    fake = provider(world, clock)
    fake.fail = ["unavailable", "lost"]
    out = s.create_resource(world.store, world.job_id, fake, launcher_id=LAUNCHER, clock=clock, timer=Timer())
    assert out == {"outcome": "existing", "attempts": 3, "provider_id": "r0"}  # lost reply, then the name
    assert fake.billing() == [("r0", PERMITTED, None)] and len([x for x in fake.calls if x[0] == "create"]) == 3
    assert all(call[2] == 30 for call in fake.calls)  # min(budget, create_by - now, 30)
    clock.t = CREATE_BY - 5
    fake.calls.clear()
    assert s.create_resource(world.store, world.job_id, fake, launcher_id=LAUNCHER, clock=clock,
                             timer=Timer())["outcome"] == "existing"
    assert fake.calls == [("create", world.ids["resource"], 5)]
    clock.t = CREATE_BY
    fake.calls.clear()
    assert s.create_resource(world.store, world.job_id, fake, launcher_id=LAUNCHER, clock=clock,
                             timer=Timer()) == {"outcome": "expired", "attempts": 0, "provider_id": None}
    clock.t = PERMITTED + 1
    l.fence(world.store, world.sid, "cancelled", at=PERMITTED + 1)
    assert s.create_resource(world.store, world.job_id, fake, launcher_id=LAUNCHER, clock=clock,
                             timer=Timer())["outcome"] == "fenced"
    assert fake.calls == []


def test_create_stops_retrying_once_a_fence_commits_between_attempts(world):
    world.prepare()
    clock = Clock(PERMITTED)

    class Fencing(ContractProvider):
        def create(self, request, *, timeout_sec):
            self.calls.append("create")
            l.fence(world.store, world.sid, "operator", at=PERMITTED)
            raise s.ProviderUnavailable()

    fencing = Fencing(clock, scope=SCOPE)
    assert s.create_resource(world.store, world.job_id, fencing, launcher_id=LAUNCHER, clock=clock,
                             timer=Timer()) == {"outcome": "fenced", "attempts": 1, "provider_id": None}
    assert fencing.calls == ["create"]


def test_create_budget_attempts_and_adapter_errors(world):
    world.prepare()
    clock = Clock(PERMITTED)
    fake = provider(world, clock)
    fake.fail = ["unavailable"] * 3
    assert s.create_resource(world.store, world.job_id, fake, launcher_id=LAUNCHER, clock=clock,
                             timer=Timer())["outcome"] == "unknown"
    assert s.create_resource(world.store, world.job_id, fake, launcher_id=LAUNCHER, clock=clock,
                             timer=Timer(step=30))["outcome"] == "unknown"  # no whole second left
    assert len(fake.calls) == 3 and fake.billing() == []
    for bad in (dict(attempts=0), dict(attempts=4), dict(attempts=True), dict(max_seconds=0),
                dict(max_seconds=61)):
        with pytest.raises(c.ContractError):
            s.create_resource(world.store, world.job_id, fake, launcher_id=LAUNCHER, clock=clock, **bad)

    class Mismatched(ContractProvider):
        def create(self, request, *, timeout_sec):
            return {**super().create(request, timeout_sec=timeout_sec), "name": "someone-else"}

    with pytest.raises(c.ContractError, match="another scope or name"):
        s.create_resource(world.store, world.job_id, Mismatched(clock, scope=SCOPE), launcher_id=LAUNCHER,
                          clock=clock, timer=Timer())

    class Broken(ContractProvider):
        def create(self, request, *, timeout_sec):
            raise RuntimeError("adapter bug")

    with pytest.raises(RuntimeError):  # only ProviderUnavailable is an expected failure
        s.create_resource(world.store, world.job_id, Broken(clock, scope=SCOPE), launcher_id=LAUNCHER,
                          clock=clock, timer=Timer())
    for reply in ({"outcome": "created", "id": None}, {"outcome": "maybe", "id": "r"}, {"outcome": "created"}):
        class Odd(ContractProvider):
            def create(self, request, *, timeout_sec, reply=reply):
                return {**{k: request[k] for k in SCOPE}, "name": request["name"], **reply}
        with pytest.raises(c.ContractError):
            s.create_resource(world.store, world.job_id, Odd(clock, scope=SCOPE), launcher_id=LAUNCHER,
                              clock=clock, timer=Timer())


# The contract, end to end through cleanup (fake provider).

def run(world, fake, at, *, now=None, timer=None, providers=None):
    providers = {(PROVIDER, "approved_host"): fake} if providers is None else providers
    return s.cleanup(world.store, world.job_id, providers, at=at, now=now or (lambda: at),
                     budget=s.Budget(30, timer or Timer()))


def test_a_create_racing_the_fence_is_stopped_then_confirmed_after_the_horizon(world):
    world.prepare()
    clock = Clock(PERMITTED)
    fake = provider(world, clock)
    world.permit()
    request = l.launch_request(world.store, world.job_id, launcher_id=LAUNCHER, now=PERMITTED + 1)
    l.fence(world.store, world.sid, "cancelled", at=PERMITTED + 2)  # the launcher's read is now stale
    clock.t = PERMITTED + 3
    assert fake.create(request, timeout_sec=5)["outcome"] == "created"  # lands before create_by: billed
    assert run(world, fake, PERMITTED + 2)["outcome"] == "pending_horizon"
    assert fake.running() == [] and fake.billing() == [("r0", PERMITTED + 3, PERMITTED + 3)]
    assert world.record()["due_at"] == PERMITTED + 2 + 60
    clock.t = HORIZON
    done = run(world, fake, HORIZON)
    assert done["outcome"] == "confirmed" and world.record()["stop"]["as_of"] == HORIZON
    # A late replay of the same request after the stop creates nothing (name retention, deadline).
    clock.t = CREATE_BY - 1
    assert fake.create(request, timeout_sec=5)["outcome"] == "existing"
    clock.t = CREATE_BY
    assert len(fake.billing()) == 1 and fake.running() == []


def test_queued_or_past_deadline_creates_are_refused_before_billing(world):
    world.prepare()
    world.permit()
    clock = Clock(PERMITTED + 1)
    request = l.launch_request(world.store, world.job_id, launcher_id=LAUNCHER, now=PERMITTED + 1)
    queued = provider(world, clock, delay=CREATE_BY - PERMITTED - 1)  # processed exactly at create_by
    assert queued.create(request, timeout_sec=5)["outcome"] == "refused" and queued.billing() == []
    clock.t = CREATE_BY + 10  # a retry sent after the deadline
    assert queued.create(request, timeout_sec=5)["outcome"] == "refused" and queued.billing() == []
    # Negative control: a provider without the deadline bills the late create, and inventory shows it.
    late = provider(world, clock, kind=NoDeadline)
    assert late.create(request, timeout_sec=5)["outcome"] == "created" and late.running() == ["r0"]
    l.fence(world.store, world.sid, "cancelled", at=CREATE_BY + 10)
    clock.t = HORIZON + 400
    assert run(world, late, HORIZON + 400)["outcome"] == "stopping"  # visible, so it is stopped, not proven


def test_delayed_visibility_and_a_provider_clock_behind_by_the_skew(world):
    world.prepare()
    world.permit()
    clock = Clock(CREATE_BY + 59)
    fake = provider(world, clock, offset=-60)
    request = l.launch_request(world.store, world.job_id, launcher_id=LAUNCHER, now=CREATE_BY - 1)
    assert fake.create(request, timeout_sec=1)["outcome"] == "created"  # provider time create_by - 1
    record = l.fence(world.store, world.sid, "finished", at=CREATE_BY + 59)
    # Before the horizon the late create is not yet visible: an empty, complete reply proves nothing.
    clock.t = CREATE_BY + 200
    early = fake.inventory(l.scope(record), timeout_sec=1)
    assert early["entries"] == [] and early["as_of"] == CREATE_BY + 140
    with pytest.raises(l.StopUnproven, match="horizon"):
        confirm(world, early, CREATE_BY + 200)
    clock.t = HORIZON  # provider as_of = H - 60: the create is visible and still running
    assert run(world, fake, HORIZON)["outcome"] == "stopping" and fake.running() == []
    assert fake.billing() == [("r0", CREATE_BY + 59, HORIZON)]  # board (UTC) seconds
    due = world.record()["due_at"]
    assert due == HORIZON + (HORIZON - CREATE_BY - 59) // 2
    # Every entry terminated but as_of (H - 30) precedes H: not yet proof.
    record = clone(world.record(), 500, due_at=HORIZON + 30)
    world.store.set(l.LAUNCHES, *record)
    clock.t = HORIZON + 30
    reply = {**fake.inventory(l.scope(world.record()), timeout_sec=1), "name": record[1]["authorization"]["resource_id"]}
    with pytest.raises(l.StopUnproven, match="horizon"):
        confirm(world, reply, HORIZON + 30, record[0])
    clock.t = due
    assert run(world, fake, due)["outcome"] == "confirmed"
    assert world.record()["stop"]["as_of"] == due - 60


def test_absolute_expiry_ends_billing_but_is_not_stop_proof_by_itself(world):
    world.prepare()
    world.permit()
    clock = Clock(PERMITTED)
    fake = provider(world, clock)
    s.create_resource(world.store, world.job_id, fake, launcher_id=LAUNCHER, clock=clock, timer=Timer())
    clock.t = VD
    fake.fail = ["unavailable"]  # the inventory errors at VD
    out = run(world, fake, VD)  # discovery fences at VD, then cannot prove the stop
    assert out["fenced"] and (out["outcome"], out["code"]) == ("unproven", "unavailable")
    assert world.record()["fence"]["reason"] == "expired" and world.record()["stop"] is None
    assert fake.billing() == [("r0", PERMITTED, None)]
    clock.t = VD + 60
    assert run(world, fake, VD + 60)["outcome"] == "confirmed"
    assert fake.billing() == [("r0", PERMITTED, VD)]  # absolute expiry ended billing at VD


def test_negative_controls_visibly_violate_the_contract(world):
    world.prepare()
    world.permit()
    clock = Clock(PERMITTED)
    request = l.launch_request(world.store, world.job_id, launcher_id=LAUNCHER, now=PERMITTED)
    reused = provider(world, clock, kind=ActiveNameOnly)
    reused.create(request, timeout_sec=1)
    reused.stop(l.scope(world.record()), timeout_sec=1)
    clock.t = PERMITTED + 100
    assert reused.create(request, timeout_sec=1)["outcome"] == "created"  # a second billable resource
    assert reused.running() == ["r1"]
    l.fence(world.store, world.sid, "cancelled", at=PERMITTED + 100)
    clock.t = HORIZON
    assert run(world, reused, HORIZON)["outcome"] == "stopping"  # listed, so stopped again, not proven
    # A lying adapter (complete, empty, while a resource bills) is NOT detectable: confirm_stop accepts
    # it. Safety rests on the reviewed contract and adapter, as documented.
    liar = provider(world, clock, kind=LyingInventory)
    liar.create({**request, "create_by": HORIZON + 1}, timeout_sec=1)
    clock.t = due = world.record()["due_at"]
    assert run(world, liar, due)["outcome"] == "confirmed" and liar.running() == ["r0"]


def test_cleanup_without_an_adapter_or_with_provider_failures_reschedules_honestly(world):
    permitted(world)
    clock = Clock(HORIZON)
    fake = provider(world, clock)
    blocked = run(world, fake, FENCED, providers={("other", "approved_host"): fake})
    assert (blocked["outcome"], blocked["code"], blocked["stop_requested"]) == ("blocked", "adapter_missing", None)
    assert fake.calls == [] and world.record()["due_at"] == FENCED + 60
    assert run(world, fake, FENCED)["outcome"] == "not_due"
    fake.fail = ["unavailable"]
    early = run(world, fake, FENCED + 60)
    assert (early["outcome"], early["stop_requested"]) == ("pending_horizon", False)
    assert world.record()["due_at"] == FENCED + 120
    for fault, code in ((["unavailable"], "unavailable"),):
        fake.fail = fault
        out = run(world, fake, HORIZON)
        assert (out["outcome"], out["code"]) == ("unproven", code)

    class Partial(ContractProvider):
        def inventory(self, scope, *, timeout_sec):
            return {**super().inventory(scope, timeout_sec=timeout_sec), "complete": False}

    out = run(world, Partial(clock, scope=SCOPE), world.record()["due_at"])
    assert (out["outcome"], out["code"]) == ("unproven", "incomplete") and world.record()["stop"] is None

    class Broken(ContractProvider):
        def inventory(self, scope, *, timeout_sec):
            raise KeyError("adapter bug")

    with pytest.raises(KeyError):
        run(world, Broken(clock, scope=SCOPE), world.record()["due_at"])
    assert world.record()["stop"] is None
    due = world.record()["due_at"]
    with pytest.raises(Conflict, match="backwards"):
        run(world, fake, due, now=lambda: due - 1)
    budget = run(world, fake, due, timer=Timer(step=30))
    assert budget["outcome"] == "time_limit" and world.record()["due_at"] == due


def test_cleanup_stops_compute_after_a_revocation_but_never_closes_the_job_lease(world):
    world.prepare()
    world.permit()
    clock = Clock(PERMITTED)
    fake = provider(world, clock)
    s.create_resource(world.store, world.job_id, fake, launcher_id=LAUNCHER, clock=clock, timer=Timer())
    lease = start(world, PERMITTED + 20, PERMITTED + 20, lease_sec=600)["lease"]
    flow.revoke_profile(world.store, world.profile_id, operator_id="operator-a", at=PERMITTED + 30)
    assert run(world, fake, PERMITTED + 30)["outcome"] == "pending_horizon" and fake.running() == []
    job = world.store.get(q.JOBS, world.job_id)
    assert job["status"] == "benchmark_running" and job["lease"]["id"] == lease["id"]
    assert w.renew(world.store, world.job_id, worker_id="worker", grant_id=world.grant(), lease_id=lease["id"],
                   at=PERMITTED + 40)["status"] == "benchmark_running"  # the lease is the job's concern


# Regressions from review: atomic expiry, the clock read after the record, UTC absolute expiry and the
# readback contract.

class Interleaved(Store):
    """Runs `hook` once, right after the first launch-record read: the caller's snapshot is then stale."""

    def __init__(self, inner, hook):
        self.inner, self.hook = inner, hook

    def get(self, collection, doc_id):
        doc = self.inner.get(collection, doc_id)
        if collection == l.LAUNCHES and self.hook is not None:
            hook, self.hook = self.hook, None
            hook()
        return doc

    def transact(self, collection, doc_id, fn):
        return self.inner.transact(collection, doc_id, fn)


def _cleanup(store, world, at, providers):
    return s.cleanup(store, world.job_id, providers, at=at, now=lambda: at, budget=s.Budget(30, Timer()))


def test_expiry_rechecks_the_due_time_so_a_permit_after_the_snapshot_is_never_fenced_early(world):
    world.prepare()  # unpermitted, due at S
    clock = Clock(S)
    fake = provider(world, clock)
    adapters = {(PROVIDER, "approved_host"): fake}

    def permit_and_start():
        world.permit()
        world.begin()

    # The reproduced case: no adapter; the snapshot says "unpermitted, due at S", the store says VD.
    out = _cleanup(Interleaved(world.store, permit_and_start), world, S, {})
    assert (out["outcome"], out["fenced"]) == ("not_due", False)
    record = world.record()
    assert record["fence"] is None and record["start"] is not None and record["due_at"] == VD
    assert _cleanup(world.store, world, S, adapters)["outcome"] == "not_due"
    assert fake.calls == []  # no provider stop of a running verification before VD
    clock.t = VD
    assert _cleanup(world.store, world, VD, adapters)["fenced"]
    assert world.record()["fence"] == {"reason": "expired", "at": VD, "permitted": True, "started": True}


def test_expiry_keeps_a_fence_another_path_committed_and_acts_on_it(world):
    world.prepare()
    fake = provider(world, Clock(S))

    def permit_then_cancel():
        world.permit()
        l.fence(world.store, world.sid, "cancelled", at=PERMITTED + 1)

    out = _cleanup(Interleaved(world.store, permit_then_cancel), world, S, {(PROVIDER, "approved_host"): fake})
    assert (out["outcome"], out["fenced"], out["stop_requested"]) == ("pending_horizon", False, True)
    assert world.record()["fence"]["reason"] == "cancelled" and [call[0] for call in fake.calls] == ["stop"]


def test_expire_transition_and_its_race_with_permit(world):
    with pytest.raises(Conflict):
        l.expire(world.store, world.job_id, at=S)
    template = world.prepare()["launch"]
    assert l.expire(world.store, world.job_id, at=S - 1) == template == world.stored()  # not due

    def check(n):
        job_id, record = clone(template, 600 + n)
        world.store.set(l.LAUNCHES, job_id, record)
        calls = [lambda: l.permit(world.store, job_id, launcher_id=LAUNCHER, at=S - 1),
                 lambda: l.expire(world.store, job_id, at=S)]
        if n % 2:
            calls.reverse()
        race(calls)
        final = l.read(world.store, job_id)
        if final["permit"] is not None:  # permit first: due moved to VD, never expired at S
            assert final["fence"] is None and final["due_at"] == VD
        else:
            assert final["fence"]["reason"] == "expired" and final["stop"]["evidence"] == "never_permitted"

    independent_rounds(check)
    tombstone = {"schema": 1, "kind": l.TOMBSTONE, "job_id": world.job_id}
    world.store.set(l.LAUNCHES, world.job_id, tombstone)
    assert l.expire(world.store, world.job_id, at=VD) == tombstone == world.stored()


class SlowRead(Store):
    """A launch-record read that lasts until board time `until`."""

    def __init__(self, inner, clock, until):
        self.inner, self.clock, self.until = inner, clock, until

    def get(self, collection, doc_id):
        doc = self.inner.get(collection, doc_id)
        if collection == l.LAUNCHES:
            self.clock.t = self.until
        return doc

    def transact(self, collection, doc_id, fn):
        return self.inner.transact(collection, doc_id, fn)


def test_create_reads_the_clock_after_the_record_so_a_slow_read_never_creates_late(world):
    world.prepare()
    clock = Clock(PERMITTED)
    fake = provider(world, clock)
    slow = SlowRead(world.store, clock, CREATE_BY)
    assert s.create_resource(slow, world.job_id, fake, launcher_id=LAUNCHER, clock=clock,
                             timer=Timer()) == {"outcome": "expired", "attempts": 0, "provider_id": None}
    assert fake.calls == [] and fake.billing() == []
    slow.until = clock.t = CREATE_BY - 1  # one second left after the read: the timeout says so
    assert s.create_resource(slow, world.job_id, fake, launcher_id=LAUNCHER, clock=clock,
                             timer=Timer())["outcome"] == "created"
    assert fake.calls == [("create", world.ids["resource"], 1)]


def test_absolute_expiry_ends_billing_by_vd_utc_whatever_the_provider_skew(world):
    world.prepare()
    world.permit()
    request = l.launch_request(world.store, world.job_id, launcher_id=LAUNCHER, now=PERMITTED)
    target = {**SCOPE, "name": request["name"]}
    for offset in (-60, 60):
        clock = Clock(PERMITTED)
        fake = provider(world, clock, offset=offset)
        assert fake.create(request, timeout_sec=1)["outcome"] == "created"
        clock.t = VD - 1
        assert fake.inventory(target, timeout_sec=1)["entries"][0]["state"] == "running"
        clock.t = VD
        reply = fake.inventory(target, timeout_sec=1)
        assert reply["entries"][0]["state"] == "terminated" and reply["as_of"] == VD + offset
        assert fake.billing() == [("r0", PERMITTED, VD)]  # board (UTC) seconds
    # Through cleanup with the provider clock behind: fenced at VD, proven by an as_of 60 s earlier.
    clock = Clock(PERMITTED)
    behind = provider(world, clock, offset=-60)
    behind.create(request, timeout_sec=1)
    clock.t = VD
    out = _cleanup(world.store, world, VD, {(PROVIDER, "approved_host"): behind})
    assert out["outcome"] == "confirmed" and world.record()["stop"]["as_of"] == VD - 60
    assert behind.billing() == [("r0", PERMITTED, VD)]
    # Negative control: expiring by a provider clock 60 s behind keeps billing past VD.
    late = provider(world, Clock(PERMITTED), kind=ProviderClockExpiry, offset=-60)
    late.create(request, timeout_sec=1)
    late.clock.t = VD
    assert late.inventory(target, timeout_sec=1)["entries"][0]["state"] == "running"
    late.clock.t = VD + 60
    late.inventory(target, timeout_sec=1)
    assert late.billing() == [("r0", PERMITTED, VD + 60)]  # visibly violates absolute_expiry


def test_a_short_window_create_at_or_past_absolute_expiry_is_refused_before_billing():
    """VD - S (30 s) shorter than a provider clock 60 s behind: provider time still precedes create_by
    = S while board (UTC) time has reached expires_at = VD. Synthetic request times; no store."""
    request = {**SCOPE, "name": "short-window", "create_by": S, "expires_at": S + 30}
    for board in (S + 30, S + 40):  # at and past VD; provider time S - 30 and S - 20 < create_by
        fake = ContractProvider(Clock(board), scope=SCOPE, offset=-60)
        assert fake.provider_time(board) < request["create_by"]
        assert fake.create(request, timeout_sec=1)["outcome"] == "refused" and fake.billing() == []
    fake = ContractProvider(Clock(S + 29), scope=SCOPE, offset=-60)  # one second before VD: accepted
    assert fake.create(request, timeout_sec=1)["outcome"] == "created"
    fake.clock.t = S + 30
    fake.stop({**SCOPE, "name": "short-window"}, timeout_sec=1)
    assert fake.billing() == [("r0", S + 29, S + 30)]  # ends by VD UTC
    # The explicit negative control still bills a create that starts after VD.
    late = NoDeadline(Clock(S + 40), scope=SCOPE, offset=-60)
    assert late.create(request, timeout_sec=1)["outcome"] == "created"
    assert late.billing()[0][1] == S + 40 > request["expires_at"]  # visibly violates the contract


def test_readback_after_a_stop_needs_no_profile_and_still_validates_its_arguments(world):
    record = permitted(world)
    first = confirm(world, inventory(record, ("r0", "terminated"), as_of=HORIZON), HORIZON)
    world.store.set(r.PROFILES, world.profile_id, {"corrupt": True})  # broken after the stop
    assert l.read(world.store, world.job_id) == first  # the readback path: no reply, no profile
    assert confirm(world, inventory(record, as_of=HORIZON + 7), HORIZON + 7) == first  # a valid retry
    for bad in (inventory(record, as_of=HORIZON, complete=False), inventory(record, as_of=HORIZON, name="x")):
        with pytest.raises(l.InventoryRefused):
            confirm(world, bad, HORIZON)
    with pytest.raises(c.ContractError):
        confirm(world, inventory(record, as_of=HORIZON), True)
    fake = provider(world, Clock(VD))
    assert _cleanup(world.store, world, VD, {(PROVIDER, "approved_host"): fake})["outcome"] == "done"
    assert fake.calls == []
    settled = flow.settle_verification(world.store, world.sid, world.ids["hold_id"], 5, at=VD)
    assert settled["stop_evidence"] == "stopped" and world.stored() == first
