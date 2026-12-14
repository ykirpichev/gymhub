"""Explicit Modal targets for FlashAttention. Auto never buys a datacenter GPU."""

from __future__ import annotations

DEVICES = {"H100": "H100!", "B200": "B200"}  # H100 without ! can silently become H200
LABS = {"fp16_tiles": ("H100", "B200"), "hopper": ("H100", "B200"), "blackwell": ("B200",)}
MAX_SECONDS = 36


def targets(job: dict) -> tuple[str, ...]:
    if job.get("gym") == "flash-kernels" and job.get("lang") == "triton":
        return LABS.get(job.get("slug"), ())
    return ()


def selected(job: dict) -> str:
    target = job.get("target")
    if isinstance(target, dict) and set(target) == {"cloud"} and target["cloud"] in targets(job):
        return target["cloud"]
    return ""
