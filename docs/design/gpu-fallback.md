# Cloud GPU fallback

With workers only, a member's GPU run waits for that member's own worker. With the fallback on, the board's
Modal task host grades it on a cloud T4 instead, but only while none of their own workers is online.

| | |
|---|---|
| Board switch | `GYMHUB_GPU_FALLBACK=1` (`deploy/gcp.sh`: on for staging and production; `STAGING_GPU_FALLBACK=0` / `PRODUCTION_GPU_FALLBACK=0` turn it off) |
| Allowance | `GYMHUB_GPU_FALLBACK_USER_USD` per member per UTC day, default $0.10 (about 30 tests; admins have no allowance of their own), plus the board's `GYMHUB_DAILY_MODAL_USD` |
| Host | the Modal task host (`deploy/modal/taskhost.py`) with `GYMHUB_GPU_FALLBACK_IMAGE`, an admin's worker |
| Image | `grader:cuda` pinned by digest; built on Modal by the "Modal task host" workflow, which also runs after each new grader image on main |
| Code | `gymhub/gpufallback.py` (board), `gymhub/envtasks/modalgpu.py` (host) |

## Where members see it

- **Run on** (exercise toolbar): "Cloud T4 (Modal)" with what is left of today's allowance. Picking it sends the
  run there even when one of their workers is online (`{"cloud": "T4"}` target); greyed out past the allowance.
  Auto uses their own worker when one is online, else the cloud GPU.
- **Compute page**: a note above "Your workers" saying the cloud GPU is on and how much of today's allowance is left.
- **The run's output**: "[graded on a cloud Tesla T4 GPU ...]" at the top and "Ran on ... (Tesla T4 (Modal))" below.

## Flow

1. A member submits a GPU run, test or bench. No online worker of theirs can grade it, so the board says
   so in the job's note and pings the host's wake link. Nothing runs on a schedule.
2. The host leases it. The lease rules give a fallback host only GPU runs, tests and benches whose submitter has
   no online worker for them and is within the allowance. Their own worker always comes first.
3. One fresh sandbox per job: the grader image, a T4, 1 core, 4 GiB, no network, a hard timeout (action limit
   + 60 s). `/work` is the same answer-free folder a pool job gets (`gymhub/runner/pooled.py` `stage`).
   Output streams to the board; Stop terminates the sandbox; it is terminated when the job ends.
4. The result carries `hardware: "Tesla T4 (Modal)"`, so best times and medals never mix GPUs, and the
   sandbox's usage. The board prices it (`gymhub/envtasks/spend.py`, T4 at $0.000150/s plus sandbox CPU and
   memory) and adds it to the member's day (`gpu_spend/{day}__{uid}`) and the board's (`modal_spend/{day}`,
   kind `gpu`). Only an admin's machine can report usage.

## Measured (9 Dec 2026, `examples/modal-t4/`)

About 13 s from a fresh sandbox to the result and about $0.0027 per CUDA test. A compile error is rejected
in about 2.5 s. All 35 CUDA lab and 25 Triton exercises pass on a T4. Importing a new grader image into Modal
takes about 3.6 minutes once per digest, which is why the deploy builds it.

## Not covered

- An admin's own runs that are not isolated (their code lives on their worker): graded, and the solve is
  recorded, but progress files on that worker are not updated.
- Gyms that exist only on a worker's disk (not published to the board as bundles).
