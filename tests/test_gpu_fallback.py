"""The cloud GPU fallback: a member's GPU run goes to the admin's Modal host (a T4 sandbox) only while none of
their own workers is online, within a daily allowance, labelled with the T4 (gymhub/gpufallback.py,
gymhub/envtasks/modalgpu.py)."""

import json
import sys
import time
import types

import pytest

from gymhub import gpufallback
from gymhub.envtasks import modalgpu, modalhost, spend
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
    return _machine(board, owner, "modal", {**modalhost.grading_capabilities(), "task_host": True, "wake_url": WAKE})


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


def test_the_board_tells_a_member_what_the_cloud_grades(gpu_board, monkeypatch):
    owner, ann = _people(gpu_board)
    assert "cloud" not in ann.get("/api/me").json()
    _host(gpu_board, owner)
    assert ann.get("/api/me").json()["cloud"] == {"python": False, "gpu": True}
    monkeypatch.setenv("GYMHUB_PYTHON_FALLBACK", "1")
    gpufallback._hosts_cache.clear()
    assert ann.get("/api/me").json()["cloud"]["gpu"] is True
    owner.put("/api/admin/settings", json={"allowed_domains": ["example.com"], "members_can_run": False}, headers=H)
    assert "cloud" not in ann.get("/api/me").json()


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


@pytest.fixture
def python_board(gpu_board, monkeypatch):
    monkeypatch.setenv("GYMHUB_PYTHON_FALLBACK", "1")
    gpu_board.store.set("gyms", "algo", {"title": "Algorithms", "source": "bundle", "visibility": "public",
        "bundle": {"sha": "a" * 64, "key": "k"}, "requires": {"gpu": False}, "langs": [{"id": "python"}],
        "order": 1, "updated_at": time.time()})
    gpu_board.store.set("problems", "algo__p", {"gym": "algo", "slug": "p", "title": "P", "langs": ["python", "cpp"], "order": 0})
    return gpu_board


PY_JOB = {"gym": "algo", "slug": "p", "lang": "python", "action": "test", "code": "pass"}
PY_TARGETS = "/api/run-targets?gym=algo&slug=p&lang=python"


@pytest.mark.parametrize("action", ["run", "test", "bench"])
def test_python_auto_and_charge(python_board, action):
    owner, ann = _people(python_board)
    host = _host(python_board, owner)
    assert next(g for g in ann.get("/api/home").json()["gyms"] if g["id"] == "algo")["gradable"]
    [choice] = ann.get(PY_TARGETS).json()["choices"]
    assert choice["target"] == {"cloud": "CPU"}
    job = ann.post("/api/jobs", json={**PY_JOB, "action": action}, headers=H).json()
    assert "cloud CPU" in job["warning"] and python_board.pings
    leased = _lease(host)
    assert leased["id"] == job["id"] and leased["hardware"] == "CPU (Modal)"
    usage = {"kind": "cpu", "seconds": 10, "cpu": 1, "memory_mb": 4096}
    final = {"status": "done", "ok": True, "output": "ok", "usage": usage}
    assert host.post(f"/v1/worker/jobs/{job['id']}/complete", json={"final": final, "lease_id": leased["lease_id"]}).is_success
    assert gpufallback.spent_today(python_board.store, "g_2") == pytest.approx(0.000661)
    assert spend.days(python_board.store, 1)[0]["by_kind"]["cpu"]["count"] == 1


def test_python_own_worker_and_explicit_target(python_board, monkeypatch):
    owner, ann = _people(python_board)
    host = _host(python_board, owner)
    mine = _machine(python_board, ann, "own", {"bundles": True, "arch": "arm64"})
    auto = ann.post("/api/jobs", json=PY_JOB, headers=H).json()
    assert "warning" not in auto and not python_board.pings
    assert _lease(host) is None and _lease(mine)["id"] == auto["id"]
    pinned = {**PY_JOB, "target": {"cloud": "CPU"}}
    job = ann.post("/api/jobs", json=pinned, headers=H).json()
    assert "cloud CPU" in job["warning"] and python_board.pings
    assert _lease(mine) is None and _lease(host)["id"] == job["id"]
    monkeypatch.setenv("GYMHUB_GPU_FALLBACK_USER_USD", "0")
    assert ann.post("/api/jobs", json=pinned, headers=H).status_code == 403
    assert ann.get(PY_TARGETS).json()["choices"][-1]["blocked"]


def test_python_requires_new_host_and_enabled_board(python_board, monkeypatch):
    owner, ann = _people(python_board)
    old_caps = modalgpu.capabilities()
    old_caps.pop("python_fallback")
    old = _machine(python_board, owner, "old", {**old_caps, "wake_url": WAKE})
    assert not ann.get(PY_TARGETS).json()["choices"]
    job = ann.post("/api/jobs", json=PY_JOB, headers=H).json()
    assert not python_board.pings and _lease(old) is None
    current = _host(python_board, owner)
    assert _lease(old) is None and _lease(current)["id"] == job["id"]
    assert not ann.get(PY_TARGETS.replace("python", "cpp")).json()["choices"]
    monkeypatch.delenv("GYMHUB_PYTHON_FALLBACK")
    assert not ann.get(PY_TARGETS).json()["choices"]
    ann.post("/api/jobs", json=PY_JOB, headers=H)
    assert not python_board.pings and _lease(current) is None


def test_python_sandbox_uses_no_gpu(fake_modal, tmp_path):
    gym = tmp_path / "gym"
    (gym / "gym.json").write_text(json.dumps({"id": "algo", "runtime": "gymkit", "langs": [{"id": "python", "file": "solution.py"}]}))
    final = modalgpu.grade({**JOB, **PY_JOB, "slug": "k", "requires": {"gpu": False}}, Backend())
    [box] = Box.made
    assert "gpu" not in box.kwargs and box.kwargs["block_network"] and box.terminated
    assert "gymkit gyms/algo test k --lang python" in box.execs[-1][0][2]
    assert final["hardware"] == "CPU (Modal)" and final["ok"]
    assert final["usage"]["kind"] == "cpu" and "gpu" not in final["usage"]
    assert final["user_progress"]["exercises"]["k"]["solved"]


def test_native_labs_require_an_explicit_compatible_card_and_reserve_before_leasing(gpu_board):
    from gymhub import flashgpu

    store = gpu_board.store
    store.set("gyms", "flash-kernels", {"title": "Flash", "source": "bundle", "visibility": "public",
              "bundle": JOB["bundle"], "requires": {"gpu": True}, "langs": [{"id": "triton"}],
              "order": 1, "updated_at": time.time()})
    for slug in flashgpu.LABS:
        store.set("problems", "flash-kernels__" + slug, {"gym": "flash-kernels", "slug": slug,
                  "title": slug, "langs": ["triton"], "order": 1})
    owner, ann = _people(gpu_board)
    host = _host(gpu_board, owner)
    url = "/api/run-targets?gym=flash-kernels&lang=triton&slug="
    assert [x["target"]["cloud"] for x in ann.get(url + "hopper").json()["choices"]] == ["H100", "B200"]
    assert [x["target"]["cloud"] for x in ann.get(url + "blackwell").json()["choices"]] == ["B200"]
    job = {"gym": "flash-kernels", "slug": "blackwell", "lang": "triton", "action": "bench", "code": "pass"}
    assert ann.post("/api/jobs", json=job, headers=H).status_code == 400
    for gpu in ["T4", "H100"]:
        assert ann.post("/api/jobs", json=dict(job, target={"cloud": gpu}), headers=H).status_code == 403
    job["target"] = {"cloud": "B200"}
    first, second = [ann.post("/api/jobs", json=job, headers=H).json()["id"] for _ in range(2)]
    assert gpu_board.pings
    lease = _lease(host)
    assert lease["id"] == first and lease["hardware"] == "NVIDIA B200 (Modal)"
    assert _lease(host) is None
    assert "allowance" in store.get("jobs", second)["output"]
    usage = {"kind": "gpu", "gpu": "B200", "seconds": 6, "cpu": 1, "memory_mb": 4096}
    reply = host.post(f"/v1/worker/jobs/{first}/complete", json={"lease_id": lease["lease_id"],
                      "final": {"status": "done", "ok": False, "usage": usage}})
    assert reply.status_code == 200
    assert store.get("modal_spend", spend.day())["holds"] == {}
    assert gpufallback.spent_today(store, "g_2") == pytest.approx(spend.price(usage), abs=1e-6)


@pytest.mark.parametrize("gpu,request_name", [("H100", "H100!"), ("B200", "B200")])
def test_exact_modal_gpu_no_silent_upgrades(fake_modal, gpu, request_name, tmp_path):
    from gymhub import flashgpu

    gym = tmp_path / "gym"
    (gym / "problems" / "k").rename(gym / "problems" / "hopper")
    (gym / "gym.json").write_text(json.dumps({"id": "flash-kernels", "runtime": "gpu_gym",
                                             "langs": [{"id": "triton", "file": "solution.py"}]}))
    job = dict(JOB, gym="flash-kernels", slug="hopper", lang="triton", target={"cloud": gpu})
    assert not modalgpu.grade(dict(job, slug="fa2"), Backend())["ok"]
    assert not Box.made
    result = modalgpu.grade(job, Backend())
    assert Box.made[0].kwargs["gpu"] == request_name
    assert Box.made[0].kwargs["timeout"] == flashgpu.MAX_SECONDS
    assert result["hardware"] == f"NVIDIA {gpu} (Modal)" and result["usage"]["gpu"] == gpu


def test_native_worker_capability_and_shared_board_limit(gpu_board, monkeypatch):
    owner, ann = _people(gpu_board)
    old = {key: value for key, value in modalgpu.capabilities().items() if key != "flash_gpus"}
    _machine(gpu_board, owner, "older-host", old)
    store = gpu_board.store
    job = dict(JOB, gym="flash-kernels", slug="hopper", lang="triton", requires={"gpu": True},
               uid="g_2", target={"cloud": "H100"}, lease_id="one", started_at=time.time())
    assert not gpufallback.native_choices(store, job)
    assert not gpufallback.takes(store, job, "older-host")
    _host(gpu_board, owner)
    monkeypatch.setenv("GYMHUB_DAILY_MODAL_USD", "0.05")
    choices = gpufallback.native_choices(store, job)
    assert not choices[0]["blocked"] and choices[1]["blocked"]
    assert not gpufallback.reserve_native(store, job)
    other = dict(job, uid="other", lease_id="two")
    assert gpufallback.reserve_native(store, other)
    gpufallback.release_native(store, other)
    assert list(store.get("modal_spend", spend.day())["holds"]) == ["one"]
    gpufallback.release_native(store, job)
    assert not gpufallback.reserve_native(store, other)


def test_comparison_ships_measurement_code_into_cloud_grader(fake_modal):
    import io
    import tarfile

    final = modalgpu.grade(dict(JOB, action="bench", options={"comparison": True, "runs": 7}), Backend(), log=lambda *_: None)
    assert final["ok"]
    with tarfile.open(fileobj=io.BytesIO(Box.made[0].files["/in/work.tar"])) as payload:
        names = payload.getnames()
        assert any(name.endswith("gymkit/memory.py") for name in names)
        assert any(name.endswith("gpu_gym/runner.py") for name in names)
        assert not any("/solution/" in name for name in names)


SCRATCH = {**PY_JOB, "action": "scratch", "target": {"cloud": "CPU"}, "code": "x = np.arange(3)\nx"}
SCRATCH_TARGETS = PY_TARGETS + "&scratch=true"


@pytest.mark.parametrize("admin", [False, True])
def test_scratch_cpu_is_explicit_and_private(python_board, admin):
    owner, ann = _people(python_board)
    learner = owner if admin else ann
    host = _host(python_board, owner)
    personal = _machine(python_board, learner, "personal", {"bundles": True})
    [choice] = learner.get(SCRATCH_TARGETS).json()["choices"]
    assert choice["target"] == {"cloud": "CPU"} and not choice["blocked"]
    assert not python_board.pings
    for target in (None, {"runner": "personal"}, {"cloud": "T4"}):
        assert learner.post("/api/jobs", headers=H, json={**SCRATCH, "target": target}).status_code in (400, 403)
    assert not python_board.pings
    job = learner.post("/api/jobs", headers=H, json={**SCRATCH, "options": {"cases": [1]}}).json()
    assert python_board.pings and _lease(personal) is None
    leased = host.post("/v1/worker/lease", json={"gyms": []}).json()["job"]
    assert leased["id"] == job["id"] and leased["code"] == SCRATCH["code"]
    assert leased["isolated"] and leased["action"] == "run" and leased["options"] == {"scratchpad": True}
    assert leased["hardware"] == "CPU (Modal)" and not leased["bundle"] and "user_progress" not in leased
    assert (ann if admin else owner).get("/api/jobs/" + job["id"]).status_code == 404
    final = {"status": "done", "ok": True, "output": "array([0, 1, 2])",
             "usage": {"kind": "cpu", "seconds": 10, "cpu": 1, "memory_mb": 4096}}
    assert host.post(f"/v1/worker/jobs/{job['id']}/complete", json={"final": final, "lease_id": leased["lease_id"]}).is_success
    assert gpufallback.spent_today(python_board.store, leased["uid"]) > 0
    assert python_board.store.get("jobs", job["id"])["code"] is None
    assert not learner.get("/api/gyms/algo/problems/p").json()["jobs"]
    assert not list(python_board.store.where("workspaces", "uid", leased["uid"]))
    assert not list(python_board.store.where("user_progress", "uid", leased["uid"]))


def test_gpu_scratch_is_admin_only_even_on_cuda_only_exercises(gpu_board):
    owner, ann = _people(gpu_board)
    host = _host(gpu_board, owner)
    url = "/api/run-targets?gym=gpu&slug=k&lang=python&scratch=true"
    request = {**SCRATCH, "gym": "gpu", "slug": "k", "target": {"cloud": "T4"}}
    assert not ann.get(url).json()["choices"]
    assert ann.post("/api/jobs", headers=H, json=request).status_code == 403
    assert owner.post("/api/jobs", headers=H, json={**request, "target": {"cloud": "CPU"}}).status_code == 403
    assert not gpu_board.pings
    [choice] = owner.get(url).json()["choices"]
    assert choice["target"] == {"cloud": "T4"}
    job = owner.post("/api/jobs", headers=H, json=request).json()
    assert gpu_board.pings
    leased = host.post("/v1/worker/lease", json={"gyms": []}).json()["job"]
    assert leased["id"] == job["id"] and leased["requires"]["gpu"]
    assert not gpufallback.takes(gpu_board.store, {**leased, "uid": "g_2"}, "modal", host=modalgpu.capabilities())


def test_scratch_needs_access_budget_and_compatible_host(python_board, monkeypatch):
    owner, ann = _people(python_board)
    caps = modalgpu.capabilities()
    del caps["python_scratch"]
    old = _machine(python_board, owner, "old", {**caps, "wake_url": WAKE})
    assert not ann.get(SCRATCH_TARGETS).json()["choices"]
    assert ann.post("/api/jobs", headers=H, json=SCRATCH).status_code == 403
    _host(python_board, owner)
    assert client(python_board).post("/api/jobs", headers=H, json=SCRATCH).status_code == 401
    job = ann.post("/api/jobs", headers=H, json=SCRATCH).json()
    assert _lease(old) is None
    ann.post("/api/jobs/" + job["id"] + "/cancel", headers=H)
    assert python_board.store.get("jobs", job["id"])["code"] is None
    monkeypatch.setenv("GYMHUB_GPU_FALLBACK_USER_USD", "0")
    assert ann.get(SCRATCH_TARGETS).json()["choices"][0]["blocked"]
    assert ann.post("/api/jobs", headers=H, json=SCRATCH).status_code == 403
    monkeypatch.setenv("GYMHUB_GPU_FALLBACK_USER_USD", "1")
    owner.put("/api/admin/settings", json={"members_can_run": False}, headers=H)
    assert not ann.get(SCRATCH_TARGETS).json()["choices"]
    assert ann.post("/api/jobs", headers=H, json=SCRATCH).status_code == 403
    monkeypatch.delenv("GYMHUB_PYTHON_FALLBACK")
    assert not owner.get(SCRATCH_TARGETS).json()["choices"]


@pytest.mark.parametrize("gpu", [False, True])
def test_sandbox_runs_scratch_source_without_grader(fake_modal, tmp_path, gpu):
    import io
    import subprocess
    import tarfile

    job = {**SCRATCH, "id": "cell", "action": "run", "options": {"scratchpad": True}, "isolated": True,
           "requires": {"gpu": gpu}, "target": {"cloud": "T4" if gpu else "CPU"}}
    final = modalgpu.grade(job, Backend())
    [box] = Box.made
    assert box.terminated and box.kwargs["block_network"]
    assert box.kwargs.get("gpu") == ("T4" if gpu else None)
    assert final["usage"]["kind"] == ("gpu" if gpu else "cpu") and "user_progress" not in final
    assert box.execs[-1][1]["timeout"] == 20
    with tarfile.open(fileobj=io.BytesIO(box.files["/in/work.tar"])) as archive:
        assert set(archive.getnames()) == {".", "./scratch.py", "./cell.py"}
        for name in ("scratch.py", "cell.py"):
            (tmp_path / name).write_bytes(archive.extractfile("./" + name).read())
    pytest.importorskip("numpy")
    result = subprocess.check_output([sys.executable, "-I", "-u", "scratch.py"], cwd=tmp_path, text=True)
    assert result.strip() == "array([0, 1, 2])"


@pytest.mark.parametrize("action", ["run", "test"])
@pytest.mark.parametrize("with_gpu", [True, False])
def test_rattle_needs_prepared_host_and_member_allowance(gpu_board, monkeypatch, action, with_gpu):
    from gymhub import routing

    owner, ann = _people(gpu_board)
    req = routing.requirements("rattle", None, "rattle")
    gym = {"title": "Rattle", "source": "bundle", "visibility": "public", "requires": req,
           "langs": [{"id": "rattle"}], "bundle": {"sha": "a" * 64, "key": "k"}}
    gpu_board.store.set("gyms", "rattle", gym)
    gpu_board.store.set("problems", "rattle__p", {"gym": "rattle", "slug": "p", "title": "P", "langs": ["rattle"]})
    path = "/api/run-targets?gym=rattle&slug=p&lang=rattle"
    if not with_gpu:
        monkeypatch.delenv("GYMHUB_GPU_FALLBACK_IMAGE")
    old = _host(gpu_board, owner)
    assert ann.get(path).json()["choices"] == []
    monkeypatch.setenv("GYMHUB_RATTLE_MODAL_IMAGE", "prebuilt")
    monkeypatch.setenv("GYMHUB_RATTLE_PREBUILT_ID", "im-prepared")
    host = _host(gpu_board, owner)
    cloud, = ann.get(path).json()["choices"]
    assert cloud["target"] == {"cloud": "CPU"} and "Rattle" in cloud["hardware"]
    body = {"gym": "rattle", "slug": "p", "lang": "rattle", "action": action, "code": "source"}
    if action == "run":
        body["target"] = cloud["target"]
    reply = ann.post("/api/jobs", json=body, headers=H).json()
    assert "Rattle" in reply["warning"] and gpu_board.pings
    assert not _lease(old)
    monkeypatch.setenv("GYMHUB_GPU_FALLBACK_USER_USD", "0")
    assert not _lease(host)
    monkeypatch.setenv("GYMHUB_GPU_FALLBACK_USER_USD", "0.10")
    leased = _lease(host)
    assert leased["id"] == reply["id"]
    assert leased["hardware"] == "CPU x86_64 (Modal)"
    if not with_gpu:
        assert not gpufallback.available(gpu_board.store)
        assert not gpufallback.available(gpu_board.store, cpu=True)
        _submit(ann)
        assert not _lease(host)


def test_lesson_requires_new_rattle_host_and_wakes_it(gpu_board, monkeypatch):
    owner, ann = _people(gpu_board)
    monkeypatch.setenv("GYMHUB_RATTLE_MODAL_IMAGE", "prebuilt")
    monkeypatch.setenv("GYMHUB_RATTLE_PREBUILT_ID", "im-prepared")
    gpu_board.store.set("gyms", "rattle", {"source": "bundle", "visibility": "public", "title": "Rattle",
                                           "bundle": {"sha": "a" * 64, "key": "k"}})
    gpu_board.store.set("problems", "rattle__p", {"gym": "rattle", "slug": "p", "kind": "lesson"})
    body = {"gym": "rattle", "slug": "p", "lang": "rattle", "action": "rattle_lesson", "code": "fn main() {}"}
    old = _machine(gpu_board, owner, "old", {**modalhost.grading_capabilities(), "rattle_lessons": False,
                                             "task_host": True, "wake_url": WAKE})
    assert ann.post("/api/jobs", json=body, headers=H).status_code == 503
    host = _host(gpu_board, owner)
    monkeypatch.setenv("GYMHUB_GPU_FALLBACK_USER_USD", "0")
    assert ann.post("/api/jobs", json=body, headers=H).status_code == 429
    monkeypatch.setenv("GYMHUB_GPU_FALLBACK_USER_USD", "0.10")
    reply = ann.post("/api/jobs", json=body, headers=H).json()
    assert gpu_board.pings and not _lease(old)
    job = _lease(host)
    assert job["id"] == reply["id"] and job["rattle_lesson"] and job["action"] == "run"


@pytest.mark.parametrize("lesson,stream", [(True, True), (False, False)])
def test_queued_rattle_retries_missed_wake(gpu_board, monkeypatch, lesson, stream):
    owner, ann = _people(gpu_board)
    monkeypatch.setenv("GYMHUB_RATTLE_MODAL_IMAGE", "prebuilt")
    monkeypatch.setenv("GYMHUB_RATTLE_PREBUILT_ID", "im-prepared")
    host = _host(gpu_board, owner)
    store = gpu_board.store
    store.set("gyms", "rattle", {"source": "bundle", "visibility": "public", "title": "Rattle",
                                 "bundle": {"sha": "a" * 64, "key": "k"}})
    store.set("problems", "rattle__p", {"gym": "rattle", "slug": "p", "kind": "lesson" if lesson else "code",
                                        "langs": ["rattle"]})
    body = {"gym": "rattle", "slug": "p", "lang": "rattle", "code": "fn main() {}",
            "action": "rattle_lesson" if lesson else "run"}
    jid = ann.post("/api/jobs", json=body, headers=H).json()["id"]
    path = f"/api/jobs/{jid}"
    assert ann.get(path).json()["status"] == "queued" and len(gpu_board.pings) == 1
    store.set("jobs", jid, {"created_at": time.time() - 60}, merge=True)
    monkeypatch.setattr(gpu_board, "_next_rattle_wake", 0)
    if stream:
        monkeypatch.setattr(gpu_board, "JOB_KEEPALIVE_SECONDS", 0.02)
        monkeypatch.setattr(gpu_board, "STREAM_SECONDS", 1)  # a busy runner can take 0.2 s for the first event
        assert ": keep-alive" in ann.get(path + "/events").text
    else:
        assert ann.get(path).json()["status"] == "queued"
    assert len(gpu_board.pings) == 2 and gpu_board.pings[0] == gpu_board.pings[1]
    assert ann.get(path).json()["status"] == "queued" and len(gpu_board.pings) == 2
    # The retry must still enforce allowance and must stop once leased.
    monkeypatch.setattr(gpu_board, "_next_rattle_wake", 0)
    monkeypatch.setenv("GYMHUB_GPU_FALLBACK_USER_USD", "0")
    assert ann.get(path).json()["status"] == "queued" and len(gpu_board.pings) == 2
    monkeypatch.setenv("GYMHUB_GPU_FALLBACK_USER_USD", "0.10")
    assert _lease(host)["id"] == jid
    monkeypatch.setattr(gpu_board, "_next_rattle_wake", 0)
    assert ann.get(path).json()["status"] == "running" and len(gpu_board.pings) == 2


def test_rattle_host_only_validates_board_seed(gpu_board, monkeypatch):
    from gymhub import courses, gymversions

    owner, _ = _people(gpu_board)
    monkeypatch.setenv("GYMHUB_RATTLE_MODAL_IMAGE", "prebuilt")
    monkeypatch.setenv("GYMHUB_RATTLE_PREBUILT_ID", "im-prepared")
    host = _host(gpu_board, owner)
    data = courses._pack(courses.courses(only=["rattle"])[0])
    from unittest.mock import Mock
    version = gymversions.upload(gpu_board.store, Mock(), data, "u", "owner@example.com")
    assert not _lease(host)
    gpu_board.store.set("gym_versions", version["id"], {"source": courses.HOSTED_SOURCE}, merge=True)
    leased = _lease(host)
    assert leased["id"] == version["job"]
    assert leased["hardware"] == "CPU x86_64 (Modal)"


# ---- an optional Run on two T4s (four Distributed GPU labs) -------------------------------------------

PAIR = {"cloud": "T4:2"}
RING = {"gym": "distributed-gpu", "slug": "dist_ring", "lang": "python", "action": "run", "code": "pass"}


@pytest.fixture
def ring_board(python_board):
    store = python_board.store
    store.set("gyms", "distributed-gpu", {**store.get("gyms", "algo"), "title": "Distributed"})
    for slug in ("dist_ring", "dist_ddp"):
        store.set("problems", "distributed-gpu__" + slug, {"gym": "distributed-gpu", "slug": slug, "title": slug,
                                                           "langs": ["python"], "order": 0})
    return python_board


def test_two_gpus_are_an_explicit_choice_for_run_only(ring_board):
    owner, ann = _people(ring_board)
    host = _host(ring_board, owner)
    url = "/api/run-targets?gym=distributed-gpu&lang=python&slug="
    [pair, cpu] = ann.get(url + "dist_ring").json()["choices"]
    assert pair["target"] == PAIR and pair["name"] == "Cloud 2 × T4 (Modal)" and not pair["blocked"]
    assert pair["hardware"] == "Run only · 90 s limit · up to $0.039"
    assert cpu["target"] == {"cloud": "CPU"}
    assert [c["target"] for c in ann.get(url + "dist_ddp").json()["choices"]] == [{"cloud": "CPU"}]
    for body in ({**RING, "action": "test"}, {**RING, "action": "bench"}, {**RING, "slug": "dist_ddp"}, PY_JOB):
        assert ann.post("/api/jobs", json={**body, "target": PAIR}, headers=H).status_code == 403
    assert not ring_board.pings
    # Auto stays on the CPU.
    auto = ann.post("/api/jobs", json=RING, headers=H).json()
    lease = _lease(host)
    assert lease["id"] == auto["id"] and lease["hardware"] == "CPU (Modal)"


def test_two_gpus_reserve_the_whole_run_and_charge_what_it_used(ring_board):
    owner, ann = _people(ring_board)
    old = _machine(ring_board, owner, "old", {**modalgpu.capabilities(), "flash_gpus": ["H100", "B200"], "wake_url": WAKE})
    body = {**RING, "target": PAIR}
    assert ann.post("/api/jobs", json=body, headers=H).status_code == 403  # no host has two T4s
    host = _host(ring_board, owner)
    mine = _machine(ring_board, ann, "own", {"bundles": True, "arch": "arm64"})
    reply = ann.post("/api/jobs", json=body, headers=H).json()
    assert "two T4 GPUs" in reply["warning"] and "not recorded" in reply["warning"] and ring_board.pings
    assert _lease(old) is None and _lease(mine) is None
    lease = _lease(host)
    assert lease["id"] == reply["id"] and lease["hardware"] == "2 × Tesla T4 (Modal)"
    store = ring_board.store
    most = 90 * (0.0003 + 2 * 0.00003942 + 8 * 0.00000667)
    for doc in (store.get("modal_spend", spend.day()), store.get("gpu_spend", f"{spend.day()}__g_2")):
        assert list(doc["holds"].values()) == [pytest.approx(most)]
    # Each hold is $0.039, so ten cents cover two runs at a time.
    more = [ann.post("/api/jobs", json=body, headers=H).json()["id"] for _ in range(2)]
    assert _lease(host)["id"] == more[0] and _lease(host) is None
    assert "allowance" in store.get("jobs", more[1])["output"]
    usage = {"kind": "gpu", "gpu": "T4:2", "seconds": 20, "cpu": 2, "memory_mb": 8192}
    final = {"status": "done", "ok": True, "output": "ok", "hardware": lease["hardware"], "usage": usage}
    assert host.post(f"/v1/worker/jobs/{lease['id']}/complete", json={"final": final, "lease_id": lease["lease_id"]}).is_success
    assert gpufallback.spent_today(store, "g_2") == pytest.approx(most * 20 / 90, abs=1e-6)
    assert len(store.get("modal_spend", spend.day())["holds"]) == 1
    assert store.get("solves", "g_2__distributed-gpu__dist_ring__python") is None


def test_two_gpu_sandbox_runs_the_two_rank_case_with_nccl(fake_modal, tmp_path, monkeypatch):
    import io
    import tarfile

    gym = tmp_path / "gym"
    (gym / "problems" / "k").rename(gym / "problems" / "dist_ring")
    (gym / "gym.json").write_text(json.dumps({"id": "distributed-gpu", "runtime": "gymkit", "langs": [{"id": "python", "file": "solution.py"}]}))
    job = {**JOB, **RING, "requires": {"gpu": False}, "target": PAIR, "options": {"cases": [{"world_size": 3}]}}
    for wrong in ({"action": "test"}, {"slug": "dist_ddp"}):
        assert modalgpu.grade({**job, **wrong}, Backend())["status"] == "error"
    assert not Box.made
    final = modalgpu.grade(job, Backend())
    [box] = Box.made
    wanted = {"gpu": "T4:2", "cpu": 2, "memory": 8192, "timeout": 90, "block_network": True}
    assert {key: box.kwargs[key] for key in wanted} == wanted and box.terminated
    (_, _, script), options = box.execs[-1]
    assert "run dist_ring" in script and "--only-custom" in script and options["timeout"] < 90
    assert options["env"]["GYMHUB_RANK_DEVICE"] == "cuda" and int(options["env"]["GYMHUB_RANK_SECONDS"]) < options["timeout"]
    with tarfile.open(fileobj=io.BytesIO(box.files["/in/work.tar"])) as work:
        name, = [n for n in work.getnames() if n.endswith("custom_cases.json")]
        assert [case["world_size"] for case in json.load(work.extractfile(name))] == [2]
    assert final["ok"] and final["hardware"] == "2 × Tesla T4 (Modal)"
    assert final["usage"]["gpu"] == "T4:2" and spend.price(final["usage"]) is not None
    # Modal may take the GPUs away. That is not a wrong answer.
    monkeypatch.setattr(Box, "exec", lambda self, *args, **kw: Proc(["case 1\n"], 137) if args[:2] == ("sh", "-c") else Proc())
    stopped = modalgpu.grade(job, Backend())
    assert not stopped["ok"] and "says nothing about your code" in stopped["output"]


def test_two_gpu_labs_exist_in_the_course():
    from pathlib import Path

    from gymhub import flashgpu

    course = (Path(flashgpu.__file__).parents[1] / "gymhub" / "curricula" / "distributed-gpu.gym.md").read_text()
    for slug in flashgpu.PAIR_LABS:
        statement = course.split(f"\nid: {slug}\n", 1)[1].split("\n### Starter", 1)[0]
        assert "**Cloud 2 × T4**" in statement
    assert course.count("**Cloud 2 × T4**") == len(flashgpu.PAIR_LABS)
