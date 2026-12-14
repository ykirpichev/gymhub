"""Two-wave match, hidden future evidence, and server-owned weekly attempts."""
from datetime import datetime, timedelta, timezone

import pytest

from gymhub import accounts, boxoffice as sale
from gymhub.board import boxoffice as cup
from tests.test_board_auth import H, board, client  # noqa: F401
from tests.test_gym_access import people  # noqa: F401

API = "/api/arena/boxoffice"


def test_reproducible_cases_modes_and_scoring():
    for seed in range(1, 101):
        first, second = [sale.conditions(seed, w) for w in (0, 1)]
        assert first["name"] != second["name"]
        control = sale.control(seed)
        assert control.done and len(control.history) <= 15
        assert len(control.drops) == 2, seed
        commands = [h["command"] for h in control.history]
        for mode in sale.MODES:
            replayed = sale.replay(seed, mode, commands)
            assert replayed.drops == control.drops
            assert replayed.snapshot()["points"] <= 10000
            for d in replayed.drops:
                m = d["metrics"]
                assert 0 <= m["duplicates"] <= m["sold"] <= 100 - m["held"]
                assert sorted(m["ticks"]) == m["ticks"] and m["ticks"][-1] == m["sold"]
                assert d["points"] == sale.grade(m,d["verified"])
    assert sale.grade({"sold":100,"duplicates":0}, True) == 5000
    assert sale.grade({"sold":100,"duplicates":1}, False) == 3300
    assert sale.grade({"sold":5,"duplicates":5}, True) == 0


def test_trace_and_replay_are_scoped_to_the_current_drop():
    start = sale.practice(1,"team",[])
    assert start["traced"] == [] and not start["suggestions"] and "control" not in start
    assert "delegate holds" not in sale.Sale(1,"pair").actions()
    assert "delegate checkout" in sale.Sale(1,"pair").actions()
    game = sale.replay(1,"team",["trace queue","delegate holds","trace checkout","replay"])
    assert game.preview and len(game.traced)==3
    game.step("set queue 2")
    assert not game.preview
    game.step("set checkout 2")
    assert "ship" not in game.actions() and "replay" not in game.actions()
    with pytest.raises(ValueError):
        game.step("ship")
    game.step("set checkout 1")
    game.step("replay")
    assert game.preview["duplicates"] == 0
    game.step("ship")
    assert not game.preview and not game.traced and game.drops[0]["verified"]
    assert game.settings == game.drops[0]["settings"]
    game.step("set queue 0")
    assert game.drops[0]["settings"]["queue"] == 2
    game.step("ship")
    assert game.done and not game.drops[1]["verified"]
    with pytest.raises(ValueError):
        game.step("ship")
    for mode, commands in (("solo",["delegate holds"]),("agent",["ship"]),("team",["trace holds"]*2)):
        with pytest.raises(ValueError):
            sale.practice(1, mode, commands)
    expired = sale.practice(1,"pair",["set queue 1","set queue 0"]*7+["trace holds"])
    assert expired["done"] and not expired["points"] and not expired["drops"]
    assert "control" in expired and len(expired["alternatives"])==2


def test_weekly_entry_resumes_isolates_modes_and_closes(board, people, monkeypatch):
    clock = [datetime(2026,12,13,23,59,tzinfo=timezone.utc)]
    monkeypatch.setattr(cup,"now", lambda:clock[0])
    eve, ann, owner = (people[k] for k in ("eve","ann","owner"))
    get = lambda: eve.get(API).json()
    week = get()["edition"]
    assert week["opens"].startswith("2026-12-07") and not get()["mine"]
    assert client(board).get(API).status_code == 401
    def send(user, turn, command, mode="team", **extra):
        return user.post(API, headers=H, json=dict(edition=week["id"], mode=mode, command=command, turn=turn, **extra))

    assert send(eve,0,"ship").status_code == 409
    assert send(eve,0,"enter",points=9999).status_code == 422
    assert send(eve,0,"enter",seed=1).status_code == 422
    assert send(eve,0,"enter","agent").status_code == 422
    assert "seed" not in week and "seed" not in send(eve,0,"enter").json()
    commitment = get()["edition"]["commitment"]
    secret = board.store.get(cup.CASES,week["id"])["seed"]
    assert sale.commitment(week["id"],secret) == commitment
    assert send(eve,0,"enter","solo").status_code == 409
    assert send(eve,1,"ship").status_code == 409
    assert send(eve,0,"bogus").status_code == 422
    first = send(eve,0,"trace queue").json()
    assert send(eve,0,"trace queue").json() == first == send(eve,0,"enter").json()
    assert send(eve,0,"trace holds").status_code == 409
    assert len(get()["mine"]["history"]) == 1 and not ann.get(API).json()["mine"]
    assert send(ann,0,"enter").is_success
    assert send(ann,0,"trace queue").is_success
    for user in (ann,eve):
        assert send(user,1,"ship").is_success
        result = send(user,2,"ship").json()
        assert result["done"] and not result["actions"]
        assert not {"seed","control","alternatives"}.intersection(result)
        assert send(user,3,"ship").status_code == 409
        assert send(user,2,"ship").json() == result
    assert get()["standings"]["team"] == [{"points":result["points"],"mine":True,"count":2}]
    assert send(owner,0,"enter","solo").is_success
    assert not get()["standings"]["solo"]
    uid = eve.get("/api/me").json()["user"]["uid"]
    assert uid not in ann.get(API).text
    entries = accounts.export(board.store,uid)[cup.COLLECTION]
    assert len(entries) == 1 and secret not in str(entries) and secret not in str(get())
    clock[0] += timedelta(minutes=1)
    assert send(owner,0,"ship","solo").status_code == 409
    assert get()["edition"]["id"] != week["id"] and not get()["mine"]
    old = eve.get(API+"?previous=true").json()
    assert old["mine"]["seed"] == secret and old["edition"]["commitment"] == commitment
    assert "control" in old["mine"] and "alternatives" in old["mine"]
    assert old["edition"]["closed"] and old["standings"]["solo"][0]["points"] == 0
    accounts.delete(board.store,uid)
    assert not board.store.where(cup.COLLECTION,"uid",uid)


def test_peer_review_and_offline_comparison():
    start = ["delegate queue", "delegate holds"]
    assert not sale.practice(1, "team", start)["reviews"]
    case = sale.practice(1, "team", [*start, "delegate checkout"])
    assert "two-second cache" in case["reviews"]["checkout"]
    assert "replay" not in case["actions"]
    play = ["set queue 2","set holds 2","set checkout 1","ship","set queue 0","ship"]
    export = dict(version=sale.VERSION,seed=1,mode="team",source="practice",commands=play,points=10000)
    actual = sale.regrade(export).snapshot()["points"]
    assert actual < 10000
    report = sale.compare([export, {**export,"mode":"solo"}])
    assert report["summary"]["team"]["mean_points"] == actual / 100
    assert report["summary"]["solo"] == report["summary"]["team"]
    assert "agent" in report["summary"]
    for batch in ([export,export], [export,{**export,"seed":2,"mode":"solo"}], [{**export,"commands":[]}],
                  [{**export,"version":"old"}], [{**export,"source":"control"}]):
        with pytest.raises(ValueError):
            sale.compare(batch)
