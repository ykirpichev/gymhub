"""#288: Coach, Pair programmer, Autonomous and Team lead, enforced on the board for every agent path."""

import sys

import pytest

from gymhub.envtasks import mcp, practice_modes, teamwork
from tests.test_board_auth import H, board  # noqa: F401  (fixture)
from tests.test_envtasks_teamboard import Team
from tests.test_envtasks_teamwork import _check, _env_tasks_on  # noqa: F401  (fixture)

pytestmark = [pytest.mark.workers_only, pytest.mark.skipif(sys.version_info < (3, 11), reason="tomllib is Python 3.11+")]

WRITES = {"claim", "run", "write", "merge", "sync"}


def test_capability_matrix():
    m = practice_modes.matrix()
    assert list(m) == ["coach", "pair", "autonomous", "team_lead"]
    for mode, row in m.items():
        agents = row["agents"]
        assert agents["read"] and agents["message"] and agents["ask"] and not agents["submit"], mode
        assert row["summary"] and row["cost"] and row["review"]
    assert not any(m["coach"]["agents"][a] for a in WRITES | {"review"})  # a coach never changes the repository
    assert all(m["pair"]["agents"][a] for a in WRITES) and not m["pair"]["agents"]["review"]
    assert all(m["autonomous"]["agents"][a] for a in WRITES | {"review"})
    assert m["team_lead"]["agents"] == m["autonomous"]["agents"]


def test_valid_denied_and_expired_actions_in_every_mode():
    agent = {"kind": "agent", "id": "bot"}
    one = {"entrant": {"members": [{"kind": "human", "id": "ann"}, agent]}, "team": {}}
    two = {"entrant": {"members": [{"kind": "human", "id": "ann"}, agent, {"kind": "agent", "id": "bot2"}]}, "team": {}}
    nobody = {"entrant": {"members": [{"kind": "human", "id": "ann"}]}, "team": {}}
    assert practice_modes.unsupported(one, "team_lead") and not practice_modes.unsupported(two, "team_lead")
    assert all(practice_modes.unsupported(nobody, mode) for mode in practice_modes.MODES)
    # no mode: the attempt behaves as before
    assert all(practice_modes.allowed(one, "bot", a) for a in practice_modes.ACTIONS)
    for mode in practice_modes.MODES:
        session = {**two, "team": {"practice_mode": mode}}
        for action in practice_modes.ACTIONS:
            assert practice_modes.allowed(session, "bot", action) == practice_modes.matrix()[mode]["agents"][action], (mode, action)
            assert practice_modes.allowed(session, "ann", action), "people are never narrowed"
            if not practice_modes.allowed(session, "bot", action):
                with pytest.raises(teamwork.TeamError) as exc:
                    practice_modes.require(session, "bot", action)
                assert exc.value.status == 403 and practice_modes.LABELS[mode] in str(exc.value)
    # an unknown stored mode counts as none
    assert practice_modes.current({"team": {"practice_mode": "root"}}) is None


def test_the_lead_chooses_escalation_needs_confirming_and_reloads_keep_it(board, tmp_path):
    t = Team(board, tmp_path)
    url = f"{t.url}/mode"
    shown = t.ann.get(url, headers=H).json()
    assert shown["mode"] is None and [m["id"] for m in shown["modes"]] == list(practice_modes.MODES)
    assert all(m["unsupported"] is None for m in shown["modes"])  # three agents on this roster
    assert t.claude.post(url, json={"mode": "autonomous"}).status_code == 403  # agents never choose
    assert t.eve.post(url, json={"mode": "coach"}, headers=H).status_code == 403  # only the lead
    assert t.ann.post(url, json={"mode": "root"}, headers=H).status_code == 400
    assert t.ann.post(url, json={"mode": "coach"}, headers=H).json()["mode"] == "coach"
    refused = t.ann.post(url, json={"mode": "pair"}, headers=H)
    assert refused.status_code == 409 and "Confirm" in refused.json()["detail"]
    assert t.ann.get(url, headers=H).json()["mode"] == "coach"
    assert t.ann.post(url, json={"mode": "pair", "confirm": True}, headers=H).json()["mode"] == "pair"
    assert t.ann.post(url, json={"mode": "coach"}, headers=H).json()["mode"] == "coach"  # narrowing needs no confirm
    assert t.ann.get(t.url, headers=H).json()["team"]["practice_mode"] == "coach"  # the team view carries it
    # choosing a mode starts nothing: no workspace, no queued job
    assert not (board.store.get("sessions", t.sid)["team"].get("workspaces") or {})


def test_coach_agents_read_but_never_change_the_repository(board, tmp_path):
    t = Team(board, tmp_path)
    assert t.ann.post(f"{t.url}/mode", json={"mode": "coach"}, headers=H).status_code == 200
    claim = t.claude.post(f"{t.url}/cards/limiter/claim")
    assert claim.status_code == 403 and "Coach" in claim.json()["detail"]
    headers = {**H, "Idempotency-Key": "c1", "X-Part": "limiter", "X-From-Rev": "0", "Content-Type": "application/x-tar"}
    from tests.test_envtasks_teamwork import _tar

    assert t.claude.post(f"{t.url}/merges", content=_tar({**t.base, "ratelimit/limiter.py": b"# coach\n"}), headers=headers).status_code == 403
    session = board.store.get("sessions", t.sid)
    for tool in ("run", "write_file", "request_merge", "sync_main", "take_card"):
        with pytest.raises((teamwork.TeamError, Exception)) as exc:
            mcp.call(board.store, session, "claude", None, tool, {"card": "limiter", "command": "rm -rf /", "path": "x", "content": "y"})
        assert getattr(exc.value, "status", None) in (403, 409), (tool, exc.value)
    # asking, noting and messaging still work
    assert t.claude.post(f"{t.url}/messages", json={"to": "team", "text": "try a token bucket"}).status_code == 200
    # people keep full control
    assert t.eve.post(f"{t.url}/cards/limiter/claim", headers=H).status_code == 200


def test_pair_agent_changes_need_a_persons_approval(board, tmp_path):
    t = Team(board, tmp_path)
    assert t.ann.post(f"{t.url}/mode", json={"mode": "pair"}, headers=H).status_code == 200
    merge_id = t.merge(t.claude, {"ratelimit/limiter.py": b"# claude\n"}, "p1", "limiter")
    _check(t.host, {"part_limiter": 1, "part_smoke": 0, "system": 0})
    merge = board.store.get("merges", merge_id)
    assert merge["state"] == "awaiting_review"
    review = f"{t.url}/merges/{merge_id}/review"
    # codex has the reviewer role, but agents do not review in Pair
    assert t.codex.post(review, json={"approve": True}).status_code == 403
    assert t.ann.post(review, json={"approve": True, "comment": "ok"}, headers=H).json()["merge"]["state"] == "merged"


def test_pair_requires_review_even_without_a_reviewer_role(board, tmp_path):
    t = Team(board, tmp_path)
    roles = {t.ann_id: ["lead"], t.eve_id: ["worker"], "claude": ["worker"], "codex": ["worker"], "eve-bot": ["worker"]}
    session = board.store.get("sessions", t.sid)
    if session["team"].get("checks"):
        pytest.skip("roles are fixed after the first merge")
    assert t.ann.post(f"{t.url}/roles", json={"roles": roles}, headers=H).status_code == 200
    assert t.ann.post(f"{t.url}/mode", json={"mode": "pair"}, headers=H).status_code == 200
    merge_id = t.merge(t.claude, {"ratelimit/limiter.py": b"# claude\n"}, "p1", "limiter")
    _check(t.host, {"part_limiter": 1, "part_smoke": 0, "system": 0})
    assert board.store.get("merges", merge_id)["state"] == "awaiting_review"
    # in Autonomous, the same roster lets an agent's change land after its check
    assert t.ann.post(f"{t.url}/mode", json={"mode": "autonomous", "confirm": True}, headers=H).status_code == 200
    other = t.merge(t.codex, {"test_smoke.py": b"# codex\n"}, "p2", "smoke")
    _check(t.host, {"part_limiter": 0, "part_smoke": 1, "system": 0})
    assert board.store.get("merges", other)["state"] in ("merged", "queued")
