"""Private feedback never enters the public content queue."""

from gymhub import accounts
from gymhub.board import learner_reports
from tests.test_board_auth import H, board, client, sign_in  # noqa: F401

MINE = "/api/learner-reports"
ADMIN = "/api/admin/learner-reports"
REPORT = {"activity": "gym/flash-attention/shard_merge", "version": "abc123", "category": "too_hard"}


def people(board):
    board.store.set("settings", "auth", {"allowed_domains": ["example.com"]})
    admin, ann, eve = client(board), client(board), client(board)
    for c, name in zip([admin, ann, eve], ["owner", "ann", "eve"]):
        assert sign_in(c, name).status_code == 200
    return admin, ann, eve


def test_private_receipts_survive_retirement_and_resolution(board):
    admin, ann, eve = people(board)
    data = dict(REPORT, note="Add a smaller example")
    receipt = ann.post(MINE, headers=H, json=data).json()
    key = receipt["id"]
    assert receipt["status"] == "open" and "uid" not in receipt
    assert ann.get(MINE).json() == [receipt] == admin.get(ADMIN).json()
    assert eve.get(MINE).json() == [] == admin.get(MINE).json()
    assert eve.get(ADMIN).status_code == 403
    result = {"resolution": "Added a two-token example"}
    path = f"{ADMIN}/{key}"
    assert eve.post(path, headers=H, json=result).status_code == 403
    assert admin.post(path, headers=H, json={"resolution": " "}).status_code == 400
    assert admin.post(path, headers=H, json=result).status_code == 200
    assert admin.post(path, headers=H, json=result).status_code == 409
    assert admin.get(ADMIN).json() == []
    old = ann.post(MINE, headers=H, json=data).json()
    assert old["id"] == key and old["version"] == "abc123" and old["status"] == "resolved"
    assert old["resolution"] == result["resolution"]
    assert ann.post(MINE, headers=H, json=dict(data, version="fac")).json()["id"] != key
    uid = board.store.get("learner_reports", key)["uid"]
    assert key in accounts.export(board.store, uid)["learner_reports"]
    assert board.store.where("content_feedback", "uid", uid) == []


def test_validation_and_retry_at_limit(board, monkeypatch):
    _, ann, eve = people(board)
    monkeypatch.setattr(learner_reports, "DAILY", 1)
    for bad in ({"note": "x"*2001}, {"code": "secret"}, {"activity": "plan/my goal"}, {"category": "other"}):
        assert ann.post(MINE, headers=H, json=REPORT | bad).status_code == 422
    data = dict(REPORT, activity="plan/123/2")
    response = ann.post(MINE, headers=H, json=data)
    assert response.status_code == 200
    assert ann.post(MINE, headers=H, json=data).json() == response.json()
    assert ann.post(MINE, headers=H, json=REPORT).status_code == 429
    assert eve.post(MINE, headers=H, json=data).json()["id"] != response.json()["id"]


def test_revision_ignores_workspace_and_tracks_content():
    version = learner_reports.version
    p = {"statement": "Predict", "current": {"python": "secret"}}
    assert version({}, p) == version({}, dict(p, current={}))
    for key in ("statement", "editorial", "tests_hash"):
        assert version({}, p) != version({}, p | {key: "updated"})
