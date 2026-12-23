# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

### Setup
```bash
./setup.sh && source .venv/bin/activate
gpu-gym test playground --lang all   # verify the toolchain
```

### Install (development)
```bash
pip install torch numpy --index-url https://download.pytorch.org/whl/cpu
pip install -r deploy/requirements-board.txt
pip install -e ".[hub]" pytest pytest-xdist httpx "psycopg[binary]"
```

### Tests
```bash
python -m pytest -q -m "not slow"                # all fast tests
python -m pytest -q                              # all tests, up to 12 workers with pytest-xdist
python -m pytest -q -n 0                         # all tests, serially
python -m pytest -q tests/test_pool.py           # single module
python -m pytest -q tests/test_ui.py              # board pages in headless Chromium (needs node + playwright)
POOL_TEST_POSTGRES=postgresql://postgres:pool@localhost:5432/postgres python -m pytest -q -n auto tests/test_pool.py tests/test_pool_migrations.py
```

PRs use `tests/ci_selection.py` to select affected test modules and integration jobs (a change to `gymhub/curricula/<id>.gym.md` runs the test modules that load courses and name `<id>`, plus `course_stories` and `local_board`). Main and uncertain diffs keep full coverage. The Firestore emulator workflow runs on main every two hours and on PRs that change the store. CI splits the suite into up to 6 shards on PRs (8 on main) by recorded time (`GYMHUB_TEST_SHARD=i/n`, `tests/durations.json`, refreshed with `python tests/durations.py <pytest --durations=0 log>`, or `--merge <log>` to update only the tests a run measured; a PR shard warns about any unmarked test of 5 s or more). Tests recorded at 2 s or more (mostly browser checks and multi-process graders) are marked `slow`: pull requests normally run `-m "not slow"` (direct browser script changes run their wrappers), and `.github/workflows/slow-tests.yml` runs them on main every two hours and on PRs that change `gyms.lock`. Run the ones you touched yourself (`python -m pytest -q -n auto -m slow tests/test_x.py`) when you change what they cover.

CI shares about 20 runners across every PR and main. To keep everyone's loop fast:
- Don't dispatch `slow tests` (or other long workflows) on your branch; run the affected slow tests locally instead.
- Don't re-run CI or merge main into your branch just to refresh a green run (only for a real conflict); the full suite on main catches interactions between PRs.
- Staging deploys on every push to main straight away; the full suite on main runs alongside and gates production (tag or `promote`). A push that changes only `gymhub/curricula/*.gym.md` skips the build: `deploy/gcp.sh sync-courses` uploads those courses to staging (Cloud Run job, `python -m gymhub.courses sync`) in about a minute, and machines validate them as after a deploy.

CI uses CPU-only PyTorch and SQLite (no CUDA, no Firestore). Tests that need CUDA skip themselves. Tests must be safe to run in parallel (`-n auto`): use `tmp_path` and free ports, never fixed paths or ports. The pool's Postgres tests are a separate CI job.

### Gym packages
The gyms live in ykirpichev/gymhub-gyms. `gyms/` is not tracked here: `python -m gymhub.gymsfetch` fills it at the commit `gyms.lock` pins (setup.sh, `gymhub-board` and CI do this); a `gyms/` you link or create yourself is left alone. To change which gyms the platform is tested and shipped with, bump `gyms.lock`.
```bash
python -m gymhub.gymsfetch                      # gyms/ at the pinned commit
python -m gymhub.packages validate              # validate all gyms in gyms/
python -m gymhub.packages validate gyms/llm     # validate one gym
python -m gymhub.packages pack gyms/<id>        # produce a .tar.gz bundle
```

### Gym Markdown (one file per gym; see `gymhub/GYM_MARKDOWN.md` and the `write-gym` skill)
```bash
python -m gymhub.cli gym new my-gym.gym.md               # template
python -m gymhub.cli gym check my-gym.gym.md --json      # compile and check; errors with line numbers
python -m gymhub.cli gym validate my-gym.gym.md   # also run the tests
python -m gymhub.cli gym export gyms/<id>                # any package as Gym Markdown
```

### Local board (no cloud)
```bash
gymhub-board                                     # board + runner in one command (gymhub/local.py), http://localhost:8080
GYMHUB_STORE=sqlite:.cache/gymhub/dev.db GYMHUB_AUTH=dev uvicorn gymhub.board.app:app --port 8080
python -m gymhub.runner &                        # separate terminal: picks up jobs from the store; with a sqlite store it also publishes the courses (gymhub/courses.py)
python -m gymhub.cli gym seed                    # publish the courses to GYMHUB_STORE without a runner
```

### GPU gym CLI
```bash
gpu-gym test <exercise> [--lang cuda|pytorch|triton|all]
gpu-gym bench <exercise>
gpu-gym watch <exercise>
gpu-gym compile-db    # regenerate compile_commands.json after changing a CUDA signature
```

### Compute pool
```bash
pool server --data ~/pool-data --port 8765
pool run --gpus 1 --image nvcr.io/nvidia/pytorch:25.01-py3 -- python train.py
```

## Architecture

This repo contains four independent packages (all installed as one with `pip install -e ".[hub]"`):

### `gpu_gym/` — GPU kernel exercises (CUDA / PyTorch / Triton)
Entry point `gpu-gym`. Exercises live in `gyms/gpu/problems/<slug>/` (problem.py, PROBLEM.md, HINTS.md, starter/). User solutions go in `gyms/gpu/solutions/<slug>/` (paths in `gpu_gym/paths.py`). `gpu_gym/runner.py` compiles and runs CUDA with ctypes, times it, and compares to the PyTorch reference in `problem.py`. Progress stored in `gyms/gpu/progress.json` (`GPU_GYM_PROGRESS_FILE` overrides it).

### `gymkit/` — Python and C++ grader runtime
Shared by `llm-gym` and `algo-gym`. `gymkit/gym.py` loads a gym from a directory, `gymkit/runner.py` loads the solution module and runs test cases defined in `problem.py`. `gymkit/cases.py` defines the JSON tensor-spec format for custom test cases. C++ solutions are compiled by `gymkit/cpp.py`.

### `gymhub/` — Web board + runner daemon
- **`gymhub/board/app.py`**: FastAPI app. Never executes user code — it only writes job docs to the store. Mounts `gymhub/board/workers.py` (worker-token API), `gymhub/board/gyms.py`, and `gymhub/board/authoring.py`.
- **`gymhub/store.py`**: Two-backend document store. `FirestoreStore` for production (the board on Cloud Run uses a service account; the installed runner uses a worker token and the board's `/v1/worker` API, `gymhub/runner/backends.py` `ApiBackend`; direct store access is for local dev). `SqliteStore` for local dev and tests. Selected by `GYMHUB_STORE=firestore:<project>` or `GYMHUB_STORE=sqlite:<path>`.
- **`gymhub/runner/pooled.py`**: With `GYMHUB_EXECUTOR=pool`, isolated jobs are graded as pool jobs (repo-shaped `/work`: graders + answer-free gym slice + submission + progress) on any pool machine. With `GYMHUB_DISPATCH_ONLY=1` (or `gymhub-runner --dispatch-only`) the runner is a dispatcher: every job, owner's too, all actions and validation, goes to the pool and nothing executes locally. Imports `pool.client` (gymhub may depend on pool, never the reverse). The board's Compute page lists pool machines and hands out machine codes via `gymhub/board/poolmachines.py` (`GYMHUB_POOL_SERVER`, `GYMHUB_POOL_TOKEN`); a board that cannot reach the pool server shows the `pool_report` the dispatcher sends in its heartbeat (`gymhub/poolview.py`).
- **`gymhub/runner/`**: Runner daemon (`gymhub-runner` entry point). `runner/agent.py` polls the store for jobs, delegates to `runner/adapters.py` (one `GymAdapter` per gym), and sends other users' jobs to the compute pool (`runner/pooled.py`); it never runs them itself. `runner/capabilities.py` reports what the machine can run.
- **`gymhub/gymmd.py`**: Gym Markdown, a whole gym in one `.gym.md` file, compiled into a package (public/private split, shuffles, Python graders from `solve(...) == expected` tests). The board accepts `.gym.md` uploads; it only parses them.
- **`gymhub/courses.py`**: The repository's upload-only courses. A local board's runner seeds them (validating them itself); a hosted board's image carries every gym packed, the machine-published ones (algo, gpu, triton, llm) too (`python -m gymhub.courses pack`, run by `deploy/gcp.sh`), and the board uploads the changed ones at start for machines to validate (`seed_bundles`, `GYMHUB_COURSES_DIR`, `GYMHUB_SEED_COURSES=0` to skip). So a deploy updates every gym on a hosted board; a bundle takes over a gym a worker published from its image once it passes validation, and workers' catalog publishes for bundle gyms are ignored.
- **`gymhub/catalog.py`**: The gym list and each gym's exercise list, cached per board instance (`catalog.Watched` is the board's store and drops what this instance writes). Pages read the catalog through it; keep per-request Firestore reads small (`tests/test_poll_cost.py`, docs/self-hosting.md "What a public board costs").
- **`gymhub/guard.py`**: What an attack can cost: per-caller request limits in memory, a daily fuse on Firestore reads/writes, bytes sent and requests (the board rests for non-admins until 00:00 UTC; `GYMHUB_DAILY_*`), the open sign-up waitlist, and asking the kill switch (`deploy/killswitch/`, `deploy/gcp.sh guard` / `reopen`) to close the board. Tests turn the per-caller limits off (`tests/conftest.py`; marker `request_limits`).
- **`gymhub/metrics.py`**: First-party product metrics (sign-ups, activations, completions per gym and task, daily/weekly active members, weekly returners, waitlist) as daily aggregate documents; members only, no third-party trackers; pseudonymous daily activity ids expire after 70 days. Shown on Admin > Product metrics (`/api/admin/metrics`), with RFC 001's go/no-go targets.
- **`gymhub/board/feedback.py`**: "Comment on this page" (static/content-feedback.js). A comment on content becomes a GitHub issue labelled `content-feedback` in gymhub-gyms (its gyms) or here (gymhub/curricula courses, other pages): admins' at once, members' after a cheap-model triage, else held on Admin > Content comments. One open issue per place; later comments join it. Token: `GYMHUB_GITHUB_ISSUES_TOKEN` (`deploy/gcp.sh ai-key github`). Agents: open `content-feedback` issues are content fixes to pick up (claim with `agent:claude`/`agent:codex` + a comment).
- **`gymhub/paperpaths.py`** + **`gymhub/board/papers.py`**: Papers page beyond the hand-written FlashAttention path (`static/papers.js`). An admin pastes arXiv/Hugging Face links (a whole digest works) on Papers; the board fetches the PDF (pypdf, per page), one model call drafts the path, and `verify()` drops every claim whose quote is not word for word on its cited page (and numbers not on that page). Drafts stay private until published; readers use `/api/guest/papers` (cached per instance). Members get any paper on the fly ("Read any paper", `POST /api/papers/read`, status `fresh`, `GYMHUB_PAPER_MEMBER_DRAFTS_PER_DAY`). Agents: `python -m gymhub.paperpaths spec|pages|check|draft` (write a draft yourself from `pages`, verify it with `check`, or post it to `POST /api/admin/papers/submit` where the board re-checks it). `GYMHUB_PAPER_MODEL`, `GYMHUB_PAPER_DRAFTS_PER_DAY`.
- **`gymhub/paperagent.py`** + **`gymhub/board/paper_agent.py`**: Read any arXiv paper with an agent (`#/papers/read/<id>`, `static/paper-agent.js`). A tool loop over the whole paper (page as printed, calculate, another arXiv paper; `llm.converse`) plans a route for the reader's goal, teaches each idea, judges their explanation and answers questions; "Evidence" runs three specialists and an editor, once per paper version (`paper_evidence/`). Code, not the model, checks every quote against its page and every derived number against a calculation. Reading sessions stay in the browser. `GYMHUB_PAPER_AGENT_MODEL`, `GYMHUB_PAPER_AGENT_PER_DAY`. After changing a prompt run `python examples/paper-agent/run.py eval` (real model, `claude` CLI by default).
- **`gymhub/packages.py`**: Gym package format. Validates and packs `gym.json` + exercises. `gymhub/gymversions.py` manages uploaded versions; workers validate each before publishing.
- **`gymhub/routing.py`**: Decides which machines can run which jobs based on `requires` (GPU, nvcc, g++) and gym membership.
- **`gymhub/store.py` collections**: `gyms/`, `problems/`, `progress/`, `jobs/`, `runners/`.

Auth modes (`GYMHUB_AUTH`): `iap` (Identity-Aware Proxy), `app` (in-app Google OAuth), `local` (name and password kept by the board, accounts from invite links; `gymhub-board --lan`), `dev` (no auth, local only).

### `pool/` — Compute pool (independent of gymhub)
Runs containers on machines you register. No imports from gymhub — designed to eventually move to its own repo.
- **`pool/server.py`**: FastAPI server. Pools, roles (admin/member/viewer), quotas, artifact storage. SQLite (`--data`) or Postgres (`--db postgresql://...`).
- **`pool/agent.py`**: Machine-side daemon. Outbound only. Caches chunks of artifacts (content-addressed, 64 MiB each), measures network speed every 6 h. Runs jobs in Docker with dropped capabilities and no network.
- **`pool/scheduler.py`**: Placement: fair-share by GPU-hours, then `--priority`. Checks model fits (full/offload/stage) and optionally network cost (`--flops`/`--dtype`/`--bytes-out`). Prefers machines that already hold the inputs.
- **`pool/artifacts.py`**: Content-addressed chunk store. Manifests + chunks. Deduplication is per-uploader (never reveals what others stored).
- **`pool/migrations.py`**: Numbered schema migrations (SQLite and Postgres), applied at server start and recorded in `schema_version`. Migration 1 is the pre-migration schema. To change the schema, append a migration; never edit a shipped one.
- **`pool/metrics.py`**: Prometheus text for `GET /metrics` (server admin token or `--metrics-token`).
- **`pool/spec.py`**: Job spec normalization and validation. Source of truth for fields, limits, and defaults.
- **`pool/models.py`**: Model metadata (reads HuggingFace safetensors headers for parameter counts, MoE topology, bytes).
- **`pool/peers.py`**: Machine-to-machine traffic. The server is the directory (LAN address + peer port per agent); agents measure links (islands), serve chunks to each other against server-signed tickets, and gang ranks meet through the server's rendezvous (`gang_members` table, `scheduler.rendezvous`).

### Gym package format (`gyms/<id>/`)
```
gym.json             manifest: id, title, runtime (gymkit|gpu_gym), langs, tracks, requires
problems/<slug>/
  problem.json       public: title, difficulty, summary, kind
  PROBLEM.md         public: statement
  HINTS.md           public: progressive hints
  starter/<file>     public: blank solution per language
  solution/<file>    private: reference solution (used to validate the package)
  problem.py         private: grader — defines Problem(params, reference, cases, bench_case, ...)
```

The board and learners receive only the public parts. Machines that grade receive the full package. The GPU gyms are ordinary packages from the gyms repository: `gyms/gpu/` (the CUDA kernels lab) and `gyms/triton/`; any `gpu_gym` package under `gyms/` is graded with `GPU_GYM_ROOT` set to it.

### Key env vars
| Variable | Purpose |
|---|---|
| `GYMHUB_STORE` | `sqlite:<path>` or `firestore:<project>` |
| `GYMHUB_AUTH` | `iap`, `app`, or `dev` |
| `GYMHUB_EXECUTOR` | `pool` (default): other users' code is graded on the compute pool; `local`: never use the pool |
| `GYMHUB_POOLS` | `1`: the board uses the compute pool (pool bridges/dispatchers take jobs, machines can be shared, the Compute page shows the pool). Default: workers only, each grades only its owner's runs (tests turn it on in `tests/conftest.py`; marker `workers_only`) |
| `GYMHUB_TRUST_RUNNER_SANDBOX` | `1`: the board believes a runner's own `sandbox` claim and gives it other users' isolated jobs (default: only the pool isolates; tests turn it on in `tests/conftest.py`) |
| `GYMHUB_TRUST_JOBS` | `1`: a direct-mode runner runs isolated jobs itself, unisolated (local dev and tests only) |
| `GYMHUB_LOG_FORMAT` | `json` (Cloud Logging lines; the default when `K_SERVICE` is set on Cloud Run) or `plain` |
| `GYMHUB_UI_CHECKS` | `required`: fail (not skip) the headless-browser page checks when Playwright is missing (CI) |
| `GYMKIT_PROGRESS_FILE` | Override progress.json location (board uses scratch copies) |
| `POOL_TEST_POSTGRES` | Postgres DSN for pool integration tests |
