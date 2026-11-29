"""The board's default, workers only (no GYMHUB_POOLS): every run is graded by a worker, and a worker
grades only its owner's runs."""

import pytest

from tests.test_board_auth import H, board, client, sign_in  # noqa: F401  (fixture)
from tests.test_sharing import JOB, _lease, _setup

pytestmark = pytest.mark.workers_only


def test_a_worker_grades_only_its_owners_runs(board):
    _owner, ann, bob, machine, worker_id = _setup(board)
    assert ann.post(f"/api/my/workers/{worker_id}/sharing", json={"everyone": True}, headers=H).status_code == 409
    bob.post("/api/jobs", json=JOB, headers=H)
    assert _lease(machine) is None  # Bob's run waits for Bob's own worker
    own = ann.post("/api/jobs", json=JOB, headers=H).json()["id"]
    assert _lease(machine)["id"] == own


def test_sharing_from_before_counts_for_nothing(board):
    _owner, _ann, bob, machine, worker_id = _setup(board)
    board.store.set("workers", worker_id, {"shared_everyone": True}, merge=True)
    bob.post("/api/jobs", json=JOB, headers=H)
    assert _lease(machine) is None
    assert "anns" not in [r["name"] for r in bob.get("/api/overview").json()["runners"]]


def test_no_pool_bridge_or_dispatcher(board):
    owner, _ann, _bob, _machine, _id = _setup(board)
    assert owner.get("/api/me").json()["pools"] is False
    assert owner.post("/api/workers", json={"name": "bridge", "kind": "bridge"}, headers=H).status_code == 409
    assert owner.post("/api/pool/machine-codes", json={"name": "x"}, headers=H).status_code == 409
    assert owner.get("/api/pool/machines").json() == {"configured": False, "disabled": True, "machines": [], "can_add": False, "bridge": None}
    # A dispatcher registered before (or any runner grading through a pool) gets no jobs, its owner's neither.
    token = owner.post("/api/workers", json={"name": "old-dispatcher"}, headers=H).json()["token"]
    dispatcher = client(board)
    dispatcher.headers.update({"Authorization": f"Bearer {token}"})
    dispatcher.post("/v1/worker/heartbeat", json={"gyms": ["algo"], "capabilities": {"gpus": [], "tools": [], "dispatch_only": True}})
    owner.post("/api/jobs", json=JOB, headers=H)
    assert _lease(dispatcher) is None
