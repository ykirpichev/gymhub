"""Keyboard and request-routing checks for the practice-to-challenge flow."""

import json
import os
import subprocess
from pathlib import Path

import pytest

from tests.test_ui import _playwright_ready

REPO = Path(__file__).resolve().parents[1]


def test_practice_challenge_keyboard_and_request_routing():
    reason = _playwright_ready()
    if reason:
        if os.environ.get("GYMHUB_UI_CHECKS") == "required":
            pytest.fail(reason)
        pytest.skip(reason)
    result = subprocess.run(
        ["node", str(REPO / "tests/ui/check_practice_challenge.cjs"), str(REPO / "gymhub/board/static")],
        cwd=REPO, capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert json.loads(result.stdout.strip().splitlines()[-1])["checked"] == [1000, 390]


@pytest.mark.parametrize("script", ["check_practice_paths.cjs", "check_checkout.cjs"])
def test_intro_practice_paths_and_results(script):
    reason = _playwright_ready()
    if reason:
        if os.environ.get("GYMHUB_UI_CHECKS") == "required":
            pytest.fail(reason)
        pytest.skip(reason)
    subprocess.run(
        ["node", str(REPO / "tests/ui" / script), str(REPO / "gymhub/board/static")],
        cwd=REPO, check=True, timeout=120,
    )
