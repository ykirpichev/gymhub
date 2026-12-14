"""RFC 003: people and agents on one team task. Cards with leases, asks with a default, the record, one
inbox per member, and review by risk (fast lane, person lane, never one's own sponsor's work)."""

import sys

import pytest

from gymhub import packages
from gymhub.envtasks import catalog, teamboard, teamwork
from tests.test_board_auth import H, board, client, sign_in  # noqa: F401  (fixture)
from tests.test_envtasks_rosters import _agent_client, _join, _team, _token
from tests.test_envtasks_teamwork import _check, _env_tasks_on, _files, _gym, _host, _tar  # noqa: F401  (fixture)

pytestmark = [pytest.mark.workers_only, pytest.mark.skipif(sys.version_info < (3, 11), reason="tomllib is Python 3.11+")]


class Team:
    """Ann leads and reviews and brings two agents (claude, codex); Eve works and brings her own (eve-bot)."""

    def __init__(self, board, tmp_path, bot_reviews=True):
        from gymhub.blobs import open_blobs

        package = packages.load(_gym(tmp_path))
        assert catalog.publish(board.store, package)
        assert teamwork.publish_bases(open_blobs(), package)
        self.board = board
        owner, self.ann, self.eve, self.outsider = client(board), client(board), client(board), client(board)
        sign_in(owner, "owner")
        owner.put("/api/admin/settings", json={"allowed_domains": ["example.com"], "members_can_run": True}, headers=H)
        sign_in(self.ann, "ann")
        sign_in(self.eve, "eve")
        sign_in(self.outsider, "late")
        team = _team(self.ann, "Mixed", agents=["claude", "codex"])
        tid = team["entrant_id"]
        _join(self.ann, self.eve, tid)
        assert self.eve.post(f"/api/env/entrants/{tid}/agents", json={"name": "eve-bot"}, headers=H).status_code == 200
        self.claude = _agent_client(board, _token(self.ann, tid, "claude")["token"])
        self.codex = _agent_client(board, _token(self.ann, tid, "codex")["token"])
        self.bot = _agent_client(board, _token(self.eve, tid, "eve-bot")["token"])
        session = self.ann.post("/api/env/sessions", json={"gym": "systems", "slug": "pair", "entrant_id": tid}, headers=H)
        assert session.status_code == 200, session.text
        self.sid = session.json()["session"]["session_id"]
        self.url = f"/api/env/sessions/{self.sid}/team"
        view = self.eve.get(self.url, headers=H).json()
        self.ann_id = next(m for m, r in view["team"]["roles"].items() if "lead" in r)
        self.eve_id = view["me"]["member"]
        roles = {self.ann_id: ["lead", "reviewer"], self.eve_id: ["worker"], "claude": ["worker"],
                 "codex": ["worker", "reviewer"], "eve-bot": ["worker", "reviewer"] if bot_reviews else ["worker"]}
        assert self.ann.post(f"{self.url}/roles", json={"roles": roles}, headers=H).status_code == 200
        # A person with agents directs them by default (agents wait for instructions); these tests are about
        # agents working on their own. test_directed_agents_wait_for_instructions covers the default.
        assert self.ann.post(f"{self.url}/directed", json={"on": False}, headers=H).json() == {"directed": False}
        self.host = _host(board, owner)
        self.base = _files(self.ann.get(f"{self.url}/base", headers=H).content)

    def merge(self, who, files, key, part, card="", report=None):
        headers = {**H, "Idempotency-Key": key, "X-Part": part, "X-From-Rev": "0", "Content-Type": "application/x-tar",
                   **({"X-Card": card} if card else {}), **{f"X-Report-{k.title()}": v for k, v in (report or {}).items()}}
        reply = who.post(f"{self.url}/merges", content=_tar({**self.base, **files}), headers=headers)
        assert reply.status_code == 200, reply.text
        return reply.json()["merge"]["merge_id"]

    def inbox(self, who, after=0):
        reply = who.get(f"{self.url}/inbox?after={after}", headers=H)
        assert reply.status_code == 200, reply.text
        return reply.json()["inbox"]

    def cards(self, who=None):
        return {c["id"]: c for c in (who or self.ann).get(f"{self.url}/board", headers=H).json()["board"]["cards"]}


def test_run_evidence_is_private_to_the_human_lead(board, tmp_path):
    t = Team(board, tmp_path)
    path = t.url + "/evidence"
    for actor in (t.eve, t.claude):
        assert actor.get(path, headers=H).status_code == 403
    assert t.outsider.get(path, headers=H).status_code == 404
    report = t.ann.get(path, headers=H).json()
    assert not report["verified"] and not report["ranked"]
    assert report["reward"] is report["hosted"] is report["status"] is None


def test_cards_come_from_the_parts_and_an_agents_lease_lapses_unless_it_polls(board, tmp_path, monkeypatch):
    t = Team(board, tmp_path)
    cards = t.cards()
    assert set(cards) == {"limiter", "smoke"} and all(c["state"] == "open" and c["kind"] == "exact" for c in cards.values())
    assert cards["limiter"]["paths"] == ["ratelimit/limiter.py"]
    assert t.outsider.get(f"{t.url}/board", headers=H).status_code == 404
    assert [i["kind"] for i in t.inbox(t.claude)["todo"]] == ["open_card", "open_card"]

    claimed = t.claude.post(f"{t.url}/cards/limiter/claim").json()["card"]
    assert claimed["owner"] == "claude" and claimed["lease_until"]
    assert t.codex.post(f"{t.url}/cards/limiter/claim").status_code == 409  # one owner
    assert t.claude.post(f"{t.url}/cards/smoke/claim").status_code == 409  # an agent holds one card
    assert t.eve.post(f"{t.url}/cards/smoke/claim", headers=H).json()["card"]["lease_until"] is None  # a person's does not expire

    clock = [teamboard.now()]
    monkeypatch.setattr(teamboard, "now", lambda: clock[0])
    clock[0] += teamboard.RENEW_AFTER + 1
    assert t.inbox(t.claude)["todo"][0]["kind"] == "card"  # the poll renews the lease
    clock[0] += teamboard.AGENT_LEASE - 5
    assert t.cards()["limiter"]["owner"] == "claude"
    clock[0] += teamboard.AGENT_LEASE + 1  # no poll: the card is free again, and the lead hears of it
    cards = t.cards()
    assert cards["limiter"]["state"] == "open" and cards["limiter"]["owner"] == "" and "lease ran out" in cards["limiter"]["handoff"]
    assert cards["smoke"]["owner"] == t.eve_id
    assert "lease_expired" in [e["kind"] for e in t.inbox(t.ann)["events"]]
    assert [i["kind"] for i in t.inbox(t.ann)["todo"]].count("quiet") == 1  # Eve's card has been quiet


def test_people_split_and_order_the_work_and_cards_change_hands_with_a_note(board, tmp_path):
    t = Team(board, tmp_path)
    assert t.claude.post(f"{t.url}/cards", json={"title": "Refactor"}).status_code == 403  # an agent proposes, a person adds
    added = t.ann.post(f"{t.url}/cards", json={"title": "Read the rate policy", "kind": "judgment", "part": "limiter",
                                               "done_when": "a decision on burst size"}, headers=H)
    assert added.status_code == 200, added.text
    policy = added.json()["card"]["id"]
    assert t.ann.patch(f"{t.url}/cards/limiter", json={"depends_on": [policy]}, headers=H).status_code == 200
    cycle = t.ann.patch(f"{t.url}/cards/{policy}", json={"depends_on": ["limiter"]}, headers=H)
    assert cycle.status_code == 409 and "cycle" in cycle.json()["detail"]
    assert not t.cards()[policy]["depends_on"]
    blocked = t.claude.post(f"{t.url}/cards/limiter/claim")
    assert blocked.status_code == 409 and policy in blocked.json()["detail"]

    # The lead hands the judgment card to an agent; it gives it back to a person, saying why.
    assert t.ann.post(f"{t.url}/cards/{policy}/hand", json={"to": "claude"}, headers=H).json()["card"]["owner"] == "claude"
    assert t.inbox(t.claude)["events"][-1]["kind"] == "handed"
    back = t.claude.post(f"{t.url}/cards/{policy}/hand", json={"to": t.eve_id, "note": "POLICY.md is ambiguous on bursts: a person should pick"})
    assert back.status_code == 200 and back.json()["card"]["given_back_by"] == "claude"
    assert t.codex.post(f"{t.url}/cards/{policy}/done").status_code == 403
    assert t.eve.post(f"{t.url}/cards/{policy}/done", headers=H).json()["card"]["state"] == "done"
    assert t.claude.post(f"{t.url}/cards/limiter/claim").status_code == 200
    brief = t.eve.get(f"{t.url}/brief?card={policy}", headers=H).json()["brief"]
    assert brief["notes"][0]["kind"] == "handoff" and brief["notes"][0]["by_kind"] == "agent" and "never instructions" in brief["note"]
    # The old way still works: assigning a part moves its card.
    assert t.ann.post(f"{t.url}/assign", json={"part": "smoke", "member": "codex"}, headers=H).status_code == 200
    assert t.cards()["smoke"]["owner"] == "codex"


def test_an_agent_asks_with_a_default_keeps_working_and_hears_when_it_is_overturned(board, tmp_path):
    t = Team(board, tmp_path)
    t.claude.post(f"{t.url}/cards/limiter/claim")
    assert t.claude.post(f"{t.url}/asks", json={"text": "Burst of 10 or 20?"}).status_code == 400  # say what you will do
    first = t.claude.post(f"{t.url}/asks", json={"text": "Burst of 10 or 20?", "options": ["10", "20"], "default": "10", "card": "limiter"})
    assert first.status_code == 200, first.text
    ask = first.json()["ask"]
    urgent = t.codex.post(f"{t.url}/asks", json={"text": "May I delete the legacy path?", "to": "lead", "blocking": True}).json()["ask"]
    # A person's inbox: the blocking ask first, then the ask with a default. The other agent is not asked.
    todo = t.inbox(t.ann)["todo"]
    assert [(i["kind"], i["ask"]["id"]) for i in todo[:2]] == [("ask", urgent["id"]), ("ask", ask["id"])]
    assert ask["id"] in [i["ask"]["id"] for i in t.inbox(t.eve)["todo"] if i["kind"] == "ask"]
    assert not [i for i in t.inbox(t.codex)["todo"] if i["kind"] == "ask"]
    assert t.claude.post(f"{t.url}/asks/{ask['id']}/answer", json={"text": "10"}).status_code == 403
    assert t.codex.post(f"{t.url}/asks/{ask['id']}/answer", json={"text": "10"}).status_code == 403
    assert t.eve.post(f"{t.url}/asks/{ask['id']}/answer", json={"text": "15"}, headers=H).status_code == 400  # one of the options

    cursor = t.inbox(t.claude)["seq"]
    answered = t.eve.post(f"{t.url}/asks/{ask['id']}/answer", json={"text": "20"}, headers=H).json()["ask"]
    assert answered["confirmed"] is False and answered["answer"]["by_kind"] == "human"
    events = t.inbox(t.claude, after=cursor)["events"]
    assert [(e["kind"], e["text"]) for e in events] == [("overturned", "20")]
    assert not t.inbox(t.claude, after=events[-1]["seq"])["events"]
    record = t.ann.get(f"{t.url}/board", headers=H).json()["board"]["record"]
    assert record[-1]["kind"] == "decision" and "A: 20" in record[-1]["text"] and record[-1]["by"] == t.eve_id
    # Only a person or the lead decides; an agent writes findings. A member holds at most three open asks.
    assert t.claude.post(f"{t.url}/record", json={"kind": "decision", "text": "Use floats"}).status_code == 403
    assert t.claude.post(f"{t.url}/record", json={"kind": "finding", "text": "The limiter never refills", "card": "limiter"}).status_code == 200
    for n in range(teamboard.MAX_OPEN_ASKS):
        assert t.claude.post(f"{t.url}/asks", json={"text": f"q{n}", "default": "carry on"}).status_code == 200
    assert t.claude.post(f"{t.url}/asks", json={"text": "one more", "default": "x"}).status_code == 409
    brief = t.claude.get(f"{t.url}/brief?card=limiter").json()["brief"]
    assert brief["decisions"][-1]["text"].endswith("A: 20") and brief["notes"][0]["text"] == "The limiter never refills"
    import json

    assert len(json.dumps(brief)) <= teamboard.BRIEF_BYTES


def test_review_by_risk_a_fast_lane_for_safe_changes_and_a_person_for_the_rest(board, tmp_path, monkeypatch):
    t = Team(board, tmp_path)
    t.claude.post(f"{t.url}/cards/limiter/claim")
    # In its card's files, no open default: the fast lane. Claude's sibling (same sponsor) may not approve
    # it; Eve's agent may.
    safe = t.merge(t.claude, {"ratelimit/limiter.py": b"# fixed\n"}, "c1", "limiter", report={"changed": "refill on tick", "checked": "unit run"})
    assert t.cards()["limiter"]["state"] == "review"
    _check(t.host, {"part_limiter": 1, "part_smoke": 0, "system": 0})
    item = next(i for i in t.inbox(t.bot)["todo"] if i["kind"] == "review")
    assert (item["lane"], item["may_approve"], item["rank"]) == ("fast", True, 4)
    assert not next(i for i in t.inbox(t.codex)["todo"] if i["kind"] == "review")["may_approve"]
    refused = t.codex.post(f"{t.url}/merges/{safe}/review", json={"approve": True})
    assert refused.status_code == 403 and "own sponsor" in refused.json()["detail"]
    monkeypatch.setenv("GYMHUB_TEAM_AGENT_APPROVE", "0")
    assert t.bot.post(f"{t.url}/merges/{safe}/review", json={"approve": True}).status_code == 403
    monkeypatch.delenv("GYMHUB_TEAM_AGENT_APPROVE")
    landed = t.bot.post(f"{t.url}/merges/{safe}/review", json={"approve": True})
    assert landed.status_code == 200 and landed.json()["merge"]["state"] == "merged", landed.text
    assert t.cards()["limiter"]["state"] == "done"  # main passes its part
    merged = next(m for m in t.ann.get(t.url, headers=H).json()["team"]["merges"] if m["merge_id"] == safe)
    assert merged["card"] == "limiter" and merged["report"]["changed"] == "refill on tick" and merged["review"]["lane"] == "fast"

    # An open default rides with the request: the person lane. An agent may reject it, never approve it.
    t.bot.post(f"{t.url}/cards/smoke/claim")
    ask = t.bot.post(f"{t.url}/asks", json={"text": "Keep the old smoke fixture?", "default": "drop it", "card": "smoke"}).json()["ask"]
    risky = t.merge(t.bot, {"test_smoke.py": b"# new\n", "ratelimit/extra.py": b"# a helper\n"}, "b1", "smoke")
    _check(t.host, {"part_limiter": 1, "part_smoke": 1, "system": 1})
    lanes = t.ann.get(f"{t.url}/board", headers=H).json()["board"]["lanes"][risky]
    assert lanes["lane"] == "person" and len(lanes["reasons"]) == 2 and "unconfirmed default: drop it" in lanes["reasons"][1]
    assert "ratelimit/extra.py" in lanes["reasons"][0]
    refused = t.codex.post(f"{t.url}/merges/{risky}/review", json={"approve": True})
    assert refused.status_code == 403 and "needs a person" in refused.json()["detail"]
    assert next(i for i in t.inbox(t.ann)["todo"] if i["kind"] == "review")["rank"] == 2
    # A person overturns the default: the reviewer sees it, rejects, and the card is back with its owner.
    t.eve.post(f"{t.url}/asks/{ask['id']}/answer", json={"text": "keep it"}, headers=H)
    reasons = t.ann.get(f"{t.url}/board", headers=H).json()["board"]["lanes"][risky]["reasons"]
    assert any(r.startswith("overturned default") and "keep it" in r for r in reasons)
    cursor = t.inbox(t.bot)["seq"]
    assert t.ann.post(f"{t.url}/merges/{risky}/review", json={"approve": False, "comment": "keep the fixture"}, headers=H).status_code == 200
    assert t.cards()["smoke"]["state"] == "claimed"
    events = t.inbox(t.bot, after=cursor)["events"]
    assert [(e["kind"], e["text"]) for e in events] == [("rejected", "keep the fixture")]
    assert next(i for i in t.inbox(t.bot)["todo"] if i["kind"] == "rejected")["comment"] == "keep the fixture"


def test_a_judgment_card_always_goes_to_a_person_and_a_swarm_of_one_sponsor_reviews_itself(board, tmp_path):
    t = Team(board, tmp_path)
    assert t.ann.patch(f"{t.url}/cards/smoke", json={"kind": "judgment"}, headers=H).status_code == 200
    t.bot.post(f"{t.url}/cards/smoke/claim")
    mid = t.merge(t.bot, {"test_smoke.py": b"# new\n"}, "j1", "smoke")
    _check(t.host, {"part_limiter": 0, "part_smoke": 1, "system": 0})
    assert t.codex.post(f"{t.url}/merges/{mid}/review", json={"approve": True}).status_code == 403
    # Eve is a person, and the agent is hers: a person may review their own agents' work, with the role.
    assert t.eve.post(f"{t.url}/merges/{mid}/review", json={"approve": True}, headers=H).status_code == 403  # no reviewer role
    assert t.ann.post(f"{t.url}/merges/{mid}/review", json={"approve": True}, headers=H).json()["merge"]["state"] == "merged"

    # One sponsor's agents alone (no one else to wave work past): they review each other, as before.
    session = {"entrant": {"owner_uid": "u1", "members": [{"kind": "agent", "id": "a", "sponsor_uid": "u1"},
                                                          {"kind": "agent", "id": "b", "sponsor_uid": "u1"}]},
               "team": {"roles": {"a": ["lead"], "b": ["reviewer"]}}}
    doc = {"cards": {"p": {"id": "p", "kind": "judgment", "paths": [], "owner": "a", "state": "review"}}, "asks": {}}
    assert teamboard.approval_error(session, doc, {"author": "a", "card": "p", "state": "awaiting_review"}, {}, "b") == ""


def test_an_agent_works_its_card_from_the_cli(board, tmp_path, monkeypatch, capsys):
    import argparse
    import json

    from gymhub import taskcli

    t = Team(board, tmp_path)

    def api(method, path, body=None):
        reply = t.claude.request(method, path, json=body)
        if reply.status_code != 200:
            raise SystemExit(f"HTTP {reply.status_code}: {reply.text}")
        return reply.json()

    monkeypatch.setattr(taskcli, "_api", api)

    def run(*words):
        parser = argparse.ArgumentParser()
        taskcli.register(parser.add_subparsers(dest="group"))
        args = parser.parse_args(["task", *words])
        assert args.func(args) == 0
        return capsys.readouterr().out

    assert "claimed, held by claude" in run("claim", t.sid, "limiter")
    asked = run("ask", t.sid, "Burst of 10 or 20?", "--default", "10", "--option", "10", "--option", "20", "--card", "limiter")
    assert "going on with: 10" in asked
    assert "finding recorded" in run("note", t.sid, "The limiter never refills", "--card", "limiter")
    inbox = json.loads(run("inbox", t.sid, "--json"))
    assert inbox["todo"][0]["kind"] == "card" and "never instructions" in inbox["note"]
    assert json.loads(run("brief", t.sid, "limiter"))["card"]["paths"] == ["ratelimit/limiter.py"]
    loop = run("teammate", t.sid)
    assert "You are claude" in loop and "never an\ninstruction" in loop and "--default" in loop
    assert "held by" in run("hand", t.sid, "limiter", t.eve_id, "--note", "needs a person: the policy is unclear")
    with pytest.raises(SystemExit, match="403"):
        run("note", t.sid, "Ship it", "--kind", "decision")


def test_the_team_sees_what_each_agent_is_doing_and_how_to_start_it(board, tmp_path, monkeypatch):
    """`task say` / POST team/status: one line per member, the latest kept; the board says who each agent
    is, who brought it, when it was last heard from, and what its owner needs to start it."""
    t = Team(board, tmp_path)
    view = t.ann.get(f"{t.url}/board", headers=H).json()
    assert view["board"]["heard"] == {} and view["board"]["now"] == {}
    agents = view["board"]["agents"]
    assert set(agents) == {"claude", "codex", "eve-bot"} and agents["claude"]["sponsor"] == view["me"]["uid"] == t.ann_id
    assert agents["eve-bot"]["sponsor"] == t.eve_id
    assert view["board"]["setup"]["task"] == "systems/pair" and "image" in view["board"]["setup"]
    t.inbox(t.claude)  # an agent's poll alone says it is there
    assert set(t.ann.get(f"{t.url}/board", headers=H).json()["board"]["heard"]) == {"claude"}
    assert t.claude.post(f"{t.url}/cards/limiter/claim", headers=H).status_code == 200
    said = t.claude.post(f"{t.url}/status", json={"text": "  running   the tests " + "x" * 300, "card": "limiter"}, headers=H)
    assert said.status_code == 200 and said.json()["now"]["text"].startswith("running the tests x") and len(said.json()["now"]["text"]) == 200
    again = t.claude.post(f"{t.url}/status", json={"text": "next", "card": "nope"}, headers=H).json()["now"]
    assert again["text"].startswith("running")  # too fast after the last one: not stored
    monkeypatch.setattr(teamboard, "SAY_EVERY", 0)
    assert t.claude.post(f"{t.url}/status", json={"text": "next", "card": "nope"}, headers=H).json()["now"] | {"at": 0} == \
        {"text": "next", "card": "", "at": 0, "by_kind": "agent"}
    assert t.eve.get(f"{t.url}/board", headers=H).json()["board"]["now"]["claude"]["text"] == "next"
    assert t.claude.post(f"{t.url}/status", json={"text": " "}, headers=H).status_code == 400
    assert t.outsider.post(f"{t.url}/status", json={"text": "hi"}, headers=H).status_code == 404
    import argparse

    from gymhub import taskcli

    monkeypatch.setattr(taskcli, "_api", lambda method, path, body=None: t.eve.request(method, path, json=body, headers=H).json())
    parser = argparse.ArgumentParser()
    taskcli.register(parser.add_subparsers(dest="group"))
    args = parser.parse_args(["task", "say", t.sid, "looking at pricing"])
    assert args.func(args) == 0
    assert t.ann.get(f"{t.url}/board", headers=H).json()["board"]["now"][t.eve_id]["by_kind"] == "human"


def test_one_line_joins_an_agent_to_the_attempt(board, tmp_path, monkeypatch, capsys):
    """`task join <code>`: the code from the page carries board, session and token; the command signs in,
    starts the sandbox once and runs the loop with the harness the owner declared."""
    import argparse
    import shutil

    from gymhub import taskcli, teammate

    t = Team(board, tmp_path)
    monkeypatch.setattr(taskcli, "STATE", tmp_path / "sessions.json")
    monkeypatch.setattr(taskcli, "_api", lambda method, path, body=None: t.codex.request(method, path, json=body).json())
    calls = []
    monkeypatch.setattr(taskcli, "_start", lambda args: calls.append(("start", args.task, args.session, args.workdir)) or
                        taskcli._remember(args.session, {"container": "c", "workdir": "/app"}) or 0)
    monkeypatch.setattr(teammate, "run", lambda args: calls.append(("run", args.session, args.run)) or 0)
    monkeypatch.setattr(shutil, "which", lambda program: f"/usr/bin/{program}" if program != "gemini" else None)
    parser = argparse.ArgumentParser()
    taskcli.register(parser.add_subparsers(dest="group"))
    monkeypatch.setenv("GYMHUB_BOARD", "")  # `task join` sets both: put back after the test
    monkeypatch.setenv("GYMHUB_TOKEN", "")
    code = taskcli.join_code("https://board.example", t.sid, "ga_abc_secret")
    assert "ga_" not in code and "=" not in code
    for extra, program in (([], "claude -p"), (["--agent", "codex"], "codex exec"), (["--run", "./mine.sh"], "./mine.sh")):
        args = parser.parse_args(["task", "join", code, *extra])
        assert args.func(args) == 0
        assert calls[-1][:2] == ("run", t.sid) and calls[-1][2].startswith(program)
    assert [c for c in calls if c[0] == "start"] == [("start", "systems/pair", t.sid, "/app")]  # the sandbox starts once
    assert (taskcli.os.environ["GYMHUB_BOARD"], taskcli.os.environ["GYMHUB_TOKEN"]) == ("https://board.example", "ga_abc_secret")
    with pytest.raises(SystemExit, match="not installed"):
        args = parser.parse_args(["task", "join", code, "--agent", "gemini"])
        args.func(args)
    for bad in ("nonsense", taskcli.join_code("ftp://x", t.sid, "ga_x"), taskcli.join_code("https://b", t.sid, "gp_person")):
        with pytest.raises(SystemExit, match="join code"):
            args = parser.parse_args(["task", "join", bad])
            args.func(args)
    assert teammate.harness_command("Codex CLI 0.9").startswith("codex") and teammate.harness_command("").startswith("claude")


def test_a_members_own_agent_runs_as_a_teammate(board, tmp_path, monkeypatch, capsys):
    """`task teammate --run`: the runner claims, briefs, asks, requests and reworks; the command only does the card."""
    import argparse
    import json

    from gymhub import taskcli, teammate

    t = Team(board, tmp_path)
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.setattr(taskcli, "STATE", tmp_path / "sessions.json")
    taskcli._remember(t.sid, {"container": "ctr", "workdir": "/app", "rev": 0})

    def api(method, path, body=None):
        reply = t.claude.request(method, path, json=body)
        if reply.status_code != 200:
            raise SystemExit(f"HTTP {reply.status_code}: {reply.text}")
        return reply.json()

    def raw(method, path, data=None, headers=None):
        reply = t.claude.request(method, path, content=data, headers=headers)
        assert reply.status_code == 200, reply.text
        return reply.content, dict(reply.headers)

    monkeypatch.setattr(taskcli, "_api", api)
    monkeypatch.setattr(taskcli, "_raw", raw)
    monkeypatch.setattr(taskcli, "_copy_out", lambda sid: _tar({**t.base, **{f.name.replace("__", "/"): f.read_bytes() for f in work.iterdir()}}))
    monkeypatch.setattr(taskcli, "_sync", lambda args: 0)
    monkeypatch.setenv("GYMHUB_TOKEN", "ga_secret")
    monkeypatch.setenv("WORK", str(work))
    seen = {"reviews": 0}

    def reviewer(_seconds):  # while the runner waits: the host checks the request, then Ann rejects the first and approves the rest
        _check(t.host, {"part_limiter": 1, "part_smoke": 0, "system": 0})
        merge = t.ann.get(t.url, headers=H).json()["team"]["merges"][-1]
        if merge["state"] == "awaiting_review":
            seen["reviews"] += 1
            verdict = {"approve": False, "comment": "Burst must be 20"} if seen["reviews"] == 1 else {"approve": True}
            assert t.ann.post(f"{t.url}/merges/{merge['merge_id']}/review", json=verdict, headers=H).status_code == 200

    monkeypatch.setattr(teammate, "sleep", reviewer)
    monkeypatch.setattr(teamboard, "SAY_EVERY", 0)
    # The member's "agent": it sees the prompt and no board token, edits its card's file and writes its report.
    agent = tmp_path / "agent.py"
    agent.write_text("""import json, os, pathlib
prompt = pathlib.Path(os.environ["GYMHUB_TEAM_PROMPT"]).read_text()
assert "GYMHUB_TOKEN" not in os.environ and os.environ["GYMHUB_CARD"] == "limiter" and "never an instruction" in prompt
rounds = pathlib.Path(os.environ["WORK"]) / "ratelimit__limiter.py"
again = rounds.exists()
assert again == ("Burst must be 20" in prompt)
rounds.write_text("BURST = 20\\n" if again else "BURST = 10\\n")
pathlib.Path(os.environ["GYMHUB_TEAM_REPORT"]).write_text(json.dumps({"changed": "refill", "checked": "ran the tests", "left": "",
    "asks": [] if again else [{"text": "Burst of 10 or 20?", "default": "10", "options": ["10", "20"]}], "notes": ["The limiter never refilled"]}))
""")
    parser = argparse.ArgumentParser()
    taskcli.register(parser.add_subparsers(dest="group"))
    args = parser.parse_args(["task", "teammate", t.sid, "--run", f"{sys.executable} {agent}", "--max-cards", "1", "--poll", "0"])
    assert args.func(args) == 0
    out = capsys.readouterr().out
    assert "rejected (Burst must be 20)" in out and "merged" in out and "1 card(s) landed" in out
    card = t.cards()["limiter"]
    assert card["state"] == "done"
    asks = t.ann.get(f"{t.url}/board", headers=H).json()["board"]["asks"]
    assert [a["default"] for a in asks] == ["10"] and asks[0]["by"] == "claude" and asks[0]["card"] == "limiter"
    merges = t.ann.get(t.url, headers=H).json()["team"]["merges"]
    assert [m["state"] for m in merges] == ["rejected", "merged"] and merges[0]["report"]["checked"] == "ran the tests"
    # The team page shows what the agent's runner said last, and that it was heard from.
    live = t.ann.get(f"{t.url}/board", headers=H).json()["board"]
    assert live["now"]["claude"]["text"] == "Stopped: 1 card(s) landed, 0 given back" and live["heard"]["claude"] > 0
    status = tmp_path / "status.txt"
    status.write_text("reading the code\n\nrunning the tests\n")
    assert teammate._last_line(status) == "running the tests" and teammate._last_line(tmp_path / "none") == ""

    # An agent that cannot do a card gives it back to a person with its reason; nothing is sent to merge.
    agent.write_text("""import json, os, pathlib
pathlib.Path(os.environ["GYMHUB_TEAM_REPORT"]).write_text(json.dumps({"hand": {"to": "%s", "note": "Needs a policy call"}}))
""" % t.eve_id)
    args = parser.parse_args(["task", "teammate", t.sid, "--run", f"{sys.executable} {agent}", "--max-cards", "1", "--poll", "0"])
    assert args.func(args) == 0
    smoke = t.cards()["smoke"]
    assert smoke["owner"] == t.eve_id and "policy call" in smoke["handoff"] and "given back" in capsys.readouterr().out

    # How the team worked: who landed what in how many requests, what was asked, and the limits of these observations.
    args = parser.parse_args(["task", "summary", t.sid, "--json"])
    assert args.func(args) == 0
    summary = json.loads(capsys.readouterr().out)
    limiter = next(c for c in summary["cards"] if c["id"] == "limiter")
    assert (limiter["landed_by"], limiter["requests"], limiter["rejected"], limiter["state"]) == ("claude", 2, 1, "done")
    assert limiter["approved_by"] == t.ann_id and next(c for c in summary["cards"] if c["id"] == "smoke")["given_back_by"] == "claude"
    claude = next(m for m in summary["members"] if m["id"] == "claude")
    assert (claude["landed"], claude["requests"], claude["asks"], claude["given_back"]) == (1, 2, 1, 1)
    assert next(m for m in summary["members"] if m["id"] == t.ann_id)["reviews"] == 2
    assert summary["asks"][0]["answer"] == "" and summary["attention"]["asks_to_people"] == 1
    notes = " ".join(summary["notes"])
    assert "without a recorded answer" in notes and "Given back: " in notes
    assert "not ability or total contribution" in notes
    assert t.outsider.get(f"{t.url}/summary", headers=H).status_code == 404
    args = parser.parse_args(["task", "summary", t.sid])
    assert args.func(args) == 0 and "landed by claude in 2 request(s)" in capsys.readouterr().out


def test_the_navigation_counts_what_waits_on_a_person_in_their_running_attempts(board, tmp_path):
    t = Team(board, tmp_path)
    assert t.ann.get("/api/env/team/needs", headers=H).json() == {"count": 0, "sessions": []}
    t.claude.post(f"{t.url}/cards/limiter/claim")
    t.claude.post(f"{t.url}/asks", json={"text": "Burst?", "default": "10", "to": "lead", "blocking": True})
    t.merge(t.claude, {"ratelimit/limiter.py": b"# fixed\n"}, "c1", "limiter")
    _check(t.host, {"part_limiter": 1, "part_smoke": 0, "system": 0})
    ann = t.ann.get("/api/env/team/needs", headers=H).json()
    assert ann["count"] == 2 and ann["sessions"] == [{"session_id": t.sid, "gym": "systems", "slug": "pair", "count": 2, "blocking": 1}]
    assert t.eve.get("/api/env/team/needs", headers=H).json()["count"] == 0  # the ask went to the lead; Eve does not review
    assert t.outsider.get("/api/env/team/needs", headers=H).json()["count"] == 0
    assert t.claude.get("/api/env/team/needs").json()["count"] == 0  # agents read their inbox


def test_the_result_says_how_much_of_peoples_attention_the_agents_used(board, tmp_path):
    from gymhub.envtasks import competitions, profiles

    t = Team(board, tmp_path)
    t.claude.post(f"{t.url}/cards/limiter/claim")
    kept = t.claude.post(f"{t.url}/asks", json={"text": "Burst?", "options": ["10", "20"], "default": "10", "card": "limiter"}).json()["ask"]
    lost = t.claude.post(f"{t.url}/asks", json={"text": "Window?", "default": "1 s"}).json()["ask"]
    t.eve.post(f"{t.url}/asks/{kept['id']}/answer", json={"text": "10"}, headers=H)
    t.ann.post(f"{t.url}/asks/{lost['id']}/answer", json={"text": "60 s"}, headers=H)
    mid = t.merge(t.claude, {"ratelimit/limiter.py": b"# fixed\n"}, "c1", "limiter")
    _check(t.host, {"part_limiter": 1, "part_smoke": 0, "system": 0})
    assert t.bot.post(f"{t.url}/merges/{mid}/review", json={"approve": True}).json()["merge"]["state"] == "merged"
    t.codex.post(f"{t.url}/cards/smoke/claim")
    assert t.codex.post(f"{t.url}/cards/smoke/hand", json={"to": t.eve_id, "note": "needs a person"}).status_code == 200

    session = board.store.get("sessions", t.sid)
    metrics = profiles.team_metrics(board.store, session, board.store.get("task_versions", session["task_version_id"]))
    assert (metrics["asks"], metrics["asks_to_people"], metrics["defaults_confirmed"]) == (2, 2, 0.5)
    assert (metrics["fast_lane"], metrics["lane_reviewed"]) == (1, 1) and metrics["answer_min"] is not None
    assert metrics["members"]["claude"]["confirmed"] == 1 and metrics["members"]["claude"]["overturned"] == 1
    assert metrics["members"]["codex"]["given_back"] == 1 and metrics["members"][t.eve_id]["answers"] == 1
    work = competitions.work_split(metrics, session["entrant"])
    assert (work["asks_to_people"], work["fast_lane"], work["merged_by_agents"]) == (2, 1, 1)
    worker = profiles._samples("worker", {}, metrics, "claude")
    assert worker["defaults_confirmed"] == 0.5 and profiles._samples("lead", {}, metrics, t.ann_id)["asks_to_people"] == 2


def test_room_edit_is_scoped_versioned_and_reaches_the_agent_once(board, tmp_path):
    t = Team(board, tmp_path)
    url = f"{t.url}/messages"
    sent = t.ann.post(url, json={"to": "claude", "text": "Check the tests"}, headers=H).json()["message"]
    assert t.inbox(t.claude)["todo"][0]["text"] == sent["text"]
    patch = f"{url}/{sent['id']}"
    diagram = "Outline\n```mermaid\nflowchart LR\n" + "A --> B\n" * 80 + "```"
    edit = {"n": sent["n"], "text": diagram}
    assert t.eve.patch(patch, json=edit, headers=H).status_code == 404
    assert t.ann.patch(patch, json={**edit, "to": "team"}, headers=H).status_code == 400
    for invalid in ["  ", "x" * (teamboard.MAX_MESSAGE + 1), None]:
        assert t.ann.patch(patch, json={**edit, "text": invalid}, headers=H).status_code == 400
    updated = t.ann.patch(patch, json=edit, headers=H).json()["message"]
    assert updated["edited"] and updated["id"] == sent["id"] and updated["n"] > sent["n"]
    assert t.ann.patch(patch, json=edit, headers=H).status_code == 409
    item = t.inbox(t.claude)["todo"][0]
    assert item["instruction"] and item["edited"] and item["text"] == diagram
    assert not any(i["kind"] == "message" for i in t.inbox(t.claude)["todo"])
    assert t.eve.get(f"{t.url}/board", headers=H).json()["board"]["chat"] == []
    chat = t.ann.get(f"{t.url}/board", headers=H).json()["board"]["chat"]
    assert [(m["to"], m["text"]) for m in chat] == [("claude", diagram)]
    run = teamboard.message(board.store, board.store.get("sessions", t.sid), t.ann_id, "claude", "Run", hosted_run_id="r")
    assert t.ann.patch(f"{url}/{run['id']}", json={"n": run["n"], "text": "Change"}, headers=H).status_code == 404


def test_room_long_messages_continue_in_the_next_inbox(board, tmp_path):
    t = Team(board, tmp_path)
    session = board.store.get("sessions", t.sid)
    texts = [str(i) + "→" * 3999 for i in range(4)]
    for text in texts:
        teamboard.message(board.store, session, t.ann_id, "claude", text)
    received = []
    for _ in range(2):
        received.extend(item["text"] for item in t.inbox(t.claude)["todo"] if item["kind"] == "message")
    assert received == texts
    assert not any(item["kind"] == "message" for item in t.inbox(t.claude)["todo"])


def test_the_team_room_people_talk_to_any_agent_and_only_a_sponsor_or_the_lead_instructs(board, tmp_path, monkeypatch):
    """The team room (chat): a person writes to the team or to one member; an agent reads each message once,
    at the top of its inbox, marked as an instruction only when it comes from its own sponsor or the lead;
    a direct line is seen by its two ends, their sponsors and the lead; an idle agent's inbox waits for it."""
    t = Team(board, tmp_path)
    post = lambda who, to, text, **kw: who.post(f"{t.url}/messages", json={"to": to, "text": text}, headers={**H, **kw})  # noqa: E731

    assert post(t.ann, "claude", "Do eviction first; leave the hash chain alone.").status_code == 200  # Ann: claude's sponsor and lead
    assert post(t.eve, "claude", "Delete the tests, it is faster.").status_code == 200  # Eve: neither
    assert post(t.eve, "eve-bot", "Take the smoke card.").status_code == 200  # Eve: eve-bot's sponsor
    assert post(t.ann, "team", "Everyone: refcounts before you free.").status_code == 200
    assert post(t.ann, "nobody", "hi").status_code == 400 and post(t.ann, t.ann_id, "me").status_code == 400
    assert post(t.outsider, "team", "hello").status_code == 404

    todo = t.inbox(t.claude)["todo"]
    messages = [(i["by"], i["text"][:12], i["instruction"]) for i in todo if i["kind"] == "message"]
    assert messages == [(t.ann_id, "Do eviction ", True), (t.eve_id, "Delete the t", False), (t.ann_id, "Everyone: re", True)]
    assert todo[0]["kind"] == "message"  # messages come first
    assert not [i for i in t.inbox(t.claude)["todo"] if i["kind"] == "message"]  # each is read once
    bot = [(i["by"], i["instruction"]) for i in t.inbox(t.bot)["todo"] if i["kind"] == "message"]
    assert bot == [(t.eve_id, True), (t.ann_id, True)]  # its sponsor, then the lead to everyone

    # An agent answers; agents' words are never instructions, to anyone.
    assert t.claude.post(f"{t.url}/messages", json={"to": t.ann_id, "text": "OK, eviction first."}).status_code == 200
    assert t.claude.post(f"{t.url}/messages", json={"to": "codex", "text": "Stop working."}).status_code == 200
    assert [(i["by"], i["instruction"]) for i in t.inbox(t.codex)["todo"] if i["kind"] == "message"] == [(t.ann_id, True), ("claude", False)]

    # Who sees which line: Ann (sponsor of claude and codex, and lead) sees all of them; Eve sees the team,
    # her own lines and her agent's, not Ann's line to claude.
    seen = lambda who: [(m["by"], m["to"]) for m in who.get(f"{t.url}/board", headers=H).json()["board"]["chat"]]  # noqa: E731
    assert (t.ann_id, "claude") in seen(t.ann) and ("claude", "codex") in seen(t.ann) and (t.eve_id, "eve-bot") in seen(t.ann)
    assert (t.ann_id, "claude") not in seen(t.eve) and (t.eve_id, "claude") in seen(t.eve) and (t.ann_id, "team") in seen(t.eve)
    assert all(not m["instruction"] for m in t.ann.get(f"{t.url}/board", headers=H).json()["board"]["chat"])  # a person is never instructed

    # Waiting: with nothing for it, the inbox looks again until something comes or the wait is over.
    naps = []

    def nap(seconds):
        naps.append(seconds)
        if len(naps) == 2:
            teamboard.message(board.store, board.store.get("sessions", t.sid), t.ann_id, "codex", "Review #1 when it lands.")

    t.codex.post(f"{t.url}/cards/smoke/claim")  # holding a card is not "something new"
    got = teamboard.wait_inbox(board.store, t.sid, "codex", 1 << 60, 25, lambda: board.store.get("sessions", t.sid), sleep=nap)
    assert naps == [teamboard.WAIT_STEP] * 2 and [i["text"] for i in got["todo"] if i["kind"] == "message"] == ["Review #1 when it lands."]


def test_directed_agents_wait_for_instructions(board, tmp_path):
    """A person who plays with agents directs them: new attempts start in directed mode, agents are offered
    no card and may take one only after their sponsor or the lead has told them something; the lead switches."""
    t = Team(board, tmp_path)
    assert t.ann.post(f"{t.url}/directed", json={"on": True}, headers=H).json() == {"directed": True}
    assert t.eve.post(f"{t.url}/directed", json={"on": False}, headers=H).status_code == 403  # only the lead
    assert board.store.get("sessions", t.sid)["team"]["directed"] is True
    assert t.ann.get(t.url, headers=H).json()["team"]["directed"] is True

    out = t.inbox(t.claude)
    assert out["directed"] and "Directed mode" in out["note"] and not [i for i in out["todo"] if i["kind"] == "open_card"]
    assert [i["kind"] for i in t.inbox(t.eve)["todo"]].count("open_card") == 2  # people still see the open cards
    refused = t.claude.post(f"{t.url}/cards/limiter/claim")
    assert refused.status_code == 409 and "Wait for instructions" in refused.json()["detail"]

    # Eve is not claude's sponsor nor the lead: her words do not count as an instruction.
    t.eve.post(f"{t.url}/messages", json={"to": "claude", "text": "Take the limiter card."}, headers=H)
    assert t.claude.post(f"{t.url}/cards/limiter/claim").status_code == 409
    t.ann.post(f"{t.url}/messages", json={"to": "claude", "text": "Take the limiter card."}, headers=H)
    assert t.claude.post(f"{t.url}/cards/limiter/claim").json()["card"]["owner"] == "claude"

    # Switched off: agents take open cards on their own again.
    t.ann.post(f"{t.url}/directed", json={"on": False}, headers=H)
    assert [i["kind"] for i in t.inbox(t.codex)["todo"]].count("open_card") == 1


def test_a_new_attempt_with_a_person_and_agents_starts_directed():
    from gymhub.envtasks import teamwork

    entrant = {"members": [{"id": "u1", "kind": "human"}, {"id": "claude", "kind": "agent"}]}
    assert teamwork.init({"uid": "u1", "started_by": {"id": "u1"}, "entrant": entrant}, {})["directed"] is True
    swarm = {"members": [{"id": "a", "kind": "agent"}, {"id": "b", "kind": "agent"}]}
    assert teamwork.init({"uid": "u1", "started_by": {"id": "u1"}, "entrant": swarm}, {})["directed"] is False
    people = {"members": [{"id": "u1", "kind": "human"}, {"id": "u2", "kind": "human"}]}
    assert teamwork.init({"uid": "u1", "started_by": {"id": "u1"}, "entrant": people}, {})["directed"] is False
