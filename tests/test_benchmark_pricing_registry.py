"""Immutable Arena pricing registry on SQLite and (in CI) the local Firestore emulator.

Principals here are opaque test strings passed as trusted arguments; nothing authenticates them and
no endpoint, role, provider or credential is exercised.
"""

import copy
import time
from concurrent.futures import ThreadPoolExecutor

import pytest

from gymhub.envtasks.benchmarks import contracts as c, pricing as p, pricing_registry as r
from gymhub.envtasks.benchmarks.editions import Conflict
from gymhub.store import Store
from tests.test_benchmark_firestore import backend  # noqa: F401
from tests.test_benchmark_pricing import plan, source


def retained(store, at=90):
    for body in (b"price", b"contract"):
        r.retain_evidence(store, source(body), at=at)


def approved(store, candidate=None, at=(100, 101)):
    candidate = plan() if candidate is None else candidate
    return [p.approval_id(r.record_approval(store, candidate, principal_id=who, at=when))
            for who, when in zip(("operator-a", "operator-b"), at)]


def published(store, candidate=None, at=120):
    candidate = plan() if candidate is None else candidate
    retained(store)
    return r.publish_profile(store, candidate, approved(store, candidate), at=at)


def independent_rounds(check):
    """Each round races operations on its own launch or registration document.

    Overlap the emulator's transaction lock waits across unrelated documents.
    Consume every result so an assertion in a worker fails the test.
    """
    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(check, range(16)))


def race(calls):
    """Return contract refusals; retry only actual Firestore ABORTED after other calls settle."""
    def run(call):
        try:
            return call()
        except c.ContractError as exc:
            return exc
        except ValueError as exc:
            if exc.__cause__ is None:
                raise
            from google.api_core.exceptions import Aborted
            if not isinstance(exc.__cause__, Aborted):
                raise
            return call

    def retry(call):
        try:
            return call()
        except c.ContractError as exc:
            return exc

    with ThreadPoolExecutor(max_workers=len(calls)) as pool:
        outcomes = list(pool.map(run, calls))
    return [retry(outcome) if callable(outcome) else outcome for outcome in outcomes]


def test_publish_round_trip_identical_replay_and_mutation_isolation(backend):
    candidate = plan()
    inputs = copy.deepcopy(candidate)
    profile = published(backend, candidate)
    identity = p.profile_id(profile)
    assert candidate == inputs
    assert r.read_profile(backend, identity) == profile
    assert profile["approvals"]["candidate_digest"] == p.candidate_digest(candidate)
    # Identical replays (a retry after any lost response) return the same stored bytes.
    retained(backend)
    ids = approved(backend, candidate)
    assert r.publish_profile(backend, candidate, list(reversed(ids)), at=500) == profile
    assert r.read_approval(backend, ids[0])["approved_at"] == 100
    # Neither returned values nor later input mutation reach storage.
    profile["price"]["unit_micro_usd"] = 1
    candidate["price"]["unit_micro_usd"] = 2
    r.read_profile(backend, identity)["approvals"]["ids"].clear()
    assert r.read_profile(backend, identity)["price"]["unit_micro_usd"] == 300
    assert c.canonical_json(backend.get(r.PROFILES, identity)) == c.canonical_json(r.read_profile(backend, identity))


def test_conflicting_bytes_at_the_same_id_refuse_without_overwrite(backend):
    retained(backend)
    digest = p.evidence_digest(source(b"price"))
    stored = backend.get(r.EVIDENCE, digest)
    for change in ({"note": "other"}, {"captured_at": 81}, {"media_type": "text/csv"}):
        with pytest.raises(Conflict):
            r.retain_evidence(backend, {**source(b"price"), **change}, at=90)
    assert backend.get(r.EVIDENCE, digest) == stored
    first = approved(backend)
    with pytest.raises(Conflict):  # same candidate and principal, later board time
        r.record_approval(backend, plan(), principal_id="operator-a", at=102)
    assert r.read_approval(backend, first[0])["approved_at"] == 100
    profile = r.publish_profile(backend, plan(), first, at=120)
    identity = p.profile_id(profile)
    tombstone = {"schema": 1, "kind": "benchmark_pricing_profile_tombstone", "profile_id": identity}
    for existing in (tombstone, {**profile, "epoch": 1}, {"price": 1.5}, {**profile, "extra": None}):
        backend.set(r.PROFILES, identity, existing)
        with pytest.raises(Conflict):
            r.publish_profile(backend, plan(), first, at=120)
        with pytest.raises(c.ContractError):
            r.read_profile(backend, identity)
        assert backend.get(r.PROFILES, identity) == existing


class Lossy(Store):
    """Commits, then loses the first response of each call."""
    def __init__(self, inner):
        self.inner, self.lost = inner, set()

    def get(self, collection, doc_id):
        return self.inner.get(collection, doc_id)

    def transact(self, collection, doc_id, fn):
        written = self.inner.transact(collection, doc_id, fn)
        if (collection, doc_id) not in self.lost:
            self.lost.add((collection, doc_id))
            raise ConnectionError("response lost after commit")
        return written


def test_lost_responses_recover_by_replay_or_readback(backend):
    store = Lossy(backend)
    for body in (b"price", b"contract"):
        with pytest.raises(ConnectionError):
            r.retain_evidence(store, source(body), at=90)
        assert r.retain_evidence(store, source(body), at=95) == source(body)
    ids = []
    for principal, at in (("operator-a", 100), ("operator-b", 101)):
        with pytest.raises(ConnectionError):
            r.record_approval(store, plan(), principal_id=principal, at=at)
        with pytest.raises(Conflict):  # the board's clock moved on; recover by reading the ID
            r.record_approval(store, plan(), principal_id=principal, at=at + 5)
        ids.append(p.approval_id({"schema": 1, "kind": "benchmark_pricing_approval",
                                  "candidate_digest": p.candidate_digest(plan()),
                                  "principal_id": principal, "approved_at": 0}))
        assert r.read_approval(backend, ids[-1])["approved_at"] == at
        assert r.record_approval(store, plan(), principal_id=principal, at=at)["approved_at"] == at
    with pytest.raises(ConnectionError):
        r.publish_profile(store, plan(), ids, at=120)
    profile = r.publish_profile(store, plan(), ids, at=130)
    assert r.read_profile(backend, p.profile_id(profile)) == profile


class Probe(Store):
    """Captures each callback, replays it like a delayed SDK retry, and forbids side reads."""
    def __init__(self, inner):
        self.inner, self.inside = inner, False

    def get(self, collection, doc_id):
        assert not self.inside, "callback read another document"
        return self.inner.get(collection, doc_id)

    def transact(self, collection, doc_id, fn):
        self.fn = fn

        def checked(current):
            self.inside = True
            try:
                with pytest.MonkeyPatch.context() as patch:
                    patch.setattr(time, "time", lambda: pytest.fail("callback read the clock"))
                    first, again = fn(copy.deepcopy(current)), fn(copy.deepcopy(current))
                assert c.canonical_json(first) == c.canonical_json(again)
                return first
            finally:
                self.inside = False
        return self.inner.transact(collection, doc_id, checked)


def test_callbacks_are_pure_and_decide_only_from_their_document(backend):
    store = Probe(backend)
    retained(store)
    approved(store)
    profile = r.publish_profile(store, plan(), approved(store), at=120)
    callback = store.fn
    # Delayed retries: absent -> the same value, equal -> stored, anything else refuses.
    assert callback(None) == callback(None) == profile
    assert callback(copy.deepcopy(profile)) == profile
    for current in ({**profile, "epoch": 1}, {"kind": "benchmark_pricing_profile_tombstone"},
                    {"x": 1.5}, {"x": object()}):
        with pytest.raises(Conflict):
            callback(current)


def test_concurrent_writers_agree_on_one_immutable_record(backend):
    retained(backend)
    outcomes = race([lambda at=at: r.record_approval(backend, plan(), principal_id="operator-a", at=at)
                     for at in range(100, 106)])
    winners = [item for item in outcomes if isinstance(item, dict)]
    assert len(winners) == 1 and all(isinstance(item, Conflict) for item in outcomes if item not in winners)
    first = p.approval_id(winners[0])
    assert r.read_approval(backend, first) == winners[0]
    second = p.approval_id(r.record_approval(backend, plan(), principal_id="operator-b", at=110))
    profiles = race([lambda: r.publish_profile(backend, plan(), [first, second], at=120)] * 6)
    assert all(item == profiles[0] for item in profiles)
    assert r.read_profile(backend, p.profile_id(profiles[0])) == profiles[0]


def test_approval_checks_candidate_evidence_and_board_inputs_before_writing(backend):
    candidate = plan()
    with pytest.raises(c.ContractError, match="missing linked"):
        r.record_approval(backend, candidate, principal_id="operator-a", at=100)
    r.retain_evidence(backend, source(b"price"), at=90)
    r.retain_evidence(backend, {**source(b"contract"), "provider": "other"}, at=90)
    with pytest.raises(c.ContractError, match="provider"):
        r.record_approval(backend, candidate, principal_id="operator-a", at=100)
    with pytest.raises(c.ContractError, match="future"):
        r.retain_evidence(backend, source(b"later", captured_at=200), at=199)
    for bad in ({**candidate, "principal_id": "operator-a"}, {**candidate, "epoch": True}):
        with pytest.raises(c.ContractError):
            r.record_approval(backend, bad, principal_id="operator-a", at=100)
    # Restore valid evidence so these assertions reach principal validation, not the provider guard.
    backend.set(r.EVIDENCE, p.evidence_digest(source(b"contract")), source(b"contract"))
    for principal in ("", " operator", None, "x" * 129):
        with pytest.raises(c.ContractError, match="principal"):
            r.record_approval(backend, candidate, principal_id=principal, at=100)
    for at in (True, 1.0, -1, 2**53, None):
        with pytest.raises(c.ContractError):
            r.record_approval(backend, candidate, principal_id="operator-a", at=at)
    with pytest.raises(c.ContractError, match="expired"):
        r.record_approval(backend, candidate, principal_id="operator-a", at=candidate["not_after"])
    digest = p.approval_id({"schema": 1, "kind": "benchmark_pricing_approval",
                            "candidate_digest": p.candidate_digest(candidate),
                            "principal_id": "operator-a", "approved_at": 0})
    assert backend.get(r.APPROVALS, digest) is None


def test_approval_refuses_evidence_captured_after_board_time(backend):
    retained(backend, at=90)
    later = {**plan(), "evidence": {"source_digest": p.evidence_digest(source(b"new")),
                                    "contract_digest": p.evidence_digest(source(b"contract"))}}
    r.retain_evidence(backend, source(b"new", captured_at=150), at=150)
    with pytest.raises(c.ContractError, match="future"):
        r.record_approval(backend, later, principal_id="operator-a", at=149)
    assert r.record_approval(backend, later, principal_id="operator-a", at=150)["approved_at"] == 150


def test_publication_rechecks_links_principals_and_board_time(backend):
    retained(backend)
    ids = approved(backend)
    other = {**plan(), "epoch": 1}
    other_ids = approved(backend, other)
    for bad in ([ids[0]], ids * 2, [ids[0], ids[0]], [ids[0], other_ids[0]], ["pa_bad", ids[1]], "ab"):
        with pytest.raises(c.ContractError):
            r.publish_profile(backend, plan(), bad, at=120)
    with pytest.raises(c.ContractError, match="missing linked"):
        r.publish_profile(backend, plan(), [ids[0], "pa_" + "0" * 64], at=120)
    with pytest.raises(c.ContractError, match="future"):
        r.publish_profile(backend, plan(), ids, at=100)  # second approval is at 101
    with pytest.raises(c.ContractError, match="expired"):
        r.publish_profile(backend, plan(), ids, at=plan()["not_after"])
    # Tampered stored approval: same ID, different principal or candidate binding refuses.
    original = backend.get(r.APPROVALS, ids[1])
    backend.set(r.APPROVALS, ids[1], {**original, "principal_id": "operator-a"})
    with pytest.raises(c.ContractError, match="does not match its ID"):
        r.publish_profile(backend, plan(), ids, at=120)
    backend.set(r.APPROVALS, ids[1], original)
    digest = plan()["evidence"]["source_digest"]
    for tampered, reason in ((source(b"tampered"), "does not match its ID"),
                             ({**source(b"price"), "provider": "other"}, "provider")):
        backend.set(r.EVIDENCE, digest, tampered)
        with pytest.raises(c.ContractError, match=reason):
            r.publish_profile(backend, plan(), ids, at=120)
    identity = p.profile_id({**plan(), "approvals": {"candidate_digest": p.candidate_digest(plan()),
                                                     "ids": sorted(ids)}})
    assert backend.get(r.PROFILES, identity) is None


def test_future_validity_is_not_refused_and_publication_is_not_authority(backend):
    candidate = {**plan(), "valid_from": 5000, "not_after": 9000}
    profile = published(backend, candidate, at=120)
    assert profile["valid_from"] == 5000 and r.read_profile(backend, p.profile_id(profile)) == profile


def test_strict_read_refuses_malformed_ids_missing_and_broken_links(backend):
    for identity in (None, "pp_x", "pp_" + "A" * 64, "pa_" + "0" * 64, "pp_" + "0" * 64 + "\n"):
        with pytest.raises(c.ContractError):
            r.read_profile(backend, identity)
    for reader, identity in ((r.read_approval, "pa_x"), (r.read_evidence, "sha256:x")):
        with pytest.raises(c.ContractError):
            reader(backend, identity)
    with pytest.raises(c.ContractError, match="missing"):
        r.read_profile(backend, "pp_" + "0" * 64)
    profile = published(backend)
    identity = p.profile_id(profile)
    backend.set(r.PROFILES, "pp_" + "1" * 64, profile)
    with pytest.raises(c.ContractError, match="does not match its ID"):
        r.read_profile(backend, "pp_" + "1" * 64)
    digest = profile["evidence"]["contract_digest"]
    for linked, reason in ((None, "missing linked"), ({**source(b"contract"), "provider": "other"}, "provider"),
                           (source(b"contract", captured_at=101), "follow its evidence")):
        backend.delete(r.EVIDENCE, digest)
        if linked is not None:
            backend.set(r.EVIDENCE, digest, linked)
        with pytest.raises(c.ContractError, match=reason):
            r.read_profile(backend, identity)
    backend.set(r.EVIDENCE, digest, source(b"contract"))
    assert r.read_profile(backend, identity) == profile
    backend.delete(r.APPROVALS, profile["approvals"]["ids"][0])
    with pytest.raises(c.ContractError, match="missing linked"):
        r.read_profile(backend, identity)


def test_deployment_descriptors_are_retained_once_at_their_digest(backend):
    from tests.test_benchmark_pricing import descriptor
    digest = p.deployment_digest(descriptor())
    with pytest.raises(c.ContractError, match="missing"):
        r.read_deployment(backend, digest)
    stored = Lossy(backend)
    with pytest.raises(ConnectionError):
        r.retain_deployment(stored, descriptor())
    assert r.retain_deployment(stored, descriptor()) == descriptor() == r.read_deployment(backend, digest)
    for bad in (None, "sha256:x", digest.upper()):
        with pytest.raises(c.ContractError):
            r.read_deployment(backend, bad)
    other = descriptor(memory="MiB")
    backend.set(r.DEPLOYMENTS, digest, other)  # bytes that hash elsewhere
    with pytest.raises(c.ContractError, match="does not match its ID"):
        r.read_deployment(backend, digest)
    with pytest.raises(Conflict):  # create-once: different bytes at the ID refuse, unwritten
        r.retain_deployment(backend, descriptor())
    assert backend.get(r.DEPLOYMENTS, digest) == other
    backend.set(r.DEPLOYMENTS, digest, {**descriptor(), "extra": 1})
    with pytest.raises(c.ContractError):
        r.read_deployment(backend, digest)
