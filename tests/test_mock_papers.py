"""The two rounds use independent forms, server keys and local practice results."""
import subprocess
from pathlib import Path

import pytest

from gymhub import courses, packages
from gymhub.board import assessments, mocks
from gymhub.store import problem_id
from tests.test_board_auth import H, board, client  # noqa: F401
from tests.test_gym_access import people  # noqa: F401
from tests.test_ui import live_board  # noqa: F401


@pytest.mark.parametrize("gym", ["usaaio-round-1", "usaaio-round-2"])
def test_papers(board, people, gym, tmp_path):
    [course] = courses.courses(only=[gym])
    pkg = packages.unpack(courses._pack(course), tmp_path / "course")
    assessments.validate(pkg)
    data = packages.public_catalog(pkg)
    board.store.set("gyms", gym, {**data["gym"], "source": "bundle", "visibility": "public"})
    for p in data["problems"]:
        board.store.set("problems", problem_id(gym, p["slug"]), {**p, "gym": gym, "version": 1})
    keys = packages.answer_keys(pkg)
    for slug, key in keys.items():
        board.store.set("answer_keys", problem_id(gym, slug), {"version": 1, "key": key})
    user = people["bob"]
    url = f"/api/gyms/{gym}/mock"
    assert user.get(url).json() == user.get(url + "?paper=a").json()
    assert user.get(url + "?paper=unknown").status_code == 404
    assert client(board).get(url + "?paper=b").status_code == 401
    seen = set()
    for name in "abcd":
        path = url + "?paper=" + name
        spec = mocks.papers(gym)[name]
        form = user.get(path).json()
        assert form["paper"] == name and form["papers"][name] == spec.version
        assert len(form["questions"]) == 20 and len(form["coding"]) == 8
        assert form["minutes"] == [60, 75] and not form["gpu"]
        assert sum(pkg.meta(slug)["minutes"] for slug in spec.coding) == 75
        assert len({p["track"] for p in form["questions"]}) == 7
        for item in form["questions"] + form["coding"]:
            assert not {"hints", "answer", "key", "editorial", "tests", "solution"} & item.keys()
            assert "<details" not in item["statement"]
            assert item["slug"] not in seen
            seen.add(item["slug"])
        answers = {s: (keys[s].get("answers") or keys[s]["correct"])[0] for s in spec.questions}

        def grade(payload, version=spec.version):
            return user.post(path, headers=H, json={"version": version, "answers": payload})

        assert grade({}).json()["points"] == 30
        perfect = grade(answers).json()
        assert perfect["points"] == 150
        assert set(perfect["explanations"]) == set(answers)
        assert not grade({}).json()["explanations"]
        assert grade({}, spec.version + 1).status_code == 409
        other = mocks.papers(gym)["a" if name != "a" else "b"]
        assert grade({other.questions[0]: "000"}).status_code == 409
        assert grade({spec.coding[0]: "000"}).status_code == 409
        numeric = next(s for s in spec.questions if keys[s].get("answers"))
        assert grade({numeric: "1"}).json()["points"] == 28.5
    assert len(seen) == 112

    quiz_url = url + "-quiz"
    eligible = [p["slug"] for p in data["problems"] if p["kind"] in ("answer", "choice") and p["slug"] not in seen]
    assert len(eligible) == (117 if gym.endswith("1") else 97)
    for slug in eligible:
        assert pkg.statement(slug).startswith("# ")
        assert not pkg.meta(slug).get("multiple")
        if pkg.meta(slug)["kind"] == "answer":
            assert all(len(a) == 3 and a.isascii() and a.isdigit() for a in keys[slug]["answers"])
    trio = eligible[:3]
    body = {"version": 1, "slugs": trio}
    assert client(board).post(quiz_url, json=body, headers=H).status_code == 401

    def quiz(**changes):
        return user.post(quiz_url, json={**body, **changes}, headers=H)

    questions = quiz().json()["questions"]
    assert [p["slug"] for p in questions] == trio
    for p in questions:
        assert "<details" not in p["statement"]
        assert not {"key", "answer", "explanation", "hints", "editorial", "current"} & p.keys()
    answers = {s: (keys[s].get("answers") or keys[s]["correct"])[0] for s in trio}
    score = quiz(answers=answers).json()
    assert all(score["marks"].values()) and set(score["explanations"]) == set(trio)
    assert quiz(answers={}).json() == {"marks": {}, "explanations": {}}
    assert quiz(answers={eligible[3]: "001"}).status_code == 409
    assert quiz(slugs=[trio[0]] * 3).status_code == 409
    assert quiz(version=99).status_code == 409
    assert quiz(slugs=trio[:2]).status_code == 422
    assert quiz(slugs=[spec.questions[0], *trio[1:]]).status_code == 409
    assert quiz(slugs=[spec.coding[0], *trio[1:]]).status_code == 409


@pytest.mark.parametrize("live_board", ["diagnostic", "round2"], indirect=True)
def test_paper_browser(live_board, request):
    base, _ = live_board
    gym = "usaaio-round-2" if request.node.callspec.params["live_board"] == "round2" else "usaaio-round-1"
    subprocess.run(["node", str(Path(__file__).parent / "ui/check_papers.cjs"), base, gym], check=True, timeout=110)


@pytest.mark.parametrize("live_board", ["diagnostic", "round2"], indirect=True)
def test_plan_browser(live_board, request):
    base, _ = live_board
    gym = "usaaio-round-2" if request.node.callspec.params["live_board"] == "round2" else "usaaio-round-1"
    subprocess.run(["node", str(Path(__file__).parent / "ui/check_mock_plan.cjs"), base, gym], check=True, timeout=110)


@pytest.mark.parametrize("live_board", ["diagnostic", "round2"], indirect=True)
def test_progress_browser(live_board, request):
    base, _ = live_board
    gym = "usaaio-round-2" if request.node.callspec.params["live_board"] == "round2" else "usaaio-round-1"
    subprocess.run(["node", str(Path(__file__).parent / "ui/check_mock_progress.cjs"), base, gym], check=True, timeout=110)


@pytest.mark.parametrize("live_board", ["diagnostic", "round2"], indirect=True)
def test_recommendation_browser(live_board, request):
    base, _ = live_board
    gym = "usaaio-round-2" if request.node.callspec.params["live_board"] == "round2" else "usaaio-round-1"
    subprocess.run(["node", str(Path(__file__).parent / "ui/check_mock_next.cjs"), base, gym], check=True, timeout=110)
