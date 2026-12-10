"""Mixed-version safety: benchmark work never reaches a legacy grader or pool."""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from gymhub import jobqueue, routing
from gymhub.envtasks import modalhost
from gymhub.runner.agent import Runner
from gymhub.store import SqliteStore
from tests.test_board_auth import H, board, client, sign_in  # noqa: F401


CAP = "benchmark/git_patch@1"
ENVELOPES = [
    {"action": "benchmark_verify_v1"},
    {"action": "benchmark_future_v2", "requires": {}},
    {"action": "verify_env", "requires": {"task_host": True, "benchmark": CAP}},
    {"action": "test", "requires": {"benchmark": CAP}},
    {"action": "session_start", "requires": {"benchmark": None}},
    {"action": "save", "requires": {"benchmark": False}},
]


@pytest.mark.parametrize("capabilities", [None, {}, {"task_host": True}, {"benchmarks": ["benchmark/snapshot@1"]},
                                          {"benchmarks": ["benchmark/git_patch@2"]}, {"benchmarks": CAP}])
def test_legacy_wrong_artifact_and_wrong_version_are_not_capable(capabilities):
    assert routing.unmet(capabilities, {"benchmark": CAP})


@pytest.mark.parametrize("requirement", [None, False, [], {}, "", "benchmark/future@1", "benchmark/git_patch@2"])
def test_invalid_or_future_requirement_fails_closed(requirement):
    assert routing.unmet({"benchmarks": [requirement]}, {"benchmark": requirement})


@pytest.mark.parametrize("capability", sorted(routing.BENCHMARK_CAPABILITIES))
def test_exact_capability_match_does_not_enable_dispatch(capability):
    caps = {"benchmarks": [capability]}
    job = {"action": "benchmark_verify_v1", "requires": {"benchmark": capability}}
    assert routing.unmet(caps, job["requires"]) is None
    assert routing.refuses(caps, job)


@pytest.mark.parametrize("envelope", ENVELOPES)
@pytest.mark.parametrize("caps", [None, {"task_host": True, "remote_sessions": True, "bundles": True,
                                      "benchmarks": [CAP], "pool": {"actions": ["test"], "machines": 1}}])
def test_queue_skips_benchmark_and_still_leases_legacy_job(tmp_path, envelope, caps):
    store = SqliteStore(tmp_path / "queue.db")
    blocked = {"gym": "algo", "slug": "p", "status": "queued", "created_at": 1, **envelope}
    store.set("jobs", "blocked", blocked)
    store.set("jobs", "legacy", {"gym": "algo", "slug": "p", "action": "test",
                                  "status": "queued", "created_at": 2})
    assert jobqueue.lease(store, ["algo"], "worker", capabilities=caps)["id"] == "legacy"
    assert store.get("jobs", "blocked") == blocked


@pytest.mark.parametrize("envelope", ENVELOPES)
def test_runner_rejects_before_reading_legacy_fields_or_fetching_files(envelope):
    backend = Mock()
    runner = SimpleNamespace(backend=backend, current_job="previous", _adapter_for=Mock())
    # No slug/gym is intentional: rejection must happen before legacy dispatch even parses it.
    Runner.run_job(runner, {"id": "blocked", **envelope})
    runner._adapter_for.assert_not_called()
    backend.complete.assert_called_once_with("blocked", {"status": "error", "ok": False,
                                                         "output": routing.BENCHMARK_UNAVAILABLE + "\n"})
    assert runner.current_job is None


@pytest.mark.parametrize("envelope", ENVELOPES)
def test_modal_rejects_before_snapshot_fetch_or_workspace_creation(tmp_path, monkeypatch, envelope):
    backend = Mock()
    verify = Mock(side_effect=AssertionError("legacy verification must not run"))
    session = Mock(side_effect=AssertionError("workspace must not be created"))
    monkeypatch.setattr("gymhub.envtasks.taskhost.verify_job", verify)
    monkeypatch.setattr(modalhost, "session_job", session)
    result = modalhost._run(envelope, backend, tmp_path, {}, Mock())
    assert result == {"status": "error", "ok": False, "output": routing.BENCHMARK_UNAVAILABLE + "\n"}
    verify.assert_not_called()
    session.assert_not_called()
    assert backend.mock_calls == []


def test_worker_api_never_leases_benchmark_even_to_admin_claiming_capability(board):
    owner = client(board)
    sign_in(owner, "owner")
    token = owner.post("/api/workers", json={"name": "benchmark-host"}, headers=H).json()["token"]
    worker = client(board)
    worker.headers.update({"Authorization": f"Bearer {token}"})
    assert worker.post("/v1/worker/heartbeat", json={"gyms": ["algo"], "capabilities": {
        "task_host": True, "remote_sessions": True, "benchmarks": [CAP]}}).status_code == 200
    for index, envelope in enumerate(ENVELOPES):
        board.store.set("jobs", str(index), {"gym": "algo", "slug": "p", "status": "queued", **envelope})
    response = worker.post("/v1/worker/lease", json={"gyms": ["algo"]})
    assert response.status_code == 200
    assert response.json()["job"] is None
    assert len(board.store.where("jobs", "status", "queued")) == len(ENVELOPES)


@pytest.mark.parametrize("requires", ["benchmark", ["benchmark"], [], "", False, 0, 1])
def test_malformed_requirements_cannot_block_following_jobs(tmp_path, requires):
    store = SqliteStore(tmp_path / "malformed.db")
    bad = {"gym": "algo", "action": "test", "status": "queued", "created_at": 1, "requires": requires}
    store.set("jobs", "bad", bad)
    store.set("jobs", "good", {"gym": "algo", "action": "test", "status": "queued", "created_at": 2})
    assert routing.unmet(None, requires)
    assert jobqueue.lease(store, ["algo"], "worker")["id"] == "good"
    assert store.get("jobs", "bad") == bad


@pytest.mark.parametrize("envelope", ENVELOPES)
@pytest.mark.parametrize("status", ["running", "benchmark_running"])
@pytest.mark.parametrize("via_api", [False, True])
def test_legacy_writes_refuse_existing_benchmark_jobs(board, monkeypatch, envelope, status, via_api):
    owner = client(board)
    sign_in(owner, "owner")
    token = owner.post("/api/workers", json={"name": "legacy-write-guard"}, headers=H).json()["token"]
    worker_id = token.split("_")[1]
    worker = client(board)
    worker.headers.update({"Authorization": f"Bearer {token}"})
    before = {"gym": "algo", "slug": "p", "status": status, "runner": worker_id,
              "lease_id": "lease", "lease_expires_at": 999, "output": "unchanged", **envelope}
    board.store.set("jobs", "blocked-write", before)

    def forbidden(*args, **kwargs):
        pytest.fail("a benchmark job reached legacy completion side effects")

    monkeypatch.setattr("gymhub.envtasks.service.finish", forbidden)
    monkeypatch.setattr("gymhub.envtasks.remote.job_done", forbidden)
    monkeypatch.setattr(jobqueue, "record_solve", forbidden)
    monkeypatch.setattr("gymhub.health.log_finished", forbidden)
    final = {"status": "done", "ok": True, "output": "untrusted result"}
    if via_api:
        response = worker.post("/v1/worker/jobs/blocked-write/update", json={"lease_id": "lease", "output": "changed"})
        assert response.status_code == 200 and response.json() == {"stop": True}
        assert worker.post("/v1/worker/jobs/blocked-write/complete", json={"lease_id": "lease", "final": final}).status_code == 409
    else:
        assert jobqueue.update(board.store, "blocked-write", worker_id, "changed", "lease") is True
        assert jobqueue.complete(board.store, "blocked-write", worker_id, final, lease_id="lease") is False
    assert board.store.get("jobs", "blocked-write") == before


@pytest.mark.parametrize("status", [None, "queued", "unknown", "benchmark_running", "benchmark_finishing", "done", "error", "cancelled"])
def test_legacy_completion_only_accepts_running_jobs(tmp_path, status):
    store = SqliteStore(tmp_path / "states.db")
    before = {"gym": "algo", "action": "run", "status": status, "runner": "worker", "lease_id": "lease"}
    store.set("jobs", "state", before)
    assert jobqueue.complete(store, "state", "worker", {"status": "done", "ok": True}, lease_id="lease") is False
    assert store.get("jobs", "state") == before
