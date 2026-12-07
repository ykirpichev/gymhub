"""First-party product metrics and the admin dashboard (gymhub/metrics.py)."""

import pytest

from gymhub import jobqueue, metrics
from tests.test_board_auth import H, board, client, sign_in  # noqa: F401  (fixture)
from tests.test_poll_cost import CountingStore


@pytest.fixture(autouse=True)
def _fresh_metrics(monkeypatch):
    monkeypatch.setattr(metrics, "activity", metrics.Activity())
    metrics._cache.clear()
    yield
    metrics._cache.clear()


def _open(board):
    owner = client(board)
    sign_in(owner, "owner")
    owner.put("/api/admin/settings", json={"open_signup": True}, headers=H)
    return owner


def _report(owner):
    metrics._cache.clear()
    reply = owner.get("/api/admin/metrics")
    assert reply.status_code == 200, reply.text
    return reply.json()


def _pass(board, who_uid, gym="algo", slug="p", lang="python"):
    jobqueue.record_solve(board.store, {"uid": who_uid, "gym": gym, "slug": slug, "lang": lang, "tests_hash": "h", "id": "j"})


def test_signups_and_the_waitlist_are_counted_but_admins_are_not(board):
    owner = _open(board)
    ann = client(board)
    assert sign_in(ann, "ann").status_code == 200
    owner.put("/api/admin/settings", json={"open_signup": True, "approve_signups": True}, headers=H)
    assert sign_in(client(board), "eve").status_code == 403  # waits
    report = _report(owner)
    assert report["summary"]["signups"] == 2 and report["summary"]["waitlist"] == 1
    today = report["daily"][-1]
    assert today["day"] == metrics.today() and today["signups"] == 2 and today["waitlisted"] == 1
    owner.post("/api/admin/users/g_4", json={"status": "active"}, headers=H)
    assert _report(owner)["daily"][-1]["let_in"] == 1
    assert report["targets"] == {"signups": 100, "active_30d": 30, "weekly_returners": 15, "paying": 5}


def test_only_members_count_as_active_and_only_once_a_day(board):
    owner = _open(board)
    ann = client(board)
    sign_in(ann, "ann")
    for _ in range(3):
        assert ann.get("/api/me").status_code == 200
        owner.get("/api/me")
    metrics.activity.flush(board.store)
    doc = board.store.get(metrics.ACTIVE, metrics.today())
    assert len(doc["ids"]) == 1 and "g_2" not in doc["ids"][0]  # a pseudonym, not the uid
    assert doc["expire_at"]
    counter = CountingStore(board.store)
    metrics.activity.seen("g_2")  # already counted today: nothing to write
    metrics.activity.flush(counter)
    assert counter.writes == 0
    summary = _report(owner)["summary"]
    assert summary["dau"] == summary["wau"] == summary["active_30d"] == 1


def test_weekly_returners_were_active_this_week_and_last(board):
    owner = _open(board)
    store = board.store
    store.set(metrics.ACTIVE, metrics._day(2), {"day": metrics._day(2), "ids": ["a", "b", "c"]})
    store.set(metrics.ACTIVE, metrics._day(9), {"day": metrics._day(9), "ids": ["a", "b", "z"]})
    store.set(metrics.ACTIVE, metrics._day(20), {"day": metrics._day(20), "ids": ["c"]})
    report = _report(owner)
    assert report["summary"]["weekly_returners"] == 2 and report["summary"]["wau"] == 3
    assert report["summary"]["active_30d"] == 4
    assert report["weeks"][0]["returners"] == 2 and report["weeks"][1]["active"] == 3


def test_first_pass_activates_and_each_task_completes_once(board):
    owner = _open(board)
    sign_in(client(board), "ann")
    _pass(board, "g_2")
    _pass(board, "g_2")  # again: not a new completion
    _pass(board, "g_2", slug="q")
    _pass(board, "g_1")  # the admin
    report = _report(owner)
    summary = report["summary"]
    assert summary["activations"] == 1 and summary["completions"] == 2
    assert report["gyms"] == [{"gym": "algo", "all": 2, "last_30d": 2}]
    assert {row["task"] for row in report["tasks"]} == {"algo/p", "algo/q"}
    assert board.store.get("users", "g_2")["activated_at"]


def test_someone_who_solved_before_metrics_is_not_activated_again(board):
    owner = _open(board)
    sign_in(client(board), "ann")
    board.store.set("solves", "g_2__algo__old__python", {"uid": "g_2", "gym": "algo", "slug": "old", "lang": "python"})
    _pass(board, "g_2")
    summary = _report(owner)["summary"]
    assert summary["activations"] == 0 and summary["completions"] == 1


def test_a_right_answer_counts(board):
    owner = _open(board)
    board.store.set("problems", "algo__cap", {"gym": "algo", "slug": "cap", "title": "Capital", "kind": "answer", "order": 1,
                                              "tests_hash": "t"})
    board.store.set("answer_keys", "algo__cap", {"key": {"answers": ["Paris"]}})
    ann = client(board)
    sign_in(ann, "ann")
    reply = ann.post("/api/gyms/algo/problems/cap/answer", json={"response": "Paris"}, headers=H)
    assert reply.status_code == 200 and reply.json()["ok"], reply.text
    summary = _report(owner)["summary"]
    assert summary["completions"] == 1 and summary["activations"] == 1


def test_only_admins_see_the_dashboard_and_it_reads_little(board, monkeypatch):
    owner = _open(board)
    ann = client(board)
    sign_in(ann, "ann")
    assert ann.get("/api/admin/metrics").status_code == 403
    _report(owner)
    counter = CountingStore(board.store)
    monkeypatch.setattr(board, "store", counter)
    metrics._cache.clear()
    assert owner.get("/api/admin/metrics").status_code == 200
    first = counter.reads
    assert first < 200
    owner.get("/api/admin/metrics")
    assert counter.reads - first <= 3  # cached: only the signed-in check reads, if anything


def test_old_activity_markers_are_deleted(board):
    store = board.store
    old = metrics._day(metrics.ACTIVE_DAYS + 1)
    store.set(metrics.ACTIVE, old, {"day": old, "ids": ["x"]})
    metrics.activity.seen("g_2")
    metrics.activity.flush(store)
    assert store.get(metrics.ACTIVE, old) is None
    assert "metrics_active" in __import__("gymhub.store", fromlist=["EXPIRING"]).EXPIRING


def test_the_privacy_page_says_what_is_counted(board):
    text = client(board).get("/privacy").text
    assert "pseudonymous" in text and "70 days" in text and "third-party analytics" in text
