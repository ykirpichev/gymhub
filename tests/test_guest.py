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
    assert counter.reads == 5  # marker + two gyms + version, then one shared index lookup
    guest_course(board.store, version=2, bundle={"sha": "b" * 64})
    assert guest.get("/api/guest/courses").json() == {"courses": []}


def test_shared_guest_index_invalidates_across_instances_and_during_build(board, monkeypatch):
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
    assert counter.reads == 1
    assert c.get(path + "/basics/intro").status_code == 200
    assert counter.reads <= 5
    writer = catalog.Watched(other.inner)
    writer.set("gyms", "basics", {"hidden": True}, merge=True)
    assert c.get(path).json() == {"courses": []}
    assert c.get(path + "/basics/intro").status_code == 404
    writer.set("gyms", "basics", {"hidden": False}, merge=True)
    claim = counter.claim

    def race(*args):
        monkeypatch.setattr(counter, "claim", claim)
        writer.set("gyms", "basics", {"visibility": "private"}, merge=True)
        return claim(*args)

    monkeypatch.setattr(counter, "claim", race)
    assert c.get(path).json() == {"courses": []}
    writer.set("gyms", "basics", {"visibility": "public", "title": "Updated"}, merge=True)
    assert c.get(path).json()["courses"][0]["title"] == "Updated"
    writer.delete("gyms", "basics")
    assert c.get(path).json() == {"courses": []}
