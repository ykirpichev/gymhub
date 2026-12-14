"""Exercises for both USAAIO rounds, using a private test board."""
import subprocess
from pathlib import Path

import pytest

from tests.test_ui import live_board  # noqa: F401


@pytest.mark.parametrize("live_board", ["diagnostic", "round2"], indirect=True)
@pytest.mark.parametrize("scenario", ["flags", "retry", "quiz"])
def test_mock_practice(live_board, request, scenario):
    base, _ = live_board
    gym = "usaaio-round-2" if request.node.callspec.params["live_board"] == "round2" else "usaaio-round-1"
    path = Path(__file__).parent / f"ui/check_mock_{scenario}.cjs"
    subprocess.run(["node", str(path), base, gym], check=True, timeout=120)
