"""Cloud GPUs that only an explicit "Run on" choice may start: Auto never picks them.

FlashAttention's hardware labs require one datacenter card. A few Distributed GPU labs offer an optional
Run on two T4s with NCCL. Their recorded pass stays on the CPU, so Submit never uses the pair."""

from __future__ import annotations

DEVICES = {"H100": "H100!", "B200": "B200"}  # H100 without ! can silently become H200
LABS = {"fp16_tiles": ("H100", "B200"), "hopper": ("H100", "B200"), "blackwell": ("B200",)}
MAX_SECONDS = 36

PAIR = "T4:2"  # also Modal's name for two T4s on one machine
PAIR_LABS = ("dist_ring", "dist_ring_attention", "dist_measure", "dist_transformer_train")
PAIR_RANK_SECONDS = 45  # ends a hung NCCL exchange with the lab's own message, well inside the sandbox limit
ALL = (*DEVICES, PAIR)


def targets(job: dict) -> tuple[str, ...]:
    """The cards a lab requires. Without one of them it does not run at all."""
    if job.get("gym") == "flash-kernels" and job.get("lang") == "triton":
        return LABS.get(job.get("slug"), ())
    return ()


def offered(job: dict) -> tuple[str, ...]:
    """What "Run on" lists in addition to the learner's workers and the default cloud grader."""
    if job.get("gym") == "distributed-gpu" and job.get("lang") == "python" and job.get("slug") in PAIR_LABS:
        return (PAIR,)
    return targets(job)


def selected(job: dict) -> str:
    target = job.get("target")
    if not isinstance(target, dict) or set(target) != {"cloud"} or target["cloud"] not in offered(job):
        return ""
    if target["cloud"] == PAIR and job.get("action") != "run":
        return ""
    return target["cloud"]


def limits(device: str) -> dict:
    """The sandbox for one run. The board reserves the price of all its seconds before the run starts."""
    if device == PAIR:
        return {"seconds": 90, "cpu": 2, "memory_mb": 8192}
    return {"seconds": MAX_SECONDS, "cpu": 1, "memory_mb": 4096}


def name(device: str) -> str:
    return "2 × T4" if device == PAIR else device


def hardware(device: str) -> str:
    return "2 × Tesla T4 (Modal)" if device == PAIR else f"NVIDIA {device} (Modal)"
