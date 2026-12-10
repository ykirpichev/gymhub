"""Schema-2 budget ledger (verification-window.md, acceptance tests 6-14 and 22) on synthetic records.

Freeze and admission still refuse schema 2, so `seed` writes a coherent frozen v2 edition, bound
admission ledger and intent directly, and `receive` writes the journal receipt. These fixtures are
test-only; nothing here migrates, freezes or admits a real v2 edition, or starts any resource.
Numbers follow the design's examples: C = 5M, H = 1M, Q = 600, V = 1800, admitted at 10 000, D = 13 600.
"""

import copy
import json
from concurrent.futures import ThreadPoolExecutor

import pytest

from gymhub.envtasks.benchmarks import (admission as a, budgets as b, budgets_v2 as v, completion as q,
                                        contracts as c, editions as e, persistence as p)
from tests.test_benchmark_budgets import attempt  # noqa: F401  (schema-1 fixture)
from tests.test_benchmark_contracts import policy, store, task  # noqa: F401

C, H, Q, V, ADMITTED, D = 5_000_000, 1_000_000, 600, 1800, 10_000, 13_600
ENVELOPE = 846_000  # rate 300 * (120 + 600 + 1800 + 300), the design's reviewed example
ARTIFACT = "sha256:" + "d" * 64


def seed(store, task, *, cap=C, grant=H, queue=Q, verify=V, wall=3600, starts_at=9_000, bound_at=ADMITTED,
         ends_at=D, edition="window", request_key="start-1"):
    """Synthetic frozen schema-2 edition + bound admission + intent (test-only; freeze refuses v2)."""
    manifest = copy.deepcopy(task)
    manifest["environment"]["limits"].update(verify_sec=verify, wall_sec=wall)
    published = e.publish_task(store, manifest)
    rules = {**policy(manifest), "schema": 2, "starts_at": starts_at, "ends_at": ends_at,
             "budget": {"wall_sec": wall, "compute_micro_usd": cap, "model_micro_usd": 0},
             "verification": {"rule": v.RULE, "queue_sec": queue, "max_grants": 1, "grant_micro_usd": grant,
                              "reverification": {"max_per_session": 0, "compute_micro_usd": 0}}}
    draft = e.save_draft(store, edition, rules)
    store.set(e.EDITIONS, edition, {**draft, "state": "frozen"})
    context = a._frozen_context(store, edition, "entrant", published["id"], schema=2)[0]
    ledger_id, request_id = a._ledger_id(context), a._hash({"request_key": request_key})
    sid = a._session_id(ledger_id, request_id)
    deadline = min(bound_at + context["constraints"]["wall_sec"], ends_at)
    entry = {"state": "bound", "reserved_at": bound_at - 1, "expires_at": bound_at + 1, "bound_at": bound_at,
             "deadline": deadline, "released_at": 0, "session_id": sid}
    ledger = a._ledger({"schema": 1, "kind": "benchmark_admission_ledger", "id": ledger_id, "context": context,
                        "entries": {request_id: entry}}, ledger_id)
    store.set(a.LEDGERS, ledger_id, ledger)
    intent = {"schema": 1, "kind": "benchmark_session_intent", "session_id": sid, "ledger_id": ledger_id,
              "reservation_id": request_id,
              **{key: context[key] for key in ("edition_id", "entrant_id", "task_version_id", "policy_digest")},
              "admitted_at": bound_at, "deadline": deadline, "constraints": context["constraints"]}
    store.set(a.INTENTS, sid, intent)
    return {"sid": sid, "ledger_id": ledger_id, "reservation_id": request_id, "deadline": deadline}


def receive(store, seeded, at, artifact=ARTIFACT):
    """Synthetic accepted receipt (persistence.receive refuses v2 sessions)."""
    store.set(p.JOURNALS, seeded["sid"], {
        "schema": 1, "kind": "benchmark_result_journal", "session_id": seeded["sid"],
        "ledger_id": seeded["ledger_id"], "reservation_id": seeded["reservation_id"],
        "receipt": {"artifact_digest": artifact, "submitted_at": at}, "head": None, "records": []})


@pytest.fixture
def v2(store, task):
    return store, seed(store, task)["sid"]


def ws(store, sid, key, amount, *, at=ADMITTED, lease_sec=3600, resource=None):
    return v.hold_workspace(store, sid, key, resource or key, amount, at=at, lease_sec=lease_sec)


def vh(store, sid, *, at, envelope=ENVELOPE):
    return v.hold_verification(store, sid, envelope_micro_usd=envelope, at=at)


def verification_with_receipt(store, sid, *, received=10_100, at=10_200):
    receive(store, {"sid": sid, **_ids(store, sid)}, received)
    return vh(store, sid, at=at)


def _ids(store, sid):
    intent = store.get(a.INTENTS, sid)
    return {"ledger_id": intent["ledger_id"], "reservation_id": intent["reservation_id"]}


# Context: private v2 reader, unchanged v1 wrapper and helpers.

def test_v1_wrappers_and_creation_helpers_still_refuse_a_v2_session(v2):
    store, sid = v2
    intent = store.get(a.INTENTS, sid)
    scope = (intent["edition_id"], intent["entrant_id"], intent["task_version_id"])
    context, policy_doc, manifest = a._frozen_context(store, *scope, schema=2)
    assert set(context) == set(store.get(a.LEDGERS, intent["ledger_id"])["context"])  # schema-1 shape
    assert policy_doc["schema"] == 2 and manifest["environment"]["limits"]["verify_sec"] == V
    with pytest.raises(c.ContractError):
        a._frozen_context(store, *scope, schema=3)
    refusals = [lambda: a._context(store, *scope),
                lambda: a.reserve(store, scope[0], "entrant", scope[2], "another", at=ADMITTED),
                lambda: b.hold(store, sid, "k", "r", 1, at=ADMITTED),
                lambda: b.read(store, sid),
                lambda: p.receive(store, intent["ledger_id"], intent["reservation_id"], ARTIFACT,
                                  entrant_id="entrant", at=ADMITTED)]
    for refuse in refusals:
        with pytest.raises(e.Conflict, match="admission is not enabled"):
            refuse()
    assert store.get(b.BUDGETS, sid) is None and store.get(p.JOURNALS, sid) is None
    assert store.get(q.JOBS, q.job_id(sid, None)) is None


def test_v1_completion_create_refuses_v2_even_with_a_valid_authorization(v2):
    store, sid = v2
    intent = store.get(a.INTENTS, sid)
    receive(store, {"sid": sid, **_ids(store, sid)}, 10_100)
    held = vh(store, sid, at=10_200)
    auth = {"worker_id": "worker", "destination_id": "host", "deployment_digest": "sha256:" + "a" * 64,
            "artifact_ref": "blob", "hold_id": held["hold_id"], "expires_at": held["expires_at"]}
    with pytest.raises(e.Conflict, match="admission is not enabled"):
        q.create(store, intent["ledger_id"], intent["reservation_id"], expected_head=None, reason="initial",
                 authorization=auth, at=10_201)
    assert store.get(q.JOBS, q.job_id(sid, None)) is None


def test_v2_helpers_refuse_a_v1_session_and_each_schema_refuses_the_others_ledger(attempt, task):
    store, sid = attempt
    held = b.hold(store, sid, "sandbox", "sandbox", 100, at=112)
    before = store.get(b.BUDGETS, sid)
    for refuse in (lambda: v.read(store, sid), lambda: v.fence(store, sid, "cancelled", at=120),
                   lambda: ws(store, sid, "k", 1, at=112), lambda: vh(store, sid, at=120),
                   lambda: v.settle(store, sid, held["hold_id"], 1, stop_evidence="stopped", at=120)):
        with pytest.raises(e.Conflict, match="schema-2"):
            refuse()
    assert store.get(b.BUDGETS, sid) == before  # never upgraded
    # A v1 ledger under a v2 session, and a v2 ledger under a v1 session, are both refused.
    other = seed(store, task, edition="window-two")["sid"]
    store.set(b.BUDGETS, other, {**before, "session_id": other})
    with pytest.raises(c.ContractError, match="budget ledger v2"):
        v.read(store, other)
    store.set(b.BUDGETS, other, {**before, "session_id": other, "schema": 2})  # v1 shape relabelled
    with pytest.raises(c.ContractError):
        v.read(store, other)
    store.delete(b.BUDGETS, other)
    ws(store, other, "x", 1)
    store.set(b.BUDGETS, sid, {**store.get(b.BUDGETS, other), "session_id": sid})
    with pytest.raises(c.ContractError):
        b.read(store, sid)


def test_admission_read_rechecks_the_window_bound_of_a_tampered_frozen_record(store, task):
    sid = seed(store, task, verify=19_000)["sid"]  # 600 + 19 000 <= 21 600
    edition = store.get(e.EDITIONS, "window")
    edition["policy"]["verification"]["queue_sec"] = 3600  # 22 600 > 21 600
    edition["policy_digest"] = c.digest(edition["policy"])
    store.set(e.EDITIONS, "window", edition)
    with pytest.raises(c.ContractError, match="six hours"):
        ws(store, sid, "k", 1)
    with pytest.raises(c.ContractError, match="six hours"):
        v.fence(store, sid, "cancelled", at=ADMITTED)
    assert store.get(b.BUDGETS, sid) is None


# Ledger creation, reserve and the verification hold.

def test_first_write_creates_a_schema2_ledger_with_derived_terms(v2):
    store, sid = v2
    held = ws(store, sid, "sandbox", 1000, lease_sec=600)
    assert (held["kind"], held["job_id"], held["expires_at"], held["window"], held["fence"]) == (
        "workspace", None, ADMITTED + 600, None, None)
    doc = store.get(b.BUDGETS, sid)
    assert (doc["schema"], doc["kind"], doc["deadline"], doc["window"], doc["fence"]) == (2, "benchmark_budget", D, None, None)
    assert doc["terms"] == {"rule": v.RULE, "verify_sec": V, "queue_sec": Q, "max_grants": 1, "grant_micro_usd": H}
    use = v.read(store, sid)
    assert (use["held_micro_usd"], use["reserved_micro_usd"], use["model_micro_usd"]) == (1000, H, None)


def test_workspace_holds_keep_exactly_h_free_until_the_verification_hold(v2):
    store, sid = v2
    with pytest.raises(e.Conflict, match="exhausted"):
        ws(store, sid, "big", C - H + 1)
    first = ws(store, sid, "big", C - H)
    with pytest.raises(e.Conflict, match="exhausted"):
        ws(store, sid, "one", 1)
    v.settle(store, sid, first["hold_id"], 3_000_000, stop_evidence="stopped", at=10_050)
    held = verification_with_receipt(store, sid)
    assert held["micro_usd"] == H and v.read(store, sid)["reserved_micro_usd"] == 0
    ws(store, sid, "rest", C - 3_000_000 - H, at=10_300)  # the reserve term is now 0: K = C exactly
    with pytest.raises(e.Conflict, match="exhausted"):
        ws(store, sid, "one", 1, at=10_301)
    assert v.read(store, sid)["over"] == []


def test_example_a_last_second_receipt_verified_after_d(v2):
    store, sid = v2
    with pytest.raises(e.Conflict, match="exhausted"):
        ws(store, sid, "sandbox", 4_000_001)
    sandbox = ws(store, sid, "sandbox", 4_000_000)
    assert sandbox["expires_at"] == D
    receive(store, {"sid": sid, **_ids(store, sid)}, D - 1)
    assert v.teardown(store, sid, at=D) == [{"hold_id": sandbox["hold_id"], "kind": "workspace", "job_id": None,
                                             "resource": "sandbox", "state": "expired"}]
    v.settle(store, sid, sandbox["hold_id"], 3_600_000, stop_evidence="stopped", at=13_610)
    held = vh(store, sid, at=13_700)
    ids = v.verification_identity(sid)
    assert held["window"] == {"window_id": held["window"]["window_id"], "artifact_digest": ARTIFACT,
                              "submitted_at": D - 1, "start_by": 14_199, "deadline": 15_999}
    assert held["window"]["window_id"] == "bw_" + a._hash({"session_id": sid, "artifact_digest": ARTIFACT,
                                                             "submitted_at": D - 1})
    assert (held["hold_id"], held["job_id"], held["resource"], held["kind"]) == (
        ids["hold_id"], q.job_id(sid, None), q.hold_key(q.job_id(sid, None)), "verification")
    assert ids["hold_id"] == a._hash({"hold_key": q.hold_key(ids["job_id"])})
    assert (held["micro_usd"], held["held_at"], held["expires_at"]) == (H, 13_700, 15_999)
    assert v.teardown(store, sid, at=15_998) == []  # never listed at D alone
    with pytest.raises(e.Conflict, match="early verification settlement"):
        v.settle(store, sid, held["hold_id"], 700_000, stop_evidence="stopped", at=15_100)
    stop = v.teardown(store, sid, at=15_999)
    assert stop == [{"hold_id": ids["hold_id"], "kind": "verification", "job_id": ids["job_id"],
                     "resource": ids["resource"], "state": "expired"}]
    assert v.read(store, sid)["compute_micro_usd"] == 4_600_000  # charged in full until measured
    late = v.settle(store, sid, held["hold_id"], 700_000, stop_evidence="stopped", at=16_000)
    assert (late["state"], late["charged"], late["settled_at"]) == ("settled", 700_000, 16_000)
    assert v.settle(store, sid, held["hold_id"], 700_000, stop_evidence="stopped", at=16_001) == late
    with pytest.raises(e.Conflict, match="different cost"):
        v.settle(store, sid, held["hold_id"], 700_001, stop_evidence="stopped", at=16_001)
    use = v.read(store, sid)
    assert (use["compute_micro_usd"], use["held_micro_usd"], use["over"]) == (4_300_000, 0, [])
    assert use["by_kind"]["verification"] == {"compute_micro_usd": 700_000, "held_micro_usd": 0, "holds": 1}
    assert v.teardown(store, sid, at=16_002) == []


def test_verification_hold_after_d_may_outlive_the_workspace_lease_bound(store, task):
    seeded = seed(store, task, verify=5000)
    sid = seeded["sid"]
    with pytest.raises(e.Conflict, match="receipt"):
        vh(store, sid, at=ADMITTED)
    assert store.get(b.BUDGETS, sid) is None
    receive(store, seeded, D - 1)
    with pytest.raises(e.Conflict, match="precedes the receipt"):
        vh(store, sid, at=D - 2)
    held = vh(store, sid, at=D + 1)
    assert held["expires_at"] == D - 1 + 600 + 5000 and held["expires_at"] - held["held_at"] > v.MAX_LEASE_SEC


@pytest.mark.parametrize("offset, ok", [(Q - 1, True), (Q, False)])
def test_verification_hold_must_start_before_s(v2, offset, ok):
    store, sid = v2
    receive(store, {"sid": sid, **_ids(store, sid)}, 10_100)
    if ok:
        assert vh(store, sid, at=10_100 + offset)["state"] == "held"
    else:
        with pytest.raises(e.Conflict, match="start allowance"):
            vh(store, sid, at=10_100 + offset)


def test_verification_hold_refusals(v2):
    store, sid = v2
    receive(store, {"sid": sid, **_ids(store, sid)}, 10_100)
    ids = v.verification_identity(sid)
    with pytest.raises(e.Conflict, match="envelope exceeds"):
        vh(store, sid, at=10_200, envelope=H + 1)
    for bad in (-1, True, 2**63, None, 1.0):
        with pytest.raises(c.ContractError):
            vh(store, sid, at=10_200, envelope=bad)
    with pytest.raises(e.Conflict, match="reserved"):  # hold key of the verification
        v.hold_workspace(store, sid, ids["hold_key"], "sandbox", 1, at=10_200)
    with pytest.raises(e.Conflict, match="reserved"):  # its provider resource ID
        v.hold_workspace(store, sid, "sandbox", ids["resource"], 1, at=10_200)
    assert store.get(b.BUDGETS, sid) is None
    first = vh(store, sid, at=10_200)
    assert vh(store, sid, at=10_300, envelope=0) == first  # one hold; a replay never holds twice
    assert len(store.get(b.BUDGETS, sid)["holds"]) == 1
    with pytest.raises(e.Conflict, match="deadline"):
        ws(store, sid, "late", 1, at=D)


def test_workspace_slots_keep_one_for_verification(v2):
    store, sid = v2
    for i in range(v.MAX_WORKSPACE_HOLDS):
        ws(store, sid, f"k{i}", 0)
    with pytest.raises(e.Conflict, match="slots are full"):
        ws(store, sid, "one-more", 0)
    assert verification_with_receipt(store, sid)["state"] == "held"
    assert len(store.get(b.BUDGETS, sid)["holds"]) == v.MAX_HOLDS


def test_example_b_per_hold_overrun_uses_the_reserve_without_over(v2):
    store, sid = v2
    sandbox = ws(store, sid, "sandbox", 4_000_000)
    v.settle(store, sid, sandbox["hold_id"], 4_200_000, stop_evidence="stopped", at=10_050)
    use = v.read(store, sid)
    assert (use["overrun_micro_usd"], use["over"], use["compute_micro_usd"]) == (200_000, [], 4_200_000)
    with pytest.raises(e.Conflict, match="cannot fit"):
        verification_with_receipt(store, sid)
    assert v.read(store, sid)["by_kind"]["verification"]["holds"] == 0


def test_aggregate_over_cap_sets_over(v2):
    store, sid = v2
    sandbox = ws(store, sid, "sandbox", 4_000_000)
    v.settle(store, sid, sandbox["hold_id"], 5_000_001, stop_evidence="never_launched", at=10_050)
    use = v.read(store, sid)
    assert use["over"] == ["compute_micro_usd"] and use["overrun_micro_usd"] == 1_000_001


def test_derived_window_overflow_is_refused_before_any_write(store, task):
    top = 2**63
    seeded = seed(store, task, starts_at=top - 10_000, bound_at=top - 5_000, ends_at=top - 1)
    receive(store, seeded, seeded["deadline"] - 1)  # S fits, VD = s + Q + V does not
    with pytest.raises(c.ContractError, match="64-bit"):
        vh(store, seeded["sid"], at=seeded["deadline"])
    assert store.get(b.BUDGETS, seeded["sid"]) is None


def test_amount_bounds_and_exact_sums_over_maximal_holds(v2):
    store, sid = v2
    for bad in (2**63, -1, True):
        with pytest.raises(c.ContractError):
            ws(store, sid, "k", bad)
    held = [ws(store, sid, f"k{i}", 0) for i in range(v.MAX_WORKSPACE_HOLDS)]
    with pytest.raises(c.ContractError):
        v.settle(store, sid, held[0]["hold_id"], 2**63, stop_evidence="stopped", at=10_001)
    v.settle(store, sid, held[0]["hold_id"], 2**63 - 1, stop_evidence="stopped", at=10_001)
    before = store.get(b.BUDGETS, sid)
    with pytest.raises(c.ContractError):
        v.settle(store, sid, held[1]["hold_id"], 1, stop_evidence="stopped", at=10_001)
    assert store.get(b.BUDGETS, sid) == before
    use = v.read(store, sid)
    assert use["compute_micro_usd"] == use["overrun_micro_usd"] == 2**63 - 1
    assert use["over"] == ["compute_micro_usd"]
    with pytest.raises(e.Conflict, match="cannot fit"):
        verification_with_receipt(store, sid)


# Fence, teardown and settlement.

def test_fence_before_any_hold_refuses_later_holds_and_keeps_the_first_reason(v2):
    store, sid = v2
    with pytest.raises(e.Conflict, match="before admission"):
        v.fence(store, sid, "cancelled", at=ADMITTED - 1)
    assert store.get(b.BUDGETS, sid) is None
    assert v.fence(store, sid, "cancelled", at=10_001) == {"reason": "cancelled", "at": 10_001}
    doc = store.get(b.BUDGETS, sid)
    assert doc["holds"] == {} and doc["schema"] == 2
    receive(store, {"sid": sid, **_ids(store, sid)}, 10_100)
    with pytest.raises(e.Conflict, match="fenced"):
        ws(store, sid, "sandbox", 1, at=10_200)
    with pytest.raises(e.Conflict, match="fenced"):
        vh(store, sid, at=10_200)
    for reason, at in (("account_deleted", 10_500), ("cancelled", 10_000), ("cancelled", 10_002)):
        assert v.fence(store, sid, reason, at=at) == {"reason": "cancelled", "at": 10_001}
    for bad in ("", "other", None):
        with pytest.raises(c.ContractError):
            v.fence(store, sid, bad, at=10_600)
    assert v.read(store, sid)["fence"] == {"reason": "cancelled", "at": 10_001}
    assert store.get(b.BUDGETS, sid)["holds"] == {}


def test_fence_lists_every_open_hold_but_verification_settles_only_after_vd(v2):
    store, sid = v2
    sandbox = ws(store, sid, "sandbox", 100)
    held = verification_with_receipt(store, sid)  # VD = 10 100 + 600 + 1800 = 12 500
    assert v.teardown(store, sid, at=10_300) == []
    v.fence(store, sid, "account_deleted", at=10_300)
    listed = v.teardown(store, sid, at=10_301)
    assert [(x["kind"], x["state"]) for x in listed] == [
        (h["kind"], "held") for h in sorted([sandbox, held], key=lambda h: h["hold_id"])]
    # Replays only recover accounting, with the fence visible to the caller.
    assert ws(store, sid, "sandbox", 100, at=10_302)["fence"]["reason"] == "account_deleted"
    assert vh(store, sid, at=10_302)["fence"]["reason"] == "account_deleted"
    v.settle(store, sid, sandbox["hold_id"], 50, stop_evidence="stopped", at=10_303)  # workspace: unchanged
    with pytest.raises(e.Conflict, match="early verification settlement"):
        v.settle(store, sid, held["hold_id"], None, stop_evidence="never_launched", at=12_499)
    assert v.read(store, sid)["held_micro_usd"] == H  # a hold without a job stays reserved until VD
    done = v.settle(store, sid, held["hold_id"], None, stop_evidence="never_launched", at=12_500)
    assert (done["state"], done["charged"]) == ("settled", H)
    assert v.teardown(store, sid, at=12_501) == []


@pytest.mark.parametrize("evidence", [None, "", "running", True])
def test_settlement_requires_explicit_stop_evidence(v2, evidence):
    store, sid = v2
    sandbox = ws(store, sid, "sandbox", 100)
    with pytest.raises(c.ContractError, match="evidence"):
        v.settle(store, sid, sandbox["hold_id"], 1, stop_evidence=evidence, at=10_001)
    assert v.read(store, sid)["held_micro_usd"] == 100


def test_model_spend_stays_null_until_declared(v2):
    store, sid = v2
    ws(store, sid, "sandbox", 1)
    assert v.read(store, sid)["model_micro_usd"] is None
    assert v.declare_model(store, sid, "agent", 5, at=10_001)["model_micro_usd"] == 5
    assert v.read(store, sid)["over"] == ["model_micro_usd"]  # the fixture's model cap is 0


# Tampering: every operation refuses and writes nothing.

def _set(path, value):
    def change(doc, ids):
        target = doc
        for key in path[:-1]:
            target = target[ids.get(key, key)]
        target[path[-1]] = value
    return change


def _pop(path):
    def change(doc, ids):
        target = doc
        for key in path[:-1]:
            target = target[ids.get(key, key)]
        target.pop(path[-1])
    return change


TAMPER = {
    "schema-1": _set(("schema",), 1),
    "extra-key": _set(("extra",), 0),
    "terms-queue": _set(("terms", "queue_sec"), Q + 1),
    "terms-grant": _set(("terms", "grant_micro_usd"), H - 1),
    "terms-rule": _set(("terms", "rule"), "post-submission-window@2"),
    "window-time": _set(("window", "submitted_at"), 10_099),
    "window-digest": _set(("window", "artifact_digest"), "sha256:" + "f" * 64),
    "window-start": _set(("window", "start_by"), 10_701),
    "window-deadline": _set(("window", "deadline"), 12_501),
    "window-id": _set(("window", "window_id"), "bw_" + "0" * 64),
    "window-cleared": _set(("window",), None),
    "window-without-hold": lambda doc, ids: doc["holds"].pop(ids["VER"]),
    "model-total-overflow": _set(("model",), {"one": 2**63 - 1, "two": 1}),
    "fence-reason": _set(("fence",), {"reason": "paused", "at": 10_300}),
    "fence-shape": _set(("fence",), {"reason": "cancelled"}),
    "fence-time": _set(("fence",), {"reason": "cancelled", "at": True}),
    "hold-kind": _set(("holds", "VER", "kind"), "replacement"),
    "hold-job": _set(("holds", "VER", "job_id"), "bj_" + "0" * 64),
    "hold-resource": _set(("holds", "VER", "resource"), "elsewhere"),
    "hold-amount": _set(("holds", "VER", "micro_usd"), H - 1),
    "hold-expiry": _set(("holds", "VER", "expires_at"), 12_499),
    # A stored early settlement is now reachable (through a stopped job snapshot), so it is not
    # corrupt by itself; a settlement before its hold, or with a wrong charge, still is.
    "hold-settled-before-held": lambda doc, ids: doc["holds"][ids["VER"]].update(
        state="settled", settled_at=10_199, measured=1, charged=1),
    "hold-settled-wrong-charge": lambda doc, ids: doc["holds"][ids["VER"]].update(
        state="settled", settled_at=10_400, measured=1, charged=2),
    "workspace-job": _set(("holds", "WS", "job_id"), "bj_" + "0" * 64),
    "workspace-as-verification": _set(("holds", "WS", "kind"), "verification"),
    "hold-missing-field": _pop(("holds", "WS", "kind")),
}


def _tampered_ops(store, sid, ids):
    return {
        "hold_workspace": lambda: ws(store, sid, "new", 1, at=10_400),
        "hold_verification": lambda: vh(store, sid, at=10_400),
        "settle": lambda: v.settle(store, sid, ids["WS"], 1, stop_evidence="stopped", at=10_400),
        "fence": lambda: v.fence(store, sid, "cancelled", at=10_400),
        "teardown": lambda: v.teardown(store, sid, at=10_400),
        "declare_model": lambda: v.declare_model(store, sid, "agent", 1, at=10_400),
        "read": lambda: v.read(store, sid),
    }


@pytest.fixture
def windowed(v2):
    store, sid = v2
    sandbox = ws(store, sid, "sandbox", 100)
    held = verification_with_receipt(store, sid)
    return store, sid, {"WS": sandbox["hold_id"], "VER": held["hold_id"]}


@pytest.mark.parametrize("op", ["hold_workspace", "hold_verification", "settle", "fence", "teardown",
                                "declare_model", "read"])
@pytest.mark.parametrize("name", sorted(TAMPER))
def test_every_operation_refuses_a_tampered_ledger_and_writes_nothing(windowed, name, op):
    store, sid, ids = windowed
    doc = store.get(b.BUDGETS, sid)
    if name.startswith("fence-"):
        doc["fence"] = {"reason": "cancelled", "at": 10_300}
    TAMPER[name](doc, ids)
    store.set(b.BUDGETS, sid, doc)
    with pytest.raises((e.Conflict, c.ContractError)):
        _tampered_ops(store, sid, ids)[op]()
    assert store.get(b.BUDGETS, sid) == doc


@pytest.mark.parametrize("journal", ["other-artifact", "later-receipt", "deleted"])
@pytest.mark.parametrize("op", ["hold_workspace", "hold_verification", "settle", "fence", "teardown", "read"])
def test_a_changed_receipt_no_longer_matches_the_window(windowed, journal, op):
    store, sid, ids = windowed
    before = store.get(b.BUDGETS, sid)
    if journal == "deleted":
        store.delete(p.JOURNALS, sid)
    else:
        receive(store, {"sid": sid, **_ids(store, sid)}, 10_101 if journal == "later-receipt" else 10_100,
                artifact=ARTIFACT if journal == "later-receipt" else "sha256:" + "f" * 64)
    with pytest.raises(e.Conflict, match="window no longer matches|requires an accepted artifact receipt"):
        _tampered_ops(store, sid, ids)[op]()
    assert store.get(b.BUDGETS, sid) == before


@pytest.mark.parametrize("op", ["hold_workspace", "fence", "read"])
def test_operations_refuse_a_tampered_intent_or_admission(windowed, op):
    store, sid, ids = windowed
    before = store.get(b.BUDGETS, sid)
    intent = store.get(a.INTENTS, sid)
    store.set(a.INTENTS, sid, {**intent, "deadline": intent["deadline"] + 1})
    with pytest.raises((e.Conflict, c.ContractError)):
        _tampered_ops(store, sid, ids)[op]()
    store.set(a.INTENTS, sid, intent)
    ledger = store.get(a.LEDGERS, intent["ledger_id"])
    ledger["context"]["constraints"]["compute_micro_usd"] = C + 1
    store.set(a.LEDGERS, intent["ledger_id"], ledger)
    with pytest.raises((e.Conflict, c.ContractError)):
        _tampered_ops(store, sid, ids)[op]()
    assert store.get(b.BUDGETS, sid) == before


# Concurrency, response loss and pure callbacks (SQLite; the shared-backend versions are in
# tests/test_benchmark_firestore.py).

def _conflict_is_none(operation):
    try:
        return operation()
    except e.Conflict:
        return None


def test_concurrent_workspace_holds_never_take_the_verification_reserve(v2):
    store, sid = v2
    receive(store, {"sid": sid, **_ids(store, sid)}, 10_000)
    calls = [lambda n=n: ws(store, sid, f"k{n}", H, at=10_001) for n in range(16)]
    calls.insert(7, lambda: vh(store, sid, at=10_001))
    with ThreadPoolExecutor(8) as pool:
        got = list(pool.map(lambda call: _conflict_is_none(call), calls))
    won = [hold for hold in got if hold is not None]
    assert sorted(hold["kind"] for hold in won) == ["verification"] + ["workspace"] * 4
    use = v.read(store, sid)
    assert use["held_micro_usd"] == C and use["over"] == []


def test_concurrent_identical_verification_holds_commit_once(v2):
    store, sid = v2
    receive(store, {"sid": sid, **_ids(store, sid)}, 10_000)
    with ThreadPoolExecutor(8) as pool:
        got = list(pool.map(lambda n: vh(store, sid, at=10_001 + n), range(8)))
    assert all(hold == got[0] for hold in got)
    assert len(store.get(b.BUDGETS, sid)["holds"]) == 1


def test_verification_hold_survives_response_loss(v2):
    store, sid = v2
    receive(store, {"sid": sid, **_ids(store, sid)}, 10_000)
    transact = store.transact

    def lost(collection, identity, fn):
        transact(collection, identity, fn)
        raise RuntimeError("reply lost after commit")

    store.transact = lost
    try:
        with pytest.raises(RuntimeError):
            vh(store, sid, at=10_001)
    finally:
        store.transact = transact
    committed = store.get(b.BUDGETS, sid)
    assert vh(store, sid, at=10_700)["held_at"] == 10_001  # after S, the replay still recovers it
    assert store.get(b.BUDGETS, sid) == committed


def test_callbacks_are_pure_under_retry(v2, monkeypatch):
    store, sid = v2
    real = store.transact

    def twice(collection, doc_id, fn):
        before = store.get(collection, doc_id)
        snapshot = json.dumps(before, sort_keys=True)
        fn(before)  # a Firestore retry runs the callback again on the same input
        assert json.dumps(before, sort_keys=True) == snapshot
        return real(collection, doc_id, fn)

    monkeypatch.setattr(store, "transact", twice)
    sandbox = ws(store, sid, "sandbox", 100)
    held = verification_with_receipt(store, sid)
    v.settle(store, sid, sandbox["hold_id"], 50, stop_evidence="stopped", at=10_201)
    v.declare_model(store, sid, "agent", 0, at=10_202)
    v.fence(store, sid, "cancelled", at=10_203)
    v.teardown(store, sid, at=12_500)
    v.settle(store, sid, held["hold_id"], 10, stop_evidence="stopped", at=12_501)
    assert v.read(store, sid)["compute_micro_usd"] == 60


def test_fence_on_a_fresh_ledger_is_pure_under_retry(v2, monkeypatch):
    store, sid = v2
    real = store.transact
    calls = []

    def twice(collection, doc_id, fn):
        first, second = fn(None), fn(None)
        assert first == second
        calls.append(first)
        return real(collection, doc_id, fn)

    monkeypatch.setattr(store, "transact", twice)
    v.fence(store, sid, "account_deleted", at=10_001)
    assert calls[0]["fence"] == {"reason": "account_deleted", "at": 10_001}


def test_model_aggregate_overflow_refuses_write(v2):
    store, sid = v2
    v.declare_model(store, sid, "one", 2**63 - 1, at=10_001)
    before = store.get(b.BUDGETS, sid)
    with pytest.raises(c.ContractError):
        v.declare_model(store, sid, "two", 1, at=10_002)
    assert store.get(b.BUDGETS, sid) == before
    c.canonical_json(v.read(store, sid))


@pytest.mark.parametrize("schema", [True, False, 1.0, 2.0, None])
def test_private_context_schema_is_strict(v2, schema):
    store, sid = v2
    with pytest.raises(c.ContractError, match="unsupported admission context schema"):
        a._frozen_context(store, "unused", "unused", "unused", schema=schema)
