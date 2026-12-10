"""Opt-in policy contracts only; freeze and legacy execution remain fenced."""
import copy

import pytest

from gymhub.envtasks.benchmarks import admission as a, budgets as b, completion as q, contracts as c, editions as e, results as r
from tests.test_benchmark_contracts import task, store, policy  # noqa: F401
from tests.test_benchmark_results import arena  # noqa: F401


def version2(task):
    return {**policy(task), "schema": 2, "verification": {
        "rule": "post-submission-window@1", "queue_sec": 600, "max_grants": 1,
        "grant_micro_usd": 1000000, "reverification": {"max_per_session": 0, "compute_micro_usd": 0}}}


def test_v1_preserves_bytes_digest_and_large_cap_and_rejects_v2_fields(task):
    original = policy(task)
    original["budget"]["compute_micro_usd"] = 2**63 - 1
    assert c.canonical_json(c.edition_policy(original)) == c.canonical_json(original)
    assert c.digest(c.edition_policy(original)) == c.digest(original)
    with pytest.raises(c.ContractError):
        c.edition_policy({**original, "verification": version2(task)["verification"]})
    with pytest.raises(c.ContractError):
        c.edition_policy({**original, "schema": 2})


def test_v2_is_strict_owned_copy_and_draft_can_replay_and_edit(store, task):
    candidate = version2(task)
    original = copy.deepcopy(candidate)
    validated = c.edition_policy(candidate)
    validated["verification"]["queue_sec"] += 1
    assert candidate == original
    first = e.save_draft(store, "window", candidate)
    assert e.save_draft(store, "window", candidate) == first
    assert first["policy_digest"] != c.digest(policy(task))
    changed = e.save_draft(store, "window", validated, expected_digest=first["policy_digest"])
    assert changed["policy_digest"] != first["policy_digest"]
    with pytest.raises(e.Conflict):
        e.save_draft(store, "window", candidate, expected_digest=first["policy_digest"])


@pytest.mark.parametrize("path,value", [
    (("schema",), True), (("schema",), 3), (("kind",), "benchmark_budget"),
    (("verification", "rule"), "post-submission-window@2"),
    (("verification", "queue_sec"), 59), (("verification", "queue_sec"), 3601),
    (("verification", "queue_sec"), True), (("verification", "queue_sec"), 600.0),
    (("verification", "max_grants"), 2), (("verification", "max_grants"), True),
    (("verification", "grant_micro_usd"), 0), (("verification", "grant_micro_usd"), 1000001),
    (("verification", "grant_micro_usd"), True),
    (("verification", "reverification", "max_per_session"), 1),
    (("verification", "reverification", "compute_micro_usd"), 1),
    (("verification", "reverification", "compute_micro_usd"), False),
    (("verification", "reverification", "extra"), 0),
    (("verification", "extra"), "ignored"), (("budget", "compute_micro_usd"), 2**53),
])
def test_invalid_v2_policy_fields_rejected(task, path, value):
    candidate = version2(task)
    parent = candidate
    for key in path[:-1]:
        parent = parent[key]
    parent[path[-1]] = value
    with pytest.raises(c.ContractError):
        c.edition_policy(candidate)


@pytest.mark.parametrize("queue", [60, 3600])
def test_valid_policy_bounds_and_window_terms(task, queue):
    candidate = version2(task)
    candidate["verification"].update(queue_sec=queue, grant_micro_usd=2**53 - 1)
    candidate["budget"]["compute_micro_usd"] = 2**53 - 1
    terms = c.verification_terms(candidate, task)
    assert terms == {"rule": "post-submission-window@1", "queue_sec": queue, "max_grants": 1,
                     "grant_micro_usd": 2**53 - 1, "verify_sec": task["environment"]["limits"]["verify_sec"]}


def test_task_window_bound_and_references(store, task):
    candidate = version2(task)
    for value, valid in [(21000, True), (21001, False), (2**63 - 1, False)]:
        changed = copy.deepcopy(task)
        changed["environment"]["limits"]["verify_sec"] = value
        candidate["task_versions"] = [c.task_id(changed)]
        if valid:
            assert c.verification_terms(candidate, changed)["verify_sec"] == value
        else:
            with pytest.raises(c.ContractError, match="six hours"):
                c.verification_terms(candidate, changed)
    with pytest.raises(c.ContractError, match="referenced"):
        c.verification_terms(candidate, task)
    with pytest.raises(c.ContractError, match="schema-2"):
        c.verification_terms(policy(task), task)


def test_v2_freeze_and_admission_are_explicitly_disabled_without_mutation(store, task):
    e.publish_task(store, task)
    draft = e.save_draft(store, "window", version2(task))
    with pytest.raises(e.Conflict, match="freeze is not enabled"):
        e.freeze(store, "window", expected_digest=draft["policy_digest"])
    assert store.get(e.EDITIONS, "window") == draft
    # Privileged/manual frozen records must not bypass the legacy admission/creation fence.
    store.set(e.EDITIONS, "window", {**draft, "state": "frozen"})
    with pytest.raises(e.Conflict, match="admission is not enabled"):
        a.reserve(store, "window", "entrant", c.task_id(task), "key", at=110)
    assert store.where_all(a.LEDGERS, {"context.edition_id": "window"}) == []


def test_v2_freeze_checks_each_task_window_before_enablement_gate(store, task):
    large = copy.deepcopy(task)
    large["environment"]["limits"]["verify_sec"] = 21001
    ids = [e.publish_task(store, manifest)["id"] for manifest in (task, large)]
    candidate = version2(task)
    candidate["task_versions"] = ids
    draft = e.save_draft(store, "window", candidate)
    with pytest.raises(c.ContractError, match="six hours"):
        e.freeze(store, "window", expected_digest=draft["policy_digest"])
    assert store.get(e.EDITIONS, "window") == draft


def test_v1_budget_and_completion_creation_cannot_handle_manually_written_v2_session(arena):
    store, ledger, old_policy, records = arena(starts=1)
    manifest = store.get(e.TASKS, records[0]["task_version_id"])["manifest"]
    new_policy = {**old_policy, "schema": 2, "verification": version2(manifest)["verification"]}
    new_policy["verification"]["grant_micro_usd"] = 50
    edition = store.get(e.EDITIONS, "round")
    edition.update(policy=new_policy, policy_digest=c.digest(new_policy))
    store.set(e.EDITIONS, "round", edition)
    session = records[0]["session_id"]
    key = next(k for k, entry in ledger["entries"].items() if entry["session_id"] == session)
    with pytest.raises(e.Conflict, match="admission is not enabled"):
        b.hold(store, session, "key", "resource", 30, at=116)
    with pytest.raises(e.Conflict, match="admission is not enabled"):
        q.create(store, ledger["id"], key, expected_head=None, reason="initial", authorization={"worker_id": "worker", "destination_id": "host",
            "deployment_digest": "sha256:" + "a" * 64, "artifact_ref": "blob",
            "hold_id": "a" * 64, "expires_at": 160}, at=116)
    assert store.get(b.BUDGETS, session) is None
    assert store.get(q.JOBS, q.job_id(session, None)) is None


def test_pure_v2_replay_preserves_ranking_math_without_enabling_admission(arena):
    store, ledger, old_policy, records = arena(starts=2)
    manifest = store.get(e.TASKS, records[0]["task_version_id"])["manifest"]
    expected = r.replay(ledger, old_policy, records, manifest=manifest)
    # Pure synthetic fixture, not a migration or a write of frozen runtime records.
    candidate = {**old_policy, "schema": 2, "verification": version2(manifest)["verification"]}
    candidate["verification"]["grant_micro_usd"] = 50
    fixture = copy.deepcopy(ledger)
    fixture["context"]["policy_digest"] = c.digest(candidate)
    revised = [{**record, "policy_digest": c.digest(candidate)} for record in records]
    assert r.replay(fixture, candidate, revised, manifest=manifest) == {**expected, "policy_digest": c.digest(candidate)}
