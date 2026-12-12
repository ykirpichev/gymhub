"""Synthetic design comparisons against admitted starts and journaled revisions."""

from fractions import Fraction
from itertools import product

import pytest

from gymhub.envtasks.benchmarks import cohort_outcomes as outcomes, contracts as c, editions as e, persistence as p
from gymhub.store import SqliteStore
from tests.test_benchmark_cohort import assert_no_private_values, manifests, three_arm, two_arm
from tests.test_benchmark_ranking import attempt
from tests.test_benchmark_results import arena, next_revision  # noqa: F401


def design(store, policy, make=three_arm):
    plan = make(store.get(e.EDITIONS, "round"))
    plan["edition"].update(edition_id="round", **{key: policy[key] for key in
                           ("attempt_limit", "denominator_rule", "cohort_digest")})
    for arm in plan["arms"]:
        arm["limits"] = policy["budget"]
    return plan


def test_empty_slots_missing_results_and_declared_mismatch_are_visible(arena):
    store, _, policy, _ = arena(starts=0)
    plan = design(store, policy)
    ticket, _ = attempt(store, policy, "ent-h1", "pass", "passed")
    attempt(store, policy, "ent-p1", "no-result")
    attempt(store, policy, "ent-a1", "unsupported", "passed", trusted=False)
    report = outcomes.preview(store, plan)
    assert_no_private_values(report, plan)
    assert ticket["session_id"] not in str(report)
    assert report["matched_label"] == "refused" and report["scope"] == "synthetic-design-only"
    assert report["sampling_uncertainty"].startswith("unavailable")
    assert report["consistency"] == "per-document"
    assert len(report["cells"]) == 6
    assert all(cell["resolved_rate"] is None for cell in report["cells"] if cell["block"] == 2)
    assert any(cell["unverified_results"] == 1 and cell["resolved"] == 0 for cell in report["cells"])
    assert any(cell["unfinished"] == cell["unknown_model_cost"] == 1 for cell in report["cells"])
    assert any(item["assigned"] == "mixed" and item["declared_modes"]["agent"] == 1 for item in report["claims"])
    assert set(report["mixed_minus"]) == {"human", "agent"}
    for contrast in report["mixed_minus"].values():
        assert contrast == {"planned_pairs": 2, "pairs_with_denominators": 1,
                            "lower": "-1/2", "upper": "1", "resolved_rate_difference": None}
    plan["blocks"].reverse()
    plan["arms"].reverse()
    assert outcomes.preview(store, plan) == report


def test_equal_block_weights_and_independent_enumeration_of_possible_completions(arena):
    store, _, policy, _ = arena(starts=0)
    plan = design(store, policy)
    for entrant, statuses in {"ent-h1": ["passed", None, None], "ent-h2": ["failed"],
                              "ent-p1": ["failed", None], "ent-p2": ["passed", None]}.items():
        for i, status in enumerate(statuses):
            attempt(store, policy, entrant, f"key-{i}", status)
    report = outcomes.preview(store, plan)
    pair = report["mixed_minus"]["human"]
    values = [(Fraction(1 + a + b, 3) - Fraction(c, 2) - Fraction(1 + d, 2)) / 2
              for a, b, c, d in product(range(2), repeat=4)]
    assert Fraction(pair["lower"]) == min(values)
    assert Fraction(pair["upper"]) == max(values)
    assert Fraction(pair["resolved_rate_difference"]) == values[0] == Fraction(-1, 12)
    assert report["mixed_minus"]["agent"]["pairs_with_denominators"] == 0


@pytest.mark.parametrize("rule,lower,upper", [("all-starts@1", "1/2", "1"), ("exclude-infra@1", "1", "1")])
def test_infra_policy_and_recheck_do_not_duplicate_starts(arena, rule, lower, upper):
    store, _, policy, _ = arena(rule=rule, starts=0)
    plan = design(store, policy, two_arm)
    ticket, first = attempt(store, policy, "ent-h1", "one", "failed")
    attempt(store, policy, "ent-h1", "two", "infra_error")
    attempt(store, policy, "ent-a1", "one", "failed")
    before = outcomes.preview(store, plan)
    revision = next_revision(first, outcome={"status": "passed", "reward": None}, recorded_at=130)
    p.append(store, ticket["ledger_id"], ticket["reservation_id"], revision, expected_head=revision["previous"], at=130)
    after = outcomes.preview(store, plan)
    assert before["source_digest"] != after["source_digest"]
    mixed = next(row for row in after["cells"] if row["assigned"] == "mixed")
    assert mixed["started"] == 2 and mixed["changed_verdict_starts"] == 1
    assert after["mixed_minus"]["agent"] == {"lower": lower, "upper": upper, "resolved_rate_difference": lower,
                                            "planned_pairs": 1, "pairs_with_denominators": 1}
    journal = store.get(p.JOURNALS, ticket["session_id"])
    journal["records"][0]["policy_digest"] = "sha256:" + "0" * 64
    store.set(p.JOURNALS, ticket["session_id"], journal)
    with pytest.raises(c.ContractError):
        outcomes.preview(store, plan)


def test_tasks_align_by_version_including_a_task_without_starts(tmp_path):
    store = SqliteStore(tmp_path / "tasks.db")
    tasks = [e.publish_task(store, item)["id"] for item in manifests()]
    policy = {"schema": 1, "kind": "benchmark_edition_policy", "task_versions": tasks,
              "starts_at": 100, "ends_at": 200, "attempt_limit": 2,
              "ranking_rule": "resolved-rate@1", "denominator_rule": "all-starts@1",
              "cohort_digest": "sha256:" + "c" * 64,
              "budget": {"wall_sec": 60, "compute_micro_usd": 100, "model_micro_usd": 100}}
    draft = e.save_draft(store, "round", policy)
    e.freeze(store, "round", expected_digest=draft["policy_digest"])
    plan = design(store, policy, two_arm)
    attempt(store, policy, "ent-h1", "first", "passed", task=tasks[0])
    attempt(store, policy, "ent-a1", "first", "failed", task=tasks[0])
    report = outcomes.preview(store, plan)
    plan["edition"]["task_versions"].reverse()
    assert outcomes.preview(store, plan) == report
    assert len(report["cells"]) == 4
    assert report["mixed_minus"]["agent"] == {"planned_pairs": 2, "pairs_with_denominators": 1,
                                              "resolved_rate_difference": None, "lower": "0", "upper": "1"}
