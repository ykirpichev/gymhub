"""The Compute page on a hosted board with workers only (prod, 2026-12-03): each person sees their own
workers with their own machines' state, an admin sees everyone's apart, and what removed workers, old
pool bridges, dispatchers and direct runners left behind is listed nowhere, offered nowhere, and cleaned up."""

import time

import pytest

from gymhub.board import workers
from tests.test_board_auth import H, board, client, sign_in  # noqa: F401  (fixture)

pytestmark = pytest.mark.workers_only

ORIN = {"gpus": [{"name": "Orin (nvgpu)", "compute_capability": "8.7"}], "cuda": "12.6", "cpus": 6, "memory_gb": 7, "tools": ["g++"]}
GB10 = {"gpus": [{"name": "NVIDIA GB10", "compute_capability": "12.1"}], "cuda": "13.2", "cpus": 20, "memory_gb": 122,
        "tools": ["g++", "nvcc"], "image": "worker:cuda"}


def _worker(board, who_client, name, caps=None):
    code = who_client.post("/api/my/workers/registration", json={"name": name}, headers=H).json()["code"]
    token = client(board).post("/v1/register", json={"code": code}).json()["token"]
    machine = client(board)
    machine.headers.update({"Authorization": f"Bearer {token}"})
    if caps is not None:
        machine.post("/v1/worker/heartbeat", json={"gyms": ["algo"], "capabilities": caps, "gpu": caps["gpus"][0]["name"] if caps.get("gpus") else "unknown"})
    return machine, token.split("_")[1]


def _setup(board):
    owner = client(board)
    sign_in(owner, "owner")
    owner.put("/api/admin/settings", json={"allowed_domains": ["example.com", "school.edu"], "members_can_run": True}, headers=H)
    ann = client(board)
    sign_in(ann, "ann")
    return owner, ann


def _legacy(board):
    """What prod held: a removed old-install jetson, a removed spark whose token once ran on the jetson,
    a blank doc left by removing a worker that never connected, a direct runner grading through the
    pool (spark-10dc), all with no live worker."""
    store = board.store
    for worker_id, name in (("aaa", "jetson"), ("bbb", "spark")):
        store.set("workers", worker_id, {"name": name, "owner_uid": "g_x", "owner_email": "owner@example.com", "revoked": True})
        store.set("runners", worker_id, {"name": name, "worker_id": worker_id, "capabilities": ORIN, "heartbeat_at": 0,
                                         "owner_email": "owner@example.com"})
    store.set("runners", "ccc", {"heartbeat_at": 0})
    store.set("runners", "spark-10dc", {"name": "spark-10dc", "heartbeat_at": time.time(), "gyms": ["algo"],
                                        "capabilities": {"gpus": [], "tools": ["g++"], "pool": {"actions": ["run", "test"], "dispatch_only": True,
                                                         "list": [{"name": "jetson", "gpus": [{"name": "Orin"}], "own": True}]}}})


def test_owner_sees_own_workers_with_their_own_specs(board):
    owner, ann = _setup(board)
    _worker(board, owner, "spark", GB10)
    _worker(board, owner, "jetson")  # added, never connected
    _worker(board, ann, "ann-laptop", {"gpus": [], "tools": ["g++"], "cpus": 8})
    _legacy(board)
    mine = owner.get("/api/my/workers").json()["workers"]
    assert [(w["name"], w["online"], w["connected"]) for w in mine] == [("spark", True, True), ("jetson", False, False)]
    assert mine[0]["capabilities"]["gpus"][0]["name"] == "NVIDIA GB10" and mine[0]["last_seen"]
    # The pill and the summary: only the owner's own machines, never Ann's, never the legacy ones.
    assert [r["name"] for r in owner.get("/api/overview").json()["runners"]] == ["spark"]
    assert [r["name"] for r in owner.get("/api/runners").json()["runners"]] == ["spark"]
    assert [r["name"] for r in ann.get("/api/runners").json()["runners"]] == ["ann-laptop"]


def test_admin_sees_every_worker_apart_and_not_removed_ones(board):
    owner, ann = _setup(board)
    _worker(board, owner, "spark", GB10)
    _worker(board, ann, "ann-laptop", {"gpus": [], "tools": ["g++"]})
    bridge = owner.post("/api/workers", json={"name": "old-dispatcher"}, headers=H).json()
    m = client(board)
    m.headers.update({"Authorization": f"Bearer {bridge['token']}"})
    m.post("/v1/worker/heartbeat", json={"gyms": ["algo"], "capabilities": {"gpus": [], "tools": [], "dispatch_only": True}})
    _legacy(board)
    listed = owner.get("/api/workers").json()
    assert sorted((w["name"], w["owner_email"], w["online"]) for w in listed["workers"]) == [
        ("ann-laptop", "ann@example.com", True), ("spark", "owner@example.com", True)]
    assert [w["name"] for w in listed["legacy"]] == ["old-dispatcher"]
    assert "old-dispatcher" not in [w["name"] for w in owner.get("/api/my/workers").json()["workers"]]
    assert ann.get("/api/workers").status_code == 403


def test_run_on_offers_only_own_workers(board):
    owner, ann = _setup(board)
    _worker(board, owner, "spark", GB10)
    _worker(board, ann, "ann-laptop", {"gpus": [], "tools": ["g++"]})
    _legacy(board)
    board.store.set("problems", "algo__p", {"gym": "algo", "slug": "p", "title": "P"})
    board.store.set("gyms", "algo", {"title": "Algo", "visibility": "public"})
    names = lambda c: [(x["name"], x["kind"], x["hardware"]) for x in c.get("/api/run-targets?gym=algo&slug=p&lang=python").json()["choices"]]  # noqa: E731
    assert names(owner) == [("spark", "runner", "NVIDIA GB10")]
    assert names(ann) == [("ann-laptop", "runner", "CPU ?")]
    job = {"gym": "algo", "slug": "p", "lang": "python", "action": "run", "code": "x"}
    for target in ({"runner": "spark-10dc"}, {"pool_machine": "jetson"}):
        assert owner.post("/api/jobs", json={**job, "target": target}, headers=H).status_code == 400


def test_removing_a_worker_leaves_no_row(board):
    owner, _ann = _setup(board)
    _m, never = _worker(board, owner, "jetson")  # never connected
    _m2, seen = _worker(board, owner, "spark", GB10)
    for worker_id in (never, seen):
        assert owner.delete(f"/api/my/workers/{worker_id}", headers=H).status_code == 200
        assert board.store.get("runners", worker_id) is None
    assert owner.get("/api/my/workers").json()["workers"] == []
    assert owner.get("/api/overview").json()["runners"] == []


def test_cleanup_deletes_what_nothing_uses(board):
    owner, ann = _setup(board)
    _m, live = _worker(board, owner, "spark", GB10)
    _legacy(board)
    store = board.store
    store.set("runners", "old-direct", {"name": "spark-old", "heartbeat_at": time.time() - 3 * 86400, "capabilities": {"gpus": []}})
    store.delete("settings", "runners_cleanup")
    deleted = workers.prune_runners(store)
    assert sorted(deleted) == ["aaa", "bbb", "ccc", "old-direct"]  # spark-10dc is still online: hidden, kept until it stops
    assert store.get("runners", live) is not None
    assert workers.prune_runners(store) == []  # once per cleanup version
    assert ann.post("/api/workers/cleanup", headers=H).status_code == 403
    store.set("runners", "spark-10dc", {"heartbeat_at": 0}, merge=True)
    assert owner.post("/api/workers/cleanup", headers=H).json()["deleted"] == ["spark-10dc"]
