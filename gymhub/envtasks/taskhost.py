"""A worker in task-host mode: verifies environment-task snapshots (ADR D1, approved 2026-12-06).

Opt-in on the worker: GYMHUB_TASK_HOST=1 and the host's Docker engine reachable from the worker
container (the board's "Add a worker" command adds `-v /var/run/docker.sock:/var/run/docker.sock`
only for a task host). The worker container runs no participant code itself: every snapshot runs in
a sibling container made by gymhub/envtasks/docker.py, which never gets the socket.

    GYMHUB_TASK_HOST=1      say `task_host` in the heartbeat and take verify_env jobs
    GYMHUB_TASK_HOST=modal  verify in Modal sandboxes instead of local Docker (gymhub/envtasks/modalhost.py)
    GYMHUB_ENV_BUILD=1      development only: build a task's image from task/environment when its
                            problem.json has no pinned image (hosted task hosts pull by digest)
    GYMHUB_ENV_RUNTIME      e.g. runsc (gVisor) for every task container (docker.py)
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

_available: dict[str, tuple[float, bool]] = {}


def host_runtime() -> str:
    """Where this host verifies: "modal" with GYMHUB_TASK_HOST=modal, else "docker"."""
    return "modal" if os.environ.get("GYMHUB_TASK_HOST", "") == "modal" else "docker"


def enabled() -> bool:
    """Task-host mode is on and usable: the flag, Python 3.11+ (task.toml), and Docker (or Modal)."""
    flag = os.environ.get("GYMHUB_TASK_HOST", "")
    if flag not in ("1", "modal") or sys.version_info < (3, 11):
        return False
    if flag == "modal":
        from gymhub.envtasks import modalhost

        return modalhost.available()
    cached = _available.get("docker")
    if cached and time.time() - cached[0] < 300:
        return cached[1]
    from gymhub.envtasks import docker

    try:
        ok = docker.available()
    except Exception:
        ok = False
    _available["docker"] = (time.time(), ok)
    return ok


def _error(message: str) -> dict:
    """The machine could not verify: an infrastructure error, never the participant's score."""
    return {"status": "error", "ok": False, "output": message + "\n"}


def image_for(problem_dir: Path, meta: dict, where: str = "docker") -> str:
    from gymhub.envtasks import docker

    image = ((meta.get("env") or {}).get("image") or "").strip()
    if image:
        if "@sha256:" not in image:
            raise ValueError(f"image {image!r} is not pinned by digest")
        if where == "docker":
            docker.docker("pull", "-q", image, timeout=1800)
        return image
    if where == "modal":
        raise ValueError("this task has no pinned image yet: Modal runs only images CI built and pinned")
    if os.environ.get("GYMHUB_ENV_BUILD") == "1":
        return docker.build(problem_dir / "task" / "environment", f"gymhub-envtask/{problem_dir.name}:dev")
    raise ValueError("this task has no pinned image yet (set GYMHUB_ENV_BUILD=1 to build it, in development)")


def verify_job(job: dict, fetch_snapshot, gyms_dir: Path, runtime: str | None = None) -> dict:
    """A verify_env job -> the `final` the runner completes it with (`result` holds the verdict).
    `runtime`: "docker" (sibling containers) or "modal" (sandboxes); default from GYMHUB_TASK_HOST."""
    from gymhub.envtasks import docker, harbor, snapshot

    where = runtime or host_runtime()
    gym, slug = str(job.get("gym", "")), str(job.get("slug", ""))
    if "/" in gym or "/" in slug or gym.startswith(".") or slug.startswith(".") or not gym or not slug:
        return _error(f"bad task name {gym!r}/{slug!r}")
    problem = Path(gyms_dir) / gym / "problems" / slug
    if not (problem / "task" / "task.toml").is_file():
        return _error(f"this task host has no task {gym}/{slug}")
    try:
        meta = json.loads((problem / "problem.json").read_text())
        config = harbor.load(problem / "task")
        image = image_for(problem, meta, where)
        snap = fetch_snapshot(job)
    except Exception as exc:
        return _error(f"could not prepare the verification: {type(exc).__name__}: {exc}")
    if job.get("task_digest"):
        from gymhub.envtasks import catalog

        if catalog.task_digest(problem) != job["task_digest"]:
            return _error("this task host has a different version of the task (update its worker image)")
    if snapshot.digest(snap) != job.get("snapshot"):
        return _error("the stored snapshot does not match the submission's hash")
    try:
        if where == "modal":
            from gymhub.envtasks import modalhost

            try:
                outcome = modalhost.verify(image, problem / "task" / "tests", snap, config, bounds=job.get("modal_bounds"))
            except modalhost.ModalError as exc:
                return _error(f"Modal failed: {exc}")
        else:
            outcome = docker.verify(image, problem / "task" / "tests", snap, config)
    except snapshot.BadSnapshot as exc:
        outcome = {"status": "failed", "reward": 0.0, "components": {}, "verify_ms": 0, "log": "",
                   "error": f"unsafe snapshot: {exc}"}
    except docker.DockerError as exc:
        return _error(f"Docker failed: {exc}")
    result = {key: outcome.get(key) for key in ("status", "reward", "components", "verify_ms", "error")}
    result["image"] = image
    usage = outcome.get("usage")  # Modal only: the board's daily estimate (envtasks/spend.py)
    summary = f"{outcome['status']}: reward {outcome['reward']}" if outcome.get("reward") is not None else outcome["status"]
    # The verifier's own output can name hidden cases: the participant sees it only when the task says so
    # ([metadata] show_verifier_log = true in task.toml), as practice tasks may.
    log = (outcome.get("log") or "") if (config.get("metadata") or {}).get("show_verifier_log") is True else ""
    return {"status": "done", "ok": outcome["status"] == "passed", "exit_code": 0 if outcome["status"] == "passed" else 1,
            "output": log + f"\n{summary}\n" + (f"{outcome['error']}\n" if outcome.get("error") else ""),
            "result": result, **({"usage": usage} if usage else {})}
