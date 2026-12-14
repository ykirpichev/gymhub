"""Round 2 must retain its own assessment, browser state and permissions."""

import json
import re
import subprocess
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

import pytest

from gymhub import courses, kinds, packages
from gymhub.board import assessments, diagnostics, mocks
from gymhub.store import problem_id
from tests.test_board_auth import H, board, client  # noqa: F401
from tests.test_gym_access import _gym, people  # noqa: F401
from tests.test_ui import live_board  # noqa: F401

GYM = "usaaio-round-2"
ROOT = "/api/gyms/" + GYM


@pytest.fixture()
def course(tmp_path):
    [course] = courses.courses(only=[GYM])
    return packages.unpack(courses._pack(course), tmp_path / "course")


def test_round_two_course(course):
    assert not packages.validate_upload(course)
    assessments.validate(course)
    assert course.manifest["prerequisites"] == ["usaaio-round-1"]
    assert course.manifest["levels"] == ["Basics", "Advanced", "Expert"]
    assert not course.manifest["requires"]["gpu"]
    figures = 0
    for track in course.manifest["tracks"]:
        levels = Counter(course.meta(s)["difficulty"] for s in track["exercises"])
        assert set(levels) == {"easy", "medium", "hard"}
    for slug in course.slugs():
        item = course.meta(slug)
        kind = item["kind"]
        if kind == "lesson":
            figure = re.search(r'<figure .*?</figure>', course.statement(slug), re.S)[0]
            svg = ET.fromstring(figure)
            assert svg.find("svg").get("aria-label") and svg.findtext("figcaption")
            figures += 1
            continue
        assert course.hints(slug)
        if kind == "code":
            assert course.editorial(slug)
        if kind in ("answer", "choice"):
            key = course.answer_key(slug)
            [correct] = key.get("answers") or key["correct"]
            assert key["explanation"] and kinds.grade(kind, item, key, correct, ai=False)["ok"]
            if kind == "answer":
                assert re.fullmatch("[0-9]{3}", correct)
            else:
                assert len(item["choices"]) == 5
    assert figures >= 14


def test_round_two_placement(board, people):
    _gym(board, GYM, visibility="public")
    path = ROOT + "/diagnostic"
    assert client(board).get(path).status_code == 401
    member = people["bob"]
    form = member.get(path).json()
    keys = "C 080 003 B 017 D 007 036 240 033 020 032 010 010".split()
    qs = [q for topic in form["topics"] for q in topic["questions"]]
    assert len(qs) == len(keys) == 14
    assert not any("why" in q or "answer" in q for q in qs)
    body = {"version": 1, "answers": {q["id"]: v for q, v in zip(qs, keys)}}
    assert all(r["ok"] for r in member.post(path, headers=H, json=body).json().values())
    assert member.post(path, headers=H, json={"version": 1, "answers": {"inline": "C"}}).status_code == 400
    assert diagnostics.summary(GYM)["count"] == 14


def test_attention_notebook():
    pytest.importorskip("torch")
    path = Path(__file__).parents[1] / "gymhub/board/static/usaaio-round-2.ipynb"
    cells = json.loads(path.read_text())["cells"]
    env = {}
    for cell in cells:
        if cell["cell_type"] == "code":
            assert not cell["outputs"] and cell["execution_count"] is None
            exec("".join(cell["source"]), env)
    assert env["weights"].shape == (6, 6)


@pytest.mark.parametrize("live_board", ["round2"], indirect=True)
def test_round_two_browser(live_board):
    base, _ = live_board
    subprocess.run(["node", str(Path(__file__).parent / "ui/check_round2.cjs"), base], check=True, timeout=120)



def test_round_two_mock(board, people, course):
    form = mocks.FORMS[GYM]
    assert form.minutes == (60, 75)
    assert [sum(course.meta(s)["minutes"] for s in section) for section in (form.questions, form.coding)] == [60, 75]
    data = packages.public_catalog(course)
    board.store.set("gyms", GYM, {**data["gym"], "source": "bundle", "visibility": "public"})
    for problem in data["problems"]:
        board.store.set("problems", problem_id(GYM, problem["slug"]), {**problem, "gym": GYM, "version": 1})
    for slug, key in packages.answer_keys(course).items():
        board.store.set("answer_keys", problem_id(GYM, slug), {"version": 1, "key": key})
    who = people["bob"]
    path = ROOT + "/mock"
    prompts = who.get(path).json()
    assert len(prompts["questions"]) == 20 and len(prompts["coding"]) == 8
    assert not any({"answer", "hints", "editorial"} & p.keys() for p in prompts["questions"] + prompts["coding"])
    keys = "010 c 002 d 080 020 099 036 078 289 018 011 240 b 050 287 060 010 014 256".split()

    def grade(answers):
        return who.post(path, headers=H, json={"version": 1, "answers": answers})

    assert grade({}).json()["points"] == 30
    assert grade(dict(zip(form.questions, keys))).json()["points"] == 150
    assert grade({"speed_1_1": "10"}).json()["points"] == 28.5
    assert grade({"colab_loss": "A"}).status_code == 409


@pytest.mark.parametrize("live_board", ["round2"], indirect=True)
def test_round_two_timed_browser(live_board):
    base, _ = live_board
    subprocess.run(["node", str(Path(__file__).parent / "ui/check_mock.cjs"), base, GYM], check=True, timeout=120)


def test_round_two_coverage_and_drill_keys(course):
    expected = [
        [15,70,6,15,70,65,80,95,8,15,15,20,21,50,12,16,77,896,36],
        [13,25,4,32,8,80,27,7,42,26,90,4,8,185,80,11,7,78,15],
        [60,60,6,12,7,7,12,11,9,512,4,14,30,8,4,160,81,144,8],
        [16,44,20,192,8,70,576,640,27,10,588,6,48,768,324,150,10,97,768],
        [3,2,15,9,8,7,400,6,48,2,16,60,9,92,16,480,80,74,48],
        [192,7,144,75,23,13,120,480,625,200,448,4,11,3,80,10,696,105,50],
        [4,64,4,75,50,36,48,400,11,72,63,576,12,9,80,6,20,16,9],
    ]
    assert len(course.slugs()) == 278
    for i, track in enumerate(course.manifest["tracks"], 1):
        levels = Counter(course.meta(s)["difficulty"] for s in track["exercises"])
        assert levels == {"easy": 10, "medium": [21, 18, 18, 24, 18, 18, 21][i-1], "hard": 10}
        for j, value in enumerate(expected[i-1], 1):
            prefix = {18: "transfer", 19: "finale"}.get(j, "drill")
            slug = f"{prefix}_{i}_{j}"
            assert course.answer_key(slug)["answers"] == [f"{value:03d}"], slug


@pytest.mark.parametrize("live_board", ["round2"], indirect=True)
def test_round_two_labs(live_board):
    base, _ = live_board
    subprocess.run(["node", str(Path(__file__).parent / "ui/check_round2_labs.cjs"), base], check=True, timeout=120)


def test_round_specific_sharing(board, people, monkeypatch):
    from types import SimpleNamespace
    from gymhub.board import family

    learner, viewer, outsider = (people[name] for name in ("ann", "bob", "eve"))
    paths = []
    for gym in ("usaaio-round-1", GYM):
        _gym(board, gym, visibility="public")
        paths.append("/api/gyms/" + gym + "/sharing")
        assert learner.get(paths[-1]).json() == {"until": 0}
        assert diagnostics.summary(gym)["sharing"]
    first, second = paths
    snap = {"days": 1, "topics": [{"attempted": 1, "solved": 0}] * 7, "mocks": []}

    def post(who, path, **data):
        return who.post(path, headers=H, json=data)

    codes = [post(viewer, path + "/code").json()["code"] for path in paths]
    assert post(learner, second + "/check", code=codes[0]).status_code == 404
    assert post(learner, second, code=codes[0], snapshot=snap).status_code == 404
    assert post(learner, second, code=codes[1], snapshot={**snap, "answers": []}).status_code == 422
    links = [post(learner, path, code=code, snapshot=snap).json()["token"] for path, code in zip(paths, codes)]
    assert post(viewer, second + "/read", token=links[0]).status_code == 404
    assert post(viewer, first + "/read", token=links[1]).status_code == 404
    assert post(outsider, second + "/read", token=links[1]).status_code == 404
    assert post(viewer, second + "/read", token=links[1]).json() == {"snapshot": snap, **learner.get(second).json()}
    with monkeypatch.context() as patch:
        patch.setattr(family, "time", SimpleNamespace(time=lambda: 10**11))
        assert post(viewer, second + "/read", token=links[1]).status_code == 404
        assert post(learner, second, code=codes[1], snapshot=snap).status_code == 404
    learner.delete(second, headers=H)
    assert post(viewer, second + "/read", token=links[1]).status_code == 404
    assert post(viewer, first + "/read", token=links[0]).status_code == 200


@pytest.mark.parametrize("live_board", ["round2"], indirect=True)
def test_round_two_family(live_board):
    base, _ = live_board
    subprocess.run(["node", str(Path(__file__).parent / "ui/check_family.cjs"), base, GYM], check=True, timeout=120)
