"""Verify environment-task snapshots in Modal Sandboxes (M2 step 1, docs/design/stateful-tasks/m2-modal.md).

A task host that needs no Docker and no machine of ours: `serve` leases verify_env jobs from the board's
worker API like any task host (lease fencing, "first finished result stands" and results all unchanged),
and `verify` runs each one in a fresh Modal sandbox started from the task's pinned image:

  - no network at all (`block_network=True`), no secrets, no volumes, gVisor (Modal's default runtime)
  - the snapshot and the tests are written in only after the sandbox starts; tests as root's files
  - the main process exits on SIGTERM, so `terminate` frees the sandbox in under a second instead of
    after Modal's 30 s grace period (measured 7 Dec 2026)
  - hard sandbox timeout = the task's verifier timeout + 30 s, so nothing outlives a lost host
  - terminated in `finally`, as soon as the check returns: a failing check costs seconds, not minutes

Same contract as docker.verify: {"status": passed|failed|verifier_error, "reward", "components",
"verify_ms", "log", "error"}; ModalError is an infrastructure failure (never scored).

    GYMHUB_TASK_HOST=modal      taskhost.verify_job verifies here instead of in Docker
    MODAL_TOKEN_ID/SECRET       Modal's own credentials (in the Modal function: the workspace's)
    GYMHUB_MODAL_APP            the Modal app sandboxes belong to (default gymhub-taskhost)

    python -m gymhub.envtasks.modalhost --api <worker API> [--idle 50]   lease and verify until idle
"""

from __future__ import annotations

import argparse
import os
import sys
import threading
import time
from pathlib import Path

MAIN = ("sh", "-c", "trap 'exit 0' TERM; while :; do sleep 1; done")  # PID 1 that exits on SIGTERM
GRACE_S = 30
MAX_FILE = 1_000_000
CAPABILITIES = {"gpus": [], "tools": [], "arch": "x86_64", "bundles": False, "sandbox": False, "task_host": True,
                "task_runtime": "modal"}


class ModalError(RuntimeError):
    """Modal could not run the check (start, write, exec): an infrastructure error."""


def app_name() -> str:
    return os.environ.get("GYMHUB_MODAL_APP", "gymhub-taskhost")


def available() -> bool:
    try:
        import modal
    except ImportError:
        return False
    if not getattr(modal, "is_local", lambda: True)():  # inside a Modal function: the workspace's own credentials
        return True
    return bool(os.environ.get("MODAL_TOKEN_ID") or Path.home().joinpath(".modal.toml").is_file())


def verify(image: str, tests_dir: Path, snap: bytes, config: dict) -> dict:
    from gymhub.envtasks import docker, harbor, snapshot

    snapshot.safe_members(snap)
    if "@sha256:" not in image:
        raise ModalError(f"image {image!r} is not pinned by digest")
    env = config.get("environment") or {}
    verifier = config.get("verifier") or {}
    venv = verifier.get("environment") or {}
    workdir = env.get("workdir") or "/app"
    timeout = float(verifier.get("timeout_sec") or 120)
    tests = docker.tar_folder(Path(tests_dir), "tests")
    script = (f"rm -rf {workdir} && mkdir -p {workdir} /logs/verifier && tar -xf /in/snapshot.tar -C {workdir} "
              f"&& tar -xf /in/tests.tar -C / && rm -rf /in && cd {workdir} "
              f"&& bash /tests/test.sh > /logs/verifier/test-stdout.txt 2>&1")
    started = time.monotonic()
    try:
        import modal

        app = modal.App.lookup(app_name(), create_if_missing=True)
        sandbox = modal.Sandbox.create(
            *MAIN, app=app, image=modal.Image.from_registry(image), block_network=True,
            cpu=float(venv.get("cpus") or 1), memory=int(venv.get("memory_mb") or 1024),
            timeout=int(timeout) + GRACE_S, tags={"gymhub": "verify"})
    except Exception as exc:  # noqa: BLE001 - every Modal failure here is ours, not the participant's
        raise ModalError(f"could not start a sandbox: {type(exc).__name__}: {exc}") from exc
    files: dict[str, bytes] = {}
    timed_out = False
    try:
        try:
            sandbox.exec("mkdir", "-p", "/in").wait()
            sandbox.filesystem.write_bytes(snap, "/in/snapshot.tar")
            sandbox.filesystem.write_bytes(tests, "/in/tests.tar")
        except Exception as exc:  # noqa: BLE001
            raise ModalError(f"could not copy the snapshot in: {type(exc).__name__}: {exc}") from exc
        check_started = time.monotonic()
        try:
            process = sandbox.exec("bash", "-c", script, timeout=int(timeout))
            process.wait()
        except Exception as exc:  # noqa: BLE001
            raise ModalError(f"could not run the check: {type(exc).__name__}: {exc}") from exc
        timed_out = time.monotonic() - check_started >= timeout - 0.5
        for name in ("reward.json", "reward.txt", "test-stdout.txt"):
            try:
                data = sandbox.filesystem.read_bytes(f"/logs/verifier/{name}")
            except Exception:  # noqa: BLE001 - absent: the reward parser reports it
                continue
            files[name] = data[-MAX_FILE:] if name == "test-stdout.txt" else data[:MAX_FILE]
    finally:
        try:
            sandbox.terminate()
        except Exception:  # noqa: BLE001 - the hard timeout ends it anyway
            pass
    verify_ms = int((time.monotonic() - started) * 1000)
    log = files.get("test-stdout.txt", b"").decode(errors="replace")[-docker.MAX_LOG:]
    if timed_out and "reward.json" not in files and "reward.txt" not in files:
        return {"status": "verifier_error", "reward": None, "components": {}, "verify_ms": verify_ms,
                "log": log, "error": f"verifier timed out after {timeout:.0f} s"}
    try:
        reward, components = harbor.parse_reward(files.get("reward.json"), files.get("reward.txt"))
    except harbor.VerifierError as exc:
        return {"status": "verifier_error", "reward": None, "components": {}, "verify_ms": verify_ms,
                "log": log, "error": str(exc)}
    return {"status": "passed" if reward >= 1.0 else "failed", "reward": reward, "components": components,
            "verify_ms": verify_ms, "log": log}


def serve(backend, gyms_dir: Path, name: str = "modal-taskhost", idle_s: float = 50, log=print) -> int:
    """Lease verify_env jobs and verify them until none has come for `idle_s`. Returns how many ran."""
    from gymhub.envtasks import taskhost

    backend.heartbeat({"name": name, "host": name, "gpu": "none", "platform": "Modal", "gyms": [], "busy": None,
                       "repo": str(gyms_dir), "capabilities": dict(CAPABILITIES)})
    done_count, idle_since = 0, time.monotonic()
    while time.monotonic() - idle_since < idle_s:
        job = backend.lease([])
        if not job:
            time.sleep(3)
            continue
        if job.get("action") != "verify_env":  # never ours: give it back as an error, not a verdict
            backend.complete(job["id"], {"status": "error", "ok": False, "output": "This host only verifies environment tasks.\n"})
            continue
        log(f"job {job['id']}: verify_env {job.get('gym')}/{job.get('slug')}")
        finished = threading.Event()

        def keep_lease(job_id=job["id"]) -> None:
            while not finished.wait(30):
                try:
                    backend.update(job_id, "verifying...\n")
                except Exception:  # noqa: BLE001
                    pass

        threading.Thread(target=keep_lease, daemon=True).start()
        try:
            final = taskhost.verify_job(job, backend.fetch_snapshot, gyms_dir, runtime="modal")
        except Exception as exc:  # noqa: BLE001
            final = {"status": "error", "ok": False, "output": f"task host error: {type(exc).__name__}: {exc}\n"}
        finally:
            finished.set()
        backend.complete(job["id"], final)
        log(f"job {job['id']}: {final.get('status')} {(final.get('result') or {}).get('status') or ''}")
        done_count += 1
        idle_since = time.monotonic()
    return done_count


def main(argv: list[str] | None = None) -> int:
    from gymhub.runner.backends import ApiBackend

    parser = argparse.ArgumentParser(prog="python -m gymhub.envtasks.modalhost")
    parser.add_argument("--api", default=os.environ.get("GYMHUB_API"), required=not os.environ.get("GYMHUB_API"))
    parser.add_argument("--gyms", default=str(Path(__file__).resolve().parents[2] / "gyms"))
    parser.add_argument("--idle", type=float, default=50)
    parser.add_argument("--name", default="modal-taskhost")
    args = parser.parse_args(argv)
    token = os.environ.get("GYMHUB_WORKER_TOKEN", "").strip()
    if not token:
        print("GYMHUB_WORKER_TOKEN is not set", file=sys.stderr)
        return 78
    os.environ["GYMHUB_TASK_HOST"] = "modal"
    count = serve(ApiBackend(args.api, token), Path(args.gyms), args.name, args.idle)
    print(f"verified {count} submission(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
