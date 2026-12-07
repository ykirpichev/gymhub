"""Bring your own agent: each team member adds and runs their own agents (their machine, their model
key, which GymHub never sees); only an agent's sponsor makes its tokens, and a token acts as its sponsor."""

import sys

import pytest

from tests.test_board_auth import H, board, client, sign_in  # noqa: F401  (fixture)
from tests.test_envtasks_rosters import TASK, _agent_client, _join, _team, _token
from tests.test_envtasks_sessions import _env_tasks_on, _setup  # noqa: F401  (fixture)

pytestmark = [pytest.mark.workers_only, pytest.mark.skipif(sys.version_info < (3, 11), reason="tomllib is Python 3.11+")]


def _agents(person, entrant_id):
    return {m["id"]: m for m in person.get(f"/api/env/entrants/{entrant_id}", headers=H).json()["entrant"]["members"] if m["kind"] == "agent"}


def test_each_member_brings_their_own_agent_and_only_they_make_its_tokens(board, tmp_path):
    _gym, _owner, ann, eve = _setup(board, tmp_path)
    team = _team(ann, "Mixed", agents=["Ann bot"])
    tid = team["entrant_id"]
    _join(ann, eve, tid)
    added = eve.post(f"/api/env/entrants/{tid}/agents", json={"name": "Eve bot", "model": "m", "harness": "h"}, headers=H)
    assert added.status_code == 200, added.text
    seen_by_eve, seen_by_ann = _agents(eve, tid), _agents(ann, tid)
    assert (seen_by_eve["ann-bot"]["yours"], seen_by_eve["eve-bot"]["yours"]) == (False, True)
    assert (seen_by_ann["ann-bot"]["yours"], seen_by_ann["eve-bot"]["yours"]) == (True, False)
    assert "sponsor_uid" not in seen_by_ann["eve-bot"]  # no uids on the page

    # The owner cannot make a token for Eve's agent, nor Eve for Ann's.
    assert ann.post(f"/api/env/entrants/{tid}/agent-tokens", json={"agent_id": "eve-bot"}, headers=H).status_code == 403
    assert eve.post(f"/api/env/entrants/{tid}/agent-tokens", json={"agent_id": "ann-bot"}, headers=H).status_code == 403
    token = _token(eve, tid, "eve-bot")
    # Eve's token acts as Eve: her session, her accountability.
    agent = _agent_client(board, token["token"])
    started = agent.post("/api/env/sessions", json=TASK)
    assert started.status_code == 200, started.text
    eve_uid = eve.get("/api/me").json()["user"]["uid"]
    assert board.store.get("sessions", started.json()["session"]["session_id"])["uid"] == eve_uid
    # Eve sees only her own token; the owner sees every live one, marked, and may revoke it.
    assert [t["agent_id"] for t in eve.get(f"/api/env/entrants/{tid}", headers=H).json()["entrant"]["tokens"]] == ["eve-bot"]
    owner_view = ann.get(f"/api/env/entrants/{tid}", headers=H).json()["entrant"]["tokens"]
    assert [(t["agent_id"], t["yours"]) for t in owner_view] == [("eve-bot", False)]

    # When Eve leaves, her agent leaves with her and its token stops working.
    assert eve.delete(f"/api/env/entrants/{tid}/members/human/{eve_uid}", headers=H).status_code == 200
    assert set(_agents(ann, tid)) == {"ann-bot"}
    assert agent.get("/api/env/whoami").status_code == 401


def test_a_sponsor_removes_their_own_agent_and_the_owner_revokes_any_token(board, tmp_path):
    _gym, _owner, ann, eve = _setup(board, tmp_path)
    team = _team(ann, "Pair")
    tid = team["entrant_id"]
    _join(ann, eve, tid)
    eve.post(f"/api/env/entrants/{tid}/agents", json={"name": "Eve bot"}, headers=H)
    token = _token(eve, tid, "eve-bot")
    assert ann.delete(f"/api/env/agent-tokens/{token['id']}", headers=H).status_code == 200
    assert _agent_client(board, token["token"]).get("/api/env/whoami").status_code == 401
    # Eve may remove her own agent but no one else.
    assert eve.delete(f"/api/env/entrants/{tid}/members/agent/eve-bot", headers=H).status_code == 200
    ann.post(f"/api/env/entrants/{tid}/agents", json={"name": "Ann bot"}, headers=H)
    assert eve.delete(f"/api/env/entrants/{tid}/members/agent/ann-bot", headers=H).status_code == 403
