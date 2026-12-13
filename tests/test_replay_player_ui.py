"""The team replay player (#291) in Chromium at desktop and phone widths, with a synthetic redacted replay."""

import json
import os
import subprocess
from pathlib import Path

import pytest

from tests.test_ui import _playwright_ready

REPO = Path(__file__).resolve().parents[1]


def test_replay_player_seeks_without_showing_later_events():
    reason = _playwright_ready()
    if reason:
        if os.environ.get("GYMHUB_UI_CHECKS") == "required":
            pytest.fail(reason)
        pytest.skip(reason)
    result = subprocess.run(["node", str(REPO / "tests/ui/check_replay_player.cjs"), str(REPO / "gymhub/board/static")],
                            cwd=REPO, capture_output=True, text=True, timeout=120)
    assert result.returncode == 0, result.stdout + result.stderr
    assert json.loads(result.stdout.strip().splitlines()[-1])["checked"] == [1000, 390]
