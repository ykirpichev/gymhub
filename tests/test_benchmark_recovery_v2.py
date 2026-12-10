"""Per-record schema dispatch in publication recovery (schema 1 and schema 2 in one query).

Schema-2 jobs are synthetic: freeze and admission still refuse schema 2, so the frozen v2 edition,
admission, intent and receipt come from the test-only fixtures in tests/test_benchmark_budgets_v2.py.
These v2 sessions use small times so their due times interleave with the schema-1 arena (admitted
at 100, D = 160, receipt at 110, Q = 600, V = 1800: S = 710, VD = 2510). Nothing here freezes or
admits a real v2 edition, starts a verifier, schedules anything or calls a provider.
"""
import copy
import json
from pathlib import Path

import pytest
from google.api_core.exceptions import ServiceUnavailable

from gymhub.envtasks.benchmarks import (budgets as b, budgets_v2 as v, completion as q, completion_v2 as w,
                                        contracts as c, persistence as p, recovery as rec)
from tests.test_benchmark_budgets_v2 import receive, seed
from tests.test_benchmark_recovery import pending
from tests.test_benchmark_results import arena  # noqa: F401

TASK = Path(__file__).parent / "fixtures/benchmarks/task-v1.json"
RECEIVED, VD = 110, 110 + 600 + 1800


def accepted_v2(store, edition, *, accepted_at):
    """One accepted, publication-pending schema-2 job whose due time is `accepted_at`."""
    seeded = seed(store, json.loads(TASK.read_text()), starts_at=50, bound_at=100, ends_at=200, wall=60,
                  edition=edition)
    receive(store, seeded, RECEIVED)
    held = v.hold_verification(store, seeded["sid"], envelope_micro_usd=0, at=111)
    doc = w.create(store, seeded["ledger_id"], seeded["reservation_id"], at=111, authorization={
        "worker_id": "worker", "destination_id": "approved_host", "deployment_digest": "sha256:" + "a" * 64,
        "artifact_ref": "scoped_blob", "hold_id": held["hold_id"], "expires_at": held["expires_at"]})
    w.start(store, doc["id"], worker_id="worker", grant_id=doc["grant"]["id"], lease_id="lease", at=112,
            lease_sec=60)
    report = {"schema": 1, "kind": "benchmark_completion_delivery", "grant_id": doc["grant"]["id"],
              "outcome": {"status": "passed", "reward": None}, "evidence_digest": "sha256:" + "e" * 64}
    return w.accept(store, doc["id"], report, worker_id="worker", lease_id="lease", at=accepted_at)


def journal(store, doc):
    saved = store.get(p.JOURNALS, doc["binding"]["session_id"])
    return saved["records"] if saved else []


def budget(store, doc):
    return store.get(b.BUDGETS, doc["binding"]["session_id"])


@pytest.fixture
def mixed(arena):
    """Due order: v2 (119), two v1 (120, by ID), v2 (121); every job accepted and pending."""
    store, v1 = pending(arena, 2)
    first, last = accepted_v2(store, "window-a", accepted_at=119), accepted_v2(store, "window-b", accepted_at=121)
    order = [first, *v1, last]
    assert [doc["publication"]["next_at"] for doc in order] == [119, 120, 120, 121]
    assert [doc["schema"] for doc in order] == [2, 1, 1, 2]
    return store, order


def recorded(monkeypatch):
    """Wrap both publishers; recovery must resolve them (and the readers) at call time."""
    calls = []
    for module in (q, w):
        original = module.publish

        def publish(store, identity, *, at, module=module, original=original):
            calls.append((module.SCHEMA if module is w else 1, identity))
            return original(store, identity, at=at)
        monkeypatch.setattr(module, "publish", publish)
    return calls


def test_mixed_schemas_publish_in_due_order_one_item_page_at_a_time(mixed, monkeypatch):
    store, order = mixed
    budgets = [budget(store, doc) for doc in order]
    calls = recorded(monkeypatch)
    state, slices = None, []
    for at in range(130, 140):
        out = rec.run_slice(store, at=at, continuation=state, max_items=1)
        slices.append(out)
        assert out["counts"]["queries"] == 1 and out["counts"]["attempted"] <= 1
        state = out["continuation"]
        if out["reason"] == "exhausted":
            break
    assert [out["reason"] for out in slices] == ["item_limit"] * 4 + ["exhausted"]
    assert calls == [(doc["schema"], doc["id"]) for doc in order]
    assert [out["oldest_due_age_sec"] for out in slices] == [130 - 119, 131 - 120, 132 - 120, 133 - 121, None]
    assert all(out["continuation"]["cutoff"] == 130 for out in slices[:-1])  # one fixed cutoff
    for doc, before in zip(order, budgets):
        saved = store.get(q.JOBS, doc["id"])
        assert saved["status"] == "benchmark_done" and saved["schema"] == doc["schema"]
        assert journal(store, doc) == [doc["accepted"]["proposal"]]
        assert budget(store, doc) == before  # publication never settles or releases compute


def test_mixed_pages_respect_item_and_publish_bounds(mixed, monkeypatch):
    store, order = mixed
    calls = recorded(monkeypatch)
    first = rec.run_slice(store, at=130, max_items=3)
    assert first["reason"] == "item_limit" and len(calls) == 3
    assert first["counts"] == dict(queries=3, attempted=3, published=3, pending=0, blocked=0, changed=0)
    assert first["continuation"]["after"]["id"] == order[2]["id"]
    final = rec.run_slice(store, at=131, continuation=first["continuation"], max_items=3)
    assert final["reason"] == "exhausted" and final["counts"]["queries"] == 2 and len(calls) == 4


def test_v2_accepted_evidence_publishes_after_vd_cancel_and_fence(arena):
    store, _ = pending(arena, 0)
    doc = accepted_v2(store, "window-a", accepted_at=119)
    sid = doc["binding"]["session_id"]
    assert w.cancel(store, doc["id"], at=130)["status"] == "benchmark_finishing"  # accepted stays publishable
    v.fence(store, sid, "account_deleted", at=131)
    fenced = budget(store, doc)
    out = rec.run_slice(store, at=VD + 1)
    assert out["reason"] == "exhausted" and out["counts"]["published"] == 1
    assert store.get(q.JOBS, doc["id"])["status"] == "benchmark_done"
    assert journal(store, doc) == [doc["accepted"]["proposal"]]
    assert budget(store, doc) == fenced  # no ledger write: no hold release, settlement or teardown


@pytest.mark.parametrize("lost", [q.JOBS, p.JOURNALS])
def test_v2_lost_reply_recovers_without_a_second_revision(arena, lost):
    """The append or the job acknowledgement commits, then the reply is lost."""
    store, _ = pending(arena, 0)
    doc = accepted_v2(store, "window-a", accepted_at=119)
    transact = store.transact

    def lossy(collection, identity, fn):
        saved = transact(collection, identity, fn)
        if collection == lost:
            raise ServiceUnavailable("private backend diagnostic")
        return saved
    store.transact = lossy
    first = rec.run_slice(store, at=121)
    store.transact = transact
    assert "private" not in str(first)
    if lost == q.JOBS:  # acknowledgement lost: service backoff, the cursor is not consumed
        assert first["reason"] == "storage_unavailable" and first["continuation"]["after"] is None
        final = rec.run_slice(store, at=first["continuation"]["next_at"], continuation=first["continuation"])
        assert final["reason"] == "exhausted" and final["counts"]["attempted"] == 0  # already published
    else:  # append committed but reported transient: durable per-job backoff, later fresh scan
        assert first["reason"] == "exhausted" and first["counts"]["pending"] == 1
        assert store.get(q.JOBS, doc["id"])["publication"]["code"] == "storage_unavailable"
        final = rec.run_slice(store, at=123)
        assert final["counts"]["published"] == 1
    assert journal(store, doc) == [doc["accepted"]["proposal"]]
    assert store.get(q.JOBS, doc["id"])["publication"]["state"] == "published"


def test_old_schema1_checkpoint_resumes_into_mixed_work(arena):
    store, v1 = pending(arena, 2)
    old = rec.run_slice(store, at=130, max_items=1)["continuation"]
    assert set(old) == {"schema", "kind", "cutoff", "after", "failures", "next_at", "failed_at"}
    assert (old["schema"], old["kind"], old["after"]["id"]) == (1, "benchmark_recovery_scan", v1[0]["id"])
    # Schema-2 work appears after the saved cursor (before the cutoff) and before it.
    after = accepted_v2(store, "window-a", accepted_at=121)
    before = accepted_v2(store, "window-b", accepted_at=119)
    resumed = rec.run_slice(store, at=135, continuation=copy.deepcopy(old))
    assert resumed["reason"] == "exhausted" and resumed["counts"]["published"] == 2
    assert store.get(q.JOBS, after["id"])["status"] == "benchmark_done"
    assert store.get(q.JOBS, before["id"])["publication"]["state"] == "pending"  # waits for a fresh pass
    assert rec.run_slice(store, at=136)["counts"]["published"] == 1


def test_stuck_v2_work_does_not_starve_later_v1(mixed, monkeypatch):
    store, order = mixed
    v2_first, v1_a, v1_b, v2_last = order

    def failing(store, ledger_id, reservation_id, proposal, **kw):
        if proposal["session_id"] == v2_first["binding"]["session_id"]:
            raise p.HeadConflict("private conflict")
        raise p.TransientPublicationError("private outage")
    monkeypatch.setattr(p, "_append_v2", failing)
    out = rec.run_slice(store, at=130)
    assert out["reason"] == "exhausted"
    assert out["counts"] == dict(queries=5, attempted=4, published=2, pending=1, blocked=1, changed=0)
    assert out["blocked"] == [{"job_id": v2_first["id"], "code": "head_conflict"}]
    assert [store.get(q.JOBS, doc["id"])["status"] for doc in (v1_a, v1_b)] == ["benchmark_done"] * 2
    assert store.get(q.JOBS, v2_last["id"])["publication"]["next_at"] == 132  # durable per-job backoff
    assert "private" not in str(out)


def _set(path, value):
    def apply(doc):
        target = doc
        for key in path[:-1]:
            target = target[key]
        if value is KeyError:
            del target[path[-1]]
        else:
            target[path[-1]] = value
    return apply


TAMPERS = {
    "v1-schema-3": (1, _set(["schema"], 3)),
    "v1-schema-bool": (1, _set(["schema"], True)),
    "v1-schema-float": (1, _set(["schema"], 1.0)),
    "v1-schema-text": (1, _set(["schema"], "1")),
    "v1-schema-missing": (1, _set(["schema"], KeyError)),
    "v1-relabelled-2": (1, _set(["schema"], 2)),
    "v1-proposal": (1, _set(["accepted", "proposal", "outcome", "status"], "failed")),
    "v2-schema-3": (3, _set(["schema"], 3)),
    "v2-schema-bool": (3, _set(["schema"], True)),
    "v2-schema-float": (3, _set(["schema"], 2.0)),
    "v2-relabelled-1": (3, _set(["schema"], 1)),
    "v2-window": (3, _set(["binding", "window", "start_by"], 711)),
    "v2-proposal": (3, _set(["accepted", "proposal", "outcome", "status"], "failed")),
    "v2-grant": (3, _set(["grant", "verification_deadline"], VD + 1)),
}


@pytest.mark.parametrize("name", sorted(TAMPERS))
def test_unsupported_or_tampered_record_stops_with_last_cursor_and_counts(mixed, name):
    store, order = mixed
    index, tamper = TAMPERS[name]
    target = store.get(q.JOBS, order[index]["id"])
    tamper(target)
    store.set(q.JOBS, order[index]["id"], target)
    saved = store.get(q.JOBS, order[index]["id"])
    with pytest.raises(rec.RecoveryInterrupted) as caught:
        rec.run_slice(store, at=130)
    out = caught.value.report
    assert isinstance(caught.value.__cause__, c.ContractError)
    assert out["reason"] == "operator_required"
    assert out["counts"] == dict(queries=index + 1, attempted=index, published=index, pending=0, blocked=0, changed=0)
    assert out["continuation"]["after"]["id"] == order[index - 1]["id"]
    assert store.get(q.JOBS, order[index]["id"]) == saved and journal(store, order[index]) == []
    assert "unsupported" not in str(out) and str(caught.value) == "benchmark recovery requires operator attention"
    # Retrying the retained checkpoint stops on the same record again: it is never skipped quietly.
    with pytest.raises(rec.RecoveryInterrupted) as again:
        rec.run_slice(store, at=131, continuation=out["continuation"])
    assert again.value.report["counts"]["attempted"] == 0
    assert again.value.report["continuation"] == out["continuation"]
    assert all(store.get(q.JOBS, doc["id"])["publication"]["state"] == "pending" for doc in order[index + 1:])


def test_record_replaced_by_another_schema_before_publish_stops(mixed, monkeypatch):
    """Discovery validates schema 2; the publisher rereads with the schema-2 reader and refuses a
    record that became schema 3 in between, before any append."""
    store, order = mixed
    original = w.publish

    def swapped(store, identity, *, at):
        doc = store.get(q.JOBS, identity)
        store.set(q.JOBS, identity, {**doc, "schema": 3})
        return original(store, identity, at=at)
    monkeypatch.setattr(w, "publish", swapped)
    with pytest.raises(rec.RecoveryInterrupted) as caught:
        rec.run_slice(store, at=130)
    out = caught.value.report
    assert out["counts"]["attempted"] == 1 and out["counts"]["published"] == 0
    assert out["continuation"]["after"] is None and journal(store, order[0]) == []


def test_malformed_v2_context_is_blocked_as_invalid_publication(mixed):
    """A context that no longer validates is a typed, durable `invalid_publication`, reported in
    `blocked` (as schema 1); the scan continues and nothing is appended for that job."""
    store, order = mixed
    from gymhub.envtasks.benchmarks import admission as a
    intent = store.get(a.INTENTS, order[0]["binding"]["session_id"])
    ledger = store.get(a.LEDGERS, intent["ledger_id"])
    ledger["context"]["policy_digest"] = "sha256:" + "0" * 64
    store.set(a.LEDGERS, intent["ledger_id"], ledger)
    out = rec.run_slice(store, at=130)
    assert out["reason"] == "exhausted" and out["counts"]["published"] == 3
    assert out["blocked"] == [{"job_id": order[0]["id"], "code": "invalid_publication"}]
    assert store.get(q.JOBS, order[0]["id"])["publication"]["state"] == "invalid"
