"""Human + agent teams on a team task, end to end: a person leads and reviews, agents (on their own
agent tokens) take parts and ask for merges, the lead submits, and the weekly leaderboard shows the
team under the hybrid view, who did the work, and how together compares with humans and agents alone."""

import sys

import pytest

from gymhub.envtasks import competitions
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
    competitions.clear_cache()
    yield
    competitions.clear_cache()


def _publish(board, tmp_path):
    from gymhub.blobs import open_blobs

    package = packages.load(_gym(tmp_path / "team"))
    assert catalog.publish(board.store, package)
    assert teamwork.publish_bases(open_blobs(), package)


def _week(owner):
    cid = owner.get("/api/env/competitions/current", headers=H).json()["competition"]["competition_id"]
    reply = owner.put(f"/api/env/competitions/{cid}", json={"tasks": [{"gym": "systems", "slug": "pair"}]}, headers=H)
    assert reply.status_code == 200, reply.text
    competitions.clear_cache()
    return cid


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


def _attempt(lead, reviewer, host, cid, entrant_id, reward):
    """A two-member attempt at the team task: `lead` merges a change, `reviewer` approves it, the lead submits."""
    started = lead.post(f"/api/env/competitions/{cid}/sessions", json={"gym": "systems", "slug": "pair", "entrant_id": entrant_id},
                        headers=H)
    assert started.status_code == 200, started.text
    sid = started.json()["session"]["session_id"]
    view = reviewer.get(f"/api/env/sessions/{sid}/team", headers=H).json()
    lead_id = next(m for m, r in view["team"]["roles"].items() if "lead" in r)
    roles = {lead_id: ["lead"], view["me"]["member"]: ["reviewer"]}
    assert lead.post(f"/api/env/sessions/{sid}/team/roles", json={"roles": roles}, headers=H).status_code == 200
    base = _files(lead.get(f"/api/env/sessions/{sid}/team/base", headers=H).content)
    merge = _agent_merge(lead, sid, {**base, "test_smoke.py": b"# change\n"}, "m1", "smoke").json()["merge"]
    _check(host, {"part_limiter": 0, "part_smoke": 1, "system": 0})
    reply = reviewer.post(f"/api/env/sessions/{sid}/team/merges/{merge['merge_id']}/review", json={"approve": True}, headers=H)
    assert reply.json()["merge"]["state"] == "merged", reply.text
    submitted = lead.post(f"/api/env/sessions/{sid}/team/submit", headers={**H, "Idempotency-Key": "s"})
    assert submitted.status_code == 200, submitted.text
    job = host.post("/v1/worker/lease", json={"gyms": []}).json()["job"]
    final = {"status": "done", "ok": reward == 1, "output": "",
             "result": {"status": "passed" if reward == 1 else "failed", "reward": reward, "components": {"reward": reward}}}
    assert host.post(f"/v1/worker/jobs/{job['id']}/complete", json={"final": final, "lease_id": job["lease_id"]}).status_code == 200


def test_a_person_leads_and_reviews_two_agents_and_the_team_ranks_as_hybrid(board, tmp_path):
    _publish(board, tmp_path)
    owner, ann, bob = _people(board)
    cid = _week(owner)
    host = _host(board, owner)

    # Alone, a person can't play a team task in the challenge: nobody reviews their own merge.
    alone = ann.post(f"/api/env/competitions/{cid}/sessions", json={"gym": "systems", "slug": "pair"}, headers=H)
    assert alone.status_code == 409 and "team of two" in alone.json()["detail"]

    team = _team(ann, "Ann + bots", agents=["claude", "codex"])
    ids = {m["name"]: m["id"] for m in team["members"]}
    claude = _agent_client(board, _token(ann, team["entrant_id"], ids["claude"])["token"])
    codex = _agent_client(board, _token(ann, team["entrant_id"], ids["codex"])["token"])

    started = ann.post(f"/api/env/competitions/{cid}/sessions", json={"gym": "systems", "slug": "pair",
                                                                        "entrant_id": team["entrant_id"]}, headers=H)
    assert started.status_code == 200, started.text
    sid = started.json()["session"]["session_id"]
    view = claude.get(f"/api/env/sessions/{sid}/team").json()
    assert view["me"]["member"] == ids["claude"] and view["team"]["requires_reviewer"]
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

    # A team of two people, and a team of two agents, play the same task for comparison.
    humans = _team(bob, "Two people")
    _join(bob, owner, humans["entrant_id"])
    _attempt(bob, owner, host, cid, humans["entrant_id"], 0.4)
    bots = _team(bob, "Two bots", include_me=False, agents=["one", "two"])
    one, two = (_agent_client(board, _token(bob, bots["entrant_id"], m["id"])["token"]) for m in bots["members"])
    _attempt(one, two, host, cid, bots["entrant_id"], 0.6)

    competitions.clear_cache()
    page = ann.get(f"/api/env/competitions/{cid}/standings?view=hybrid", headers=H).json()
    [row] = page["rows"]
    assert (row["name"], row["view"], row["humans"], row["agents"], row["mine"]) == ("Ann + bots", "hybrid-team", 1, 2, True)
    assert [a["name"] for a in row["agents_detail"]] == ["claude", "codex"]
    # Who did the work: both landed merges came from the agents; the person led and reviewed.
    # Both requests stayed in their cards' files with no open default: the fast lane (RFC 003), no asks.
    assert row["work"] == {"merged_by_humans": 0, "merged_by_agents": 2, "reviews_by_humans": 2, "reviews_by_agents": 0,
                           "asks_to_people": 0, "fast_lane": 2, "lane_reviewed": 2}
    # How together compares with humans alone and agents alone on the same task.
    [task] = page["brackets"]["tasks"]
    assert (task["human"]["reward"], task["agent"]["reward"], task["hybrid"]["reward"]) == (0.4, 0.6, 1.0)
    assert task["uplift"] == {"over_humans": 0.6, "over_agents": 0.4}
    assert page["brackets"]["entrants"] == {"human": 1, "agent": 1, "hybrid": 1}


def test_each_week_has_a_team_task_next_to_the_solo_ones(board, tmp_path, monkeypatch):
    from tests.test_envtasks_sessions import _setup

    _setup(board, tmp_path)  # publishes the solo task systems/fix_rate_limiter
    _publish(board, tmp_path)  # and the team task systems/pair
    at = competitions.now()
    picked = competitions.pick_tasks(board.store, at, 2)
    assert [(t["slug"], "team" in t) for t in picked] == [("fix_rate_limiter", False), ("pair", True)]
    assert picked[1]["team"]["parts"] == 2
    monkeypatch.setenv("GYMHUB_WEEKLY_TEAM_TASKS", "0")
    assert [t["slug"] for t in competitions.pick_tasks(board.store, at, 2)] == ["fix_rate_limiter"]


def test_play_with_my_agents_is_one_click_from_the_challenge_to_a_ranked_hybrid_result(board, tmp_path):
    """The board's "Play with your agents" (rosters.quick): pick agent programs, get the team (made once,
    reused), start this week's team task, and the person already reviews, so agents' merges and the submit
    need no setup step. The task page says the task counts this week; the challenge page says if browser
    workspaces are on."""
    _publish(board, tmp_path)
    owner, ann, _bob = _people(board)
    cid = _week(owner)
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

    page = ann.get(f"/api/env/tasks/systems/pair", headers=H).json()
    assert page["week"] == {"competition_id": cid, "title": page["week"]["title"]}
    assert ann.get("/api/env/competitions/current", headers=H).json()["remote"] == {"available": False}

    started = ann.post(f"/api/env/competitions/{cid}/sessions", json={"gym": "systems", "slug": "pair", "entrant_id": team["entrant_id"]}, headers=H)
    assert started.status_code == 200, started.text
    sid = started.json()["session"]["session_id"]
    ids = {m["harness"]: m["id"] for m in team["members"] if m["kind"] == "agent"}
    view = ann.get(f"/api/env/sessions/{sid}/team", headers=H).json()
    assert view["team"]["roles"][view["me"]["member"]] == ["lead", "reviewer"]
    claude = _agent_client(board, _token(ann, team["entrant_id"], ids["Claude Code"])["token"])
    base = _files(claude.get(f"/api/env/sessions/{sid}/team/base").content)
    merge = _agent_merge(claude, sid, {**base, "test_smoke.py": b"# claude\n"}, "c1", "smoke").json()["merge"]
    _check(host, {"part_limiter": 0, "part_smoke": 1, "system": 0})
    review = ann.post(f"/api/env/sessions/{sid}/team/merges/{merge['merge_id']}/review", json={"approve": True}, headers=H)
    assert review.json()["merge"]["state"] == "merged", review.text
    assert ann.post(f"/api/env/sessions/{sid}/team/submit", headers={**H, "Idempotency-Key": "s"}).status_code == 200
