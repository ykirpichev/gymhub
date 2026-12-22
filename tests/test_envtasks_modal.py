"""M2 step 1: verification in Modal sandboxes (gymhub/envtasks/modalhost.py), against a fake `modal` module:
no network, PID 1 that exits on SIGTERM, hard timeout, terminate as soon as the check returns, and the
same verdicts as Docker. The real thing is measured by examples/modal-spike/ (docs: m2-modal.md)."""

import io
import json
import sys
import tarfile
import types

import pytest

from gymhub.envtasks import modalhost, snapshot, taskhost

pytestmark = pytest.mark.skipif(sys.version_info < (3, 11), reason="tomllib is Python 3.11+")

IMAGE = "ghcr.io/x/task:env-0123456789abcdef@sha256:" + "a" * 64
CONFIG = {"environment": {"workdir": "/app"}, "verifier": {"timeout_sec": 30, "environment": {"cpus": 1, "memory_mb": 1024}}}


def test_modal_drain_releases_wake_on_exit(monkeypatch):
    import runpy
    from pathlib import Path
    from unittest.mock import MagicMock

    modal = MagicMock()
    modal.is_local.return_value = False
    modal.App.return_value.function.side_effect = lambda **kw: lambda fn: fn
    modal.fastapi_endpoint.side_effect = lambda **kw: lambda fn: fn
    state = {"token": "test", "wake_key": "key", "alive_at": 0}
    modal.Dict.from_name.return_value = state
    monkeypatch.setitem(sys.modules, "modal", modal)
    monkeypatch.setattr(sys, "path", list(sys.path))
    monkeypatch.setenv("GYMHUB_API", "https://example.invalid")
    monkeypatch.setenv("GYMHUB_TASK_HOST", "modal")
    monkeypatch.setenv("GYMHUB_MODAL_APP", "test-host")
    monkeypatch.setattr(modalhost, "sessions_enabled", lambda: False)
    monkeypatch.setattr(modalhost, "serve", lambda *args, **kwargs: 0)
    host = runpy.run_path(str(Path(__file__).resolve().parents[1] / "deploy/modal/taskhost.py"))
    drain = host["drain"]
    drain.spawn = MagicMock()
    assert host["wake"]("key") == {"ok": True}
    assert host["wake"]("key")["running"]
    assert drain() == 0
    assert host["wake"]("key") == {"ok": True}
    assert drain.spawn.call_count == 2


def _snap() -> bytes:
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w") as tar:
        info = tarfile.TarInfo("answer")
        info.size = 3
        tar.addfile(info, io.BytesIO(b"ok\n"))
    return snapshot.normalize(out.getvalue())


class FakeProcess:
    def __init__(self, returncode=0):
        self.returncode = returncode

    def wait(self):
        return self.returncode


class FakeFS:
    def __init__(self, box):
        self.box = box

    def write_bytes(self, data, path):
        self.box.files[path] = bytes(data)

    def read_bytes(self, path):
        if path not in self.box.files:
            raise FileNotFoundError(path)
        return self.box.files[path]


class FakeSandbox:
    created: list = []
    reward: bytes | None = b'{"reward": 1}'
    fail_exec = False

    def __init__(self, args, kwargs):
        self.args, self.kwargs, self.files, self.execs, self.terminated = args, kwargs, {}, [], False
        self.filesystem = FakeFS(self)

    @classmethod
    def create(cls, *args, **kwargs):
        box = cls(args, kwargs)
        cls.created.append(box)
        return box

    def exec(self, *args, **kwargs):
        self.execs.append((args, kwargs))
        if args[0] == "bash":
            if FakeSandbox.fail_exec:
                raise RuntimeError("connection lost")
            if FakeSandbox.reward is not None:
                self.files["/logs/verifier/reward.json"] = FakeSandbox.reward
            self.files["/logs/verifier/test-stdout.txt"] = b"PASS case_1\n"
        return FakeProcess()

    def terminate(self, *, wait=False):
        assert wait
        self.terminated = True


@pytest.fixture()
def fake_modal(monkeypatch):
    module = types.SimpleNamespace(
        App=types.SimpleNamespace(lookup=lambda name, create_if_missing=False: ("app", name)),
        Image=types.SimpleNamespace(from_registry=lambda ref: ("image", ref)),
        Sandbox=FakeSandbox,
    )
    monkeypatch.setitem(sys.modules, "modal", module)
    FakeSandbox.created, FakeSandbox.reward, FakeSandbox.fail_exec = [], b'{"reward": 1}', False
    return module


def _tests(tmp_path):
    tests = tmp_path / "tests"
    tests.mkdir(exist_ok=True)
    (tests / "test.sh").write_text("true\n")
    return tests


def test_a_check_runs_in_a_locked_down_sandbox_and_is_freed_at_once(fake_modal, tmp_path):
    outcome = modalhost.verify(IMAGE, _tests(tmp_path), _snap(), CONFIG)
    assert outcome["status"] == "passed" and outcome["reward"] == 1.0
    (box,) = FakeSandbox.created
    assert box.args == modalhost.MAIN and "trap 'exit 0' TERM" in box.args[2]  # terminate frees it in < 1 s
    assert box.kwargs["block_network"] is True and box.kwargs["image"] == ("image", IMAGE)
    assert box.kwargs["timeout"] == 30 + modalhost.GRACE_S
    assert box.kwargs["cpu"] == (1.0, 1.0) and box.kwargs["memory"] == (1024, 1024)
    assert not {"secrets", "volumes", "encrypted_ports"} & set(box.kwargs)
    assert box.terminated and outcome["usage"]["terminated"]
    with tarfile.open(fileobj=io.BytesIO(box.files["/in/tests.tar"])) as tar:  # tests are root's (no DAC_OVERRIDE)
        assert {m.uid for m in tar.getmembers()} == {0}


def test_verdicts_match_docker(fake_modal, tmp_path):
    FakeSandbox.reward = b'{"reward": 0, "tests_passed": 3}'
    assert modalhost.verify(IMAGE, _tests(tmp_path), _snap(), CONFIG)["status"] == "failed"
    FakeSandbox.reward = None
    outcome = modalhost.verify(IMAGE, _tests(tmp_path), _snap(), CONFIG)
    assert outcome["status"] == "verifier_error" and outcome["reward"] is None
    assert all(box.terminated for box in FakeSandbox.created)


def test_modal_failures_are_infra_errors_and_still_free_the_sandbox(fake_modal, tmp_path):
    FakeSandbox.fail_exec = True
    with pytest.raises(modalhost.ModalError):
        modalhost.verify(IMAGE, _tests(tmp_path), _snap(), CONFIG)
    assert FakeSandbox.created[-1].terminated
    with pytest.raises(modalhost.ModalError):
        modalhost.verify("ghcr.io/x/task:latest", _tests(tmp_path), _snap(), CONFIG)  # never an unpinned image


def _task(tmp_path, image=IMAGE):
    problem = tmp_path / "gyms" / "terminal" / "problems" / "t"
    (problem / "task" / "tests").mkdir(parents=True)
    (problem / "task" / "tests" / "test.sh").write_text("true\n")
    (problem / "task" / "task.toml").write_text('schema_version = "1.4"\nartifacts = ["/app"]\n[verifier]\ntimeout_sec = 30.0\n'
                                                 '[environment]\nworkdir = "/app"\n')
    (problem / "problem.json").write_text(json.dumps({"kind": "env", "env": {"image": image}}))
    return tmp_path / "gyms"


class FakeBackend:
    def __init__(self, jobs):
        self.jobs, self.completed, self.beats = list(jobs), {}, []

    def heartbeat(self, info):
        self.beats.append(info)
        return 30000

    def lease(self, gyms):
        return self.jobs.pop(0) if self.jobs else None

    def fetch_snapshot(self, job):
        return _snap()

    def update(self, job_id, output):
        return True

    def complete(self, job_id, final):
        self.completed[job_id] = final


def test_serve_verifies_leased_jobs_then_stops_when_idle(fake_modal, tmp_path, monkeypatch):
    monkeypatch.setattr(modalhost.time, "sleep", lambda s: None)
    gyms = _task(tmp_path)
    snap = _snap()
    jobs = [{"id": "ver_1", "action": "verify_env", "gym": "terminal", "slug": "t", "snapshot": snapshot.digest(snap)},
            {"id": "job_2", "action": "test", "gym": "algo", "slug": "x"}]
    backend = FakeBackend(jobs)
    assert modalhost.serve(backend, gyms, idle_s=0.2, log=lambda *_: None) == 1
    assert backend.beats[0]["capabilities"]["task_host"] is True
    assert backend.completed["ver_1"]["result"]["status"] == "passed"
    assert backend.completed["job_2"]["status"] == "error"  # never runs anything but a verification


def test_modal_host_refuses_tasks_without_a_pinned_image(fake_modal, tmp_path):
    gyms = _task(tmp_path, image="")
    final = taskhost.verify_job({"id": "v", "gym": "terminal", "slug": "t", "snapshot": "x"}, lambda job: _snap(), gyms,
                                runtime="modal")
    assert final["status"] == "error" and "pinned" in final["output"]
    assert not FakeSandbox.created


def test_task_host_flag_selects_modal(monkeypatch, fake_modal):
    monkeypatch.setenv("GYMHUB_TASK_HOST", "modal")
    monkeypatch.setenv("MODAL_TOKEN_ID", "x")
    assert taskhost.host_runtime() == "modal" and taskhost.enabled()
    monkeypatch.setenv("GYMHUB_TASK_HOST", "1")
    assert taskhost.host_runtime() == "docker"


def test_open_workspace_backs_off_and_drain_still_exits(monkeypatch, tmp_path):
    from types import SimpleNamespace

    waits = []
    clock = SimpleNamespace(monotonic=lambda: sum(waits), time=lambda: 100 + sum(waits), sleep=waits.append)
    monkeypatch.setattr(modalhost, "time", clock)
    live = {"open": {"sandbox_id": "sb-1", "started": 100, "wall": 300}}
    monkeypatch.setattr(modalhost, "ended", lambda _: sum(waits) >= 20)
    backend = FakeBackend([])
    backend.session_ended = lambda *_: None
    assert modalhost.serve(backend, tmp_path, live=live, idle_s=6) == 0
    assert waits[:4] == [3, 3, 3, 6]
    assert not live and sum(waits) <= 30


@pytest.mark.parametrize("smaller", [{"seconds": 59}, {"cpu": 0.5}, {"memory_mb": 512}])
def test_verifier_checks_the_leased_bounds_before_creation(fake_modal, tmp_path, smaller):
    bounds = {"seconds": 60, "cpu": 1, "memory_mb": 1024, **smaller}
    with pytest.raises(modalhost.ModalError, match="reserved attempt budget"):
        modalhost.verify(IMAGE, _tests(tmp_path), _snap(), CONFIG, bounds=bounds)
    assert not FakeSandbox.created


def test_keepalive_waits_for_confirmed_progress_and_recovers_after_stalls(monkeypatch):
    from gymhub.runner.backends import ApiBackend

    parent = ApiBackend("https://board", "token")
    parent.leases["job"] = "old"
    bound = parent.for_lease({"id": "job", "lease_id": "old"})
    parent.leases["job"] = "new"
    clock = 0
    calls = []
    monkeypatch.setattr(modalhost.time, "monotonic", lambda: clock)

    def send(path, body):
        assert body["lease_id"] == "old"
        calls.append((clock, body["output"]))
        return {"stop": clock >= 105}

    monkeypatch.setattr(bound, "_call", send)

    class Finished:
        def wait(self, seconds):
            nonlocal clock
            assert 0 < seconds <= 30
            end = clock + seconds
            for stamp in (15, 30, 45):
                if clock < stamp <= end:
                    clock = stamp
                    assert not bound.update("job", "progress")
            clock = end
            assert clock <= 105
            return False

    modalhost._keep_lease(bound, "job", Finished(), True)
    assert calls == [(15, "progress"), (30, "progress"), (45, "progress"), (75, None), (105, None)]
    assert bound.update("job", "cancelled")
    assert parent.leases == {"job": "new"}
    fresh = parent.for_lease({"id": "job", "lease_id": "new"})
    assert fresh.renewed_at is None and not fresh.stopped


@pytest.mark.parametrize("reply", [None, {}, {"stop": 0}, RuntimeError(), {"stop": False}])
def test_missing_or_late_ack_cannot_postpone_renewal(monkeypatch, reply):
    from gymhub.runner.backends import ApiBackend

    parent = ApiBackend("https://board", "token")
    parent.leases["j"] = "lease"
    bound = parent.for_lease({"id": "j", "lease_id": "lease"})
    clock = 1
    calls = []
    monkeypatch.setattr(modalhost.time, "monotonic", lambda: clock)

    def send(path, body):
        nonlocal clock
        calls.append(clock)
        if body["output"] is None:
            return {"stop": True}
        clock = 31
        if isinstance(reply, Exception):
            raise reply
        return reply

    monkeypatch.setattr(bound, "_call", send)
    if isinstance(reply, Exception):
        with pytest.raises(RuntimeError):
            bound.update("j", "progress")
    else:
        assert not bound.update("j", "progress")
    assert bound.renewed_at == (1 if isinstance(reply, dict) and reply.get("stop") is False else None)
    waits = iter([False, True])
    modalhost._keep_lease(bound, "j", types.SimpleNamespace(wait=lambda _: next(waits)), True)
    assert calls == [1, 31]
