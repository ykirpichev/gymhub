"""Board-internal immutable storage for Arena pricing evidence, approvals, profiles and deployment
descriptors.

No route, role, provider call or enablement uses these; only the board-internal launch path
(`launches`, `launch_flow`) reads them. `principal_id`
and `at` are trusted inputs, not authentication: only future authenticated board code may pass the
auth layer's resolved admin principal and the board's own clock. Neither may come from a request
body, and `GYMHUB_AUTH=dev` has no principal that may approve. A stored profile proves consistent
linked records, not that a price is accurate, currently valid or allowed to launch.

Every record is created once at its content ID: absent -> write, byte-equal -> return (a retry whose
response was lost), anything else (different bytes, a tombstone, corrupt or unknown data) refuses.
Nothing here deletes or retires a record: publication's cross-document pre-reads rely on evidence and
approvals staying immutable and retained. Coordinated retirement belongs to the launch/control slice.
"""

from __future__ import annotations

import re

from . import contracts as c, pricing as p
from .editions import Conflict

EVIDENCE = "benchmark_pricing_evidence"
APPROVALS = "benchmark_pricing_approvals"
PROFILES = "benchmark_pricing_profiles"
DEPLOYMENTS = "benchmark_deployments"
PROFILE_ID = re.compile(r"pp_[0-9a-f]{64}\Z")


def _time(at):
    return p._bound(at, 0, p.MAX_INT, "board time")


def _create(store, collection, identity, doc):
    """Write `doc` at `identity` unless different bytes are there. The callback is pure: it sees
    only its own document, compares it with precomputed bytes and returns a value fixed beforehand."""
    expected = c.canonical_json(doc)

    def write(current):
        if current is None:
            return doc
        try:
            same = c.canonical_json(current) == expected
        except (c.ContractError, TypeError, ValueError):
            same = False
        if not same:
            raise Conflict(f"{collection}/{identity} already holds different contents")
        return current

    return p._copy(store.transact(collection, identity, write))


def _stored(store, collection, identity):
    doc = store.get(collection, identity)
    if doc is None:
        raise c.ContractError(f"missing linked record {collection}/{identity}")
    return doc


def read_evidence(store, digest: str) -> dict:
    """Strictly read retained evidence; its ID must be the digest of its body bytes."""
    c._match(c.SHA256, digest, "evidence digest")
    record = p.evidence(_stored(store, EVIDENCE, digest))
    if p.evidence_digest(record) != digest:
        raise c.ContractError("stored evidence does not match its ID")
    return record


def read_approval(store, approval_id: str) -> dict:
    """Strictly read a recorded approval; its ID must bind its candidate digest and principal."""
    c._match(p.APPROVAL_ID, approval_id, "approval ID")
    record = p.approval(_stored(store, APPROVALS, approval_id))
    if p.approval_id(record) != approval_id:
        raise c.ContractError("stored approval does not match its ID")
    return record


def _linked_evidence(store, plan, at):
    """Pre-read the (at most two) evidence records a candidate names, checked against board time."""
    records = {}
    for digest in sorted(set(plan["evidence"].values())):
        record = read_evidence(store, digest)
        if record["provider"] != plan["provider"]:
            raise c.ContractError("evidence provider does not match the candidate")
        if record["captured_at"] > at:
            raise c.ContractError("evidence capture time is in the future")
        records[digest] = record
    return records


def retain_evidence(store, record: dict, *, at: int) -> dict:
    """Retain bounded source bytes at their body digest. Metadata is part of the stored bytes, so a
    second record with the same body and a different note, time or media type refuses."""
    record = p.evidence(record)
    if record["captured_at"] > _time(at):
        raise c.ContractError("evidence capture time is in the future")
    return _create(store, EVIDENCE, p.evidence_digest(record), record)


def record_approval(store, candidate: dict, *, principal_id: str, at: int) -> dict:
    """Record `principal_id`'s approval of the exact candidate bytes at board time `at`.

    Trusted-caller only (see module docstring). The candidate must name retained evidence for its
    provider captured no later than `at`, and `at` must precede its expiry; a future `valid_from` is
    allowed. A retry at a different `at` refuses; read the approval back by ID instead.
    """
    plan = p.candidate(candidate)
    if _time(at) >= plan["not_after"]:
        raise c.ContractError("candidate expired before approval")
    _linked_evidence(store, plan, at)
    record = p.approval({"schema": 1, "kind": "benchmark_pricing_approval",
                         "candidate_digest": c.digest(plan), "principal_id": principal_id,
                         "approved_at": at})
    return _create(store, APPROVALS, p.approval_id(record), record)


def publish_profile(store, candidate: dict, approval_ids, *, at: int) -> dict:
    """Publish the immutable profile from a candidate and exactly two retained approvals.

    Pre-reads both evidence records and both approvals and rechecks every link at board time `at`:
    provider, body digests, candidate digest, no future capture or approval, `at` before expiry and
    two distinct exact principals. Publication grants no validity window or launch authority.
    """
    plan = p.candidate(candidate)
    if type(approval_ids) not in (list, tuple) or len(approval_ids) != 2:
        raise c.ContractError("publication requires exactly two approval IDs")
    for identity in approval_ids:
        c._match(p.APPROVAL_ID, identity, "approval ID")
    if _time(at) >= plan["not_after"]:
        raise c.ContractError("candidate expired before publication")
    value = p.profile({**plan, "approvals": {"candidate_digest": c.digest(plan),
                                             "ids": sorted(approval_ids)}})
    sources = _linked_evidence(store, plan, at)
    approvals = {identity: read_approval(store, identity) for identity in value["approvals"]["ids"]}
    if any(item["approved_at"] > at for item in approvals.values()):
        raise c.ContractError("approval time is in the future")
    value = p.validate_bindings(value, evidence_records=sources, approval_records=approvals)
    return _create(store, PROFILES, p.profile_id(value), value)


def retain_deployment(store, descriptor: dict) -> dict:
    """Retain a deployment descriptor at its digest (the value a profile's `deployment_digest`
    names). Like evidence it carries no authority: the profile's two approvals bind its digest."""
    descriptor = p.deployment(descriptor)
    return _create(store, DEPLOYMENTS, p.deployment_digest(descriptor), descriptor)


def read_deployment(store, digest: str) -> dict:
    """Strictly read a retained descriptor; missing, corrupt or not hashing to its ID refuses."""
    c._match(c.SHA256, digest, "deployment digest")
    record = p.deployment(_stored(store, DEPLOYMENTS, digest))
    if p.deployment_digest(record) != digest:
        raise c.ContractError("stored deployment descriptor does not match its ID")
    return record


def read_profile(store, profile_id: str) -> dict:
    """Strictly read a published profile and its immutable linked records; missing, corrupt,
    tombstoned or inconsistent refuses. This checks consistency, not current validity."""
    if type(profile_id) is not str or not PROFILE_ID.fullmatch(profile_id):
        raise c.ContractError("profile ID: invalid identity")
    value = p.profile(_stored(store, PROFILES, profile_id))
    if p.profile_id(value) != profile_id:
        raise c.ContractError("stored profile does not match its ID")
    # Linkage only: captured_at <= approved_at < not_after is checked, not the reader's clock.
    sources = {digest: read_evidence(store, digest) for digest in set(value["evidence"].values())}
    approvals = {identity: read_approval(store, identity) for identity in value["approvals"]["ids"]}
    return p.validate_bindings(value, evidence_records=sources, approval_records=approvals)
