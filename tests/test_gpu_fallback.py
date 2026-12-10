"""The cloud GPU fallback: a member's GPU run goes to the admin's Modal host (a T4 sandbox) only while none of
their own workers is online, within a daily allowance, labelled with the T4 (gymhub/gpufallback.py,
gymhub/envtasks/modalgpu.py)."""

import json
import sys
import time
import types

import pytest

from gymhub import gpufallback
from gymhub.envtasks import modalgpu, spend
from tests.test_board_auth import H, board, client, sign_in  # noqa: F401  (fixture)

WAKE = "https://ws--gymhub-taskhost-staging-wake.modal.run?k=secret"
GPU_WORKER = {"gpus": [{"name": "NVIDIA GB10"}], "tools": ["nvcc"], "arch": "aarch64"}


@pytest.fixture()
def gpu_board(board, monkeypatch):  # noqa: F811
    monkeypatch.setenv("GYMHUB_GPU_FALLBACK", "1")
    monkeypatch.setenv("GYMHUB_GPU_FALLBACK_IMAGE", "ghcr.io/x/grader@sha256:" + "a" * 64)
    board.store.set("gyms", "gpu", {"title": "CUDA", "order": 2, "updated_at": time.time(), "langs": [], "requires": {"gpu": True}})
    board.store.set("problems", "gpu__k", {"gym": "gpu", "slug": "k", "title": "K", "langs": ["cuda"], "order": 0})
    pings = []
    from gymhub.envtasks import remote

    monkeypatch.setattr(remote, "_background", lambda fn, *args: pings.append(args))
    gpufallback._hosts_cache.clear()
    board.pings = pings
    return board


def _people(board):
    owner = client(board)
    sign_in(owner, "owner")
    owner.put("/api/admin/settings", json={"allowed_domains": ["example.com"], "members_can_run": True}, headers=H)
    ann = client(board)
    sign_in(ann, "ann")
    return owner, ann


def _machine(board, person, name, capabilities):
    code = person.post("/api/my/workers/registration", json={"name": name}, headers=H).json()["code"]
    token = client(board).post("/v1/register", json={"code": code, "host": name}).json()["token"]
    worker = client(board)
    worker.headers.update({"Authorization": f"Bearer {token}"})
    assert worker.post("/v1/worker/heartbeat", json={"gyms": [], "capabilities": capabilities}).status_code == 200
    import gymhub.board.workers as workers

    workers._capabilities.clear()
    gpufallback._hosts_cache.clear()
    return worker


def _host(board, owner):
    return _machine(board, owner, "modal", {**modalgpu.capabilities(), "task_host": True, "wake_url": WAKE})


def _submit(person, action="test"):
    return person.post("/api/jobs", json={"gym": "gpu", "slug": "k", "lang": "cuda", "action": action, "code": "x"}, headers=H).json()


def _lease(worker):
    return worker.post("/v1/worker/lease", json={"gyms": ["gpu"]}).json()["job"]


def test_a_member_without_a_worker_is_graded_on_the_cloud_gpu(gpu_board):
    owner, ann = _people(gpu_board)
    host = _host(gpu_board, owner)
    job = _submit(ann)
    assert "cloud T4 GPU" in job["warning"]
    assert gpu_board.pings  # the on-demand host was woken
    leased = _lease(host)
    assert leased["id"] == job["id"]
    assert leased["hardware"] == "Tesla T4 (Modal)"  # best times are kept per GPU


def test_their_own_worker_always_comes_first(gpu_board):
    owner, ann = _people(gpu_board)
    host = _host(gpu_board, owner)
    mine = _machine(gpu_board, ann, "ann-gpu", GPU_WORKER)
    job = _submit(ann)
    assert "warning" not in job and not gpu_board.pings
    assert _lease(host) is None
    assert _lease(mine)["id"] == job["id"]


def test_the_daily_allowance_stops_the_fallback(gpu_board, monkeypatch):
    owner, ann = _people(gpu_board)
    host = _host(gpu_board, owner)
    uid = "g_2"  # Ann (tests/test_board_auth.py)
    monkeypatch.setenv("GYMHUB_GPU_FALLBACK_USER_USD", "0.01")
    usage = {"kind": "gpu", "gpu": "T4", "seconds": 60, "cpu": 1, "memory_mb": 4096}
    gpufallback.charge(gpu_board.store, uid, usage, "gpu", "k")
    assert gpufallback.spent_today(gpu_board.store, uid) == pytest.approx(60 * 0.000216, rel=0.01)
    job = _submit(ann)
    assert "allowance" in job["warning"]
    assert _lease(host) is None


def test_off_unless_the_board_turns_it_on(gpu_board, monkeypatch):
    owner, ann = _people(gpu_board)
    host = _host(gpu_board, owner)
    monkeypatch.delenv("GYMHUB_GPU_FALLBACK")
    job = _submit(ann)
    assert "cloud" not in job.get("warning", "")
    assert _lease(host) is None


def test_only_an_admins_machine_can_be_the_fallback(gpu_board):
    _owner, ann = _people(gpu_board)
    eve = client(gpu_board)
    sign_in(eve, "eve")
    fake = _machine(gpu_board, eve, "eve-modal", {**modalgpu.capabilities(), "wake_url": WAKE})
    _submit(ann)
    assert _lease(fake) is None  # its gpu_fallback claim was dropped: only Eve's own jobs


def test_the_result_charges_the_members_day_and_the_boards(gpu_board):
    owner, ann = _people(gpu_board)
    host = _host(gpu_board, owner)
    job = _submit(ann)
    leased = _lease(host)
    usage = {"kind": "gpu", "gpu": "T4", "seconds": 13, "cpu": 1, "memory_mb": 4096}
    final = {"status": "done", "ok": True, "exit_code": 0, "output": "ok", "hardware": "Tesla T4 (Modal)", "usage": usage}
    reply = host.post(f"/v1/worker/jobs/{job['id']}/complete", json={"final": final, "lease_id": leased["lease_id"]})
    assert reply.status_code == 200, reply.text
    uid = "g_2"  # Ann (tests/test_board_auth.py)
    assert gpufallback.spent_today(gpu_board.store, uid) == pytest.approx(13 * 0.000216, rel=0.01)
    assert spend.days(gpu_board.store, 1)[0]["by_kind"]["gpu"]["count"] == 1
    assert gpu_board.store.get("jobs", job["id"])["hardware"] == "Tesla T4 (Modal)"


def test_a_members_worker_cannot_charge_the_board(gpu_board):
    _owner, ann = _people(gpu_board)
    mine = _machine(gpu_board, ann, "ann-gpu", GPU_WORKER)
    job = _submit(ann)
    leased = _lease(mine)
    usage = {"kind": "gpu", "gpu": "T4", "seconds": 9999, "cpu": 1, "memory_mb": 4096}
    final = {"status": "done", "ok": True, "exit_code": 0, "output": "ok", "usage": usage}
    assert mine.post(f"/v1/worker/jobs/{job['id']}/complete", json={"final": final, "lease_id": leased["lease_id"]}).status_code == 200
    uid = "g_2"  # Ann (tests/test_board_auth.py)
    assert gpufallback.spent_today(gpu_board.store, uid) == 0
    assert spend.spent_today(gpu_board.store) == 0


def test_spend_prices_the_gpu():
    usage = {"kind": "gpu", "gpu": "T4", "seconds": 100, "cpu": 1, "memory_mb": 4096}
    assert spend.price(usage) == pytest.approx(100 * (0.000150 + 0.00003942 + 4 * 0.00000667))
    assert spend.price({**usage, "gpu": "H100-made-up"}) is None


# ---- the host side: one T4 sandbox per run ----------------------------------------------------------


class Proc:
    def __init__(self, lines=(), code=0):
        self.stdout, self.code = list(lines), code

    def wait(self):
        return self.code


class Box:
    made: list = []

    def __init__(self, args, kwargs):
        self.args, self.kwargs, self.files, self.execs, self.terminated = args, kwargs, {}, [], False
        self.filesystem = types.SimpleNamespace(write_bytes=self.write, read_bytes=self.read)

    def write(self, data, path):
        self.files[path] = data

    def read(self, path):
        if path == "/outputs/progress.json":
            return json.dumps({"version": 1, "exercises": {"k": {"solved": True}}}).encode()
        raise FileNotFoundError(path)

    @classmethod
    def create(cls, *args, **kwargs):
        box = cls(args, kwargs)
        cls.made.append(box)
        return box

    def exec(self, *args, **kwargs):
        self.execs.append((args, kwargs))
        if args[:2] == ("sh", "-c"):
            return Proc(["compiling\n", "case 1 ok\n"], 0)
        return Proc()

    def terminate(self):
        self.terminated = True


@pytest.fixture()
def fake_modal(monkeypatch, tmp_path):
    module = types.SimpleNamespace(App=types.SimpleNamespace(lookup=lambda name, create_if_missing=False: ("app", name)),
                                   Image=types.SimpleNamespace(from_registry=lambda ref: ("image", ref)), Sandbox=Box)
    monkeypatch.setitem(sys.modules, "modal", module)
    monkeypatch.setenv("GYMHUB_GPU_FALLBACK_IMAGE", "ghcr.io/x/grader@sha256:" + "b" * 64)
    Box.made = []
    gym = tmp_path / "gym"
    (gym / "problems" / "k" / "starter").mkdir(parents=True)
    (gym / "gym.json").write_text(json.dumps({"id": "gpu", "runtime": "gpu_gym", "langs": [{"id": "cuda", "file": "solution.cu"}]}))
    (gym / "problems" / "k" / "problem.py").write_text("# grader\n")
    (gym / "problems" / "k" / "solution").mkdir()
    (gym / "problems" / "k" / "solution" / "solution.cu").write_text("// the answer\n")
    from gymhub.runner import bundles

    monkeypatch.setattr(bundles, "ensure", lambda backend, job, bundle: gym)
    return module


class Backend:
    def __init__(self, stop=False):
        self.updates, self.stop = [], stop

    def update(self, job_id, output):
        self.updates.append(output)
        return self.stop


JOB = {"id": "j1", "action": "test", "gym": "gpu", "slug": "k", "lang": "cuda", "code": "__global__ void k() {}",
       "bundle": {"sha": "a" * 64, "key": "k"}, "user_progress": {"version": 1, "exercises": {}}}


def test_a_run_gets_a_fresh_locked_down_t4_and_is_freed(fake_modal):
    final = modalgpu.grade(dict(JOB), Backend(), log=lambda *_: None)
    box = Box.made[0]
    assert box.kwargs["gpu"] == "T4" and box.kwargs["block_network"] is True
    assert box.kwargs["image"] == ("image", "ghcr.io/x/grader@sha256:" + "b" * 64)
    assert box.terminated
    assert final["ok"] is True and final["hardware"] == "Tesla T4 (Modal)"
    assert "case 1 ok" in final["output"] and "cloud Tesla T4" in final["output"]
    assert final["usage"]["kind"] == "gpu" and final["usage"]["gpu"] == "T4"
    assert final["user_progress"]["exercises"]["k"]["solved"] is True
    import io
    import tarfile

    names = tarfile.open(fileobj=io.BytesIO(box.files["/in/work.tar"])).getnames()
    assert any(name.endswith("job/solution.cu") for name in names)
    assert not any("/solution/" in name for name in names)  # never the reference solution


def test_stop_on_the_board_ends_the_sandbox(fake_modal):
    final = modalgpu.grade(dict(JOB), Backend(stop=True), log=lambda *_: None)
    assert final["ok"] is False and "Stopped" in final["output"] and Box.made[0].terminated


def test_a_sandbox_that_cannot_start_is_not_a_verdict(fake_modal, monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("no capacity")

    monkeypatch.setattr(Box, "create", classmethod(lambda cls, *a, **k: boom()))
    final = modalgpu.grade(dict(JOB), Backend(), log=lambda *_: None)
    assert final["status"] == "error" and "could not start" in final["output"]


def test_without_an_image_the_host_does_not_grade_gpu_runs(monkeypatch):
    monkeypatch.delenv("GYMHUB_GPU_FALLBACK_IMAGE", raising=False)
    assert not modalgpu.enabled()


def test_the_task_host_says_it_grades_gpu_runs_and_passes_the_progress_on(monkeypatch, tmp_path):
    from gymhub.envtasks import modalhost

    monkeypatch.setenv("GYMHUB_GPU_FALLBACK_IMAGE", "ghcr.io/x/grader@sha256:" + "c" * 64)
    monkeypatch.setattr(modalhost.time, "sleep", lambda s: None)
    monkeypatch.setattr(modalgpu, "grade", lambda job, backend, log: {"status": "done", "ok": True, "output": "",
                                                                       "user_progress": {"version": 1}})

    class Host:
        def __init__(self):
            self.jobs, self.done, self.beats = [dict(JOB)], {}, []

        def heartbeat(self, info):
            self.beats.append(info)

        def lease(self, gyms):
            return self.jobs.pop(0) if self.jobs else None

        def update(self, job_id, output):
            return False

        def complete(self, job_id, final, user_progress=None):
            self.done[job_id] = (final, user_progress)

    host = Host()
    assert modalhost.serve(host, tmp_path, idle_s=0.2, log=lambda *_: None) == 1
    caps = host.beats[0]["capabilities"]
    assert caps["gpu_fallback"] == "T4" and caps["bundles"] is True and caps["gpus"][0]["name"] == "Tesla T4 (Modal)"
    final, progress = host.done["j1"]
    assert final["ok"] is True and "user_progress" not in final and progress == {"version": 1}


def _targets(person):
    return person.get("/api/run-targets?gym=gpu&slug=k&lang=cuda").json()["choices"]


def _submit_on(person, target):
    return person.post("/api/jobs", json={"gym": "gpu", "slug": "k", "lang": "cuda", "action": "test", "code": "x",
                                          "target": target}, headers=H)


def test_run_on_offers_the_cloud_gpu_and_it_wins_over_their_own_worker(gpu_board):
    owner, ann = _people(gpu_board)
    host = _host(gpu_board, owner)
    mine = _machine(gpu_board, ann, "ann-gpu", GPU_WORKER)
    choices = _targets(ann)
    cloud = [c for c in choices if c["kind"] == "cloud"]
    assert cloud and cloud[0]["target"] == {"cloud": "T4"} and cloud[0]["name"] == "Cloud T4 (Modal)"
    assert "$0.10 of $0.10 left" in cloud[0]["hardware"] and not cloud[0]["blocked"]
    reply = _submit_on(ann, {"cloud": "T4"})
    assert reply.status_code == 200, reply.text
    assert "as you chose" in reply.json()["warning"] and gpu_board.pings
    assert _lease(mine) is None  # sent to the cloud: not her worker
    assert _lease(host)["id"] == reply.json()["id"]


def test_a_job_sent_to_their_worker_never_goes_to_the_cloud(gpu_board):
    owner, ann = _people(gpu_board)
    host = _host(gpu_board, owner)
    mine = _machine(gpu_board, ann, "ann-gpu", GPU_WORKER)
    worker_id = next(c["target"] for c in _targets(ann) if c["kind"] == "runner")
    job = _submit_on(ann, worker_id).json()
    assert _lease(host) is None
    assert _lease(mine)["id"] == job["id"]


def test_the_cloud_choice_is_refused_past_the_allowance(gpu_board, monkeypatch):
    owner, ann = _people(gpu_board)
    _host(gpu_board, owner)
    monkeypatch.setenv("GYMHUB_GPU_FALLBACK_USER_USD", "0.01")
    gpufallback.charge(gpu_board.store, "g_2", {"kind": "gpu", "gpu": "T4", "seconds": 60, "cpu": 1, "memory_mb": 4096})
    assert next(c for c in _targets(ann) if c["kind"] == "cloud")["blocked"]
    reply = _submit_on(ann, {"cloud": "T4"})
    assert reply.status_code == 403 and "allowance" in reply.json()["detail"]


def test_the_compute_page_tells_members_about_the_cloud_gpu(gpu_board):
    owner, ann = _people(gpu_board)
    assert ann.get("/api/my/workers").json()["cloud_gpu"] == {"available": False}
    _host(gpu_board, owner)
    cloud = ann.get("/api/my/workers").json()["cloud_gpu"]
    assert cloud["available"] and cloud["gpu"] == "T4" and cloud["allowance_usd"] == 0.10 and cloud["spent_usd"] == 0


def test_admins_have_no_daily_allowance(gpu_board, monkeypatch):
    owner, ann = _people(gpu_board)
    host = _host(gpu_board, owner)
    admin = next(uid for uid, doc in gpu_board.store.recent("users", "created_at", 10) if doc.get("role") == "admin")
    monkeypatch.setenv("GYMHUB_GPU_FALLBACK_USER_USD", "0.01")
    usage = {"kind": "gpu", "gpu": "T4", "seconds": 600, "cpu": 1, "memory_mb": 4096}
    gpufallback.charge(gpu_board.store, admin, usage, "gpu", "k")
    assert gpufallback.over_limit(gpu_board.store, admin) == ""
    assert gpufallback.status(gpu_board.store, admin)["allowance_usd"] is None
    job = _submit(owner)
    assert "allowance" not in job.get("warning", "")
    assert _lease(host)["id"] == job["id"]
    gpufallback.charge(gpu_board.store, "g_2", usage, "gpu", "k")
    assert "allowance" in gpufallback.over_limit(gpu_board.store, "g_2")  # members still stop at theirs


def test_the_default_allowance_is_ten_cents(monkeypatch):
    monkeypatch.delenv("GYMHUB_GPU_FALLBACK_USER_USD", raising=False)
    assert gpufallback.user_daily_usd() == 0.10
