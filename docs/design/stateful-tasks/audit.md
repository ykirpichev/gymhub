# M0 audit: what RFC 001 builds on

Status: read-only audit for RFC 001 ("GymHub engineering implementation plan", 5 Dec 2026), milestone M0.

- **Repository:** `ykirpichev/gymhub` at `main` = `367f5e9c09c0ef682f37d0ee35f55fcc0f188f5c` (5 Dec 2026, "Merge pull request #34").
- **Gyms:** `gyms.lock` pins `ykirpichev/gymhub-gyms@6e4b3bd0f586d7c20296f5b3840f3920c17f7ff2` (11 gyms, all validate).
- **Baseline CI on that SHA:** `tests` (pytest, all modules, `-n auto`, Playwright page checks) green; `pool-postgres` green; grader, worker and pool image builds green on amd64 and arm64; `deploy` green. Baseline failures: none.
- **Harbor:** `harbor==0.28.0` (PyPI; tag `v0.28.0` = `5e117052dfa4a6262c93fc5d5655473b0ce38969`), Apache-2.0, Python >= 3.12, 119 direct dependencies. See [harbor-spike.md](harbor-spike.md).

## What exists today, and what the RFC can reuse

| Area | Where | What it does now | Reuse for environment tasks |
|---|---|---|---|
| Store | `gymhub/store.py` | One document API over SQLite (dev, tests) and Firestore (hosted). Collections `gyms`, `problems`, `progress`, `jobs`, `runners`, `leaderboard`, `workers`, ... with a staging prefix. `claim()` is compare-and-set, `transact()` is a read-modify-write transaction. TTL on `EXPIRING` collections. | New collections are additive: `task_versions`, `entrants`, `sessions`, `submissions`, `results`, `competitions`. `claim()` gives lease fencing; `transact()` gives idempotent submit. Same semantics on both backends. No migrations needed (schemaless), so "migrations" here means document `schema` versions (contracts.py). |
| Job queue | `gymhub/jobqueue.py` | Workers lease `jobs/` for `LEASE_SECONDS` (90 s), extend while streaming, `lease_id` fences `update`/`complete`; `sweep` requeues expired leases. | Verification of a snapshot is a batch job: reuse as is (new action `verify_env`). Sessions need their own lease (same pattern, longer-lived). |
| Runner adapters | `gymhub/runner/adapters.py` | One `GymAdapter` per gym: lang files, starter/solution paths, the command (`python -m gymkit` / `gpu_gym`), env. Batch only: run, test, bench, save, reset, hint. | Native gyms stay here unchanged. The new runtime gets its own adapter (`gymhub/envtasks/adapter.py`): capabilities instead of forcing a session lifecycle on native graders. |
| Runner | `gymhub/runner/agent.py` | Polls the board (worker API) or store, runs jobs as subprocesses **inside the worker container**, as an unprivileged user. Other users' (isolated) jobs only go to the pool; a worker without a pool grades only its owner's runs. Timeouts: run/test 300 s, bench 1200 s. | No container-per-job today: the worker container is the sandbox. An environment task needs its own image per task, so the worker needs a container engine (ADR D1). |
| Worker image | `deploy/worker/Dockerfile` | `grader:<flavor>` + runner, uid 10001, `/state` volume, `GYMHUB_EXECUTOR=local`. No Docker socket. One `docker run` from the board's Compute page. | Basis for an opt-in "task host" mode (ADR D1). |
| Routing | `gymhub/routing.py` | `requirements()` = GPU + tools (nvcc, g++) per gym/lang; `unmet()`, `serves()`, `for_job()`, "Run on" targets, pool bridge rules. Benchmarks grouped by `hardware()` (GPU model or `CPU <arch>`). | Add `cpus`, `memory_mb`, `arch`, `container_engine` to requirements for the new runtime only. Existing docs carry none of these and route exactly as before (tested). |
| Packages | `gymhub/packages.py`, `gymversions.py`, `courses.py` | `gym.json` + `problems/<slug>/`; public/private split; runtimes `gymkit`, `gpu_gym`; starter-fails/reference-passes validation; uploads validated by a worker before publishing; hosted boards upload courses at start. | A `harbor` runtime is a new package kind (M1, behind the flag). Until then `packages.validate` refuses it (tested). |
| Leaderboards | `gymhub/leaderboard.py`, `GET /api/gyms/{gym}/problems/{slug}/leaderboard` | Per exercise x language x hardware class, each user's best bench `ms`, only from trusted machines (direct runner, the gym owner's or an admin's worker). Opt-in per gym. No teams, no competitions, no time windows, no correctness ranking (pass is a precondition). | The "trusted machine" rule is reused as-is for the `trusted_worker` verification tier. Standings for competitions are new (rank by reward, then elapsed, then submission id) and live beside it. |
| Progress | `progress/`, `gymkit` progress files | Solved/attempts/hints per exercise. | Unchanged. Environment tasks record results in `results/`; "solved" for a task = a passed result (M3 decides whether it also counts in gym progress). |
| Auth | `gymhub/board/auth.py`, `accounts.py`, worker tokens | `iap`, `app` (Google), `local`, `dev`. Worker tokens for the worker API. Prod is `app` at https://gymhub.dev. | Sessions and submissions use the signed-in user. Agents need scoped, short-lived tokens (M2). |
| Guard | `gymhub/guard.py` | Per-caller limits, daily Firestore read/write fuse, open sign-up cap, kill switch. | Session admission counts against new quotas (2 concurrent sessions per user, daily verifications) before any worker work. |
| Blobs | `gymhub/blobs.py` | GCS (hosted) or a folder (local); immutable keys. | Snapshots (`snapshots/<sha256>.tar`) and verifier logs. |

### Pool (`pool/`), opt-in (`GYMHUB_POOLS=1`), off on the hosted board since 2026-11-29

| Capability | Where | Fits sessions? |
|---|---|---|
| Batch jobs in Docker: `--network none --cap-drop ALL --security-opt no-new-privileges`, CPU/memory/GPU limits | `pool/agent.py` `DockerRuntime` | Yes for verification; this hardening is the template for the task host. |
| Leases (90 s, heartbeat-extended), requeue on loss, retries; stale agents told to stop | `pool/scheduler.py`, `server.py` `/v1/agent/lease` | Fencing pattern reusable. |
| Content-addressed artifacts (64 MiB chunks, per-uploader dedupe), refs, queues | `pool/artifacts.py`, `jobsocket.py` | Snapshot transport if the pool is used; not needed for workers. |
| Fair share, quotas (`max_running_jobs`, GPU-hours) | `pool/scheduler.py` | CPU-session quotas would be new. |
| Gangs, rendezvous, actors (long-lived replicas), checkpoints | `pool/peers.py`, `actors.py` | Actors are long-lived, but **no interactive I/O**: a job has no network and no inbound channel; its only API is a local unix socket to its agent. A terminal would need a new protocol between server, agent and job. |
| Timeout up to 7 days per job | `pool/spec.py` | Fine for a 45 min session. |

Conclusion: the pool could host batch verification today, but not an interactive session without protocol changes, and it is off by Yury's 2026-11-29 decision (workers only). The ADR therefore does not depend on the pool.

## Gaps the RFC has to close

1. **No container per task.** Workers run graders as subprocesses in their own container. Every environment task needs its own image, so the session host needs a container engine (ADR D1).
2. **No interactive channel.** Board-worker traffic is outbound polling over HTTP. A browser terminal needs a relay (ADR D3); a local session needs none.
3. **No correctness standings, teams or time windows.** The leaderboard ranks bench `ms` per user.
4. **No scoped agent tokens.** Worker tokens identify machines, not agents acting for a user.
5. **Cost:** every new board read/write is Firestore traffic; terminal bytes must never go through Firestore.

## Files M1 is expected to touch

New: `gymhub/envtasks/*` (this PR), `gymhub/board/envtasks.py` (routes, flag-gated), `gymhub/runner/taskhost.py` (worker side), `deploy/worker/` task-host entrypoint flag, `tests/test_envtasks_*.py`.
Small, flag-gated edits: `gymhub/board/app.py` (mount the router only when `GYMHUB_ENV_TASKS=1`), `gymhub/routing.py` (requirements for the new runtime only), `gymhub/runner/agent.py` (dispatch `verify_env` jobs), `gymhub/packages.py` (accept `harbor` only behind the flag).
Not touched: `pool/`, `gymkit/`, `gpu_gym/`, existing routes and collections.
