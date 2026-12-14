"""ML 100 weekly rotation and private, submission-based credit."""

import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from gymhub.board import ml_weekly
from gymhub.store import problem_id
from tests.test_board_auth import board  # noqa: F401
from tests.test_gym_access import UIDS, _gym, people  # noqa: F401

START = datetime(2026, 12, 7, tzinfo=timezone.utc).timestamp()
WEEK = 7 * 86400
URL = "/api/ml100/weekly"


def test_rotation():
    repo = Path(__file__).resolve().parents[1]
    syllabus = (repo / "gymhub/board/static/ml100.js").read_text().split("const recall")[0]
    seen = set()
    for index, case in enumerate(ml_weekly.ROTATION):
        start = START + index * WEEK
        assert ml_weekly.edition(start)[1] == ml_weekly.edition(start + WEEK - 0.1)[1] == case
        for key in (*case.checks, case.code):
            gym, slug = key.split("/")
            exercise = json.loads((repo / "gyms" / gym / "problems" / slug / "problem.json").read_text())
            assert slug in syllabus and key not in seen
            assert exercise["kind"] in ({"code"} if key == case.code else {"choice", "answer", "match", "fill"})
            seen.add(key)
    assert ml_weekly.edition(START + len(ml_weekly.ROTATION) * WEEK)[1] == ml_weekly.ROTATION[0]


def test_weekly_results(board, people, monkeypatch):
    monkeypatch.setattr(board, "now", lambda: START + WEEK)
    _gym(board, "pytorch-numpy", visibility="public")
    client = people["ann"]
    assert client.get(URL).json()["previous"] == "2026-12-07"
    for week in ("2026-12-08", "2026-12-21", "2026-11-30", "invalid", "20261207", ""):
        assert client.get(URL, params={"week": week}).status_code == 404
    archive = URL + "?week=2026-12-07"
    old = client.get(archive).json()
    assert not old["active"]
    keys = [s["key"] for s in old["steps"]]

    def put(name, task, *, user="ann", action="answer", when=START, status="done", ok=True):
        board.store.set("jobs", name, {
            "uid": UIDS[user], "problem": problem_id(*keys[task].split("/")), "action": action,
            "created_at": when, "finished_at": when + 10, "status": status, "ok": ok, "code": "private",
        })

    def results(user="ann"):
        data = people[user].get(archive).json()
        assert "private" not in str(data)
        return [s["status"] for s in data["steps"]]

    put("old", 0, when=START - 0.1)
    put("future", 0, when=START + WEEK)
    put("other", 0, user="bob")
    put("wrong", 1, ok=False)
    put("wrong-kind", 2)
    put("scratch", 2, action="run")
    put("error", 2, action="test", status="error", ok=False)
    assert results() == ["open", "retry", "open"]
    assert results("owner") == ["open"] * 3
    assert results("bob") == ["passed", "open", "open"]
    put("first", 0)
    put("second", 1)
    put("third", 2, action="test", when=START + WEEK - 1, status="running", ok=False)
    assert results() == ["passed", "passed", "pending"]
    put("third", 2, action="test", when=START + WEEK - 1)
    put("later", 0, when=START + 60, ok=False)
    assert results() == ["passed"] * 3
    _gym(board, "pytorch-numpy", visibility="private")
    assert people["bob"].get(archive).json()["steps"] == [{"status": "unavailable"}] * 3
