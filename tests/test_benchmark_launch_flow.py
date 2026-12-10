"""Arena launch ordering (execution-authorization.md tests 5-6, 9-10, 13) on SQLite and, in CI, Firestore.

Synthetic v2 sessions and a synthetic-contract profile (see tests/test_benchmark_launches.py). Nothing
here calls a provider, launches a verifier, stops a resource or settles from a launch record.
"""

import pytest

from gymhub.envtasks.benchmarks import (admission as a, budgets_v2 as v, completion as q, completion_v2 as w,
                                        contracts as c, launch_flow as flow, launches as l, pricing as p,
                                        pricing_registry as r, profile_controls as pc)
from gymhub.envtasks.benchmarks.editions import Conflict
from gymhub.store import Store
from tests.test_benchmark_budgets_v2 import H, Q, V
from tests.test_benchmark_completion_v2 import HELD, S, VD, report
from tests.test_benchmark_contracts import task  # noqa: F401
from tests.test_benchmark_firestore import backend  # noqa: F401
from tests.test_benchmark_launches import (ARTIFACT, IMAGES, LAUNCHER, LEASE, PERMITTED, STARTED, WORKER,  # noqa: F401
                                           LossyLaunches, World, candidate, descriptor, publish, world)


def clock(*times):
    """The board clock for one call: each read returns the next time."""
    return iter(times).__next__


def start(wd, *times, grant=None, worker=WORKER, lease=LEASE, lease_sec=30):
    return flow.start_verification(wd.store, wd.job_id, worker_id=worker, grant_id=grant or wd.grant(),
                                   lease_id=lease, clock=clock(*times), lease_sec=lease_sec)


def cancel(wd, at, reason="cancelled"):
    return flow.cancel_session(wd.store, wd.sid, reason, at=at)


def nothing_created(wd):
    return wd.store.get(q.JOBS, wd.job_id) is None and v.read(wd.store, wd.sid) is None


def other(wd, task, edition="window-two"):
    return World(wd.store, task, edition=edition)


class Pausing(Store):
    """Runs `hook` once, right before the first launch-record transaction: a pre-read that paused."""

    def __init__(self, inner, hook):
        self.inner, self.hook = inner, hook

    def get(self, collection, doc_id):
        return self.inner.get(collection, doc_id)

    def transact(self, collection, doc_id, fn):
        if collection == l.LAUNCHES and self.hook is not None:
            hook, self.hook = self.hook, None
            hook()
        return self.inner.transact(collection, doc_id, fn)


# The whole path, end to end.

def test_prepare_permit_request_start_and_cancel_in_order(world):
    prepared = world.prepare()
    assert prepared["envelope_micro_usd"] == 846_000
    ledger = v.read(world.store, world.sid)
    assert ledger["by_kind"]["verification"] == {"compute_micro_usd": 0, "held_micro_usd": H, "holds": 1}
    job = world.store.get(q.JOBS, world.job_id)
    assert (job["status"], job["grant"]["issued_at"], job["grant"]["destination_id"]) == (
        "benchmark_queued", HELD, "approved_host")
    assert pc.read_control(world.store, world.profile_id)["members"] == [world.job_id]
    world.permit()
    request = l.launch_request(world.store, world.job_id, launcher_id=LAUNCHER, now=PERMITTED + 1)
    assert request["name"] == world.ids["resource"] and request["image"].endswith(IMAGES[0])
    started = start(world, STARTED, STARTED + 1)
    assert started["lease"] == {"id": LEASE, "started_at": STARTED, "expires_at": STARTED + 30,
                                "run_deadline": STARTED + V}  # R = started_at + V
    assert started["launch"]["start"] == {"lease_id": LEASE, "started_at": STARTED}
    assert start(world, STARTED + 10, STARTED + 11)["lease"] == started["lease"]  # a lost response replays
    done = cancel(world, STARTED + 12)
    assert done == {"admission_closed": True, "stopped": False, "stop_pending": True, "budget_fenced": True,
                    "budget_error": None, "job": "benchmark_cleanup", "job_error": None, "lease_closed": True,
                    "fence": {"reason": "cancelled", "at": STARTED + 12, "permitted": True, "started": True}}
    with pytest.raises(Conflict):
        w.renew(world.store, world.job_id, worker_id=WORKER, grant_id=world.grant(), lease_id=LEASE, at=STARTED + 13)
    with pytest.raises(l.Fenced):
        start(world, STARTED + 13, STARTED + 13)
    assert cancel(world, STARTED + 20)["fence"]["at"] == STARTED + 12  # idempotent; the first fence stays


# prepare: E from stored records, before any hold; retries read back.

def test_prepare_derives_e_before_the_hold_and_refuses_mismatches_without_holding(world, monkeypatch):
    seen = []
    hold = v.hold_verification
    monkeypatch.setattr(v, "hold_verification", lambda *args, **kw: seen.append(kw) or hold(*args, **kw))
    mismatched = publish(world.store, candidate(images=IMAGES[:1]))
    late = publish(world.store, candidate(not_after=VD))
    closed = publish(world.store, candidate(epoch=2))
    pc.close_registration(world.store, closed, "retired", operator_id="board", at=1)
    for profile_id, error in ((mismatched, c.ContractError), (late, Conflict), (closed, pc.RegistrationClosed)):
        with pytest.raises(error):
            world.prepare(profile_id=profile_id)
        assert nothing_created(world) and seen == []
    world.prepare()
    profile = r.read_profile(world.store, world.profile_id)
    expected = p.reservation(profile, queue_sec=Q, verify_sec=V, grant_micro_usd=H)["envelope_micro_usd"]
    assert seen == [{"envelope_micro_usd": expected, "at": HELD}]


NO_CLEANUP = {"provision_sec": 120, "cleanup_sec": 0}


def test_vd_may_equal_not_after_when_cleanup_is_zero(world):
    profile_id = publish(world.store, candidate(not_after=VD, headroom=NO_CLEANUP))
    prepared = world.prepare(profile_id=profile_id)
    assert prepared["envelope_micro_usd"] == 300 * (120 + Q + V)
    assert prepared["launch"]["authorization"]["not_after"] == prepared["launch"]["authorization"]["deadline"] == VD
    world.permit()
    assert l.launch_request(world.store, world.job_id, launcher_id=LAUNCHER, now=PERMITTED)["expires_at"] == VD
    assert start(world, STARTED, STARTED)["lease"]["started_at"] == STARTED


def test_every_check_after_the_hold_is_refused_before_it(world, monkeypatch):
    """No profile, destination or control state that create/register/authorize refuses strands a hold."""
    odd = descriptor(destination_id="dst.a")  # valid for pricing, not a valid grant destination
    r.retain_deployment(world.store, odd)
    full = publish(world.store, candidate(epoch=5))
    world.store.set(pc.CONTROLS, full, {"schema": 1, "kind": pc.KIND, "profile_id": full, "closed": None,
                                        "members": [f"bj_{n:064x}" for n in range(pc.MAX_MEMBERS)]})
    refusals = {
        "vd-after-not-after": (publish(world.store, candidate(not_after=VD - 1, headroom=NO_CLEANUP)), "outlive"),
        "vd-plus-k-after-not-after": (publish(world.store, candidate(not_after=VD + 299)), "outlive"),
        "grant-destination": (publish(world.store, candidate(destination_id="dst.a",
                                                             deployment_digest=p.deployment_digest(odd))), "destination"),
        "full-control": (full, "full"),
    }
    held = []
    hold = v.hold_verification
    monkeypatch.setattr(v, "hold_verification", lambda *args, **kw: held.append(kw) or hold(*args, **kw))
    for name, (profile_id, message) in refusals.items():
        with pytest.raises(c.ContractError, match=message):
            world.prepare(profile_id=profile_id)
        assert held == [] and nothing_created(world) and world.stored() is None, name
    v.fence(world.store, world.sid, "cancelled", at=HELD)
    with pytest.raises(Conflict, match="fenced"):
        world.prepare()
    assert held == [] and world.store.get(q.JOBS, world.job_id) is None


def test_prepare_retries_read_back_and_never_hold_or_grant_twice(world, monkeypatch):
    lossy = LossyLaunches(world.store)
    lossy.armed = True
    with pytest.raises(ConnectionError):
        flow.prepare(lossy, world.seeded["ledger_id"], world.seeded["reservation_id"], world.profile_id,
                     worker_id=WORKER, artifact_ref=ARTIFACT, at=HELD)
    job, ledger = world.store.get(q.JOBS, world.job_id), world.store.get(v.BUDGETS, world.sid)
    calls = []
    monkeypatch.setattr(v, "hold_verification", lambda *args, **kw: calls.append(kw))
    recovered = world.prepare(at=S + 1)  # after S: the frozen authorization is read back, not re-decided
    assert recovered["launch"] == world.record() and recovered["launch"]["authorization"]["authorized_at"] == HELD
    assert calls == [] and world.store.get(q.JOBS, world.job_id) == job
    assert world.store.get(v.BUDGETS, world.sid) == ledger
    for change, message in ((dict(worker_id="other"), "worker"), (dict(artifact_ref="other"), "artifact"),
                            (dict(profile_id=publish(world.store, candidate(epoch=1))), "another profile")):
        with pytest.raises(Conflict, match=message):
            world.prepare(**change)


def test_prepare_resumes_a_partial_run_on_the_same_hold_and_job(world, monkeypatch):
    register = pc.register
    monkeypatch.setattr(pc, "register", lambda *args: (_ for _ in ()).throw(ConnectionError("crash")))
    with pytest.raises(ConnectionError):
        world.prepare()
    job = world.store.get(q.JOBS, world.job_id)
    monkeypatch.setattr(pc, "register", register)
    resumed = world.prepare(at=HELD + 5)
    assert world.store.get(q.JOBS, world.job_id) == job  # same grant, issued at HELD
    assert len(world.store.get(v.BUDGETS, world.sid)["holds"]) == 1
    assert resumed["launch"]["authorization"]["authorized_at"] == HELD + 5


# The start wrapper (test 9).

def test_start_refuses_a_wrong_worker_or_grant_without_consuming_the_start(world):
    world.prepare()
    world.permit()
    for change in (dict(grant="sha256:" + "0" * 64), dict(worker="intruder")):
        with pytest.raises(Conflict):
            start(world, STARTED, STARTED, **change)
        assert world.record()["start"] is None and world.store.get(q.JOBS, world.job_id)["lease"] is None
    started = start(world, STARTED, STARTED)
    for change in (dict(grant="sha256:" + "0" * 64), dict(worker="intruder"), dict(lease="other")):
        with pytest.raises(Conflict):  # the replay path refuses too, before reusing the decision
            start(world, STARTED + 1, STARTED + 1, **change)
    assert start(world, STARTED + 1, STARTED + 1)["lease"] == started["lease"]


def test_start_returns_a_lease_only_if_live_at_the_current_board_time(world, task):
    world.prepare()
    world.permit()
    start(world, STARTED, STARTED + 1)
    # The helper alone replays the historical start as live; the wrapper checks the current clock.
    assert w.start(world.store, world.job_id, worker_id=WORKER, grant_id=world.grant(), lease_id=LEASE,
                   at=STARTED)["status"] == "benchmark_running"
    with pytest.raises(Conflict, match="not live"):
        start(world, STARTED + 40, STARTED + 40)
    assert world.store.get(q.JOBS, world.job_id)["status"] == "benchmark_cleanup"
    # A response delayed past its lease between projection and the second clock read: no lease.
    late = other(world, task)
    late.prepare()
    late.permit()
    with pytest.raises(Conflict, match="not live"):
        start(late, STARTED, STARTED + 30)
    assert late.store.get(q.JOBS, late.job_id)["status"] == "benchmark_cleanup"
    # A clock that went backwards returns nothing and expires nothing; a later replay recovers.
    back = other(world, task, "window-three")
    back.prepare()
    back.permit()
    with pytest.raises(Conflict, match="backwards"):
        start(back, STARTED, STARTED - 1)
    assert back.store.get(q.JOBS, back.job_id)["status"] == "benchmark_running"
    assert start(back, STARTED + 5, STARTED + 6)["lease"]["started_at"] == STARTED


def test_a_fenced_cancelled_or_expired_start_is_never_projected(world, task):
    world.prepare()
    world.permit()
    world.begin()  # decided, then the response was lost; cancellation fences first
    report_ = cancel(world, STARTED + 1)
    assert report_["fence"]["started"] is True and report_["job"] == "benchmark_cancelled"
    with pytest.raises(l.Fenced):
        start(world, STARTED + 2, STARTED + 2)
    assert world.store.get(q.JOBS, world.job_id)["lease"] is None
    direct = other(world, task)  # the job is cancelled by job ID only; the projection refuses
    direct.prepare()
    direct.permit()
    direct.begin()
    w.cancel(direct.store, direct.job_id, at=STARTED + 1)
    with pytest.raises(Conflict, match="grant refused"):  # the job's cancel flag refuses the projection
        start(direct, STARTED + 2, STARTED + 2)
    assert direct.store.get(q.JOBS, direct.job_id)["lease"] is None
    expired = other(world, task, "window-three")
    expired.prepare()
    expired.permit()
    expired.begin()
    w.expire(expired.store, expired.job_id, at=S)
    with pytest.raises(Conflict):
        start(expired, S, S)
    assert expired.store.get(q.JOBS, expired.job_id)["status"] == "benchmark_cancelled"


# Cancellation and finish acknowledge exactly what their steps did.

def test_cancellation_reports_partial_cleanup_honestly(world, task):
    world.prepare()
    world.store.delete(a.INTENTS, world.sid)  # corrupt Arena context: the budget fence cannot run
    done = cancel(world, HELD + 1)
    assert (done["admission_closed"], done["stopped"], done["budget_fenced"], done["job"], done["lease_closed"]) == (
        True, True, False, "benchmark_cancelled", True)
    assert done["budget_error"] and done["fence"]["permitted"] is False
    early = other(world, task)
    early.prepare()
    failed = cancel(early, HELD - 1)  # the job's own clock check refuses; nothing claims lease closure
    assert (failed["admission_closed"], failed["budget_fenced"], failed["lease_closed"], failed["job"]) == (
        True, True, False, None)
    assert "predates grant" in failed["job_error"]
    assert cancel(early, HELD + 1)["lease_closed"] is True  # a retry finishes the cleanup
    absent = other(world, task, "window-three")
    nojob = cancel(absent, HELD)
    assert (nojob["job"], nojob["lease_closed"], nojob["stopped"]) == ("absent", True, True)
    with pytest.raises(l.Fenced):
        absent.prepare()
    with pytest.raises(c.ContractError):
        flow.cancel_session(world.store, world.sid, "finished", at=HELD)


def test_finish_fences_only_a_job_that_can_never_run_again_and_evidence_still_publishes(world):
    world.prepare()
    world.permit()
    running = start(world, STARTED, STARTED, lease_sec=V)["job"]
    with pytest.raises(Conflict, match="never execute"):
        flow.finish(world.store, world.sid, at=STARTED + 1)
    w.accept(world.store, world.job_id, report(running), worker_id=WORKER, lease_id=LEASE, at=15_000)
    with pytest.raises(Conflict):
        flow.finish(world.store, world.sid, at=15_000)  # finishing: publication still pending
    done = cancel(world, 15_000)  # accepted evidence stays publishable after every fence
    assert done["job"] == "benchmark_finishing" and done["stop_pending"] is True
    assert w.publish(world.store, world.job_id, at=VD + 1)["status"] == "benchmark_done"
    fenced = flow.finish(world.store, world.sid, at=VD + 2)
    assert fenced["fence"]["reason"] == "cancelled" and fenced["stop"] is None  # first fence wins


# Lease closure with an absent or stale job, and advisory staleness (test 10).

class Stale(Store):
    """Serves a budget-ledger snapshot taken before the fence (a stale create)."""

    def __init__(self, inner, collection, doc_id):
        self.inner, self.key, self.old = inner, (collection, doc_id), inner.get(collection, doc_id)

    def get(self, collection, doc_id):
        return self.old if (collection, doc_id) == self.key else self.inner.get(collection, doc_id)

    def transact(self, collection, doc_id, fn):
        return self.inner.transact(collection, doc_id, fn)


def test_a_job_created_from_a_stale_ledger_after_the_fence_never_gets_a_lease(world):
    v.hold_verification(world.store, world.sid, envelope_micro_usd=1, at=HELD)
    stale = Stale(world.store, v.BUDGETS, world.sid)
    assert cancel(world, HELD + 1)["job"] == "absent"
    w.create(stale, world.seeded["ledger_id"], world.seeded["reservation_id"], at=HELD + 2, authorization={
        "worker_id": WORKER, "destination_id": "approved_host", "deployment_digest": p.deployment_digest(descriptor()),
        "artifact_ref": ARTIFACT, "hold_id": world.ids["hold_id"], "expires_at": VD})
    assert world.store.get(q.JOBS, world.job_id)["status"] == "benchmark_queued"
    pc.register(world.store, world.profile_id, world.job_id)
    with pytest.raises(l.Fenced):
        l.authorize(stale, world.sid, world.profile_id, at=HELD + 3)
    with pytest.raises(Conflict):
        start(world, HELD + 4, HELD + 4, grant=world.grant())
    assert world.store.get(q.JOBS, world.job_id)["lease"] is None
    assert w.expire(world.store, world.job_id, at=S)["status"] == "benchmark_cancelled"


def test_advisory_reads_that_went_stale_are_closed_by_the_fence_committed_first(world):
    world.create()
    pc.register(world.store, world.profile_id, world.job_id)

    def cancel_and_settle():
        cancel(world, HELD + 1)
        v.settle(world.store, world.sid, world.ids["hold_id"], 0, stop_evidence="never_launched", at=HELD + 2)

    paused = Pausing(world.store, cancel_and_settle)
    with pytest.raises(l.Fenced):
        l.authorize(paused, world.sid, world.profile_id, at=HELD + 1)  # its pre-reads saw a queued job, live hold
    record = world.record()
    assert record["authorization"] is None and record["stop"]["evidence"] == "never_permitted"


# Profile revocation (test 6).

def test_revocation_closes_a_paused_authorize_and_reports_what_stays_pending(world, task):
    world.create()
    pc.register(world.store, world.profile_id, world.job_id)
    sweeps = []
    paused = Pausing(world.store, lambda: sweeps.append(
        flow.revoke_profile(world.store, world.profile_id, operator_id="operator-a", at=HELD)))
    with pytest.raises(l.Fenced):
        l.authorize(paused, world.sid, world.profile_id, at=HELD)
    assert sweeps == [{"profile_id": world.profile_id, "members": [world.job_id], "fenced": [world.job_id],
                       "bound_elsewhere": [], "started": [], "stop_pending": [], "errors": {},
                       "revocation_closed": True}]
    assert world.record()["session_id"] is None  # the ID-only placeholder
    newcomer = other(world, task)
    with pytest.raises(pc.RegistrationClosed):
        newcomer.prepare()
    assert nothing_created(newcomer)
    # A permit committed before revocation: fenced, permitted, stop pending; nothing decides later.
    second = publish(world.store, candidate(epoch=1))
    newcomer.prepare(profile_id=second)
    newcomer.permit()
    swept = flow.revoke_profile(world.store, second, operator_id="operator-a", at=PERMITTED + 1)
    assert (swept["fenced"], swept["stop_pending"], swept["started"], swept["revocation_closed"]) == (
        [newcomer.job_id], [newcomer.job_id], [], True)
    with pytest.raises(l.Fenced):
        newcomer.begin()
    with pytest.raises(l.Fenced):
        l.launch_request(world.store, newcomer.job_id, launcher_id=LAUNCHER, now=PERMITTED + 2)
    assert flow.revoke_profile(world.store, second, operator_id="x", at=VD)["fenced"] == [newcomer.job_id]
    # A member bound to another profile is untouched; a corrupt member is reported, not skipped silently.
    third = publish(world.store, candidate(epoch=3))
    bound = other(world, task, "window-three")
    bound.prepare(profile_id=third)
    fourth = publish(world.store, candidate(epoch=4))
    pc.register(world.store, fourth, bound.job_id)
    pc.register(world.store, fourth, newcomer.job_id)
    broken = q.job_id("bs_" + "5" * 64, None)
    pc.register(world.store, fourth, broken)
    world.store.set(l.LAUNCHES, broken, {"schema": 1, "kind": l.KIND, "job_id": broken})
    before = bound.record()
    swept = flow.revoke_profile(world.store, fourth, operator_id="operator-a", at=HELD + 1)
    # `bound` is unfenced under `third`; `newcomer` is already bound to (and fenced under) `second`.
    assert swept["bound_elsewhere"] == sorted([bound.job_id, newcomer.job_id]) and bound.record() == before
    assert bound.record()["fence"] is None and swept["fenced"] == []
    assert list(swept["errors"]) == [broken] and swept["revocation_closed"] is False


def test_a_nested_malformed_member_is_reported_typed_and_the_sweep_continues(world, task):
    world.prepare()
    second = other(world, task)
    second.prepare()
    second.permit()
    malformed = other(world, task, "window-three")
    absent = q.job_id("bs_" + "6" * 64, None)
    pc.register(world.store, world.profile_id, malformed.job_id)
    pc.register(world.store, world.profile_id, absent)
    corrupt = {**l.fence(world.store, malformed.sid, "cancelled", at=1), "authorization": []}
    world.store.set(l.LAUNCHES, malformed.job_id, corrupt)
    swept = flow.revoke_profile(world.store, world.profile_id, operator_id="operator-a", at=HELD + 50)
    assert swept["errors"] == {malformed.job_id: {"error": "ContractError", "detail": swept["errors"][
        malformed.job_id]["detail"]}} and "authorization" in swept["errors"][malformed.job_id]["detail"]
    assert swept["fenced"] == sorted([world.job_id, second.job_id, absent])
    assert swept["stop_pending"] == [second.job_id] and swept["revocation_closed"] is False
    assert malformed.stored() == corrupt  # never overwritten
    assert l.read(world.store, absent)["session_id"] is None
    for member in (world, second):
        assert member.record()["fence"]["reason"] == "profile_revoked"
        with pytest.raises(l.Fenced):
            member.begin()
    # Repaired by an operator, the restarted sweep closes revocation; earlier fences are unchanged.
    world.store.set(l.LAUNCHES, malformed.job_id, {**corrupt, "authorization": None})
    again = flow.revoke_profile(world.store, world.profile_id, operator_id="operator-b", at=HELD + 60)
    assert again["errors"] == {} and again["revocation_closed"] is True
    assert world.record()["fence"]["at"] == HELD + 50
