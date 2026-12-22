"""Placement checks should never mutate ordinary progress or expose keys in the prompt."""

import subprocess
from pathlib import Path

import pytest

from gymhub import courses, packages
from gymhub.board import diagnostics
from tests.test_board_auth import H, board, client  # noqa: F401
from tests.test_gym_access import _gym, people  # noqa: F401
from tests.test_ui import live_board  # noqa: F401

GYM = "usaaio-round-1"
PATH = f"/api/gyms/{GYM}/diagnostic"
ANSWERS = {
    "inline": "B", "fraction": "D", "dot": "011", "step": "007",
    "slice": "014", "rows": "C", "precision": "080", "leakage": "E",
    "gather": "005", "grad": "010", "activation": "004", "chain": "012",
    "window": "016", "filters": "112",
}


def test_placement_questions_and_followups(tmp_path):
    [course] = courses.courses(only=[GYM])
    package = packages.unpack(courses._pack(course), tmp_path / "round")
    topics = diagnostics.prompts(GYM)["topics"]
    assert len(topics) == len(package.manifest["tracks"]) == 7
    ids = []
    for topic, track in zip(topics, package.manifest["tracks"]):
        assert len(topic["questions"]) == 2
        for target in ("lesson", "drill", "challenge"):
            slug = topic[target]
            assert slug in track["exercises"]
            assert package.meta(slug)["difficulty"] == ("hard" if target == "challenge" else "easy")
        for question in topic["questions"]:
            if question["review"]:
                assert question["review"] in track["exercises"]
                assert package.meta(question["review"])["kind"] == "lesson"
            ids.append(question["id"])
            if question["kind"] == "choice":
                assert len({item["text"] for item in question["choices"]}) == 5
    assert len(ids) == len(set(ids)) == len(ANSWERS)
    assert set(ids) == ANSWERS.keys()


def test_placement_access_and_grading(board, people):
    _gym(board, GYM, visibility="private")
    member = people["bob"]
    assert client(board).get(PATH).status_code == 401
    assert member.get(PATH).status_code == 404
    body = {"version": 1, "answers": ANSWERS}
    assert member.post(PATH, headers=H, json=body).status_code == 404
    board.store.set("gyms", GYM, {"visibility": "public"}, merge=True)
    assert member.get("/api/gyms/algo/diagnostic").status_code == 404
    before = member.get(f"/api/gyms/{GYM}").json()
    assert before["diagnostic"] == {"version": 1, "count": 14, "mock": True, "labs": True, "sharing": True}
    for topic in member.get(PATH).json()["topics"]:
        for q in topic["questions"]:
            assert set(q) == {"id", "title", "statement", "kind", "choices", "review"}
    results = member.post(PATH, headers=H, json=body).json()
    assert results.keys() == ANSWERS.keys()
    assert all(r["ok"] and r["why"] for r in results.values())
    partial = {"version": 1, "answers": {"fraction": "A", "step": "007"}}
    outcomes = member.post(PATH, headers=H, json=partial).json()
    assert set(outcomes) == {"fraction", "step"}
    assert outcomes["fraction"]["ok"] is False and outcomes["step"]["ok"] is True
    assert member.get(f"/api/gyms/{GYM}").json()["progress"] == before["progress"]
    assert not list(board.store.where("jobs", "gym", GYM))
    for answers in [{}, {"inline": "AB"}, {"inline": ""}, {"bad": "123"}, {"step": "7"}, {"step": "００７"}]:
        assert member.post(PATH, headers=H, json={"version": 1, "answers": answers}).status_code == 400
    assert member.post(PATH, headers=H, json={**body, "version": 9}).status_code == 409


@pytest.mark.parametrize("live_board", ["diagnostic"], indirect=True)
def test_diagnostic_browser(live_board):
    base, _ = live_board
    script = Path(__file__).parent / "ui" / "check_diagnostic.cjs"
    subprocess.run(["node", str(script), base], check=True, timeout=120)


def test_mock_scoring_and_privacy(tmp_path, board, people):
    from gymhub.board import mocks
    from gymhub.store import problem_id

    [course] = courses.courses(only=[GYM])
    pkg = packages.unpack(courses._pack(course), tmp_path / "round")
    path = f"/api/gyms/{GYM}/mock"
    member = people["bob"]
    assert member.get(path).status_code == 404
    board.store.set("gyms", GYM, {"source": "bundle", "visibility": "public"})
    for item in packages.public_catalog(pkg)["problems"]:
        board.store.set("problems", problem_id(GYM, item["slug"]), {**item, "gym": GYM, "version": 2})
    for slug, key in packages.answer_keys(pkg).items():
        board.store.set("answer_keys", problem_id(GYM, slug), {"key": key, "version": 2})
    form = member.get(path).json()
    assert len(form["questions"]) == 20 and len(form["coding"]) == 8
    assert all(not {"hints", "editorial", "answer", "current"} & item.keys()
               for item in form["questions"] + form["coding"])
    assert all(i["starter"] and "<details" not in i["statement"] for i in form["coding"])

    def grade(answers):
        return member.post(path, json={"version": mocks.FORMS[GYM].version, "answers": answers}, headers=H)

    assert grade({}).json()["points"] == 30
    expected = {}
    for slug in mocks.FORMS[GYM].questions:
        key = pkg.answer_key(slug)
        expected[slug] = (key.get("answers") or key.get("correct"))[0]
    assert grade(expected).json()["points"] == 150
    assert grade({"ridge_minimum": "003", "paired_folds": "20"}).json()["points"] == 34.5
    assert grade({"unlisted": "000"}).status_code == 409
    assert grade({"colab_loss": "absent"}).status_code == 400
    board.store.set("answer_keys", problem_id(GYM, "ridge_minimum"), {"version": 1}, merge=True)
    assert grade(expected).status_code == 503


@pytest.mark.parametrize("live_board", ["diagnostic"], indirect=True)
def test_mock_browser(live_board):
    base, _ = live_board
    subprocess.run(["node", str(Path(__file__).parent / "ui/check_mock.cjs"), base], check=True, timeout=100)


@pytest.mark.parametrize("live_board", ["diagnostic"], indirect=True)
def test_round_review(live_board):
    base, _ = live_board
    subprocess.run(["node", str(Path(__file__).parent / "ui/check_round_review.cjs"), base], check=True, timeout=100)


@pytest.mark.parametrize("live_board", ["diagnostic"], indirect=True)
def test_round_labs(live_board):
    base, _ = live_board
    subprocess.run(["node", str(Path(__file__).parent / "ui/check_round_labs.cjs"), base], check=True, timeout=100)


@pytest.mark.parametrize("live_board", ["diagnostic"], indirect=True)
def test_round_coach(live_board):
    base, _ = live_board
    subprocess.run(["node", str(Path(__file__).parent / "ui/check_round_coach.cjs"), base], check=True, timeout=100)


def test_private_snapshots(board, people, monkeypatch):
    from gymhub import accounts
    from gymhub.board import family

    _gym(board, GYM, visibility="public")
    _gym(board, "second", visibility="public")
    path = f"/api/gyms/{GYM}/sharing"
    learner, viewer, other = (people[n] for n in ("ann", "bob", "eve"))

    def post(who, suffix, **data):
        return who.post(path + suffix, json=data, headers=H)

    assert client(board).get(path).status_code == 401
    assert learner.get(path).json() == {"until": 0}
    code = post(viewer, "/code").json()["code"]
    assert post(viewer, "/check", code=code).status_code == 404
    assert post(learner, "/check", code=code).json() == {"name": "Bob"}
    snap = {"days": 1, "topics": [{"attempted": 2, "solved": 1}] * 7, "mocks": [{"questions": 9, "coding": 2}]}
    for bad in [{"chat": "private"}, {"topics": []}, {"days": True}, {"mocks": [{"coding": 1, "answers": []}]},
                {"topics": [{"attempted": 0, "solved": 0}] * 7}]:
        assert post(learner, "", code=code, snapshot={**snap, **bad}).status_code in (400, 422)
    def create():
        return post(learner, "", code=code, snapshot=snap).json()["token"]

    token = create()
    assert post(viewer, "/read", token=token).json() == {"snapshot": snap, **learner.get(path).json()}
    assert post(other, "/read", token=token).status_code == 404
    assert post(people["owner"], "/read", token=token).status_code == 404
    assert viewer.post("/api/gyms/second/sharing/read", headers=H, json={"token": token}).status_code == 404
    assert post(viewer, "/read", token="").status_code == 422
    exported = accounts.export(board.store, "g_2")
    assert token not in str(exported) and code not in str(exported)
    new = create()
    assert post(viewer, "/read", token=token).status_code == 404
    other.delete(path, headers=H)
    assert post(viewer, "/read", token=new).status_code == 200
    assert learner.delete(path, headers=H).status_code == 200
    assert post(viewer, "/read", token=new).status_code == 404
    new = create()
    with monkeypatch.context() as m:
        from types import SimpleNamespace
        m.setattr(family, "time", SimpleNamespace(time=lambda: 10**11))
        assert post(learner, "", code=code, snapshot=snap).status_code == 404
        assert post(viewer, "/read", token=new).status_code == 404
    board.store.set("gyms", GYM, {"visibility": "private"}, merge=True)
    assert post(viewer, "/read", token=new).status_code == 404
    accounts.delete(board.store, "g_3")
    assert learner.get(path).json() == {"until": 0}


@pytest.mark.parametrize("live_board", ["diagnostic"], indirect=True)
def test_family_preview(live_board):
    base, _ = live_board
    subprocess.run(["node", str(Path(__file__).parent / "ui/check_family.cjs"), base], check=True, timeout=100)


def test_independent_round(tmp_path, board, people, monkeypatch):
    from dataclasses import replace

    from gymhub import gymmd
    from gymhub.board import assessments, mocks
    from gymhub.store import problem_id

    package = gymmd.build("""---
id: sample-round
title: A second course
langs: python
gpu: false
prerequisites: usaaio-round-1
levels: Basics, Advanced, Expert
---

Practice reasoning about sequences.

# Sequences

## Read a sequence
id: start_here
minutes: 3

A sequence has an order.

## Count positions
id: f1_score
difficulty: easy
match: text
minutes: 2

How many entries are in the sequence 1, 3, 2? Give three digits.

### Answer
- 003

## Reverse a sequence
id: reverse
difficulty: hard
minutes: 8

Return the values in reverse order.

### Starter
```python
def solve(xs):
    pass
```

### Solution
```python
def solve(xs):
    return xs[::-1]
```

### Tests
```python
solve([1, 2]) == [2, 1]
```
""", tmp_path / "sample")
    gym = package.id
    with pytest.raises(ValueError, match="no diagnostic"):
        assessments.validate(package)
    assert not packages.validate(package)
    _gym(board, GYM, visibility="public")
    catalog = packages.public_catalog(package)
    board.store.set("gyms", gym, {**catalog["gym"], "visibility": "public", "source": "bundle"})
    for item in catalog["problems"]:
        board.store.set("problems", problem_id(gym, item["slug"]), {**item, "gym": gym, "version": 1})
    board.store.set("answer_keys", problem_id(gym, "f1_score"), {"version": 1, "key": package.answer_key("f1_score")})
    member = people["bob"]
    root = "/api/gyms/" + gym
    assert member.get(root + "/mock").status_code == 404
    assert "diagnostic" not in member.get(root).json()
    q = diagnostics.Question("inline", "Order", "What comes first in 1, 2?", "001", "Read left to right.")
    t = diagnostics.Topic("Sequences", "start_here", "f1_score", "reverse", (q,))
    monkeypatch.setitem(diagnostics.FORMS, gym, (3, (t,)))
    mock = mocks.Mock(2, ("f1_score",), ("reverse",), (4, 8), 10, 0, False)
    monkeypatch.setitem(mocks.FORMS, gym, mock)
    assessments.validate(package)
    assert gym in member.get("/api/me").json()["assessment_gyms"]
    detail = member.get(root).json()
    assert detail["diagnostic"] == dict(version=3, count=1, mock=True, sharing=False, labs=False)
    assert detail["path"]["before"][0]["id"] == GYM
    form = member.get(root + "/mock").json()
    assert form["minutes"] == [4, 8] and form["coding"][0]["slug"] == "reverse"
    grade = member.post(root + "/mock", headers=H, json={"version": 2, "answers": {"f1_score": "003"}})
    assert grade.json()["points"] == 10
    payload = {"version": 3, "answers": {"inline": "001"}}
    assert member.post(root + "/diagnostic", headers=H, json=payload).json()["inline"]["ok"]
    assert member.post(PATH, headers=H, json=payload).status_code == 409
    for bad in (replace(mock, coding=("start_here",)), replace(mock, gpu=True)):
        monkeypatch.setitem(mocks.FORMS, gym, bad)
        with pytest.raises(ValueError):
            assessments.validate(package)
        assert member.get(root + "/mock").status_code == 409
    monkeypatch.setitem(diagnostics.FORMS, gym, (4, (replace(t, challenge="absent"),)))
    with pytest.raises(ValueError, match="topic links"):
        assessments.validate(package)
