"""Pure result-history contracts and per-ledger replay fixtures; no persistence or ranking API.

Evidence labels describe supplied claims, not authentication. A future trusted writer must bind
them to verifier attestations and append atomically. These helpers cannot prove history is complete.
"""

from __future__ import annotations

import json
import re

from . import admission as a, contracts as c

SESSION_ID = re.compile(r"bs_[0-9a-f]{64}\Z")
REVISION_ID = re.compile(r"br_[0-9a-f]{64}\Z")
MAX_REVISIONS = 32


def _choice(value, choices, name):
    if type(value) is not str or value not in choices:
        raise c.ContractError(f"invalid {name}")


def result_revision(value: dict) -> dict:
    """Validate/copy one immutable result revision, including infrastructure failures."""
    value = json.loads(c.canonical_json(value))
    c._keys(value, "schema kind session_id task_version_id policy_digest revision previous reason "
            "recorded_at artifact_digest submitted_at verifier_digest outcome verification participation cost", "result revision")
    c._header(value, "benchmark_result_revision")
    c._match(SESSION_ID, value["session_id"], "session ID")
    c._match(c.TASK_ID, value["task_version_id"], "task version")
    for name in ("policy_digest", "verifier_digest"):
        c._match(c.SHA256, value[name], name)
    if value["artifact_digest"] is not None:
        c._match(c.SHA256, value["artifact_digest"], "artifact digest")
    c._integer(value["revision"], 1, "revision")
    if value["revision"] > MAX_REVISIONS:
        raise c.ContractError("result history exceeds revision limit")
    c._integer(value["recorded_at"], 0, "recorded_at")
    if value["artifact_digest"] is None:
        if value["submitted_at"] is not None:
            raise c.ContractError("a submission time requires an artifact")
    else:
        c._integer(value["submitted_at"], 0, "submitted_at")
        if value["submitted_at"] > value["recorded_at"]:
            raise c.ContractError("submission cannot postdate its result")
    if value["revision"] == 1:
        if value["previous"] is not None or value["reason"] != "initial":
            raise c.ContractError("initial result cannot supersede a revision")
    else:
        c._match(REVISION_ID, value["previous"], "previous revision")
        _choice(value["reason"], {"reverification", "infrastructure_correction"}, "supersession reason")
    outcome = value["outcome"]
    c._keys(outcome, "status reward", "outcome")
    _choice(outcome["status"], {"passed", "failed", "infra_error", "unfinished"}, "outcome status")
    if outcome["status"] == "unfinished" and value["artifact_digest"] is not None:
        raise c.ContractError("unfinished means no accepted submission receipt")
    if outcome["status"] in {"passed", "failed"}:
        if value["artifact_digest"] is None:
            raise c.ContractError("graded outcomes require an artifact digest")
    elif outcome["reward"] is not None:
        raise c.ContractError("ungraded outcomes cannot carry a reward")
    if outcome["reward"] is not None:
        c._keys(outcome["reward"], "numerator denominator", "upstream reward")
        c._integer(outcome["reward"]["numerator"], -(2**63), "reward numerator")
        c._integer(outcome["reward"]["denominator"], 1, "reward denominator")
    _choice(value["verification"], {"unverified", "trusted_worker"}, "outcome verification")
    participation = value["participation"]
    c._keys(participation, "declared_mode evidence_level evidence_digest", "participation provenance")
    _choice(participation["declared_mode"], {"unknown", "human", "agent", "mixed"}, "declared mode")
    _choice(participation["evidence_level"], {"declared", "observed_workspace", "controlled"}, "participation evidence")
    if participation["evidence_level"] == "declared":
        if participation["evidence_digest"] is not None:
            raise c.ContractError("declared participation has no observed evidence digest")
    else:
        c._match(c.SHA256, participation["evidence_digest"], "participation evidence digest")
    cost = value["cost"]
    c._keys(cost, "model_micro_usd model_source compute_micro_usd compute_source", "cost")
    for name in ("model", "compute"):
        amount, source = cost[f"{name}_micro_usd"], cost[f"{name}_source"]
        _choice(source, {"unknown", "declared", "measured"}, "cost source")
        if source == "unknown":
            if amount is not None:
                raise c.ContractError("unknown cost must remain null")
        else:
            c._integer(amount, 0, f"{name} cost")
    return value


def revision_id(value: dict) -> str:
    return "br_" + c.digest(result_revision(value)).removeprefix("sha256:")


def result_history(records: list[dict]) -> list[dict]:
    """Replay a complete single-attempt hash chain; identical deliveries are idempotent.

    Input order is immaterial. Missing parents, forks, changed artifacts and scope changes fail
    closed. The raw input bound includes repeated deliveries; callers must page/deduplicate first.
    """
    if type(records) is not list or len(records) > MAX_REVISIONS:
        raise c.ContractError("history must be a list of at most 32 revisions")
    unique = {}
    for value in records:
        record = result_revision(value)
        identity = revision_id(record)
        unique[identity] = record
    ordered = sorted(unique.items(), key=lambda item: item[1]["revision"])
    previous = None
    scope = None
    prior = None
    recorded_at = 0
    for index, (identity, record) in enumerate(ordered, 1):
        binding = tuple(record[key] for key in ("session_id", "task_version_id", "policy_digest"))
        if record["revision"] != index or record["previous"] != previous:
            raise c.ContractError("result history has a gap or fork")
        if scope is not None and scope != binding:
            raise c.ContractError("result history changes attempt scope")
        if record["recorded_at"] < recorded_at:
            raise c.ContractError("result history time went backwards")
        if prior is not None:
            if any(prior[key] != record[key] for key in ("artifact_digest", "submitted_at")):
                raise c.ContractError("reverification cannot change the submission receipt")
            if prior["verification"] == "trusted_worker" and record["verification"] != "trusted_worker":
                raise c.ContractError("an unverified recheck cannot supersede a trusted verdict")
            old_status, new_status = prior["outcome"]["status"], record["outcome"]["status"]
            if record["reason"] == "reverification":
                if old_status not in {"passed", "failed"} or new_status not in {"passed", "failed"}:
                    raise c.ContractError("reverification only revises graded outcomes")
            elif old_status != "infra_error" or new_status not in {"infra_error", "passed", "failed"}:
                raise c.ContractError("infrastructure correction must revise an infrastructure error")
        scope, previous, recorded_at = binding, identity, record["recorded_at"]
        prior = record
    return [record for _, record in ordered]


def replay(ledger: dict, policy: dict, records: list[dict], *, manifest: dict) -> dict:
    """Rebuild counts for one edition/entrant/task, from all its admitted starts and revisions.

    Only explicit all-starts@1 and exclude-infra@1 denominator policies are implemented. There is
    no leaderboard, attempt selection, retry allocation, reward aggregation or efficiency ranking.
    """
    if type(ledger) is not dict:
        raise c.ContractError("expected admission ledger")
    ledger = a._ledger(ledger, ledger.get("id"))
    policy = c.edition_policy(policy)
    context = ledger["context"]
    manifest = c.task_manifest(manifest)
    if c.task_id(manifest) != context["task_version_id"]:
        raise c.ContractError("replay task does not match admission")
    if policy["schema"] == 2:
        c.verification_terms(policy, manifest)
    verifier_digest = c.digest(manifest["verifier"])
    if (c.digest(policy) != context["policy_digest"]
            or context["task_version_id"] not in policy["task_versions"]
            or any(context[key] != policy[key] for key in ("starts_at", "ends_at", "attempt_limit"))):
        raise c.ContractError("replay policy does not match admission")
    rule = policy["denominator_rule"]
    _choice(rule, {"all-starts@1", "exclude-infra@1"}, "denominator policy")
    if type(records) is not list or len(records) > a.MAX_ENTRIES * MAX_REVISIONS:
        raise c.ContractError("replay exceeds bounded result input")
    attempts = {entry["session_id"]: entry for entry in ledger["entries"].values() if entry["state"] == "bound"}
    histories = {identity: [] for identity in attempts}
    for value in records:
        record = result_revision(value)
        identity = record["session_id"]
        if (identity not in attempts or record["task_version_id"] != context["task_version_id"]
                or record["policy_digest"] != context["policy_digest"]
                or record["recorded_at"] < attempts[identity]["bound_at"]
                or record["verifier_digest"] != verifier_digest):
            raise c.ContractError("result is not bound to this admitted attempt")
        if (record["submitted_at"] is not None
                and not attempts[identity]["bound_at"] <= record["submitted_at"] < attempts[identity]["deadline"]):
            raise c.ContractError("submission is outside the admitted attempt window")
        histories[identity].append(record)
    counts = {key: 0 for key in ("completed", "scored", "resolved", "infra_errors", "infra_excluded",
                                "unverified_results", "efficiency_eligible", "unknown_model_cost", "unknown_compute_cost")}
    for history in histories.values():
        ordered = result_history(history)
        latest = ordered[-1] if ordered else None
        if latest is None:
            counts["unknown_model_cost"] += 1
            counts["unknown_compute_cost"] += 1
            continue
        status = latest["outcome"]["status"]
        trusted = latest["verification"] == "trusted_worker"
        scored = trusted and status in {"passed", "failed"}
        counts["completed"] += status != "unfinished"
        counts["scored"] += scored
        counts["resolved"] += trusted and status == "passed"
        counts["infra_errors"] += status == "infra_error"
        counts["infra_excluded"] += trusted and status == "infra_error" and rule == "exclude-infra@1"
        counts["unverified_results"] += not trusted
        cost = latest["cost"]
        for name in ("model", "compute"):
            counts[f"unknown_{name}_cost"] += cost[f"{name}_micro_usd"] is None
        counts["efficiency_eligible"] += scored and all(cost[f"{name}_source"] == "measured" for name in ("model", "compute"))
    denominator = len(attempts) - counts["infra_excluded"]
    result = {"schema": 1, "kind": "benchmark_attempt_counts", "ledger_id": ledger["id"],
              "policy_digest": context["policy_digest"], "denominator_rule": rule, "started": len(attempts),
              **counts, "unfinished": len(attempts) - counts["completed"], "denominator": denominator,
              "resolved_rate": {"numerator": counts["resolved"], "denominator": denominator} if denominator else None}
    c.canonical_json(result)
    return result
