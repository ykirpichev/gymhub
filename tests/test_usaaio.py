"""Keep the Round 1 practice set usable on a fresh board."""

import json
import re
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

import pytest

from gymhub import courses, kinds, packages
from gymhub.board import assessments, mocks
from gymhub.blobs import FileBlobs
from gymhub.store import SqliteStore

ROUND = "usaaio-round-1"


def test_round_one_format_and_answers(tmp_path):
    [course] = courses.courses(only=[ROUND])
    assert course in courses.hosted_gyms()
    package = packages.unpack(courses._pack(course), tmp_path / "round")
    assert package.id == ROUND and not package.manifest["requires"]["gpu"]
    assessments.validate(package)
    tracks = package.manifest["tracks"]
    assert len(tracks) == 7
    assert all(package.meta(track["exercises"][0])["kind"] == "lesson" for track in tracks)
    levels = ["Basics", "Advanced", "Expert"]
    assert package.manifest["levels"] == packages.public_catalog(package)["gym"]["levels"] == levels
    for track in tracks:
        assert {package.meta(slug)["difficulty"] for slug in track["exercises"]} == {"easy", "medium", "hard"}
    counts = Counter()
    for slug in package.slugs():
        meta = package.meta(slug)
        kind = meta["kind"]
        group = "question" if kind in {"choice", "answer"} else kind
        level = meta["difficulty"]
        counts[level, group] += 1
        assert "Enter three digits" not in package.statement(slug), slug  # only the timed papers need them
        if kind == "lesson":
            lesson = package.statement(slug)
            assert "<summary>Check your reasoning</summary>" in lesson, slug
            figures = re.findall(r'<figure class="diagram">.*?</figure>', lesson, re.DOTALL)
            assert figures, slug
            for figure in figures:
                # A blank line ends the Markdown renderer's raw HTML block.
                assert "\n\n" not in figure, slug
                root = ET.fromstring(figure)
                assert root.findtext("figcaption") and root.find("svg").get("aria-label"), slug
            for source in re.findall(r"```python\n(.*?)```", lesson, re.DOTALL):
                compile(source, slug, "exec")
            continue
        if kind == "code":
            assert package.hints(slug) and package.editorial(slug)
            continue
        if kind not in {"answer", "choice"}:
            continue
        key = package.answer_key(slug)
        assert key["explanation"] and package.hints(slug)
        if kind == "answer":
            [answer] = key["answers"]
            assert len(answer) == 3 and answer.isdigit()
            assert kinds.grade(kind, meta, key, str(int(answer)))["ok"], slug  # practice takes 7 and 007
            assert not kinds.grade(kind, meta, key, str(int(answer) + 1))["ok"], slug
        else:
            [answer] = key["correct"]
            assert len(meta["choices"]) == 5 and not meta["multiple"]
            assert {answer} < {choice["id"] for choice in meta["choices"]}
        assert kinds.grade(kind, meta, key, answer)["ok"], slug
    assert counts == {
        ("easy", "lesson"): 16, ("easy", "question"): 14, ("easy", "fill"): 3, ("easy", "code"): 4, ("easy", "checklist"): 1,
        ("medium", "lesson"): 1, ("medium", "question"): 81, ("medium", "code"): 32,
        ("hard", "question"): 33, ("hard", "fill"): 2, ("hard", "order"): 1, ("hard", "match"): 1,
        ("hard", "code"): 17, ("hard", "checklist"): 2,
    }
    # Every topic with code ends its badge on a hard lab, so a learner who knows the topic can start there.
    bosses = [track.get("boss") for track in tracks]
    assert bosses[0] is None and all(bosses[1:])
    assert all(package.meta(slug)["difficulty"] == "hard" for slug in bosses[1:])
    form = mocks.FORMS[ROUND]
    assert sum(package.meta(s)["minutes"] for s in form.questions) == 60
    assert sum(package.meta(s)["minutes"] for s in form.coding) == 75
    for names in [["A", "B"], ["A", "b", "B"], ["A", "", "C"], ["A", "B", "C" * 21]]:
        package.manifest["levels"] = names
        assert any("levels" in problem for problem in packages.validate(package))


@pytest.mark.parametrize("gym", [ROUND, "usaaio-round-2"])
def test_explanations_teach(tmp_path, gym):
    """An explanation must add something to the hint, and an editorial something to the code."""
    [course] = courses.courses(only=[gym])
    package = packages.unpack(courses._pack(course), tmp_path / "round")
    for slug in package.slugs():
        kind = package.meta(slug)["kind"]
        if kind in ("answer", "choice"):
            why = package.answer_key(slug)["explanation"]
        elif kind == "code":
            why = re.sub(r"```python.*?```", "", package.editorial(slug), flags=re.S).strip()
        else:
            continue
        assert len(why) > 80, slug
        assert not any(h.strip() in why for h in package.hints(slug)), slug


def test_round_one_seeds_and_validates_on_cpu(tmp_path):
    pytest.importorskip("torch")
    store = SqliteStore(str(tmp_path / "board.db"))
    blobs = FileBlobs(tmp_path / "blobs")
    assert courses.seed(store, blobs, only=[ROUND]) == {ROUND: "published"}
    assert courses.seed(store, blobs, only=[ROUND]) == {ROUND: "skipped"}
    assert store.get("gyms", ROUND)["visibility"] == "public"
    assert store.get("gyms", ROUND)["levels"] == ["Basics", "Advanced", "Expert"]


def test_colab_notebook_is_a_clean_starter():
    notebook = Path(__file__).resolve().parents[1] / "gymhub" / "board" / "static" / f"{ROUND}.ipynb"
    [course] = courses.courses(only=[ROUND])
    assert f"](/static/{notebook.name})" in course.path.read_text()
    data = json.loads(notebook.read_text())
    assert data["nbformat"] == 4
    for cell in data["cells"]:
        if cell["cell_type"] == "code":
            assert cell["outputs"] == [] and cell["execution_count"] is None
            compile("".join(cell["source"]), notebook.name, "exec")
