"""Sharing a sanitized team replay by consent (#291) in Chromium at desktop and phone widths, with a mocked API."""

import json
import os
import subprocess
from pathlib import Path

import pytest

from tests.test_ui import _playwright_ready

REPO = Path(__file__).resolve().parents[1]


def test_sharing_a_replay_needs_a_preview_and_consent_and_can_be_revoked():
    reason = _playwright_ready()
    if reason:
        if os.environ.get("GYMHUB_UI_CHECKS") == "required":
            pytest.fail(reason)
        pytest.skip(reason)
    result = subprocess.run(["node", str(REPO / "tests/ui/check_replay_share.cjs"), str(REPO / "gymhub/board/static")],
                            cwd=REPO, capture_output=True, text=True, timeout=120)
    assert result.returncode == 0, result.stdout + result.stderr
    assert json.loads(result.stdout.strip().splitlines()[-1])["checked"] == [1000, 390]
