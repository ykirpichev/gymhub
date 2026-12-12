"""Shared descriptive comparison and private synthetic design check.

Preview callers supply a disposable fixture store. An assignment is a label, never proof
of who participated. No individual activity or replay content enters the comparison.
"""

from __future__ import annotations

from fractions import Fraction

from . import cohort, contracts as c, editions as e, ranking


def _limits(cell):
    # Hold the denominator and scored outcomes fixed. Vary all remaining included
    # starts, including unverified results. No observations means no information.
    n = cell["denominator"]
    if not n:
        return Fraction(0), Fraction(1)
    return Fraction(cell["resolved"], n), Fraction(n - cell["failed"], n)


def _contrast(mixed, baseline):
    # Equal weight per planned block and task, even if an arm never started.
    low = high = difference = Fraction(0)
    observed = 0
    if mixed.keys() != baseline.keys() or not mixed:
        raise c.ContractError("incomplete comparison plan")
    for key, left in mixed.items():
        right = baseline[key]
        a, b = _limits(left)
        x, y = _limits(right)
        difference += a - x
        low += a - y
        high += b - x
        observed += bool(left["denominator"] and right["denominator"])
    n = len(mixed)
    # Reduced rational strings avoid precision loss and machine-integer overflow.
    return {"planned_pairs": n, "pairs_with_denominators": observed,
            "resolved_rate_difference": str(difference / n) if observed == n else None,
            "lower": str(low / n), "upper": str(high / n)}


def preview(store, proposal: dict) -> dict:
    """Compare all planned arms from a synthetic store, with no matched-study claim."""
    result, check = _compare(store, proposal)
    result.update(schema=1, kind="benchmark_cohort_preview", scope="synthetic-design-only",
                  evidence=check["evidence"], matched_label=check["matched_label"],
                  matched_label_reasons=check["matched_label_reasons"],
                  sampling_uncertainty="unavailable-no-registered-independent-units")
    c.canonical_json(result)
    return result


def _compare(store, proposal: dict) -> tuple[dict, dict]:
    """Internal calculation. Only the registry authenticates and projects restricted reports."""
    plan = cohort.cohort_proposal(proposal)
    edition = plan["edition"]["edition_id"]
    check = cohort.bind_proposal(plan, store.get(e.EDITIONS, edition),
                                 {task: store.get(e.TASKS, task) for task in plan["edition"]["task_versions"]})
    roles = {arm["arm_id"]: arm["roster_type"] for arm in plan["arms"]}
    seats = {item["entrant_id"]: (number, roles[item["arm_id"]])
             for number, block in enumerate(plan["blocks"], 1) for item in block["assignments"]}
    report = ranking.standings(store, edition, list(seats))
    if report["policy_digest"] != check["policy_digest"]:
        raise c.ContractError("edition changed during comparison")
    cells = {role: {} for role in roles.values()}
    claims = []
    for row in report["rows"]:
        block, role = seats[row["entrant_id"]]
        claims.append({"block": block, "assigned": role, **row["participation_claims"]})
        for task, counts in enumerate(row["tasks"], 1):
            cells[role][block, task] = {**{key: counts[key] for key in ranking.COUNTS},
                                       "resolved_rate": counts["resolved_rate"]}
    result = {
        "proposal_digest": check["proposal_digest"], "source_digest": report["source_digest"],
        "policy_digest": check["policy_digest"], "denominator_rule": report["denominator_rule"],
        "consistency": report["consistency"], "verification_basis": report["verification_basis"],
        "dependence": check["dependence"],
        "sensitivity": "fixed-denominator-unscored-and-empty-cells@1",
        "weighting": "equal-planned-block-task@1",
        "claims": sorted(claims, key=lambda row: (row["block"], row["assigned"])),
        "cells": [{"block": block, "task": task, "assigned": role, **counts}
                  for role in sorted(cells) for (block, task), counts in sorted(cells[role].items())],
        "mixed_minus": {role: _contrast(cells["mixed"], cells[role])
                        for role in sorted(cells) if role != "mixed"},
    }
    return result, check
