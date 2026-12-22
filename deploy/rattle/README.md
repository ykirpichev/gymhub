# Rattle grading

The [Rattle programming labs](../../gymhub/curricula/rattle.gym.md) require native x86-64 Linux with AVX2. The grader fixes the starter’s signature, attributes and any contract. Some labs and lessons carry proof files below the program in the same source, each after a line such as `//@ proofs/Invariants.antt`. The grader accepts `specs/Lib.antt`, `specs/Allows.antt`, `proofs/Invariants.antt`, `proofs/Lib.antt` and modules such as `src/queue.rt`. It fixes the starter’s `specs/Allows.antt`, every source file that begins with `// Given`, and `specs/Lib.antt`, unless the lab leaves its contract to the learner. A proof that rests on an axiom is rejected. It adds a driver for bytes and borrowed byte slices (JSON arrays of up to 256 bytes), then runs Rattle’s theorem and verdict steps in a fresh directory. Only a successful verdict produces a program to run. GymKit checks the results against the exercise’s Python reference, including the final mutable counter where applicable.

The 79 contract labs require a proved postcondition. Their function is total, or, if it joins threads, has a `total_if` clause that says when it ends. Two labs that share data behind a lock promise their result only if the function returns. The 42 practice labs allow local helpers and check functional behavior with examples. Those examples cannot establish termination, deadlock freedom or the use of a particular implementation technique. The channel, worker report and async dispatcher exercises use Rattle’s Rust dialect. The starter fixes the dialect for each lab.

## Run a lesson program

Each lesson contains one complete `main.rt`, its expected output, a walkthrough and a prediction. Open **Show the reasoning** to check your prediction. Each of the 28 chapter checks is part of a lesson. You can read the examples and reveal the answers without a Rattle worker.

To experiment, open **Rattle scratchpad** below the lesson. The editor highlights Rattle code and shows line numbers. Press Ctrl+Space for suggestions, then Tab or Enter to accept one. Sign in to run a copy. Edit the code and press **Run** or Ctrl+Enter (⌘+Enter on Mac). The board sends the current source to a fresh Modal sandbox. Compute charges may apply. Proof errors and program output appear under the editor. **Stop** cancels a run. Your edits stay in this browser tab until you press **Reset** or close the tab. **Download main.rt** saves your copy.

The board and worker must both support lesson runs. Restart both after upgrading and [configure Modal on the worker](#modal-without-a-docker-build). Only workers advertising `rattle_modal` and `rattle_lessons` can take these jobs. The browser needs no Modal credentials. Each run uses the board's normal permissions and quotas, leaves exercise solutions and progress alone, and allows up to 30 seconds for the executable after verification.

### Optional command line

The last part of the lesson URL selects the example. For instance, the lesson “Your first Rattle program” ends in `/rattle/first_program`. From the GymHub checkout, use your project Python environment to print the source without contacting a worker.

```sh
python -m deploy.rattle.lesson first_program
```

With a local Rattle toolchain, follow the [crate setup instructions](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/GUIDE.md#setting-up-a-crate). Use a `rattle_binary` target with the standard library and the default proof tactic. Put the example in `src/main.rt` and run your target in a fresh working directory.

To run on Modal, install and authenticate the Modal SDK as described below. The explicit `--modal` flag sends the selected source and GymKit to a fresh sandbox using the pinned prebuilt toolchain. Each run can incur Modal charges. The worker checks the theorem and verdict and runs the executable in a temporary directory. The program writes to standard output and the proof stages appear on standard error.

```sh
python -m deploy.rattle.lesson first_program --modal
```

To experiment, save the printed program to a new file, edit it and pass the edited file on standard input. For instance, change `unpack(3)` to `unpack(4)` and expect 9.

```sh
python -m deploy.rattle.lesson - --modal < main.rt
```

File examples create their own fixtures. The network examples use loopback within the sandbox. These standalone runs leave course progress unchanged. To use a program with `//@` lines in your own crate, save each part under the path on that line. In the board’s graded exercises keep the supplied `solve` function and let the grader provide `main`.

## Project drivers

* A `Vec<u8>` result is checked byte for byte. In file labs the driver converts the case’s byte list into a scratch file and passes its path to the function. A JSON `null` leaves the file absent. For a second path parameter the driver supplies a distinct destination and reads it back, checking `[status, file_bytes]`. Even an empty report must be written.
* Keep loopback available inside the isolated worker. The UDP lab uses two local sockets. The TCP driver binds a listener to an ephemeral loopback port, sends one request, closes the client’s writing half and gives the accepted stream to the learner. It compares `[status, response_bytes]`. Cases supply neither paths nor network addresses.
* The async dispatcher uses logical ticks and a self-waking future. Its tests compare the pending count and the schedule independently of wall-clock timing.

Rebuild Docker graders that bundle GymKit when updating to the project drivers. The prebuilt Modal path stages the current GymKit package with each job.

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

The Modal task host resolves the prebuilt Rattle image independently of the CUDA grader and retains its image ID. Rattle requires no GPU or CUDA image. The shared deployment may also prepare a separate CUDA image for other courses. The board's existing cloud spending switch (`GYMHUB_GPU_FALLBACK`) covers both. A production release from GitHub Actions deploys the host at the commit it ships and starts it once, and that first drain checks the course version the release uploaded. The check takes about 15 minutes, and the earlier version stays live until it passes. After `deploy/gcp.sh promote` on your own computer, run the **Modal task host** workflow with the production target. On staging, a push that changes only the course waits until something wakes the host.

With cloud fallback enabled, **Auto** uses Modal when the learner has no eligible worker. **Run on → Cloud CPU (Modal)** explicitly selects it. Both use the existing member and board allowances. The admin host accepts only repository-seeded Rattle validation jobs, and charges those to the board. Successful proof jobs report **Modal Rattle** and **CPU x86_64 (Modal)**. Each sandbox is tagged with the board job ID.

## Check the course

`.github/workflows/rattle-course.yml` checks every lesson and lab with the real compiler when the course, the grader or this directory changes. It builds the toolchain with `prepare.sh` in the pinned image, caches it and runs `deploy/rattle/check_course.py` in six shards. Each lesson must print its expected output, each solution must pass its proof and cases, and each starter must fail. With a toolchain in `/opt/gym/rattle`, check single items from the repository root:

```bash
PYTHONPATH=. python deploy/rattle/check_course.py loop_invariant stacked_rows
```
