"""Browser lesson runs share the job queue, but never run a solve driver or award progress."""

import sys
import time
from unittest.mock import MagicMock

import pytest

from gymhub import jobqueue, routing
from gymhub.runner import modal_rattle
from tests.test_board_auth import H, board  # noqa: F401
from tests.test_workspaces import _setup


PROGRAM = {"gym": "rattle", "lang": "rattle", "slug": "first_program", "action": "rattle_lesson",
           "code": 'fn main() { println!("hello"); }'}
CAPS = {"bundles": True, "rattle_modal": True, "rattle_lessons": True}


@pytest.fixture
def users(board):
    users = _setup(board)
    board.store.set("gyms", "rattle", {
        "title": "Rattle", "source": "bundle", "owner_uid": "g_1", "bundle": {"sha": "a" * 64},
        "visibility": "public", "version": 1, "updated_at": time.time(), "langs": [{"id": "rattle"}],
    })
    for slug, kind, langs in [("first_program", "lesson", []), ("space_left", "code", ["rattle"])]:
        board.store.set("problems", "rattle__" + slug, {"gym": "rattle", "slug": slug, "kind": kind, "langs": langs})
    return users


def test_lesson_requires_permission_and_a_compatible_runner(board, users):
    owner, ann, _ = users
    for bad in ({"code": " "}, {"lang": "rust"}, {"gym": "algo"}, {"slug": "space_left"},
                {"target": {"runner": "local"}}, {"action": "run"}):
        assert ann.post("/api/jobs", json={**PROGRAM, **bad}, headers=H).status_code == 400
    board.store.set("runners", "old", {"heartbeat_at": time.time(), "capabilities": {**CAPS, "rattle_lessons": False}})
    assert ann.post("/api/jobs", json=PROGRAM, headers=H).status_code == 503
    owner.put("/api/admin/settings", json={"members_can_run": False}, headers=H)
    assert ann.post("/api/jobs", json=PROGRAM, headers=H).status_code == 403
    assert not board.store.where("jobs", "status", "queued")


def test_lesson_run_is_private_ungraded_and_modal_only(board, users):
    owner, ann, bob = users
    store = board.store
    store.set("runners", "modal", {"heartbeat_at": time.time(), "capabilities": CAPS})
    request = {**PROGRAM, "options": {"review": True, "cases": [{"n": 3}], "runs": 10}}
    jid = ann.post("/api/jobs", json=request, headers=H).json()["id"]
    assert bob.get(f"/api/jobs/{jid}").status_code == 404
    native = {"bundles": True, "sandbox": True, "arch": "x86_64", "tools": ["rattle"], "avx2": True, "os": "linux"}
    for caps in (native, {**CAPS, "rattle_lessons": False}, {**native, "rattle_lessons": True}):
        assert jobqueue.lease(store, [], "other", capabilities=caps) is None
    job = jobqueue.lease(store, [], "modal", capabilities=CAPS)
    assert job["id"] == jid and job["rattle_lesson"] and job["isolated"]
    assert job["action"] == "run" and job["code"] == PROGRAM["code"] and job["options"] == {}
    assert "user_progress" not in job
    assert jobqueue.complete(store, jid, "modal", {"status": "done", "ok": True, "output": "hello"},
                             user_progress={"ignored": True}, lease_id=job["lease_id"])
    assert ann.get(f"/api/jobs/{jid}").json()["output"] == "hello"
    assert store.get("jobs", jid)["code"] is None
    assert not store.where("workspaces", "uid", job["uid"])
    assert not store.where("user_progress", "uid", job["uid"])

    queued = owner.post("/api/jobs", json=PROGRAM, headers=H).json()["id"]
    assert store.get("jobs", queued)["isolated"]
    owner.post(f"/api/jobs/{queued}/cancel", headers=H)
    assert store.get("jobs", queued)["code"] is None
    interrupted = ann.post("/api/jobs", json=PROGRAM, headers=H).json()["id"]
    assert jobqueue.lease(store, [], "modal", capabilities=CAPS)["id"] == interrupted
    ann.post(f"/api/jobs/{interrupted}/cancel", headers=H)
    store.set("jobs", interrupted, {"lease_expires_at": time.time() - 1}, merge=True)
    jobqueue.sweep(store)
    assert store.get("jobs", interrupted)["code"] is None

    ordinary = {**PROGRAM, "slug": "space_left", "action": "run", "options": {"rattle_lesson": True}}
    normal = ann.post("/api/jobs", json=ordinary, headers=H).json()["id"]
    assert not store.get("jobs", normal).get("rattle_lesson")


def test_modal_lesson_stages_source_separately_from_the_command(monkeypatch):
    modal = MagicMock()
    monkeypatch.setitem(sys.modules, "modal", modal)
    monkeypatch.setattr(modal_rattle, "image_ref", lambda: "prebuilt")
    box = modal.Sandbox.create.return_value
    box.exec.return_value.poll.return_value = 0

    def inspect_upload(sandbox, folder):
        assert sandbox is box
        assert {path.name for path in folder.iterdir()} == {"gymkit", "main.rt"}
        assert (folder / "main.rt").read_text() == PROGRAM["code"]

    monkeypatch.setattr(modal_rattle, "_upload", inspect_upload)
    monkeypatch.setattr(modal_rattle, "_read", lambda *args: "hello")
    job = {**PROGRAM, "action": "run", "isolated": True, "rattle_lesson": True, "bundle": {"sha": "abc"},
           "requires": routing.requirements("rattle", None, "rattle")}
    for change in ({"action": "test"}, {"target": {"runner": "here"}}, {"isolated": False}):
        with pytest.raises(ValueError):
            modal_rattle.run(None, {**job, **change}, lambda text: False, 300)
    assert modal_rattle.run(None, job, lambda text: False, 300) == ("hello", True, 0, None)
    assert modal.Sandbox.create.call_args.kwargs["block_network"]
    assert box.exec.call_args.args[-1] == modal_rattle.LESSON_RUNNER
    assert PROGRAM["code"] not in str(box.exec.call_args)
    box.terminate.assert_called_once()
