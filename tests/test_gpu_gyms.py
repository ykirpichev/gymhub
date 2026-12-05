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
