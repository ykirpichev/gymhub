"""Result revision identity and replay, using real admission ledgers but no executor."""

import copy
import json
from pathlib import Path

import pytest

from gymhub.envtasks.benchmarks import admission as a, contracts as c, editions as e, results as r
from gymhub.store import SqliteStore

FIXTURES = Path(__file__).parent / "fixtures/benchmarks"


def result(**fields):
    return {**json.loads((FIXTURES / "result-v1.json").read_text()), **fields}


def next_revision(prior, **fields):
    return {**copy.deepcopy(prior), "revision": prior["revision"] + 1,
            "previous": r.revision_id(prior), "reason": "reverification", **fields}


def replay(ledger, policy, records):
    return r.replay(ledger, policy, records, manifest=json.loads((FIXTURES / "task-v1.json").read_text()))


@pytest.fixture
def arena(tmp_path):
    def setup(rule="all-starts@1", starts=2):
        store = SqliteStore(tmp_path / f"{rule}-{starts}.db")
        task = e.publish_task(store, json.loads((FIXTURES / "task-v1.json").read_text()))
        policy = {"schema": 1, "kind": "benchmark_edition_policy", "task_versions": [task["id"]],
                  "starts_at": 100, "ends_at": 200, "attempt_limit": 12,
                  "ranking_rule": "resolved-rate@1", "denominator_rule": rule,
                  "cohort_digest": "sha256:" + "c" * 64,
                  "budget": {"wall_sec": 60, "compute_micro_usd": 100, "model_micro_usd": 100}}
        draft = e.save_draft(store, "round", policy)
        e.freeze(store, "round", expected_digest=draft["policy_digest"])
        intents = []
        # One unbound reservation exists even when there are no starts.
        ticket = a.reserve(store, "round", "entrant", task["id"], "reserved", at=110)
        for number in range(starts):
            ticket = a.reserve(store, "round", "entrant", task["id"], f"key-{number}", at=110)
            intents.append(a.bind(store, ticket["ledger_id"], ticket["reservation_id"], at=111))
        ledger = store.get(a.LEDGERS, ticket["ledger_id"])
        records = [result(session_id=intent["session_id"], task_version_id=task["id"],
                          verifier_digest=c.digest(task["manifest"]["verifier"]),
                          policy_digest=draft["policy_digest"]) for intent in intents]
        return store, ledger, policy, records
    return setup


def test_revision_copies_input_and_binds_all_evidence_to_identity():
    original = result()
    accepted = r.result_revision(original)
    assert accepted == original and accepted is not original
    assert r.revision_id(original) == "br_1b4f6f1775d77f8fd1dfa44b8378e719b5dcc2904b610e7663fcc54976c2fb89"
    accepted["cost"]["compute_micro_usd"] += 1
    assert accepted != original
    assert r.revision_id(accepted) != r.revision_id(original)
    observed = result(participation={"declared_mode": "human", "evidence_level": "observed_workspace",
                                    "evidence_digest": "sha256:" + "a" * 64})
    assert r.revision_id(observed) != r.revision_id(original)
    assert r.revision_id(result(verifier_digest="sha256:" + "a" * 64)) != r.revision_id(original)


@pytest.mark.parametrize("fields", [
    {"schema": True}, {"extra": "discard me"}, {"session_id": "../session"},
    {"task_version_id": "legacy-task"}, {"policy_digest": "wrong"}, {"revision": True},
    {"revision": 0}, {"revision": 33}, {"recorded_at": -1}, {"recorded_at": 1.5},
    {"previous": "br_" + "a" * 64}, {"reason": "reverification"},
    {"artifact_digest": None}, {"verification": "hosted_human"}, {"verifier_digest": "unversioned"},
    {"outcome": {"status": "infra_error", "reward": {"numerator": 1, "denominator": 1}}},
    {"outcome": {"status": "passed", "reward": {"numerator": 1, "denominator": 0}}},
    {"outcome": {"status": "passed", "reward": {"numerator": True, "denominator": 1}}},
    {"participation": {"declared_mode": "human", "evidence_level": "controlled", "evidence_digest": None}},
])
def test_invalid_revision_fails_closed(fields):
    with pytest.raises(c.ContractError):
        r.result_revision(result(**fields))


def test_upstream_reward_is_preserved_separately_from_resolved_status():
    record = result(outcome={"status": "failed", "reward": {"numerator": -3, "denominator": 2}})
    assert r.result_revision(record)["outcome"] == record["outcome"]


def test_duplicate_delivery_and_out_of_order_reverification_preserve_history():
    first = result()
    second = next_revision(first, outcome={"status": "passed", "reward": {"numerator": 1, "denominator": 1}})
    before = copy.deepcopy([second, first, second])
    assert r.result_history(before) == [first, second]
    assert before == [second, first, second]
    assert first["outcome"]["status"] == "failed"


@pytest.mark.parametrize("change", [
    {"previous": "br_" + "0" * 64}, {"revision": 3}, {"recorded_at": 119},
    {"session_id": "bs_" + "b" * 64}, {"task_version_id": "bt_" + "a" * 64},
    {"policy_digest": "sha256:" + "b" * 64}, {"artifact_digest": "sha256:" + "a" * 64},
])
def test_history_rejects_gaps_wrong_parents_changed_scope_and_artifacts(change):
    first = result()
    with pytest.raises(c.ContractError):
        r.result_history([first, next_revision(first, **change)])


def test_history_rejects_fork_and_missing_initial_revision():
    first = result()
    second = next_revision(first)
    fork = next_revision(first, verifier_digest="sha256:" + "a" * 64)
    for records in ([first, second, fork], [second]):
        with pytest.raises(c.ContractError):
            r.result_history(records)


def test_infrastructure_error_can_be_corrected_without_losing_original():
    first = result(outcome={"status": "infra_error", "reward": None})
    second = next_revision(first, reason="infrastructure_correction",
                           outcome={"status": "failed", "reward": None})
    assert r.result_history([second, first]) == [first, second]
    with pytest.raises(c.ContractError):
        r.result_history([first, second, next_revision(second, artifact_digest=None,
                                                     outcome={"status": "infra_error", "reward": None})])


def test_history_is_bounded():
    records = [result()]
    for _ in range(r.MAX_REVISIONS - 1):
        records.append(next_revision(records[-1]))
    assert len(r.result_history(records)) == r.MAX_REVISIONS
    with pytest.raises(c.ContractError):
        r.result_history(records + [records[-1]])


def test_replay_counts_admissions_not_results_and_keeps_unfinished_attempts(arena):
    _, ledger, policy, records = arena()
    first = records[0]
    before = copy.deepcopy((ledger, policy, records))
    second = next_revision(first, outcome={"status": "passed", "reward": {"numerator": 7, "denominator": 10}})
    counts = replay(ledger, policy, [second, first, first])
    assert (counts["started"], counts["completed"], counts["scored"], counts["unfinished"]) == (2, 1, 1, 1)
    assert counts["resolved_rate"] == {"numerator": 1, "denominator": 2}
    assert counts["unknown_model_cost"] == 2 and counts["efficiency_eligible"] == 0
    assert (ledger, policy, records) == before


@pytest.mark.parametrize("rule,excluded,denominator", [("all-starts@1", 0, 2), ("exclude-infra@1", 1, 1)])
def test_frozen_policy_controls_infrastructure_exclusion(arena, rule, excluded, denominator):
    _, ledger, policy, records = arena(rule)
    records[0]["outcome"] = {"status": "infra_error", "reward": None}
    records[1].update(verification="unverified", outcome={"status": "infra_error", "reward": None})
    counts = replay(ledger, policy, records)
    assert counts["infra_errors"] == 2 and counts["completed"] == 2
    assert counts["infra_excluded"] == excluded and counts["denominator"] == denominator
    assert counts["scored"] == 0 and counts["unverified_results"] == 1


def test_infrastructure_correction_rebuilds_denominator_and_never_adds_a_start(arena):
    _, ledger, policy, records = arena("exclude-infra@1", starts=1)
    initial = {**records[0], "outcome": {"status": "infra_error", "reward": None}}
    assert replay(ledger, policy, [initial])["resolved_rate"] is None
    corrected = next_revision(initial, reason="infrastructure_correction",
                              outcome={"status": "passed", "reward": None})
    counts = replay(ledger, policy, [corrected, initial, corrected])
    assert counts["started"] == 1 and counts["infra_excluded"] == 0
    assert counts["resolved_rate"] == {"numerator": 1, "denominator": 1}


def test_observed_participation_does_not_make_an_outcome_trusted(arena):
    _, ledger, policy, records = arena(starts=1)
    records[0].update(outcome={"status": "passed", "reward": None}, verification="unverified",
                      participation={"declared_mode": "human", "evidence_level": "observed_workspace",
                                     "evidence_digest": "sha256:" + "a" * 64})
    counts = replay(ledger, policy, records)
    assert counts["completed"] == 1 and counts["scored"] == counts["resolved"] == 0


@pytest.mark.parametrize("amount,source,eligible", [(None, "unknown", 0), (0, "measured", 1), (5, "declared", 0)])
def test_unknown_cost_is_not_free_and_declared_cost_is_not_measured(arena, amount, source, eligible):
    _, ledger, policy, records = arena(starts=1)
    records[0]["cost"].update(model_micro_usd=amount, model_source=source)
    counts = replay(ledger, policy, records)
    assert counts["efficiency_eligible"] == eligible
    assert counts["unknown_model_cost"] == (amount is None)
    assert r.result_revision(records[0])["cost"]["model_micro_usd"] == amount


@pytest.mark.parametrize("amount,source", [(0, "unknown"), (None, "measured"), (-1, "declared"), (True, "measured")])
def test_cost_values_must_agree_with_their_source(amount, source):
    record = result()
    record["cost"].update(model_micro_usd=amount, model_source=source)
    with pytest.raises(c.ContractError):
        r.result_revision(record)


@pytest.mark.parametrize("change", [{"session_id": "bs_" + "0" * 64}, {"policy_digest": "sha256:" + "0" * 64},
                                   {"task_version_id": "bt_" + "0" * 64}, {"recorded_at": 110}])
def test_replay_rejects_foreign_or_predating_results(arena, change):
    _, ledger, policy, records = arena()
    with pytest.raises(c.ContractError):
        replay(ledger, policy, [{**records[0], **change}])


def test_replay_rejects_policy_changes_and_unsupported_rules(arena):
    _, ledger, policy, records = arena()
    with pytest.raises(c.ContractError):
        replay(ledger, {**policy, "denominator_rule": "exclude-infra@1"}, records)
    _, ledger, policy, records = arena("future-rule@2")
    with pytest.raises(c.ContractError):
        replay(ledger, policy, records)


def test_unbound_reservations_are_not_starts(arena):
    store, ledger, policy, _ = arena(starts=0)
    assert replay(ledger, policy, [])["started"] == 0
    a.reconcile(store, ledger["id"], at=200)
    counts = replay(store.get(a.LEDGERS, ledger["id"]), policy, [])
    assert counts["started"] == 0 and counts["resolved_rate"] is None


def test_late_reverification_preserves_original_and_updates_only_the_projection(arena):
    _, ledger, policy, records = arena(starts=1)
    first = {**records[0], "outcome": {"status": "passed", "reward": None}}
    assert replay(ledger, policy, [first])["resolved"] == 1
    # Verification can occur after the event window; this is not permission for late submissions.
    correction = next_revision(first, recorded_at=250, outcome={"status": "failed", "reward": None})
    assert replay(ledger, policy, [correction, first])["resolved"] == 0
    assert first["outcome"]["status"] == "passed" and first["recorded_at"] == 120


def test_replay_rejects_a_result_for_an_unbound_reservation(arena):
    _, ledger, policy, records = arena()
    unbound = next(entry for entry in ledger["entries"].values() if entry["state"] == "reserved")
    with pytest.raises(c.ContractError):
        replay(ledger, policy, [{**records[0], "session_id": unbound["session_id"]}])


@pytest.mark.parametrize("field,value", [("starts_at", 99), ("ends_at", 201), ("attempt_limit", 13)])
def test_replay_rejects_ledger_bounds_inconsistent_with_frozen_policy(arena, field, value):
    _, ledger, policy, records = arena()
    ledger["context"][field] = value
    with pytest.raises(c.ContractError):
        replay(ledger, policy, records)


def test_late_revision_cannot_introduce_the_first_artifact(arena):
    _, ledger, policy, records = arena("exclude-infra@1", starts=1)
    first = {**records[0], "artifact_digest": None, "submitted_at": None,
             "outcome": {"status": "infra_error", "reward": None}}
    assert replay(ledger, policy, [first])["infra_excluded"] == 1
    late = next_revision(first, artifact_digest="sha256:" + "a" * 64, submitted_at=115,
                         recorded_at=250, reason="infrastructure_correction",
                         outcome={"status": "passed", "reward": None})
    # Even a claimed pre-deadline timestamp cannot retroactively add a missing receipt.
    with pytest.raises(c.ContractError, match="submission receipt"):
        replay(ledger, policy, [first, late])


@pytest.mark.parametrize("reason", ["reverification", "infrastructure_correction"])
@pytest.mark.parametrize("status", ["infra_error", "unfinished"])
def test_scored_result_cannot_leave_denominator_or_become_unfinished(arena, reason, status):
    _, ledger, policy, records = arena("exclude-infra@1", starts=1)
    first = {**records[0], "outcome": {"status": "passed", "reward": None}}
    assert replay(ledger, policy, [first])["resolved_rate"] == {"numerator": 1, "denominator": 1}
    second = next_revision(first, reason=reason, outcome={"status": status, "reward": None})
    with pytest.raises(c.ContractError):
        replay(ledger, policy, [first, second])


def test_unverified_recheck_cannot_erase_trusted_verdict(arena):
    _, ledger, policy, records = arena(starts=1)
    second = next_revision(records[0], verification="unverified")
    with pytest.raises(c.ContractError, match="unverified recheck"):
        replay(ledger, policy, [records[0], second])


@pytest.mark.parametrize("reason", ["reverification", "infrastructure_correction"])
def test_final_unfinished_result_cannot_be_resurrected(arena, reason):
    _, ledger, policy, records = arena(starts=1)
    first = {**records[0], "artifact_digest": None, "submitted_at": None,
             "outcome": {"status": "unfinished", "reward": None}}
    assert replay(ledger, policy, [first])["unfinished"] == 1
    with pytest.raises(c.ContractError):
        replay(ledger, policy, [first, next_revision(first, reason=reason,
                                                   artifact_digest=records[0]["artifact_digest"], submitted_at=115,
                                                   outcome={"status": "passed", "reward": None})])


@pytest.mark.parametrize("submitted_at", [110, 171, 172, 201])
def test_first_result_requires_submission_within_original_deadline(arena, submitted_at):
    _, ledger, policy, records = arena(starts=1)
    record = {**records[0], "submitted_at": submitted_at, "recorded_at": 250}
    with pytest.raises(c.ContractError, match="attempt window"):
        replay(ledger, policy, [record])


@pytest.mark.parametrize("submitted_at", [111, 170])
def test_in_window_receipt_can_be_verified_after_edition_closes(arena, submitted_at):
    _, ledger, policy, records = arena(starts=1)
    record = {**records[0], "submitted_at": submitted_at, "recorded_at": 250}
    assert replay(ledger, policy, [record])["scored"] == 1


def test_submission_timestamp_is_immutable():
    first = result()
    with pytest.raises(c.ContractError, match="submission receipt"):
        r.result_history([first, next_revision(first, submitted_at=116)])


@pytest.mark.parametrize("fields", [{"submitted_at": None}, {"submitted_at": 121}, {"submitted_at": True},
                                   {"artifact_digest": None, "submitted_at": 115}])
def test_receipt_time_and_artifact_must_agree(fields):
    with pytest.raises(c.ContractError):
        r.result_revision(result(**fields))


def test_replay_requires_pinned_task_and_verifier(arena):
    _, ledger, policy, records = arena(starts=1)
    with pytest.raises(c.ContractError):
        replay(ledger, policy, [{**records[0], "verifier_digest": "sha256:" + "a" * 64}])
    with pytest.raises(c.ContractError):
        replay(ledger, policy, [records[0], next_revision(records[0], verifier_digest="sha256:" + "a" * 64)])
    manifest = json.loads((FIXTURES / "task-v1.json").read_text())
    manifest["benchmark"]["release"] = "other-release"
    with pytest.raises(c.ContractError, match="task does not match"):
        r.replay(ledger, policy, records, manifest=manifest)


def test_submitted_artifact_cannot_be_labelled_unfinished():
    with pytest.raises(c.ContractError, match="no accepted submission"):
        r.result_revision(result(outcome={"status": "unfinished", "reward": None}))


def test_submission_with_verifier_failure_retains_a_correction_path(arena):
    _, ledger, policy, records = arena(starts=1)
    failed_verifier = {**records[0], "outcome": {"status": "infra_error", "reward": None}}
    corrected = next_revision(failed_verifier, reason="infrastructure_correction",
                              outcome={"status": "passed", "reward": None})
    assert replay(ledger, policy, [failed_verifier, corrected])["resolved"] == 1
