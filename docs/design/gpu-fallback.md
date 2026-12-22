# Cloud grading for GPU and Python exercises

Auto prefers a compatible worker belonging to the learner. If none is online, the board can wake its
Modal task host. GPU courses use a T4 by default. Published Python exercises that require no GPU run
on a CPU using the same pinned image. CPU jobs request no accelerator and share the existing daily limits.

Deploy the updated Modal task host and board together. The host workflow starts a drain to register
its capabilities. Check that a Python exercise offers **Cloud CPU (Modal)** and a CUDA exercise still
offers **Cloud T4 (Modal)**. The board skips older hosts for Python even during a rolling update.

| | |
|---|---|
| Board switch | `GYMHUB_GPU_FALLBACK=1` (`deploy/gcp.sh`: on for staging and production; `STAGING_GPU_FALLBACK=0` / `PRODUCTION_GPU_FALLBACK=0` turn it off) |
| Python switch | `GYMHUB_PYTHON_FALLBACK=1` also requires the board switch and a host advertising `python_fallback`. GCP enables both by default. Set `STAGING_PYTHON_FALLBACK=0` or `PRODUCTION_PYTHON_FALLBACK=0` to disable CPU grading alone. |
| Allowance | `GYMHUB_GPU_FALLBACK_USER_USD` per member per UTC day, default $0.10 (about 30 tests; admins have no allowance of their own), plus the board's `GYMHUB_DAILY_MODAL_USD` |
| Host | the Modal task host (`deploy/modal/taskhost.py`) with `GYMHUB_GPU_FALLBACK_IMAGE`, an admin's worker |
| Image | `grader:cuda` pinned by digest; built on Modal by the "Modal task host" workflow, which also runs after each new grader image on main |
| Code | `gymhub/gpufallback.py` (board), `gymhub/envtasks/modalgpu.py` (host) |

## Where members see it

- **Run on** (exercise toolbar): "Cloud T4 (Modal)" with what is left of today's allowance. Picking it sends the
  run there even when one of their workers is online (`{"cloud": "T4"}` target); greyed out past the allowance.
  Python exercises on CPU use the same menu with the `{"cloud": "CPU"}` target.
- **Compute page**: a note above "Your workers" saying the cloud GPU is on and how much of today's allowance is left.
- **The run's output**: "[graded on a cloud Tesla T4 GPU ...]" at the top and "Ran on ... (Tesla T4 (Modal))" below.

## Flow

1. A member submits a Python or GPU run, test or bench. No online worker of theirs can grade it, so the board says
   so in the job's note and pings the host's wake link. Nothing runs on a schedule.
2. The host leases it. The lease rules give a fallback host eligible Python and GPU runs, tests and benches whose submitter has
   no online worker for them and is within the allowance. Their own worker always comes first.
3. One fresh sandbox per job: the grader image, a T4 for GPU courses, 1 core, 4 GiB, no network, a hard timeout (action limit
   + 60 s). `/work` is the same answer-free folder a pool job gets (`gymhub/runner/pooled.py` `stage`).
   Output streams to the board; Stop terminates the sandbox; it is terminated when the job ends.
4. The result carries `hardware: "Tesla T4 (Modal)"`, so best times and medals never mix GPUs, and the
   sandbox's usage. The board prices it (`gymhub/envtasks/spend.py`, T4 at $0.000150/s plus sandbox CPU and
   memory) and adds it to the member's day (`gpu_spend/{day}__{uid}`) and the board's (`modal_spend/{day}`,
   kind `gpu` or `cpu`). Only an admin's machine can report usage.

## Measured (9 Dec 2026, `examples/modal-t4/`)

About 13 s from a fresh sandbox to the result and about $0.0027 per CUDA test. A compile error is rejected
in about 2.5 s. All 35 CUDA lab and 25 Triton exercises pass on a T4. Importing a new grader image into Modal
takes about 3.6 minutes once per digest, which is why the deploy builds it.

The PyTorch labs of the Distributed GPU course start several processes on the cloud CPU. All 26 pass there
(22 Dec 2026, 11 to 23 s and about $0.001 each). `examples/modal-distributed/check.py` repeats that check, and
runs the course through NCCL on two and four T4s. Start it from the "Modal distributed labs" workflow.

## Two T4s for four distributed labs

`dist_ring`, `dist_ring_attention`, `dist_measure` and `dist_transformer_train` list **Cloud 2 × T4 (Modal)** in
Run on (`{"cloud": "T4:2"}`, `gymhub/flashgpu.py` `PAIR`). It starts only when the learner picks it, and only for Run.
The browser sends Submit to the usual grader, and the board refuses any other action with this target. The recorded
pass stays on the CPU.

- **Sandbox**: two T4s, 2 cores, 8 GiB, no network, at most 90 s. The host asks the grader for the two-process case
  and sets `GYMHUB_RANK_DEVICE=cuda`, so the ranks use NCCL.
- **Cost**: the board reserves the price of all 90 s ($0.039) against the member's and the board's daily limits before
  the lease, as for the FlashAttention labs below, and charges what was used. About 1 cent for a run that works. A
  hung exchange is ended after 45 s and costs about 3 cents.
- **Deploy**: the Modal host and the board together. A host that does not advertise `T4:2` in `flash_gpus` gets no
  such run, and Run on does not list the choice.
- **Check**: `examples/modal-distributed/check.py pair`.

## Not covered

- An admin's own runs that are not isolated (their code lives on their worker): graded, and the solve is
  recorded, but progress files on that worker are not updated.
- Gyms that exist only on a worker's disk (not published to the board as bundles).

### FlashAttention hardware labs

The three Triton labs in `flash-kernels` require an explicit selection. The FP16 and Hopper labs offer
H100 and B200. The Blackwell lab offers B200. Choosing a card does not change the default GPU for other
exercises. The host advertises `flash_gpus` in its heartbeat. Deploy the Modal host with the same
pinned grader image and refresh its heartbeat before enabling the board. Use `H100!` to prevent an
H200 substitution and `B200` to avoid opting into a B300. A missing compatible host leaves the cloud
choice unavailable. The sandbox has no network and terminates after 36 seconds at most.

At lease time, the board reserves the full sandbox estimate in the member and board daily spend
documents, keyed by lease ID. Competing hardware leases count those holds. A denied lease starts no
sandbox. Completion records elapsed usage and removes the hold. Lost leases conservatively retain
their holds until the UTC day changes. The existing daily limits and admin rules still apply.
These are estimates. Other workloads use the existing checks and provider billing may differ.

Compare the FP16 pointer, TMA, and warp-specialized schedules on the same card. The new comparison
uses a shared workload of eight groups of 4096 rows and head width 64. It excludes the FP32 T4
examples. Inspect the compiler output in the exercise logs for TMA loads, matrix instructions and
warp specialization. A passing numerical test alone does not establish which instructions ran.
