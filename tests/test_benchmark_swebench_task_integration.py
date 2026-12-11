"""Real Arena storage/replay/routing integration for the public SWE-bench descriptor.

Everything uses temporary stores and invented result evidence. No task execution, private
benchmark row, provider, deployed store or live edition is involved.
"""
import copy
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from gymhub import jobqueue, routing
from gymhub.envtasks import modalhost
from gymhub.envtasks.benchmarks import admission as a, contracts as c, editions as e, results as r
from gymhub.runner.agent import Runner
from gymhub.store import SqliteStore

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def descriptor():
    from gymhub.envtasks.benchmarks import swebench_task as sw
    source = json.loads((ROOT / "examples/swe-bench/source.json").read_bytes())
    allowed = (ROOT / source["instances"][0]["allowed_paths"]["file"]).read_bytes()
    recipe = {name: "sha256:" + "1" * 64 for name in sw.RECIPE_FILES}
    args = {"instance_id": source["instances"][0]["instance_id"], "recipe": recipe}
    config = sw.grading_config(source, allowed, **args)
    task = sw.task_manifest(source, allowed, wall_sec=3600, **args)
    assert sw.task_config(task, config) == config
    return task, config


@pytest.fixture
def store(tmp_path):
    return SqliteStore(tmp_path / "swe-task.db")


def policy(task):
    return {"schema": 1, "kind": "benchmark_edition_policy", "task_versions": [c.task_id(task)],
            "starts_at": 100, "ends_at": 10000, "attempt_limit": 3,
            "ranking_rule": "resolved-rate@1", "denominator_rule": "all-starts@1",
            "cohort_digest": "sha256:" + "c" * 64,
            "budget": {"wall_sec": 3600, "compute_micro_usd": 1000000, "model_micro_usd": 1000000}}


def test_public_task_roundtrips_through_existing_immutable_storage_and_freeze(store, descriptor):
    task, config = descriptor
    original = copy.deepcopy(task)
    published = e.publish_task(store, task)
    assert published["id"] == c.task_id(task)
    assert e.publish_task(store, copy.deepcopy(task)) == published
    draft = e.save_draft(store, "swe-preview", policy(task))
    frozen = e.freeze(store, "swe-preview", expected_digest=draft["policy_digest"])
    assert frozen["state"] == "frozen"
    assert e.freeze(store, "swe-preview", expected_digest=draft["policy_digest"]) == frozen
    assert e._task_record(store.get(e.TASKS, published["id"]), published["id"]) == original
    assert task == original
    # A content identity and a test-store freeze produce no execution jobs or authority.
    assert store.where("jobs", "status", "queued") == []
    assert store.where("jobs", "status", "benchmark_queued") == []
    with pytest.raises(e.Conflict, match="frozen"):
        e.save_draft(store, "swe-preview", policy(task), expected_digest=draft["policy_digest"])


def test_conflicting_stored_task_cannot_be_overwritten_by_retry(store, descriptor):
    task, _ = descriptor
    published = e.publish_task(store, task)
    altered = copy.deepcopy(published)
    altered["manifest"]["environment"]["limits"]["wall_sec"] += 1
    store.set(e.TASKS, published["id"], altered)
    with pytest.raises(e.Conflict, match="different contents"):
        e.publish_task(store, task)
    assert store.get(e.TASKS, published["id"]) == altered


def test_window_terms_are_usable_but_both_global_execution_gates_stay_closed(store, descriptor):
    task, config = descriptor
    # This descriptor has no distinct solver image. Its config declarations are metadata;
    # the enforcing gates are the blanket routing refusal and schema-2 freeze refusal below.
    assert task["environment"]["image"] == task["verifier"]["image"]
    assert config["execution"]["solver_environment"] == "undeclared"
    assert config["execution"]["status"] == "disabled"
    capability = task["verifier"]["capability"]
    assert routing.refuses({"benchmarks": [capability]}, {
        "action": "benchmark_verify_v1", "requires": {"benchmark": capability}})
    e.publish_task(store, task)
    candidate = {**policy(task), "schema": 2, "verification": {
        "rule": "post-submission-window@1", "queue_sec": 600, "max_grants": 1,
        "grant_micro_usd": 1000000, "reverification": {"max_per_session": 0, "compute_micro_usd": 0}}}
    terms = c.verification_terms(candidate, task)
    assert terms["verify_sec"] == 4860 and terms["queue_sec"] + terms["verify_sec"] <= c.MAX_WINDOW_SEC
    draft = e.save_draft(store, "swe-window", candidate)
    with pytest.raises(e.Conflict, match="freeze is not enabled"):
        e.freeze(store, "swe-window", expected_digest=draft["policy_digest"])
    assert store.get(e.EDITIONS, "swe-window") == draft
    assert store.where("jobs", "status", "benchmark_queued") == []


def admitted(store, task):
    e.publish_task(store, task)
    candidate = policy(task)
    draft = e.save_draft(store, "swe-results", candidate)
    e.freeze(store, "swe-results", expected_digest=draft["policy_digest"])
    bound = []
    for number in range(2):
        ticket = a.reserve(store, "swe-results", "invented-entrant", c.task_id(task), str(number), at=110)
        bound.append(a.bind(store, ticket["ledger_id"], ticket["reservation_id"], at=111))
    assert store.where("jobs", "status", "queued") == []
    assert store.where("jobs", "status", "benchmark_queued") == []
    ledger = store.get(a.LEDGERS, ticket["ledger_id"])
    result = json.loads((ROOT / "tests/fixtures/benchmarks/result-v1.json").read_bytes())
    result.update(session_id=bound[0]["session_id"], task_version_id=c.task_id(task),
                  verifier_digest=c.digest(task["verifier"]), policy_digest=draft["policy_digest"])
    return ledger, candidate, result


def test_result_replay_uses_manifest_verifier_and_deduplicates_delivery(store, descriptor):
    task, _ = descriptor
    ledger, candidate, first = admitted(store, task)
    second = {**copy.deepcopy(first), "revision": 2, "previous": r.revision_id(first),
              "reason": "reverification", "outcome": {"status": "passed", "reward": {"numerator": 1, "denominator": 1}}}
    counts = r.replay(ledger, candidate, [second, first, first], manifest=task)
    assert (counts["started"], counts["completed"], counts["unfinished"]) == (2, 1, 1)
    assert counts["resolved_rate"] == {"numerator": 1, "denominator": 2}
    assert first["outcome"]["status"] == "failed"
    assert store.where("jobs", "status", "queued") == []
    assert store.where("jobs", "status", "benchmark_queued") == []
    with pytest.raises(c.ContractError):
        r.replay(ledger, candidate, [{**first, "verifier_digest": "sha256:" + "0" * 64}], manifest=task)
    wrong_task = copy.deepcopy(task)
    wrong_task["environment"]["limits"]["wall_sec"] += 1
    with pytest.raises(c.ContractError):
        r.replay(ledger, candidate, [first], manifest=wrong_task)


@pytest.mark.parametrize("action", ["benchmark_verify_v1", "verify_env", "test"])
def test_a_real_task_descriptor_never_falls_through_the_legacy_queue(store, descriptor, action):
    task, _ = descriptor
    capability = task["verifier"]["capability"]
    job = {"gym": "algo", "slug": "invented", "status": "queued", "created_at": 1,
           "action": action, "task_version_id": c.task_id(task),
           "requires": {"benchmark": capability}}
    store.set("jobs", "blocked", job)
    legacy = {"gym": "algo", "slug": "invented", "status": "queued", "created_at": 2, "action": "test"}
    store.set("jobs", "legacy", legacy)
    caps = {"task_host": True, "benchmarks": [capability]}
    assert routing.unmet(caps, job["requires"]) is None  # capability alone is insufficient
    assert routing.refuses(caps, job)
    assert jobqueue.lease(store, ["algo"], "worker", capabilities=caps)["id"] == "legacy"
    assert store.get("jobs", "blocked") == job


def test_a_real_task_descriptor_is_refused_before_runner_or_modal_artifact_access(descriptor, tmp_path, monkeypatch):
    task, _ = descriptor
    envelope = {"id": "blocked", "action": "benchmark_verify_v1", "task_version_id": c.task_id(task),
                "requires": {"benchmark": task["verifier"]["capability"]}}
    backend = Mock()
    runner = SimpleNamespace(backend=backend, current_job=None, _adapter_for=Mock())
    Runner.run_job(runner, envelope)
    runner._adapter_for.assert_not_called()
    backend.complete.assert_called_once_with("blocked", {
        "status": "error", "ok": False, "output": routing.BENCHMARK_UNAVAILABLE + "\n"})
    backend.reset_mock()
    forbidden = Mock(side_effect=AssertionError("no task execution"))
    monkeypatch.setattr("gymhub.envtasks.taskhost.verify_job", forbidden)
    monkeypatch.setattr(modalhost, "session_job", forbidden)
    outcome = modalhost._run(envelope, backend, tmp_path, {}, Mock())
    assert outcome == {"status": "error", "ok": False, "output": routing.BENCHMARK_UNAVAILABLE + "\n"}
    forbidden.assert_not_called()
    assert not backend.mock_calls
