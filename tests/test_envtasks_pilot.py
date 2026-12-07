"""Environment tasks in a closed pilot (RFC 001 M3): GYMHUB_ENV_TASKS=pilot opens them only to admins and
members a pilot invite or an admin let in (docs/design/stateful-tasks/pilot.md)."""

import sys

import pytest

from tests.test_board_auth import H, board, client, sign_in  # noqa: F401  (fixture)

pytestmark = [pytest.mark.workers_only, pytest.mark.skipif(sys.version_info < (3, 11), reason="tomllib is Python 3.11+")]


@pytest.fixture(autouse=True)
def _pilot(monkeypatch):
    monkeypatch.setenv("GYMHUB_ENV_TASKS", "pilot")


def _invite(owner, **extra):
    reply = owner.post("/api/admin/invites", json={"uses": 5, **extra}, headers=H)
    assert reply.status_code == 200, reply.text
    return reply.json()["code"]


def _owner(board):
    owner = client(board)
    sign_in(owner, "owner")
    owner.put("/api/admin/settings", json={"allowed_domains": ["example.com"]}, headers=H)
    return owner


def test_pilot_mode_lets_in_only_admins_and_pilot_members(board):
    owner = _owner(board)
    ann = client(board)
    sign_in(ann, "ann")
    assert owner.get("/api/me").json()["env_tasks"] is True
    assert ann.get("/api/me").json()["env_tasks"] is False
    assert owner.get("/api/env/tasks", headers=H).status_code == 200
    denied = ann.get("/api/env/tasks", headers=H)
    assert denied.status_code == 403 and "closed pilot" in denied.json()["detail"]
    assert ann.get("/api/env/entrants", headers=H).status_code == 403
    assert ann.get("/api/env/competitions", headers=H).status_code == 403

    uid = next(u["uid"] for u in owner.get("/api/admin/users").json()["users"] if u["email"] == "ann@example.com")
    assert owner.get("/api/admin/users").json()["env_tasks"] == "pilot"
    assert owner.post(f"/api/admin/users/{uid}", json={"pilot": True}, headers=H).status_code == 200
    assert ann.get("/api/me").json()["env_tasks"] is True
    assert ann.get("/api/env/tasks", headers=H).status_code == 200
    owner.post(f"/api/admin/users/{uid}", json={"pilot": False}, headers=H)
    assert ann.get("/api/env/tasks", headers=H).status_code == 403


def test_a_pilot_invite_admits_new_and_existing_accounts(board):
    owner = _owner(board)
    code = _invite(owner, pilot=True, note="pilot")
    assert board.store.get("invites", code)["pilot"] is True

    # A new account from the invite is in the pilot (bob is not in an allowed domain: the invite admits him).
    bob = client(board)
    assert sign_in(bob, "bob", invite=code).status_code == 200
    assert bob.get("/api/me").json()["env_tasks"] is True

    # An existing member, already signed in, opens the link: the page posts it to /api/me/invite.
    ann = client(board)
    sign_in(ann, "ann")
    assert ann.get("/api/me").json()["env_tasks"] is False
    reply = ann.post("/api/me/invite", json={"invite": code}, headers=H)
    assert reply.status_code == 200 and reply.json()["pilot"] is True
    assert ann.get("/api/me").json()["env_tasks"] is True
    uses = board.store.get("invites", code)["uses_left"]
    assert ann.post("/api/me/invite", json={"invite": code}, headers=H).json()["pilot"] is True
    assert board.store.get("invites", code)["uses_left"] == uses  # already in: no use spent

    # An existing member signing in again with the invite joins too.
    eve = client(board)
    sign_in(eve, "eve")
    eve2 = client(board)
    assert sign_in(eve2, "eve", invite=code).status_code == 200
    assert eve2.get("/api/me").json()["env_tasks"] is True

    # An ordinary invite means nothing to an existing account; a used-up pilot invite is refused.
    plain = _invite(owner)
    co = client(board)
    sign_in(co, "late")
    assert co.post("/api/me/invite", json={"invite": plain}, headers=H).json()["pilot"] is False
    one = _invite(owner, pilot=True, uses=1, email="someone@example.com")
    refused = co.post("/api/me/invite", json={"invite": one}, headers=H)
    assert refused.status_code == 403


def test_a_pilot_invite_lets_a_waiting_account_in(board):
    owner = _owner(board)
    owner.put("/api/admin/settings", json={"allowed_domains": [], "open_signup": True, "approve_signups": True}, headers=H)
    late = client(board)
    assert sign_in(late, "late").status_code == 403  # on the waitlist
    code = _invite(owner, pilot=True)
    assert sign_in(late, "late", invite=code).status_code == 200
    me = late.get("/api/me").json()
    assert me["env_tasks"] is True and me["user"]


def test_agent_tokens_need_a_pilot_owner(board, monkeypatch):
    owner = _owner(board)
    ann = client(board)
    sign_in(ann, "ann")
    uid = next(u["uid"] for u in owner.get("/api/admin/users").json()["users"] if u["email"] == "ann@example.com")
    owner.post(f"/api/admin/users/{uid}", json={"pilot": True}, headers=H)
    team = ann.post("/api/env/entrants", json={"name": "Bots", "include_me": False,
                                               "agents": [{"name": "Claude", "model": "m", "harness": "h"}]}, headers=H)
    assert team.status_code == 200, team.text
    entrant = team.json()["entrant"]
    token = ann.post(f"/api/env/entrants/{entrant['entrant_id']}/agent-tokens",
                     json={"agent_id": entrant["members"][0]["id"]}, headers=H).json()["token"]["token"]
    agent = client(board)
    agent.headers.update({"Authorization": f"Bearer {token}", **H})
    assert agent.get("/api/env/whoami").status_code == 200
    owner.post(f"/api/admin/users/{uid}", json={"pilot": False}, headers=H)
    import gymhub.board.auth as auth_module

    auth_module._user_cache.clear()
    assert agent.get("/api/env/whoami").status_code == 403


def test_off_and_on_modes(monkeypatch):
    from gymhub import envtasks

    monkeypatch.setenv("GYMHUB_ENV_TASKS", "")
    assert envtasks.mode() == "" and not envtasks.enabled()
    monkeypatch.setenv("GYMHUB_ENV_TASKS", "yes")
    assert envtasks.mode() == ""
    monkeypatch.setenv("GYMHUB_ENV_TASKS", "1")
    assert envtasks.allowed(object())
    monkeypatch.setenv("GYMHUB_ENV_TASKS", "Pilot")
    assert envtasks.mode() == "pilot" and envtasks.enabled()
