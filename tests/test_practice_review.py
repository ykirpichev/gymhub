"""Exercise the real session, grading and private solution comparison routes."""
import sys

import pytest

from gymhub import packages
from gymhub.envtasks import catalog, practice_review, snapshot
from tests.test_board_auth import H, board  # noqa: F401
from tests.test_envtasks_rosters import _agent_client, _team, _token
from tests.test_envtasks_sessions import _env_tasks_on, _host, _setup, _submit, _workspace  # noqa: F401

pytestmark = [pytest.mark.workers_only, pytest.mark.skipif(sys.version_info < (3, 11), reason="env tasks")]


def test_review_only_returns_the_two_personal_solutions(board, tmp_path):
    _, owner, ann, eve = _setup(board, tmp_path)
    catalog.publish(board.store, packages.load("terminal"))
    host = _host(board, owner)
    bot = _team(ann, include_me=False, agents=["Bot"])
    agent = _agent_client(board, _token(ann, bot["entrant_id"], "bot")["token"])
    ids = []
    for index, entrant in enumerate(("", bot["entrant_id"])):
        session = ann.post("/api/env/sessions", headers=H, json={
            "gym": "terminal", "slug": "retry_storm", "entrant_id": entrant,
        }).json()["session"]
        ids.append(session["session_id"])
        data = _workspace({"inference_client/retry.py": f"attempt = {index}\n".encode(),
                           "debug.py": b"private notes\n", ".env": b"private\n"})
        assert _submit(ann, ids[-1], data).status_code == 200
        job = host.post("/v1/worker/lease", json={"gyms": []}).json()["job"]
        final = {"status": "done", "ok": True, "result": {"status": "passed" if index else "failed",
                                                           "reward": index, "verify_ms": 500}}
        assert host.post(f"/v1/worker/jobs/{job['id']}/complete",
                         json={"final": final, "lease_id": job["lease_id"]}).status_code == 200
    rows = ann.get("/api/env/tasks/terminal/retry_storm", headers=H).json()["sessions"]
    assert {row["entrant"]["view"] for row in rows} == {"human", "agent"}
    assert all(row["reviewable"] and "usage" in row["result"] for row in rows)
    assert all("reviewable" not in row for row in agent.get("/api/env/tasks/terminal/retry_storm").json()["sessions"])
    url = f"/api/env/sessions/{ids[0]}/compare/{ids[1]}"
    response = ann.get(url, headers=H)
    assert response.status_code == 200 and response.headers["cache-control"] == "no-store"
    assert "private" not in response.text and "debug.py" not in response.text
    file, = response.json()["files"]
    assert file["path"] == "inference_client/retry.py"
    assert "-attempt = 0\n+attempt = 1" in file["diff"]
    assert eve.get(url, headers=H).status_code == owner.get(url, headers=H).status_code == 404
    assert agent.get(url).status_code == 403
    assert ann.get(url.replace(ids[1], ids[0]), headers=H).status_code == 404
    s = board.store.get("sessions", ids[1])
    sub = s["submission_id"]
    for collection, key, updates in [
        ("sessions", ids[1], {"member_uids": [s["uid"], "other"]}),
        ("sessions", ids[1], {"sponsors": {}}),
        ("sessions", ids[1], {"sponsors": {"bot": "other"}}),
        ("submissions", sub, {"slug": "other"}),
        ("results", sub, {"gym": "other"}),
        ("sessions", ids[1], {"competition_id": "weekly"}),
        ("sessions", ids[1], {"task_version_id": "earlier"}),
        ("sessions", ids[1], {"state": "running"}),
        ("results", sub, {"tier": "self_reported"}),
        ("results", sub, {"status": "infra_error"}),
        ("submissions", sub, {"session_id": ids[0]}),
        ("submissions", sub, {"snapshot_ref": "wrong"}),
    ]:
        initial = board.store.get(collection, key)
        board.store.set(collection, key, {**initial, **updates})
        assert ann.get(url, headers=H).status_code == 404
        board.store.set(collection, key, initial)
    from gymhub.blobs import open_blobs

    open_blobs().delete(board.store.get("submissions", sub)["snapshot_ref"])
    assert ann.get(url, headers=H).status_code == 409


def test_review_bounds_and_validates_content(tmp_path):
    from gymhub.blobs import FileBlobs
    from gymhub.envtasks.service import snapshot_key

    blobs = FileBlobs(tmp_path)
    a = snapshot.normalize(_workspace({"long.py": b"x\n" * 801, "file.py": b"\0", "same.py": b"ok\n"}))
    b = snapshot.normalize(_workspace({"new.py": b"hello", "same.py": b"ok\n"}))
    da, db = snapshot.digest(a), snapshot.digest(b)
    blobs.put(snapshot_key(da), a)
    blobs.put(snapshot_key(db), b)
    files = practice_review.compare(blobs, da, db, ["long.py", "file.py", "same.py", "new.py"])
    assert all("note" in f and "diff" not in f for f in files[:2])
    assert files[2]["status"] == "unchanged" and files[3]["status"] == "added"
    assert "+hello" in files[3]["diff"]
    blobs.put(snapshot_key(da), b)
    with pytest.raises(snapshot.BadSnapshot):
        practice_review.compare(blobs, da, db, ["same.py"])
