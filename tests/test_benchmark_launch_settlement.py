"""Settlement with stop evidence derived from the launch record (execution-authorization.md step 4), on
SQLite and, in CI, Firestore. `budgets_v2.settle` and `completion_v2._settleable` are unchanged; these
tests show the wrapper adds a monotonic launch-record precondition and nothing else.
"""

import pytest

from gymhub.envtasks.benchmarks import (budgets_v2 as v, completion_v2 as w, contracts as c, launch_flow as flow,
                                        launch_stop as s, launches as l)
from gymhub.envtasks.benchmarks.editions import Conflict
from tests.benchmark_fake_provider import Clock, ContractProvider, Timer
from tests.test_benchmark_budgets_v2 import H
from tests.test_benchmark_completion_v2 import HELD, VD, report
from tests.test_benchmark_contracts import task  # noqa: F401
from tests.test_benchmark_firestore import backend  # noqa: F401
from tests.test_benchmark_launch_flow import cancel, start
from tests.test_benchmark_launch_stop import FENCED, HORIZON, SCOPE, confirm, inventory, permitted
from tests.test_benchmark_launches import LAUNCHER, LEASE, PERMITTED, PROVIDER, STARTED, WORKER, world  # noqa: F401


def settle(world, measured, at, hold_id=None):
    return flow.settle_verification(world.store, world.sid, hold_id or world.ids["hold_id"], measured, at=at)


def hold(world):
    return world.store.get(v.BUDGETS, world.sid)["holds"][world.ids["hold_id"]]


def test_no_stop_refuses_even_after_vd_and_a_later_proof_replaces_the_full_charge(world):
    record = permitted(world)
    with pytest.raises(flow.StopPending):
        settle(world, 1, FENCED + 1)
    v.teardown(world.store, world.sid, at=VD)  # absolute expiry: charged in full, still not stop proof
    assert (hold(world)["state"], hold(world)["charged"]) == ("expired", H)
    with pytest.raises(flow.StopPending):
        settle(world, 1, VD + 1)
    assert (hold(world)["state"], hold(world)["charged"]) == ("expired", H)
    confirm(world, inventory(record, ("r0", "terminated"), as_of=VD), VD + 2)
    settled = settle(world, 400_000, VD + 3)
    assert settled["stop_evidence"] == "stopped"
    assert (settled["hold"]["state"], settled["hold"]["charged"]) == ("settled", 400_000)
    assert settle(world, 400_000, VD + 4) == settled  # replay
    with pytest.raises(Conflict, match="different cost"):
        settle(world, 400_001, VD + 4)


def test_no_launch_record_refuses_and_wrong_holds_refuse(world):
    world.create()
    with pytest.raises(flow.StopPending, match="no launch record"):
        settle(world, 1, VD)
    assert hold(world)["state"] == "held"
    for other in ("0" * 64, "x"):
        with pytest.raises(c.ContractError) as caught:
            settle(world, 1, VD, hold_id=other)
        assert not isinstance(caught.value, Conflict)


def test_never_permitted_settles_as_never_launched_under_the_unchanged_early_rules(world):
    world.create()
    l.fence(world.store, world.sid, "cancelled", at=HELD + 1)
    with pytest.raises(Conflict, match="early verification settlement"):
        settle(world, None, HELD + 2)  # the job is still queued: it could still start under the old helpers
    w.cancel(world.store, world.job_id, at=HELD + 2)
    settled = settle(world, None, HELD + 3)
    assert settled["stop_evidence"] == "never_launched" and settled["hold"]["charged"] == H


def test_a_jobless_hold_settles_only_at_or_after_vd(world):
    v.hold_verification(world.store, world.sid, envelope_micro_usd=1, at=HELD)
    l.fence(world.store, world.sid, "cancelled", at=HELD + 1)
    with pytest.raises(Conflict, match="early verification settlement"):
        settle(world, 0, VD - 1)
    assert hold(world)["state"] == "held"
    assert settle(world, 0, VD)["hold"]["state"] == "settled"


def test_inventory_stop_settles_early_once_the_job_cannot_run_and_evidence_still_publishes(world):
    world.prepare()
    clock = Clock(PERMITTED)
    fake = ContractProvider(clock, scope=SCOPE)
    s.create_resource(world.store, world.job_id, fake, launcher_id=LAUNCHER, clock=clock, timer=Timer())
    running = start(world, STARTED, STARTED, lease_sec=VD - STARTED)["job"]
    w.accept(world.store, world.job_id, report(running), worker_id=WORKER, lease_id=LEASE, at=STARTED + 5)
    assert cancel(world, STARTED + 6)["stop_pending"] is True
    providers = {(PROVIDER, "approved_host"): fake}
    clock.t = STARTED + 6
    s.cleanup(world.store, world.job_id, providers, at=STARTED + 6, now=clock, budget=s.Budget(5, Timer()))
    with pytest.raises(flow.StopPending):
        settle(world, 100, STARTED + 7)
    clock.t = HORIZON
    out = s.cleanup(world.store, world.job_id, providers, at=HORIZON, now=clock, budget=s.Budget(5, Timer()))
    assert out["outcome"] == "confirmed"
    assert cancel(world, HORIZON)["stopped"] is True
    settled = settle(world, 100, HORIZON + 1)  # before VD: the finishing job can never run again
    assert settled["stop_evidence"] == "stopped" and settled["hold"]["charged"] == 100
    assert w.publish(world.store, world.job_id, at=HORIZON + 2)["status"] == "benchmark_done"


def test_a_tombstone_only_replays_an_already_settled_hold(world):
    record = permitted(world)
    tombstone = {"schema": 1, "kind": l.TOMBSTONE, "job_id": world.job_id}
    world.store.set(l.LAUNCHES, world.job_id, tombstone)
    with pytest.raises(Conflict, match="already settled"):
        settle(world, 1, VD - 1)  # held
    v.teardown(world.store, world.sid, at=VD)
    with pytest.raises(Conflict, match="already settled"):
        settle(world, 1, VD + 1)  # expired: a minimal tombstone never releases the full charge
    assert hold(world)["state"] == "expired"
    world.store.set(l.LAUNCHES, world.job_id, record)
    confirm(world, inventory(record, as_of=VD), VD + 1)
    settled = settle(world, 7, VD + 2)
    world.store.set(l.LAUNCHES, world.job_id, tombstone)
    assert settle(world, 7, VD + 3) == settled
    with pytest.raises(Conflict, match="different cost"):
        settle(world, 8, VD + 3)
