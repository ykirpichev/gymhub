"""Harbor task directories (pinned: harbor 0.28.0, task.toml schema_version "1.4"), read without Harbor.

GymHub is Harbor-compatible, not Harbor-dependent: it reads the same layout and reward files, and runs
the environment and the verifier with its own hardened `docker run` (docs/design/stateful-tasks/
harbor-spike.md). What 0.28.0 does, recorded in the spike:

    task.toml            [task] name, version; [environment] docker_image | Dockerfile, cpus, memory_mb,
                         storage_mb, gpus, gpu_types, network_mode ("no-network" | "public" | "allowlist"),
                         workdir; [verifier] timeout_sec, environment_mode ("shared" | "separate"),
                         [verifier.environment]; [agent] timeout_sec; artifacts = ["/app", ...]
    instruction.md       public
    environment/         public: the image's build context
    tests/test.sh        private: writes /logs/verifier/reward.json ({"key": number, ...}) or reward.txt
                         (one number); reward.json wins when both exist
    solution/solve.sh    private: the reference ("oracle")

Harbor treats every key of reward.json as a reward. GymHub ranks only "reward" (or the single number
of reward.txt) and keeps the other keys as components.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

PINNED = "0.28.0"
TASK_SCHEMAS = {"1.4"}
PUBLIC = ("instruction.md", "environment")
PRIVATE = ("tests", "solution")
ALLOWED_NETWORK = {"no-network"}  # sessions never get "public"; "allowlist" is for later, reviewed per task


class VerifierError(ValueError):
    """The verifier did not produce a usable reward: never a user failure, never a zero."""


def load(task_dir: Path) -> dict:
    import tomllib  # Python 3.11+; the L4T worker has 3.10 and never reads task.toml itself

    return tomllib.loads((Path(task_dir) / "task.toml").read_text())


def validate(task_dir: Path) -> list[str]:
    """What GymHub refuses in a Harbor task, beyond Harbor's own lint."""
    task_dir = Path(task_dir)
    errors: list[str] = []
    try:
        config = load(task_dir)
    except (OSError, ValueError) as exc:  # tomllib.TOMLDecodeError is a ValueError
        return [f"task.toml: {exc}"]
    if str(config.get("schema_version")) not in TASK_SCHEMAS:
        errors.append(f"task.toml: schema_version {config.get('schema_version')!r} is not one of {sorted(TASK_SCHEMAS)}")
    if not (task_dir / "instruction.md").is_file():
        errors.append("instruction.md is missing")
    if not (task_dir / "tests" / "test.sh").is_file():
        errors.append("tests/test.sh is missing")
    env = config.get("environment") or {}
    if not env.get("docker_image") and not (task_dir / "environment" / "Dockerfile").is_file():
        errors.append("needs environment/Dockerfile or [environment] docker_image")
    if env.get("network_mode", "public") not in ALLOWED_NETWORK:
        errors.append(f"[environment] network_mode must be no-network (got {env.get('network_mode', 'public')!r})")
    verifier = config.get("verifier") or {}
    if verifier.get("environment_mode") != "separate":
        errors.append('[verifier] environment_mode must be "separate": tests never enter the participant\'s container')
    if not config.get("artifacts"):
        errors.append("artifacts must name the workspace to snapshot (for example [\"/app\"])")
    if config.get("steps"):
        errors.append("multi-step tasks are not supported yet")
    if (env.get("gpus") or 0) > 0:
        errors.append("GPU environment tasks are not supported yet (native gpu_gym keeps GPU grading)")
    for path in task_dir.rglob("*"):
        if path.is_symlink():
            errors.append(f"{path.relative_to(task_dir)}: symlinks are not allowed in a task")
    return errors


def requirements(task_dir: Path) -> dict:
    env = (load(task_dir).get("environment") or {})
    return {"cpus": env.get("cpus") or 2, "memory_mb": env.get("memory_mb") or 4096,
            "storage_mb": env.get("storage_mb") or 10240, "gpus": env.get("gpus") or 0}


def parse_reward(reward_json: bytes | None, reward_txt: bytes | None) -> tuple[float, dict]:
    """(reward, components) from the verifier's files, as Harbor 0.28.0 reads them; VerifierError otherwise."""
    if reward_json is not None:
        try:
            data = json.loads(reward_json)
        except ValueError as exc:
            raise VerifierError(f"reward.json is not JSON: {exc}") from None
        if isinstance(data, (int, float)) and not isinstance(data, bool):
            data = {"reward": data}
        if not isinstance(data, dict) or not data:
            raise VerifierError("reward.json must be an object of numbers")
        for key, value in data.items():
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                raise VerifierError(f"reward.json: {key!r} is not a finite number")
        if "reward" not in data:
            raise VerifierError('reward.json has no "reward" key (GymHub ranks only that key)')
        reward = float(data["reward"])
    elif reward_txt is not None:
        try:
            reward = float(reward_txt.decode().strip())
        except ValueError:
            raise VerifierError("reward.txt is not a number") from None
        if not math.isfinite(reward):
            raise VerifierError("reward.txt is not finite")
        data = {"reward": reward}
    else:
        raise VerifierError("no reward file (reward.json or reward.txt)")
    if not 0.0 <= reward <= 1.0:
        raise VerifierError(f"reward {reward} is outside 0..1")
    return reward, data
