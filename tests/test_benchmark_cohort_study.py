"""Private lifecycle against synthetic board records and a simulated independent resolver."""

import json
from types import SimpleNamespace

import pytest

from gymhub.envtasks.benchmarks import cohort_study as study, contracts as c, editions as e, persistence as p
from tests.test_benchmark_cohort import assert_no_private_values
from tests.test_benchmark_cohort_outcomes import design
from tests.test_benchmark_firestore import backend  # noqa: F401
from tests.test_benchmark_ranking import attempt
from tests.test_benchmark_results import arena, next_revision  # noqa: F401

KEY = b"synthetic-only-key" * 2
TERMS = {"design_digest": c.digest({"study": 1}), "use_policy_digest": c.digest({"use": 1}), "scope": "synthetic"}


def permissions(actor, action, spec):
    if actor != "operator" and action != "admit":
        raise PermissionError
    members = [{"entrant_id": item["entrant_id"], "member_label": label,
                "receipt_digest": c.digest({"protocol": c.digest(spec), "label": label})}
               for block in spec["proposal"]["blocks"] for item in block["assignments"]
               for label in item["member_labels"]]
    return {"access": c.digest({"actor": actor, "action": action, "protocol": c.digest(spec)}),
            "members": [] if action == "retire" else members}


@pytest.fixture
def case(backend, arena):
    template, _, policy, _ = arena(starts=0)
    spec = study.protocol(design(template, policy), **TERMS)
    policy["cohort_digest"] = study.commitment(spec)
    e.publish_task(backend, template.get(e.TASKS, policy["task_versions"][0])["manifest"])
    draft = e.save_draft(backend, "round", policy)
    e.freeze(backend, "round", expected_digest=draft["policy_digest"])
    plan = design(backend, policy)
    state = SimpleNamespace(store=backend, at=99, policy=policy, plan=plan)
    state.registry = study.StudyRegistry(backend, signing_key=KEY, authorize=permissions, clock=lambda: state.at)

    def start(entrant, key, status=None):
        state.at = 110
        state.registry.admit(entrant, "round", policy["task_versions"][0], key)
        return attempt(backend, policy, entrant, key, status)

    state.start = start
    state.register = lambda: state.registry.register("operator", plan, **TERMS)
    state.capture = lambda: state.registry.capture("operator", "round")
    state.report = lambda: state.registry.report("operator", "round")
    state.read = lambda: backend.get(study.STUDIES, "round")
    return state


def test_sealed_replay_preserves_missing_and_latest_results(case):
    digest = case.register()
    case.plan["blocks"].reverse()
    assert case.register() == digest
    ticket, result = case.start("ent-h1", "one", "failed")
    revision = next_revision(result, recorded_at=130, outcome={"status": "passed", "reward": None})
    p.append(case.store, ticket["ledger_id"], ticket["reservation_id"], revision,
             expected_head=revision["previous"], at=130)
    case.start("ent-p1", "one", "failed")
    case.start("ent-a1", "one")
    case.at = 200
    ref = case.capture()
    report = case.report()
    assert report["access"] == "restricted" and report["scope"] == "synthetic"
    assert report["capture_ref"] == ref and report["protocol_digest"] == digest
    assert report["matched_label"] == "refused" and report["sampling_uncertainty"].startswith("unavailable")
    assert report["consistency"] == "per-document"
    assert report["mixed_minus"]["human"] == {"planned_pairs": 2, "pairs_with_denominators": 1,
                                             "resolved_rate_difference": None, "lower": "0", "upper": "1"}
    assert report["mixed_minus"]["agent"]["lower"] == "-1/2"
    assert len(report["cells"]) == 6
    mixed = next(row for row in report["cells"] if row["assigned"] == "mixed" and row["block"] == 1)
    assert mixed["costs"]["compute_measured"] == {"starts": 1, "micro_usd": "42"}
    assert mixed["costs"]["model_measured"] == {"starts": 0, "micro_usd": None}
    assert mixed["unknown_model_cost"] == 1
    assert sum(row["changed_verdict_starts"] for row in report["cells"]) == 1
    assert sum(row["unfinished"] for row in report["cells"]) == 1
    assert_no_private_values(report, case.plan)
    for private in (ticket["session_id"], ticket["ledger_id"], result["task_version_id"],
                    result["artifact_digest"], "operator", "recorded_at", "source_digest", "receipt_digest"):
        assert private not in json.dumps(report)
    case.store.set(p.JOURNALS, ticket["session_id"], {"broken": True})
    attempt(case.store, case.policy, "ent-h2", "late-source", "failed")
    assert case.capture() == ref and case.report() == report


def test_registration_and_capture_boundaries(case):
    with pytest.raises(e.Conflict):
        case.capture()
    case.at = 100
    with pytest.raises(e.Conflict, match="precede"):
        case.register()
    case.at = 99
    with pytest.raises(c.ContractError, match="commit"):
        case.registry.register("operator", case.plan, **{**TERMS, "scope": "restricted"})
    assert case.read() is None
    case.register()
    case.at = 199
    with pytest.raises(e.Conflict, match="open"):
        case.capture()
    with pytest.raises(e.Conflict, match="no capture"):
        case.report()
    case.at = 201
    case.capture()
    assert all(cell["resolved_rate"] is None for cell in case.report()["cells"])


def test_no_retroactive_registration(case):
    attempt(case.store, case.policy, "ent-p1", "existing")
    with pytest.raises(e.Conflict, match="admission history"):
        case.register()
    assert case.read() is None


def test_permission_coverage_and_operator_access(case):
    registry = case.registry
    with pytest.raises(PermissionError):
        registry.register("reader", case.plan, **TERMS)
    registry.authorize = lambda *_: True
    with pytest.raises(PermissionError):
        case.register()
    registry.authorize = permissions
    case.register()
    case.at = 200
    original = case.read()
    grants = permissions("operator", "capture", study.protocol(case.plan, **TERMS))
    registry.authorize = lambda *_: grants
    rows = grants["members"]
    for invalid in (rows[:-1], rows[1:] + rows[1:2], rows + rows[:1],
                    [{**rows[0], "receipt_digest": rows[1]["receipt_digest"]}, *rows[1:]],
                    [{**rows[0], "receipt_digest": c.digest({"changed": True})}, *rows[1:]]):
        grants["members"] = invalid
        with pytest.raises(PermissionError):
            case.capture()
    assert case.read() == original
    registry.authorize = permissions
    case.capture()
    for action in (registry.capture, registry.report, registry.retire):
        with pytest.raises(PermissionError):
            action("reader", "round")
    registry.authorize = lambda *_: None
    with pytest.raises(PermissionError):
        case.report()


def test_withdrawal_during_capture_is_terminal(case):
    case.register()
    case.at = 200
    calls = []

    def withdraw(actor, action, spec):
        if action == "capture":
            calls.append(action)
            if len(calls) == 2:
                case.registry.retire(actor, "round")
        return permissions(actor, action, spec)

    case.registry.authorize = withdraw
    with pytest.raises(e.Conflict):
        case.capture()
    assert json.loads(case.read()["payload"]) == {"edition": "round", "retired_at": 200}
    for operation in (case.register, case.capture, case.report):
        with pytest.raises(e.Conflict, match="retired"):
            operation()


def test_invalid_sources_fail_closed_and_reports_recheck_access(case):
    case.register()
    ticket, _ = case.start("ent-h1", "one", "passed")
    case.at = 201
    journal = case.store.get(p.JOURNALS, ticket["session_id"])
    case.store.set(p.JOURNALS, ticket["session_id"], {"malformed": True})
    before = case.read()
    with pytest.raises(c.ContractError):
        case.capture()
    assert case.read() == before
    case.store.set(p.JOURNALS, ticket["session_id"], journal)
    case.capture()
    checks = iter([permissions("operator", "report", study.protocol(case.plan, **TERMS)), None])
    case.registry.authorize = lambda *_: next(checks)
    with pytest.raises(PermissionError):
        case.report()
    case.registry.authorize = permissions
    case.registry.retire("operator", "round")
    assert set(json.loads(case.read()["payload"])) == {"edition", "retired_at"}
    with pytest.raises(e.Conflict):
        case.report()


def test_tampering_wrong_key_or_transplanted_capture(case):
    case.register()
    case.at = 200
    case.capture()
    doc = case.read()
    case.store.set(study.STUDIES, "other", doc)
    with pytest.raises(c.ContractError, match="edition mismatch"):
        case.registry.report("operator", "other")
    other = study.StudyRegistry(case.store, signing_key=b"x" * 32, authorize=permissions)
    with pytest.raises(c.ContractError, match="authentication"):
        other.report("operator", "round")
    case.store.set(study.STUDIES, "round", {**doc, "payload": doc["payload"].replace("synthetic", "restricted")})
    with pytest.raises(c.ContractError, match="authentication"):
        case.report()


def test_admission_requires_assignment_and_retry_keeps_one_start(case):
    def admit():
        return case.registry.admit("ent-h1", "round", case.policy["task_versions"][0], "key")

    with pytest.raises(e.Conflict):
        admit()
    case.register()
    with pytest.raises(e.Conflict):
        admit()
    case.at = 110
    with pytest.raises(PermissionError):
        case.registry.admit("outsider", "round", case.policy["task_versions"][0], "key")
    case.registry.authorize = lambda *_: None
    with pytest.raises(PermissionError):
        admit()
    case.registry.authorize = permissions
    intent = admit()
    case.at = 114
    assert admit() == intent
    case.at = 200
    with pytest.raises(e.Conflict):
        admit()
    case.capture()
    assert sum(row["started"] for row in case.report()["cells"]) == 1


def test_nonstudy_start_cannot_be_relabelled_or_dropped(case):
    case.register()
    attempt(case.store, case.policy, "ent-h1", "regular", "passed")
    case.at = 150
    with pytest.raises(e.Conflict, match="prior start"):
        case.registry.admit("ent-h1", "round", case.policy["task_versions"][0], "regular")
    case.at = 200
    with pytest.raises(e.Conflict, match="prior study authorization"):
        case.capture()
    with pytest.raises(e.Conflict, match="no capture"):
        case.report()


def test_revocation_before_binding_keeps_reservation_unbound(case):
    case.register()
    case.at = 110
    calls = []

    def deny_retry(actor, action, spec):
        calls.append(action)
        if len(calls) == 2:
            raise PermissionError
        return permissions(actor, action, spec)

    case.registry.authorize = deny_retry
    with pytest.raises(PermissionError):
        case.registry.admit("ent-h1", "round", case.policy["task_versions"][0], "key")
    case.registry.authorize = permissions
    case.at = 200
    case.capture()
    assert sum(cell["started"] for cell in case.report()["cells"]) == 0


def workspace(case):
    case.register()
    case.at = 110
    task = case.policy["task_versions"][0]
    intent = case.registry.admit("ent-h1", "round", task, "one")
    args = ("ent-h1", "round", task, intent["session_id"])
    return args, intent


def workspace_grant(actor, action, spec):
    assert actor == "ent-h1" and action == "workspace"
    return permissions(actor, "admit", spec)


def test_workspace_requires_distinct_current_grant_and_live_deadline(case):
    args, intent = workspace(case)
    snapshot = case.read()
    with pytest.raises(PermissionError):
        case.registry.check_workspace(*args)
    case.registry.authorize = workspace_grant
    assert case.registry.check_workspace(*args) is None
    for case.at in (intent["admitted_at"] - 1, intent["deadline"], 200):
        with pytest.raises(e.Conflict, match="window closed"):
            case.registry.check_workspace(*args)
    assert snapshot == case.read()


def test_workspace_rejects_generic_admission_or_changed_assignment(case):
    args, _ = workspace(case)
    other, _ = attempt(case.store, case.policy, "ent-h2", "generic")
    case.registry.authorize = lambda actor, action, spec: permissions(actor, "admit", spec)
    check = case.registry.check_workspace
    for changed in [("ent-h2", *args[1:]), (*args[:2], "other", args[3]),
                    (*args[:3], other["session_id"])]:
        with pytest.raises(PermissionError):
            check(*changed)


def test_workspace_rechecks_participation_and_retirement_during_reads(case):
    args, _ = workspace(case)
    calls = []

    def withdrawn(actor, action, spec):
        grant = workspace_grant(actor, action, spec)
        calls.append(action)
        if len(calls) == 2:
            grant["members"][0]["receipt_digest"] = c.digest({"withdrawn": True})
        return grant

    case.registry.authorize = withdrawn
    with pytest.raises(PermissionError, match="permissions changed"):
        case.registry.check_workspace(*args)
    assert calls == ["workspace", "workspace"]

    calls.clear()

    def retire(actor, action, spec):
        calls.append(action)
        if len(calls) == 2:
            case.registry.authorize = permissions
            case.registry.retire("operator", "round")
        return workspace_grant(actor, action, spec)

    case.registry.authorize = retire
    with pytest.raises(e.Conflict, match="retired"):
        case.registry.check_workspace(*args)
    case.registry.authorize = workspace_grant
    with pytest.raises(e.Conflict, match="retired"):
        case.registry.check_workspace(*args)


def test_workspace_refuses_completed_start_and_damaged_intent(case):
    args, intent = workspace(case)
    attempt(case.store, case.policy, "ent-h1", "one", "passed")
    case.at = 121
    case.registry.authorize = workspace_grant
    with pytest.raises(e.Conflict, match="already recorded"):
        case.registry.check_workspace(*args)
    case.store.set(study.a.INTENTS, args[3], {**intent, "deadline": 999})
    with pytest.raises(e.Conflict, match="intent"):
        case.registry.check_workspace(*args)
