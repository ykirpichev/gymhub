"""Arena identities and edition storage; no Docker, provider or upstream data."""

import copy
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from gymhub.envtasks import contracts as legacy
from gymhub.envtasks.benchmarks import contracts as c, editions as e
from gymhub.store import SqliteStore


@pytest.fixture
def task():
    return json.loads((Path(__file__).parent / "fixtures/benchmarks/task-v1.json").read_text())


@pytest.fixture
def store(tmp_path):
    return SqliteStore(tmp_path / "arena.db")


def policy(task):
    return {"schema": 1, "kind": "benchmark_edition_policy", "task_versions": [c.task_id(task)],
            "starts_at": 100, "ends_at": 200, "attempt_limit": 2,
            "ranking_rule": "resolved-rate@1", "denominator_rule": "all-starts@1",
            "cohort_digest": "sha256:" + "e" * 64,
            "budget": {"wall_sec": 60, "compute_micro_usd": 1000000, "model_micro_usd": 1000000}}


def test_canonical_encoding_is_pinned_and_order_independent():
    assert c.canonical_json({"z": [True, None, 3], "a": "e\u0301"}) == b'{"a":"\xc3\xa9","z":[true,null,3]}'
    assert c.digest({"b": 2, "a": 1}) == "sha256:43258cff783fe7036d8a43033f830adfc60ec037382473548ac742b888292777"
    assert c.digest({"b": 2, "a": 1}) == c.digest({"a": 1, "b": 2})
    assert c.digest({"a": "e\u0301"}) == c.digest({"a": "é"})


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), 1.0, 2**63, -(2**63)-1, {1: "a"},
                                {"é": 1, "e\u0301": 2}, "\ud800", (1, 2)])
def test_nonportable_identity_values_rejected(bad):
    with pytest.raises(c.ContractError):
        c.canonical_json({"value": bad})


def test_size_and_depth_bounded():
    with pytest.raises(c.ContractError, match="256 KiB"):
        c.canonical_json({"big": "a" * c.MAX_RECORD_BYTES})
    deep = {}
    for _ in range(26):
        deep = {"nested": deep}
    with pytest.raises(c.ContractError, match="nesting"):
        c.canonical_json(deep)


def test_task_identity_owns_copy_and_all_verdict_inputs(task):
    clean = c.task_manifest(task)
    before = c.task_id(task)
    assert before.startswith("bt_") and len(before) == 67
    assert before == "bt_2b80e451445ea2d5131b0f106c857541846b58707cf1840e9b9527afc6bda057"
    assert c.task_id(dict(reversed(list(task.items())))) == before
    clean["environment"]["limits"]["verify_sec"] = 9
    assert task["environment"]["limits"]["verify_sec"] == 300
    for path, value in [(("environment", "limits", "verify_sec"), 301),
                        (("environment", "resources", "cpus"), 4),
                        (("environment", "image"), "image@sha256:" + "f"*64),
                        (("verifier", "config_digest"), "sha256:" + "f"*64),
                        (("artifact", "max_files"), 101),
                        (("benchmark", "release"), "2"),
                        (("team",), {"parts": [{"id": "a", "weight_percent": 100}]})]:
        changed = copy.deepcopy(task)
        parent = changed
        for key in path[:-1]:
            parent = parent[key]
        parent[path[-1]] = value
        assert c.task_id(changed) != before


@pytest.mark.parametrize("kind", ["snapshot", "native_solution", "git_patch"])
def test_artifact_capability_is_explicit(task, kind):
    task["artifact"]["kind"] = kind
    task["artifact"]["base_revision"] = "a"*40 if kind == "git_patch" else ""
    task["verifier"]["capability"] = f"benchmark/{kind}@1"
    assert c.task_manifest(task)["artifact"]["kind"] == kind
    task["verifier"]["capability"] = "task_host"
    with pytest.raises(c.ContractError, match="capability"):
        c.task_manifest(task)


@pytest.mark.parametrize("path", ["/etc/passwd", "../file", "a/../b", "a//b", "a/./b", "a\\b", "", "a\x00b", "src/*"])
def test_artifact_paths_reject_escapes_and_ambiguous_patterns(task, path):
    task["artifact"]["paths"] = [path]
    with pytest.raises(c.ContractError):
        c.task_manifest(task)


def test_path_order_is_canonical_and_overlapping_roots_are_rejected(task):
    expected = c.task_id(task)
    task["artifact"]["paths"].reverse()
    assert c.task_id(task) == expected
    task["artifact"]["paths"] = ["src", "src-other", "src/a"]
    with pytest.raises(c.ContractError, match="overlap"):
        c.task_manifest(task)


@pytest.mark.parametrize("path", ["a\x7fb", "a\x85b", "a\u2028b", "a\u2029b", " src"])
def test_nonprinting_or_untrimmed_paths_rejected(task, path):
    task["artifact"]["paths"] = [path]
    with pytest.raises(c.ContractError):
        c.task_manifest(task)


@pytest.mark.parametrize("team", [{"__name__": "x"}, {"": 1}, {"a"*1501: 1}, {"groups": [[1]]}])
def test_backend_incompatible_team_data_rejected(task, team):
    task["team"] = team
    with pytest.raises(c.ContractError):
        c.task_manifest(task)


def test_backend_depth_limit_includes_stored_wrapper(store, task):
    nested = {"value": 1}
    for _ in range(20):
        nested = {"child": nested}
    task["team"] = nested
    with pytest.raises(c.ContractError, match="nesting"):
        e.publish_task(store, task)


def test_nested_field_path_limit_checked_before_storage(task):
    task["team"] = {"x"*800: {"y"*800: 1}}
    with pytest.raises(c.ContractError, match="field path"):
        c.task_manifest(task)


@pytest.mark.parametrize("path,value", [(("schema",), True), (("schema",), 2), (("future",), 1),
    (("artifact", "kind"), []), (("artifact", "max_bytes"), True), (("artifact", "base_revision"), "main"),
    (("environment", "image"), "repo:latest"), (("environment", "network"), "public"),
    (("environment", "resources", "cpus"), 0), (("benchmark", "license"), ""),
    (("verifier", "config_digest"), "sha256:short")])
def test_malformed_or_new_task_contracts_fail_closed(task, path, value):
    parent = task
    for key in path[:-1]:
        parent = parent[key]
    parent[path[-1]] = value
    with pytest.raises(c.ContractError):
        c.task_manifest(task)


@pytest.mark.parametrize("key,value", [("schema", True), ("attempt_limit", 0), ("starts_at", -1),
    ("ends_at", 100), ("ranking_rule", "latest"), ("task_versions", []), ("future", "ignored")])
def test_bad_edition_policies_rejected(task, key, value):
    candidate = policy(task)
    candidate[key] = value
    with pytest.raises(c.ContractError):
        c.edition_policy(candidate)


def test_duplicate_tasks_and_unknown_budget_rejected(task):
    candidate = policy(task)
    candidate["task_versions"] *= 2
    with pytest.raises(c.ContractError, match="duplicate"):
        c.edition_policy(candidate)
    candidate = policy(task)
    candidate["budget"]["model_micro_usd"] = None
    with pytest.raises(c.ContractError):
        c.edition_policy(candidate)


def test_publish_is_immutable_and_freeze_preserves_legacy_records(store, task):
    old = legacy.Competition("weekly", "Legacy", ["old"], 1, 2).to_dict()
    store.set("competitions", "weekly", old)
    first = e.publish_task(store, task)
    assert e.publish_task(store, task) == first
    draft = e.save_draft(store, "alpha-1", policy(task))
    frozen = e.freeze(store, "alpha-1", expected_digest=draft["policy_digest"])
    assert frozen["state"] == "frozen"
    assert e.freeze(store, "alpha-1", expected_digest=draft["policy_digest"]) == frozen
    assert store.get("competitions", "weekly") == old
    assert legacy.Competition.from_dict(old).to_dict() == old
    with pytest.raises(e.Conflict, match="frozen"):
        e.save_draft(store, "alpha-1", policy(task), expected_digest=draft["policy_digest"])
    store.set(e.TASKS, first["id"], {**first, "manifest": {}})
    with pytest.raises(e.Conflict):
        e.publish_task(store, task)


def test_missing_task_and_corrupt_policy_cannot_freeze(store, task):
    draft = e.save_draft(store, "alpha", policy(task))
    with pytest.raises(c.ContractError, match="task version"):
        e.freeze(store, "alpha", expected_digest=draft["policy_digest"])
    assert store.get(e.EDITIONS, "alpha")["state"] == "draft"
    e.publish_task(store, task)
    draft["policy"]["attempt_limit"] = 5
    store.set(e.EDITIONS, "alpha", draft)
    with pytest.raises(c.ContractError, match="digest mismatch"):
        e.freeze(store, "alpha", expected_digest=draft["policy_digest"])


def test_stale_edit_and_stale_freeze_are_rejected(store, task):
    e.publish_task(store, task)
    first = e.save_draft(store, "alpha", policy(task))
    changed = policy(task)
    changed["attempt_limit"] = 3
    second = e.save_draft(store, "alpha", changed, expected_digest=first["policy_digest"])
    for action in (lambda: e.save_draft(store, "alpha", policy(task), expected_digest=first["policy_digest"]),
                   lambda: e.freeze(store, "alpha", expected_digest=first["policy_digest"]),
                   lambda: e.save_draft(store, "alpha", policy(task))):
        with pytest.raises(e.Conflict):
            action()
    assert store.get(e.EDITIONS, "alpha") == second


def test_lost_create_and_edit_responses_can_be_retried(store, task):
    first = e.save_draft(store, "alpha", policy(task))
    assert e.save_draft(store, "alpha", policy(task)) == first
    changed = policy(task)
    changed["attempt_limit"] = 3
    second = e.save_draft(store, "alpha", changed, expected_digest=first["policy_digest"])
    assert e.save_draft(store, "alpha", changed, expected_digest=first["policy_digest"]) == second


def test_edit_racing_freeze_preflight_cannot_freeze_unchecked_tasks(store, task):
    e.publish_task(store, task)
    first = e.save_draft(store, "alpha", policy(task))
    transact = store.transact
    changed = policy(task)
    changed["task_versions"] = ["bt_" + "f"*64]

    def interleave(collection, identity, callback):
        store.transact = transact
        e.save_draft(store, "alpha", changed, expected_digest=first["policy_digest"])
        return transact(collection, identity, callback)

    store.transact = interleave
    with pytest.raises(e.Conflict):
        e.freeze(store, "alpha", expected_digest=first["policy_digest"])
    assert store.get(e.EDITIONS, "alpha")["state"] == "draft"


def test_two_editors_cannot_silently_overwrite_each_other(store, task):
    first = e.save_draft(store, "alpha", policy(task))

    def edit(limit):
        changed = policy(task)
        changed["attempt_limit"] = limit
        try:
            return e.save_draft(store, "alpha", changed, expected_digest=first["policy_digest"])
        except e.Conflict:
            return None

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(edit, (3, 4)))
    assert sum(result is not None for result in results) == 1


def test_transaction_callbacks_are_retry_safe_and_do_not_mutate_input(store, task):
    original = store.transact

    def retry(collection, identity, callback):
        before = store.get(collection, identity)
        untouched = copy.deepcopy(before)
        first = callback(before)
        second = callback(before)
        assert before == untouched
        assert first == second
        return original(collection, identity, callback)

    store.transact = retry
    e.publish_task(store, task)
    draft = e.save_draft(store, "alpha", policy(task))
    assert e.freeze(store, "alpha", expected_digest=draft["policy_digest"])["state"] == "frozen"
