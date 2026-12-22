"""What this machine can run: reported to the board with every heartbeat, used to route jobs.

    {"os": "Linux", "arch": "aarch64", "cpus": 20, "memory_gb": 121,
     "gpus": [{"name": "NVIDIA GB10", "compute_capability": "12.1", "memory_gb": null}],
     "driver": "580.178.04", "cuda": "13.0", "tools": ["docker", "g++", "nvcc", "nvidia-ctk"]}

Only cheap commands run here (nvidia-smi, nvcc --version); the result is cached for the runner's life.

A GPU this machine has but cannot grade on (the driver is older than the toolkit's CUDA, or the
toolkit cannot compile for the GPU) is left out of `gpus`, so no GPU job is routed here, and
`gpu_problem` says why and what to run instead (shown on the Compute page and in the worker's log).
"""

import importlib.util
import os
import platform
import re
import shutil
import subprocess
from functools import lru_cache

TOOLS = ("nvcc", "g++", "rustc", "docker", "nvidia-ctk")


def _run(*command: str) -> str:
    try:
        return subprocess.run(command, capture_output=True, text=True, timeout=15).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def _memory_gb() -> int | None:
    try:
        with open("/proc/meminfo") as handle:
            for line in handle:
                if line.startswith("MemTotal:"):
                    return round(int(line.split()[1]) / 1024 / 1024)
    except OSError:
        pass
    return None


def _gpus() -> tuple[list[dict], str | None]:
    if not shutil.which("nvidia-smi"):
        return [], None
    out = _run("nvidia-smi", "--query-gpu=name,compute_cap,memory.total,driver_version", "--format=csv,noheader,nounits")
    gpus, driver = [], None
    for line in out.strip().splitlines():
        parts = [part.strip() for part in line.split(",")]
        if len(parts) < 4:
            continue
        name, capability, memory, driver = parts[:4]
        memory_gb = round(int(memory) / 1024) if memory.isdigit() else None  # unified-memory GPUs report N/A
        gpus.append({"name": name, "compute_capability": capability, "memory_gb": memory_gb})
    return gpus, driver


def _driver_cuda() -> str | None:
    """The newest CUDA the driver supports ("CUDA Version: 12.4" in nvidia-smi's header), or None."""
    match = re.search(r"CUDA Version:\s*(\d+\.\d+)", _run("nvidia-smi")) if shutil.which("nvidia-smi") else None
    return match.group(1) if match else None


def _version(text: str | None) -> tuple[int, int] | None:
    match = re.match(r"(\d+)\.(\d+)", text or "")
    return (int(match.group(1)), int(match.group(2))) if match else None


def _flavor() -> str | None:
    """The worker image's flavor (cpu, cuda, cuda12, l4t-r36), from GYMHUB_WORKER_IMAGE=worker:<flavor>."""
    image = os.environ.get("GYMHUB_WORKER_IMAGE") or ""
    return image.rpartition(":")[2] or None


def gpu_problem(gpus: list[dict], driver: str | None, driver_cuda: str | None, cuda: str | None, flavor: str | None) -> str | None:
    """Why this machine's GPU cannot grade, with the fix; None when it can (or there is no GPU to judge).

    CUDA rules (NVIDIA's compatibility notes): a toolkit of major version N runs on a driver that supports
    CUDA N.x (minor version compatibility: nvcc emits SASS for the card, so no PTX JIT is needed).
    CUDA 13 compiles for sm 7.5 (Turing) and newer; CUDA 12 down to sm 5.0. Blackwell (sm 10.0, 12.x)
    needs CUDA 12.8 or newer.
    """
    if not gpus:
        if flavor in ("cuda", "cuda12"):
            return ("No GPU is visible in this container. Start it with --gpus all, and on Linux install the NVIDIA "
                    "Container Toolkit (on Windows: Docker Desktop with the WSL 2 backend and a current NVIDIA driver).")
        return None
    toolkit = _version(cuda)
    if not toolkit:
        return None
    name = gpus[0].get("name") or "this GPU"
    newest = _version(driver_cuda)
    if newest and newest[0] < toolkit[0]:
        fix = ("update the NVIDIA driver to 580 or newer, or use the worker:cuda12 image"
               if toolkit[0] >= 13 else "update the NVIDIA driver")
        return (f"The NVIDIA driver ({driver or '?'}) supports CUDA up to {newest[0]}.{newest[1]}, but this image has "
                f"CUDA {cuda}: {fix}.")
    capability = _version(gpus[0].get("compute_capability"))
    if not capability:
        return None
    if toolkit[0] >= 13 and capability < (7, 5):
        return (f"{name} (sm {capability[0]}.{capability[1]}) is older than CUDA {cuda} supports (sm 7.5, Turing, "
                "and newer): use the worker:cuda12 image.")
    if capability < (5, 0):
        return f"{name} (sm {capability[0]}.{capability[1]}) is too old for CUDA {cuda} (sm 5.0 and newer)."
    if capability >= (10, 0) and toolkit < (12, 8):
        return f"{name} (sm {capability[0]}.{capability[1]}) needs CUDA 12.8 or newer; this image has {cuda}: use the worker:cuda image."
    return None


def _nvcc() -> str | None:
    nvcc = shutil.which("nvcc") or ("/usr/local/cuda/bin/nvcc" if os.path.exists("/usr/local/cuda/bin/nvcc") else None)
    if not nvcc:
        return None
    match = re.search(r"release (\d+\.\d+)", _run(nvcc, "--version"))
    return match.group(1) if match else None


@lru_cache(maxsize=1)
def probe() -> dict:
    from gymhub.runner import modal_rattle
    from gymkit import rattle

    gpus, driver = _gpus()
    cuda = _nvcc()
    problem = gpu_problem(gpus, driver, _driver_cuda(), cuda, _flavor())
    tools = sorted(tool for tool in TOOLS if shutil.which(tool) or (tool == "nvcc" and cuda))
    if rattle.available():
        tools.append("rattle")
    return {
        "os": platform.system(),
        **({"rattle_modal": True, "rattle_lessons": True} if modal_rattle.image_ref() else {}),
        **({"avx2": True} if "rattle" in tools else {}),
        "arch": platform.machine(),
        "cpus": os.cpu_count(),
        "memory_gb": _memory_gb(),
        "gpus": [] if problem and gpus else gpus,
        "gpu_problem": problem,
        "driver": driver,
        "cuda": cuda,
        "tools": tools,
        # False on the Jetson image, which has no Triton build: the board sends Triton jobs elsewhere.
        "triton": importlib.util.find_spec("triton") is not None,
        # The worker image this runner runs in (deploy/worker/Dockerfile), or None: the board marks a
        # worker that runs from a checkout instead as an old install.
        "image": os.environ.get("GYMHUB_WORKER_IMAGE") or None,
    }
