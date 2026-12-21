"""Keep the reader's chapter openings in sync with both sources of bundled courses."""

import json
from pathlib import Path
import shutil
import subprocess

import pytest

from gymhub import gymmd, packages


@pytest.mark.skipif(not shutil.which("node"), reason="Node is required to run the course reader")
def test_bundled_course_stories():
    root = Path(__file__).resolve().parents[1] / "gymhub"
    courses = [p.manifest for p in packages.discover(include_uploads=True, include_env=True)]
    courses.extend(gymmd.compile_text(p.read_text()).manifest for p in (root / "curricula").glob("*.gym.md"))
    outlines = {g["id"]: [{"slug": slug, "track": track["name"]} for track in g["tracks"]
                         for slug in track["exercises"]] for g in courses}
    reader = (root / "board/static/course-stories.js").read_text()
    checks = """
const assert = require("node:assert/strict");
const esc = text => text;
for (const [id, items] of Object.entries(JSON.parse(require("node:fs").readFileSync(0, "utf8")))) {
  const story = courseStory({id}, items);
  assert.ok(story?.hook && story.journey && story.reflect, id);
  const end = items.length - 1;
  for (const [i, item] of items.entries()) {
    const starts = items[i-1]?.track !== item.track;
    if (starts) assert.ok(story.chapters.get(item.track), id + " / " + item.track);
    const {before, after} = story.last ? repositoryStory(id, item.slug) : storyMoment(story, items, i, items[i-1]?.slug);
    const objective = story.chapters.get(item.track);
    const expected = '<p class="chapter-opening">' + objective + '</p>';
    if (starts) assert.equal(before, expected, id + " / chapter entry " + item.slug);
    if (!story.last) assert.equal(storyMoment(story, items, i).before, expected, id + " / deep link to " + item.slug);
    assert.equal(Boolean(before), starts, id + " / " + item.slug);
    assert.equal(Boolean(after), i === end, id + " / " + item.slug);
  }
  if (id === "golang") {
    const opening = storyMoment(story, items, 0).before;
    assert.match(opening, /Go function/);
    assert.match(opening, /parameter/);
    assert.match(opening, /return/);
  }
  assert.equal(courseStory({id, forked_from:{gym:id}}, items), null);
  assert.equal(courseStory({id}, [{slug:"unrelated"}]), null);
}
"""
    subprocess.run(["node", "-e", reader + checks], input=json.dumps(outlines), text=True, check=True)
