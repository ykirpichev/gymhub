"""Pure checker for an UNREGISTERED matched-cohort proposal (docs/design/arena/cohort-export.md).

A proposal is a partial, private planning declaration: it is not the complete preregistration
protocol, a registration, a consent or participant-use decision, an authorization to export, or
evidence that any assignment, roster or configuration happened. Raw entrant IDs are private
inputs that a future lookup needs; the check output never echoes entrant IDs, member labels or
agent configuration references. Its content digest and aggregate counts are not anonymization
or an authorized release.

`bind_proposal` validates the *contents* of supplied edition/task records (shape, digests,
identities), not their authenticity: it cannot tell a stored record from a fabricated one.
Neither function reads a store, clock or network, and neither mutates its inputs. No outcomes,
outcome counts, estimators or matched labels are produced; the matched label is always refused.
"""

from __future__ import annotations

import copy
import json
import re
from collections import Counter

from . import admission as a, contracts as c, editions as e, ranking

MAX_ARMS = 3
MAX_BLOCKS = 32
MAX_HUMAN_SEATS = 16
MAX_AGENT_SEATS = 8
LABEL = re.compile(r"[a-z][a-z0-9_-]{0,31}\Z")
ROSTER_TYPES = ("human", "agent", "mixed")
ASSISTANCE = ("none", "permitted")
DENOMINATOR_RULES = ("all-starts@1", "exclude-infra@1")
MEMBER_REUSE = ("forbidden", "declared-dependent")
# Every declared arm field is classified exactly once as a matching key or an intended treatment.
FIELDS = ("roster_type", "human_seats", "agent_seats", "assistance", "limits")
BUDGET = ("wall_sec", "compute_micro_usd", "model_micro_usd")
EVIDENCE = {"configuration": "declared-unverified", "membership": "declared-unverified",
            "assignment": "declared-unverified", "cohort_policy": "unresolved-digest",
            "registration": "absent", "participant_use": "unavailable", "task_order": "unavailable"}
MATCHED_REFUSAL = ["unregistered", "configuration-unverified", "membership-unverified",
                   "task-order-unavailable", "participant-use-unavailable"]


def _label(value, context):
    if type(value) is not str or not LABEL.fullmatch(value):
        raise c.ContractError(f"{context} must be a study-local label [a-z][a-z0-9_-]{{0,31}}")


def _choice(value, choices, context):
    if type(value) is not str or value not in choices:
        raise c.ContractError(f"unsupported {context}")


def _bounded_int(value, minimum, maximum, context):
    if type(value) is not int or not minimum <= value <= maximum:
        raise c.ContractError(f"{context}: expected integer {minimum}..{maximum}")


def _list(value, minimum, maximum, context):
    if type(value) is not list or not minimum <= len(value) <= maximum:
        raise c.ContractError(f"{context}: expected a list of {minimum}..{maximum} items")
    return value


def _set(values, context):
    """Unordered field without repeats: canonical order is sorted; a duplicate is refused."""
    if len(set(values)) != len(values):
        raise c.ContractError(f"duplicate {context}")
    return sorted(values)


def _edition(value):
    c._keys(value, "edition_id policy_digest cohort_digest denominator_rule attempt_limit task_versions",
            "proposal edition")
    e._id(value["edition_id"])
    c._match(c.SHA256, value["policy_digest"], "policy digest")
    c._match(c.SHA256, value["cohort_digest"], "cohort digest")
    _choice(value["denominator_rule"], DENOMINATOR_RULES, "denominator rule")
    _bounded_int(value["attempt_limit"], 1, a.MAX_ENTRIES, "attempt limit")
    tasks = _list(value["task_versions"], 1, c.MAX_TASKS, "task versions")
    for task in tasks:
        c._match(c.TASK_ID, task, "task version")
    value["task_versions"] = _set(tasks, "task version")


def _arm(value):
    c._keys(value, "arm_id roster_type human_seats agent_seats assistance limits", "arm")
    _label(value["arm_id"], "arm ID")
    _choice(value["roster_type"], ROSTER_TYPES, "roster type")
    _bounded_int(value["human_seats"], 0, MAX_HUMAN_SEATS, "human seats")
    seats = _list(value["agent_seats"], 0, MAX_AGENT_SEATS, "agent seats")
    for ref in seats:
        c._match(c.SHA256, ref, "agent configuration reference")
    value["agent_seats"] = sorted(seats)  # one entry per seat: a multiset, repeats are kept
    _choice(value["assistance"], ASSISTANCE, "assistance")
    c._keys(value["limits"], " ".join(BUDGET), "arm limits")
    for key in BUDGET:
        c._integer(value["limits"][key], 1 if key == "wall_sec" else 0, f"limits.{key}")
    humans, agents, kind = value["human_seats"], len(value["agent_seats"]), value["roster_type"]
    if ((kind == "human" and (humans < 1 or agents))
            or (kind == "agent" and (humans or not agents or value["assistance"] != "none"))
            or (kind == "mixed" and (humans < 1 or not agents))):
        raise c.ContractError("arm roster type conflicts with its declared seats or assistance")


def cohort_proposal(value: dict) -> dict:
    """Validate and return a canonical copy of a schema-1 unregistered cohort proposal.

    Only fields defined as unordered are re-ordered (task versions, arms, blocks, assignments,
    member labels, matching sets, agent seats as a multiset). Nothing is silently deduplicated.
    """
    value = json.loads(c.canonical_json(value))  # 256 KiB bound, integers only; owns its data
    c._keys(value, "schema kind edition arms matching member_reuse blocks", "cohort proposal")
    c._header(value, "benchmark_cohort_proposal")
    _edition(value["edition"])
    arms = _list(value["arms"], 2, MAX_ARMS, "arms")
    for arm in arms:
        _arm(arm)
    _set([arm["arm_id"] for arm in arms], "arm ID")
    kinds = Counter(arm["roster_type"] for arm in arms)
    if max(kinds.values()) > 1 or kinds["mixed"] != 1:
        raise c.ContractError("expected exactly one mixed arm and at most one human and one agent baseline")
    value["arms"] = sorted(arms, key=lambda arm: arm["arm_id"])
    by_id = {arm["arm_id"]: arm for arm in arms}

    matching = value["matching"]
    c._keys(matching, "keys treatment", "matching")
    for name in ("keys", "treatment"):
        fields = _list(matching[name], 0, len(FIELDS), f"matching {name}")
        for field in fields:
            _choice(field, FIELDS, "matching field")
        matching[name] = _set(fields, f"matching {name} field")
    if set(matching["keys"]) & set(matching["treatment"]) or len(matching["keys"]) + len(matching["treatment"]) != len(FIELDS):
        raise c.ContractError("every arm field must be either a matching key or a treatment, once")
    if "roster_type" not in matching["treatment"] or "limits" not in matching["keys"]:
        raise c.ContractError("roster type is always a treatment and budgets are always matching keys")
    for field in FIELDS:
        distinct = {json.dumps(arm[field], sort_keys=True) for arm in arms}
        if field in matching["keys"] and len(distinct) != 1:
            raise c.ContractError("a matching key differs between arms")
        if field in matching["treatment"] and len(distinct) == 1:
            raise c.ContractError("a declared treatment does not differ between arms")

    _choice(value["member_reuse"], MEMBER_REUSE, "member reuse policy")
    blocks = _list(value["blocks"], 1, MAX_BLOCKS, "blocks")
    entrants, label_uses = [], Counter()
    for block in blocks:
        c._keys(block, "block_id assignments", "block")
        _label(block["block_id"], "block ID")
        assignments = _list(block["assignments"], len(arms), len(arms), "block assignments")
        for assignment in assignments:
            c._keys(assignment, "arm_id entrant_id member_labels", "assignment")
            _label(assignment["arm_id"], "assignment arm ID")
            if assignment["arm_id"] not in by_id:
                raise c.ContractError("assignment names an unknown arm")
            a._opaque(assignment["entrant_id"], "entrant ID")
            labels = _list(assignment["member_labels"], 0, MAX_HUMAN_SEATS, "member labels")
            for label in labels:
                _label(label, "member label")
            assignment["member_labels"] = _set(labels, "member label within one entrant")
            if len(labels) != by_id[assignment["arm_id"]]["human_seats"]:
                raise c.ContractError("member label count differs from the arm's human seats")
            entrants.append(assignment["entrant_id"])
            label_uses.update(labels)
        _set([assignment["arm_id"] for assignment in assignments], "arm in one block")
        block["assignments"] = sorted(assignments, key=lambda assignment: assignment["arm_id"])
    _set([block["block_id"] for block in blocks], "block ID")
    _set(entrants, "entrant assignment")  # repeated attempts belong in one entrant's ledger
    if value["member_reuse"] == "forbidden" and any(uses > 1 for uses in label_uses.values()):
        raise c.ContractError("member reuse is forbidden but a member label is assigned more than once")
    if len(entrants) > ranking.MAX_ENTRANTS or len(entrants) * len(value["edition"]["task_versions"]) > ranking.MAX_CELLS:
        raise c.ContractError("proposal exceeds bounded entrant/task cells")
    value["blocks"] = sorted(blocks, key=lambda block: block["block_id"])
    c.canonical_json(value)
    return value


def _dependence(proposal):
    """Aggregate reuse of declared labels/configuration references; never a sample count."""
    arms = {arm["arm_id"]: arm for arm in proposal["arms"]}
    member_uses, label_blocks, within_block = Counter(), {}, set()
    config_uses, repeated_within_entrant, agent_seats = Counter(), 0, 0
    for block in proposal["blocks"]:
        in_block = Counter()
        for assignment in block["assignments"]:
            in_block.update(assignment["member_labels"])
            for label in assignment["member_labels"]:
                label_blocks.setdefault(label, set()).add(block["block_id"])
            seats = arms[assignment["arm_id"]]["agent_seats"]
            agent_seats += len(seats)
            config_uses.update(seats)
            repeated_within_entrant += len(seats) != len(set(seats))
        member_uses.update(in_block)
        within_block.update(label for label, uses in in_block.items() if uses > 1)
    return {"member_reuse": proposal["member_reuse"],
            "human_seats": sum(member_uses.values()), "distinct_member_labels": len(member_uses),
            "member_labels_reused": sum(uses > 1 for uses in member_uses.values()),
            "member_labels_reused_within_block": len(within_block),
            "member_labels_in_multiple_blocks": sum(len(blocks) > 1 for blocks in label_blocks.values()),
            "agent_seats": agent_seats, "distinct_agent_configurations": len(config_uses),
            "agent_configurations_reused": sum(uses > 1 for uses in config_uses.values()),
            "entrants_repeating_a_configuration": repeated_within_entrant,
            "independent_unit": "undetermined"}


def bind_proposal(proposal: dict, edition_record: dict, task_records: dict) -> dict:
    """Check a proposal against supplied schema-1 frozen edition and task record contents.

    Returns an aggregate, private planning check that is always unregistered and never matched.
    """
    proposal = cohort_proposal(proposal)
    declared = proposal["edition"]
    record = copy.deepcopy(edition_record)
    if type(record) is not dict:
        raise c.ContractError("invalid edition record")
    e._id(record.get("id"))
    e._record(record, record["id"])
    if record["id"] != declared["edition_id"]:
        raise c.ContractError("edition record does not match the proposal edition")
    if record["state"] != "frozen":
        raise c.ContractError("proposal requires a frozen edition record")
    policy = record["policy"]
    if policy["schema"] != 1:
        raise c.ContractError("only schema-1 edition policies are supported")
    if (record["policy_digest"] != declared["policy_digest"]
            or policy["cohort_digest"] != declared["cohort_digest"]
            or policy["denominator_rule"] != declared["denominator_rule"]
            or policy["attempt_limit"] != declared["attempt_limit"]
            or sorted(policy["task_versions"]) != declared["task_versions"]):
        raise c.ContractError("proposal edition binding differs from the edition record")
    if any(arm["limits"] != policy["budget"] for arm in proposal["arms"]):
        raise c.ContractError("every arm's limits must equal the edition budget exactly")
    if type(task_records) is not dict or len(task_records) > c.MAX_TASKS or set(task_records) != set(policy["task_versions"]):
        raise c.ContractError("task records must be exactly the edition's task versions")
    for task in sorted(task_records):
        e._task_record(copy.deepcopy(task_records[task]), task)
    arm_counts = Counter(assignment["arm_id"] for block in proposal["blocks"] for assignment in block["assignments"])
    result = {
        "schema": 1, "kind": "benchmark_cohort_proposal_check",
        "status": "unregistered-proposal", "scope": "partial-private-declaration",
        "proposal_digest": c.digest(proposal),
        "edition_id": record["id"], "policy_digest": record["policy_digest"],
        "task_count": len(policy["task_versions"]), "block_count": len(proposal["blocks"]),
        "arms": [{"roster_type": arm["roster_type"], "human_seats": arm["human_seats"],
                  "agent_seats": len(arm["agent_seats"]), "assistance": arm["assistance"],
                  "assignments": arm_counts[arm["arm_id"]]}
                 for arm in sorted(proposal["arms"], key=lambda arm: ROSTER_TYPES.index(arm["roster_type"]))],
        "matching": dict(proposal["matching"]),
        "dependence": _dependence(proposal),
        "record_checks": {"edition": "supplied-contents-consistent", "tasks": "supplied-contents-consistent",
                          "authenticity": "not-established"},
        "evidence": dict(EVIDENCE),
        "matched_label": "refused", "matched_label_reasons": list(MATCHED_REFUSAL),
    }
    c.canonical_json(result)
    return result
