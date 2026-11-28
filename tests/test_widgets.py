"""The board's interactive widgets (gymhub/board/static/widgets.js) and the names Gym Markdown accepts."""

import json
import os
import re
import subprocess
from pathlib import Path

import pytest

from gymhub import gymmd
from tests.test_ui import _playwright_ready

REPO = Path(__file__).resolve().parents[1]
STATIC = REPO / "gymhub" / "board" / "static"


def test_compiler_and_board_know_the_same_widgets():
    source = (STATIC / "widgets.js").read_text()
    table = re.search(r"const WIDGETS = \{(.*?)\};", source, re.S).group(1)
    names = re.findall(r'^\s*"?([a-z-]+)"?(?::|,)', table, re.M)
    assert sorted(names) == sorted(gymmd.WIDGETS)


def _gym(block: str) -> str:
    return f"---\nid: w-test\ntitle: Widgets\n---\n\nA gym.\n\n# Track\nOne track.\n\n## Read me\nid: read_me\n\nText.\n\n{block}\n"


def test_unknown_widget_is_an_error_with_its_line():
    _, errors = gymmd.check(_gym("```widget\noccupansy arch=h100\n```"))
    messages = [(e["line"], e["message"]) for e in errors]
    assert any(line == 17 and "unknown widget 'occupansy'" in message for line, message in messages), messages


def test_known_widget_compiles():
    gym, errors = gymmd.check(_gym("```widget\noccupancy arch=h100 threads=256\n```"))
    assert gym is not None and errors == []


def test_every_widget_draws_and_survives_its_controls():
    reason = _playwright_ready()
    if reason and os.environ.get("GYMHUB_UI_CHECKS") == "required":  # CI: a missing browser is a failure
        pytest.fail(reason)
    if reason:
        pytest.skip(reason)
    result = subprocess.run(["node", str(REPO / "tests" / "ui" / "check_widgets.cjs"), str(STATIC), json.dumps(list(gymmd.WIDGETS))],
                            cwd=REPO, capture_output=True, text=True, timeout=120)
    problems = json.loads(result.stdout.strip().splitlines()[-1]) if result.stdout.strip() else [result.stderr]
    assert result.returncode == 0 and not problems, problems
