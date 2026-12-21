"""Each language has a standalone course, editor, grader and reader."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from gymhub import courses, packages
from gymhub.runner.validate import validate


@pytest.fixture(scope="module", params=["python", "rust", "cpp"])
def course(tmp_path_factory, request):
    [source] = courses.courses(only=[request.param])
    assert source in courses.hosted_gyms()
    return packages.unpack(courses._pack(source), tmp_path_factory.mktemp(source.id))


def test_activities(course):
    assert packages.validate_upload(course) == []
    assert not course.manifest["requires"]["gpu"]
    assert [lang["id"] for lang in course.langs] == [course.id]
    assert len(course.manifest["tracks"]) == {"python": 6, "rust": 6, "cpp": 7}[course.id]
    labs = {}
    for slug in course.slugs():
        kind = course.meta(slug)["kind"]
        if kind == "code":
            labs[slug] = set(course.starters(slug))
            assert labs[slug] == set(course.references(slug)) == {course.id}
            assert course.hints(slug) and course.editorial(slug)
        elif kind != "lesson":
            assert course.answer_key(slug)["explanation"]
    assert len(labs) == {"python": 8, "rust": 5, "cpp": 4}[course.id]
    if course.id == "cpp":
        assert course.answer_key("pack_check")["blanks"]["b1"]["answers"] == ["2"]


def test_language_graders(course):
    compiler = {"rust": "rustc", "cpp": "g++"}.get(course.id)
    if compiler and not shutil.which(compiler):
        pytest.skip(f"needs a compiler for {course.id}")
    result = validate(course.root)
    assert result["ok"] and not result["warnings"], result["checks"]


@pytest.mark.skipif(not shutil.which("c++"), reason="needs a C++ compiler")
@pytest.mark.parametrize("course", ["cpp"], indirect=True, scope="module")
@pytest.mark.parametrize("slug,standard", [("ring_buffer", 17), ("fix_fields", 17), ("order_book", 17),
                                           ("cpp26_pack", 20), ("cpp23_expected", 23), ("cpp26_pack", 26)])
def test_cpp_versions(course, tmp_path, slug, standard):
    # The board runs C++20. Check the older solutions in their original modes
    # and the complete local experiments on toolchains implementing each feature.
    compiler = ["c++", f"-std=c++{standard}", "-pedantic-errors", "-x", "c++", "-"]
    if standard > 20:
        feature = {23: "__cpp_lib_expected", 26: "__cpp_pack_indexing"}[standard]
        probe = subprocess.run([*compiler, "-dM", "-E"], input="#include <version>\n",
                               capture_output=True, text=True)
        if probe.returncode or feature not in probe.stdout:
            pytest.skip(f"compiler does not advertise {feature} in C++{standard} mode")
    if standard < 20:
        source = course.references(slug)["cpp"].read_text()
        subprocess.run([*compiler, "-fsyntax-only"], input=source, text=True, check=True)
        return
    [source] = re.findall(r"```cpp\n(.*?)```", course.statement(slug), re.S)
    binary = tmp_path / "example"
    subprocess.run([*compiler, "-o", str(binary)], input=source, text=True, check=True)
    result = subprocess.run([str(binary)], capture_output=True, text=True, check=True)
    if slug == "cpp26_pack":
        assert result.stdout.strip() == ("pack indexing" if standard == 26 else "tuple fallback")


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node for the reader")
def test_reader_coverage(course):
    static = Path(__file__).resolve().parents[1] / "gymhub/board/static"
    script = (static / "course-stories.js").read_text() + """
const id = process.argv[1];
const library = (await import("./refresher-" + id + ".js")).default;
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
const tracks = JSON.parse(readFileSync(0, "utf8"));
const items = tracks.flatMap(t => t.exercises.map(slug => ({slug, track:t.name})));
const story = courseStory({id}, items);
for (const {name, exercises} of tracks) {
  assert.ok(story.chapters.get(name), name);
  const cards = library.sections.find(s => s.title === name).cards;
  for (const slug of exercises) {
    const card = cards[library.assignment(slug).topic];
    assert.ok(card?.rule && card.trace && card.pitfall && exercises.includes(card.lesson), slug);
  }
}
"""
    subprocess.run(["node", "--input-type=module", "-e", script, course.id], cwd=static,
                   input=json.dumps(course.manifest["tracks"]), text=True, check=True)
