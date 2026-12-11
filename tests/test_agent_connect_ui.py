"""The attempt page's Connect flow in Chromium (tests/ui/check_agent_connect.cjs): open-model choices,
validated and shell-quoted reference-agent commands, OpenCode's MCP fragment, focus kept across polls,
honest copy feedback, and the unchanged clients and Docker line, at desktop and phone widths."""

import json
import os
import subprocess
from pathlib import Path

import pytest

from tests.test_ui import _playwright_ready

REPO = Path(__file__).resolve().parents[1]


def test_agent_connect_offers_open_models_with_valid_quoted_commands():
    reason = _playwright_ready()
    if reason:
        if os.environ.get("GYMHUB_UI_CHECKS") == "required":
            pytest.fail(reason)
        pytest.skip(reason)
    result = subprocess.run(
        ["node", str(REPO / "tests/ui/check_agent_connect.cjs"), str(REPO / "gymhub/board/static")],
        cwd=REPO, capture_output=True, text=True, timeout=180,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert json.loads(result.stdout.strip().splitlines()[-1])["checked"] == [1000, 390]
