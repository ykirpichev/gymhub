"""The store's contracts on SQLite and a real local Firestore emulator.

The Firestore half refuses non-loopback endpoints and always uses a demo project. No ADC,
production database, provider calls or gym content is needed. CI requires the emulator half.
"""

import os
import re
import uuid
from concurrent.futures import ThreadPoolExecutor

import pytest

from gymhub.store import FirestoreStore, PrefixedStore, SqliteStore


@pytest.fixture(params=["sqlite", "firestore"])
def backend(request, tmp_path):
    if request.param == "sqlite":
        yield SqliteStore(tmp_path / "store.db")
        return
    endpoint = os.environ.get("FIRESTORE_EMULATOR_HOST", "")
    if not endpoint:
        if os.environ.get("GYMHUB_FIRESTORE_TESTS") == "required":
            pytest.fail("Firestore integration is required but FIRESTORE_EMULATOR_HOST is absent")
        pytest.skip("local Firestore emulator is not running")
    if not re.fullmatch(r"127\.0\.0\.1:[0-9]{1,5}", endpoint):
        pytest.fail("Firestore integration requires an explicit IPv4 loopback emulator endpoint")
    from google.auth.credentials import AnonymousCredentials
    store = FirestoreStore(project="demo-gymhub-tests")
    assert isinstance(store.client._credentials, AnonymousCredentials)
    isolated = PrefixedStore(store, "store-test-" + uuid.uuid4().hex + "-")
    try:
        yield isolated
    finally:
        store.client.close()


def test_count_on_each_backend(backend):
    scoped = PrefixedStore(backend, "course-")
    assert scoped.count_where("problems", "gym", "a") == 0
    backend.set("problems", "other", {"gym": "a"})
    for slug, gym in (("one", "a"), ("two", "a"), ("three", "b")):
        scoped.set("problems", slug, {"gym": gym})
    assert scoped.count_where("problems", "gym", "a") == 2


def test_whole_document_transactions_remove_nested_keys_and_rollback(backend):
    backend.set("scope", "one", {"nested": {"keep": 1, "remove": 2}})
    backend.transact("scope", "one", lambda _: {"nested": {"keep": 3}})
    assert backend.get("scope", "one") == {"nested": {"keep": 3}}

    def aborted(current):
        current["nested"]["keep"] = 99
        raise RuntimeError("abort")

    with pytest.raises(RuntimeError):
        backend.transact("scope", "one", aborted)
    assert backend.get("scope", "one") == {"nested": {"keep": 3}}


def test_bounded_due_pages_and_deleted_cursor_on_each_backend(backend):
    from tests.test_store_due_pages import exercise_pages
    exercise_pages(backend)


def test_bounded_document_id_pages_on_each_backend(backend):
    """Unfiltered ID order, malformed fields returned verbatim, deleted cursor, insertions behind and
    ahead of the cursor, exact final page, query and namespace scope (tests/test_store_id_pages.py)."""
    from tests.test_store_id_pages import exercise_id_pages
    exercise_id_pages(backend)


def race_then_retry_aborted(operations):
    """Firestore may exhaust its bounded SDK retries. Retry only an explicit ABORTED operation after the
    concurrent writers settle. Unexpected failures and a second abort propagate; no failed call is
    counted as a winner.
    """
    def run(operation):
        try:
            return False, operation()
        except ValueError as exc:
            from google.api_core.exceptions import Aborted
            if not isinstance(exc.__cause__, Aborted):
                raise
            return True, operation

    with ThreadPoolExecutor(max_workers=len(operations)) as pool:
        outcomes = list(pool.map(run, operations))
    return [value() if aborted else value for aborted, value in outcomes]


def test_weekly_recheck_race_keeps_one_decision_and_never_reinstates_the_original(backend):
    from gymhub.envtasks import competitions
    from tests.test_envtasks_weekly_rechecks import CHECK, CID, ORIGINAL, SESSION, best

    assert competitions.record(backend, ORIGINAL, SESSION)
    results = race_then_retry_aborted([
        lambda: competitions.apply_reverify(backend, CID, "sub_a", CHECK),
        lambda: competitions.apply_reverify(backend, CID, "sub_a", {**CHECK, "reward": 0.5}),
        lambda: competitions.record(backend, ORIGINAL, SESSION),
    ])
    assert results.count(True) == 1
    winner = best(backend)
    assert winner["reward"] in (0.25, 0.5)
    assert winner["reverify"]["original"] == 1
    assert not competitions.record(backend, ORIGINAL, SESSION)
    assert best(backend) == winner


def test_weekly_agent_stats_concurrent_delivery_counts_each_submission_once(backend):
    from gymhub.envtasks import agentboard
    from tests.test_envtasks_weekly_rechecks import CID, ORIGINAL, SESSION

    results = race_then_retry_aborted([
        lambda: agentboard.record(backend, ORIGINAL, SESSION),
        lambda: agentboard.record(backend, ORIGINAL, SESSION),
        lambda: agentboard.record(backend, {**ORIGINAL, "submission_id": "sub_b"}, SESSION),
    ])
    assert results.count(True) == 2
    config, = backend.get("agent_stats", CID)["configs"].values()
    assert config["tasks"]["v"]["attempts"] == config["tasks"]["v"]["solved"] == 2
    assert not agentboard.record(backend, ORIGINAL, SESSION)


def test_hosted_recovery_racing_with_late_usage_keeps_each_receipt_once(backend):
    from gymhub.envtasks import hosted_runs as hosted, spend

    sid = "attempt"
    session = {"session_id": sid, "where": "remote",
               "attempt_budget": {"agent_minutes": 20, "usd": 1, "merge_checks": 1}}
    for key in ("run_worker", "model_late", "model_unknown"):
        spend.reserve(backend, session, key, 100)
    backend.set("hosted_capacity", "pilot", {"slots": {"worker": {}, "unrelated": {"until": 500}}})
    older = {"open": True, "max_parallel": 1, "pending_spend": {"run_worker": 42},
             "runs": {"worker": {"state": "completed", "sandbox_id": "box", "cleaned": True}}}
    latest = {**older, "pending_spend": {"run_worker": 42, "model_late": 11}}
    backend.set(hosted.COLLECTION, sid, latest)

    # The first poll missed a late response. Its acknowledgement may remove
    # only the entry it actually processed, including after a retry.
    hosted._flush_charges(backend, sid, older)
    saved = backend.get(hosted.COLLECTION, sid)
    assert saved["open"] and saved["pending_spend"] == {"model_late": 11}
    race_then_retry_aborted([lambda: hosted._flush_charges(backend, sid, older),
                             lambda: hosted._flush_charges(backend, sid, latest),
                             lambda: hosted.sweep(backend)])
    final = backend.get(hosted.COLLECTION, sid)
    assert not final["open"] and "pending_spend" not in final
    assert backend.get("hosted_capacity", "pilot") == {"slots": {"unrelated": {"until": 500}}}
    meter = backend.get("attempt_spend", sid)
    assert meter["hosted_nano"] == 53
    assert meter["holds"] == {"model_unknown": 100}
    with pytest.raises(spend.LimitReached):
        spend.reserve(backend, session, "run_worker", 100)
    assert backend.get("attempt_spend", sid) == meter
