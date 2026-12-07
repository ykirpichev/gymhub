"""The season leaderboard: the last weekly challenges added up per entrant (competitions.season)."""

import sys

import pytest

from gymhub.envtasks import competitions
from tests.test_board_auth import H, board, client, sign_in  # noqa: F401  (fixture)
from tests.test_envtasks_competitions import _env_tasks_on  # noqa: F401  (autouse fixture)
from tests.test_envtasks_sessions import _setup

pytestmark = [pytest.mark.workers_only, pytest.mark.skipif(sys.version_info < (3, 11), reason="tomllib is Python 3.11+")]

WEEK = competitions.WEEK


def _week(store, cid, starts_at, tasks, entries):
    store.set("competitions", cid, {"competition_id": cid, "title": cid, "starts_at": starts_at, "ends_at": starts_at + WEEK,
                                    "tasks": [{"task_version_id": tv} for tv in tasks]})
    store.set("standings", cid, {"entries": entries})


def _entry(name, view, rewards, uid="", over=False):
    return {"name": name, "view": view, "humans": int("human" in view), "agents": int("agent" in view), "owner_uid": uid,
            "tasks": {tv: {"reward": r, "elapsed_ms": 1000, "submitted_at": 1, **({"over": ["usd"]} if over else {})}
                      for tv, r in rewards.items()}}


def test_the_season_adds_up_the_last_weeks_per_entrant_by_view(board, tmp_path):
    _gym, _owner, ann, _eve = _setup(board, tmp_path)
    store = board.store
    me = ann.get("/api/me", headers=H).json()["user"]["uid"]
    start = competitions.now() - 3 * WEEK
    _week(store, "w1", start, ["a", "b"], {
        "solo_ann": _entry("Ann", "human", {"a": 1, "b": 0.5}, uid=me),
        "bots": _entry("Bots", "agent", {"a": 1, "b": 1}),
        "pair": _entry("Pair", "human+agent", {"a": 1, "b": 1}, over=True),  # over budget: adds nothing
        "old": _entry("Ignored", "human", {"zzz": 1}),  # a task not in the week
    })
    _week(store, "w2", start + WEEK, ["c"], {
        "solo_ann": _entry("Ann K.", "human", {"c": 1}, uid=me),
        "pair": _entry("Pair", "human+agent", {"c": 0.25}),
    })
    _week(store, "future", competitions.now() + WEEK, ["d"], {"bots": _entry("Bots", "agent", {"d": 1})})
    competitions.clear_cache()

    season = ann.get("/api/env/season", headers=H).json()
    assert [w["competition_id"] for w in season["weeks"]] == ["w2", "w1"]  # not a week that hasn't started
    rows = [(r["rank"], r["name"], r["points"], r["solved"], r["weeks"], r["mine"]) for r in season["rows"]]
    assert rows == [(1, "Ann K.", 2.5, 2, 2, True), (2, "Bots", 2.0, 2, 1, False), (3, "Pair", 0.25, 0, 1, False)]
    assert "owner_uid" not in season["rows"][0] and "entrant_id" not in season["rows"][0]

    assert [r["name"] for r in ann.get("/api/env/season?view=agent", headers=H).json()["rows"]] == ["Bots"]
    assert [r["name"] for r in ann.get("/api/env/season?view=hybrid", headers=H).json()["rows"]] == ["Pair"]
    assert [w["competition_id"] for w in ann.get("/api/env/season?weeks=1", headers=H).json()["weeks"]] == ["w2"]
    assert ann.get("/api/env/season?view=robots", headers=H).status_code == 400


def test_the_cli_starts_a_weekly_attempt_and_shows_the_week(monkeypatch, tmp_path, capsys):
    import argparse

    from gymhub import taskcli
    from gymhub.envtasks import docker

    calls = []

    def api(method, path, body=None):
        calls.append((method, path, body))
        if path == "/api/env/competitions/current":
            return {"competition": {"title": "Week 50", "competition_id": "week-2026-W50", "tasks": [{"gym": "terminal", "slug": "retry_storm", "title": "Retry"}]},
                    "open": True, "standings": {"rows": [{"mine": True, "rank": 2, "name": "Bots", "reward": 1.0}]}}
        return {"session": {"session_id": "ses_abcd1234"}, "task": {"image": "img@sha256:x", "env": {"workdir": "/app"}}}

    monkeypatch.setattr(taskcli, "_api", api)
    monkeypatch.setattr(taskcli, "STATE", tmp_path / "sessions.json")
    monkeypatch.setattr(docker, "available", lambda: True)
    monkeypatch.setattr(docker, "docker", lambda *a, **k: None)
    monkeypatch.setattr(docker, "start", lambda *a, **k: "ctr")
    args = argparse.Namespace(task="terminal/retry_storm", session=None, image=None, workdir="/app", build=None,
                              entrant=None, shell=False, week="current")
    assert taskcli._start(args) == 0
    assert calls[-1][:2] == ("POST", "/api/env/competitions/current/sessions")
    args.week = None
    taskcli._start(args)
    assert calls[-1][:2] == ("POST", "/api/env/sessions")
    assert taskcli._week(None) == 0
    out = capsys.readouterr().out
    assert "terminal/retry_storm" in out and "you: #2 Bots" in out
