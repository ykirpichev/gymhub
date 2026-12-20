"""Hosted planning is opt-in and never starts paid work or confers agent authority."""

from copy import deepcopy
from decimal import Decimal

import pytest

from gymhub.envtasks import hosted
from tests.test_board_auth import H, board, client, sign_in  # noqa: F401
from tests.test_envtasks_mcp import Attempt
from tests.test_envtasks_remote import _env  # noqa: F401

pytestmark = pytest.mark.workers_only


def fixture_plan():
    members = [{"kind": "human", "id": "ann"},
               {"kind": "agent", "id": "helper", "sponsor_uid": "ann"}]
    entrant = {"entrant_id": "ent_a", "owner_uid": "ann", "members": members}
    session = {"session_id": "ses_a", "entrant_id": "ent_a", "entrant": deepcopy(entrant),
               "where": "remote", "state": "running",
               "team": {"roles": {"ann": ["lead"], "helper": ["worker"]}}}
    return session, entrant, {"agents": [{"seat": "helper"}]}


def test_plan_is_ephemeral_and_price_cache_is_not_double_counted():
    session, entrant, body = fixture_plan()
    before = deepcopy((session, entrant, body))
    plan = hosted.preview(session, entrant, "ann", body)
    assert plan["limits"] == {"inference_budget_usd": 5, "runtime_minutes": 30, "max_parallel": 1}
    assert plan["agents"][0]["model"]["id"] == hosted.DEFAULT_MODEL
    assert not plan["launch_available"] and not plan["billing"]["compute_included"]
    assert (session, entrant, body) == before
    assert hosted.estimate_usd(hosted.DEFAULT_MODEL, input_tokens=1_000_000, cached_input_tokens=500_000,
                               output_tokens=100_000) == Decimal("0.2275")
    assert hosted.estimate_usd("kimi-k3-1-pro", input_tokens=100_000, output_tokens=20_000) == Decimal("0.4")


def test_nonowner_sponsor_can_plan_only_their_own_seat():
    session, entrant, body = fixture_plan()
    entrant["owner_uid"] = "eve"
    # Real sessions strip sponsor_uid from members and preserve the sponsors map instead.
    session["entrant"]["members"][1].pop("sponsor_uid")
    session["sponsors"] = {"helper": "ann"}
    assert hosted.preview(session, entrant, "ann", body)["agents"][0]["seat"] == "helper"
    with pytest.raises(hosted.PlanError) as exc:
        hosted.preview(session, entrant, "eve", body)
    assert exc.value.status == 403


@pytest.mark.parametrize("patch", [
    {"agents": []}, {"agents": [{"seat": "helper"}] * 5}, {"agents": [{"seat": "helper"}] * 2},
    {"agents": [{"seat": ["helper"]}]}, {"agents": [{"seat": "helper", "model": "arbitrary"}]},
    {"agents": [{"seat": "helper", "model": {"url": "https://evil.example"}}]},
    {"agents": [{"seat": "helper", "harness": "claude"}]}, {"endpoint": "https://evil.example"},
    {"limits": {"inference_budget_usd": float("nan")}}, {"limits": {"inference_budget_usd": float("inf")}},
    {"limits": {"inference_budget_usd": 26}}, {"limits": {"inference_budget_usd": 0}},
    {"limits": {"inference_budget_usd": True}}, {"limits": {"runtime_minutes": 1.5}},
    {"limits": {"runtime_minutes": 61}}, {"limits": {"max_parallel": False}},
    {"limits": {"max_parallel": 5}}, {"limits": {"usd": 1}}, {"limits": None},
])
def test_rejects_unsafe_or_ambiguous_plan(patch):
    session, entrant, body = fixture_plan()
    with pytest.raises(hosted.PlanError) as exc:
        hosted.preview(session, entrant, "ann", {**body, **patch})
    assert exc.value.status == 400


@pytest.mark.parametrize("change,status", [
    ("closed", 409), ("local", 409), ("archived", 409), ("removed", 404),
    ("new_sponsor", 403), ("old_sponsor", 403), ("no_human_lead", 409), ("agent_lead", 409),
])
def test_rechecks_rosters_roles_and_attempt(change, status):
    session, entrant, body = fixture_plan()
    if change == "closed": session["state"] = "cancelled"
    if change == "local": session["where"] = "local"
    if change == "archived": entrant["archived"] = True
    if change == "removed": entrant["members"] = entrant["members"][:1]
    if change == "new_sponsor": entrant["members"][1]["sponsor_uid"] = "eve"
    if change == "old_sponsor": session["sponsors"] = {"helper": "eve"}
    if change == "no_human_lead": session["team"]["roles"]["ann"] = ["worker"]
    if change == "agent_lead": session["team"]["roles"]["helper"] = ["lead", "worker"]
    with pytest.raises(hosted.PlanError) as exc:
        hosted.preview(session, entrant, "ann", body)
    assert exc.value.status == status


@pytest.mark.parametrize("counts", [
    {"input_tokens": 1, "cached_input_tokens": 2, "output_tokens": 0},
    {"input_tokens": -1, "output_tokens": 0}, {"input_tokens": True, "output_tokens": 0},
    {"input_tokens": 1, "output_tokens": 0.5},
])
def test_invalid_usage_is_not_treated_as_free(counts):
    with pytest.raises(hosted.PlanError):
        hosted.estimate_usd(hosted.DEFAULT_MODEL, **counts)


def test_http_preview_is_opt_in_human_only_and_has_no_launch_side_effects(board, tmp_path, monkeypatch):
    t = Attempt(board, tmp_path, monkeypatch)
    path = f"/api/env/sessions/{t.sid}/hosted-agents/preview"
    catalog = "/api/env/hosted-agents/catalog"
    body = {"agents": [{"seat": "claude"}, {"seat": "codex", "model": "kimi-k3-1-pro"}]}
    monkeypatch.delenv("GYMHUB_HOSTED_AGENTS", raising=False)
    assert t.ann.get(catalog, headers=H).status_code == 404
    assert t.ann.post(path, json=body, headers=H).status_code == 404
    monkeypatch.setenv("GYMHUB_HOSTED_AGENTS", "preview")
    assert [m["id"] for m in t.ann.get(catalog, headers=H).json()["models"]] == [hosted.DEFAULT_MODEL]
    assert t.ann.post(path, json=body, headers=H).status_code == 403
    body["agents"][1]["model"] = hosted.DEFAULT_MODEL
    session_before = board.store.get("sessions", t.sid)
    tokens_before = list(board.store.where("agent_tokens", "session_id", t.sid))
    reply = t.ann.post(path, json=body, headers=H)
    assert reply.status_code == 200, reply.text
    assert reply.json()["plan"]["status"] == "preview"
    assert board.store.get("sessions", t.sid) == session_before
    assert list(board.store.where("agent_tokens", "session_id", t.sid)) == tokens_before
    assert not t.calls
    assert t.ann.post(path, json=[], headers=H).status_code == 400
    assert t.ann.post(path, content="{", headers=H).status_code == 400
    assert t.ann.post(path, json=body).status_code == 403  # cookie writes need CSRF header
    assert client(board).get(catalog).status_code == 401
    eve = client(board)
    sign_in(eve, "eve")
    assert eve.post(path, json=body, headers=H).status_code == 404
    agent = t.agent("claude")
    denied = agent.post(path, json=body, headers=H)
    assert denied.status_code == 403 and "Only a person" in denied.text
    # The catalog has no attempt segment, so the existing token's attempt guard may deny it first.
    assert agent.get(catalog).status_code == 403
    monkeypatch.setattr("gymhub.envtasks.hosted_routes.can_run", lambda _user: False)
    assert t.ann.get(catalog, headers=H).status_code == 403
