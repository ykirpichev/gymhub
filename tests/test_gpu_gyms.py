"""More than one GPU gym under gyms/: each grades its own folder (gpu_gym paths, runner adapters, catalog)."""

import json
import shutil
from pathlib import Path

import pytest

from gpu_gym import paths
from gymhub.runner import adapters, catalog

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "gyms" / "gpu-scale"


def test_use_gym_points_gpu_gym_elsewhere_and_back(tmp_path):
    before = (paths.GYM, paths.PROBLEMS, paths.SOLUTIONS)
    with paths.use_gym(tmp_path):
        assert paths.PROBLEMS == tmp_path / "problems" and paths.SOLUTIONS == tmp_path / "solutions"
        from gpu_gym.catalog import iter_problem_dirs

        assert iter_problem_dirs() == []
    assert (paths.GYM, paths.PROBLEMS, paths.SOLUTIONS) == before


def _two_gpu_gyms(root: Path) -> None:
    for gym_id, langs in (("gpu", ["cuda", "pytorch"]), ("kernels-two", ["pytorch"])):
        target = root / "gyms" / gym_id
        shutil.copytree(EXAMPLE, target)
        manifest = json.loads((target / "gym.json").read_text())
        manifest["id"] = gym_id
        manifest.pop("publish", None)
        manifest["langs"] = [lang for lang in manifest["langs"] if lang["id"] in langs]
        (target / "gym.json").write_text(json.dumps(manifest))


def test_each_gpu_gym_gets_its_own_adapter(tmp_path, monkeypatch):
    _two_gpu_gyms(tmp_path)
    monkeypatch.setattr(adapters, "REPO", tmp_path)
    from gymhub import packages

    monkeypatch.setattr(packages, "GYMS", tmp_path / "gyms")
    found = adapters.all_adapters()
    assert set(found) == {"gpu", "kernels-two"}
    gpu, two = found["gpu"], found["kernels-two"]
    assert gpu.runtime == two.runtime == "gpu_gym"
    assert gpu.env == {}  # gyms/gpu is gpu_gym's default folder
    assert two.env == {"GPU_GYM_ROOT": str(tmp_path / "gyms" / "kernels-two")}
    assert two.lang_files == {"pytorch": "solution.py"}
    assert two.solutions_dir == tmp_path / "gyms" / "kernels-two" / "solutions"


def test_catalog_of_a_second_gpu_gym_reads_its_own_exercises(tmp_path):
    pytest.importorskip("torch")
    _two_gpu_gyms(tmp_path)
    built = catalog.build(tmp_path / "gyms" / "kernels-two")
    assert [item["slug"] for item in built["problems"]] == ["scale"]
    assert (tmp_path / "gyms" / "kernels-two" / "solutions" / "scale").is_dir()  # starters copied there, not to gyms/gpu
    assert paths.PROBLEMS.parent.name != "kernels-two"


def test_bench_times_the_baseline_when_a_problem_has_one(monkeypatch):
    torch = pytest.importorskip("torch")
    from gpu_gym import runner
    from gpu_gym.spec import Param, Problem

    calls = []
    problem = Problem(
        slug="x", title="X", difficulty="easy", summary="", atol=0, rtol=0,
        params=[Param("Y", "tensor", output=True)],
        reference=lambda Y: calls.append("reference"),
        functional_cases=list, performance_case=lambda seed: {},
        baseline=lambda Y: calls.append("baseline"), baseline_name="torch.compile",
    )
    monkeypatch.setattr(torch.cuda, "synchronize", lambda: None)
    runner._reference_solver(problem)({"Y": None})
    assert calls == ["baseline"]


def test_a_starter_needs_no_marker_line(tmp_path):
    """A file that matches its starter is "not started" without a GPU_GYM_STARTER line; files saved from older
    starters that still carry the line count as the starter too, and the warm-up never counts as not started."""
    from gpu_gym.catalog import load_problem
    from gpu_gym.runner import is_unsolved

    gym = tmp_path / "gym"
    shutil.copytree(EXAMPLE, gym)
    problem = load_problem(gym / "problems" / "scale")
    starter = (gym / "problems" / "scale" / "starter" / "solution.py").read_text()
    assert "GPU_GYM_STARTER" not in starter
    mine = tmp_path / "solution.py"
    mine.write_text(starter)
    assert is_unsolved(problem, "pytorch", mine)
    mine.write_text("# GPU_GYM_STARTER\n" + starter)  # saved before the marker was dropped
    assert is_unsolved(problem, "pytorch", mine)
    mine.write_text(starter + "\n# my change\nx = 1\n")
    assert not is_unsolved(problem, "pytorch", mine)
    mine.write_text(starter)
    problem.slug = "playground"  # an already solved warm-up runs as it is
    assert not is_unsolved(problem, "pytorch", mine)


def test_validation_grades_a_starter(tmp_path, monkeypatch):
    """Package validation sets GPU_GYM_GRADE_STARTER so the starter is graded rather than skipped."""
    from gpu_gym.catalog import load_problem
    from gpu_gym.runner import is_unsolved

    gym = tmp_path / "gym"
    shutil.copytree(EXAMPLE, gym)
    problem = load_problem(gym / "problems" / "scale")
    mine = tmp_path / "solution.py"
    mine.write_text((gym / "problems" / "scale" / "starter" / "solution.py").read_text())
    assert is_unsolved(problem, "pytorch", mine)
    monkeypatch.setenv("GPU_GYM_GRADE_STARTER", "1")
    assert not is_unsolved(problem, "pytorch", mine)


def _gated_scale(tmp_path, monkeypatch, gate, mine_ms, base_ms):
    """The example's scale problem with a speed gate, graded on the CPU with timing stubbed out."""
    torch = pytest.importorskip("torch")
    from gpu_gym import inputs, progress, runner
    from gpu_gym.catalog import load_problem

    monkeypatch.setattr(inputs, "DEVICE", "cpu")
    monkeypatch.setattr(runner, "require_cuda", lambda: None)
    monkeypatch.setattr(runner, "_check_case", lambda problem, case: None)
    monkeypatch.setattr(torch.cuda, "synchronize", lambda: None)
    monkeypatch.setenv("GPU_GYM_PROGRESS_FILE", str(tmp_path / "progress.json"))
    recorded = []
    monkeypatch.setattr(progress, "record_test", lambda slug, lang, passed: recorded.append(passed))
    timings = {"mine": mine_ms, "base": base_ms}

    def fake_check(problem, solve):
        return timings["mine"] <= problem.speed_gate * timings["base"], timings["mine"], timings["base"]

    monkeypatch.setattr(runner, "speed_check", fake_check)
    gym = tmp_path / "gym"
    shutil.copytree(EXAMPLE, gym)
    problem = load_problem(gym / "problems" / "scale")
    problem.speed_gate = gate
    return runner, problem, gym / "problems" / "scale", recorded


def test_a_speed_gate_fails_a_correct_but_slow_solution(tmp_path, monkeypatch, capsys):
    runner, problem, folder, recorded = _gated_scale(tmp_path, monkeypatch, gate=2.0, mine_ms=9.0, base_ms=1.0)
    assert not runner.run_functional(problem, "pytorch", path=folder / "solution" / "solution.py")
    out = capsys.readouterr().out
    assert "too slow" in out and "9.00x" in out and "2x or less" in out
    assert recorded == [False]


def test_a_speed_gate_passes_a_fast_enough_solution(tmp_path, monkeypatch, capsys):
    runner, problem, folder, recorded = _gated_scale(tmp_path, monkeypatch, gate=2.0, mine_ms=1.5, base_ms=1.0)
    assert runner.run_functional(problem, "pytorch", path=folder / "solution" / "solution.py")
    assert "target met" in capsys.readouterr().out
    assert recorded == [True]


def test_a_gated_starter_runs_as_it_is(tmp_path, monkeypatch):
    """The starter of a speed-gated problem is a working kernel: never "not started", so it can be benched and profiled."""
    runner, problem, folder, _ = _gated_scale(tmp_path, monkeypatch, gate=2.0, mine_ms=1.0, base_ms=1.0)
    mine = tmp_path / "solution.py"
    mine.write_text((folder / "starter" / "solution.py").read_text())
    assert not runner.is_unsolved(problem, "pytorch", mine)
    problem.speed_gate = None
    assert runner.is_unsolved(problem, "pytorch", mine)


def test_a_speed_gate_must_be_positive():
    pytest.importorskip("torch")
    from gpu_gym.spec import Param, Problem

    with pytest.raises(ValueError, match="speed_gate"):
        Problem(slug="x", title="X", difficulty="easy", summary="", atol=0, rtol=0,
                params=[Param("Y", "tensor", output=True)], reference=print,
                functional_cases=list, performance_case=lambda seed: {}, speed_gate=0)


def test_a_gpu_gym_catalog_lists_lessons(tmp_path):
    """A lesson (kind "lesson", no problem.py) in a gpu_gym package is listed, not looked up as an exercise
    (the Triton gym's track lessons once stopped its catalog at the first one)."""
    from gymhub.runner import catalog as runner_catalog

    gym = tmp_path / "gym"
    shutil.copytree(EXAMPLE, gym)
    lesson = gym / "problems" / "intro_lesson"
    lesson.mkdir()
    (lesson / "problem.json").write_text(json.dumps({"title": "Lesson: intro", "difficulty": "easy", "summary": "A lesson.", "kind": "lesson"}))
    (lesson / "PROBLEM.md").write_text("# Lesson: intro\n\nRead me.\n")
    manifest = json.loads((gym / "gym.json").read_text())
    manifest["tracks"][0]["exercises"].insert(0, "intro_lesson")
    (gym / "gym.json").write_text(json.dumps(manifest))
    problems = runner_catalog.build(gym)["problems"]
    assert [item["slug"] for item in problems] == ["intro_lesson", "scale"]
    assert "benchable" not in problems[0] and problems[1]["benchable"]


def _break_it(tmp_path, monkeypatch, case_source):
    """The example's scale problem as a "break it" exercise: a buggy kernel that is wrong only for N > 100."""
    torch = pytest.importorskip("torch")
    from gpu_gym import inputs, progress, runner
    from gpu_gym.catalog import load_problem

    monkeypatch.setattr(inputs, "DEVICE", "cpu")
    monkeypatch.setattr(runner, "require_cuda", lambda: None)
    monkeypatch.setattr(runner, "_check_case", lambda problem, case: None)
    monkeypatch.setattr(runner, "_coerce_case", lambda problem, case: case)
    monkeypatch.setattr(torch.cuda, "synchronize", lambda: None)
    recorded = []
    monkeypatch.setattr(progress, "record_test", lambda slug, lang, passed: recorded.append(passed))
    monkeypatch.setattr(progress, "is_solved", lambda data, slug, lang=None: False)
    monkeypatch.setattr(progress, "load", lambda: {"exercises": {}})
    gym = tmp_path / "gym"
    shutil.copytree(EXAMPLE, gym)
    problem = load_problem(gym / "problems" / "scale")

    def buggy(X, Y, N):
        Y.copy_(X * (2 if N <= 100 else 3))

    problem.buggy, problem.performance_case = buggy, None
    mine = tmp_path / "solution.py"
    mine.write_text("import torch\n\n\ndef make_case():\n" + case_source)
    return runner, problem, mine, recorded


def test_break_it_passes_when_the_buggy_kernel_is_wrong(tmp_path, monkeypatch, capsys):
    runner, problem, mine, recorded = _break_it(
        tmp_path, monkeypatch, "    return {'X': torch.ones(200), 'Y': torch.empty(200), 'N': 200}\n")
    assert runner.run_functional(problem, "pytorch", path=mine)
    assert "broken" in capsys.readouterr().out and recorded == [True]


def test_break_it_fails_when_the_buggy_kernel_is_right(tmp_path, monkeypatch, capsys):
    runner, problem, mine, recorded = _break_it(
        tmp_path, monkeypatch, "    return {'X': torch.ones(50), 'Y': torch.empty(50), 'N': 50}\n")
    assert not runner.run_functional(problem, "pytorch", path=mine)
    assert "got this case right" in capsys.readouterr().out and recorded == [False]


def test_break_it_rejects_bad_cases(tmp_path, monkeypatch, capsys):
    runner, problem, mine, recorded = _break_it(tmp_path, monkeypatch, "    return [1, 2]\n")
    assert not runner.run_functional(problem, "pytorch", path=mine)
    assert "must return a dict" in capsys.readouterr().out
    problem.max_case_elements = 10
    mine.write_text("import torch\n\n\ndef make_case():\n    return {'X': torch.ones(200), 'Y': torch.empty(200), 'N': 200}\n")
    assert not runner.run_functional(problem, "pytorch", path=mine)
    assert "too large" in capsys.readouterr().out
    assert recorded == [False, False]
