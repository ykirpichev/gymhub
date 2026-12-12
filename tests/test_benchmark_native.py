"""Arena B3 first slice (gymhub/envtasks/benchmarks/native.py): native exercises as benchmark_task
manifests, the hardware record and the trusted-rerun rule. Contracts only; nothing is executed."""

import json
import shutil
from pathlib import Path

import pytest

from gymhub import gymsfetch, packages
from gymhub.envtasks.benchmarks import contracts as c, native as n

ROOT = Path(__file__).parents[1]
GYMS = ROOT / "gyms"
FIXTURE = json.loads((Path(__file__).parent / "fixtures/benchmarks/native-exemplars.json").read_text())
CURRENT = json.loads((Path(__file__).parent / "fixtures/benchmarks/native-current.json").read_text())
REV, HARNESS = "a" * 40, "b" * 40
IMAGE = "ghcr.io/ykirpichev/gymhub/worker@sha256:" + "c" * 64

needs_gyms = pytest.mark.skipif(not (GYMS / "algo" / "gym.json").is_file() or not (GYMS / "triton" / "gym.json").is_file(),
                                reason="gyms/ not fetched (python -m gymhub.gymsfetch)")


def build(gym_dir, slug="bellman_ford", lang="python", **kw):
    args = {"gyms_revision": REV, "harness_revision": HARNESS, "image": IMAGE, "architecture": "amd64", **kw}
    return n.manifest(packages.load(gym_dir), slug, lang, **args)


def test_the_exemplars_are_valid_benchmark_tasks():
    assert [e["manifest"]["benchmark"]["instance_id"] for e in FIXTURE] == ["algo/bellman_ford/python",
                                                                               "triton/add_rms_norm/triton"]
    for exemplar in FIXTURE:
        value = exemplar["manifest"]
        assert c.task_manifest(value) == value and c.task_id(value) == exemplar["task_id"]
        assert value["artifact"]["kind"] == "native_solution" and value["verifier"]["capability"] == "benchmark/native_solution@1"
        assert value["environment"]["network"] == "none"
    cpu, gpu = (e["manifest"] for e in FIXTURE)
    assert cpu["environment"]["resources"]["gpus"] == 0 and cpu["artifact"]["paths"] == ["solution.py"]
    assert gpu["environment"]["resources"]["gpus"] == 1 and gpu["artifact"]["paths"] == ["triton_solution.py"]


@needs_gyms
@pytest.mark.parametrize("exemplar", FIXTURE, ids=lambda e: e["manifest"]["benchmark"]["instance_id"])
def test_the_exemplars_regenerate_from_the_pinned_gyms(exemplar):
    lock = gymsfetch.pinned()["ref"]
    assert CURRENT["gyms_revision"] == lock, "regenerate native-current.json for the new gyms.lock"
    if gymsfetch.state(GYMS) != lock:
        pytest.skip("local gyms are not the fetched pin")
    historical = exemplar["manifest"]
    benchmark = historical["benchmark"]
    instance = benchmark["instance_id"]
    gym, slug, lang = instance.split("/")
    current = n.manifest(packages.load(GYMS / gym), slug, lang, gyms_revision=lock,
                         harness_revision=historical["verifier"]["revision"], image=historical["environment"]["image"],
                         architecture=historical["environment"]["architecture"])
    # Both graders are unchanged at this pin. Source provenance remains part of task identity.
    expected_url = benchmark["source_url"].replace(benchmark["source_revision"], lock)
    assert current == {**historical, "benchmark": {**benchmark, "source_revision": lock, "source_url": expected_url}}
    assert c.task_id(current) == CURRENT["task_ids"][instance] != exemplar["task_id"]


@pytest.fixture
def algo(tmp_path):
    if not (GYMS / "algo" / "gym.json").is_file():
        pytest.skip("gyms/ not fetched")
    target = tmp_path / "algo"
    (target / "problems").mkdir(parents=True)
    shutil.copy(GYMS / "algo" / "gym.json", target / "gym.json")
    shutil.copytree(GYMS / "algo" / "problems" / "bellman_ford", target / "problems" / "bellman_ford",
                    ignore=shutil.ignore_patterns("__pycache__"))
    return target


def test_only_grader_files_change_the_task(algo):
    problem = algo / "problems" / "bellman_ford"
    first = build(algo)
    for name in ("PROBLEM.md", "HINTS.md", "EDITORIAL.md"):
        (problem / name).write_text((problem / name).read_text() + "\nreworded\n")
    for starter in (problem / "starter").iterdir():
        starter.write_text(starter.read_text() + "\n# a different starter\n")
    (problem / "solution").mkdir(exist_ok=True)
    (problem / "solution" / "solution.py").write_text("def solve(): pass\n")  # a new reference
    assert build(algo) == first
    (problem / "problem.py").write_text((problem / "problem.py").read_text() + "\n# one more case\n")
    changed = build(algo)
    assert changed["task_digest"] != first["task_digest"] and c.task_id(changed) != c.task_id(first)


def test_identity_covers_language_image_architecture_and_revisions(algo):
    first = c.task_id(build(algo))
    assert len({first, c.task_id(build(algo, lang="cpp")), c.task_id(build(algo, image=IMAGE[:-1] + "d")),
                c.task_id(build(algo, architecture="arm64")), c.task_id(build(algo, gyms_revision="d" * 40)),
                c.task_id(build(algo, harness_revision="e" * 40))}) == 6
    assert build(algo, lang="cpp")["artifact"]["paths"] == ["solution.cpp"]


@pytest.mark.parametrize("change, error", [
    ({"lang": "cobol"}, "no language"),
    ({"slug": "nope"}, "no exercise"),
    ({"gyms_revision": "main"}, "invalid identity"),
    ({"harness_revision": "abc"}, "invalid identity"),
    ({"image": "ghcr.io/ykirpichev/gymhub/worker:cpu"}, "pinned"),
    ({"architecture": "riscv64"}, "amd64/arm64"),
    ({"wall_sec": 0}, "limits"),
])
def test_bad_inputs_are_refused(algo, change, error):
    with pytest.raises(c.ContractError, match=error):
        build(algo, **change)


@needs_gyms
def test_lessons_and_environment_gyms_are_not_native_tasks():
    with pytest.raises(c.ContractError, match="not code"):
        build(GYMS / "algo", slug="adv_strings_lesson")
    if (GYMS / "terminal" / "gym.json").is_file():
        with pytest.raises(c.ContractError, match="not a native runtime"):
            build(GYMS / "terminal", slug="log_report", lang="bash")


def test_hardware_record_is_allowlisted_and_bounded():
    caps = {"arch": "x86_64", "cpus": 32, "secret": "x", "wake_url": "https://x",
            "gpus": [{"name": "NVIDIA L4", "compute_capability": "8.9", "memory_gb": 22.5, "uuid": "GPU-123"},
                     {"name": ""}, "junk", {"name": "NVIDIA L4", "memory_gb": float("nan")}] + [{"name": "G"}] * 20}
    record = n.hardware(caps)
    assert record["class"] == "NVIDIA L4" and record["arch"] == "amd64"
    assert record["gpus"][0] == {"name": "NVIDIA L4", "compute_capability": "8.9", "memory_gb": 22.5}
    assert record["gpus"][1] == {"name": "NVIDIA L4", "compute_capability": None, "memory_gb": None}
    assert len(record["gpus"]) <= n.MAX_GPUS_RECORDED and "uuid" not in json.dumps(record)
    assert n.hardware({"arch": "aarch64", "gpus": []}) == {"class": "CPU arm64", "arch": "arm64", "gpus": []}
    assert n.hardware(None) == {"class": "unknown", "arch": None, "gpus": []}
    assert n.hardware({"arch": 5, "gpus": "x"})["class"] == "unknown"


L4 = {"class": "NVIDIA L4", "arch": "amd64", "gpus": []}
GB10 = {"class": "NVIDIA GB10", "arch": "arm64", "gpus": []}


@pytest.mark.parametrize("first, rerun, ok, reason", [
    ({"status": "passed", "time_ms": 100, "hardware": L4}, {"status": "passed", "time_ms": 108, "hardware": L4}, True, "within"),
    ({"status": "passed", "time_ms": 100, "hardware": L4}, {"status": "passed", "time_ms": 120, "hardware": L4}, False, "tolerance"),
    ({"status": "passed", "time_ms": 100, "hardware": L4}, {"status": "failed", "time_ms": 100, "hardware": L4}, False, "verdicts"),
    ({"status": "passed", "time_ms": 100, "hardware": L4}, {"status": "passed", "time_ms": 100, "hardware": GB10}, False, "hardware"),
    ({"status": "passed", "time_ms": 100, "hardware": {"class": "unknown"}}, {"status": "passed", "time_ms": 100, "hardware": {"class": "unknown"}}, False, "hardware"),
    *[({"status": "passed", "time_ms": 100, "hardware": {"class": bad}}, {"status": "passed", "time_ms": 100, "hardware": {"class": bad}}, False, "hardware")
      for bad in ("", " ", " NVIDIA L4", "NVIDIA L4 ", [], ["NVIDIA L4"], {}, None, 5, True, "x" * 129, "NVIDIA\nL4")],
    ({"status": "passed", "time_ms": 100, "hardware": None}, {"status": "passed", "time_ms": 100, "hardware": None}, False, "hardware"),
    ({"status": "passed", "time_ms": None}, {"status": "passed", "time_ms": None}, True, "same verdict"),
    ({"status": "passed", "time_ms": 100, "hardware": L4}, {"status": "passed", "time_ms": None, "hardware": L4}, False, "timed"),
    ({"status": "passed", "time_ms": float("nan"), "hardware": L4}, {"status": "passed", "time_ms": 1, "hardware": L4}, False, "invalid"),
    ({"status": "passed", "time_ms": True, "hardware": L4}, {"status": "passed", "time_ms": 1, "hardware": L4}, False, "invalid"),
    ({"status": "error"}, {"status": "passed"}, False, "first"),
    ({"status": "passed"}, None, False, "rerun"),
])
def test_a_trusted_rerun_must_confirm_the_verdict_and_time(first, rerun, ok, reason):
    agrees, why = n.rerun_agrees(first, rerun)
    assert agrees is ok and reason in why


@pytest.mark.parametrize("tolerance", [float("nan"), float("inf"), -float("inf"), -0.01, 0.51, True, "0.1", None, [0.1]])
def test_an_invalid_tolerance_is_a_configuration_error_even_without_times(tolerance):
    for first, rerun in (({"status": "passed"}, {"status": "passed"}),
                         ({"status": "passed", "time_ms": 1, "hardware": L4}, {"status": "passed", "time_ms": 900, "hardware": L4})):
        with pytest.raises(ValueError, match="tolerance"):
            n.rerun_agrees(first, rerun, tolerance=tolerance)


def test_tolerance_boundaries():
    same = ({"status": "passed", "time_ms": 100, "hardware": L4}, {"status": "passed", "time_ms": 100, "hardware": L4})
    near = ({"status": "passed", "time_ms": 100, "hardware": L4}, {"status": "passed", "time_ms": 101, "hardware": L4})
    assert n.rerun_agrees(*same, tolerance=0)[0] and not n.rerun_agrees(*near, tolerance=0)[0]
    edge = ({"status": "passed", "time_ms": 50, "hardware": L4}, {"status": "passed", "time_ms": 100, "hardware": L4})
    assert n.rerun_agrees(*edge, tolerance=0.5)[0] and not n.rerun_agrees(*edge, tolerance=0.49)[0]
    assert n.rerun_agrees(*near, tolerance=1 / 100)[0]  # ints and floats both accepted
