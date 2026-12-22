"""Private feedback never enters the public content queue."""

from itertools import count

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


def test_only_author_can_verify_or_reopen_the_current_reply(board, monkeypatch):
    admin, ann, eve = people(board)
    clock = count(10, 10)
    monkeypatch.setattr(learner_reports, "now", lambda: next(clock))
    key = ann.post(MINE, headers=H, json=REPORT).json()["id"]
    receipt, inbox = f"{MINE}/{key}", f"{ADMIN}/{key}"
    verify = {"action": "verify", "checked_version": "abcd", "receipt_revision": 0}
    reopen = {"action": "reopen", "note": "  Still unclear  ", "receipt_revision": 0}
    for payload in [verify, reopen]:
        assert ann.post(receipt, headers=H, json=payload).status_code == 409
    reply = {"resolution": "Try the new example"}
    first = admin.post(inbox, headers=H, json=reply).json()
    assert first["receipt_revision"] == 1
    for payload in [verify, reopen]:
        payload.update(receipt_revision=1)
        for other in [admin, eve]:
            assert other.post(receipt, headers=H, json=payload).status_code == 404
    assert ann.get(MINE).json() == [first]
    assert eve.get(MINE).json() == []

    confirmed = ann.post(receipt, headers=H, json=verify).json()
    assert confirmed["status"] == "verified" and confirmed["checked_version"] == "abcd"
    assert confirmed["version"] == REPORT["version"]
    assert confirmed["verified_at"] == confirmed["first_verified_at"] > first["resolved_at"]
    assert ann.post(receipt, headers=H, json=reopen).status_code == 409
    back = ann.post(receipt, headers=H, json=dict(reopen, receipt_revision=2)).json()
    assert back["status"] == "open" and back["reopen_count"] == 1
    assert "verified_at" not in back and "checked_version" not in back
    assert back["reopen_note"] == "Still unclear" and back["resolution"] == reply["resolution"]
    assert admin.get(ADMIN).json() == [back] and "uid" not in back

    # A stale admin form cannot resolve a new round. An old confirm button cannot verify it.
    assert admin.post(inbox, headers=H, json=reply).status_code == 409
    second = admin.post(inbox, headers=H, json={"resolution": "Revised", "receipt_revision": 3}).json()
    assert second["status"] == "resolved" and second["receipt_revision"] == 4
    assert ann.post(receipt, headers=H, json=verify).status_code == 409
    latest = ann.post(receipt, headers=H, json=dict(verify, receipt_revision=4)).json()
    assert latest["first_verified_at"] == confirmed["first_verified_at"] < latest["verified_at"]
    assert admin.get(ADMIN).json() == []
    assert ann.post(MINE, headers=H, json=REPORT).json() == latest
    assert admin.get(ADMIN + "/outcomes").json() == {
        "reports": 1, "ever_resolved": 1, "reopened": 1, "reopen_rate": 1,
        "currently_verified": 1, "ever_verified": 1,
        "median_seconds_to_first_verification": confirmed["first_verified_at"] - first["created_at"],
    }


def test_review_legacy_resolution_and_validate_fields(board):
    admin, ann, _ = people(board)
    key = ann.post(MINE, headers=H, json=REPORT).json()["id"]
    path = f"{MINE}/{key}"
    board.store.transact("learner_reports", key, lambda doc: dict(
        doc, status="resolved", resolution="Check again", resolved_at=123))
    body = {"action": "reopen", "receipt_revision": 0}
    for extra in [{"note": "a" * 1001}, {"uid": "other"}, {"receipt_revision": False},
                  {"action": "verify"}, {"action": "verify", "checked_version": "user-data"}]:
        assert ann.post(path, headers=H, json=body | extra).status_code == 422
    reopened = ann.post(path, headers=H, json=body).json()
    assert reopened["status"] == "open" and reopened["receipt_revision"] == 1
    assert admin.get(ADMIN).json() == [reopened]


def test_outcomes_count_distinct_recent_reports_and_hide_private_details(board):
    admin, ann, eve = people(board)
    path = ADMIN + "/outcomes"
    for other in (ann, eve):
        assert other.get(path).status_code == 403
    assert admin.get(path).json()["reopen_rate"] is None
    for i in range(101):
        doc = dict(created_at=i, status="open", uid="private", note="sensitive")
        if i == 0:
            doc.update(status="verified", resolved_at=1, first_verified_at=2)  # Outside the latest 100.
        if i == 1:
            doc.update(resolved_at=10, first_verified_at=12, reopen_count=3)
        if i == 2:
            doc.update(status="resolved", resolved_at=14)
        board.store.set("learner_reports", str(i), doc)
    assert admin.get(path).json() == {
        "reports": 100, "ever_resolved": 2, "reopened": 1, "reopen_rate": 0.5,
        "currently_verified": 0, "ever_verified": 1, "median_seconds_to_first_verification": 11,
    }
