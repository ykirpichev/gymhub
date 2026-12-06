"""The worker's GPU check (gymhub/runner/capabilities.py gpu_problem): a GPU the image cannot grade on
is reported with the fix and left out of `gpus`, so the board routes no GPU job to it."""

from gymhub.runner import capabilities
from gymhub.runner.capabilities import gpu_problem


def gpu(name, capability):
    return [{"name": name, "compute_capability": capability, "memory_gb": 24}]


def test_supported_cards_pass():
    assert gpu_problem(gpu("NVIDIA GeForce RTX 4090", "8.9"), "580.95", "13.0", "13.2", "cuda") is None
    assert gpu_problem(gpu("NVIDIA GeForce RTX 5090", "12.0"), "581.57", "13.0", "13.2", "cuda") is None
    assert gpu_problem(gpu("NVIDIA GB10", "12.1"), "580.178.04", "13.0", "13.2", "cuda") is None
    # CUDA 12.6 on a 12.2 driver: same major, minor version compatibility.
    assert gpu_problem(gpu("NVIDIA GeForce GTX 1080", "6.1"), "535.183", "12.2", "12.6", "cuda12") is None
    assert gpu_problem(gpu("Orin", "8.7"), None, None, "12.6", "l4t-r36") is None


def test_old_driver_for_cuda13_names_the_fix():
    problem = gpu_problem(gpu("NVIDIA GeForce RTX 3080", "8.6"), "550.120", "12.4", "13.2", "cuda")
    assert "550.120" in problem and "12.4" in problem and "580" in problem and "worker:cuda12" in problem


def test_old_driver_for_cuda12():
    problem = gpu_problem(gpu("Tesla P100", "6.0"), "470.256", "11.4", "12.6", "cuda12")
    assert "update the NVIDIA driver" in problem and "cuda12 image" not in problem


def test_pascal_on_cuda13_points_to_cuda12():
    problem = gpu_problem(gpu("NVIDIA GeForce GTX 1080 Ti", "6.1"), "580.95", "13.0", "13.2", "cuda")
    assert "sm 6.1" in problem and "worker:cuda12" in problem


def test_blackwell_on_cuda12_points_to_cuda():
    problem = gpu_problem(gpu("NVIDIA GeForce RTX 5080", "12.0"), "580.95", "13.0", "12.6", "cuda12")
    assert "12.8" in problem and "worker:cuda image" in problem


def test_no_gpu_in_a_gpu_image_says_gpus_all():
    assert "--gpus all" in gpu_problem([], None, None, "13.2", "cuda")
    assert "--gpus all" in gpu_problem([], None, None, "12.6", "cuda12")
    assert gpu_problem([], None, None, None, "cpu") is None
    assert gpu_problem([], None, None, None, None) is None


def test_probe_leaves_an_unusable_gpu_out(monkeypatch):
    monkeypatch.setattr(capabilities, "_gpus", lambda: (gpu("NVIDIA GeForce RTX 3080", "8.6"), "550.120"))
    monkeypatch.setattr(capabilities, "_nvcc", lambda: "13.2")
    monkeypatch.setattr(capabilities, "_driver_cuda", lambda: "12.4")
    monkeypatch.setenv("GYMHUB_WORKER_IMAGE", "worker:cuda")
    capabilities.probe.cache_clear()
    try:
        found = capabilities.probe()
    finally:
        capabilities.probe.cache_clear()
    assert found["gpus"] == [] and "580" in found["gpu_problem"]
