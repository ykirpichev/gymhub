"""Agents on boards behind IAP: the worker-only service (GYMHUB_SURFACE=workers, no IAP) also serves the
environment-task routes to agent tokens (Bearer ga_...), and to nothing else."""

import sys

import pytest

from gymhub.envtasks import teams
from tests.test_board_auth import H, board, client, sign_in  # noqa: F401  (fixture)
from tests.test_envtasks_rosters import TASK, _agent_client, _team, _token
from tests.test_envtasks_sessions import _env_tasks_on, _setup  # noqa: F401  (fixture)

pytestmark = [pytest.mark.workers_only, pytest.mark.skipif(sys.version_info < (3, 11), reason="tomllib is Python 3.11+")]


def test_the_worker_surface_serves_agent_tokens_their_session_routes_only(board, tmp_path, monkeypatch):
    _gym, _owner, ann, _eve = _setup(board, tmp_path)
    team = _team(ann, "Ann's bots", include_me=False, agents=["Claude"])
    token = _token(ann, team["entrant_id"], team["members"][0]["id"])["token"]
    monkeypatch.setenv("GYMHUB_SURFACE", "workers")

    agent = _agent_client(board, token)
    assert agent.get("/api/env/whoami").json()["kind"] == "agent"
    assert agent.get("/api/env/tasks").status_code == 200
    started = agent.post("/api/env/sessions", json=TASK)
    assert started.status_code == 200, started.text
    session_id = started.json()["session"]["session_id"]
    assert agent.get(f"/api/env/sessions/{session_id}").status_code == 200
    # Still only what an agent token may do, and only under /api/env/.
    assert agent.post(f"/api/env/entrants/{team['entrant_id']}/invites").status_code == 403
    assert agent.get("/api/me").status_code == 404
    assert agent.get("/").status_code == 404

    # A person's cookie, a personal token or no token get nothing here: people use the IAP address.
    assert ann.get("/api/env/tasks", headers=H).status_code == 404
    assert ann.get("/api/env/whoami", headers=H).status_code == 404
    personal = client(board)
    personal.headers.update({"Authorization": "Bearer gp_x_y", "X-Gymhub": "1"})
    assert personal.get("/api/env/tasks").status_code == 404
    assert client(board).get("/api/env/tasks").status_code == 404
    # A made-up agent token reaches the routes and is refused there.
    assert _agent_client(board, "ga_nobody_secret").get("/api/env/whoami").status_code == 401


def test_a_new_agent_token_says_which_address_to_call(board, tmp_path, monkeypatch):
    _gym, _owner, ann, _eve = _setup(board, tmp_path)
    team = _team(ann, "Pair", agents=["Claude"])
    agent_id = [m for m in team["members"] if m["kind"] == "agent"][0]["id"]
    reply = ann.post(f"/api/env/entrants/{team['entrant_id']}/agent-tokens", json={"agent_id": agent_id}, headers=H).json()
    assert reply["board_url"] == ""  # not behind IAP: this board's own address

    monkeypatch.setenv("GYMHUB_WORKER_URL", "https://board-workers.example")
    monkeypatch.setattr("gymhub.board.auth.mode", lambda: "iap")
    assert teams.agent_board_url() == "https://board-workers.example"
