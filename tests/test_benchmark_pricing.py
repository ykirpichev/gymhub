"""Pricing record consistency and arithmetic, without providers, storage or auth."""

import base64
import copy
import hashlib
from fractions import Fraction

import pytest

from gymhub.envtasks.benchmarks import contracts as c, pricing as p


def source(body, *, captured_at=80):
    return {"schema": 1, "kind": "benchmark_pricing_evidence", "provider": "modal",
            "captured_at": captured_at, "media_type": "text/plain", "note": "review source",
            "body": base64.b64encode(body).decode("ascii")}


def plan():
    return {"schema": 1, "kind": "benchmark_pricing_profile", "epoch": 0,
            "provider": "modal", "deployment_digest": "sha256:" + "a" * 64, "destination_id": "dst_a",
            "shape": {"architecture": "amd64", "cpu_millis": 4000, "memory_mib": 16384,
                      "disk_gib": 20, "gpu": None, "network": "none"},
            "images": ["sha256:" + "b" * 64],
            "price": {"unit_sec": 1, "unit_micro_usd": 300, "min_billed_sec": 0, "fixed_micro_usd": 0},
            "headroom": {"provision_sec": 120, "cleanup_sec": 300},
            "contract": {"create_deadline": True, "inventory_by_name": True, "absolute_expiry": True,
                         "name_retention_sec": 86400, "clock_skew_sec": 60, "visibility_sec": 300},
            "valid_from": 0, "not_after": 10000,
            "evidence": {"source_digest": p.evidence_digest(source(b"price")),
                         "contract_digest": p.evidence_digest(source(b"contract"))}}


def bundle(candidate=None):
    candidate = plan() if candidate is None else candidate
    approvals = [{"schema": 1, "kind": "benchmark_pricing_approval",
                  "candidate_digest": p.candidate_digest(candidate), "principal_id": principal,
                  "approved_at": 100} for principal in ("operator-a", "operator-b")]
    records = {p.approval_id(item): item for item in approvals}
    profile = {**candidate, "approvals": {"candidate_digest": p.candidate_digest(candidate),
                                         "ids": sorted(records)}}
    evidence = {p.evidence_digest(item): item for item in (source(b"price"), source(b"contract"))}
    return profile, evidence, records


def test_full_binding_owns_copy_and_identifies_all_profile_bytes():
    profile, evidence, approvals = bundle()
    original = copy.deepcopy((profile, evidence, approvals))
    result = p.validate_bindings(profile, evidence_records=evidence, approval_records=approvals)
    assert result == profile and result is not profile
    assert p.profile_id(result) == "pp_" + hashlib.sha256(c.canonical_json(result)).hexdigest()
    assert p.profile_id(dict(reversed(list(profile.items())))) == p.profile_id(profile)
    result["price"]["unit_micro_usd"] = 999
    assert (profile, evidence, approvals) == original
    changed = plan()
    changed["epoch"] = 1
    assert p.profile_id(bundle(changed)[0]) != p.profile_id(profile)


BOUNDS = [(("epoch",), 0, 2**20), (("shape", "cpu_millis"), 1, 256000),
          (("shape", "memory_mib"), 1, 2**21), (("shape", "disk_gib"), 1, 16384),
          (("price", "unit_sec"), 1, 3600), (("price", "unit_micro_usd"), 0, 10**9),
          (("price", "fixed_micro_usd"), 0, 10**9), (("price", "min_billed_sec"), 0, 86400),
          (("headroom", "provision_sec"), 0, 3600), (("headroom", "cleanup_sec"), 0, 3600),
          (("contract", "clock_skew_sec"), 0, 300), (("contract", "visibility_sec"), 0, 900)]


def put(value, path, new):
    parent = value
    for key in path[:-1]:
        parent = parent[key]
    parent[path[-1]] = new


@pytest.mark.parametrize("path,low,high", BOUNDS)
def test_integer_bounds_and_types(path, low, high):
    for number in (low, high):
        value = plan()
        put(value, path, number)
        assert p.candidate(value) == value
    for number in (low - 1, high + 1, True, False, float(low), str(low), None):
        value = plan()
        put(value, path, number)
        with pytest.raises(c.ContractError):
            p.candidate(value)


@pytest.mark.parametrize("path,bad", [
    (("schema",), True), (("schema",), 2), (("kind",), "other"),
    (("provider",), ""), (("destination_id",), "dst\nsecret"),
    (("deployment_digest",), "latest"), (("images",), []), (("images",), [None]),
    (("images",), ["sha256:" + "b" * 64] * 2),
    (("images",), ["sha256:" + "c" * 64, "sha256:" + "b" * 64]),
    (("images",), ["sha256:" + format(n, "064x") for n in range(17)]),
    (("shape", "architecture"), "x86_64"), (("shape", "network"), "public"),
    (("shape", "gpu"), {}), (("shape", "gpu"), {"model": "X", "count": True}),
    (("shape", "gpu"), {"model": "X", "count": 17}),
    (("contract", "create_deadline"), 1), (("contract", "inventory_by_name"), "true"),
    (("contract", "absolute_expiry"), None), (("contract", "name_retention_sec"), 659),
    (("contract", "name_retention_sec"), 31536001),
    (("evidence", "source_digest"), "not a digest")])
def test_invalid_candidate_fields_fail_closed(path, bad):
    value = plan()
    put(value, path, bad)
    with pytest.raises(c.ContractError):
        p.candidate(value)


@pytest.mark.parametrize("path", [(), ("shape",), ("price",), ("headroom",), ("contract",), ("evidence",)])
def test_unknown_and_missing_fields_fail_closed(path):
    for remove in (False, True):
        value = plan()
        parent = value
        for key in path:
            parent = parent[key]
        if remove:
            parent.pop(next(iter(parent)))
        else:
            parent["unreviewed"] = True
        with pytest.raises(c.ContractError):
            p.candidate(value)


def test_validity_edges_and_large_clock_values():
    value = plan()
    for start, end in ((0, 1), (p.MAX_INT - 1, p.MAX_INT), (1, 7776001)):
        value.update(valid_from=start, not_after=end)
        assert p.candidate(value) == value
    for start, end in ((0, 0), (1, 0), (-1, 1), (0, 7776001), (p.MAX_INT, p.MAX_INT + 1), (True, 10)):
        value.update(valid_from=start, not_after=end)
        with pytest.raises(c.ContractError):
            p.candidate(value)


def test_gpu_records_describe_shape_but_provide_no_task_authorization():
    value = plan()
    value["shape"]["gpu"] = {"model": "H100", "count": 16}
    assert p.candidate(value)["shape"]["gpu"]["count"] == 16


@pytest.mark.parametrize("body", ["", "Zg", "Zh==", "Zg==\n", "é", "====", None, 1,
                                  "A" * (p.MAX_EVIDENCE_BASE64_BYTES + 4)])
def test_noncanonical_or_unbounded_evidence_rejected(body):
    value = source(b"f")
    value["body"] = body
    with pytest.raises(c.ContractError):
        p.evidence(value)


def test_evidence_bound_digest_and_metadata():
    raw = b"x" * (p.MAX_EVIDENCE_BASE64_BYTES // 4 * 3)
    value = source(raw)
    assert p.evidence_digest(value) == "sha256:" + hashlib.sha256(raw).hexdigest()
    assert len(c.canonical_json(p.evidence(value))) < c.MAX_RECORD_BYTES
    same = copy.deepcopy(value)
    same["note"] = "another note"
    assert p.evidence_digest(same) == p.evidence_digest(value)
    for key, bad in (("note", "é" * 513), ("captured_at", True), ("captured_at", p.MAX_INT + 1),
                     ("media_type", []), ("media_type", "application/octet-stream"), ("schema", True)):
        changed = copy.deepcopy(value)
        changed[key] = bad
        with pytest.raises(c.ContractError):
            p.evidence(changed)


def test_profile_digest_binds_price_approvals_and_nested_candidate():
    value = bundle()[0]
    for mutate in (lambda x: x["price"].update(unit_micro_usd=301),
                   lambda x: x["approvals"].update(candidate_digest="sha256:" + "0" * 64),
                   lambda x: x["approvals"].update(ids=x["approvals"]["ids"][:1]),
                   lambda x: x["approvals"].update(ids=x["approvals"]["ids"][:1] * 2),
                   lambda x: x["approvals"]["ids"].reverse(),
                   lambda x: x["approvals"].update(extra="ignored")):
        changed = copy.deepcopy(value)
        mutate(changed)
        with pytest.raises(c.ContractError):
            p.profile(changed)


@pytest.mark.parametrize("side", ["evidence", "approvals"])
@pytest.mark.parametrize("mode", ["missing", "extra", "wrong_id"])
def test_exact_record_sets_required(side, mode):
    value, evidence, approvals = bundle()
    records = evidence if side == "evidence" else approvals
    key = next(iter(records))
    if mode == "missing":
        records.pop(key)
    elif mode == "extra":
        records["unexpected"] = records[key]
    else:
        records[key]["body" if side == "evidence" else "principal_id"] = "dGFtcGVyZWQ="
    with pytest.raises(c.ContractError):
        p.validate_bindings(value, evidence_records=evidence, approval_records=approvals)


@pytest.mark.parametrize("mode", ["foreign_provider", "future_evidence", "expired_approval", "wrong_candidate",
                                  "same_principal", "malformed_time"])
def test_cross_record_conflicts_refused(mode):
    value, evidence, approvals = bundle()
    item = approvals[next(iter(approvals))]
    if mode == "foreign_provider":
        next(iter(evidence.values()))["provider"] = "foreign"
    elif mode == "future_evidence":
        next(iter(evidence.values()))["captured_at"] = 101
    elif mode == "expired_approval":
        item["approved_at"] = value["not_after"]
    elif mode == "wrong_candidate":
        item["candidate_digest"] = "sha256:" + "0" * 64
    elif mode == "same_principal":
        item["principal_id"] = list(approvals.values())[1]["principal_id"]
    else:
        item["approved_at"] = False
    with pytest.raises(c.ContractError):
        p.validate_bindings(value, evidence_records=evidence, approval_records=approvals)


def test_one_source_may_supply_both_price_and_contract_evidence():
    candidate = plan()
    candidate["evidence"]["contract_digest"] = candidate["evidence"]["source_digest"]
    value, evidence, approvals = bundle(candidate)
    evidence = {candidate["evidence"]["source_digest"]: source(b"price")}
    assert p.validate_bindings(value, evidence_records=evidence, approval_records=approvals) == value


def test_window_example_and_reserve_is_h_not_e():
    result = p.reservation(bundle()[0], queue_sec=600, verify_sec=1800, grant_micro_usd=1000000)
    assert result == {"envelope_micro_usd": 846000, "hold_micro_usd": 1000000,
                      "billable_sec": 2820, "billing_units": 2820}
    assert p.reservation(bundle()[0], queue_sec=600, verify_sec=1800,
                         grant_micro_usd=846000)["envelope_micro_usd"] == 846000
    with pytest.raises(c.ContractError, match="exceeds verification reserve"):
        p.reservation(bundle()[0], queue_sec=600, verify_sec=1800, grant_micro_usd=845999)


@pytest.mark.parametrize("unit,minimum,fixed,rate,q,v,pad,cleanup", [
    (60, 0, 7, 101, 60, 1, 0, 0), (60, 3601, 17, 101, 60, 1, 0, 0),
    (1, 86400, 10**9, 10**9, 3600, 18000, 3600, 3600),
    (3600, 0, 1, 0, 60, 60, 0, 0), (1, 0, 0, 0, 60, 1, 0, 0)])
def test_rounding_minimum_fixed_fee_and_maximum_supported_price(unit, minimum, fixed, rate, q, v, pad, cleanup):
    candidate = plan()
    candidate["price"] = dict(unit_sec=unit, min_billed_sec=minimum, fixed_micro_usd=fixed, unit_micro_usd=rate)
    candidate["headroom"] = dict(provision_sec=pad, cleanup_sec=cleanup)
    result = p.reservation(bundle(candidate)[0], queue_sec=q, verify_sec=v, grant_micro_usd=p.MAX_INT)
    fraction = Fraction(max(pad + q + v + cleanup, minimum), unit)
    units = -(-fraction.numerator // fraction.denominator)
    assert result["envelope_micro_usd"] == fixed + units * rate
    assert result["billing_units"] == units
    assert result["billable_sec"] == units * unit
    assert result["hold_micro_usd"] == p.MAX_INT
    assert result["envelope_micro_usd"] <= p.MAX_INT


@pytest.mark.parametrize("args", [dict(queue_sec=59), dict(queue_sec=3601), dict(queue_sec=True),
    dict(verify_sec=0), dict(verify_sec=21001), dict(verify_sec=1.5), dict(grant_micro_usd=0),
    dict(grant_micro_usd=p.MAX_INT + 1), dict(grant_micro_usd=True)])
def test_reservation_input_limits(args):
    params = dict(queue_sec=600, verify_sec=1800, grant_micro_usd=1000000)
    params.update(args)
    with pytest.raises(c.ContractError):
        p.reservation(bundle()[0], **params)


def test_pricing_does_not_assert_provider_support_or_time_validity():
    candidate = plan()
    candidate["contract"]["create_deadline"] = False
    candidate.update(valid_from=1, not_after=2)
    result = p.reservation(bundle(candidate)[0], queue_sec=600, verify_sec=1800, grant_micro_usd=1000000)
    assert result["envelope_micro_usd"] == 846000


@pytest.mark.parametrize("key,bad", [("schema", True), ("kind", "other"), ("principal_id", ""),
    ("principal_id", "é" * 65), ("candidate_digest", "sha256:bad"), ("approved_at", -1),
    ("approved_at", p.MAX_INT + 1)])
def test_approval_record_rejects_invalid_fields_directly(key, bad):
    value = next(iter(bundle()[2].values()))
    value[key] = bad
    with pytest.raises(c.ContractError):
        p.approval(value)


@pytest.mark.parametrize("validator,record", [(p.evidence, source(b"source")),
    (p.approval, next(iter(bundle()[2].values()))), (p.profile, bundle()[0])])
def test_all_record_kinds_reject_unknown_and_missing_keys(validator, record):
    for remove in (True, False):
        value = copy.deepcopy(record)
        if remove:
            value.pop("schema")
        else:
            value["unreviewed"] = "ignored"
        with pytest.raises(c.ContractError):
            validator(value)


@pytest.mark.parametrize("provider", ["", " ", "x" * 65, None, False])
def test_invalid_evidence_provider(provider):
    value = source(b"source")
    value["provider"] = provider
    with pytest.raises(c.ContractError):
        p.evidence(value)


@pytest.mark.parametrize("skew,visibility", [(0, 0), (60, 300), (300, 900)])
def test_name_retention_lower_bound_tracks_the_full_horizon(skew, visibility):
    value = plan()
    value["contract"].update(clock_skew_sec=skew, visibility_sec=visibility,
                             name_retention_sec=300 + skew + visibility)
    assert p.candidate(value) == value
    value["contract"]["name_retention_sec"] -= 1
    with pytest.raises(c.ContractError, match="name retention"):
        p.candidate(value)


@pytest.mark.parametrize("field", ["evidence_records", "approval_records"])
@pytest.mark.parametrize("bad", [None, [], True])
def test_linked_record_containers_must_be_mappings(field, bad):
    value, evidence, approvals = bundle()
    args = dict(evidence_records=evidence, approval_records=approvals)
    args[field] = bad
    with pytest.raises(c.ContractError):
        p.validate_bindings(value, **args)


def test_valid_approval_id_for_another_candidate_cannot_approve_this_profile():
    value, evidence, approvals = bundle()
    original = approvals.pop(next(iter(approvals)))
    foreign_plan = plan()
    foreign_plan["price"]["unit_micro_usd"] = 1
    foreign = {**original, "candidate_digest": p.candidate_digest(foreign_plan)}
    approvals[p.approval_id(foreign)] = foreign
    value["approvals"]["ids"] = sorted(approvals)
    assert p.profile(value) == value  # Well-formed IDs alone do not establish linkage.
    with pytest.raises(c.ContractError, match="candidate mismatch"):
        p.validate_bindings(value, evidence_records=evidence, approval_records=approvals)


def test_same_second_capture_and_approval_is_valid_but_times_do_not_change_approval_identity():
    value, evidence, approvals = bundle()
    for record in evidence.values():
        record["captured_at"] = 100
    assert p.validate_bindings(value, evidence_records=evidence, approval_records=approvals) == value
    record = next(iter(approvals.values()))
    assert p.approval_id(record) == p.approval_id({**record, "approved_at": 101})
