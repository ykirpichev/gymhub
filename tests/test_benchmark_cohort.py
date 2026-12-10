"""Unregistered cohort proposals bound to synthetic published tasks and frozen schema-1 editions.

Synthetic fixtures only: no participants, consent, registration, outcomes or export.
"""

import copy
import json
import socket
import time
from pathlib import Path

import pytest

from gymhub.envtasks.benchmarks import admission as a, cohort, contracts as c, editions as e
from gymhub.store import SqliteStore

FIXTURES = Path(__file__).parent / "fixtures/benchmarks"
COHORT = "sha256:" + "e" * 64
CONFIG_A = "sha256:" + "1" * 64
CONFIG_B = "sha256:" + "2" * 64
BUDGET = {"wall_sec": 60, "compute_micro_usd": 1000, "model_micro_usd": 2000}
SECRET = "SECRETVALUE"


def manifests():
    first = json.loads((FIXTURES / "task-v1.json").read_text())
    second = {**copy.deepcopy(first), "task_digest": "sha256:" + "f" * 64}
    return first, second


@pytest.fixture
def world(tmp_path):
    """Records written by the public helpers, then read back as plain JSON values."""
    store = SqliteStore(tmp_path / "cohort.db")
    tasks = [e.publish_task(store, manifest)["id"] for manifest in manifests()]
    policy = {"schema": 1, "kind": "benchmark_edition_policy", "task_versions": tasks,
              "starts_at": 100, "ends_at": 200, "attempt_limit": 2,
              "ranking_rule": "resolved-rate@1", "denominator_rule": "all-starts@1",
              "cohort_digest": COHORT, "budget": dict(BUDGET)}
    draft = e.save_draft(store, "study", policy)
    e.freeze(store, "study", expected_digest=draft["policy_digest"])
    edition = json.loads(json.dumps(store.get(e.EDITIONS, "study")))
    records = {task: json.loads(json.dumps(store.get(e.TASKS, task))) for task in tasks}
    return edition, records


def arm(arm_id, roster_type, humans, seats, assistance):
    return {"arm_id": arm_id, "roster_type": roster_type, "human_seats": humans, "agent_seats": list(seats),
            "assistance": assistance, "limits": dict(BUDGET)}


def assignment(arm_id, entrant, labels=()):
    return {"arm_id": arm_id, "entrant_id": entrant, "member_labels": list(labels)}


def three_arm(edition):
    return {
        "schema": 1, "kind": "benchmark_cohort_proposal",
        "edition": {"edition_id": "study", "policy_digest": edition["policy_digest"], "cohort_digest": COHORT,
                    "denominator_rule": "all-starts@1", "attempt_limit": 2,
                    "task_versions": list(edition["policy"]["task_versions"])},
        "arms": [arm("hybrid", "mixed", 1, [CONFIG_A], "permitted"),
                 arm("people", "human", 2, [], "permitted"),
                 arm("agents", "agent", 0, [CONFIG_A, CONFIG_A], "none")],
        "matching": {"keys": ["limits"], "treatment": ["agent_seats", "assistance", "human_seats", "roster_type"]},
        "member_reuse": "forbidden",
        "blocks": [
            {"block_id": "b1", "assignments": [assignment("hybrid", "ent-h1", ["m-ann"]),
                                               assignment("people", "ent-p1", ["m-bob", "m-cy"]),
                                               assignment("agents", "ent-a1")]},
            {"block_id": "b2", "assignments": [assignment("hybrid", "ent-h2", ["m-dee"]),
                                               assignment("people", "ent-p2", ["m-eve", "m-fay"]),
                                               assignment("agents", "ent-a2")]},
        ],
    }


def two_arm(edition):
    """Mixed versus agent: identical agent seats are a matching key; the human seat is the treatment."""
    value = three_arm(edition)
    value["arms"] = [arm("hybrid", "mixed", 1, [CONFIG_A, CONFIG_A], "none"),
                     arm("agents", "agent", 0, [CONFIG_A, CONFIG_A], "none")]
    value["matching"] = {"keys": ["agent_seats", "assistance", "limits"], "treatment": ["human_seats", "roster_type"]}
    value["blocks"] = [{"block_id": "b1", "assignments": [assignment("hybrid", "ent-h1", ["m-ann"]),
                                                          assignment("agents", "ent-a1")]}]
    return value


FIXED = {
    "status": "unregistered-proposal", "scope": "partial-private-declaration",
    "record_checks": {"edition": "supplied-contents-consistent", "tasks": "supplied-contents-consistent",
                      "authenticity": "not-established"},
    "evidence": {"configuration": "declared-unverified", "membership": "declared-unverified",
                 "assignment": "declared-unverified", "cohort_policy": "unresolved-digest",
                 "registration": "absent", "participant_use": "unavailable", "task_order": "unavailable"},
    "matched_label": "refused",
    "matched_label_reasons": ["unregistered", "configuration-unverified", "membership-unverified",
                              "task-order-unavailable", "participant-use-unavailable"],
}


def assert_no_private_values(result, proposal):
    text = json.dumps(result)
    for block in proposal["blocks"]:
        for item in block["assignments"]:
            assert item["entrant_id"] not in text
            assert all(label not in text for label in item["member_labels"])
        assert f'"{block["block_id"]}"' not in text
    for item in proposal["arms"]:
        assert f'"{item["arm_id"]}"' not in text
        assert all(ref.removeprefix("sha256:") not in text for ref in item["agent_seats"])
    assert COHORT.removeprefix("sha256:") not in text


def test_golden_three_arm_check_is_exact_and_echoes_no_private_values(world):
    edition, records = world
    proposal = three_arm(edition)
    result = cohort.bind_proposal(proposal, edition, records)
    assert result == {
        "schema": 1, "kind": "benchmark_cohort_proposal_check", **FIXED,
        "proposal_digest": "sha256:31bdbc57e628f5f76ae13eece25bc60df118c159a8bfc489aab2fb4bd0fff73a",
        "edition_id": "study", "policy_digest": edition["policy_digest"],
        "task_count": 2, "block_count": 2,
        "arms": [{"roster_type": "human", "human_seats": 2, "agent_seats": 0, "assistance": "permitted", "assignments": 2},
                 {"roster_type": "agent", "human_seats": 0, "agent_seats": 2, "assistance": "none", "assignments": 2},
                 {"roster_type": "mixed", "human_seats": 1, "agent_seats": 1, "assistance": "permitted", "assignments": 2}],
        "matching": {"keys": ["limits"], "treatment": ["agent_seats", "assistance", "human_seats", "roster_type"]},
        "dependence": {"member_reuse": "forbidden", "human_seats": 6, "distinct_member_labels": 6,
                       "member_labels_reused": 0, "member_labels_reused_within_block": 0,
                       "member_labels_in_multiple_blocks": 0,
                       "agent_seats": 6, "distinct_agent_configurations": 1, "agent_configurations_reused": 1,
                       "entrants_repeating_a_configuration": 2, "independent_unit": "undetermined"},
    }
    assert_no_private_values(result, proposal)


def test_two_identical_agent_configurations_are_two_seats_and_reported_as_dependence(world):
    edition, records = world
    proposal = two_arm(edition)
    result = cohort.bind_proposal(proposal, edition, records)
    assert result["proposal_digest"] == "sha256:224b7f74f04c89adbbd354fbdea7d4fead82aa11020be845173b1b4ef1ecfaf2"
    assert result["arms"] == [
        {"roster_type": "agent", "human_seats": 0, "agent_seats": 2, "assistance": "none", "assignments": 1},
        {"roster_type": "mixed", "human_seats": 1, "agent_seats": 2, "assistance": "none", "assignments": 1}]
    assert result["dependence"]["agent_seats"] == 4
    assert result["dependence"]["distinct_agent_configurations"] == 1
    assert result["dependence"]["agent_configurations_reused"] == 1
    assert result["dependence"]["entrants_repeating_a_configuration"] == 2
    assert result["matching"] == {"keys": ["agent_seats", "assistance", "limits"], "treatment": ["human_seats", "roster_type"]}
    assert_no_private_values(result, proposal)
    # One seat with a different configuration is a different multiset, so the key no longer matches.
    proposal["arms"][1]["agent_seats"] = [CONFIG_A, CONFIG_B]
    with pytest.raises(c.ContractError, match="matching key differs"):
        cohort.bind_proposal(proposal, edition, records)
    proposal["arms"][1]["agent_seats"] = [CONFIG_A]
    with pytest.raises(c.ContractError, match="matching key differs"):
        cohort.bind_proposal(proposal, edition, records)


def test_unordered_fields_share_identity_and_semantic_changes_do_not(world):
    edition, records = world
    proposal = three_arm(edition)
    digest = cohort.bind_proposal(proposal, edition, records)["proposal_digest"]
    shuffled = copy.deepcopy(proposal)
    shuffled["edition"]["task_versions"].reverse()
    shuffled["arms"].reverse()
    shuffled["blocks"].reverse()
    for block in shuffled["blocks"]:
        block["assignments"].reverse()
        for item in block["assignments"]:
            item["member_labels"].reverse()
    shuffled["matching"]["treatment"].reverse()
    shuffled["arms"][0]["agent_seats"] = [CONFIG_B, CONFIG_A]
    reference = copy.deepcopy(proposal)
    reference["arms"][2]["agent_seats"] = [CONFIG_A, CONFIG_B]
    assert (cohort.bind_proposal(shuffled, edition, records)["proposal_digest"]
            == cohort.bind_proposal(reference, edition, records)["proposal_digest"])
    assert cohort.cohort_proposal(shuffled) == cohort.cohort_proposal(reference)

    def changed(mutate):
        value = copy.deepcopy(proposal)
        mutate(value)
        return cohort.bind_proposal(value, edition, records)["proposal_digest"]

    variants = {
        changed(lambda v: v["blocks"][0]["assignments"][0].update(entrant_id="ent-other")),
        changed(lambda v: v["blocks"][0]["assignments"][0].update(member_labels=["m-zed"])),
        changed(lambda v: v["arms"][0].update(agent_seats=[CONFIG_B])),
        changed(lambda v: v["arms"][2].update(agent_seats=[CONFIG_A, CONFIG_A, CONFIG_A])),
        changed(lambda v: v.update(member_reuse="declared-dependent")),
        changed(lambda v: v["blocks"][0].update(block_id="b0")),
        changed(lambda v: v["arms"][0].update(arm_id="blend") or [x.update(arm_id="blend") for b in v["blocks"]
                                                                   for x in b["assignments"] if x["arm_id"] == "hybrid"]),
    }
    assert digest not in variants and len(variants) == 7


def test_pure_inputs_unchanged_deterministic_and_no_clock_network_or_store(world, monkeypatch):
    edition, records = world
    proposal = three_arm(edition)
    before = copy.deepcopy((proposal, edition, records))

    def forbidden(*_args, **_kwargs):
        raise AssertionError("checker used a clock, network or store")

    monkeypatch.setattr(time, "time", forbidden)
    monkeypatch.setattr(time, "monotonic", forbidden)
    monkeypatch.setattr(socket, "socket", forbidden)
    monkeypatch.setattr(SqliteStore, "get", forbidden)
    monkeypatch.setattr(SqliteStore, "transact", forbidden)
    first = cohort.bind_proposal(proposal, edition, records)
    assert cohort.bind_proposal(proposal, edition, records) == first
    assert (proposal, edition, records) == before
    canonical = cohort.cohort_proposal(proposal)
    canonical["blocks"][0]["assignments"][0]["member_labels"].append("m-new")
    assert proposal == before[0]
    first["evidence"]["registration"] = "present"
    assert cohort.bind_proposal(proposal, edition, records)["evidence"]["registration"] == "absent"


def test_bounded_entrant_cells_accept_limit_and_refuse_beyond(world):
    edition, records = world
    proposal = two_arm(edition)
    proposal["blocks"] = [{"block_id": f"b{n}", "assignments": [
        assignment("hybrid", f"h{n}", [f"m{n}"]), assignment("agents", f"a{n}")]} for n in range(32)]
    assert cohort.bind_proposal(proposal, edition, records)["block_count"] == 32  # 64 entrants x 2 tasks = 128
    proposal["blocks"].append({"block_id": "b32", "assignments": [
        assignment("hybrid", "h32", ["m32"]), assignment("agents", "a32")]})
    with pytest.raises(c.ContractError, match="1..32"):
        cohort.cohort_proposal(proposal)
    wide = three_arm(edition)
    wide["blocks"] = [{"block_id": f"b{n}", "assignments": [
        assignment("hybrid", f"h{n}", [f"x{n}"]), assignment("people", f"p{n}", [f"y{n}", f"z{n}"]),
        assignment("agents", f"a{n}")]} for n in range(22)]
    with pytest.raises(c.ContractError, match="entrant/task cells"):
        cohort.cohort_proposal(wide)


def edit(path, value):
    def apply(proposal):
        target = proposal
        for key in path[:-1]:
            target = target[key]
        target[path[-1]] = value
    return apply


def drop(path):
    def apply(proposal):
        target = proposal
        for key in path[:-1]:
            target = target[key]
        del target[path[-1]]
    return apply


INVALID = {
    "consent field": edit(["consent"], True),
    "registration time": edit(["registered_at"], 1),
    "caller counts": edit(["edition", "counts"], {"started": 1}),
    "arm outcome": edit(["arms", 0, "resolved_rate"], {"numerator": 1, "denominator": 1}),
    "assignment consent": edit(["blocks", 0, "assignments", 0, "consented"], True),
    "task order": edit(["task_order"], "random"),
    "missing member reuse": drop(["member_reuse"]),
    "schema bool": edit(["schema"], True),
    "schema 2": edit(["schema"], 2),
    "kind": edit(["kind"], "benchmark_cohort_protocol"),
    "float seats": edit(["arms", 1, "human_seats"], 2.0),
    "nan": edit(["arms", 1, "human_seats"], float("nan")),
    "infinite": edit(["edition", "attempt_limit"], float("inf")),
    "bool seats": edit(["arms", 0, "human_seats"], True),
    "bool attempts": edit(["edition", "attempt_limit"], True),
    "bool limit": edit(["arms", 0, "limits", "wall_sec"], True),
    "negative limit": edit(["arms", 0, "limits", "model_micro_usd"], -1),
    "too many humans": edit(["arms", 1, "human_seats"], 17),
    "too many agent seats": edit(["arms", 2, "agent_seats"], [CONFIG_A] * 9),
    "bad configuration ref": edit(["arms", 2, "agent_seats"], ["agent-v1", CONFIG_A]),
    "oversize": edit(["padding"], "a" * c.MAX_RECORD_BYTES),
    "non-string key": edit([1], "x"),
    "duplicate task": edit(["edition", "task_versions"], None),  # replaced below
    "bad task id": edit(["edition", "task_versions"], ["legacy-task"]),
    "attempt limit above ledger": edit(["edition", "attempt_limit"], a.MAX_ENTRIES + 1),
    "unknown denominator": edit(["edition", "denominator_rule"], "best-of@1"),
    "bad arm id": edit(["arms", 0, "arm_id"], "Hybrid"),
    "unknown roster": edit(["arms", 0, "roster_type"], "team"),
    "unknown assistance": edit(["arms", 0, "assistance"], "some"),
    "one arm": lambda p: p.update(arms=p["arms"][:1]),
    "four arms": lambda p: p["arms"].append(arm("extra", "human", 1, [], "none")),
    "duplicate arm id": edit(["arms", 1, "arm_id"], "hybrid"),
    "two mixed arms": edit(["arms", 1], arm("people", "mixed", 2, [CONFIG_B], "permitted")),
    "no mixed arm": edit(["arms", 0], arm("hybrid", "human", 1, [], "none")),
    "human arm with agent": edit(["arms", 1, "agent_seats"], [CONFIG_B]),
    "agent arm with human": edit(["arms", 2, "human_seats"], 1),
    "agent arm assisted": edit(["arms", 2, "assistance"], "permitted"),
    "mixed without agent": edit(["arms", 0, "agent_seats"], []),
    "mixed without human": edit(["arms", 0, "human_seats"], 0),
    "field in both": edit(["matching", "keys"], ["limits", "assistance"]),
    "field unclassified": edit(["matching", "treatment"], ["agent_seats", "human_seats", "roster_type"]),
    "budget as treatment": edit(["matching"], {"keys": [], "treatment": list(cohort.FIELDS)}),
    "roster as key": edit(["matching"], {"keys": ["limits", "roster_type"],
                                         "treatment": ["agent_seats", "assistance", "human_seats"]}),
    "unknown field": edit(["matching", "keys"], ["limits", "model"]),
    "duplicate matching field": edit(["matching", "keys"], ["limits", "limits"]),
    "key differs": edit(["matching"], {"keys": ["assistance", "limits"],
                                       "treatment": ["agent_seats", "human_seats", "roster_type"]}),
    "limits differ": edit(["arms", 0, "limits", "compute_micro_usd"], 999),
    "unknown reuse policy": edit(["member_reuse"], "allowed"),
    "no blocks": edit(["blocks"], []),
    "duplicate block": edit(["blocks", 1, "block_id"], "b1"),
    "unknown arm in block": edit(["blocks", 0, "assignments", 2, "arm_id"], "robots"),
    "missing arm in block": lambda p: p["blocks"][0].update(assignments=p["blocks"][0]["assignments"][:2]),
    "duplicate arm in block": edit(["blocks", 0, "assignments", 2], assignment("people", "ent-x", ["m-x", "m-y"])),
    "extra assignment": lambda p: p["blocks"][0]["assignments"].append(assignment("agents", "ent-x")),
    "entrant in two arms": edit(["blocks", 0, "assignments", 2, "entrant_id"], "ent-h1"),
    "entrant in two blocks": edit(["blocks", 1, "assignments", 2, "entrant_id"], "ent-a1"),
    "bad entrant": edit(["blocks", 0, "assignments", 0, "entrant_id"], "../ent"),
    "duplicate label in entrant": edit(["blocks", 0, "assignments", 1, "member_labels"], ["m-bob", "m-bob"]),
    "member count": edit(["blocks", 0, "assignments", 1, "member_labels"], ["m-bob"]),
    "bad member label": edit(["blocks", 0, "assignments", 0, "member_labels"], ["Ann Smith"]),
    "reuse within block": edit(["blocks", 0, "assignments", 1, "member_labels"], ["m-ann", "m-cy"]),
    "reuse across blocks": edit(["blocks", 1, "assignments", 0, "member_labels"], ["m-ann"]),
    "reuse across blocks and arms": edit(["blocks", 1, "assignments", 1, "member_labels"], ["m-ann", "m-fay"]),
}


@pytest.mark.parametrize("name", sorted(INVALID))
def test_malformed_or_unsupported_proposals_fail_closed(world, name):
    edition, records = world
    proposal = three_arm(edition)
    if name == "duplicate task":
        proposal["edition"]["task_versions"] = [proposal["edition"]["task_versions"][0]] * 2
    else:
        INVALID[name](proposal)
    with pytest.raises(c.ContractError):
        cohort.cohort_proposal(proposal)
    with pytest.raises(c.ContractError):
        cohort.bind_proposal(proposal, edition, records)


def test_declared_dependent_reuse_is_accepted_and_counted_not_sampled(world):
    edition, records = world
    proposal = three_arm(edition)
    proposal["member_reuse"] = "declared-dependent"
    proposal["blocks"][0]["assignments"][1]["member_labels"] = ["m-ann", "m-cy"]  # same block, other arm
    proposal["blocks"][1]["assignments"][0]["member_labels"] = ["m-ann"]  # another block
    dependence = cohort.bind_proposal(proposal, edition, records)["dependence"]
    assert dependence == {"member_reuse": "declared-dependent", "human_seats": 6, "distinct_member_labels": 4,
                          "member_labels_reused": 1, "member_labels_reused_within_block": 1,
                          "member_labels_in_multiple_blocks": 1,
                          "agent_seats": 6, "distinct_agent_configurations": 1, "agent_configurations_reused": 1,
                          "entrants_repeating_a_configuration": 2, "independent_unit": "undetermined"}


def test_errors_do_not_copy_supplied_values(world):
    edition, records = world
    cases = [edit(["blocks", 0, "assignments", 0, "entrant_id"], SECRET + "/x"),
             edit(["blocks", 0, "assignments", 0, "member_labels"], [SECRET]),
             edit(["arms", 0, "arm_id"], SECRET),
             edit(["arms", 2, "agent_seats"], [SECRET, CONFIG_A]),
             edit(["edition", "edition_id"], SECRET),
             edit(["member_reuse"], SECRET),
             edit([SECRET], 1)]
    for mutate in cases:
        proposal = three_arm(edition)
        mutate(proposal)
        with pytest.raises(c.ContractError) as caught:
            cohort.bind_proposal(proposal, edition, records)
        assert SECRET not in str(caught.value) and SECRET.lower() not in str(caught.value)


def schema2(edition):
    policy = {**copy.deepcopy(edition["policy"]), "schema": 2, "verification": {
        "rule": "post-submission-window@1", "queue_sec": 600, "max_grants": 1, "grant_micro_usd": 1000,
        "reverification": {"max_per_session": 0, "compute_micro_usd": 0}}}
    return {**edition, "policy": policy, "policy_digest": c.digest(policy)}


def tampered_policy(edition):
    value = copy.deepcopy(edition)
    value["policy"]["attempt_limit"] = 3
    return value


EDITION_CASES = {
    "draft": lambda edition, _: {**edition, "state": "draft"},
    "unknown state": lambda edition, _: {**edition, "state": "registered"},
    "policy digest mismatch": lambda edition, _: tampered_policy(edition),
    "fabricated frozen schema 2": lambda edition, _: schema2(edition),
    "other edition": lambda edition, _: {**edition, "id": "other"},
    "bad edition id": lambda edition, _: {**edition, "id": "../study"},
    "extra field": lambda edition, _: {**edition, "registered_at": 1},
    "not a record": lambda edition, _: [edition],
}


@pytest.mark.parametrize("name", sorted(EDITION_CASES))
def test_edition_record_contents_must_be_frozen_schema1_and_match(world, name):
    edition, records = world
    proposal = three_arm(edition)
    if name == "fabricated frozen schema 2":
        proposal["edition"]["policy_digest"] = schema2(edition)["policy_digest"]
    with pytest.raises(c.ContractError):
        cohort.bind_proposal(proposal, EDITION_CASES[name](edition, records), records)


@pytest.mark.parametrize("field, value", [
    ("policy_digest", "sha256:" + "0" * 64), ("cohort_digest", "sha256:" + "0" * 64),
    ("denominator_rule", "exclude-infra@1"), ("attempt_limit", 3), ("edition_id", "other"),
])
def test_every_declared_edition_binding_must_equal_the_record(world, field, value):
    edition, records = world
    proposal = three_arm(edition)
    proposal["edition"][field] = value
    cohort.cohort_proposal(proposal)  # well formed, but bound to something else
    with pytest.raises(c.ContractError):
        cohort.bind_proposal(proposal, edition, records)


def test_declared_task_set_must_equal_the_edition(world):
    edition, records = world
    proposal = three_arm(edition)
    proposal["edition"]["task_versions"][0] = "bt_" + "0" * 64
    with pytest.raises(c.ContractError, match="binding differs"):
        cohort.bind_proposal(proposal, edition, records)
    proposal["edition"]["task_versions"] = proposal["edition"]["task_versions"][1:]
    with pytest.raises(c.ContractError, match="binding differs"):
        cohort.bind_proposal(proposal, edition, records)


@pytest.mark.parametrize("key", ["wall_sec", "compute_micro_usd", "model_micro_usd"])
def test_equal_limits_that_differ_from_the_edition_budget_are_refused(world, key):
    edition, records = world
    proposal = three_arm(edition)
    for item in proposal["arms"]:
        item["limits"][key] += 1
    cohort.cohort_proposal(proposal)  # equal across arms, so the declaration itself is consistent
    with pytest.raises(c.ContractError, match="edition budget exactly"):
        cohort.bind_proposal(proposal, edition, records)


def task_cases(records):
    first, second = sorted(records)
    extra = "bt_" + "0" * 64
    return {
        "missing": {first: records[first]},
        "extra": {**records, extra: {**records[first], "id": extra}},
        "not a mapping": list(records.values()),
        "not a record": {**records, first: None},
        "wrong kind": {**records, first: {**records[first], "kind": "benchmark_task"}},
        "extra field": {**records, first: {**records[first], "verified": True}},
        "schema bool": {**records, first: {**records[first], "schema": True}},
        "swapped id": {**records, first: records[second]},
        "malformed manifest": {**records, first: {**records[first], "manifest": {}}},
        "changed manifest": {**records, first: {**records[first], "manifest": {
            **records[first]["manifest"], "task_digest": "sha256:" + "9" * 64}}},
    }


@pytest.mark.parametrize("name", ["missing", "extra", "not a mapping", "not a record", "wrong kind", "extra field",
                                  "schema bool", "swapped id", "malformed manifest", "changed manifest"])
def test_task_records_must_be_exactly_the_editions_intact_tasks(world, name):
    edition, records = world
    with pytest.raises(c.ContractError):
        cohort.bind_proposal(three_arm(edition), edition, task_cases(records)[name])


@pytest.mark.parametrize("name", ["not a record", "wrong kind", "extra field", "schema bool", "swapped id",
                                  "malformed manifest", "changed manifest"])
def test_shared_task_reader_keeps_freeze_and_admission_fail_closed(world, tmp_path, name):
    """The extracted editions._task_record still guards the existing store readers."""
    edition, records = world
    first = sorted(records)[0]
    bad = task_cases(records)[name][first]
    store = SqliteStore(tmp_path / "readers.db")
    for task, record in records.items():
        store.set(e.TASKS, task, record)
    if bad is None:
        store.delete(e.TASKS, first)
    else:
        store.set(e.TASKS, first, bad)
    draft = e.save_draft(store, "later", edition["policy"])
    # A malformed manifest raises from task_id with its own message, as before the extraction.
    message = None if name == "malformed manifest" else f"missing or inconsistent task version: {first}"
    with pytest.raises(c.ContractError, match=message):
        e.freeze(store, "later", expected_digest=draft["policy_digest"])
    assert store.get(e.EDITIONS, "later")["state"] == "draft"
    store.set(e.EDITIONS, "later", {**draft, "state": "frozen"})
    with pytest.raises(c.ContractError):
        a.reserve(store, "later", "entrant", first, "key", at=110)
    assert e._task_record(records[first], first) == records[first]["manifest"]
