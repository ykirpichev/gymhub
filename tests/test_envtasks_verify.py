"""Environment tasks, M1 step 2: verification on a task host (ADR D1). A verify_env job is leased only
by a task host that an admin owns (anyone's submissions, trusted) or the submitter owns (their own,
self-reported); the snapshot reaches only the host holding the job; the first finished result stands."""

import os
import shutil
import sys
from pathlib import Path

import pytest

from gymhub import routing
from gymhub.envtasks import contracts, service, snapshot
from tests.test_board_auth import H, board, client, sign_in  # noqa: F401  (fixture)

pytestmark = pytest.mark.workers_only

REPO = Path(__file__).resolve().parents[1]
TASK_HOST = {"gpus": [], "tools": ["g++"], "arch": "x86_64", "task_host": True, "bundles": True}
PLAIN = {"gpus": [], "tools": ["g++"], "arch": "x86_64", "bundles": True}
def _tar() -> bytes:
    import io
    import tarfile

    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w") as tar:
        info = tarfile.TarInfo("main.py")
        info.size = 2
        tar.addfile(info, io.BytesIO(b"x\n"))
    return out.getvalue()


SNAP = snapshot.normalize(_tar())


def test_only_task_hosts_meet_the_requirement():
    requires = {"gpu": False, "tools": [], "task_host": True}
    assert routing.unmet(None, requires)  # an older runner that reports nothing never takes one
    assert routing.unmet(PLAIN, requires)
    assert routing.unmet(TASK_HOST, requires) is None
    assert routing.unmet(PLAIN, {"gpu": False, "tools": []}) is None  # other jobs: unchanged


def _machine(board, token, caps):
    import gymhub.board.workers as workers

    machine = client(board)
    machine.headers.update({"Authorization": f"Bearer {token}"})
    assert machine.post("/v1/worker/heartbeat", json={"gyms": ["algo"], "capabilities": caps}).status_code == 200
    workers._capabilities.clear()
    return machine


def _own(board, person, name, caps):
    code = person.post("/api/my/workers/registration", json={"name": name}, headers=H).json()["code"]
    return _machine(board, client(board).post("/v1/register", json={"code": code}).json()["token"], caps)


def _setup(board):
    owner = client(board)
    sign_in(owner, "owner")
    owner.put("/api/admin/settings", json={"allowed_domains": ["example.com"], "members_can_run": True}, headers=H)
    ann, eve = client(board), client(board)
    sign_in(ann, "ann")
    sign_in(eve, "eve")
    return owner, ann, eve


def _uid(person):
    return person.get("/api/me", headers=H).json()["user"]["uid"]


def _queue(uid, key="k1"):
    from gymhub.blobs import open_blobs
    from gymhub.store import open_store

    digest = snapshot.digest(SNAP)
    open_blobs().put(service.snapshot_key(digest), SNAP)
    sub = contracts.Submission(submission_id=contracts.submission_id("ses_1", key), session_id="ses_1",
                               snapshot=digest, snapshot_ref=service.snapshot_key(digest), idempotency_key=key,
                               submitted_at=1.0)
    store = open_store()
    job_id = service.queue_verification(store, uid=uid, gym="systems", slug="fix_rate_limiter", session_id="ses_1",
                                        submission=sub.to_dict())
    assert service.queue_verification(store, uid=uid, gym="systems", slug="fix_rate_limiter", session_id="ses_1",
                                      submission=sub.to_dict()) == job_id  # idempotent
    return store, job_id, sub.submission_id


def _lease(machine):
    return machine.post("/v1/worker/lease", json={"gyms": ["algo"]}).json()["job"]


def test_an_admins_task_host_verifies_anyones_snapshot_and_the_result_is_trusted(board):
    owner, ann, eve = _setup(board)
    anns_plain = _own(board, ann, "anns-laptop", PLAIN)
    eves_host = _own(board, eve, "eves-host", TASK_HOST)
    admin_host = _machine(board, owner.post("/api/workers", json={"name": "spark"}, headers=H).json()["token"], TASK_HOST)
    store, job_id, submission_id = _queue(_uid(ann))

    assert _lease(anns_plain) is None  # not a task host
    assert _lease(eves_host) is None  # someone else's own host never sees Ann's snapshot
    job = _lease(admin_host)
    assert job["id"] == job_id and job["action"] == "verify_env"

    assert eves_host.post(f"/v1/worker/jobs/{job_id}/snapshot").status_code == 409
    got = admin_host.post(f"/v1/worker/jobs/{job_id}/snapshot")
    assert got.status_code == 200 and got.content == SNAP

    final = {"status": "done", "ok": True, "output": "passed\n",
             "result": {"status": "passed", "reward": 1, "components": {"reward": 1, "tests_passed": 8}, "verify_ms": 400}}
    assert admin_host.post(f"/v1/worker/jobs/{job_id}/complete", json={"final": final, "lease_id": job["lease_id"]}).status_code == 200
    result = store.get("results", submission_id)
    assert result["status"] == "passed" and result["reward"] == 1 and result["tier"] == "trusted_worker"
    assert contracts.Result.from_dict(result).rankable()
    assert result["uid"] == _uid(ann)
    # A repeat cannot change it.
    again = {"status": "error", "ok": False, "output": "x"}
    assert admin_host.post(f"/v1/worker/jobs/{job_id}/complete", json={"final": again, "lease_id": job["lease_id"]}).status_code == 409
    assert service.finish(store, {**job, "runner": job["runner"]}, again)["status"] == "passed"


def test_a_members_own_task_host_verifies_only_their_snapshots_as_self_reported(board):
    _owner, ann, eve = _setup(board)
    anns_host = _own(board, ann, "anns-host", TASK_HOST)
    store, eves_job, _ = _queue(_uid(eve), "eve")
    assert _lease(anns_host) is None
    _store, anns_job, submission_id = _queue(_uid(ann), "ann")
    job = _lease(anns_host)
    assert job["id"] == anns_job
    final = {"status": "done", "ok": False, "output": "", "result": {"status": "failed", "reward": 0, "components": {}}}
    anns_host.post(f"/v1/worker/jobs/{anns_job}/complete", json={"final": final, "lease_id": job["lease_id"]})
    result = contracts.Result.from_dict(store.get("results", submission_id))
    assert result.tier == "self_reported" and not result.rankable()


def test_machine_failures_are_never_scored(board):
    owner, ann, _eve = _setup(board)
    host = _machine(board, owner.post("/api/workers", json={"name": "spark"}, headers=H).json()["token"], TASK_HOST)
    store, job_id, submission_id = _queue(_uid(ann))
    job = _lease(host)
    final = {"status": "error", "ok": False, "output": "Docker failed: no space left on device\n"}
    host.post(f"/v1/worker/jobs/{job_id}/complete", json={"final": final, "lease_id": job["lease_id"]})
    result = store.get("results", submission_id)
    assert result["status"] == "infra_error" and result["reward"] is None


def test_a_bad_verdict_from_the_worker_is_a_verifier_error(board):
    owner, ann, _eve = _setup(board)
    host = _machine(board, owner.post("/api/workers", json={"name": "spark"}, headers=H).json()["token"], TASK_HOST)
    store, job_id, submission_id = _queue(_uid(ann))
    job = _lease(host)
    final = {"status": "done", "ok": True, "output": "", "result": {"status": "passed", "reward": "lots"}}
    host.post(f"/v1/worker/jobs/{job_id}/complete", json={"final": final, "lease_id": job["lease_id"]})
    assert store.get("results", submission_id)["status"] == "verifier_error"


def test_a_task_host_without_the_task_reports_an_infra_error(tmp_path):
    from gymhub.envtasks import taskhost

    final = taskhost.verify_job({"gym": "systems", "slug": "nope", "snapshot": snapshot.digest(SNAP)},
                                lambda job: SNAP, tmp_path)
    assert final["status"] == "error" and "no task" in final["output"]
    assert taskhost.verify_job({"gym": "../x", "slug": "y"}, lambda job: SNAP, tmp_path)["status"] == "error"


@pytest.mark.skipif(os.environ.get("GYMHUB_DOCKER_TESTS") != "1" or not shutil.which("docker") or sys.version_info < (3, 11),
                    reason="set GYMHUB_DOCKER_TESTS=1 with a Docker engine")
def test_task_host_verifies_a_real_snapshot_in_docker(tmp_path, monkeypatch):
    from gymhub.envtasks import docker, harbor, importer, taskhost

    gyms = tmp_path / "gyms"
    (gyms / "systems" / "problems").mkdir(parents=True)
    task = importer.import_task(REPO / "examples" / "harbor-spike" / "fix-rate-limiter", gyms / "systems",
                                "fix_rate_limiter", "Fix the rate limiter")
    monkeypatch.setenv("GYMHUB_ENV_BUILD", "1")
    config = harbor.load(task / "task")
    image = docker.build(task / "task" / "environment", "gymhub-envtask/fix_rate_limiter:dev")
    snaps = {}
    for label, script in (("starter", None), ("reference", (task / "task" / "solution" / "solve.sh").read_text())):
        name = docker.start(image, config)
        try:
            if script:
                docker.run(name, script)
            snaps[label] = docker.snapshot_of(name, "/app")
        finally:
            docker.remove(name)
    for label, expected in (("starter", "failed"), ("reference", "passed")):
        snap = snaps[label]
        final = taskhost.verify_job({"gym": "systems", "slug": "fix_rate_limiter", "snapshot": snapshot.digest(snap)},
                                    lambda job, snap=snap: snap, gyms)
        assert final["status"] == "done" and final["result"]["status"] == expected, final
        assert "PASS" not in final["output"] and "FAIL" not in final["output"]  # hidden case names stay hidden
    wrong = taskhost.verify_job({"gym": "systems", "slug": "fix_rate_limiter", "snapshot": "sha256:" + "0" * 64},
                                lambda job: snaps["reference"], gyms)
    assert wrong["status"] == "error" and "does not match" in wrong["output"]


def test_a_direct_mode_task_host_leases_verifications(tmp_path, monkeypatch):
    # A runner on the store's own credentials (local board) reports task_host like the agent does.
    import time

    from gymhub.envtasks import taskhost
    from gymhub.runner.backends import DirectBackend
    from gymhub.store import SqliteStore

    store = SqliteStore(tmp_path / "s.db")
    store.set("jobs", "ver_1", {"status": "queued", "action": service.ACTION, "gym": "terminal", "slug": "t",
                                "uid": "u1", "created_at": 1, "requires": {"gpu": False, "tools": [], "task_host": True}})
    backend = DirectBackend(store, "local")
    monkeypatch.setenv("GYMHUB_TASK_HOST", "0")
    assert backend.lease(["algo"]) is None
    monkeypatch.setenv("GYMHUB_TASK_HOST", "1")
    monkeypatch.setattr(taskhost, "_available", {"docker": (time.time(), True)})
    if sys.version_info < (3, 11):
        pytest.skip("task hosts need Python 3.11+")
    job = backend.lease(["algo"])
    assert job and job["id"] == "ver_1"


def test_tests_reach_the_verifier_owned_by_root(tmp_path):
    # The verifier's root has no CAP_DAC_OVERRIDE: tests owned by the host user (uid 1001 on CI) and
    # made private by test.sh would be unreadable. They are copied in as root's.
    import io
    import tarfile

    from gymhub.envtasks import docker

    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test.sh").write_text("true\n")
    with tarfile.open(fileobj=io.BytesIO(docker.tar_folder(tmp_path / "tests", "tests"))) as tar:
        assert {(m.uid, m.gid, m.uname) for m in tar.getmembers()} == {(0, 0, "root")}


# A task whose image exists for one architecture only (problem.json env.requires.arch, e.g. the
# Terminal-Bench 2 tasks: amd64) is only ever placed on a task host of that architecture.

def test_architecture_requirement_matches_only_that_architecture():
    requires = routing.env_requires({"gpu": False, "tools": [], "task_host": True}, {"cpus": 1, "arch": "amd64"})
    assert requires["arch"] == "amd64"
    assert routing.unmet({**TASK_HOST, "arch": "x86_64"}, requires) is None
    assert routing.unmet({**TASK_HOST, "arch": "AMD64"}, requires) is None
    assert "amd64" in routing.unmet({**TASK_HOST, "arch": "aarch64"}, requires)
    assert routing.unmet({k: v for k, v in TASK_HOST.items() if k != "arch"}, requires)  # unknown arch: refused
    assert routing.unmet(None, {"arch": "amd64"})  # an older runner that reports nothing: refused
    for unreadable in ("riscv64", None, "", ["amd64"], {"arch": "amd64"}, True, 64):  # present but unreadable
        kept = routing.env_requires({"task_host": True}, {"arch": unreadable})
        assert kept["arch"] == unreadable and routing.unmet({**TASK_HOST, "arch": "x86_64"}, kept), unreadable
    arm = routing.env_requires({"task_host": True}, {"arch": "arm64"})
    assert routing.unmet({**TASK_HOST, "arch": "aarch64"}, arm) is None and routing.unmet({**TASK_HOST, "arch": "ARM64"}, arm) is None
    assert routing.unmet({**TASK_HOST, "arch": "x86_64"}, arm)
    # Tasks that name no architecture are unchanged.
    plain = routing.env_requires({"gpu": False, "tools": [], "task_host": True}, {"cpus": 1})
    assert "arch" not in plain and routing.unmet({**TASK_HOST, "arch": "aarch64"}, plain) is None
    assert routing.env_requires({"task_host": True}, None) == {"task_host": True}


def test_an_amd64_only_task_is_verified_only_on_an_amd64_task_host(board):
    from gymhub.store import open_store

    owner, ann, _eve = _setup(board)
    arm = _machine(board, owner.post("/api/workers", json={"name": "spark"}, headers=H).json()["token"],
                   {**TASK_HOST, "arch": "aarch64"})
    x86 = _machine(board, owner.post("/api/workers", json={"name": "x86"}, headers=H).json()["token"],
                   {**TASK_HOST, "arch": "x86_64"})
    digest = snapshot.digest(SNAP)
    sub = contracts.Submission(submission_id=contracts.submission_id("ses_2", "k"), session_id="ses_2", snapshot=digest,
                               snapshot_ref=service.snapshot_key(digest), idempotency_key="k", submitted_at=1.0)
    job_id = service.queue_verification(open_store(), uid=_uid(ann), gym="terminal-bench", slug="tb_polyglot_c_py",
                                        session_id="ses_2", submission=sub.to_dict(),
                                        task_requires={"cpus": 1, "arch": "amd64"})
    assert open_store().get("jobs", job_id)["requires"]["arch"] == "amd64"
    assert _lease(arm) is None
    assert _lease(x86)["id"] == job_id


@pytest.mark.parametrize("arch", [None, ""])
def test_a_present_but_empty_architecture_is_never_leased(board, arch):
    from gymhub.store import open_store

    owner, ann, _eve = _setup(board)
    hosts = [_machine(board, owner.post("/api/workers", json={"name": name}, headers=H).json()["token"],
                      {**TASK_HOST, "arch": host_arch}) for name, host_arch in (("spark", "aarch64"), ("x86", "x86_64"))]
    digest = snapshot.digest(SNAP)
    sub = contracts.Submission(submission_id=contracts.submission_id("ses_3", "k"), session_id="ses_3", snapshot=digest,
                               snapshot_ref=service.snapshot_key(digest), idempotency_key="k", submitted_at=1.0)
    job_id = service.queue_verification(open_store(), uid=_uid(ann), gym="terminal-bench", slug="tb_polyglot_c_py",
                                        session_id="ses_3", submission=sub.to_dict(), task_requires={"arch": arch})
    assert open_store().get("jobs", job_id)["requires"]["arch"] == arch
    assert all(_lease(host) is None for host in hosts)
