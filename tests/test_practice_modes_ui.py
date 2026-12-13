"""The way-of-working picker (#288) in Chromium at desktop and phone widths, with replies from practice_modes."""

import json
import os
import subprocess
from pathlib import Path

import pytest

from gymhub.envtasks import practice_modes
from tests.test_ui import _playwright_ready

REPO = Path(__file__).resolve().parents[1]


def test_mode_picker_confirms_escalation_and_fits_a_phone():
    reason = _playwright_ready()
    if reason:
        if os.environ.get("GYMHUB_UI_CHECKS") == "required":
            pytest.fail(reason)
        pytest.skip(reason)
    session = {"entrant": {"members": [{"kind": "human", "id": "ann"}, {"kind": "agent", "id": "bot"}]},
               "team": {"practice_mode": "coach"}}
    result = subprocess.run(["node", str(REPO / "tests/ui/check_practice_modes.cjs"), str(REPO / "gymhub/board/static"),
                             json.dumps(practice_modes.describe(session))], cwd=REPO, capture_output=True, text=True, timeout=120)
    assert result.returncode == 0, result.stdout + result.stderr
    assert json.loads(result.stdout.strip().splitlines()[-1])["checked"] == [1000, 390]
