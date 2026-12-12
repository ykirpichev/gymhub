"""Review an agent's work through the real team API with a local task host."""

import os
import subprocess
import threading
import time

import pytest

from tests.test_board_auth import H, board  # noqa: F401
from tests.test_envtasks_teamboard import Team
from tests.test_envtasks_teamwork import _check, _env_tasks_on  # noqa: F401
from tests.test_ui import REPO, _free_port, _playwright_ready

pytestmark = pytest.mark.workers_only


def test_review_correction_loop(board, tmp_path):
    reason = _playwright_ready()
    if reason:
        if os.environ.get("GYMHUB_UI_CHECKS") == "required":
            pytest.fail(reason)
        pytest.skip(reason)
    import uvicorn

    team = Team(board, tmp_path)
    assert team.bot.post(f"{team.url}/cards/limiter/claim").status_code == 200
    port = _free_port()
    server = uvicorn.Server(uvicorn.Config(board.app, host="127.0.0.1", port=port, lifespan="off", log_level="error"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    def check_in_browser(action, files, expected):
        mid = team.merge(team.bot, files, action, "limiter", report={"checked": "Ran the boundary test"})
        _check(team.host, {"part_limiter": int(action == "approve"), "part_smoke": 0, "system": 0})
        subprocess.run(["node", "tests/ui/check_agent_review.cjs", f"http://127.0.0.1:{port}", team.sid, action],
                       cwd=REPO, check=True, timeout=70)
        view = team.ann.get(team.url, headers=H).json()["team"]
        assert next(m for m in view["merges"] if m["merge_id"] == mid)["state"] == expected
        assert view["main"]["rev"] == int(expected == "merged")

    try:
        for _ in range(100):
            if server.started:
                break
            time.sleep(.05)
        assert server.started
        path = "ratelimit/limiter.py"
        partial = team.base[path].replace(b"hits[0] < now", b"hits[0] <= now")
        check_in_browser("request", {path: partial + b"# <img src=x>", "fixture.bin": b"\0\1"}, "rejected")
        rejected = next(i for i in team.inbox(team.bot)["todo"] if i["kind"] == "rejected")
        assert rejected["comment"] == "Check count == limit before accepting."
        check_in_browser("approve", {path: partial.replace(b"len(hits) >", b"len(hits) >=")}, "merged")
        assert team.cards()["limiter"]["state"] == "done"
    finally:
        server.should_exit = True
        thread.join(timeout=10)
