"""The guest home page: every featured bug is really broken and really fixable, and every featured lab exists."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from gymhub import packages
from gymkit import examples

REPO = Path(__file__).resolve().parents[1]
STATIC = REPO / "gymhub" / "board" / "static"


@pytest.mark.skipif(not shutil.which("node"), reason="needs node")
def test_bugs_fail_as_shown_and_pass_with_their_fix():
    source = (STATIC / "bug-hunt.js").read_text(encoding="utf-8")
    script = ("const guestPractice = {}, paperPaths = {quickMinutes: 20};\n" + source
              + "\nprocess.stdout.write(JSON.stringify(bugHunt.bugs));")
    bugs = json.loads(subprocess.run(["node", "-e", script], check=True, capture_output=True, text=True).stdout)
    assert len(bugs) == 3
    for bug in bugs:
        broken = examples.run_text(bug["code"], bug["examples"])
        # It runs to the end on every example: the output is wrong, not an error.
        assert broken["passed"] < broken["total"] and "ERROR" not in broken["text"], bug["id"]
        assert bug["code"].count(bug["fix"][0]) == 1
        fixed = examples.run_text(bug["code"].replace(*bug["fix"]), bug["examples"])
        assert fixed["passed"] == fixed["total"], fixed["text"]


def test_featured_labs_match_the_courses():
    source = (STATIC / "guest.js").read_text(encoding="utf-8")
    block = source[source.index("const labs = ["):source.index("function labCards")]
    labs = re.findall(r'\["([\w-]+)", "(\w+)", "([^"]+)", (\d+),', block)
    assert len(labs) == 6
    for gym, slug, title, minutes in labs:
        course = REPO / "gymhub" / "curricula" / f"{gym}.gym.md"
        if course.exists():
            section = re.search(rf"^## ([^\n]+)\nid: {slug}\n(.*?)\n\n", course.read_text(encoding="utf-8"), re.M | re.S)
            assert section, f"{gym}/{slug}"
            found = section[1], re.search(r"^minutes: (\d+)", section[2], re.M)[1]
        else:
            meta = packages.load(REPO / "gyms" / gym).meta(slug)
            found = meta["title"], str(meta["minutes"])
        assert found == (title, minutes), f"{gym}/{slug}"
