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
    keys = "080 b 020 d 080 020 324 017 088 040 075 015 025 875 160 100 075 012 011 024".split()

    def grade(answers):
        return who.post(path, headers=H, json={"version": form.version, "answers": answers})

    assert grade({}).json()["points"] == 30
    assert grade(dict(zip(form.questions, keys))).json()["points"] == 150
    assert grade({"two_stage_screen": "80"}).json()["points"] == 28.5
    assert grade({"colab_loss": "A"}).status_code == 409


@pytest.mark.parametrize("live_board", ["round2"], indirect=True)
def test_round_two_timed_browser(live_board):
    base, _ = live_board
    subprocess.run(["node", str(Path(__file__).parent / "ui/check_mock.cjs"), base, GYM], check=True, timeout=120)


def test_round_two_shape(course):
    kinds_seen = Counter(course.meta(s)["kind"] for s in course.slugs())
    assert kinds_seen == {"lesson": 14, "answer": 146, "choice": 29, "code": 47, "order": 3, "match": 2, "fill": 2, "essay": 2}
    assert len(course.slugs()) == 245
    for track in course.manifest["tracks"]:
        boss = course.meta(track["boss"])
        assert boss["kind"] == "code" and boss["difficulty"] == "hard" and track["exercises"][-1] == track["boss"]
    # Practice accepts 7 and 007, so only the timed papers ask for three digits.
    text = "\n".join(course.statement(s) for s in course.slugs())
    assert "three digits" not in text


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
