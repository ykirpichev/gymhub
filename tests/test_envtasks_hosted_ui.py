"""Exercise the real board and ledger in a browser with a local stand-in for Modal."""

import os
import subprocess
import threading
import time

import pytest

from gymhub.envtasks import hosted_runs as runs, teamboard, teamwork
from tests.test_board_auth import board  # noqa: F401
from tests.test_envtasks_hosted_execution import live, running  # noqa: F401
from tests.test_envtasks_remote import _env  # noqa: F401
from tests.test_ui import REPO, _free_port, _playwright_ready

pytestmark = pytest.mark.workers_only


def test_hosted_controls(live):
    reason = _playwright_ready()
    if reason:
        if os.environ.get("GYMHUB_UI_CHECKS") == "required":
            pytest.fail(reason)
        pytest.skip(reason)
    import uvicorn

    t = live
    session = t.store.get("sessions", t.sid)
    teamwork.set_roles(t.store, session, t.uid, {
        mid: ["lead"] if mid == t.uid else ["worker"] for mid in session["team"]["roles"]})
    session = t.store.get("sessions", t.sid)
    session["ide_url"] = "https://main.modal.host/attempt-secret/"
    session["team"]["workspaces"] = {t.uid: {"state": "ready", "rev": 0,
        "ide_url": "https://ide.modal.host/editor-secret/", "terminal_url": "https://term.modal.host/terminal-secret/"}}
    t.store.set("sessions", t.sid, session)
    port = _free_port()
    server = uvicorn.Server(uvicorn.Config(t.board.app, host="127.0.0.1", port=port, lifespan="off", log_level="error"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    try:
        for _ in range(100):
            if server.started:
                break
            time.sleep(.05)
        assert server.started
        with subprocess.Popen(["node", "tests/ui/check_hosted.cjs", f"http://127.0.0.1:{port}"], cwd=REPO) as browser:
            try:
                for _ in range(300):
                    doc = t.store.get(runs.COLLECTION, t.sid)
                    if doc or browser.poll() is not None:
                        break
                    time.sleep(.1)
                assert doc and len(doc["runs"]) == 1
                assert "reviewer" in t.store.get("sessions", t.sid)["team"]["roles"][t.uid]
                run = next(iter(doc["runs"].values()))
                assert run["model"] == "kimi-k3-1-pro" and doc["budget_nano"] == 4_000_000_000
                running(t, run["id"])
                req = runs.reserve(t.store, t.sid, run["id"], "first", 8192)
                runs.settle(t.store, t.sid, req, {"prompt_tokens": 1000, "completion_tokens": 100})
                runs.reserve(t.store, t.sid, run["id"], "second", 8192)
                teamboard.say(t.store, t.store.get("sessions", t.sid), run["seat"], "Checking rounding <tests>")
                assert browser.wait(timeout=50) == 0
                doc = t.store.get(runs.COLLECTION, t.sid)
                assert len(doc["runs"]) == 1 and doc["runs"][run["id"]]["state"] == "stopped"
                assert doc["spent_nano"] == 3_000_000 and doc["reserved_nano"] == 2_179_072_000
            finally:
                if browser.poll() is None:
                    browser.terminate()
    finally:
        server.should_exit = True
        thread.join(timeout=5)
