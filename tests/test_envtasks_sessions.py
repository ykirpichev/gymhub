"""Environment tasks, M1 step 3: the board API for local sessions (gymhub/envtasks/routes.py), behind
GYMHUB_ENV_TASKS=1, end to end with a task host."""

import io
import json
import os
import shutil
import sys
from pathlib import Path
import tarfile

import pytest

from gymhub import packages
from gymhub.envtasks import catalog, importer, snapshot
from tests.test_board_auth import H, board, client, sign_in  # noqa: F401  (fixture)

pytestmark = [pytest.mark.workers_only, pytest.mark.skipif(sys.version_info < (3, 11), reason="tomllib is Python 3.11+")]

REPO = Path(__file__).resolve().parents[1]
TASK_HOST = {"gpus": [], "tools": [], "arch": "x86_64", "task_host": True, "bundles": True}


@pytest.fixture(autouse=True)
def _env_tasks_on(monkeypatch):
    monkeypatch.setenv("GYMHUB_ENV_TASKS", "1")


def _gym(tmp_path) -> Path:
    gym = tmp_path / "gyms" / "systems"
    (gym / "problems").mkdir(parents=True)
    (gym / "gym.json").write_text(json.dumps({"schema": 1, "id": "systems", "title": "Systems", "description": "x",
                                              "runtime": "harbor"}))
    importer.import_task(REPO / "examples" / "harbor-spike" / "fix-rate-limiter", gym, "fix_rate_limiter",
                         "Fix the rate limiter", "easy", minutes=20)
    return gym


def _setup(board, tmp_path):
    gym = _gym(tmp_path)
    assert catalog.publish(board.store, packages.load(gym))
    owner = client(board)
    sign_in(owner, "owner")
    owner.put("/api/admin/settings", json={"allowed_domains": ["example.com"], "members_can_run": True}, headers=H)
    ann, eve = client(board), client(board)
    sign_in(ann, "ann")
    sign_in(eve, "eve")
    return gym, owner, ann, eve


def _workspace(files: dict[str, bytes]) -> bytes:
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w") as tar:
        for name, data in files.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    return out.getvalue()


def _host(board, owner):
    import gymhub.board.workers as workers

    token = owner.post("/api/workers", json={"name": "spark"}, headers=H).json()["token"]
    machine = client(board)
    machine.headers.update({"Authorization": f"Bearer {token}"})
    machine.post("/v1/worker/heartbeat", json={"gyms": [], "capabilities": TASK_HOST})
    workers._capabilities.clear()
    return machine


def _submit(person, session_id, data, key="k1"):
    return person.post(f"/api/env/sessions/{session_id}/submit", content=data,
                       headers={**H, "Idempotency-Key": key, "Content-Type": "application/x-tar"})


def test_routes_exist_only_with_the_flag(monkeypatch, tmp_path):
    import importlib

    monkeypatch.setenv("GYMHUB_ENV_TASKS", "")
    monkeypatch.setenv("GYMHUB_STORE", f"sqlite:{tmp_path / 'db.sqlite'}")
    monkeypatch.setenv("GYMHUB_AUTH", "dev")
    import gymhub.board.app as app_module

    app_module = importlib.reload(app_module)
    assert not any(getattr(route, "path", "").startswith("/api/env/") for route in app_module.app.routes)


def test_the_task_page_shows_public_parts_only(board, tmp_path):
    _gym_dir, _owner, ann, _eve = _setup(board, tmp_path)
    listed = ann.get("/api/env/tasks", headers=H).json()["tasks"]
    assert [(t["gym"], t["slug"], t["minutes"]) for t in listed] == [("systems", "fix_rate_limiter", 20)]
    page = ann.get("/api/env/tasks/systems/fix_rate_limiter", headers=H)
    assert page.status_code == 200
    text = page.text
    assert "rate limiter" in text.lower() and page.json()["task"]["env"]["workdir"] == "/app"
    for secret in ("setpriv", "reference(", "solve.sh", "harness", "hits[0] <= now"):
        assert secret not in text
    assert ann.get("/api/env/tasks/systems/nope", headers=H).status_code == 404


@pytest.mark.parametrize("staging", [False, True])
def test_a_local_session_from_start_to_a_trusted_verdict(board, tmp_path, monkeypatch, staging):
    if staging:
        monkeypatch.setenv("GYMHUB_STORE_PREFIX", "staging-")
        board.store.set("settings", catalog.PUBLISHED_DOC, {"sha": "published"})
    gym, owner, ann, eve = _setup(board, tmp_path)
    started = ann.post("/api/env/sessions", json={"gym": "systems", "slug": "fix_rate_limiter"}, headers=H).json()
    session = started["session"]
    assert session["state"] == "ready" and session["deadline"] - session["started_at"] == 2700
    assert started["task"]["digest"] == catalog.task_digest(gym / "problems" / "fix_rate_limiter")
    again = ann.post("/api/env/sessions", json={"gym": "systems", "slug": "fix_rate_limiter"}, headers=H).json()
    assert again["session"]["session_id"] == session["session_id"]  # one open workspace per task
    assert eve.get(f"/api/env/sessions/{session['session_id']}", headers=H).status_code == 404

    data = _workspace({"ratelimit/limiter.py": b"# fixed\n"})
    first = _submit(ann, session["session_id"], data)
    assert first.status_code == 200, first.text
    assert _submit(ann, session["session_id"], data).json()["submission_id"] == first.json()["submission_id"]
    assert _submit(ann, session["session_id"], data, key="other").status_code == 409  # frozen after a submission
    assert first.json()["session"]["state"] == "submitted"

    host = _host(board, owner)
    job = host.post("/v1/worker/lease", json={"gyms": []}).json()["job"]
    assert job["action"] == "verify_env" and job["task_digest"] == started["task"]["digest"]
    snap = host.post(f"/v1/worker/jobs/{job['id']}/snapshot").content
    assert snapshot.digest(snap) == first.json()["snapshot"]
    final = {"status": "done", "ok": True, "output": "passed",
             "result": {"status": "passed", "reward": 1, "components": {"reward": 1, "tests_passed": 8}}}
    host.post(f"/v1/worker/jobs/{job['id']}/complete", json={"final": final, "lease_id": job["lease_id"]})

    view = ann.get(f"/api/env/sessions/{session['session_id']}", headers=H).json()["session"]
    assert view["state"] == "completed"
    elapsed = board.store.get("results", first.json()["submission_id"])["elapsed_ms"]
    assert elapsed >= 0
    assert view["result"] == {"elapsed_ms": elapsed, "status": "passed", "reward": 1, "components": {"reward": 1, "tests_passed": 8},
                              "tier": "trusted_worker", "verify_ms": 0, "finished_at": view["result"]["finished_at"]}
    page = ann.get("/api/env/tasks/systems/fix_rate_limiter", headers=H).json()
    assert page["sessions"][0]["result"]["status"] == "passed"
    progress = "/api/env/tasks?progress=1"
    assert ann.get(progress, headers=H).json()["tasks"][0]["passed"] is True
    assert eve.get(progress, headers=H).json()["tasks"][0]["passed"] is False
    assert "passed" not in ann.get("/api/env/tasks", headers=H).json()["tasks"][0]
    board.store.set("results", first.json()["submission_id"], {"tier": "self_reported"}, merge=True)
    assert ann.get(progress, headers=H).json()["tasks"][0]["passed"] is False
    board.store.set("results", first.json()["submission_id"], {"tier": "trusted_worker"}, merge=True)
    board.store.set("env_tasks", "systems__fix_rate_limiter", {"version": "new"}, merge=True)
    assert ann.get(progress, headers=H).json()["tasks"][0]["passed"] is False


def test_practice_team_credit_follows_the_human_roster(board, tmp_path):
    _gym_dir, owner, ann, eve = _setup(board, tmp_path)
    progress = "/api/env/tasks?progress=1"
    version = ann.get(progress, headers=H).json()["tasks"][0]["version"]
    owner_uid, ann_uid, eve_uid = [c.get("/api/me").json()["user"]["uid"] for c in (owner, ann, eve)]
    board.store.set("sessions", "s", {
        "task_version_id": version, "state": "completed", "submission_id": "sub",
        "member_uids": [owner_uid, ann_uid, eve_uid],
        "entrant": {"members": [{"kind": "human", "id": ann_uid}, {"kind": "human", "id": eve_uid}]},
    })
    board.store.set("results", "sub", {"submission_id": "sub", "session_id": "s", "tier": "trusted_worker",
                                       "status": "passed", "reward": 1})
    for player in (ann, eve):
        assert player.get(progress, headers=H).json()["tasks"][0]["passed"] is True
    assert owner.get(progress, headers=H).json()["tasks"][0]["passed"] is False
    board.store.set("sessions", "s", {"competition_id": "weekly"}, merge=True)
    assert ann.get(progress, headers=H).json()["tasks"][0]["passed"] is False


def test_a_machine_failure_fails_the_session_without_a_score(board, tmp_path):
    _gym_dir, owner, ann, _eve = _setup(board, tmp_path)
    session = ann.post("/api/env/sessions", json={"gym": "systems", "slug": "fix_rate_limiter"}, headers=H).json()["session"]
    _submit(ann, session["session_id"], _workspace({"a.py": b"x"}))
    host = _host(board, owner)
    job = host.post("/v1/worker/lease", json={"gyms": []}).json()["job"]
    host.post(f"/v1/worker/jobs/{job['id']}/complete",
              json={"final": {"status": "error", "ok": False, "output": "Docker failed"}, "lease_id": job["lease_id"]})
    view = ann.get(f"/api/env/sessions/{session['session_id']}", headers=H).json()["session"]
    assert view["state"] == "failed" and view["fault"] == "infra"
    assert view["result"]["status"] == "infra_error" and view["result"]["reward"] is None
    assert "not scored" in view["result"]["message"]


def test_bad_uploads_limits_cancel_and_expiry(board, tmp_path, monkeypatch):
    from gymhub.envtasks import service

    _gym_dir, _owner, ann, _eve = _setup(board, tmp_path)
    session = ann.post("/api/env/sessions", json={"gym": "systems", "slug": "fix_rate_limiter"}, headers=H).json()["session"]
    assert _submit(ann, session["session_id"], b"not a tar").status_code == 400
    assert _submit(ann, session["session_id"], _workspace({"../escape": b"x"})).status_code == 400
    no_key = ann.post(f"/api/env/sessions/{session['session_id']}/submit", content=_workspace({"a": b"x"}), headers=H)
    assert no_key.status_code == 400
    monkeypatch.setattr(service, "MAX_SNAPSHOT_UPLOAD", 10)
    assert _submit(ann, session["session_id"], _workspace({"a": b"x" * 100})).status_code == 413
    monkeypatch.setattr(service, "MAX_SNAPSHOT_UPLOAD", 16 * 1024 * 1024)

    assert ann.post(f"/api/env/sessions/{session['session_id']}/cancel", headers=H).json()["session"]["state"] == "cancelled"
    assert _submit(ann, session["session_id"], _workspace({"a": b"x"})).status_code == 409

    # Two open sessions at most (two task versions stand in for two tasks).
    store = board.store
    pointer = store.get("env_tasks", "systems__fix_rate_limiter")
    version = store.get("task_versions", pointer["version"])
    for n in (2, 3):
        store.set("task_versions", f"other{n}", {**version, "id": f"other{n}", "task_id": f"t{n}"})
        store.set("env_tasks", f"systems__t{n}", {**pointer, "slug": f"t{n}", "version": f"other{n}"})
    assert ann.post("/api/env/sessions", json={"gym": "systems", "slug": "t2"}, headers=H).status_code == 200
    assert ann.post("/api/env/sessions", json={"gym": "systems", "slug": "fix_rate_limiter"}, headers=H).status_code == 200
    third = ann.post("/api/env/sessions", json={"gym": "systems", "slug": "t3"}, headers=H)
    assert third.status_code == 429

    # Past its deadline a session expires and takes no submission.
    open_id = next(doc["session_id"] for _id, doc in store.where("sessions", "slug", "t2"))
    store.set("sessions", open_id, {"deadline": 1.0}, merge=True)
    assert ann.get(f"/api/env/sessions/{open_id}", headers=H).json()["session"]["state"] == "expired"
    assert _submit(ann, open_id, _workspace({"a": b"x"})).status_code == 409


def test_courses_pack_puts_env_gyms_beside_the_manifest_and_the_board_publishes_them(board, tmp_path, monkeypatch):
    from gymhub import courses

    gym = _gym(tmp_path)
    out = tmp_path / "courses"
    courses.pack_all(out, gyms_dir=gym.parent)
    manifest = json.loads((out / "courses.json").read_text())
    assert manifest["courses"] == [] and (out / "env" / "systems.tar.gz").is_file()
    published = catalog.publish_bundles(board.store, out)
    assert list(published) == ["systems"]
    version = board.store.get("task_versions", published["systems"][0])
    assert version["digest"] == catalog.task_digest(gym / "problems" / "fix_rate_limiter")
    # Each board instance publishes at start: unchanged bundles are skipped (one read, no writes).
    assert catalog.publish_bundles(board.store, out) == {}
    board.store.set("settings", catalog.PUBLISHED_DOC, {"sha": "older deploy"})
    assert catalog.publish_bundles(board.store, out) == published  # immutable: publishing again changes nothing
    from gymhub import guard
    meter = guard.Fuse(lambda: board.store)
    monkeypatch.setenv("K_REVISION", "new-revision")
    assert catalog.publish_bundles(guard.Metered(board.store, meter), out) == {}
    assert meter.pending["reads"] == 1 and meter.pending["writes"] == 0
    # Changes to the publisher still refresh the task pointers.
    publisher = tmp_path / "packages.py"
    publisher.write_text("# changed")
    monkeypatch.setattr(catalog.packages, "__file__", str(publisher))
    assert catalog.publish_bundles(board.store, out) == published


@pytest.mark.skipif(os.environ.get("GYMHUB_DOCKER_TESTS") != "1" or not shutil.which("docker"),
                    reason="set GYMHUB_DOCKER_TESTS=1 with a Docker engine")
def test_end_to_end_with_docker_a_real_task_host(board, tmp_path, monkeypatch):
    """Ann works in her own container, submits; the admin's task host verifies it in Docker."""
    from gymhub.envtasks import docker, harbor, taskhost

    gym, owner, ann, _eve = _setup(board, tmp_path)
    problem = gym / "problems" / "fix_rate_limiter"
    image = docker.build(problem / "task" / "environment", "gymhub-envtask/fix_rate_limiter:dev")
    monkeypatch.setenv("GYMHUB_ENV_BUILD", "1")
    config = harbor.load(problem / "task")
    verdicts = {}
    host = _host(board, owner)
    for label, script in (("starter", None), ("reference", (problem / "task" / "solution" / "solve.sh").read_text())):
        session = ann.post("/api/env/sessions", json={"gym": "systems", "slug": "fix_rate_limiter"}, headers=H).json()["session"]
        name = docker.start(image, config)
        try:
            if script:
                docker.run(name, script)
            snap = docker.snapshot_of(name, "/app")
        finally:
            docker.remove(name)
        assert _submit(ann, session["session_id"], snap, key=label).status_code == 200
        job = host.post("/v1/worker/lease", json={"gyms": []}).json()["job"]
        final = taskhost.verify_job(job, lambda j: host.post(f"/v1/worker/jobs/{j['id']}/snapshot").content, gym.parent)
        host.post(f"/v1/worker/jobs/{job['id']}/complete", json={"final": final, "lease_id": job["lease_id"]})
        verdicts[label] = ann.get(f"/api/env/sessions/{session['session_id']}", headers=H).json()["session"]
    assert verdicts["starter"]["result"]["status"] == "failed" and verdicts["starter"]["result"]["reward"] == 0
    assert verdicts["reference"]["result"]["status"] == "passed" and verdicts["reference"]["result"]["reward"] == 1
    assert verdicts["reference"]["result"]["tier"] == "trusted_worker"


def test_learn_replaces_practice_in_main_navigation(board):
    index = (Path(board.STATIC) / "index.html").read_text()
    assert '/static/envtasks.js' in index and 'data-nav="gyms">Learn' in index and 'data-nav="tasks"' not in index
    # Arena left the top nav (#358); its pages stay reachable by URL.
    assert 'id="nav-challenge"' not in index and 'href="#/papers" data-nav="papers"' in index
    assert "envtasks.js?v=" in board.INDEX_HTML  # cache-busted like the other assets
