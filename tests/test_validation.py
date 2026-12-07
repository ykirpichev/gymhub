"""RFC 001 M4: the go/no-go report (gymhub/metrics.py) and the pilot's task feedback (gymhub/envtasks/feedback.py)."""

import sys

import pytest

from gymhub import metrics
from tests.test_board_auth import H, board, client, sign_in  # noqa: F401  (fixture)

pytestmark = [pytest.mark.workers_only, pytest.mark.skipif(sys.version_info < (3, 11), reason="tomllib is Python 3.11+")]


def _summary(**values):
    return {"signups": 0, "active_30d": 0, "weekly_returners": 0, "paying": None, **values}


def test_each_target_against_the_window():
    plan = {"started": "20261201", "weeks": 6}
    # Day 21 of 42: half the window, so half of each target is the pace.
    report = metrics.go_no_go(_summary(signups=60, active_30d=10, weekly_returners=15, paying=2), plan, on="20261221")
    status = {row["name"]: (row["status"], row["pace"]) for row in report["rows"]}
    assert status == {"signups": ("on_track", 50.0), "active_30d": ("behind", 15.0),
                      "weekly_returners": ("met", 7.5), "paying": ("behind", 2.5)}  # 2 < 2.5
    assert report["verdict"] == "in_progress" and report["days_elapsed"] == 21 and report["days_left"] == 21
    assert "| sign-ups | 60 | 100 | 50.0 | on track |" in report["text"]

    over = metrics.go_no_go(_summary(signups=150, active_30d=40, weekly_returners=20, paying=3), plan, on="20270201")
    assert over["verdict"] == "no_go" and over["days_left"] == 0
    done = metrics.go_no_go(_summary(signups=150, active_30d=40, weekly_returners=20, paying=5), plan, on="20261215")
    assert done["verdict"] == "go"
    unknown = metrics.go_no_go(_summary(), {}, on="20261215")
    assert unknown["verdict"] == "in_progress" and unknown["started"] is None
    assert {row["name"]: row["status"] for row in unknown["rows"]}["paying"] == "unknown"
    assert "Window not started" in unknown["text"]


def test_the_admin_sets_the_window_and_the_paying_count(board):
    owner = client(board)
    sign_in(owner, "owner")
    owner.put("/api/admin/settings", json={"allowed_domains": ["example.com"]}, headers=H)
    ann = client(board)
    sign_in(ann, "ann")
    assert ann.put("/api/admin/validation", json={"paying": 1}, headers=H).status_code == 403
    assert owner.put("/api/admin/validation", json={"started": "2026-12-01"}, headers=H).status_code == 422
    assert owner.put("/api/admin/validation", json={"weeks": 99}, headers=H).status_code == 400
    saved = owner.put("/api/admin/validation", json={"started": "20261201", "weeks": 6, "paying": 2}, headers=H)
    assert saved.status_code == 200 and saved.json()["paying"] == 2
    report = owner.get("/api/admin/metrics").json()
    assert report["summary"]["paying"] == 2
    validation = report["validation"]
    assert validation["started"] == "20261201" and [r["name"] for r in validation["rows"]] == list(metrics.TARGETS)
    assert "pilot_feedback" not in report  # environment tasks off on this board
