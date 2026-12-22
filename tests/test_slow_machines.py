"""A small worker (a Jetson) next to a big one: course checks go to the big one first, Triton jobs never
reach a machine that says it has no Triton, and a submission says when its machine is busy."""

import time

import pytest

from gymhub import routing
from gymhub.board import workers
from tests.test_board_auth import H, board, client, sign_in  # noqa: F401  (fixture)

pytestmark = pytest.mark.workers_only

GPU = {"arch": "aarch64", "gpus": [{"name": "GPU"}], "tools": ["g++", "nvcc"], "bundles": True}
JETSON = {**GPU, "cpus": 6, "triton": False}
SPARK = {**GPU, "cpus": 20, "triton": True}


def _machine(board, owner, name, caps):
    token = owner.post("/api/workers", json={"name": name}, headers=H).json()["token"]
    machine = client(board)
    machine.headers.update({"Authorization": f"Bearer {token}"})
    machine.post("/v1/worker/heartbeat", json={"name": name, "capabilities": caps, "gyms": ["algo", "triton"]})
    return machine, token.split("_")[1]


def _setup(board, **machines):
    owner = client(board)
    sign_in(owner, "owner")
    board.store.set("gyms", "algo", {"id": "algo", "title": "Algo", "requires": {"gpu": False}})
    board.store.set("problems", "algo__p", {"gym": "algo", "slug": "p", "langs": ["python"]})
    found = {name: _machine(board, owner, name, caps) for name, caps in machines.items()}
    uid = board.store.get("workers", next(iter(found.values()))[1])["owner_uid"]
    return owner, uid, found


def _check(board, uid, age=0, **extra):
    board.store.set("jobs", "check", {"gym": "cpp", "slug": "", "lang": "", "action": "validate", "status": "queued", "uid": uid,
                                      "isolated": True, "created_at": time.time() - age, "bundle": {"sha": "x", "key": "k", "version": 1},
                                      "requires": {"gpu": False, "tools": ["g++"]}, **extra})
    workers._online_runners["store"] = None  # another instance's 30 s old list is not what is tested
    workers._idle_checked.clear()  # nor the pause between an idle machine's looks at the queue


def _lease(machine):
    return machine[0].post("/v1/worker/lease", json={"gyms": ["algo", "triton"]}).json()["job"]


def _submit(owner, **extra):
    reply = owner.post("/api/jobs", json={"gym": "algo", "slug": "p", "lang": "python", "action": "test", "code": "x", **extra}, headers=H)
    assert reply.status_code == 200, reply.text
    return reply.json()


def test_a_course_check_goes_to_the_big_machine(board):
    _, uid, m = _setup(board, jetson=JETSON, spark=SPARK)
    _check(board, uid)
    assert _lease(m["jetson"]) is None
    assert _lease(m["spark"])["id"] == "check"


def test_the_small_machine_checks_when_nobody_better_can(board):
    _, uid, m = _setup(board, jetson=JETSON, spark=SPARK)
    # the big one is online but has not taken it for five minutes
    _check(board, uid, age=workers.FASTER_MACHINE_HEAD_START + 1)
    assert _lease(m["jetson"])["id"] == "check"
    # the big one is offline
    board.store.set("runners", m["spark"][1], {"heartbeat_at": time.time() - 3600}, merge=True)
    _check(board, uid)
    assert _lease(m["jetson"])["id"] == "check"
    # the big one is online but lacks what the course needs
    board.store.set("runners", m["spark"][1], {"heartbeat_at": time.time(), "capabilities": {**SPARK, "tools": []}}, merge=True)
    _check(board, uid)
    assert _lease(m["jetson"])["id"] == "check"


def test_similar_or_unknown_machines_do_not_wait_for_each_other(board):
    _, uid, m = _setup(board, a={**SPARK, "cpus": 16}, b=SPARK, old=GPU)
    for name in ("a", "b", "old"):
        _check(board, uid)
        assert _lease(m[name])["id"] == "check", name


def test_the_owners_runs_do_not_wait_for_the_big_machine(board):
    owner, _, m = _setup(board, jetson=JETSON, spark=SPARK)
    job = _submit(owner)["id"]
    assert _lease(m["jetson"])["id"] == job


def test_triton_needs_a_machine_with_triton():
    gym = {"requires": {"gpu": True}, "langs": [{"id": "triton"}]}
    needs = routing.requirements("triton", gym, "triton")
    assert routing.unmet(JETSON, needs) == "Triton"
    assert routing.unmet(SPARK, needs) is None
    assert routing.unmet(GPU, needs) is None  # a runner from before it was reported
    assert routing.requirements("triton", gym, "") == needs  # "can this course run?" on the Home page
    assert routing.unmet(JETSON, routing.requirements("gpu", {"requires": {"gpu": True}}, "cuda")) is None


def test_a_submission_says_its_machine_is_busy(board):
    owner, uid, m = _setup(board, jetson=JETSON)
    assert "warning" not in _submit(owner)
    board.store.set("jobs", "check", {"gym": "cpp", "action": "validate", "status": "running", "runner": m["jetson"][1], "uid": uid,
                                      "lease_expires_at": time.time() + 600, "created_at": time.time()})
    auto = _submit(owner)["warning"]
    assert auto.startswith("jetson is busy checking a course")
    pinned = _submit(owner, target={"runner": m["jetson"][1]})["warning"]
    assert pinned.startswith("jetson is busy checking a course") and "Auto" in pinned
    # a free machine takes Auto jobs, so nothing to say; the pinned job still waits
    m["spark"] = _machine(board, owner, "spark", SPARK)
    assert "warning" not in _submit(owner)
    assert "busy" in _submit(owner, target={"runner": m["jetson"][1]})["warning"]
