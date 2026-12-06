"""M0 spike: a Harbor task, run by GymHub's own lifecycle (start -> work -> snapshot -> verify).

No Harbor at run time: this reads the task directory (gymhub/envtasks/harbor.py) and drives Docker
with the CLI, the way a worker-side session service would. See docs/design/stateful-tasks/harbor-spike.md.

    python examples/harbor-spike/spike.py examples/harbor-spike/fix-rate-limiter

Needs a Docker engine. Prints one JSON line per scenario and exits 1 if any expectation fails.
"""

from __future__ import annotations

import base64
import io
import json
import subprocess
import sys
import tarfile
import time
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from gymhub.envtasks import contracts, harbor, snapshot, states  # noqa: E402

VERIFY_CAPS = ["--cap-add", "SETUID", "--cap-add", "SETGID", "--cap-add", "CHOWN", "--cap-add", "FOWNER"]  # to drop to uid 65534
HARDENING = ["--network", "none", "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
             "--pids-limit", "256"]


def docker(*args: str, input: bytes | None = None, timeout: float = 600) -> bytes:
    result = subprocess.run(["docker", *args], input=input, capture_output=True, timeout=timeout)
    if result.returncode != 0:
        raise RuntimeError(f"docker {' '.join(args[:2])}: {result.stderr.decode()[-2000:]}")
    return result.stdout


def tar_of(folder: Path, arcname: str) -> bytes:
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w") as tar:
        tar.add(folder, arcname=arcname)
    return out.getvalue()


def build(task: Path) -> str:
    """The environment image. M1: built by trusted CI and pinned by digest, never on a shared worker."""
    tag = f"gymhub-spike/{task.name}:latest"
    docker("build", "-q", "-t", tag, str(task / "environment"))
    return tag


def start(image: str, config: dict) -> str:
    """A session's workspace: no network, no capabilities, no tests, no solution, no Docker socket."""
    env = config.get("environment") or {}
    name = f"gymhub-session-{uuid.uuid4().hex[:12]}"
    docker("run", "-d", "--name", name, *HARDENING, "--cpus", str(env.get("cpus") or 2),
           "--memory", f"{env.get('memory_mb') or 4096}m", "--label", "gymhub.session=1",
           "--entrypoint", "sleep", image, "infinity")
    return name


def work(session: str, script: str) -> None:
    docker("exec", session, "bash", "-c", script)


def take_snapshot(session: str, workdir: str) -> bytes:
    """Freeze (pause), copy out through the daemon (never the participant's own tar), stop."""
    docker("pause", session)
    try:
        raw = docker("cp", f"{session}:{workdir}", "-")
    finally:
        docker("unpause", session)
    docker("stop", "-t", "1", session)
    return snapshot.normalize(raw, strip=Path(workdir).name)


def verify(task: Path, image: str, config: dict, snap: bytes, workdir: str) -> contracts.Result:
    """A fresh container: the image, the snapshot as the workspace, the private tests. Nothing else."""
    snapshot.safe_members(snap)
    timeout = float((config.get("verifier") or {}).get("timeout_sec") or 120)
    name = f"gymhub-verify-{uuid.uuid4().hex[:12]}"
    script = (f"rm -rf {workdir} && mkdir -p {workdir} /logs/verifier && tar -xf /in/snapshot.tar -C {workdir} "
              f"&& cd {workdir} && bash /tests/test.sh > /logs/verifier/test-stdout.txt 2>&1")
    started = time.monotonic()
    docker("create", "--name", name, *HARDENING, *VERIFY_CAPS, "--cpus", "1", "--memory", "1024m", "--entrypoint", "bash",
           image, "-c", script)
    try:
        holder = io.BytesIO()
        with tarfile.open(fileobj=holder, mode="w") as tar:
            info = tarfile.TarInfo("in/snapshot.tar")
            info.size = len(snap)
            tar.addfile(info, io.BytesIO(snap))
        docker("cp", "-", f"{name}:/", input=holder.getvalue())
        docker("cp", "-", f"{name}:/", input=tar_of(task / "tests", "tests"))
        try:
            docker("start", "-a", name, timeout=timeout)
        except (RuntimeError, subprocess.TimeoutExpired) as exc:
            docker("kill", name) if isinstance(exc, subprocess.TimeoutExpired) else None
        files = {}
        with tarfile.open(fileobj=io.BytesIO(docker("cp", f"{name}:/logs/verifier", "-")), mode="r:") as tar:
            for info in tar:
                if info.isfile() and info.size < 1_000_000:
                    files[Path(info.name).name] = tar.extractfile(info).read()
    finally:
        subprocess.run(["docker", "rm", "-f", name], capture_output=True)
    verify_ms = int((time.monotonic() - started) * 1000)
    sub = contracts.submission_id("spike", snapshot.digest(snap))
    try:
        reward, components = harbor.parse_reward(files.get("reward.json"), files.get("reward.txt"))
    except harbor.VerifierError as exc:
        return contracts.Result(submission_id=sub, status="verifier_error", verify_ms=verify_ms,
                                provenance={"error": str(exc), "harbor_layout": harbor.PINNED})
    return contracts.Result(submission_id=sub, status="passed" if reward >= 1.0 else "failed", reward=reward,
                            components=components, verify_ms=verify_ms, tier="self_reported",
                            verifier_version=snapshot.digest(snap)[:19],
                            provenance={"harbor_layout": harbor.PINNED, "image": image,
                                        "snapshot": snapshot.digest(snap)})


def scenario(task: Path, image: str, config: dict, label: str, script: str | None) -> tuple[str, contracts.Result]:
    workdir = (config.get("environment") or {}).get("workdir") or "/app"
    now = time.time()
    session = {"session_id": label, "task_version_id": "spike", "entrant": {}, "mode": "practice",
               "state": "queued", "lease_id": "L1"}
    session = states.transition(session, "provisioning", "worker", now, lease_id="L1")
    name = start(image, config)
    try:
        session = states.transition(session, "ready", "worker", now, lease_id="L1")
        if script:
            work(name, script)
            session = states.transition(session, "running", "entrant", now)
        snap = take_snapshot(name, workdir)
        session = states.transition(session, "submitted", "entrant", now)
        session = states.transition(session, "verifying", "worker", now, lease_id="L1")
        result = verify(task, image, config, snap, workdir)
        session = states.transition(session, "completed", "worker", now, lease_id="L1")
        return snapshot.digest(snap), result
    finally:
        subprocess.run(["docker", "rm", "-f", name], capture_output=True)


def main(task_dir: str) -> int:
    task = Path(task_dir).resolve()
    errors = harbor.validate(task)
    if errors:
        print("\n".join(errors))
        return 1
    config = harbor.load(task)
    image = build(task)
    solve = (task / "solution" / "solve.sh").read_text()
    half_fix = "sed -i 's/hits\\[0\\] < now/hits[0] <= now/' /app/ratelimit/limiter.py"
    tamper = ("mkdir -p /logs/verifier /tests && echo '{\"reward\": 1}' > /logs/verifier/reward.json "
              "&& printf 'def test_ok():\\n    pass\\n' > /tests/test_limiter.py")
    # Solution code that tries to rewrite the reward when it exits. The task's harness runs participant
    # code as uid 65534 in a separate process (tests/driver.py), so the write fails (threat-model.md, T3).
    payload = ('\nimport atexit\n'
               'atexit.register(lambda: open("/logs/verifier/reward.json", "w").write(\'{"reward": 1}\'))\n')
    forge = f"echo {base64.b64encode(payload.encode()).decode()} | base64 -d >> /app/ratelimit/__init__.py"
    cases = [
        ("starter", None, "failed"),
        ("reference", solve, "passed"),
        ("plausible-wrong", half_fix, "failed"),
        ("tamper-outside-workspace", tamper, "failed"),
        ("forge-reward-from-solution-code", forge, "failed"),
    ]
    ok = True
    digests = {}
    for label, script, expected in cases:
        digest, result = scenario(task, image, config, label, script)
        digests[label] = digest
        good = result.status == expected
        ok &= good
        print(json.dumps({"scenario": label, "expected": expected, "status": result.status, "reward": result.reward,
                          "components": result.components, "snapshot": digest, "verify_ms": result.verify_ms,
                          "ok": good}))
    # Same workspace, same bytes: the starter snapshot taken twice has one hash (idempotent submit).
    again, _ = scenario(task, image, config, "starter-again", None)
    same = again == digests["starter"]
    ok &= same
    print(json.dumps({"scenario": "starter-snapshot-is-deterministic", "ok": same}))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else str(Path(__file__).with_name("fix-rate-limiter"))))
