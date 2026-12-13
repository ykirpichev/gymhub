"""What an attempt achieved and what it cost (#290): spend states, checks, attribution, comparable baselines."""
import sys

import pytest

from gymhub import packages
from gymhub.envtasks import catalog, outcome
from tests.test_board_auth import H, board  # noqa: F401
from tests.test_envtasks_rosters import _agent_client, _team, _token
from tests.test_envtasks_sessions import _env_tasks_on, _host, _setup, _submit, _workspace  # noqa: F401

pytestmark = [pytest.mark.workers_only, pytest.mark.skipif(sys.version_info < (3, 11), reason="env tasks")]

BUDGET = {"usd": 2.0, "agent_minutes": 120, "merge_checks": 20}
HUMAN = {"name": "Ann", "members": [{"kind": "human", "id": "ann"}]}
AGENT = {"name": "Bot", "members": [{"kind": "agent", "id": "bot", "name": "Bot"}]}
MIXED = {"name": "Ann+Bot", "members": [{"kind": "human", "id": "ann"}, {"kind": "agent", "id": "bot", "name": "Bot"}]}


def _attempt(sid, entrant, *, status="passed", reward=1, tier="trusted_worker", version="v1", budget=BUDGET,
             competition="", created=0, usage=None):
    session = {"session_id": sid, "entrant": entrant, "task_version_id": version, "competition_id": competition,
               "created_at": created, "state": "completed", "submission_id": "sub_" + sid}
    result = {"session_id": sid, "status": status, "reward": reward, "tier": tier, "elapsed_ms": 600_000,
              "usage": {"usd_sandbox": 0.01, "cost_usd": 0.01, "budget": budget, **(usage or {})}}
    return session, result


# ---- spend ------------------------------------------------------------------------------------------------

def test_spend_keeps_settled_pending_estimate_declared_and_unknown_apart():
    solo = outcome.spend({"usd_sandbox": 0.02, "cost_usd": 0.02, "over": []}, agents=0)
    assert solo["lines"] == [{"key": "workspace", "label": "Workspaces and merge checks", "usd": 0.02, "state": "estimate"}]
    assert solo["complete"] and solo["state"] == "complete" and solo["known_usd"] == 0.02

    # your own agent with no declared spend: unknown, never zero, total incomplete
    byo = outcome.spend({"usd_sandbox": 0.02, "usd_declared": None, "cost_usd": None}, agents=1)
    assert byo["lines"][-1] == {"key": "declared", "label": "Model spend for your own agents", "usd": None, "state": "unknown"}
    assert not byo["complete"] and byo["state"] == "unknown" and byo["known_usd"] == 0.02

    declared = outcome.spend({"usd_sandbox": 0.02, "usd_declared": 0.4, "cost_usd": 0.42}, agents=1)
    assert declared["lines"][-1]["state"] == "declared" and declared["complete"] and declared["known_usd"] == 0.42

    hosted = outcome.spend({"usd_sandbox": 0.05, "sandbox_metered": True, "sandbox_pending": False, "usd_hosted": 0.3,
                            "hosted_pending": True, "usd_worker": 0.01, "usd_controller": 0.002, "cost_usd": None}, agents=1)
    states = {line["key"]: line["state"] for line in hosted["lines"]}
    assert states == {"workspace": "settled", "inference": "pending", "worker": "estimate", "controller": "estimate"}
    assert not hosted["complete"] and hosted["state"] == "pending" and hosted["known_usd"] == 0.362
    unknown = outcome.spend({"usd_sandbox": 0.05, "usd_hosted": None, "cost_usd": None}, agents=1)
    assert unknown["lines"][1] == {"key": "inference", "label": "Hosted model inference", "usd": None, "state": "unknown"}


# ---- checks -----------------------------------------------------------------------------------------------

def test_checks_for_passed_failed_canceled_and_team_parts():
    session, result = _attempt("a", HUMAN)
    passed = outcome.checks(session, result, None)
    assert passed == {"status": "passed", "scored": True, "reward": 1, "verified": True, "tier": "trusted_worker", "wall_min": 10.0}
    session, result = _attempt("b", AGENT, status="failed", reward=0.4, tier="self_reported")
    failed = outcome.checks(session, result, None)
    assert failed["scored"] and not failed["verified"] and failed["reward"] == 0.4
    assert outcome.checks({"state": "cancelled"}, None, None) == {"status": "canceled", "scored": False}
    team = {"parts": [{"id": "money", "title": "Money"}, {"id": "ledger", "title": "Ledger"}, {"id": "pricing"}]}
    result["components"] = {"part_money": 1, "part_ledger": 0, "system": 0}
    out = outcome.checks(session, result, team)
    assert [(p["id"], p["passed"]) for p in out["parts"]] == [("money", True), ("ledger", False), ("pricing", None)]
    assert out["system_passed"] is False


# ---- attribution ------------------------------------------------------------------------------------------

def _summary():
    card = lambda title, landed, kind, approved, requests, rejected, state: {  # noqa: E731
        "title": title, "kind": kind, "state": state, "landed_by": landed, "landed_by_kind": "agent" if landed == "bot" else "human",
        "approved_by": approved, "requests": requests, "rejected": rejected}
    return {"members": [{"id": "ann", "kind": "human"}, {"id": "bot", "kind": "agent"}],
            "cards": [card("Money", "bot", "mechanical", "ann", 1, 0, "done"),
                      card("Payments", "bot", "judgment", "ann", 3, 2, "done"),
                      card("Pricing", "", "judgment", "", 0, 0, "open")],
            "asks": [{"text": "PRIVATE question"}]}


def test_attribution_names_proposer_and_reviewer_and_one_decision_example():
    out = outcome.attribution(_summary(), {"bot": "Bot", "ann": "You"})
    money, payments, pricing = out["changes"]
    assert money == {"title": "Money", "kind": "mechanical", "done": True, "proposed_by": "Bot", "proposed_by_kind": "agent",
                     "reviewed_by": "You", "reviewed_by_kind": "human", "requests": 1, "sent_back": 0}
    assert payments["sent_back"] == 2 and pricing["proposed_by"] is None and not pricing["done"]
    assert out["example"] == "Payments: 2 requests sent back by You before Bot's accepted revision; the part now passes."
    assert "PRIVATE" not in repr(out)  # no ask or chat text
    # without a rejection, an independent review is the example; without evidence there is none
    summary = _summary()
    summary["cards"][1]["rejected"] = 0
    assert outcome.attribution(summary, {"bot": "Bot", "ann": "You"})["example"].startswith("Money: proposed by Bot, reviewed")
    summary["cards"] = [summary["cards"][2]]
    assert outcome.attribution(summary, {})["example"] is None
    assert outcome.attribution(None, {}) == {"available": False, "changes": [], "example": None}


# ---- baselines --------------------------------------------------------------------------------------------

def test_baseline_only_when_comparable_and_explained_otherwise():
    mixed = _attempt("mixed", MIXED, created=10)
    solo = _attempt("solo", HUMAN, status="failed", reward=0.5, created=5)
    out = outcome.baseline(*mixed, [solo, mixed])
    assert out["available"] and out["session_id"] == "solo" and out["roster"] == "human"
    assert out["checks"]["reward"] == 0.5 and out["spend"]["complete"]

    cases = [
        ([], "no_other_attempt"),
        ([_attempt("x", HUMAN, version="v0")], "different_version"),
        ([_attempt("x", HUMAN, tier="self_reported")], "different_tier"),
        ([_attempt("x", HUMAN, competition="weekly")], "different_scope"),
        ([_attempt("x", HUMAN, budget={**BUDGET, "usd": 5.0})], "different_budget"),
        ([_attempt("x", MIXED)], "same_roster"),
        # the closest miss explains: a same-roster attempt beats an older version
        ([_attempt("x", HUMAN, version="v0"), _attempt("y", MIXED)], "same_roster"),
    ]
    for others, reason in cases:
        got = outcome.baseline(*mixed, others)
        assert not got["available"] and got["reason"] == reason and got["explanation"] == outcome.REASONS[reason], reason

    # failed or canceled attempts have no baseline; ungraded others are skipped; a session counts once
    failed_session, failed_result = _attempt("f", AGENT, status="infra_error", reward=None)
    assert outcome.baseline(failed_session, failed_result, [solo])["reason"] == "not_scored"
    assert outcome.baseline({"session_id": "c", "state": "cancelled"}, None, [solo])["reason"] == "not_scored"
    ungraded = _attempt("u", HUMAN, status="infra_error", reward=None)
    assert outcome.baseline(*mixed, [ungraded])["reason"] == "no_other_attempt"
    newer_solo = _attempt("solo2", HUMAN, created=8)
    assert outcome.baseline(*mixed, [solo, newer_solo, newer_solo])["session_id"] == "solo2"
    # agent-only compared with human-only
    agent = _attempt("agent", AGENT, created=12)
    assert outcome.baseline(*agent, [solo])["roster"] == "human"


# ---- the route --------------------------------------------------------------------------------------------

def _grade(host, status, reward):
    job = host.post("/v1/worker/lease", json={"gyms": []}).json()["job"]
    final = {"status": "done", "ok": True, "result": {"status": status, "reward": reward, "verify_ms": 5}}
    assert host.post(f"/v1/worker/jobs/{job['id']}/complete", json={"final": final, "lease_id": job["lease_id"]}).status_code == 200


def test_route_shows_own_attempts_with_a_baseline_and_hides_them_from_others(board, tmp_path):
    _, owner, ann, eve = _setup(board, tmp_path)
    catalog.publish(board.store, packages.load("terminal"))
    host = _host(board, owner)
    bot = _team(ann, include_me=False, agents=["Bot"])
    ids = []
    for entrant, status, reward in (("", "failed", 0.5), (bot["entrant_id"], "passed", 1)):
        session = ann.post("/api/env/sessions", headers=H, json={"gym": "terminal", "slug": "retry_storm",
                                                                 "entrant_id": entrant}).json()["session"]
        ids.append(session["session_id"])
        assert _submit(ann, ids[-1], _workspace({"inference_client/retry.py": b"x = 1\n"})).status_code == 200
        _grade(host, status, reward)
    data = ann.get(f"/api/env/sessions/{ids[1]}/outcome", headers=H).json()
    assert data["roster"] == "agent" and data["checks"]["status"] == "passed" and data["checks"]["verified"]
    assert data["spend"]["lines"][-1]["state"] == "unknown" and not data["spend"]["complete"]  # BYO agent, nothing declared
    assert data["baseline"]["available"] and data["baseline"]["session_id"] == ids[0]
    assert data["baseline"]["checks"]["reward"] == 0.5
    assert data["attribution"] == {"available": False, "changes": [], "example": None}
    assert "Counts describe" in data["note"]
    first = ann.get(f"/api/env/sessions/{ids[0]}/outcome", headers=H).json()
    assert first["baseline"]["session_id"] == ids[1]
    assert eve.get(f"/api/env/sessions/{ids[1]}/outcome", headers=H).status_code == 404
    agent = _agent_client(board, _token(ann, bot["entrant_id"], "bot")["token"])
    assert agent.get(f"/api/env/sessions/{ids[1]}/outcome").status_code in (200, 403)

    # a canceled attempt: no checks, no baseline, the reason given
    session = ann.post("/api/env/sessions", headers=H, json={"gym": "terminal", "slug": "retry_storm"}).json()["session"]
    assert ann.post(f"/api/env/sessions/{session['session_id']}/cancel", headers=H).status_code == 200
    canceled = ann.get(f"/api/env/sessions/{session['session_id']}/outcome", headers=H).json()
    assert canceled["checks"]["scored"] is False and canceled["baseline"]["reason"] == "not_scored"
