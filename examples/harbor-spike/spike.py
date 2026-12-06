"""M0 spike: a Harbor task, run by GymHub's own lifecycle (start -> work -> snapshot -> verify).

No Harbor at run time: this reads the task directory (gymhub/envtasks/harbor.py) and drives Docker
with the CLI, the way a worker-side session service would. See docs/design/stateful-tasks/harbor-spike.md.

    python examples/harbor-spike/spike.py examples/harbor-spike/fix-rate-limiter

Needs a Docker engine. Prints one JSON line per scenario and exits 1 if any expectation fails.
"""

from __future__ import annotations

import base64
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from gymhub.envtasks import contracts, docker, harbor, snapshot, states  # noqa: E402


def verify(task: Path, image: str, config: dict, snap: bytes) -> contracts.Result:
    """A fresh container: the image, the snapshot as the workspace, the private tests. Nothing else."""
    out = docker.verify(image, task / "tests", snap, config)
    return contracts.Result(submission_id=contracts.submission_id("spike", snapshot.digest(snap)),
                            status=out["status"], reward=out["reward"], components=out["components"],
                            verify_ms=out["verify_ms"], provenance={"harbor_layout": harbor.PINNED, "image": image,
                                                                    "snapshot": snapshot.digest(snap),
                                                                    "error": out.get("error", "")})


def scenario(task: Path, image: str, config: dict, label: str, script: str | None) -> tuple[str, contracts.Result]:
    workdir = (config.get("environment") or {}).get("workdir") or "/app"
    now = time.time()
    session = {"session_id": label, "task_version_id": "spike", "entrant": {}, "mode": "practice",
               "state": "queued", "lease_id": "L1"}
    session = states.transition(session, "provisioning", "worker", now, lease_id="L1")
    name = docker.start(image, config)
    try:
        session = states.transition(session, "ready", "worker", now, lease_id="L1")
        if script:
            docker.run(name, script)
            session = states.transition(session, "running", "entrant", now)
        snap = docker.snapshot_of(name, workdir)
        session = states.transition(session, "submitted", "entrant", now)
        session = states.transition(session, "verifying", "worker", now, lease_id="L1")
        result = verify(task, image, config, snap)
        session = states.transition(session, "completed", "worker", now, lease_id="L1")
        return snapshot.digest(snap), result
    finally:
        docker.remove(name)


def main(task_dir: str) -> int:
    task = Path(task_dir).resolve()
    errors = harbor.validate(task)
    if errors:
        print("\n".join(errors))
        return 1
    config = harbor.load(task)
    image = docker.build(task / "environment", f"gymhub-spike/{task.name}:latest")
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
