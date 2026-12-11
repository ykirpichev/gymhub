"""A single task's agent in Chromium (tests/ui/check_single_agent.cjs): the real task page's one-agent quick box
and Connect beside the workspace, OpenCode 2.x/1.x, Codex on a Responses API endpoint and the reference agent with
validated, quoted lines (Codex's provider parsed as TOML), heartbeats that keep focus, caret and frames, truthful
copy and nothing stored, at desktop and phone widths."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from tests.test_ui import _playwright_ready

REPO = Path(__file__).resolve().parents[1]


@pytest.mark.skipif(sys.version_info < (3, 11), reason="tomllib is Python 3.11+")
def test_single_task_agent_connects_with_open_models_and_keeps_the_page_steady():
    reason = _playwright_ready()
    if reason:
        if os.environ.get("GYMHUB_UI_CHECKS") == "required":
            pytest.fail(reason)
        pytest.skip(reason)
    result = subprocess.run(
        ["node", str(REPO / "tests/ui/check_single_agent.cjs"), str(REPO / "gymhub/board/static")],
        cwd=REPO, capture_output=True, text=True, timeout=180, env={**os.environ, "PYTHON": sys.executable},
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert json.loads(result.stdout.strip().splitlines()[-1])["checked"] == [1000, 390]
