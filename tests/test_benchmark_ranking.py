"""Adversarial ranking of actual persisted admissions and complete journals."""

import copy

import pytest

from gymhub.envtasks.benchmarks import admission as a, contracts as c, editions as e, persistence as p, ranking
from tests.test_benchmark_results import arena, next_revision, result  # noqa: F401


def attempt(store, policy, entrant, key, status=None, *, trusted=True, task=None, participation=None):
    task = task or policy["task_versions"][0]
    ticket = a.reserve(store, "round", entrant, task, key, at=110)
    intent = a.bind(store, ticket["ledger_id"], ticket["reservation_id"], at=111)
    if status is None:
        return ticket, None
    record = result(session_id=intent["session_id"], task_version_id=task,
                    verifier_digest=c.digest(store.get(e.TASKS, task)["manifest"]["verifier"]),
                    policy_digest=c.digest(policy), verification="trusted_worker" if trusted else "unverified",
                    outcome={"status": status, "reward": None})
    if participation:
        record["participation"] = participation
    if status == "infra_error":
        record.update(artifact_digest=None, submitted_at=None)
    else:
        p.receive(store, ticket["ledger_id"], ticket["reservation_id"], record["artifact_digest"], entrant_id=entrant, at=115)
    p.append(store, ticket["ledger_id"], ticket["reservation_id"], record, expected_head=None, at=120)
    return ticket, record


def test_starts_without_results_stay_in_denominator_and_coverage(arena):
    store, _, policy, _ = arena(starts=0)
    attempt(store, policy, "ann", "one", "passed")
    attempt(store, policy, "ann", "lost")
    a.reserve(store, "round", "ann", policy["task_versions"][0], "not-started", at=112)
    report = ranking.standings(store, "round", ["empty", "ann"])
    ann, empty = report["rows"]
    assert ann["started"] == ann["denominator"] == 2
    assert ann["resolved_rate"] == {"numerator": 1, "denominator": 2}
    assert ann["unfinished"] == 1 and ann["rank"] == 1
    assert ann["coverage"] == {"started_tasks": 1, "total_tasks": 1}
    assert ann["participation_claims"]["evidence_levels"] == {"pending": 1, "declared": 1, "observed_workspace": 0, "controlled": 0}
    assert empty["rank"] is None and empty["resolved_rate"] is None and empty["started"] == 0


def test_receipt_without_result_is_distinct_from_an_unsubmitted_start(arena):
    store, _, policy, _ = arena(starts=0)
    ticket, _ = attempt(store, policy, "ann", "received")
    attempt(store, policy, "ann", "no-receipt")
    attempt(store, policy, "ann", "infra", "infra_error")
    for _ in range(2):
        p.receive(store, ticket["ledger_id"], ticket["reservation_id"], result()["artifact_digest"], entrant_id="ann", at=115)
    row = ranking.standings(store, "round", ["ann"])["rows"][0]
    for counts in (row, row["tasks"][0]):
        assert counts["started"] == counts["denominator"] == 3
        assert counts["unfinished"] == 2
        assert counts["accepted_submissions"] == counts["awaiting_result"] == 1
        assert counts["revised_starts"] == 0
    assert ticket["session_id"] not in str(row)


def test_retries_do_not_duplicate_ranking_and_reverification_replaces_latest(arena):
    store, _, policy, _ = arena(starts=0)
    ticket, first = attempt(store, policy, "ann", "same", "failed")
    before = ranking.standings(store, "round", ["ann"])
    attempt(store, policy, "ann", "same", "failed")
    assert ranking.standings(store, "round", ["ann"]) == before
    second = next_revision(first, outcome={"status": "passed", "reward": None}, recorded_at=130)
    p.append(store, ticket["ledger_id"], ticket["reservation_id"], second, expected_head=second["previous"], at=130)
    after = ranking.standings(store, "round", ["ann"])
    assert after["rows"][0]["resolved_rate"] == {"numerator": 1, "denominator": 1}
    assert after["source_digest"] != before["source_digest"]
    assert before["rows"][0]["revised_starts"] == 0
    for counts in (after["rows"][0], after["rows"][0]["tasks"][0]):
        assert counts["accepted_submissions"] == counts["revised_starts"] == counts["started"] == 1
        assert counts["awaiting_result"] == 0
    p.append(store, ticket["ledger_id"], ticket["reservation_id"], first, expected_head=None, at=130)
    assert ranking.standings(store, "round", ["ann"]) == after


@pytest.mark.parametrize("rule, expected", [("all-starts@1", 4), ("exclude-infra@1", 3)])
def test_unverified_success_and_infra_cannot_improve_rank(arena, rule, expected):
    store, _, policy, _ = arena(rule=rule, starts=0)
    attempt(store, policy, "ann", "real", "passed")
    attempt(store, policy, "ann", "claim", "passed", trusted=False)
    attempt(store, policy, "ann", "infra", "infra_error")
    attempt(store, policy, "ann", "fake-infra", "infra_error", trusted=False)
    row = ranking.standings(store, "round", ["ann"])["rows"][0]
    assert row["resolved"] == 1 and row["denominator"] == expected
    assert row["unverified_results"] == 2 and row["infra_errors"] == 2
    assert row["efficiency_eligible"] == 0 and row["unknown_model_cost"] == 4


def test_exact_rational_ties_and_input_order_are_deterministic(arena):
    store, _, policy, _ = arena(starts=0)
    for entrant, outcomes in {"z": ["passed", "failed"], "a": ["passed", "passed", "failed", "failed"], "b": ["failed"]}.items():
        for i, outcome in enumerate(outcomes):
            attempt(store, policy, entrant, str(i), outcome)
    first = ranking.standings(store, "round", ["z", "b", "a"])
    assert first == ranking.standings(store, "round", ["a", "b", "z"])
    assert [(row["entrant_id"], row["rank"]) for row in first["rows"]] == [("a", 1), ("z", 1), ("b", 3)]


@pytest.mark.parametrize("damage", ["head", "history", "context"])
def test_corrupt_storage_cannot_silently_drop_failures(arena, damage):
    store, _, policy, _ = arena(starts=0)
    ticket, record = attempt(store, policy, "ann", "one", "failed")
    if damage == "context":
        doc = store.get(a.LEDGERS, ticket["ledger_id"])
        doc["context"]["constraints"]["max_bytes"] += 1
        store.set(a.LEDGERS, ticket["ledger_id"], doc)
    else:
        doc = store.get(p.JOURNALS, record["session_id"])
        if damage == "head":
            doc["head"] = "br_" + "0" * 64
        else:
            doc["records"].append(copy.deepcopy(record))
        store.set(p.JOURNALS, record["session_id"], doc)
    with pytest.raises(c.ContractError):
        ranking.standings(store, "round", ["ann"])


@pytest.mark.parametrize("roster", [[], ["a", "a"], ["../x"], [True], "ann", [str(i) for i in range(65)]])
def test_invalid_roster_fails_closed(arena, roster):
    store, _, _, _ = arena(starts=0)
    with pytest.raises(c.ContractError):
        ranking.standings(store, "round", roster)


def test_foreign_journal_is_not_counted_without_admission(arena):
    store, _, policy, _ = arena(starts=0)
    attempt(store, policy, "outsider", "one", "passed")
    row = ranking.standings(store, "round", ["ann"])["rows"][0]
    assert row["started"] == 0 and row["rank"] is None


def test_multi_task_coverage_preserves_unattempted_tasks(arena):
    store, _, policy, _ = arena(starts=0)
    manifest = store.get(e.TASKS, policy["task_versions"][0])["manifest"]
    manifest["task_digest"] = "sha256:" + "9" * 64
    other = e.publish_task(store, manifest)
    # Separate reviewed frozen policy for this fixture; no production mutation path is used.
    changed = {**policy, "task_versions": [*policy["task_versions"], other["id"]]}
    store.set(e.EDITIONS, "round", {**store.get(e.EDITIONS, "round"), "policy": changed, "policy_digest": c.digest(changed)})
    attempt(store, changed, "ann", "one", "failed")
    row = ranking.standings(store, "round", ["ann"])["rows"][0]
    assert row["coverage"] == {"started_tasks": 1, "total_tasks": 2}
    assert len(row["tasks"]) == 2 and sum(t["started"] for t in row["tasks"]) == 1


@pytest.mark.parametrize("field, value", [("ranking_rule", "best-attempt@1"), ("denominator_rule", "completed@1")])
def test_unsupported_rules_are_never_silently_substituted(arena, field, value):
    store, _, policy, _ = arena(starts=0)
    policy[field] = value
    doc = store.get(e.EDITIONS, "round")
    store.set(e.EDITIONS, "round", {**doc, "policy": policy, "policy_digest": c.digest(policy)})
    with pytest.raises(c.ContractError, match="unsupported"):
        ranking.standings(store, "round", ["ann"])


def test_draft_editions_are_not_ranked(arena):
    store, _, policy, _ = arena(starts=0)
    e.save_draft(store, "draft", policy)
    with pytest.raises(e.Conflict, match="frozen"):
        ranking.standings(store, "draft", ["ann"])


def test_all_excluded_infra_has_no_rank_or_free_success(arena):
    store, _, policy, _ = arena(rule="exclude-infra@1", starts=0)
    attempt(store, policy, "ann", "one", "infra_error")
    row = ranking.standings(store, "round", ["ann"])["rows"][0]
    assert row["started"] == 1 and row["denominator"] == 0
    assert row["rank"] is None and row["resolved_rate"] is None


def test_claimed_human_mode_does_not_filter_or_promote_unverified_results(arena):
    store, _, policy, _ = arena(starts=0)
    attempt(store, policy, "ann", "one", "passed", trusted=False,
            participation={"declared_mode": "human", "evidence_level": "controlled", "evidence_digest": "sha256:" + "a" * 64})
    row = ranking.standings(store, "round", ["ann"])["rows"][0]
    assert row["resolved"] == 0 and row["denominator"] == 1
    assert row["participation_claims"]["declared_modes"]["human"] == 1
    assert row["participation_claims"]["evidence_levels"]["controlled"] == 1


@pytest.mark.parametrize("bound", ["MAX_CELLS", "MAX_STARTS"])
def test_projection_limits_refuse_incomplete_partial_rankings(arena, monkeypatch, bound):
    store, _, policy, _ = arena(starts=0)
    attempt(store, policy, "ann", "one")
    monkeypatch.setattr(ranking, bound, 0)
    with pytest.raises(c.ContractError, match="bounded"):
        ranking.standings(store, "round", ["ann"])


def test_projection_only_reads_and_exposes_scope_labels(arena):
    store, _, policy, _ = arena(starts=0)
    attempt(store, policy, "ann", "one")

    class ReadOnly:
        def get(self, collection, key):
            return store.get(collection, key)

    report = ranking.standings(ReadOnly(), "round", ["ann"])
    assert report["scope"] == "caller-selected-roster"
    assert report["consistency"] == "per-document"
    assert report["verification_basis"] == "stored-writer-claims"
    assert report["policy_digest"] == c.digest(policy)
    assert report["cohort_digest"] == policy["cohort_digest"]
    assert report["rows"][0]["failed"] == 0


def test_pending_receipt_changes_source_without_inventing_a_score(arena):
    store, _, policy, _ = arena(starts=0)
    ticket, _ = attempt(store, policy, "ann", "one")
    before = ranking.standings(store, "round", ["ann"])
    p.receive(store, ticket["ledger_id"], ticket["reservation_id"], "sha256:" + "d" * 64, entrant_id="ann", at=115)
    after = ranking.standings(store, "round", ["ann"])
    assert after["source_digest"] != before["source_digest"]
    expected = copy.deepcopy(before["rows"])
    for counts in (expected[0], expected[0]["tasks"][0]):
        assert counts["accepted_submissions"] == counts["awaiting_result"] == 0
        counts.update(accepted_submissions=1, awaiting_result=1)
    assert after["rows"] == expected


def test_unchanged_recheck_and_evidence_reference_do_not_add_a_start_or_promote_a_claim(arena):
    store, _, policy, _ = arena(starts=0)
    proof = {"declared_mode": "mixed", "evidence_level": "controlled", "evidence_digest": "sha256:" + "6" * 64}
    ticket, first = attempt(store, policy, "team", "first", "passed", trusted=False, participation=proof)
    second = next_revision(first, recorded_at=130)
    p.append(store, ticket["ledger_id"], ticket["reservation_id"], second, expected_head=second["previous"], at=130)
    data = ranking.standings(store, "round", ["team"])
    row, = data["rows"]
    assert data["trace_basis"] == "references-only" and proof["evidence_digest"] not in str(data)
    assert row["participation_claims"]["evidence_levels"]["controlled"] == 1
    assert row["rechecked_starts"] == row["unverified_results"] == row["started"] == 1
    assert row["changed_verdict_starts"] == row["corrected_starts"] == row["resolved"] == 0
