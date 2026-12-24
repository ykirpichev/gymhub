"""Anonymous access is a public view of repo content, never a new member."""
import json

import pytest

from gymhub.gymversions import version_id
from gymhub.store import now, problem_id
from tests.test_board_auth import H, board, client  # noqa: F401


def guest_course(store, gym="basics", **overrides):
    doc = {"source": "bundle", "version": 1, "bundle": {"sha": "a" * 64}, "visibility": "public",
           "updated_at": now(), "title": "Python basics", "owner_email": "private@example.com", **overrides}
    store.set("gyms", gym, doc)
    store.set("gym_versions", version_id(gym, 1), {"source": "repo", "status": "published", "sha": "a" * 64})
    examples = {"version": 1, "params": ["x"], "atol": 0, "rtol": 0,
                "cases": [{"name": "double two", "args": [2], "expected": 4}]}
    steps = [
        {"slug": "intro", "title": "An introduction", "kind": "lesson"},
        {"slug": "double", "title": "Double a number", "kind": "code", "examples": json.dumps(examples),
         "starters": {"python": "def solve(x):\n    pass", "cpp": "excluded"}, "hints": ["Try multiplication."]},
        {"slug": "review", "title": "Review", "kind": "checklist", "items": ["Check the result", "Review your code"]},
        {"slug": "essay", "kind": "essay"}, {"slug": "task", "kind": "env"}, {"slug": "private", "kind": "answer"},
        {"slug": "wrong-version", "kind": "lesson", "version": 2},
        {"slug": "no-cases", "kind": "code", "starters": {"python": "pass"}, "examples": '{"cases":[]}'},
    ]
    for i, item in enumerate(steps):
        store.set("problems", problem_id(gym, item["slug"]), {"gym": gym, "version": 1, "order": i,
                  "statement": "Use a **function**.", "editorial": "excluded", "answer": "excluded", **item})


def test_guest_reads_public_content_only(board):
    guest_course(board.store)
    c = client(board)
    assert c.get("/guest").status_code == 200
    url = "/api/guest/courses"
    reply = c.get(url)
    assert "private@example.com" not in reply.text and "excluded" not in reply.text
    [course] = reply.json()["courses"]
    assert [step["slug"] for step in course["steps"]] == ["intro", "double", "review"]
    for step in course["steps"]:
        response = c.get(url + "/basics/" + step["slug"])
        assert response.status_code == 200 and "excluded" not in response.text
        if step["kind"] == "code":
            assert response.json()["starter"].startswith("def solve")
    for name in ["essay", "task", "no-cases", "private", "wrong-version"]:
        assert c.get(url + "/basics/" + name).status_code == 404
    assert not c.cookies
    for path in ["/api/me", "/api/home", "/api/gyms/basics/problems/double"]:
        assert c.get(path).status_code == 401
    for path in ["/api/jobs", "/api/gyms/basics/problems/double/answer", "/api/plans/generate"]:
        assert c.post(path, headers=H, json={}).status_code in (401, 403)
    board.store.set("gyms", "basics", {"visibility": "private"}, merge=True)
    assert not c.get(url).json()["courses"]
    assert c.get(url + "/basics/intro").status_code == 404


@pytest.mark.parametrize("settings", [{"visibility": v} for v in ("private", "shared", "unlisted")] +
                         [{"hidden": True}, {"source": "machine"}, {"version": 2}, {"bundle": {"sha": "changed"}}])
def test_guest_cannot_open_unpublished_content(board, settings):
    guest_course(board.store, **settings)
    c = client(board)
    assert not c.get("/api/guest/courses").json()["courses"]
    assert c.get("/api/guest/courses/basics/intro").status_code == 404


def test_public_community_gym_still_requires_membership(board):
    guest_course(board.store)
    board.store.set("gym_versions", version_id("basics", 1), {"source": "editor"}, merge=True)
    assert client(board).get("/api/guest/courses/basics/intro").status_code == 404


def test_empty_legacy_guest_index_never_scans_or_serves_other_versions(board, monkeypatch):
    from gymhub.board import gyms
    from tests.test_poll_cost import _counting

    guest_course(board.store)
    monkeypatch.setattr(gyms, "_GUEST_INDEX", {"basics": {"sha": "a" * 64, "steps": []}})
    counter = _counting(board, monkeypatch)
    guest = client(board)
    assert guest.get("/api/guest/courses").json() == {"courses": []}
    assert guest.get("/api/guest/courses/basics/intro").status_code == 404
    assert counter.reads == 6  # two marker reads around the scan, then one warm marker lookup
    guest_course(board.store, version=2, bundle={"sha": "b" * 64})
    assert guest.get("/api/guest/courses").json() == {"courses": []}


def test_read_only_guest_index_invalidates_across_instances_and_during_build(board, monkeypatch):
    from gymhub import catalog
    from tests.test_poll_cost import _counting

    guest_course(board.store)
    other = catalog.Watched(board.store.inner)
    path = "/api/guest/courses"
    c = client(board)
    expected = c.get(path).json()
    assert expected["courses"]
    monkeypatch.setattr(board, "store", other)
    counter = _counting(board, monkeypatch)
    assert c.get(path).json() == expected
    cold = counter.reads
    assert c.get(path).json() == expected
    assert counter.reads == cold + 1  # this instance reuses its own snapshot
    assert c.get(path + "/basics/intro").status_code == 200
    assert counter.reads <= cold + 5
    writer = catalog.Watched(other.inner)
    writer.set("gyms", "basics", {"hidden": True}, merge=True)
    assert c.get(path).json() == {"courses": []}
    assert c.get(path + "/basics/intro").status_code == 404
    writer.set("gyms", "basics", {"hidden": False}, merge=True)
    recent = counter.recent

    def race(*args):
        rows = recent(*args)
        monkeypatch.setattr(counter, "recent", recent)
        writer.set("gyms", "basics", {"visibility": "private"}, merge=True)
        return rows

    monkeypatch.setattr(counter, "recent", race)
    assert c.get(path).json() == {"courses": []}
    writer.set("gyms", "basics", {"visibility": "public", "title": "Updated"}, merge=True)
    assert c.get(path).json()["courses"][0]["title"] == "Updated"
    writer.delete("gyms", "basics")
    assert c.get(path).json() == {"courses": []}


def test_guest_views_share_one_scan_and_never_initialize_a_missing_marker(board, monkeypatch):
    from tests.test_poll_cost import _counting

    guest_course(board.store)
    guest = client(board)
    counter = _counting(board, monkeypatch)
    before = board.fuse.pending["writes"]
    assert guest.get("/gyms").status_code == 200
    monkeypatch.setattr(counter, "recent", lambda *_: pytest.fail("already scanned published courses"))
    assert guest.get("/api/guest/courses").json()["courses"]
    assert board.fuse.pending["writes"] == before
    monkeypatch.delattr(counter, "recent")
    board.store.delete("board_cache", "guest")
    before = board.fuse.pending["writes"]
    assert guest.get("/api/guest/courses").json()["courses"]
    assert board.store.get("board_cache", "guest") is None
    assert board.fuse.pending["writes"] == before


@pytest.mark.parametrize("paused", [False, True])
def test_guest_routes_use_no_writes_even_with_a_member_cookie(board, monkeypatch, paused):
    from gymhub import guard
    from tests.test_guard import _member

    owner, member = _member(board)
    guest_course(board.store)
    quiz = {"gym": "basics", "slug": "pick", "kind": "choice", "version": 1}
    board.store.set("problems", "basics__pick", {**quiz, "order": 10, "title": "Pick",
                    "choices": [{"id": "a", "text": "One"}, {"id": "b", "text": "Two"}]})
    board.store.set("answer_keys", "basics__pick", {**quiz, "key": {"correct": ["a"]}})
    if paused:
        monkeypatch.setenv("GYMHUB_DAILY_WRITES", "1")
        board.fuse.flush()
        assert board.fuse.guest_write_pause()
    guest = client(board)
    before = board.fuse.pending.copy()
    if paused:
        assert guest.get("/").url.path == "/guest"
        assert 'href="/guest"' in guest.get("/?signin=1").text
    check = "/api/guest/courses/basics/pick/check"
    for visitor in (guest, member):
        for path in ("/guest", "/guest/", "/gyms", "/gyms/basics", "/gyms/basics/intro", "/papers",
                     "/static/app.js", "/static/guest.css", "/browser/compare.py", "/browser/examples.py",
                     "/api/guest/courses", "/api/guest/courses/search", "/api/guest/courses/access?activity=basics/intro",
                     "/api/guest/courses/basics/double", "/api/guest/papers", "/api/guest/paper-practice"):
            response = visitor.get(path)
            assert response.status_code == 200, path
            if path in ("/guest", "/gyms/basics"):
                assert ("Guest practice is open" in response.text) == paused
        paper = visitor.get("/api/guest/papers").json()["papers"][0]["id"]
        assert visitor.get("/papers/" + paper).status_code == 200
        assert visitor.get("/api/guest/papers/" + paper).status_code == 200
        assert visitor.post(check, headers=H, json={"response": "a"}).json()["ok"]
        assert visitor.post(check, json={"response": "a"}).status_code == 403
    assert not guest.cookies
    assert board.fuse.pending["writes"] == before["writes"]
    for kind in ("requests", "egress", "reads"):
        assert board.fuse.pending[kind] > before[kind]
    if paused:
        assert member.get("/api/me").status_code == 503
        assert member.get("/api/gyms/basics").status_code == 503
        for path in ("/api/jobs", "/api/plans/generate", "/api/gyms/basics/problems/pick/answer",
                     "/api/guest/courses/basics/pick/answer", "/guest"):
            assert member.post(path, headers=H, json={}).status_code == 503
        assert member.put(check, headers=H, json={}).status_code == 503
        assert owner.get("/api/me").status_code == 200
        board.fuse.flush()
        assert not board.fuse.totals.get("extra")
        assert guard.daily_limits()["writes"] == 1
        assert board.fuse.guest_write_pause()
        board.store.set("gyms", "basics", {"hidden": True}, merge=True)
        assert guest.get("/gyms/basics/intro").status_code == 404
        assert guest.post(check, headers=H, json={"response": "a"}).status_code == 404


@pytest.mark.parametrize("kind", ["reads", "egress", "requests"])
def test_write_pause_respects_other_limits_including_pending_traffic(board, monkeypatch, kind):
    from gymhub import guard

    limits = guard.daily_limits()
    board.store.set(guard.USAGE, guard.today(), {"writes": 2 * limits["writes"] + 1, "extra": 1})
    board.fuse.flush()
    guest = client(board)
    assert guest.get("/guest").status_code == 200
    board.fuse.add(kind, 2 * limits[kind])
    for path in ("/guest", "/api/guest/courses", "/gyms", "/static/guest.js", "/robots.txt", "/sitemap.xml"):
        assert guest.get(path).status_code == 503


@pytest.mark.request_limits
def test_guest_quiz_keeps_memory_rate_limit_during_pause(board, monkeypatch):
    monkeypatch.setenv("GYMHUB_DAILY_WRITES", "1")
    monkeypatch.setenv("GYMHUB_ANON_WRITES_PER_MINUTE", "2")
    monkeypatch.setattr(board.limiter, "clock", lambda: 120)
    board.fuse.flush()
    assert board.fuse.guest_write_pause()
    guest = client(board)
    url = "/api/guest/courses/basics/intro/check"
    assert [guest.post(url, headers=H, json={"response": "a"}).status_code for _ in range(3)] == [404, 404, 429]


@pytest.mark.parametrize("staging", [False, True])
def test_cold_write_pause_defers_publication_and_recovers_at_midnight(board, monkeypatch, staging):
    from gymhub import guard

    if staging:
        monkeypatch.setenv("GYMHUB_STORE_PREFIX", "staging-")
    raw = board.store.inner.inner
    saved = {"writes": guard.daily_limits()["writes"] + 1}
    raw.set(guard.USAGE, guard.today(), saved)
    cold = guard.Fuse(lambda: board.store)
    monkeypatch.setattr(board, "fuse", cold)
    monkeypatch.setattr(board.store.inner, "fuse", cold)
    monkeypatch.setattr(board, "_catalog_deferred", False)
    calls = []
    for name in ("_seed_courses_at_start", "publish_env_tasks", "_prune_runners_at_start"):
        monkeypatch.setattr(board, name, lambda name=name: calls.append(name))
    board._restore_daily_limits()
    board._start_catalog()
    guest = client(board)
    assert guest.get("/guest").status_code == (503 if staging else 200)
    assert not calls and board._catalog_deferred
    assert cold.pending["writes"] == 0 and raw.get(guard.USAGE, guard.today()) == saved
    monkeypatch.setattr(guard, "today", lambda: "29990101")
    response = guest.get("/")
    assert response.status_code == 200 and response.url.path == "/"
    assert not board.fuse.resting and not board._catalog_deferred
    assert guest.get("/guest").status_code == 200
    assert len(calls) == 3


def test_anonymous_requests_never_flush_pending_member_metrics(board, monkeypatch):
    from gymhub import metrics
    from tests.test_guard import _member

    _, member = _member(board)
    activity = metrics.Activity()
    monkeypatch.setattr(metrics, "activity", activity)
    activity.seen("previous-member")
    activity.flushed_at -= 120
    assert activity.due()
    guest = client(board)
    before = board.fuse.pending.copy()
    assert guest.get("/guest").status_code == 200
    assert member.get("/guest").status_code == 200
    assert guest.post("/api/jobs", headers=H, json={}).status_code == 401
    assert activity.due()
    for kind in ("reads", "writes"):
        assert board.fuse.pending[kind] == before[kind]
    assert member.get("/api/me").status_code == 200
    assert not activity.due()
    assert board.store.get(metrics.ACTIVE, metrics.today())["ids"]
