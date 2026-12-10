"""Reject an unsafe combined tree without stranding the team's merge queue."""

import pytest

from gymhub.blobs import open_blobs
from gymhub.envtasks import teamwork
from tests.test_board_auth import board  # noqa: F401
from tests.test_envtasks_teamwork import _env_tasks_on, _merge, _setup  # noqa: F401


@pytest.mark.parametrize("ancestor", [("l", "destination"), ("f", 0o644, b"file")])
def test_invalid_combined_snapshot_does_not_block_later_merge(board, tmp_path, ancestor):
    sid, ann, _eve, _outsider, host, base, _ann_id, _eve_id = _setup(board, tmp_path)
    blobs = open_blobs()
    main = {name: ("f", 0o644, data) for name, data in base.items()}
    main["alias"] = ancestor
    blobs.put("review-main.tar", teamwork.pack(main))
    session = board.store.get("sessions", sid)
    session["team"]["main"].update(rev=1, snapshot_key="review-main.tar")
    board.store.set("sessions", sid, session)
    # Each branch is valid separately; their file-level merge puts a child under a link/file.
    bad = _merge(ann, sid, {**base, "alias/child": b"new"}, "invalid-combined")
    assert bad.status_code == 200, bad.text
    rejected = bad.json()["merge"]
    assert rejected["state"] == "error"
    assert "beneath" in board.store.get("merges", rejected["merge_id"])["error"]
    current = board.store.get("sessions", sid)
    assert current["team"]["main"] == session["team"]["main"]
    assert current["team"].get("checks", 0) == 0
    assert not board.store.where("jobs", "merge_id", rejected["merge_id"])

    good = _merge(ann, sid, {**base, "safe.txt": b"new"}, "valid-next")
    assert good.status_code == 200, good.text
    accepted = good.json()["merge"]
    assert accepted["state"] == "checking"
    assert board.store.get("sessions", sid)["team"]["checks"] == 1
    job = host.post("/v1/worker/lease", json={"gyms": []}).json()["job"]
    assert job["merge_id"] == accepted["merge_id"]
