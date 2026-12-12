"""RFC 001 M4: the pilot's answers after each task and the call list (gymhub/envtasks/feedback.py)."""

import sys

import pytest

from gymhub import metrics
from tests.test_board_auth import H, board, client, sign_in  # noqa: F401  (fixture)
from tests.test_envtasks_sessions import _env_tasks_on, _host, _setup, _submit, _workspace  # noqa: F401  (fixture)

pytestmark = [pytest.mark.workers_only, pytest.mark.skipif(sys.version_info < (3, 11), reason="tomllib is Python 3.11+")]


def test_pilot_feedback_once_per_scored_attempt_and_the_call_list(board, tmp_path):
    _gym, owner, ann, eve = _setup(board, tmp_path)
    session = ann.post("/api/env/sessions", json={"gym": "systems", "slug": "fix_rate_limiter"}, headers=H).json()["session"]
    sid = session["session_id"]
    answers = {"realistic": 4, "size": "right", "verdict_matched": "yes", "again": "yes", "would_pay": "maybe",
               "comment": "felt like on-call", "learned": "Check the clock first", "interview": True}
    early = ann.post(f"/api/env/sessions/{sid}/feedback", json=answers, headers=H)
    assert early.status_code == 409  # submit first
    host = _host(board, owner)
    _submit(ann, sid, _workspace({"a.py": b"x"}))
    job = host.post("/v1/worker/lease", json={"gyms": []}).json()["job"]
    host.post(f"/v1/worker/jobs/{job['id']}/complete", json={"final": {"status": "done", "ok": True, "output": "",
              "result": {"status": "passed", "reward": 1, "components": {}}}, "lease_id": job["lease_id"]})

    assert ann.post(f"/api/env/sessions/{sid}/feedback", json={**answers, "realistic": 9}, headers=H).status_code == 400
    assert ann.post(f"/api/env/sessions/{sid}/feedback", json={**answers, "size": "huge"}, headers=H).status_code == 400
    assert eve.post(f"/api/env/sessions/{sid}/feedback", json=answers, headers=H).status_code == 404
    assert owner.post(f"/api/env/sessions/{sid}/feedback", json=answers, headers=H).status_code == 404  # admins read, not answer
    assert ann.post(f"/api/env/sessions/{sid}/feedback", json=answers, headers=H).status_code == 200
    assert ann.get(f"/api/env/sessions/{sid}", headers=H).json()["session"]["feedback_given"] is True

    pilot = owner.get("/api/env/admin/pilot", headers=H).json()["feedback"]
    (row,) = pilot["tasks"]
    assert row["task"] == "systems/fix_rate_limiter" and row["realistic"] == 4 and row["again"] == 1.0
    assert row["size"]["right"] == 1 and row["would_pay"]["maybe"] == 1
    assert pilot["comments"][0]["comment"] == "felt like on-call"
    assert pilot["comments"][0]["learned"] == "Check the clock first"
    (call,) = pilot["interviews"]
    assert call["email"] == "ann@example.com" and call["contacted"] is False
    assert ann.get("/api/env/admin/pilot", headers=H).status_code == 403
    assert owner.post(f"/api/env/admin/interviews/{call['uid']}", json={"contacted": True}, headers=H).status_code == 200
    assert owner.get("/api/env/admin/pilot", headers=H).json()["feedback"]["interviews"][0]["contacted"] is True
    metrics._cache.clear()
    summary = owner.get("/api/admin/metrics").json()["pilot_feedback"]
    assert summary == {"answers": 1, "people": 1, "again": 1.0, "would_pay": {"yes": 0, "maybe": 1, "no": 0}, "interviews": 1}
