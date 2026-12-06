"""Run an environment task with the Docker CLI: start a session, snapshot it, verify a snapshot.

This is what a task host does (docs/design/stateful-tasks/adr.md D1). Every container is a sibling on
the host's engine and gets the same hardening; none of them gets the Docker socket, a host mount, the
network or a credential. Files go in and out with `docker cp`, made by the daemon, never by the
participant's own tools.

    start(image, task_config)            -> container name (a workspace that sleeps until used)
    run(name, script)                    a command in the workspace (the oracle, a wrong answer, a test)
    snapshot(name, workdir)              pause, copy out, normalize -> snapshot bytes (snapshot.py)
    verify(image, tests_dir, snap, ...)  a fresh container + the private tests -> (status, reward, components, log)
    remove(name), cleanup(label)         idempotent

Standard library only.
"""

from __future__ import annotations

import io
import os
import shutil
import subprocess
import tarfile
import time
import uuid
from pathlib import Path

from gymhub.envtasks import harbor, snapshot

LABEL = "gymhub.envtask"
HARDENING = ["--network", "none", "--cap-drop", "ALL", "--security-opt", "no-new-privileges", "--pids-limit", "256"]
# The verifier drops participant code to uid 65534 (threat T3), which needs these back; nothing else.
VERIFY_CAPS = ["--cap-add", "SETUID", "--cap-add", "SETGID", "--cap-add", "CHOWN", "--cap-add", "FOWNER"]
MAX_LOG = 64 * 1024


class DockerError(RuntimeError):
    """The engine failed: an infrastructure error, never the participant's fault."""


def available() -> bool:
    if not shutil.which("docker"):
        return False
    return subprocess.run(["docker", "info"], capture_output=True, timeout=30).returncode == 0


def runtime_flags() -> list[str]:
    """gVisor where the operator installed it (GYMHUB_ENV_RUNTIME=runsc)."""
    name = os.environ.get("GYMHUB_ENV_RUNTIME", "")
    return ["--runtime", name] if name else []


def docker(*args: str, input: bytes | None = None, timeout: float = 600) -> bytes:
    try:
        result = subprocess.run(["docker", *args], input=input, capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        raise DockerError(f"docker {args[0]} timed out after {timeout:.0f} s") from exc
    if result.returncode != 0:
        raise DockerError(f"docker {' '.join(args[:2])}: {result.stderr.decode(errors='replace')[-2000:]}")
    return result.stdout


def tar_folder(folder: Path, arcname: str) -> bytes:
    """`folder` as a tar for `docker cp`, owned by root whoever owns the files here: the verifier's root has
    no CAP_DAC_OVERRIDE, so tests owned by a host user (uid 1001 on CI) would be unreadable to it once
    test.sh makes them private."""
    def owned_by_root(info: tarfile.TarInfo) -> tarfile.TarInfo | None:
        if info.issym() or info.islnk():
            return None
        info.uid = info.gid = 0
        info.uname = info.gname = "root"
        return info

    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w") as tar:
        tar.add(folder, arcname=arcname, filter=owned_by_root)
    return out.getvalue()


def build(environment_dir: Path, tag: str) -> str:
    """Local development only. Task hosts never build: they pull the digest CI built (ADR D4)."""
    docker("build", "-q", "-t", tag, str(environment_dir), timeout=1800)
    return tag


def start(image: str, config: dict, session_id: str | None = None) -> str:
    env = config.get("environment") or {}
    name = f"gymhub-session-{session_id or uuid.uuid4().hex[:12]}"
    docker("run", "-d", "--name", name, *HARDENING, *runtime_flags(),
           "--cpus", str(env.get("cpus") or 2), "--memory", f"{env.get('memory_mb') or 4096}m",
           "--label", f"{LABEL}=session", "--entrypoint", "sleep", image, "infinity")
    return name


def run(name: str, script: str, timeout: float = 600) -> bytes:
    return docker("exec", name, "bash", "-c", script, timeout=timeout)


def snapshot_of(name: str, workdir: str) -> bytes:
    """Freeze the workspace and copy it out; the container is stopped afterwards (no more writes)."""
    docker("pause", name)
    try:
        raw = docker("cp", f"{name}:{workdir}", "-")
    finally:
        subprocess.run(["docker", "unpause", name], capture_output=True)
    subprocess.run(["docker", "stop", "-t", "1", name], capture_output=True)
    return snapshot.normalize(raw, strip=Path(workdir).name)


def verify(image: str, tests_dir: Path, snap: bytes, config: dict) -> dict:
    """{"status": passed|failed|verifier_error, "reward", "components", "log", "verify_ms"}. Raises
    DockerError for engine failures (infra_error) and snapshot.BadSnapshot for unsafe snapshots."""
    snapshot.safe_members(snap)
    env = config.get("environment") or {}
    verifier = config.get("verifier") or {}
    venv = verifier.get("environment") or {}
    workdir = env.get("workdir") or "/app"
    timeout = float(verifier.get("timeout_sec") or 120)
    name = f"gymhub-verify-{uuid.uuid4().hex[:12]}"
    script = (f"rm -rf {workdir} && mkdir -p {workdir} /logs/verifier && tar -xf /in/snapshot.tar -C {workdir} "
              f"&& cd {workdir} && bash /tests/test.sh > /logs/verifier/test-stdout.txt 2>&1")
    started = time.monotonic()
    docker("create", "--name", name, *HARDENING, *VERIFY_CAPS, *runtime_flags(),
           "--cpus", str(venv.get("cpus") or 1), "--memory", f"{venv.get('memory_mb') or 1024}m",
           "--label", f"{LABEL}=verify", "--entrypoint", "bash", image, "-c", script)
    files: dict[str, bytes] = {}
    try:
        holder = io.BytesIO()
        with tarfile.open(fileobj=holder, mode="w") as tar:
            info = tarfile.TarInfo("in/snapshot.tar")
            info.size = len(snap)
            tar.addfile(info, io.BytesIO(snap))
        docker("cp", "-", f"{name}:/", input=holder.getvalue())
        docker("cp", "-", f"{name}:/", input=tar_folder(tests_dir, "tests"))
        timed_out = False
        try:
            subprocess.run(["docker", "start", "-a", name], capture_output=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            subprocess.run(["docker", "kill", name], capture_output=True)
        try:
            out = docker("cp", f"{name}:/logs/verifier", "-")
            with tarfile.open(fileobj=io.BytesIO(out), mode="r:") as tar:
                for member in tar:
                    if member.isfile() and member.size <= 1_000_000:
                        files[Path(member.name).name] = tar.extractfile(member).read()
        except DockerError:
            pass  # no /logs/verifier: the reward parser reports it
    finally:
        subprocess.run(["docker", "rm", "-f", name], capture_output=True)
    verify_ms = int((time.monotonic() - started) * 1000)
    log = files.get("test-stdout.txt", b"").decode(errors="replace")[-MAX_LOG:]
    if timed_out:
        return {"status": "verifier_error", "reward": None, "components": {}, "verify_ms": verify_ms,
                "log": log, "error": f"verifier timed out after {timeout:.0f} s"}
    try:
        reward, components = harbor.parse_reward(files.get("reward.json"), files.get("reward.txt"))
    except harbor.VerifierError as exc:
        return {"status": "verifier_error", "reward": None, "components": {}, "verify_ms": verify_ms,
                "log": log, "error": str(exc)}
    return {"status": "passed" if reward >= 1.0 else "failed", "reward": reward, "components": components,
            "verify_ms": verify_ms, "log": log}


def remove(name: str) -> None:
    subprocess.run(["docker", "rm", "-f", name], capture_output=True)


def cleanup(kind: str | None = None) -> int:
    """Remove every container this host started for environment tasks (on start, after a crash)."""
    selector = f"label={LABEL}={kind}" if kind else f"label={LABEL}"
    found = subprocess.run(["docker", "ps", "-aq", "--filter", selector], capture_output=True, text=True)
    names = found.stdout.split()
    if names:
        subprocess.run(["docker", "rm", "-f", *names], capture_output=True)
    return len(names)
