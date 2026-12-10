"""Grade a GPU run in a fresh Modal GPU sandbox: the cloud GPU fallback's host side (gymhub/gpufallback.py,
docs/design/gpu-fallback.md). The Modal task host (deploy/modal/taskhost.py) leases these jobs only when the
board wakes it, and only those the board's lease rules give it (a member with no worker of their own online).

One job, one sandbox, nothing kept:
  - the grader image (GYMHUB_GPU_FALLBACK_IMAGE, pinned by digest at deploy: deploy/modal/taskhost.py),
    with the graders in it; the job's /work is the same answer-free folder a pool job gets
    (gymhub/runner/pooled.py `stage`): the gym slice without reference solutions, the code, the progress
  - no network (`block_network`), no secrets, no volumes; 1 CPU core, 4 GiB, one GPU (default T4)
  - a hard sandbox timeout of the action's limit + 60 s; terminated in `finally`, so a compile error costs
    a few seconds, not minutes
  - the output streams to the board about once a second; Stop on the board terminates the sandbox

The result says where it ran ("Tesla T4 (Modal)": best times are kept per GPU) and what the sandbox used
({"kind": "gpu", "gpu", "seconds", "cpu", "memory_mb"}), which the board prices and charges to the
submitter's day (gymhub/gpufallback.py).

    GYMHUB_GPU_FALLBACK_IMAGE   the grader image; unset: this host does not grade GPU runs
    GYMHUB_GPU_FALLBACK_GPU     Modal's GPU name (default T4)
"""

from __future__ import annotations

import io
import json
import os
import tarfile
import tempfile
import time
from pathlib import Path

from . import staging_limits

CPU, MEMORY_MB = 1.0, 4096
TIMEOUTS = {"run": 300, "test": 300, "bench": 600}
GRACE_S = 60
MAX_OUTPUT = 150_000
UPDATE_EVERY_S = 1.0
GPU_NAMES = {"T4": "Tesla T4", "L4": "NVIDIA L4", "A10": "NVIDIA A10"}
MAIN = ("sh", "-c", "trap 'exit 0' TERM; while :; do sleep 1; done")  # PID 1 that exits on SIGTERM


def image() -> str:
    return os.environ.get("GYMHUB_GPU_FALLBACK_IMAGE", "").strip()


def gpu() -> str:
    name = os.environ.get("GYMHUB_GPU_FALLBACK_GPU", "").strip() or "T4"
    return name if name in GPU_NAMES else "T4"


def enabled() -> bool:
    return staging_limits.context() is None and bool(image())


def hardware() -> str:
    return f"{GPU_NAMES[gpu()]} (Modal)"


def capabilities() -> dict:
    """What the host adds to its heartbeat when it grades GPU runs (the board routes by these)."""
    return {"gpus": [{"name": hardware(), "compute_capability": None, "memory_gb": None}], "tools": ["nvcc"],
            "bundles": True, "gpu_fallback": gpu()}


def _tar(folder: Path) -> bytes:
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w") as tar:
        tar.add(folder, arcname=".")
    return out.getvalue()


def _error(text: str) -> dict:
    return {"status": "error", "ok": False, "exit_code": None, "output": text}


def grade(job: dict, backend, log=print) -> dict:
    """Grade one leased run/test/bench; returns the job's final (with `user_progress` for the board)."""
    if staging_limits.context() is not None:
        return _error("GPU fallback is unavailable in isolated staging.\n")

    import importlib

    from gymhub import gymversions
    from gymhub.envtasks.modalhost import app_name

    # The runner's staging code runs only here, on the host: imported by name so the board's image (which
    # imports this module through modalhost, never calling it) needs no runner files (tests/test_board_image.py).
    bundles = importlib.import_module("gymhub.runner.bundles")
    pooled = importlib.import_module("gymhub.runner.pooled")
    bundle_adapter = importlib.import_module("gymhub.runner.adapters").bundle_adapter

    action, slug, lang = job.get("action", ""), job.get("slug", ""), job.get("lang", "")
    if action not in TIMEOUTS:
        return _error(f"The cloud GPU grades runs, tests and benches, not {action!r}.\n")
    if job.get("code") is None:
        return _error("No code was sent with this job.\n")
    bundle = gymversions.bundle_for_job(job)
    if bundle is None:
        return _error("The cloud GPU grades only the board's published gyms.\n")
    try:
        adapter = bundle_adapter(bundles.ensure(backend, job, bundle))
    except Exception as exc:  # noqa: BLE001
        return _error(f"Could not get this gym's files: {exc}\n")
    timeout = TIMEOUTS[action]
    options = {**(job.get("options") or {}), "action": action}
    header = f"[graded on a cloud {GPU_NAMES[gpu()]} GPU: none of your workers is online]\n"
    with tempfile.TemporaryDirectory(prefix="gymhub-gpu-") as tmp:
        folder = Path(tmp) / "work"
        folder.mkdir()
        command = pooled.stage(adapter, slug, lang, job["code"], options,
                               job.get("user_progress") if action != "run" else None, folder, graders=False)
        work = _tar(folder)
    env = {"POOL_WORK": "/work", "POOL_OUTPUTS": "/outputs", "PYTHONDONTWRITEBYTECODE": "1", "GYM_SANDBOX": "1",
           "NO_COLOR": "1", "TERM": "dumb", "GPU_GYM_CACHE": "/tmp/cache/gpu", "TRITON_CACHE_DIR": "/tmp/cache/triton",
           "TORCH_EXTENSIONS_DIR": "/tmp/cache/torch_extensions", "HOME": "/tmp"}
    started = time.monotonic()
    try:
        import modal

        app = modal.App.lookup(app_name(), create_if_missing=True)
        sandbox = modal.Sandbox.create(
            *MAIN, app=app, image=modal.Image.from_registry(image()), gpu=gpu(), cpu=CPU, memory=MEMORY_MB,
            block_network=True, timeout=timeout + GRACE_S, tags={"gymhub": "gpu", "job": str(job.get("id", ""))[:60]})
    except Exception as exc:  # noqa: BLE001 - ours, not the submission's
        log(f"job {job.get('id')}: no GPU sandbox: {exc}")
        return _error(f"{header}The cloud GPU could not start ({type(exc).__name__}). Nothing was graded; try again.\n")
    text, stopped, exit_code, progress = "", False, None, None
    try:
        sandbox.exec("mkdir", "-p", "/in", "/work", "/outputs").wait()
        sandbox.filesystem.write_bytes(work, "/in/work.tar")
        sandbox.exec("tar", "-xf", "/in/work.tar", "-C", "/work").wait()
        process = sandbox.exec("sh", "-c", command[2] + " 2>&1", env=env, workdir="/work", timeout=timeout)
        sent = 0.0
        for chunk in process.stdout:
            text = (text + chunk)[-MAX_OUTPUT:]
            if time.monotonic() - sent >= UPDATE_EVERY_S:
                sent = time.monotonic()
                try:
                    if backend.update(job["id"], header + text):
                        stopped = True
                        break
                except Exception as exc:  # noqa: BLE001 - keep grading; the result still goes out
                    log(f"job {job.get('id')}: could not report progress: {exc}")
        if not stopped:
            exit_code = process.wait()
            if action != "run":
                try:
                    progress = json.loads(sandbox.filesystem.read_bytes("/outputs/progress.json"))
                except Exception:  # noqa: BLE001 - a crash before the grader wrote it
                    progress = None
    except Exception as exc:  # noqa: BLE001
        log(f"job {job.get('id')}: sandbox failed: {exc}")
        return {**_error(f"{header}{text}\nThe cloud GPU failed while grading ({type(exc).__name__}). Try again.\n"),
                "usage": _usage(started)}
    finally:
        try:
            sandbox.terminate()
        except Exception:  # noqa: BLE001 - its hard timeout ends it anyway
            pass
    seconds = time.monotonic() - started
    footer = "\nStopped from the board.\n" if stopped else f"\n[{hardware()}, {seconds:.0f} s]\n"
    final = {"status": "done", "ok": not stopped and exit_code == 0, "exit_code": exit_code,
             "output": header + text + footer, "hardware": hardware(), "usage": _usage(started)}
    if progress is not None and isinstance(progress, dict):
        final["user_progress"] = progress
    return final


def _usage(started: float) -> dict:
    return {"kind": "gpu", "gpu": gpu(), "seconds": round(time.monotonic() - started, 3), "cpu": CPU, "memory_mb": MEMORY_MB}
