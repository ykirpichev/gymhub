"""Community solution access, immutable previews, and withdrawal."""

import pytest

from gymhub import accounts, jobqueue
from tests.test_board_auth import H, board, client  # noqa: F401
from tests.test_gym_access import UIDS, _gym, people  # noqa: F401

URL = "/api/ml100/solutions/pytorch-numpy/p"
PID = "pytorch-numpy__p"


@pytest.fixture
def course(board, people):
    _gym(board, "pytorch-numpy", owner_uid=UIDS["owner"], visibility="public")
    board.store.set("problems", PID, {"tests_hash": "v1"}, merge=True)
    return people


def submit(board, name, job_id, **changes):
    job = {"gym": "pytorch-numpy", "slug": "p", "problem": PID, "action": "test", "status": "done",
           "lang": "python", "code": "return " + repr(job_id), "ok": True, "tests_hash": "v1",
           "output": "private output", "uid": UIDS[name], "created_by": name + "@example.com", **changes}
    board.store.set("jobs", job_id, job)
    jobqueue.record_solve(board.store, {**job, "id": job_id})


def test_private_by_default(board, course):
    ann, bob = course["ann"], course["bob"]
    assert client(board).get(URL).status_code in (401, 403)
    submit(board, "ann", "first")
    post = {"job": "first", "note": "Use a scatter add.", "code": "forged"}
    assert bob.post(URL, json=post, headers=H).status_code == 403
    assert ann.post(URL, json=post, headers=H).status_code == 200
    assert bob.get(URL).json() == {"passed": False, "candidate": None, "shared": False, "mine": None, "others": []}
    assert course["owner"].get(URL).json()["others"] == []
    submit(board, "bob", "bob-pass")
    assert bob.post(URL, json=post, headers=H).status_code == 409
    assert bob.delete(URL, headers=H).status_code == 200
    assert ann.get(URL).json()["others"] == []
    submit(board, "ann", "second")
    assert ann.post(URL, json=post, headers=H).status_code == 409
    response = bob.get(URL)
    assert "no-store" in response.headers["cache-control"]
    first, = response.json()["others"]
    publication = first.pop("publication")
    assert len(publication) == 32
    assert first == {"code": "return 'first'", "note": post["note"]}
    assert "ann@example.com" not in response.text and "private output" not in response.text
    assert ann.get(URL).json()["mine"]["latest"] is False
    assert ann.post(URL, json={**post, "job": "second"}, headers=H).status_code == 200
    second, = bob.get(URL).json()["others"]
    assert second.pop("publication") != publication
    assert second == {"code": "return 'second'", "note": post["note"]}
    assert len(accounts.export(board.store, UIDS["ann"])["ml_solutions"]) == 1
    assert ann.delete(URL, headers=H).status_code == 200
    assert not bob.get(URL).json()["others"]
    assert ann.get(URL).json()["candidate"]["job"] == "second"


def test_stale_private_and_deleted(board, course):
    ann, bob = course["ann"], course["bob"]
    submit(board, "ann", "one")
    assert ann.post(URL, json={"job": "one", "note": "Example"}, headers=H).status_code == 200
    board.store.set("problems", PID, {"tests_hash": "v2"}, merge=True)
    assert not ann.get(URL).json()["passed"]
    submit(board, "bob", "two", tests_hash="v2")
    assert not bob.get(URL).json()["others"]
    board.store.set("gyms", "pytorch-numpy", {"visibility": "private"}, merge=True)
    assert ann.get(URL).status_code == 404
    assert ann.get("/api/ml100/solutions").json() == [{"gym": "pytorch-numpy", "slug": "p", "note": "Example", "hidden": False}]
    assert bob.get("/api/ml100/solutions").json() == []
    assert ann.delete(URL, headers=H).status_code == 200
    board.store.set("gyms", "pytorch-numpy", {"visibility": "public"}, merge=True)
    assert bob.post(URL, json={"job": "two", "note": "Example"}, headers=H).status_code == 200
    accounts.delete(board.store, UIDS["bob"])
    assert not board.store.where("ml_solutions", "uid", UIDS["bob"])


@pytest.mark.parametrize("change", [{"action":"run"}, {"status":"queued"}, {"ok":False}, {"tests_hash":"old"}])
def test_grading_evidence_required(board, course, change):
    submit(board, "ann", "bad", **change)
    ann = course["ann"]
    assert not ann.get(URL).json()["passed"]
    assert ann.post(URL, json={"job":"bad", "note":"Example"}, headers=H).status_code == 403


QUEUE = "/api/ml100/solutions/reports"


@pytest.fixture
def published(board, course):
    for person in ("ann", "bob", "eve"):
        submit(board, person, person + "-pass")
    assert course["ann"].post(URL, json={"job":"ann-pass", "note":"First approach"}, headers=H).is_success
    return course["bob"].get(URL).json()["others"][0]["publication"]


def test_report_privacy_access_and_dismiss(board, course, published):
    body = {"publication": published, "reason": "personal"}
    ann, bob, admin = course["ann"], course["bob"], course["owner"]
    review = QUEUE + "/" + published
    assert ann.post(URL + "/report", json=body, headers=H).status_code == 404
    assert admin.post(URL + "/report", json=body, headers=H).status_code == 403  # admin hasn't passed
    assert bob.post(URL + "/report", json={**body, "reason":"unknown"}, headers=H).status_code == 400
    assert admin.get(review + "/review").status_code == 409
    for _ in range(2):
        assert bob.post(URL + "/report", json=body, headers=H).is_success
    assert not bob.get(URL).json()["others"]
    assert course["eve"].get(URL).json()["others"]
    submit(board, "ann", "resubmitted", code="return 'ann-pass'")
    assert ann.post(URL, json={"job":"resubmitted", "note":" First approach "}, headers=H).is_success
    assert not bob.get(URL).json()["others"]
    assert course["eve"].get(URL).json()["others"][0]["publication"] == published
    assert bob.get(QUEUE).status_code == 403
    assert ann.get(review + "/review").status_code == 403
    assert bob.post(review + "/resolve", json={"action":"hide"}, headers=H).status_code == 403
    result = admin.get(QUEUE)
    assert "no-store" in result.headers["cache-control"]
    row, = result.json()
    assert row["count"] == 1 and row["publication"] == published
    assert set(row) == {"publication", "gym", "slug", "reasons", "count", "first_at"}
    assert admin.get(review + "/review").json() == {
        "available": True, "code": "return 'ann-pass'", "note": "First approach",
    }
    assert admin.post(review + "/resolve", json={"action":"dismiss"}, headers=H).is_success
    assert admin.get(QUEUE).json() == []
    assert admin.get(review + "/review").status_code == 409
    assert bob.post(URL + "/report", json=body, headers=H).is_success
    assert admin.get(QUEUE).json() == []
    assert not bob.get(URL).json()["others"] and course["eve"].get(URL).json()["others"]
    reports = accounts.export(board.store, UIDS["bob"])["ml_solution_reports"]
    assert len(reports) == 1 and "ann-pass" not in str(reports)
    accounts.delete(board.store, UIDS["bob"])
    assert not board.store.where("ml_solution_reports", "uid", UIDS["bob"])


def test_hiding_reported_version_keeps_grade_and_submission(board, course, published):
    ann, admin = course["ann"], course["owner"]
    for person in ("bob", "eve"):
        assert course[person].post(URL + "/report", headers=H,
                                   json={"publication": published, "reason": "spam"}).is_success
    assert admin.get(QUEUE).json()[0]["count"] == 2
    assert admin.post(QUEUE + "/" + published + "/resolve", json={"action":"hide"}, headers=H).is_success
    assert admin.get(QUEUE).json() == []
    mine = ann.get(URL).json()
    assert mine["passed"] and mine["mine"]["hidden"] and mine["candidate"]["job"] == "ann-pass"
    assert ann.post(URL, json={"job":"ann-pass", "note":"First approach"}, headers=H).status_code == 409
    submit(board, "owner", "owner-pass")
    assert not admin.get(URL).json()["others"]
    assert ann.delete(URL, headers=H).is_success
    assert not ann.get(URL).json()["shared"]


@pytest.mark.parametrize("change", ["replace", "withdraw", "private", "regrade"])
def test_reports_cannot_follow_a_replacement_or_expose_private_code(board, course, published, change):
    admin, ann, bob = course["owner"], course["ann"], course["bob"]
    body = {"publication": published, "reason": "other"}
    assert bob.post(URL + "/report", json=body, headers=H).is_success
    if change == "replace":
        assert ann.post(URL, json={"job":"ann-pass", "note":"Second approach"}, headers=H).is_success
    elif change == "withdraw":
        assert ann.delete(URL, headers=H).is_success
    elif change == "private":
        board.store.set("gyms", "pytorch-numpy", {"visibility":"private"}, merge=True)
    else:
        board.store.set("problems", PID, {"tests_hash":"changed"}, merge=True)
    review = QUEUE + "/" + published
    assert admin.get(review + "/review").json() == {"available": False}
    assert admin.post(review + "/resolve", json={"action":"hide"}, headers=H).status_code == 409
    assert admin.post(review + "/resolve", json={"action":"dismiss"}, headers=H).is_success
    if change == "replace":
        assert bob.get(URL).json()["others"][0]["note"] == "Second approach"
        assert bob.post(URL + "/report", json=body, headers=H).status_code == 404
