"""Arena profile registration controls on SQLite and (in CI) the local Firestore emulator.

Operators are opaque test strings passed as trusted arguments; nothing authenticates them, and no
endpoint, role, launch, provider or credential is exercised.
"""

import copy
import time

import pytest

from gymhub.envtasks.benchmarks import contracts as c, pricing as p, pricing_registry as r, profile_controls as pc
from gymhub.envtasks.benchmarks.editions import Conflict
from gymhub.store import Store
from tests.test_benchmark_firestore import backend  # noqa: F401
from tests.test_benchmark_pricing import plan
from tests.test_benchmark_pricing_registry import Lossy, approved, published, retained, race


def job(n):
    return f"bj_{n:064x}"


def profile(store, epoch=0):
    return p.profile_id(published(store, {**plan(), "epoch": epoch}))


def close(store, identity, reason="revoked", operator="operator-a", at=200):
    return pc.close_registration(store, identity, reason, operator_id=operator, at=at)


def stored(store, identity):
    return store.get(pc.CONTROLS, identity)


def test_register_round_trip_replay_and_copy_isolation(backend):
    identity = profile(backend)
    first = pc.register(backend, identity, job(2))
    assert first == {"schema": 1, "kind": pc.KIND, "profile_id": identity, "members": [job(2)], "closed": None}
    assert pc.register(backend, identity, job(1))["members"] == [job(1), job(2)]
    again = pc.register(backend, identity, job(2))  # a replay after a lost response
    assert again["members"] == [job(1), job(2)]
    again["members"].clear()
    pc.read_control(backend, identity)["members"].append(job(9))
    assert pc.read_control(backend, identity)["members"] == [job(1), job(2)]
    assert c.canonical_json(stored(backend, identity)) == c.canonical_json(pc.read_control(backend, identity))
    assert pc.read_control(backend, "pp_" + "0" * 64) is None


def test_register_needs_a_valid_published_profile_and_valid_ids(backend):
    missing = "pp_" + "0" * 64
    with pytest.raises(c.ContractError, match="missing"):
        pc.register(backend, missing, job(1))
    identity = profile(backend)
    original = backend.get(r.PROFILES, identity)
    backend.set(r.PROFILES, identity, {"schema": 1, "kind": "benchmark_pricing_profile_tombstone",
                                       "profile_id": identity})
    with pytest.raises(c.ContractError):
        pc.register(backend, identity, job(1))
    backend.set(r.PROFILES, identity, original)
    for bad_profile, bad_job in ((None, job(1)), ("pp_x", job(1)), (identity, "bj_x"), (identity, None),
                                 (identity, job(1).upper()), (identity, job(1) + "\n"), (identity, True)):
        with pytest.raises(c.ContractError):
            pc.register(backend, bad_profile, bad_job)
    assert stored(backend, identity) is None and stored(backend, missing) is None


def test_capacity_is_exact_and_duplicates_do_not_consume_it(backend):
    identity = profile(backend)
    full = [job(n) for n in range(1, pc.MAX_MEMBERS)]
    backend.set(pc.CONTROLS, identity, {"schema": 1, "kind": pc.KIND, "profile_id": identity,
                                        "members": full, "closed": None})
    assert pc.register(backend, identity, job(1))["members"] == full  # replay does not consume
    at_limit = pc.register(backend, identity, job(10**6))
    assert len(at_limit["members"]) == pc.MAX_MEMBERS
    assert len(c.canonical_json(at_limit)) <= 256 * 1024
    assert pc.register(backend, identity, job(10**6)) == at_limit  # member replay at capacity
    with pytest.raises(Conflict, match="full"):
        pc.register(backend, identity, job(10**6 + 1))
    assert stored(backend, identity) == at_limit
    with pytest.raises(c.ContractError, match="1024"):
        pc.control({**at_limit, "members": sorted(at_limit["members"] + [job(10**7)])}, identity)


def test_close_freezes_members_and_first_close_wins(backend):
    identity = profile(backend)
    pc.register(backend, identity, job(1))
    closed = close(backend, identity)
    assert closed["members"] == [job(1)]
    assert closed["closed"] == {"reason": "revoked", "at": 200, "operator_id": "operator-a"}
    for reason, operator, at in (("expired", "board", 300), ("retired", "board", 0), ("revoked", "x", 200)):
        assert close(backend, identity, reason, operator, at) == closed
    for job_id in (job(1), job(2)):  # closure refuses before a member replay
        with pytest.raises(pc.RegistrationClosed):
            pc.register(backend, identity, job_id)
    assert stored(backend, identity) == closed == pc.read_control(backend, identity)


def test_close_before_publication_blocks_registration_permanently(backend):
    candidate = {**plan(), "epoch": 3}
    retained(backend)
    ids = approved(backend, candidate)
    identity = p.profile_id({**candidate, "approvals": {"candidate_digest": p.candidate_digest(candidate),
                                                       "ids": sorted(ids)}})
    closed = close(backend, identity, "retired", "board", 50)
    assert closed["members"] == [] and closed["closed"]["reason"] == "retired"
    assert p.profile_id(r.publish_profile(backend, candidate, ids, at=120)) == identity
    with pytest.raises(pc.RegistrationClosed):
        pc.register(backend, identity, job(1))
    assert stored(backend, identity) == closed


def test_close_validates_every_argument_before_writing(backend):
    identity = "pp_" + "1" * 64
    bad = [("pp_x", "revoked", "a", 1), (identity, "revoke", "a", 1), (identity, None, "a", 1),
           (identity, "revoked", "", 1), (identity, "revoked", " a", 1), (identity, "revoked", "a" * 129, 1),
           (identity, "revoked", None, 1), (identity, "revoked", "a\n", 1)]
    bad += [(identity, "revoked", "a", at) for at in (True, False, 1.0, -1, 2**53, None, "1")]
    for args in bad:
        with pytest.raises(c.ContractError):
            close(backend, *args)
    assert stored(backend, identity) is None
    assert close(backend, identity, "expired", "board", 2**53 - 1)["closed"]["at"] == 2**53 - 1
    assert close(backend, "pp_" + "2" * 64, "expired", "board", 0)["closed"]["at"] == 0


def test_tombstone_is_permanently_closed_and_never_rewritten(backend):
    identity = profile(backend)
    tombstone = {"schema": 1, "kind": pc.TOMBSTONE, "profile_id": identity}
    backend.set(pc.CONTROLS, identity, tombstone)
    with pytest.raises(pc.RegistrationClosed):
        pc.register(backend, identity, job(1))
    assert close(backend, identity) == tombstone == pc.read_control(backend, identity)
    assert stored(backend, identity) == tombstone


def corrupt(identity):
    good = {"schema": 1, "kind": pc.KIND, "profile_id": identity, "members": [job(1), job(2)], "closed": None}
    closure = {"reason": "revoked", "at": 5, "operator_id": "a"}
    return [
        {**good, "profile_id": "pp_" + "f" * 64}, {**good, "extra": 1}, {k: v for k, v in good.items() if k != "closed"},
        {**good, "kind": "other"}, {**good, "schema": True}, {**good, "schema": 2}, {**good, "members": [job(2), job(1)]},
        {**good, "members": [job(1), job(1)]}, {**good, "members": ["bj_x"]}, {**good, "members": [None]},
        {**good, "members": job(1)}, {**good, "members": [job(1).upper()]}, {**good, "closed": {}},
        {**good, "closed": {**closure, "reason": "other"}}, {**good, "closed": {**closure, "at": True}},
        {**good, "closed": {**closure, "at": 5.0}}, {**good, "closed": {**closure, "at": 2**53}},
        {**good, "closed": {**closure, "at": -1}}, {**good, "closed": {**closure, "operator_id": ""}},
        {**good, "closed": {**closure, "extra": 1}}, {**good, "closed": True}, {**good, "members": [1.5]},
        {"schema": 1, "kind": pc.TOMBSTONE, "profile_id": identity, "members": []},
        {"schema": 1, "kind": pc.TOMBSTONE, "profile_id": "pp_" + "f" * 64}, {"schema": 1, "kind": pc.TOMBSTONE},
    ]


def test_corrupt_or_unknown_controls_refuse_without_overwrite(backend):
    identity = profile(backend)
    for existing in corrupt(identity):
        backend.set(pc.CONTROLS, identity, existing)
        for call in (lambda: pc.register(backend, identity, job(3)), lambda: close(backend, identity),
                     lambda: pc.read_control(backend, identity)):
            with pytest.raises(c.ContractError) as caught:
                call()
            assert not isinstance(caught.value, pc.RegistrationClosed), existing
        assert stored(backend, identity) == existing


class Probe(Store):
    """Replays each callback like a delayed SDK retry, forbids side reads and the clock, and checks
    that the callback leaves its input untouched."""
    def __init__(self, inner):
        self.inner, self.inside, self.callbacks = inner, False, []

    def get(self, collection, doc_id):
        assert not self.inside, "callback read another document"
        return self.inner.get(collection, doc_id)

    def transact(self, collection, doc_id, fn):
        self.callbacks.append(fn)

        def outcome(current):
            try:
                return "ok", c.canonical_json(fn(current))
            except Exception as exc:  # noqa: BLE001 - compared below
                return type(exc), getattr(exc, "value", None)

        def checked(current):
            self.inside = True
            try:
                with pytest.MonkeyPatch.context() as patch:
                    patch.setattr(time, "time", lambda: pytest.fail("callback read the clock"))
                    seen = copy.deepcopy(current)
                    first, again = outcome(current), outcome(copy.deepcopy(current))
                    assert current == seen and first == again
            finally:
                self.inside = False
            return fn(current)
        return self.inner.transact(collection, doc_id, checked)


def test_callbacks_are_pure_and_decide_only_from_their_document(backend):
    identity = profile(backend)
    store = Probe(backend)
    pc.register(store, identity, job(1))
    pc.register(store, identity, job(2))
    pc.register(store, identity, job(1))
    register = store.callbacks[1]
    assert register(None)["members"] == [job(2)]
    open_ = pc.read_control(backend, identity)
    close(store, identity)
    close(store, identity, "expired", "board", 300)
    closing = store.callbacks[3]
    assert closing(copy.deepcopy(open_))["closed"]["reason"] == "revoked"
    tombstone = {"schema": 1, "kind": pc.TOMBSTONE, "profile_id": identity}
    with pytest.raises(pc.RegistrationClosed):
        register(tombstone)
    for current in corrupt(identity) + [{"x": object()}, {"x": float("nan")}, ["list"]]:
        for callback in (register, closing):
            with pytest.raises(c.ContractError):
                callback(current)


def test_lost_responses_recover_by_replay(backend):
    identity = profile(backend)
    store = Lossy(backend)
    with pytest.raises(ConnectionError):
        pc.register(store, identity, job(1))
    assert pc.register(store, identity, job(1))["members"] == [job(1)]
    second = "pp_" + "3" * 64
    with pytest.raises(ConnectionError):
        close(store, second, at=10)
    assert close(store, second, "expired", "board", 20)["closed"]["at"] == 10


def test_register_close_races_have_one_order(backend):
    retained(backend)
    for epoch in range(16):
        identity = profile(backend, epoch)
        jobs = [job(epoch * 100 + n) for n in range(6)]
        targets = jobs + [jobs[0]]  # the last is a duplicate in flight
        calls = [lambda j=j: pc.register(backend, identity, j) for j in targets]
        calls.insert(epoch % 7, lambda: close(backend, identity, at=epoch))
        targets.insert(epoch % 7, None)
        outcomes = race(calls)
        final = pc.read_control(backend, identity)
        assert final["closed"]["at"] == epoch
        assert outcomes[epoch % 7] == final  # the close returns the frozen list
        registered, seen = set(), set()
        for target, outcome in zip(targets, outcomes):
            if target is None:
                continue
            if isinstance(outcome, Exception):
                assert isinstance(outcome, pc.RegistrationClosed), outcome
            else:
                assert outcome["closed"] is None and target in outcome["members"]
                registered.add(target)
                seen.update(outcome["members"])
        # Exactly the committed registrations: none lost, none slipped in after the close.
        assert set(final["members"]) == registered and seen <= registered
        with pytest.raises(pc.RegistrationClosed):
            pc.register(backend, identity, job(10**6))
        assert pc.read_control(backend, identity) == final


def test_concurrent_closes_and_capacity_agree(backend):
    identity = profile(backend)
    outcomes = race([lambda at=at: close(backend, "pp_" + "4" * 64, at=at) for at in range(8)])
    assert all(item == outcomes[0] for item in outcomes)
    full = [job(n) for n in range(1, pc.MAX_MEMBERS - 1)]
    backend.set(pc.CONTROLS, identity, {"schema": 1, "kind": pc.KIND, "profile_id": identity,
                                        "members": full, "closed": None})
    extra = [job(10**6 + n) for n in range(4)]
    outcomes = race([lambda j=j: pc.register(backend, identity, j) for j in extra + [job(1), job(2)]])
    winners = [o for o in outcomes[:4] if isinstance(o, dict)]
    assert len(winners) == 2 and all(isinstance(o, Conflict) for o in outcomes[:4] if o not in winners)
    assert all(isinstance(o, dict) for o in outcomes[4:])
    final = pc.read_control(backend, identity)
    assert len(final["members"]) == pc.MAX_MEMBERS and set(full) < set(final["members"])


def test_closure_is_canonical_before_storage(backend):
    identity = "pp_" + "5" * 64
    closed = close(backend, identity, operator="ope\u0301rator")
    assert closed["closed"]["operator_id"] == "opérator"
    assert stored(backend, identity) == closed
