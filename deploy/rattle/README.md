# Rattle grading

All six [loading-dock labs](../../gymhub/curricula/rattle.gym.md) require native x86-64 Linux with AVX2. The course fixes the contract, adds a driver for the supplied byte inputs and runs Rattle's theorem and verdict steps in a fresh directory. Only a successful verdict produces a program to run. GymKit checks its printed results against the exercise's Python reference, including the final mutable counter.

## Build once for Docker or the pool

Use a Linux amd64 Docker BuildKit host with AVX2, at least 16 GiB of RAM, and network access for the build. From the repository root run

```sh
docker build --platform linux/amd64 -f deploy/rattle/Dockerfile -t grader:rattle .
```

The build copies the compiler and notices from a [community image](https://github.com/martinshane/rattle-toolchain) pinned by digest. The compiler hash matches [a second distribution](https://github.com/suryarajendhran/rattle-builds). Bazel 9.3.1 checks the standard library against the pinned [upstream source](https://github.com/anthropics/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56) during the build. The grader reuses the library and checked logic. It never reuses a submission's proof cache. The final stage requires an offline test of the course and rejection of a false proof.

Anthropic describes Rattle as a research preview. Review the [trust assumptions](https://github.com/anthropics/rattle/blob/main/rattle/docs/THREAT_MODEL.md). Use an isolated job per submission, keep credentials outside and deny network access. Reserve a direct worker for trusted code.

## Pick a worker

* **Pool** — Make the grader image available to the pool agent. Label eligible Linux machines with `--label rattle=avx2` after checking AVX2. The agent already sets `arch=x86_64`. Set `GYMHUB_RATTLE_IMAGE` on the bridge to the grader image reference, preferably pinned by digest. Include validation with `GYMHUB_POOL_ACTIONS=run,test,bench,validate` or use a dispatcher. Each job requests four CPUs and 16 GiB with networking disabled.
* **Owner's worker** — After fetching the gyms, build the worker below. Use it in the board's normal worker registration flow. Keep the generic CPU and GPU images for other languages.

```sh
docker build --platform linux/amd64 -f deploy/worker/Dockerfile \
  --build-arg GRADER_IMAGE=grader --build-arg FLAVOR=rattle -t worker:rattle .
```

## Modal without a Docker build

Install the Modal Python SDK in the runner environment and authenticate the runner. From the checkout, with the board connection already configured, use

```sh
GYMHUB_RATTLE_MODAL_IMAGE=prebuilt python -m gymhub.runner
```

For the single-user local launcher, save `prebuilt` in `.cache/gymhub/dev.db.rattle-modal` beside the SQLite database to keep this setting across restarts. To disable Modal, remove the file and restart the launcher. An explicit `GYMHUB_RATTLE_MODAL_IMAGE` overrides the file, including an empty value. Other courses retain their normal routing.

The runner uses the pinned [rattle-tools full image](https://github.com/rattle-tools/rattle-toolchain) and trusts its cached library proofs. Modal builds a reusable image layer from `prepare.sh`, `export.py` and the fixed demo in `lab/`. It checks the compiler checksum, builds the demo and exports the proof commands, compiler, checked logic and library inputs. The temporary build directory is removed before Modal saves the layer.

Each runner resolves the image on its first Rattle job. After a restart Modal can reuse the same layer. Restart the runner after editing the recipe or changing the pinned image so Modal can build a new layer. Changing exercises or learner code requires no rebuild. Each submission gets a fresh Sandbox and runs both the theorem and verdict checks. No learner proof, executable or progress is saved to the image.

You can also set `GYMHUB_RATTLE_MODAL_IMAGE` to a Modal image ID or registry digest of the finished GymHub Docker grader. That path expects GymKit to be included in the image.

Only bundled Rattle run, test and validation jobs use this path. The board's existing worker ownership and sharing checks still apply. Per-job Sandboxes request and limit four cores and 16 GiB, have no network or shared volume and terminate after grading or cancellation. The runner sends the gym slice and learner submission for run/test, or the whole course including solutions for validation. This option incurs Modal charges and is disabled by default.

Restart the board and runner with the updated code. Seed a local board with `python -m gymhub.cli gym seed rattle`. On a machine without the toolchain, seeding queues validation for a capable worker. An earlier live version stays visible until validation passes.

## Hosted board

The Modal task host resolves the prebuilt Rattle image independently of the CUDA grader and retains its image ID. Rattle requires no GPU or CUDA image. The shared deployment may also prepare a separate CUDA image for other courses. The board's existing cloud spending switch (`GYMHUB_GPU_FALLBACK`) covers both. Deploy the board and the **Modal task host** workflow from the same tested commit. Production requires the workflow's production target. Its initial drain picks up pending repository validation. For later course updates, wake the host after the board queues validation.

With cloud fallback enabled, **Auto** uses Modal when the learner has no eligible worker. **Run on → Cloud CPU (Modal)** explicitly selects it. Both use the existing member and board allowances. The admin host accepts only repository-seeded Rattle validation jobs, and charges those to the board. Successful proof jobs report **Modal Rattle** and **CPU x86_64 (Modal)**. Each sandbox is tagged with the board job ID.
