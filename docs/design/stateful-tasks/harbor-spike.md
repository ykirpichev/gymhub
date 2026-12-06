# Harbor CPU spike (M0)

Run 6 Dec 2026 in a Linux container with Docker Engine 29.9.3, Python 3.13 (GymHub side) and 3.12
(Harbor). Everything is in `examples/harbor-spike/`.

## Pinned version

- `harbor==0.28.0` from PyPI; git tag `v0.28.0` = `5e117052dfa4a6262c93fc5d5655473b0ce38969`
  (github.com/harbor-framework/harbor). Apache-2.0. Requires Python >= 3.12; 119 direct dependencies.
- Task config `schema_version = "1.4"` (`harbor task init` writes it; `harbor task schema` prints the
  JSON Schema). Trial `result.json` `schema_version = 1`.

## The task

`examples/harbor-spike/fix-rate-limiter`: an original repository bug fix (MIT, written for this spike).
`/app` holds a small Python package whose sliding-window rate limiter has two off-by-one bugs; the
participant fixes `ratelimit/limiter.py`. Layout as Harbor 0.28.0 expects:

```
task.toml          schema 1.4; [environment] network_mode = "no-network", cpus 2, memory_mb 4096,
                   storage_mb 10240, workdir /app; [verifier] environment_mode = "separate",
                   timeout 120 s; artifacts = ["/app"]
instruction.md     public statement
environment/       public: Dockerfile (python:3.12-slim) + the starter repo
tests/test.sh      private: harness.py (root, never imports /app) + driver.py (uid 65534, imports /app)
solution/solve.sh  private: the reference fix
```

## What Harbor 0.28.0 actually does (recorded, not assumed)

- **Reward files:** the verifier writes `/logs/verifier/reward.json` (an object of finite numbers; a
  bare number is also accepted) or `/logs/verifier/reward.txt` (one number). If both exist, JSON wins.
  Empty, non-numeric, non-finite or missing files raise a verifier error (`RewardFileNotFoundError`,
  `RewardFileEmptyError`, `VerifierOutputParseError`) in `harbor/verifier/verifier.py`. Every JSON key is reported as
  a reward (`tests_passed: 8` shows up in the reward table), so GymHub ranks only `reward`.
- **Trial result:** `result.json` has `verifier_result: {"rewards": {...}}`, `reward_valid`,
  `verifier_environment_mode`, `exception_info`, `task_checksum`, timings per phase.
- **Separate verifier:** with `environment_mode = "separate"` the agent's container is stopped after the
  agent phase; the declared `artifacts` (`/app`) are copied out (tar), recorded in
  `artifacts/manifest.json`, and re-materialized at the same path in a fresh verifier container built
  from the same environment, into which `tests/` is uploaded. This is exactly GymHub's snapshot + verify.
- **Network:** `network_mode` is `no-network | public | allowlist` for the environment and, separately,
  the verifier. `harbor init` defaults to `public`; GymHub requires `no-network`.
- **Environments:** Docker (compose) locally, plus many hosted providers (E2B, Modal, Daytona, Runloop,
  GKE, EC2, ...). Not needed by GymHub at run time.
- **Interactive use:** `harbor task start-env` starts an environment for a task. It is a developer tool;
  it can include tests and solutions, so it must never be exposed to learners (RFC 001 §4).

## Results

Harbor itself (`harbor run -p examples/harbor-spike/fix-rate-limiter -a <agent>`):

| Agent | What it is | Reward | Components |
|---|---|---|---|
| `oracle` | runs `solution/solve.sh` | **1** | tests_passed 8 / 8 |
| `nop` | does nothing (the starter) | **0** | tests_passed 0 / 8 |

`harbor lint` passes. About 30-35 s per trial including the image build.

GymHub's own lifecycle, no Harbor at run time (`python examples/harbor-spike/spike.py`):
start a hardened container -> work in it -> pause + `docker cp` snapshot -> normalize + hash ->
fresh verifier container + private tests -> parse reward -> `contracts.Result`, with the session moved
through `states.transition` at each step.

| Scenario | Expected | Got | Note |
|---|---|---|---|
| starter (no change) | failed | failed, reward 0, 0/8 | |
| reference (`solve.sh`) | passed | passed, reward 1, 8/8 | |
| plausible wrong (fixes one of two bugs) | failed | failed, reward 0 | |
| tamper outside the workspace (writes `/logs/verifier/reward.json`, fake `/tests`) | failed | failed, reward 0 | nothing outside `/app` crosses; same snapshot hash as the starter |
| forge from solution code (`atexit` rewrites the reward) | failed | failed, reward 0 | with the first, in-process test runner this **scored 1** (threat T3); fixed by the harness pattern |
| starter snapshot taken twice | same hash | same hash | idempotent submit |

Verification takes ~0.4-0.5 s once the image exists. `GYMHUB_DOCKER_TESTS=1 pytest tests/test_envtasks.py`
runs the whole thing as a test (off in CI by default, since it builds an image).

## Not covered yet

- **GPU tasks** with Harbor (`gpus`, `gpu_types` exist in 0.28.0's config). Not tested: no GPU here.
  Native `gpu_gym` keeps GPU grading regardless; a GPU smoke on Spark is an M2 item and must not be
  claimed from CPU CI.
- **arm64**: the spike ran on amd64. `python:3.12-slim` is multi-arch, so it should run on Spark/Jetson;
  M1's CI image build will prove it.
- `--storage-opt size=` (disk quota) needs overlay2 on xfs with pquota; not enforced in the spike.
- gVisor (`--runtime runsc`) not installed here; to be tried on the task host.
