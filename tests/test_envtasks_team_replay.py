"""Arena C3 (#132): a member's read-only, redacted replay of the team board's retained events (team_replay.py)."""

import copy
import json
import math
import sys

import pytest

from gymhub.envtasks import team_replay, teamboard
from tests.test_board_auth import H, board, client, sign_in  # noqa: F401  (fixture)
from tests.test_envtasks_rosters import _agent_client, _token
from tests.test_envtasks_teamboard import Team
from tests.test_envtasks_teamwork import _env_tasks_on  # noqa: F401  (fixture)

SID = "ses_SECRET_SESSION"
ANN, EVE, BOT = "uid-SECRET-ann", "uid-SECRET-eve", "bot-SECRET"
SESSION = {"session_id": SID, "entrant_id": "ent_SECRET",
           "entrant": {"owner_uid": ANN, "members": [{"id": ANN, "kind": "human", "name": "NAME-SECRET"},
                                                     {"id": EVE, "kind": "human", "name": "NAME-SECRET"},
                                                     {"id": BOT, "kind": "agent", "model": "MODEL-SECRET"}]},
           "sponsors": {BOT: ANN},  # as service.create_session freezes it (members keep no sponsor_uid)
           "team": {"roles": {ANN: ["lead", "reviewer"], EVE: ["worker"], BOT: ["worker"]}}}
LEAK = dict(text="TEXT-SECRET", files=["FILE-SECRET.py"], title="TITLE-SECRET", url="https://SECRET", token="ga_SECRET",
            n=987654, model="MODEL-SECRET", extra_SECRET={"nested": "SECRET"})
T0 = 1_765_000_000.25


def ev(seq, kind, to, by, at=None, **fields):
    return {"seq": seq, "at": T0 + seq if at is None else at, "kind": kind, "to": to, "by": by, **LEAK, **fields}


class Store:
    """One document, read only: any write, or a second read, fails the test."""

    def __init__(self, doc):
        self.doc, self.reads = doc, 0

    def get(self, collection, doc_id):
        assert (collection, doc_id) == (teamboard.COLLECTION, SID)
        self.reads += 1
        assert self.reads == 1
        return copy.deepcopy(self.doc)


def board_doc(events, seq=None):
    return {"session_id": SID, "seq": events[-1]["seq"] if seq is None and events else seq or 0, "events": events,
            "cards": {"card-SECRET": {"title": "TITLE-SECRET"}}, "chat": [{"text": "TEXT-SECRET"}]}


def run(events, viewer=EVE, seq=None, doc=None):
    store = Store(doc if doc is not None else board_doc(events, seq))
    return team_replay.replay(store, SESSION, viewer, me(viewer), owner(viewer))


def owner(mid):
    """The authenticated token owner a route passes: the agent's sponsor (Ann's agents here); None for people."""
    return ANN if me(mid)["kind"] == "agent" else None


def me(mid, kind=None):
    """The Principal.started_by of a member of SESSION (its kind from the frozen roster unless given)."""
    return {"kind": kind or ("agent" if mid == BOT or mid == "board" else "human"), "id": mid}


HISTORY = [
    ev(1, "card_added", ["*"], ANN, card="card-SECRET"),
    ev(2, "claimed", [ANN], BOT, card="card-SECRET"),  # to the lead only
    ev(3, "message", [BOT], ANN, message="m_SECRET1"),  # Ann to her agent: direct
    ev(4, "message", [EVE], BOT, message="m_SECRET2"),  # the agent to Eve
    ev(5, "ask", [ANN], EVE, ask="a_SECRET", card="card-SECRET"),  # Eve asks the lead
    ev(6, "decision", ["*"], ANN, card="", record="r_SECRET"),
    ev(7, "merged", [BOT, "*"], "board", merge="mg_SECRET", card="card-SECRET"),
    ev(8, "lease_expired", [ANN, BOT], "board", card="card-SECRET2"),
]


def test_a_member_sees_team_wide_addressed_and_own_events_and_nothing_raw():
    out = run(HISTORY)
    text = json.dumps(out)
    assert "SECRET" not in text and "1765000" not in text and "987654" not in text and "https" not in text
    assert out["schema"] == team_replay.SCHEMA and out["status"] == "available" and out["viewer"] == {"ref": "you", "kind": "human"}
    rows = [(e["kind"], e["actor"], e["visible_as"], e["refs"], e["elapsed_s"]) for e in out["events"]]
    assert rows == [
        ("card_added", {"ref": "human-1", "kind": "human"}, "team", {"card": "card-1"}, 0.0),
        ("message", {"ref": "agent-1", "kind": "agent"}, "addressed", {"message": "message-1"}, 3.0),
        ("ask", {"ref": "you", "kind": "human"}, "authored", {"card": "card-1", "ask": "ask-1"}, 4.0),
        ("decision", {"ref": "human-1", "kind": "human"}, "team", {"record": "record-1"}, 5.0),
        ("merged", {"ref": "board", "kind": "board"}, "team", {"card": "card-1", "merge": "merge-1"}, 6.0),
    ]
    for row in out["events"]:  # every field is built: nothing from the source rides along
        assert set(row) == {"index", "kind", "actor", "visible_as", "refs", "elapsed_s"}
    cov = out["coverage"]
    assert cov["complete_history"] is False and cov["history"] == "no_prefix_dropped"  # seq 1 is no claim of completeness
    assert (cov["retained"], cov["projected"], cov["omitted"]) == (8, 5, {"not_visible": 3, "ambiguous_actor": 0, "unknown_kind": 0, "malformed": 0})


def test_the_lead_and_a_sponsor_get_no_blanket_view_of_others_direct_events():
    lead = run(HISTORY, viewer=ANN)
    # Ann leads and sponsors the bot, yet the bot's direct message to Eve is not hers to see here.
    assert [e["kind"] for e in lead["events"]] == ["card_added", "claimed", "message", "ask", "decision", "merged", "lease_expired"]
    assert [e["visible_as"] for e in lead["events"]][1:4] == ["addressed", "authored", "addressed"]
    bot = run(HISTORY, viewer=BOT)
    assert [(e["kind"], e["visible_as"]) for e in bot["events"]] == [
        ("card_added", "team"), ("claimed", "authored"), ("message", "addressed"), ("message", "authored"),
        ("decision", "team"), ("merged", "team"), ("lease_expired", "addressed")]
    assert bot["viewer"]["kind"] == "agent" and bot["events"][2]["actor"] == {"ref": "human-1", "kind": "human"}
    with pytest.raises(teamboard.BoardError) as refused:  # off the roster, or acting as someone else
        team_replay.replay(Store(board_doc(HISTORY)), SESSION, "uid-outsider", me("uid-outsider"))
    assert refused.value.status == 403
    with pytest.raises(teamboard.BoardError):
        team_replay.replay(Store(board_doc(HISTORY)), SESSION, ANN, me("uid-owner-standin"))


@pytest.mark.parametrize("mid,acting_as", [
    (BOT, {"kind": "human", "id": BOT}),  # a person whose uid happens to be an agent's id
    (ANN, {"kind": "agent", "id": ANN}),  # an agent whose id happens to be a person's uid
    (ANN, {"id": ANN}), (ANN, {"kind": "board", "id": ANN}), (ANN, ANN), (ANN, None),
])
def test_the_callers_kind_must_match_the_frozen_roster(mid, acting_as):
    store = Store(board_doc(HISTORY))
    with pytest.raises(teamboard.BoardError) as refused:
        team_replay.replay(store, SESSION, mid, acting_as)
    assert refused.value.status == 403 and store.reads == 0  # refused before the board is read


def _without(key):
    session = copy.deepcopy(SESSION)
    session.pop(key)
    return session


@pytest.mark.parametrize("session,token_owner", [
    (SESSION, EVE),  # a current, valid token of another person for an agent with the same id
    (SESSION, None), (SESSION, ""), (SESSION, ["uid"]),  # no authenticated owner
    (_without("sponsors"), ANN),  # a session without retained sponsors: no fallback to the entrant's owner
    ({**SESSION, "sponsors": {}}, ANN), ({**SESSION, "sponsors": {BOT: ""}}, ANN), ({**SESSION, "sponsors": {BOT: 7}}, ANN),
    ({**SESSION, "sponsors": [BOT, ANN]}, ANN),
    ({**SESSION, "entrant": {**SESSION["entrant"], "members": SESSION["entrant"]["members"][:2] + [
        {"id": BOT, "kind": "agent", "sponsor_uid": EVE}]}}, ANN),  # the frozen entry disagrees with the binding
])
def test_an_agent_must_match_the_sponsor_frozen_with_the_session(session, token_owner):
    store = Store(board_doc(HISTORY))
    with pytest.raises(teamboard.BoardError) as refused:
        team_replay.replay(store, session, BOT, me(BOT), token_owner)
    assert refused.value.status == 403 and store.reads == 0
    assert team_replay.replay(Store(board_doc(HISTORY)), SESSION, BOT, me(BOT), ANN)["status"] == "available"
    with pytest.raises(teamboard.BoardError):  # a person never comes with a token owner
        team_replay.replay(Store(board_doc(HISTORY)), SESSION, EVE, me(EVE), EVE)


def test_a_duplicated_roster_id_identifies_nobody():
    # rosters._agent dedupes agent slugs only among agents, and human ids are uids: "local-dev" can be both.
    session = copy.deepcopy(SESSION)
    session["entrant"]["members"] += [{"id": "local-dev", "kind": "human"}, {"id": "local-dev", "kind": "agent", "sponsor_uid": ANN},
                                      {"id": "twice", "kind": "agent"}, {"id": "twice", "kind": "agent"}]
    session["team"]["roles"].update({"local-dev": ["worker"], "twice": ["worker"]})
    for mid, kind in (("local-dev", "human"), ("local-dev", "agent"), ("twice", "agent")):
        with pytest.raises(teamboard.BoardError):  # neither identity is picked for the caller
            team_replay.replay(Store(board_doc(HISTORY)), session, mid, me(mid, kind))
    events = [ev(1, "claimed", ["*"], "local-dev", card="c"), ev(2, "claimed", ["*"], "twice", card="c"),
              ev(3, "claimed", ["local-dev"], ANN, card="c"), ev(4, "claimed", ["*"], EVE, card="c")]
    out = team_replay.replay(Store(board_doc(events)), session, EVE, me(EVE))
    assert out["coverage"]["omitted"] == {"not_visible": 1, "ambiguous_actor": 2, "unknown_kind": 0, "malformed": 0}
    assert [(e["actor"]["ref"], e["visible_as"]) for e in out["events"]] == [("you", "team")]
    # A duplicated "board" keeps the sentinel rule: the system author is never inferred from it.
    session["entrant"]["members"] += [{"id": "board", "kind": "human"}, {"id": "board", "kind": "agent"}]
    out = team_replay.replay(Store(board_doc([ev(1, "lease_expired", ["*"], "board", card="c")])), session, EVE, me(EVE))
    assert out["events"] == [] and out["coverage"]["omitted"]["ambiguous_actor"] == 1


def test_labels_depend_only_on_what_the_viewer_sees():
    base = run(HISTORY)
    hidden = [ev(1, "claimed", [ANN], BOT, card="card-OTHER"), ev(2, "message", [BOT], ANN, message="m_x"),
              ev(3, "ask", [BOT], ANN, ask="a_hidden", card="card-SECRET")]
    shifted = [hidden[0], hidden[1]] + [{**e, "seq": e["seq"] + 2, "at": e["at"]} for e in HISTORY] + [{**hidden[2], "seq": 11}]
    again = run(shifted)
    assert again["events"] == base["events"]
    assert again["coverage"]["omitted"]["not_visible"] == base["coverage"]["omitted"]["not_visible"] + 3


def test_unknown_and_malformed_events_are_omitted_and_counted_never_copied():
    events = [
        ev(1, "SECRET_future_kind", ["*"], ANN, card="card-SECRET"),
        ev(2, "claimed", "*", ANN, card="c"),  # recipients not a list: visibility unknown
        ev(3, "claimed", ["*"], "uid-SECRET-stranger", card="c"),  # not on the roster
        ev(4, "merged", ["*"], ANN, merge="mg"),  # a board kind by a member
        ev(5, "claimed", ["*"], "board", card="c"),  # a member kind by the board
        ev(6, "claimed", ["*"], ANN, card=7),  # an entity id that is no string
        ev(7, "ask", ["*"], ANN, ask="x" * 500),  # an oversized id
        ev(8, "claimed", ["*"], ANN, card=""),  # a required entity missing
        ev(9, "claimed", ["*"] * 100, ANN, card="c"),  # too many recipients
        ev(10, "claimed", ["*"], ANN, at=math.nan, card="c"),
        ev(11, "released", ["*"], ANN, at=True, card="c"),
        ev(12, "card_done", ["*"], ANN, card="c"),
        ev(13, "card_done", ["*"], ANN, at=T0 + 10 ** 9, card="c"),
    ]
    out = run(events)
    assert "SECRET" not in json.dumps(out) and "future" not in json.dumps(out)
    assert out["coverage"]["omitted"] == {"not_visible": 0, "ambiguous_actor": 0, "unknown_kind": 1, "malformed": 8}
    # The reference is the first projected event with a time; an implausible gap is left unknown, not clamped.
    assert [(e["kind"], e["elapsed_s"]) for e in out["events"]] == [
        ("claimed", None), ("released", None), ("card_done", 0.0), ("card_done", None)]


@pytest.mark.parametrize("at", [10 ** 1000, -(10 ** 1000), 2 ** 53 + 1, -1, math.inf, -math.inf, math.nan, True, False,
                                "1765000000", None, [T0], {"t": T0}])
def test_a_stored_time_that_is_not_a_bounded_clock_reading_is_unknown(at):
    out = run([ev(1, "claimed", ["*"], ANN, card="c"), {**ev(2, "released", ["*"], ANN, card="c"), "at": at}])
    assert [(e["kind"], e["elapsed_s"]) for e in out["events"]] == [("claimed", 0.0), ("released", None)]
    assert team_replay._time(at) is None


def test_the_board_sentinel_and_a_member_called_board_are_never_confused():
    # rosters._slug lets an agent named "Board" have the id "board": then a by="board" event could be either.
    session = copy.deepcopy(SESSION)
    session["entrant"]["members"].append({"id": "board", "kind": "agent"})
    session["team"]["roles"]["board"] = ["worker"]
    session["sponsors"]["board"] = ANN
    events = [ev(1, "lease_expired", ["*"], "board", card="c"), ev(2, "claimed", ["*"], "board", card="c"),
              ev(3, "claimed", ["board"], ANN, card="c"), ev(4, "claimed", [ANN], "board", card="c")]
    for viewer in (EVE, "board"):
        out = team_replay.replay(Store(board_doc(events)), session, viewer, me(viewer), owner(viewer))
        assert out["coverage"]["omitted"]["ambiguous_actor"] == (2 if viewer == EVE else 3)
        assert all(e["actor"]["ref"] != "board" and e["actor"]["kind"] != "board" for e in out["events"])
    assert [e["kind"] for e in out["events"]] == ["claimed"] and out["events"][0]["visible_as"] == "addressed"
    # Without such a member, the sentinel is the board, and only for the kinds the board emits.
    plain = run(events[:2])
    assert [(e["kind"], e["actor"]) for e in plain["events"]] == [("lease_expired", {"ref": "board", "kind": "board"})]
    assert plain["coverage"]["omitted"]["malformed"] == 1


@pytest.mark.parametrize("events,seq,reason", [
    ([ev(1, "claimed", ["*"], ANN, card="c"), ev(1, "claimed", ["*"], ANN, card="c")], None, "inconsistent_sequence"),
    ([ev(2, "claimed", ["*"], ANN, card="c"), ev(1, "claimed", ["*"], ANN, card="c")], 2, "inconsistent_sequence"),
    ([{**ev(1, "claimed", ["*"], ANN, card="c"), "seq": True}], 1, "inconsistent_sequence"),
    ([{**ev(1, "claimed", ["*"], ANN, card="c"), "seq": 1.0}], 1, "inconsistent_sequence"),
    ([{**ev(1, "claimed", ["*"], ANN, card="c"), "seq": 2 ** 60}], 1, "inconsistent_sequence"),
    ([ev(1, "claimed", ["*"], ANN, card="c")], 2 ** 60, "malformed_history"),
    ([ev(1, "claimed", ["*"], ANN, card="c"), "SECRET"], 1, "inconsistent_sequence"),
    ([ev(5, "claimed", ["*"], ANN, card="c")], 4, "inconsistent_sequence"),  # the head is behind its events
    ([ev(n, "claimed", ["*"], ANN, card="c") for n in range(1, teamboard.MAX_EVENTS + 2)], None, "malformed_history"),
])
def test_a_disordered_or_oversized_history_is_unavailable_not_repaired(events, seq, reason):
    out = run(events, seq=seq)
    assert (out["status"], out["unavailable_reason"], out["events"]) == ("unavailable", reason, [])
    assert out["coverage"]["history"] == "unavailable" and "SECRET" not in json.dumps(out)


def test_missing_mismatched_empty_and_trimmed_histories_say_so():
    assert run([], doc={})["unavailable_reason"] == "no_board"
    assert run([], doc={**board_doc(HISTORY), "session_id": "ses_other"})["unavailable_reason"] == "binding_mismatch"
    assert run([], doc={**board_doc(HISTORY), "events": {"SECRET": 1}})["unavailable_reason"] == "malformed_history"
    assert run([], doc={**board_doc(HISTORY), "seq": "9"})["unavailable_reason"] == "malformed_history"
    for absent in ({"session_id": SID}, {"session_id": SID, "events": []}, {"session_id": SID, "seq": 0}):
        assert run([], doc=absent)["unavailable_reason"] == "missing_history"  # absent is not empty
    empty = run([], doc={"session_id": SID, "seq": 0, "events": []})
    assert empty["status"] == "available" and empty["coverage"]["history"] == "empty" and empty["time"]["reference"] is None
    window = [ev(5, "claimed", ["*"], ANN, card="c"), ev(7, "released", ["*"], ANN, card="c")]
    cov = run(window, seq=9)["coverage"]
    assert (cov["history"], cov["board_seq"], cov["dropped_before_window"], cov["missing_within_window"],
            cov["missing_after_window"], cov["contiguous"]) == ("prefix_dropped", 9, 4, 1, 2, False)


# ---- the route --------------------------------------------------------------------------------------

@pytest.mark.workers_only
@pytest.mark.skipif(sys.version_info < (3, 11), reason="tomllib is Python 3.11+")
def test_the_route_is_for_roster_members_reads_once_and_changes_nothing(board, tmp_path, monkeypatch):
    t = Team(board, tmp_path)
    post = lambda who, to, text: who.post(f"{t.url}/messages", json={"to": to, "text": text}, headers=H)  # noqa: E731
    assert post(t.eve, "team", "TEAM-SECRET-TEXT").status_code == 200
    assert post(t.eve, "claude", "EVE-TO-CLAUDE-SECRET").status_code == 200  # Ann (lead, claude's sponsor) is not a party
    assert post(t.ann, "claude", "ANN-TO-CLAUDE-SECRET").status_code == 200
    assert t.claude.post(f"{t.url}/cards/limiter/claim").status_code == 200  # to the lead
    assert t.eve.post(f"{t.url}/record", json={"kind": "decision", "text": "DECISION-SECRET"}, headers=H).status_code == 200

    def replay(who, **kw):
        reply = who.get(f"{t.url}/replay", headers=H, **kw)
        assert reply.status_code == 200, reply.text
        return reply.json()["replay"]

    seen = lambda who: [(e["kind"], e["visible_as"], e["actor"]["ref"]) for e in replay(who)["events"]]  # noqa: E731
    # The lead's switch to autonomous (Team setup) is team-wide, so everyone sees it first.
    assert seen(t.eve) == [("autonomous", "team", "human-1"), ("message", "team", "you"), ("message", "authored", "you"),
                           ("decision", "team", "you")]
    assert seen(t.ann) == [("autonomous", "team", "you"), ("message", "team", "human-1"), ("message", "authored", "you"),
                           ("claimed", "addressed", "agent-1"), ("decision", "team", "human-1")]
    assert seen(t.claude) == [("autonomous", "team", "human-1"), ("message", "team", "human-2"), ("message", "addressed", "human-2"),
                              ("message", "addressed", "human-1"), ("claimed", "authored", "you"), ("decision", "team", "human-2")]
    names = [t.ann_id, t.eve_id, t.sid, "claude", "limiter", "SECRET", "Mixed", "claude-opus", "example.com"]
    for who in (t.ann, t.eve, t.claude, t.codex, t.bot):
        text = json.dumps(who.get(f"{t.url}/replay", headers=H).json())
        assert not [n for n in names if n in text], text

    # Not the roster: an outsider learns nothing; an admin off the roster, a foreign-scoped or revoked token is refused.
    assert t.outsider.get(f"{t.url}/replay", headers=H).status_code == 404
    admin = client(board)
    sign_in(admin, "owner")
    assert admin.get(f"{t.url}/replay", headers=H).status_code == 403
    tid = board.store.get("sessions", t.sid)["entrant_id"]
    board.store.set("sessions", "ses_elsewhere", {"session_id": "ses_elsewhere", "entrant_id": tid})
    scoped = _token(t.ann, tid, "codex", session_id="ses_elsewhere")
    assert _agent_client(board, scoped["token"]).get(f"{t.url}/replay").status_code == 403
    own = _token(t.ann, tid, "codex", session_id=t.sid)
    assert _agent_client(board, own["token"]).get(f"{t.url}/replay").status_code == 200
    assert t.ann.delete(f"/api/env/agent-tokens/{own['id']}", headers=H).status_code == 200
    assert _agent_client(board, own["token"]).get(f"{t.url}/replay").status_code == 401

    # Read-only: no load/sweep, no lease renewal, no read cursor, one board read, the document unchanged.
    before = board.store.get(teamboard.COLLECTION, t.sid)
    real_get, reads = board.store.get, []
    with monkeypatch.context() as m:
        later = teamboard.now() + teamboard.RENEW_AFTER + 1  # an inbox poll now would renew claude's lease
        m.setattr(teamboard, "now", lambda: later)
        for name in ("load", "inbox", "_change", "_renew", "_mark_read", "_sweep", "_seed"):
            m.setattr(teamboard, name, lambda *a, **k: pytest.fail("the replay wrote to or swept the board"))
        m.setattr(board.store, "get", lambda c, i: reads.append(c) or real_get(c, i))
        assert replay(t.claude)["status"] == "available"
    assert reads.count(teamboard.COLLECTION) == 1
    assert board.store.get(teamboard.COLLECTION, t.sid) == before
    assert [i["text"] for i in t.inbox(t.claude)["todo"] if i["kind"] == "message"] == [
        "TEAM-SECRET-TEXT", "EVE-TO-CLAUDE-SECRET", "ANN-TO-CLAUDE-SECRET"]  # still unread after the replay


@pytest.mark.workers_only
@pytest.mark.skipif(sys.version_info < (3, 11), reason="tomllib is Python 3.11+")
def test_an_agent_re_added_under_another_sponsor_does_not_inherit_the_frozen_seat(board, tmp_path):
    """The session froze claude as Ann's agent (session.sponsors). Ann removes claude; Eve adds an agent of the
    same name, which gets the same id, and makes a valid token for it: that token does not replay the frozen
    attempt as claude. Ann's own agents keep working, and so does a claude Ann adds again (same sponsor:
    continuity of the person accountable, not evidence that it is the same model or program)."""
    t = Team(board, tmp_path)
    tid = board.store.get("sessions", t.sid)["entrant_id"]
    assert board.store.get("sessions", t.sid)["sponsors"]["claude"] == t.ann_id
    assert t.claude.get(f"{t.url}/replay").status_code == 200
    assert t.ann.delete(f"/api/env/entrants/{tid}/members/agent/claude", headers=H).status_code == 200
    assert t.claude.get(f"{t.url}/replay").status_code == 401  # removal revoked the old token
    assert t.eve.post(f"/api/env/entrants/{tid}/agents", json={"name": "claude"}, headers=H).status_code == 200
    eves = _agent_client(board, _token(t.eve, tid, "claude")["token"])
    assert eves.get("/api/env/whoami").json()["agent"]["id"] == "claude"  # a current, valid token for "claude"
    refused = eves.get(f"{t.url}/replay")
    assert refused.status_code == 403 and t.ann_id not in refused.text and t.eve_id not in refused.text
    assert t.codex.get(f"{t.url}/replay").status_code == 200  # Ann's other agent: its sponsor still matches
    assert t.eve.delete(f"/api/env/entrants/{tid}/members/agent/claude", headers=H).status_code == 200
    assert t.ann.post(f"/api/env/entrants/{tid}/agents", json={"name": "claude"}, headers=H).status_code == 200
    again = _agent_client(board, _token(t.ann, tid, "claude")["token"])
    assert again.get(f"{t.url}/replay").json()["replay"]["viewer"] == {"ref": "you", "kind": "agent"}


@pytest.mark.workers_only
@pytest.mark.skipif(sys.version_info < (3, 11), reason="tomllib is Python 3.11+")
def test_the_route_never_refreshes_the_session_and_serves_odd_stored_events_safely(board, tmp_path, monkeypatch):
    """service.refresh may expire or fail a session, queue a remote stop, cancel its start job and nudge the
    hosts: the replay authorizes without it (routes._own_session(refresh=False)); every other route still refreshes."""
    from gymhub.envtasks import remote, service

    t = Team(board, tmp_path)
    stored = board.store.get("sessions", t.sid)
    odd = {"session_id": t.sid, "seq": 4, "events": [
        {"seq": 1, "at": 10 ** 1000, "kind": "claimed", "to": ["*"], "by": t.eve_id, "card": "limiter", "text": "SECRET"},
        {"seq": 2, "at": True, "kind": "SECRET_kind", "to": ["*"], "by": t.eve_id},
        {"seq": 3, "at": "SECRET", "kind": "released", "to": ["*"], "by": t.eve_id, "card": "limiter"},
        {"seq": 4, "at": 5.0, "kind": "card_done", "to": ["*"], "by": t.eve_id, "card": "limiter"}]}
    board.store.set(teamboard.COLLECTION, t.sid, odd)
    stale = [{**stored, "state": "running", "deadline": 1.0},  # past its deadline: refresh would expire it
             {**stored, "state": "running", "deadline": 1.0, "where": "remote"},  # ... and queue a remote stop
             {**stored, "state": "provisioning", "created_at": 1.0},  # never started: refresh would fail it, cancel a job
             {**stored, "state": "submitted", "where": "remote", "last_activity_at": 1.0}]  # refresh would nudge the hosts
    trap = lambda *a, **k: pytest.fail("the replay refreshed or wrote")  # noqa: E731
    for session in stale:
        board.store.set("sessions", t.sid, session)
        with monkeypatch.context() as m:
            for name in ("set", "transact", "claim", "delete"):
                m.setattr(board.store, name, trap)
            for target, name in ((service, "refresh"), (remote, "queue"), (remote, "nudge")):
                m.setattr(target, name, trap)
            reply = t.eve.get(f"{t.url}/replay", headers=H)
        assert reply.status_code == 200, reply.text
        assert board.store.get("sessions", t.sid) == session and board.store.get(teamboard.COLLECTION, t.sid) == odd
        out = reply.json()["replay"]
        assert "SECRET" not in json.dumps(out) and out["coverage"]["omitted"]["unknown_kind"] == 1
        assert [(e["kind"], e["elapsed_s"]) for e in out["events"]] == [("claimed", None), ("released", None), ("card_done", 0.0)]
    # The frozen roster decides identity by id and kind: a person or an agent token whose kind does not match
    # its frozen entry, or whose id appears twice, is refused (the current roster is not consulted for it).
    board.store.set("sessions", t.sid, stored)
    members = stored["entrant"]["members"]
    flipped = [{**m, "kind": "human" if m["id"] == "claude" else "agent" if m["id"] == t.eve_id else m["kind"]} for m in members]
    doubled = members + [{"id": "claude", "kind": "human", "name": "NAME"}, {"id": t.eve_id, "kind": "agent", "name": "NAME"}]
    for roster in (flipped, doubled):
        board.store.set("sessions", t.sid, {**stored, "entrant": {**stored["entrant"], "members": roster}})
        assert t.claude.get(f"{t.url}/replay").status_code == 403
        assert t.eve.get(f"{t.url}/replay", headers=H).status_code == 403
        assert t.codex.get(f"{t.url}/replay").status_code == 200 and t.ann.get(f"{t.url}/replay", headers=H).status_code == 200
    doubled_view = t.ann.get(f"{t.url}/replay", headers=H).json()["replay"]
    assert doubled_view["coverage"]["omitted"]["ambiguous_actor"] == 4 and doubled_view["events"] == []  # Eve's events
    # Default-preserving: the other routes still refresh (the past-deadline session expires when read).
    board.store.set("sessions", t.sid, stale[0])
    assert t.eve.get(f"/api/env/sessions/{t.sid}", headers=H).status_code == 200
    assert board.store.get("sessions", t.sid)["state"] == "expired"
