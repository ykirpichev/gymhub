"""Human + agent teams on a team task, end to end: a person leads and reviews, agents (on their own
agent tokens) take parts and ask for merges, and the lead submits."""

import sys

import pytest

from tests.test_board_auth import H, board, client, sign_in  # noqa: F401  (fixture)
from tests.test_envtasks_rosters import _agent_client, _join, _team, _token
from tests.test_envtasks_teamwork import _check, _files, _gym, _host, _tar
from gymhub import packages
from gymhub.envtasks import catalog, teamwork

pytestmark = [pytest.mark.workers_only, pytest.mark.skipif(sys.version_info < (3, 11), reason="tomllib is Python 3.11+")]


@pytest.fixture(autouse=True)
def _env_tasks_on(monkeypatch, tmp_path):
    monkeypatch.setenv("GYMHUB_ENV_TASKS", "1")
    monkeypatch.setenv("GYMHUB_BLOBS", f"file:{tmp_path / 'blobs'}")


def _publish(board, tmp_path):
    from gymhub.blobs import open_blobs

    package = packages.load(_gym(tmp_path / "team"))
    assert catalog.publish(board.store, package)
    assert teamwork.publish_bases(open_blobs(), package)


def _agent_merge(agent, sid, files, key, part, from_rev=0, cost="0"):
    return agent.post(f"/api/env/sessions/{sid}/team/merges", content=_tar(files),
                      headers={**H, "Idempotency-Key": key, "X-Part": part, "X-From-Rev": str(from_rev),
                               "Content-Type": "application/x-tar", "X-Agent-Cost-Usd": cost})


def _people(board):
    owner, ann, bob = client(board), client(board), client(board)  # "bob" signs in as eve@example.com
    sign_in(owner, "owner")
    owner.put("/api/admin/settings", json={"allowed_domains": ["example.com"], "members_can_run": True}, headers=H)
    sign_in(ann, "ann")
    sign_in(bob, "eve")
    return owner, ann, bob


def test_a_person_leads_and_reviews_two_agents(board, tmp_path):
    _publish(board, tmp_path)
    owner, ann, _bob = _people(board)
    host = _host(board, owner)

    team = _team(ann, "Ann + bots", agents=["claude", "codex"])
    ids = {m["name"]: m["id"] for m in team["members"]}
    claude = _agent_client(board, _token(ann, team["entrant_id"], ids["claude"])["token"])
    codex = _agent_client(board, _token(ann, team["entrant_id"], ids["codex"])["token"])

    started = ann.post("/api/env/sessions", json={"gym": "systems", "slug": "pair", "entrant_id": team["entrant_id"]}, headers=H)
    assert started.status_code == 200, started.text
    sid = started.json()["session"]["session_id"]
    view = claude.get(f"/api/env/sessions/{sid}/team").json()
    assert view["me"]["member"] == ids["claude"]
    ann_id = next(m for m, r in view["team"]["roles"].items() if "lead" in r)
    roles = {ann_id: ["lead", "reviewer"], ids["claude"]: ["worker"], ids["codex"]: ["worker"]}
    assert ann.post(f"/api/env/sessions/{sid}/team/roles", json={"roles": roles}, headers=H).status_code == 200
    for part, agent in (("limiter", "claude"), ("smoke", "codex")):
        reply = ann.post(f"/api/env/sessions/{sid}/team/assign", json={"part": part, "member": ids[agent]}, headers=H)
        assert reply.status_code == 200, reply.text

    # Agents work from the base the API hands them and ask for merges; each check waits for Ann's review.
    base = _files(claude.get(f"/api/env/sessions/{sid}/team/base").content)
    first = _agent_merge(claude, sid, {**base, "ratelimit/limiter.py": b"# claude\n"}, "c1", "limiter", cost="0.40")
    assert first.status_code == 200, first.text
    _check(host, {"part_limiter": 1, "part_smoke": 0, "system": 0})
    second = _agent_merge(codex, sid, {**base, "test_smoke.py": b"# codex\n"}, "x1", "smoke", cost="0.35")
    assert second.status_code == 200, second.text
    _check(host, {"part_limiter": 1, "part_smoke": 1, "system": 1})
    # An agent is never the reviewer here and cannot approve; Ann approves both.
    review = f"/api/env/sessions/{sid}/team/merges/{first.json()['merge']['merge_id']}/review"
    assert codex.post(review, json={"approve": True}).status_code == 403
    assert ann.post(review, json={"approve": True}, headers=H).json()["merge"]["state"] == "merged"
    # Main moved under Codex's request: Ann's approval stands and it is checked again on top of Claude's change.
    review = f"/api/env/sessions/{sid}/team/merges/{second.json()['merge']['merge_id']}/review"
    assert ann.post(review, json={"approve": True}, headers=H).json()["merge"]["state"] == "checking"
    _check(host, {"part_limiter": 1, "part_smoke": 1, "system": 1})
    main = ann.get(f"/api/env/sessions/{sid}/team", headers=H).json()["team"]["main"]
    assert main["rev"] == 2 and main["reward"] == 1
    # Only the lead submits.
    assert claude.post(f"/api/env/sessions/{sid}/team/submit", headers={"Idempotency-Key": "s"}).status_code == 403
    submitted = ann.post(f"/api/env/sessions/{sid}/team/submit", headers={**H, "Idempotency-Key": "s"})
    assert submitted.status_code == 200, submitted.text
    job = host.post("/v1/worker/lease", json={"gyms": []}).json()["job"]
    final = {"status": "done", "ok": True, "output": "", "result": {"status": "passed", "reward": 1.0, "components": {"reward": 1.0}}}
    assert host.post(f"/v1/worker/jobs/{job['id']}/complete", json={"final": final, "lease_id": job["lease_id"]}).status_code == 200

    result = ann.get(f"/api/env/sessions/{sid}", headers=H).json()["session"]["result"]
    assert (result["status"], result["reward"], result["usage"]["usd_declared"]) == ("passed", 1.0, 0.75)
    # Who did the work: both landed merges came from the agents; the person led and reviewed.
    # Both requests stayed in their cards' files with no open default: the fast lane (RFC 003), no asks.
    metrics = board.store.get("results", board.store.get("sessions", sid)["submission_id"])["team_metrics"]
    assert (metrics["asks_to_people"], metrics["fast_lane"], metrics["lane_reviewed"]) == (0, 2, 2)


def test_play_with_my_agents_is_one_click_from_the_task_to_a_submitted_result(board, tmp_path):
    """The board's "Play with your agents" (rosters.quick): pick agent programs, get the team (made once,
    reused) and start the team task with the person as its lead."""
    _publish(board, tmp_path)
    owner, ann, _bob = _people(board)
    host = _host(board, owner)

    picks = {"agents": [{"kind": "claude", "model": "claude-opus-5-5"}, {"kind": "codex"}, {"kind": "codex"}]}
    team = ann.post("/api/env/entrants/quick", json=picks, headers=H).json()["entrant"]
    assert [(m["kind"], m.get("harness", ""), m.get("model", "")) for m in team["members"]] == [
        ("human", "", ""), ("agent", "Claude Code", "claude-opus-5-5"), ("agent", "Codex", "")]
    assert team["view"] == "hybrid-team" and team["name"].endswith("+ Claude Code, Codex")
    # The same picks play as the same team (one entrant per setup); other picks make another.
    again = ann.post("/api/env/entrants/quick", json={"agents": [{"kind": "codex"}, {"kind": "claude", "model": "claude-opus-5-5"}]}, headers=H)
    assert again.json()["entrant"]["entrant_id"] == team["entrant_id"]
    alone = ann.post("/api/env/entrants/quick", json={"agents": [{"kind": "claude"}, {"kind": "sdk"}], "include_me": False}, headers=H).json()["entrant"]
    assert alone["entrant_id"] != team["entrant_id"] and alone["view"] == "agent-team"
    assert ann.post("/api/env/entrants/quick", json={"agents": [{"kind": "gpt-9"}]}, headers=H).status_code == 400
    assert ann.post("/api/env/entrants/quick", json={"agents": []}, headers=H).status_code == 400

    started = ann.post("/api/env/sessions", json={"gym": "systems", "slug": "pair", "entrant_id": team["entrant_id"]}, headers=H)
    assert started.status_code == 200, started.text
    sid = started.json()["session"]["session_id"]
    ids = {m["harness"]: m["id"] for m in team["members"] if m["kind"] == "agent"}
    view = ann.get(f"/api/env/sessions/{sid}/team", headers=H).json()
    assert view["team"]["roles"][view["me"]["member"]] == ["lead"]
    claude = _agent_client(board, _token(ann, team["entrant_id"], ids["Claude Code"])["token"])
    base = _files(claude.get(f"/api/env/sessions/{sid}/team/base").content)
    merge = _agent_merge(claude, sid, {**base, "test_smoke.py": b"# claude\n"}, "c1", "smoke").json()["merge"]
    _check(host, {"part_limiter": 0, "part_smoke": 1, "system": 0})
    # Nobody was named reviewer, so a merge that passes its check lands without a setup step.
    merges = ann.get(f"/api/env/sessions/{sid}/team", headers=H).json()["team"]["merges"]
    assert [(m["merge_id"], m["state"]) for m in merges] == [(merge["merge_id"], "merged")]
    assert ann.post(f"/api/env/sessions/{sid}/team/submit", headers={**H, "Idempotency-Key": "s"}).status_code == 200
