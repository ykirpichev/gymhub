"""Arena launch records (execution-authorization.md tests 4, 6-8, 12, 14) on SQLite and, in CI, Firestore.

Freeze and admission still refuse schema 2, so the session, receipt and edition come from the synthetic
v2 fixtures in tests/test_benchmark_budgets_v2.py. The profile names a synthetic provider whose contract
flags are explicit test fixtures; no real provider is claimed to meet the contract, nothing is
launched and no provider, credential or endpoint is used. Times follow example A: receipt 13 599,
S = 14 199, VD = 15 999; the hold, job and authorization at 13 700.
"""

import copy

import pytest

from gymhub.envtasks.benchmarks import (budgets_v2 as v, completion as q, completion_v2 as w, contracts as c,
                                        launch_flow as flow, launches as l, pricing as p,
                                        pricing_registry as r, profile_controls as pc)
from gymhub.envtasks.benchmarks.editions import Conflict
from gymhub.store import Store
from tests.test_benchmark_budgets_v2 import H, Q, receive, seed
from tests.test_benchmark_completion_v2 import HELD, RECEIVED, S, V, VD
from tests.test_benchmark_contracts import task  # noqa: F401
from tests.test_benchmark_firestore import backend  # noqa: F401
from tests.test_benchmark_pricing import plan, source
from tests.test_benchmark_pricing_registry import independent_rounds, race
from tests.test_benchmark_profile_controls import Probe

PROVIDER = "synthetic-contract"
WORKER, ARTIFACT, LAUNCHER, LEASE = "worker", "scoped_blob", "launcher", "lease"
IMAGES = ["sha256:" + "b" * 64, "sha256:" + "d" * 64]  # the task fixture's verifier and workspace images
K = 300
PERMITTED, STARTED = HELD + 10, HELD + 20


def descriptor(**change):
    return {"schema": 1, "kind": "benchmark_deployment", "provider": PROVIDER, "destination_id": "approved_host",
            "adapter": {"name": "synthetic-launcher", "artifact_digest": "sha256:" + "e" * 64},
            "task_units": {"memory_mb": "MB", "storage_mb": "MB"}, **change}


def candidate(**change):
    return {**plan(), "provider": PROVIDER, "destination_id": "approved_host",
            "deployment_digest": p.deployment_digest(descriptor()), "images": IMAGES, "valid_from": 0,
            "not_after": 100_000, **change}


def contract(**change):
    return {**plan()["contract"], **change}


def publish(store, value=None):
    value = candidate() if value is None else value
    r.retain_deployment(store, descriptor())
    for body in (b"price", b"contract"):
        r.retain_evidence(store, {**source(body), "provider": PROVIDER}, at=90)
    ids = [p.approval_id(r.record_approval(store, value, principal_id=who, at=at))
           for who, at in (("operator-a", 100), ("operator-b", 101))]
    return p.profile_id(r.publish_profile(store, value, ids, at=120))


class World:
    """One synthetic v2 session with an accepted receipt and a published synthetic-contract profile."""

    def __init__(self, store, task, **seeding):
        self.store, self.seeded = store, seed(store, task, **seeding)
        receive(store, self.seeded, RECEIVED)
        self.sid = self.seeded["sid"]
        self.ids = v.verification_identity(self.sid)
        self.job_id = self.ids["job_id"]
        self.profile_id = publish(store)

    def prepare(self, *, at=HELD, profile_id=None, **change):
        return flow.prepare(self.store, self.seeded["ledger_id"], self.seeded["reservation_id"],
                            profile_id or self.profile_id, **{"worker_id": WORKER, "artifact_ref": ARTIFACT,
                                                              "at": at, **change})

    def create(self, *, at=HELD, hold_at=None, **change):
        """Hold and job without the launch path (what a stale or partial caller could leave)."""
        v.hold_verification(self.store, self.sid, envelope_micro_usd=1, at=at if hold_at is None else hold_at)
        return w.create(self.store, self.seeded["ledger_id"], self.seeded["reservation_id"], at=at, authorization={
            "worker_id": WORKER, "destination_id": "approved_host", "deployment_digest": p.deployment_digest(descriptor()),
            "artifact_ref": ARTIFACT, "hold_id": self.ids["hold_id"], "expires_at": VD, **change})

    def grant(self):
        return self.store.get(q.JOBS, self.job_id)["grant"]["id"]

    def permit(self, *, at=PERMITTED, launcher=LAUNCHER, store=None):
        return l.permit(store or self.store, self.job_id, launcher_id=launcher, at=at)

    def begin(self, *, at=STARTED, lease=LEASE, worker=WORKER, grant=None, store=None):
        return l.begin(store or self.store, self.job_id, worker_id=worker, grant_id=grant or self.grant(),
                       lease_id=lease, at=at)

    def record(self):
        return l.read(self.store, self.job_id)

    def stored(self):
        return self.store.get(l.LAUNCHES, self.job_id)


@pytest.fixture
def world(backend, task):
    return World(backend, task)


def session(n):
    return f"bs_{n:064x}"


def clone(record, n, **change):
    """The same authorization for another (synthetic) session: launch callbacks read only this document."""
    ids = v.verification_identity(session(n))
    value = {**copy.deepcopy(record), "job_id": ids["job_id"], "session_id": session(n), **change}
    if value["authorization"] is not None:
        value["authorization"].update(hold_id=ids["hold_id"], resource_id=ids["resource"])
    return ids["job_id"], l.launch(value, ids["job_id"])


# Authorization (test 4): the stored profile decides E and the frozen request.

def test_authorize_freezes_the_profile_terms_and_replays_with_the_current_fence(world, task):
    prepared = world.prepare()
    record = prepared["launch"]
    profile = r.read_profile(world.store, world.profile_id)
    reserve = p.reservation(profile, queue_sec=Q, verify_sec=V, grant_micro_usd=H)
    assert prepared["envelope_micro_usd"] == reserve["envelope_micro_usd"] == 300 * (120 + Q + V + K) == 846_000
    manifest = copy.deepcopy(task)
    manifest["environment"]["limits"]["verify_sec"] = V
    job = world.store.get(q.JOBS, world.job_id)
    assert record == {
        "schema": 1, "kind": l.KIND, "job_id": world.job_id, "session_id": world.sid, "profile_id": world.profile_id,
        "authorization": {
            "grant_id": job["grant"]["id"], "window_id": job["binding"]["window"]["window_id"], "start_by": S,
            "deadline": VD, "hold_id": world.ids["hold_id"], "resource_id": world.ids["resource"], "worker_id": WORKER,
            "destination_id": "approved_host", "deployment_digest": p.deployment_digest(descriptor()),
            "profile_id": world.profile_id, "envelope_micro_usd": 846_000, "not_after": 100_000,
            "create_deadline_sec": 60 + 300, "authorized_at": HELD,
            "spec": p.match_task(profile, manifest, descriptor())},
        "permit": None, "start": None, "fence": None, "stop": None, "due_at": S}
    assert record["authorization"]["spec"]["memory_mib"] == 16384  # the priced shape, not the task's 3907 MiB
    # A delivery retry after S makes no advisory read and returns the saved record; a fence shows.
    assert l.authorize(world.store, world.sid, world.profile_id, at=S + 5) == record
    fenced = l.fence(world.store, world.sid, "cancelled", at=HELD + 1)
    assert l.authorize(world.store, world.sid, world.profile_id, at=VD + 1) == fenced
    assert fenced["authorization"] == record["authorization"] and fenced["fence"]["reason"] == "cancelled"
    other = publish(world.store, candidate(epoch=1))
    with pytest.raises(Conflict, match="another profile"):
        l.authorize(world.store, world.sid, other, at=HELD + 2)
    assert world.record() == fenced


def _registered(world, value=None, *, at=HELD, create=None):
    profile_id = world.profile_id if value is None else publish(world.store, value)
    (create or world.create)()
    pc.register(world.store, profile_id, world.job_id)
    return lambda: l.authorize(world.store, world.sid, profile_id, at=at)


AUTHORIZE_REFUSALS = {
    "unregistered": (lambda wd: (wd.create(), lambda: l.authorize(wd.store, wd.sid, wd.profile_id, at=HELD))[1],
                     Conflict, "registered"),
    "closed-control": (lambda wd: (_registered(wd), pc.close_registration(
        wd.store, wd.profile_id, "revoked", operator_id="op", at=HELD))[0], Conflict, "registered"),
    "contract-flag": (lambda wd: _registered(wd, candidate(contract=contract(inventory_by_name=False))),
                      c.ContractError, "contract"),
    "not-yet-valid": (lambda wd: _registered(wd, candidate(valid_from=HELD + 1)), Conflict, "not valid"),
    "outlives-profile": (lambda wd: _registered(wd, candidate(not_after=VD + K - 1)), Conflict, "outlive"),
    "envelope-over-h": (lambda wd: _registered(wd, candidate(price={**plan()["price"], "unit_micro_usd": 400})),
                        c.ContractError, "envelope"),
    "image": (lambda wd: _registered(wd, candidate(images=IMAGES[:1])), c.ContractError, "image"),
    "missing-descriptor": (lambda wd: _registered(wd, candidate(
        deployment_digest=p.deployment_digest(descriptor(task_units={"memory_mb": "MiB", "storage_mb": "MB"})))),
        c.ContractError, "missing"),
    "grant-destination": (lambda wd: _registered(wd, create=lambda: wd.create(destination_id="other_host")),
                          c.ContractError, "grant"),
    "before-grant": (lambda wd: _registered(wd, at=HELD - 1, create=lambda: wd.create(hold_at=HELD - 50)),
                     Conflict, "follow the grant"),
    "at-s": (lambda wd: _registered(wd, at=S), Conflict, "precede S"),
    "job-cancelled": (lambda wd: (_registered(wd), w.cancel(wd.store, wd.job_id, at=HELD))[0], Conflict, "queued"),
}


@pytest.mark.parametrize("name", sorted(AUTHORIZE_REFUSALS))
def test_authorize_refusals_write_no_launch_record(world, name):
    setup, error, message = AUTHORIZE_REFUSALS[name]
    call = setup(world)
    with pytest.raises(error, match=message):
        call()
    assert world.stored() is None


def test_not_after_exactly_vd_plus_cleanup_is_accepted(world):
    assert _registered(world, candidate(not_after=VD + K))()["authorization"]["not_after"] == VD + K


# One permit, one start (test 7): single decisions, bounded and never backdated.

def test_permit_is_single_bounded_and_never_backdated(world):
    record = world.prepare()["launch"]
    for at, error in ((HELD - 1, "precedes"), (S, "passed"), ("x", "integer"), (True, "integer")):
        with pytest.raises(c.ContractError, match=error):
            world.permit(at=at)
    assert world.record() == record
    permitted = world.permit()
    assert permitted["permit"] == {"launcher_id": LAUNCHER, "issued_at": PERMITTED, "create_by": PERMITTED + 300}
    assert permitted["due_at"] == VD
    assert world.permit(at=S + 100) == permitted  # a lost response: same launcher replays
    with pytest.raises(Conflict, match="another launcher"):
        world.permit(launcher="other")
    fenced = l.fence(world.store, world.sid, "cancelled", at=PERMITTED + 1)
    assert world.permit(at=PERMITTED + 2) == fenced and fenced["fence"]["permitted"] is True
    # create_by never passes S.
    late_id, late = clone(record, 1)
    world.store.set(l.LAUNCHES, late_id, late)
    assert l.permit(world.store, late_id, launcher_id=LAUNCHER, at=S - 10)["permit"]["create_by"] == S


def test_begin_checks_worker_and_grant_before_deciding(world):
    world.prepare()
    with pytest.raises(Conflict, match="permit"):
        world.begin()
    world.permit()
    for change, message in ((dict(worker="intruder"), "worker"), (dict(grant="sha256:" + "0" * 64), "grant"),
                            (dict(at=PERMITTED - 1), "precedes the permit"), (dict(at=S), "passed")):
        with pytest.raises(Conflict, match=message):
            world.begin(**change)
    assert world.record()["start"] is None  # nothing consumed the single start decision
    started = world.begin()
    assert started["start"] == {"lease_id": LEASE, "started_at": STARTED}
    assert world.begin(at=VD + 10) == started  # replay
    for change in (dict(lease="other"), dict(worker="intruder")):
        with pytest.raises(Conflict):
            world.begin(**change)
    fenced = l.fence(world.store, world.sid, "worker_revoked", at=STARTED + 1)
    assert fenced["fence"] == {"reason": "worker_revoked", "at": STARTED + 1, "permitted": True, "started": True}
    assert world.begin() == fenced  # recovery returns the fence; the wrapper refuses to project it


# Fence, revocation placeholders and bindings.

def test_fence_records_what_it_closed_over_and_the_first_fence_wins(world):
    nothing = l.fence(world.store, session(7), "account_deleted", at=5)
    assert nothing == {"schema": 1, "kind": l.KIND, "job_id": q.job_id(session(7), None), "session_id": session(7),
                       "profile_id": None, "authorization": None, "permit": None, "start": None,
                       "fence": {"reason": "account_deleted", "at": 5, "permitted": False, "started": False},
                       "stop": {"evidence": "never_permitted", "checked_at": 5, "as_of": None, "inventory_digest": None},
                       "due_at": None}
    assert l.fence(world.store, session(7), "cancelled", at=1) == nothing
    record = world.prepare()["launch"]
    unpermitted = l.fence(world.store, world.sid, "expired", at=S)
    assert (unpermitted["fence"]["permitted"], unpermitted["stop"]["evidence"], unpermitted["due_at"]) == (
        False, "never_permitted", None)
    assert unpermitted["authorization"] == record["authorization"]
    for call in (lambda: world.permit(), lambda: world.begin()):
        with pytest.raises(l.Fenced):
            call()
    job_id, permitted = clone(record, 8)
    permitted["permit"] = {"launcher_id": LAUNCHER, "issued_at": PERMITTED, "create_by": PERMITTED + 300}
    permitted["due_at"] = VD
    world.store.set(l.LAUNCHES, job_id, permitted)
    stopped = l.fence(world.store, session(8), "operator", at=PERMITTED - 5)  # an older board clock
    assert stopped["fence"]["permitted"] is True and stopped["stop"] is None and stopped["due_at"] == PERMITTED - 5


def test_revoke_fence_binds_once_and_fills_the_session_later(world, task):
    profile_id, other = world.profile_id, publish(world.store, candidate(epoch=1))
    placeholder = l.revoke_fence(world.store, world.job_id, profile_id, at=HELD - 5)
    assert (placeholder["session_id"], placeholder["profile_id"], placeholder["fence"]["reason"],
            placeholder["stop"]["evidence"]) == (None, profile_id, "profile_revoked", "never_permitted")
    with pytest.raises(l.Fenced):
        world.prepare()  # refused before any hold or job
    assert world.store.get(q.JOBS, world.job_id) is None and v.read(world.store, world.sid) is None
    assert l.revoke_fence(world.store, world.job_id, other, at=HELD) == placeholder
    filled = l.fence(world.store, world.sid, "cancelled", at=HELD)
    assert filled == {**placeholder, "session_id": world.sid}
    assert l.fence(world.store, world.sid, "operator", at=HELD + 1) == filled
    # An unfenced record bound to another profile is never touched by this profile's sweep.
    template = World(world.store, task, edition="window-two").prepare()["launch"]
    job_id, bound = clone(template, 9)
    bound = l.launch({**bound, "profile_id": other, "authorization": {**bound["authorization"], "profile_id": other}},
                     job_id)
    world.store.set(l.LAUNCHES, job_id, bound)
    assert l.revoke_fence(world.store, job_id, profile_id, at=HELD) == bound == l.read(world.store, job_id)
    revoked = l.revoke_fence(world.store, job_id, other, at=HELD)
    assert revoked["fence"]["reason"] == "profile_revoked" and revoked["profile_id"] == other


# Stored data: strict validation, corruption, tombstones.

def corrupt(record):
    auth, permit = record["authorization"], record["permit"]
    fence = {"reason": "cancelled", "at": STARTED + 1, "permitted": True, "started": True}
    return [
        {**record, "extra": 1}, {**record, "schema": True}, {**record, "kind": "other"},
        {**record, "job_id": q.job_id(session(3), None)}, {**record, "session_id": session(3)},
        {**record, "session_id": None}, {**record, "profile_id": "pp_" + "f" * 64},
        {**record, "authorization": {**auth, "extra": 1}}, {**record, "authorization": {**auth, "hold_id": "f" * 64}},
        {**record, "authorization": {**auth, "authorized_at": S}},
        {**record, "authorization": {**auth, "spec": {**auth["spec"], "gpu": {"model": "x", "count": 1}}}},
        {**record, "authorization": {**auth, "spec": {**auth["spec"], "destination_id": "elsewhere"}}},
        {**record, "authorization": {**auth, "envelope_micro_usd": 1.0}},
        {**record, "permit": {**permit, "issued_at": HELD - 1}},
        {**record, "permit": {**permit, "create_by": permit["create_by"] + 1}},
        {**record, "permit": {**permit, "create_by": True}}, {**record, "permit": {**permit, "create_by": "x"}},
        {**record, "authorization": []}, {**record, "authorization": {}},
        {**record, "authorization": {k: x for k, x in auth.items() if k != "profile_id"}},
        {**record, "authorization": {**auth, "spec": []}}, {**record, "permit": []}, {**record, "start": "x"},
        {**record, "fence": []}, {**record, "fence": fence, "stop": []},
        {**record, "start": {"lease_id": LEASE, "started_at": PERMITTED - 1}},
        {**record, "permit": None},  # a start without its permit
        {**record, "fence": {**fence, "started": False}}, {**record, "fence": {**fence, "permitted": 1}},
        {**record, "fence": {**fence, "reason": "other"}},
        {**record, "fence": fence, "due_at": fence["at"] - 1},
        {**record, "fence": fence, "stop": {"evidence": "inventory_complete", "checked_at": 1, "as_of": 1,
                                            "inventory_digest": "sha256:" + "0" * 64}},
        {**record, "fence": fence, "stop": {"evidence": "never_permitted", "checked_at": fence["at"], "as_of": None,
                                            "inventory_digest": None}},
        {**record, "due_at": S}, {**record, "due_at": True}, {**record, "due_at": None},
        {"schema": 1, "kind": l.TOMBSTONE, "job_id": record["job_id"], "session_id": record["session_id"]},
        {"schema": 1, "kind": l.TOMBSTONE, "job_id": q.job_id(session(3), None)},
        {**record, "fence": None, "authorization": None, "permit": None, "start": None, "due_at": None},
    ]


def test_corrupt_records_refuse_every_transition_without_overwrite(world):
    world.prepare()
    world.permit()
    record = world.begin()
    calls = (lambda: world.record(), lambda: world.permit(), lambda: world.begin(),
             lambda: l.fence(world.store, world.sid, "cancelled", at=VD),
             lambda: l.revoke_fence(world.store, world.job_id, world.profile_id, at=VD),
             lambda: l.authorize(world.store, world.sid, world.profile_id, at=HELD),
             lambda: l.launch_request(world.store, world.job_id, launcher_id=LAUNCHER, now=PERMITTED))
    for existing in corrupt(record):
        world.store.set(l.LAUNCHES, world.job_id, existing)
        for call in calls:
            with pytest.raises(c.ContractError) as caught:
                call()
            assert not isinstance(caught.value, (Conflict, l.Fenced)), (existing, caught.value)
        assert world.stored() == existing


def test_nested_shapes_and_bool_times_on_a_fenced_record_refuse_typed_without_overwrite(world):
    placeholder = l.fence(world.store, world.sid, "cancelled", at=1)  # stop.checked_at == 1 == True
    stop = placeholder["stop"]
    assert stop == {"evidence": "never_permitted", "checked_at": 1, "as_of": None, "inventory_digest": None}
    fence = placeholder["fence"]
    variants = [
        {"stop": {**stop, "checked_at": True}}, {"stop": {**stop, "as_of": False}}, {"stop": {**stop, "as_of": 0}},
        {"stop": {**stop, "as_of": 1}}, {"stop": {**stop, "inventory_digest": False}},
        {"stop": {**stop, "inventory_digest": ""}}, {"stop": {**stop, "evidence": True}},
        {"stop": {**stop, "evidence": ["never_permitted"]}}, {"stop": {**stop, "extra": None}},
        {"stop": {k: x for k, x in stop.items() if k != "as_of"}}, {"stop": []}, {"stop": "never_permitted"},
        {"stop": {**stop, "checked_at": 2}}, {"fence": {**fence, "at": True}}, {"fence": {**fence, "permitted": 0}},
        {"fence": {**fence, "reason": ["cancelled"]}}, {"due_at": False},
        {"authorization": []}, {"authorization": {}}, {"authorization": "x"}, {"permit": []}, {"start": []},
    ]
    calls = (lambda: world.record(), lambda: world.permit(), lambda: world.begin(grant="sha256:" + "0" * 64),
             lambda: l.fence(world.store, world.sid, "operator", at=2),
             lambda: l.revoke_fence(world.store, world.job_id, world.profile_id, at=2),
             lambda: l.authorize(world.store, world.sid, world.profile_id, at=HELD),
             lambda: l.launch_request(world.store, world.job_id, launcher_id=LAUNCHER, now=2),
             lambda: l.request(world.store.get(l.LAUNCHES, world.job_id), launcher_id=LAUNCHER, now=2))
    for change in variants:
        existing = {**placeholder, **change}
        world.store.set(l.LAUNCHES, world.job_id, existing)
        for call in calls:
            with pytest.raises(c.ContractError) as caught:
                call()
            assert not isinstance(caught.value, Conflict), (change, caught.value)
        assert world.stored() == existing, change
    world.store.set(l.LAUNCHES, world.job_id, placeholder)
    assert world.record() == placeholder  # the genuine record still reads


def test_tombstones_refuse_live_transitions_and_are_never_rewritten(world):
    world.prepare()
    tombstone = {"schema": 1, "kind": l.TOMBSTONE, "job_id": world.job_id}
    world.store.set(l.LAUNCHES, world.job_id, tombstone)
    for call in (lambda: world.permit(), lambda: world.begin(),
                 lambda: l.authorize(world.store, world.sid, world.profile_id, at=HELD),
                 lambda: world.prepare(),
                 lambda: l.launch_request(world.store, world.job_id, launcher_id=LAUNCHER, now=PERMITTED)):
        with pytest.raises(l.Fenced):
            call()
    assert l.fence(world.store, world.sid, "cancelled", at=HELD) == tombstone
    assert l.revoke_fence(world.store, world.job_id, world.profile_id, at=HELD) == tombstone
    assert world.record() == tombstone == world.stored()


# The provider request is built from the record alone.

def test_launch_request_is_built_only_from_an_unfenced_permit(world):
    record = world.prepare()["launch"]
    with pytest.raises(Conflict, match="no permit"):
        l.launch_request(world.store, world.job_id, launcher_id=LAUNCHER, now=PERMITTED)
    world.permit()
    create_by = PERMITTED + 300
    built = l.launch_request(world.store, world.job_id, launcher_id=LAUNCHER, now=create_by - 1)
    assert built == {"name": world.ids["resource"], "create_by": create_by, "expires_at": VD,
                     **record["authorization"]["spec"]}
    for launcher, now, message in ((LAUNCHER, create_by, "deadline"), (LAUNCHER, PERMITTED - 1, "precedes"),
                                   ("other", PERMITTED, "no permit")):
        with pytest.raises(Conflict, match=message):
            l.launch_request(world.store, world.job_id, launcher_id=launcher, now=now)
    l.fence(world.store, world.sid, "cancelled", at=PERMITTED + 1)
    with pytest.raises(l.Fenced):
        l.launch_request(world.store, world.job_id, launcher_id=LAUNCHER, now=PERMITTED + 2)
    with pytest.raises(l.Fenced):
        l.request(None, launcher_id=LAUNCHER, now=PERMITTED)


# Concurrency (test 8): fence vs permit and fence vs begin have one order on each store.

def test_fence_permit_and_fence_begin_races_have_one_order(world):
    template = world.prepare()["launch"]
    grant = template["authorization"]["grant_id"]

    def check(n):
        job_id, record = clone(template, 100 + n)
        permitted = n % 2 == 1
        if permitted:
            record = {**record, "due_at": VD,
                      "permit": {"launcher_id": LAUNCHER, "issued_at": PERMITTED, "create_by": PERMITTED + 300}}
        world.store.set(l.LAUNCHES, job_id, record)
        decide = (lambda: l.begin(world.store, job_id, worker_id=WORKER, grant_id=grant, lease_id=LEASE,
                                  at=STARTED)) if permitted else (
            lambda: l.permit(world.store, job_id, launcher_id=LAUNCHER, at=PERMITTED))
        calls = [decide, lambda: l.fence(world.store, session(100 + n), "cancelled", at=STARTED + 1)]
        if n % 4 >= 2:
            calls.reverse()
        outcomes = race(calls)
        final = l.read(world.store, job_id)
        decided = outcomes[calls.index(decide)]
        won = isinstance(decided, dict) and decided["fence"] is None
        assert won or isinstance(decided, l.Fenced), decided
        key = "started" if permitted else "permitted"
        assert final["fence"][key] is won
        assert (final["start"] if permitted else final["permit"]) is not None if won else True
        assert final["fence"]["permitted"] is (final["permit"] is not None)
        assert (final["stop"] is None) is final["fence"]["permitted"]

    independent_rounds(check)


# Purity (test 14) and lost responses.

def test_callbacks_are_pure_and_read_only_their_document(world):
    world.create()
    pc.register(world.store, world.profile_id, world.job_id)
    probe = Probe(world.store)
    record = l.authorize(probe, world.sid, world.profile_id, at=HELD)
    assert l.authorize(probe, world.sid, world.profile_id, at=HELD + 1) == record
    world.permit(store=probe)
    world.begin(store=probe)
    l.fence(probe, world.sid, "cancelled", at=STARTED + 1)
    l.revoke_fence(probe, world.job_id, world.profile_id, at=STARTED + 2)
    l.revoke_fence(probe, q.job_id(session(4), None), world.profile_id, at=1)
    assert len(probe.callbacks) == 7


class LossyLaunches(Store):
    """Commits a launch-record transaction, then loses its response while `armed`."""

    def __init__(self, inner):
        self.inner, self.armed = inner, False

    def get(self, collection, doc_id):
        return self.inner.get(collection, doc_id)

    def transact(self, collection, doc_id, fn):
        written = self.inner.transact(collection, doc_id, fn)
        if collection == l.LAUNCHES and self.armed:
            self.armed = False
            raise ConnectionError("response lost after commit")
        return written


def test_lost_responses_recover_by_replay_without_new_decisions(world):
    world.create()
    pc.register(world.store, world.profile_id, world.job_id)
    lossy = LossyLaunches(world.store)
    steps = [(lambda: l.authorize(lossy, world.sid, world.profile_id, at=HELD),
              lambda: l.authorize(lossy, world.sid, world.profile_id, at=S + 1), ("authorization", "authorized_at"), HELD),
             (lambda: world.permit(store=lossy), lambda: world.permit(at=PERMITTED + 50, store=lossy),
              ("permit", "issued_at"), PERMITTED),
             (lambda: world.begin(store=lossy), lambda: world.begin(at=STARTED + 50, store=lossy),
              ("start", "started_at"), STARTED),
             (lambda: l.fence(lossy, world.sid, "cancelled", at=STARTED + 1),
              lambda: l.fence(lossy, world.sid, "operator", at=STARTED + 9), ("fence", "at"), STARTED + 1)]
    for first, replay, (part, key), expected in steps:
        lossy.armed = True
        with pytest.raises(ConnectionError):
            first()
        assert replay()[part][key] == expected
    # Recovery does not depend on advisory state: the job is cancelled, the replay still reads back.
    w.cancel(world.store, world.job_id, at=STARTED + 2)
    assert l.authorize(world.store, world.sid, world.profile_id, at=VD + 1) == world.record()
