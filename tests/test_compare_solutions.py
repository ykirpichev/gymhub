"""Coach comparisons run two private benchmarks, never two submissions."""

import os
import subprocess
from types import SimpleNamespace

import pytest

from gymhub import jobqueue
from gymhub.runner import adapters
from tests.test_board_auth import H, board  # noqa: F401
from tests.test_ui import REPO
from tests.test_workspaces import _setup


def test_temporary_benchmarks_do_not_change_work(board):
    owner, ann, bob = _setup(board)
    store = board.store
    body = {"action": "compare", "code": "alternative", "gym": "algo", "slug": "p", "lang": "python",
            "options": {"runs": 100, "profile": True, "bet": 2}}
    for c in (owner, ann):
        before = c.get("/api/gyms/algo/problems/p").json()
        jid = c.post("/api/jobs", json=body, headers=H).json()["id"]
        assert bob.get(f"/api/jobs/{jid}").status_code == 404
        job = jobqueue.lease(store, ["algo"], "local", capabilities={"arch": "arm64"})
        assert job["id"] == jid and job["action"] == "bench" and job["isolated"]
        assert job["options"] == {"comparison": True, "runs": 7} and "expire_at" in job
        assert "user_progress" not in job
        output = "  time    1.2500 ms median   min 1.1000  max 1.3400  7 runs\n"
        output += "  peak    python 123456 bytes\n  peak    rss 55050240 bytes\n"
        assert jobqueue.complete(store, jid, "local", {"status": "done", "ok": True, "output": output},
                                 {"exercises": {"p": {"bad": True}}}, lease_id=job["lease_id"])
        result = c.get(f"/api/jobs/{jid}").json()
        assert result["measurement"] == {"kind": "time", "ms": 1.25, "min": 1.1, "max": 1.34, "runs": 7,
                                         "peak_bytes": {"python": 123456, "rss": 55050240}}
        assert c.get(f"/api/jobs/{jid}/code").status_code == 404
        after = c.get("/api/gyms/algo/problems/p").json()
        assert after["problem"]["current"] == before["problem"]["current"]
        for key in ("progress", "jobs", "bests"):
            assert after[key] == before[key]
        assert not store.get("bests", f"{job['uid']}__algo__p__python")
        assert not store.get("user_progress", f"{job['uid']}__algo")


def test_cancel_and_permissions(board):
    owner, ann, _ = _setup(board)
    body = {"action": "compare", "gym": "algo", "slug": "p", "lang": "python", "code": "temporary"}
    assert ann.post("/api/jobs", json={**body, "code": ""}, headers=H).status_code == 400
    jid = ann.post("/api/jobs", json=body, headers=H).json()["id"]
    assert ann.post(f"/api/jobs/{jid}/cancel", headers=H).is_success
    assert board.store.get("jobs", jid)["code"] is None
    owner.put("/api/admin/settings", json={"allowed_domains": ["example.com"], "members_can_run": False}, headers=H)
    assert ann.post("/api/jobs", json=body, headers=H).status_code == 403


def test_actual_test_suite_timing(tmp_path, monkeypatch, capsys):
    from gymkit.gym import load_gym
    from gymkit.runner import run_bench

    monkeypatch.setenv("GYMKIT_PROGRESS_FILE", str(tmp_path / "progress.json"))
    gym = load_gym(REPO / "examples/gyms/hello")
    problem = gym.load("sum_list")
    file = tmp_path / "solution.py"
    for line in ("return sum(nums)", "return sum(list(nums))"):
        file.write_text(f"def solve(nums):\n    {line}\n")
        assert run_bench(gym, problem, "python", runs=7, time_tests=True, path=file)
        timing = jobqueue._measurement(capsys.readouterr().out, 7)
        assert timing["kind"] == "suite" and 0 < timing["min"] <= timing["ms"] <= timing["max"]
    file.write_text("def solve(nums):\n    return 42\n")
    assert not run_bench(gym, problem, "python", time_tests=True, path=file)
    assert jobqueue._measurement(capsys.readouterr().out, 7) is None


def test_benchmark_output_and_commands():
    line = "  time    0.2300 ms median   min 0.2000  max 0.2400  7 runs on 10 elements"
    assert jobqueue._measurement(line, 7)["ms"] == 0.23
    assert "peak_bytes" not in jobqueue._measurement(line, 7)
    cuda = "\n  peak    cuda 0 bytes"
    assert jobqueue._measurement(line + cuda, 7)["peak_bytes"] == {"cuda": 0}
    for invalid in (cuda + cuda, "\n  peak    rss -1 bytes", "\n  peak    other 123 bytes"):
        assert "peak_bytes" not in jobqueue._measurement(line + invalid, 7)
    assert jobqueue._measurement(line, 5) is None
    assert jobqueue._measurement(line + "\n" + line, 7) is None
    assert jobqueue._measurement("time 1.23 ms median", 7) is None
    options = {"comparison": True, "runs": 7}
    kit = adapters.kit_adapter("algo")
    assert "--time-tests" in kit.command("bench", "merge_intervals", "python", options)
    assert "--time-tests" not in kit.command("bench", "merge_intervals", "python", {})
    for adapter in (kit, adapters.gpu_adapter()):
        assert "--measure-memory" in adapter.bench_args(options)
        assert "--measure-memory" not in adapter.bench_args({})


def test_real_memory_comparison_after_timing(tmp_path):
    kit = adapters.bundle_adapter(REPO / "examples/gyms/hello")
    file = tmp_path / "solution.py"
    peaks = []
    for size in (0, 1024 * 1024):
        file.write_text(f"def solve(nums):\n    scratch = bytearray({size})\n    return sum(nums)\n")
        cmd = kit.command("bench", "sum_list", "python", {"comparison": True, "runs": 7}, file)
        env = {**os.environ, "GYMKIT_PROGRESS_FILE": str(tmp_path / "progress.json")}
        result = subprocess.run(cmd, env=env, capture_output=True, text=True, check=True, timeout=30)
        assert result.stdout.index("  suite ") < result.stdout.index("  peak ")
        reading = jobqueue._measurement(result.stdout, 7)["peak_bytes"]
        assert reading["rss"] > 0
        peaks.append(reading["python"])
    assert peaks[1] - peaks[0] >= 1024 * 1024 - 1024


def test_cuda_peak_counts_only_additional_allocations():
    from gymkit.memory import cuda_peak

    calls = []
    cuda = SimpleNamespace(
        synchronize=lambda: calls.append("sync"),
        memory_allocated=lambda: 1024,
        reset_peak_memory_stats=lambda: calls.append("reset"),
        max_memory_allocated=lambda: 5120,
    )
    assert cuda_peak(cuda, lambda: calls.append("solve")) == 4096
    assert calls == ["sync", "reset", "solve", "sync"]
    cuda.max_memory_allocated = lambda: 1024
    assert cuda_peak(cuda, lambda: None) == 0


def test_gpu_comparison_replays_first_input_after_timing(monkeypatch, capsys):
    torch = pytest.importorskip("torch")
    from gpu_gym import runner
    from gpu_gym.spec import Param, Problem

    seen = []
    problem = Problem(
        slug="copy", title="Copy", difficulty="easy", summary="", atol=0, rtol=0,
        params=[Param("n", "int"), Param("out", "tensor", output=True)],
        reference=lambda n, out: out.fill_(n), functional_cases=list,
        performance_case=lambda seed: {"n": seed, "out": torch.empty(1)},
    )
    def solve(case):
        seen.append(case["n"])
        case["out"].fill_(case["n"])

    monkeypatch.setattr(runner, "require_cuda", lambda: None)
    monkeypatch.setattr(runner, "_check_case", lambda *args: None)
    monkeypatch.setattr(runner, "run_functional", lambda *args, **kwargs: True)
    monkeypatch.setattr(runner, "load_solution", lambda *args, **kwargs: solve)
    monkeypatch.setattr(runner, "_time_ms", lambda fn, p, case: fn(case) or 1.0)
    monkeypatch.setattr(runner.progress, "record_bench", lambda *args: None)
    monkeypatch.setattr(torch.cuda, "synchronize", lambda: None)
    monkeypatch.setattr(torch.cuda, "memory_allocated", lambda: 4096)
    monkeypatch.setattr(torch.cuda, "reset_peak_memory_stats", lambda: seen.append("reset"))
    monkeypatch.setattr(torch.cuda, "max_memory_allocated", lambda: 12288)
    assert runner.run_bench(problem, "pytorch", runs=2, warmup=0, compare=False, measure_memory=True)
    assert seen == [0, 20000, 20001, "reset", 20000]
    assert jobqueue._measurement(capsys.readouterr().out, 2)["peak_bytes"] == {"cuda": 8192}
