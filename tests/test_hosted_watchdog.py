"""Exercise the actual poll entrypoint without a Modal account or provider calls."""

import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from gymhub.envtasks import hosted_worker


@pytest.fixture
def controller(monkeypatch):
    # Import the deployment script using inert decorators and an in-memory queue.
    app = SimpleNamespace(function=lambda **kwargs: lambda f: f)
    image = SimpleNamespace(pip_install=lambda *args: image, add_local_file=lambda *args: image)
    modal = SimpleNamespace(is_local=lambda: True, App=lambda _: app, Period=lambda **kw: None,
                            Image=SimpleNamespace(debian_slim=lambda **kw: image),
                            Secret=SimpleNamespace(from_name=lambda _: None))
    monkeypatch.setitem(sys.modules, "modal", modal)
    monkeypatch.setitem(sys.modules, "hosted_worker", hosted_worker)
    monkeypatch.setattr(sys, "path", list(sys.path))
    monkeypatch.setenv("GYMHUB_HOSTED_BOARD_URL", "https://board.example/")
    monkeypatch.setenv("GYMHUB_HOSTED_DISPATCH_KEY", "test-dispatch-only")
    path = Path(__file__).resolve().parents[1] / "deploy/modal/hosted_agents.py"
    spec = importlib.util.spec_from_file_location("test_controller", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    queue, events = [], []

    def post(path, body, token):
        if path == "/api/env/hosted-worker/poll":
            return {"runs": queue}
        events.append(("ack", path.split("/")[-2]))
        if "lost-ack" in path:
            raise TimeoutError("private response")

    def spawn(sid, rid):
        events.append(("launch", rid))
        if rid == "lost-launch":
            raise TimeoutError("private provider detail")

    def confirm(provider, sandbox):
        events.append(("stop", sandbox))
        return sandbox != "pending"

    module.post = post
    module.supervise = SimpleNamespace(spawn=spawn)
    monkeypatch.setattr(hosted_worker, "stop_confirmed", confirm)
    return module, queue, events


def run(rid, state):
    return {"id": rid, "session_id": "private-session", "state": state, "sandbox_id": rid}


def test_one_interrupted_dispatch_does_not_starve_cleanup_or_other_seats(controller):
    module, queue, events = controller
    queue.extend([run("lost-launch", "queued"), run("lost-ack", "failed"), run("pending", "stopped"),
                  run("done", "completed"), run("next", "queued"), run("other", "running")])
    with pytest.raises(RuntimeError, match="2 hosted operations") as failure:
        module.poll()
    assert failure.value.__context__ is None
    assert "private" not in str(failure.value)
    assert events == [("stop", "lost-ack"), ("ack", "lost-ack"), ("stop", "pending"),
                      ("stop", "done"), ("ack", "done"), ("launch", "lost-launch"), ("launch", "next")]
    # A lost response can mean the first request succeeded. Re-read the board
    # instead of resubmitting either operation from the old snapshot.
    queue[:] = [run("lost-launch", "starting"), run("pending", "stopped")]
    events.clear()
    assert module.poll() == "https://board.example"
    assert events == [("stop", "pending")]


def test_no_dispatch_after_lost_board_response(controller):
    module, _, events = controller

    def unavailable(*args):
        raise TimeoutError("private control request")

    module.post = unavailable
    with pytest.raises(RuntimeError, match="poll failed") as failure:
        module.poll()
    assert failure.value.__suppress_context__
    assert "private" not in str(failure.value)
    assert not events
