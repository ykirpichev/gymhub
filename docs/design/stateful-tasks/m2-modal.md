# M2 on Modal Sandboxes: remote sessions and verification

Status: **draft for Yury**, 6 Dec 2026; measured 7 Dec 2026 (see "Measured"). Yury chose Modal for M2 ("best option I have today") and has
sponsored Modal credits for a couple of months. This replaces ADR D3 (Cloud Run relay). D1 stays as
it is for local and self-hosted boards. Nothing here changes prod. Everything runs on staging first.

## Summary

- Each **remote session** is one Modal Sandbox started from the task's image (pinned by digest, D4).
  The participant gets a browser terminal (xterm.js) on a terminal server inside the sandbox, reached
  through a Modal tunnel. No terminal bytes pass through the board or Firestore.
- **Submit** = the controller tars the workspace out of the sandbox, normalizes it with today's
  `snapshot.py`, and stores it exactly as M1's local submit does. Then the sandbox is terminated.
- **Verification** runs in a *fresh* sandbox from the same image digest with `block_network=True`.
  The tests are written in only then, and the same harness/driver pattern (threat T3) applies.
  This makes Modal an elastic **task host**, so staging no longer needs the Spark to be up.
- **GPU** is the same API with `gpu="L4"` (default, about $0.74/h). It is opt-in per competition
  under a "sponsored" budget class with its own cap.
- **Spend** is bounded in five places: a server-side hard timeout per sandbox, low CPU and memory
  *requests* with higher limits, global and per-user concurrency caps, a new daily `$` fuse in
  `guard.py`, and a nightly reaper.

## Will it be fast enough?

What has to feel fast, and the target for each:

| Moment | Target | Expected on Modal | Basis |
|---|---|---|---|
| Click "Start" → terminal prompt, image already cached | < 5 s | about 1–3 s | Modal advertises sub-second sandbox starts for custom images. Add the board → controller hop (~0.3–1.5 s if the controller is cold). |
| Same, first use of a new task image | < 60 s | tens of seconds (depends on size) | First pull from GHCR. Avoided by **pre-warming**: CI starts one sandbox per new task version. |
| Keystroke echo | p95 < 150 ms | about network RTT to a US region + a few ms | Bytes go browser ↔ Modal edge ↔ sandbox. From Europe this is like SSH to the US: usable. |
| Submit → result | < 60 s | 2–5 s + the task's own test time | Tar out, start a fresh sandbox, run tests. |

### Measured (7 Dec 2026, from GitHub Actions in the US, Modal 1.7.0, 0.5 core / 1 GiB)

| What | Result |
|---|---|
| Start, cached image (sandbox runs its first command) | p50 0.4–0.5 s, p95 0.6–0.9 s (3 runs) |
| Start, image never built before | 3.0 s (`python:3.12-slim` + one layer) |
| Start from a session's `snapshot_filesystem` image | 0.6 s (snapshot itself 0.8 s) |
| Keystroke echo through a running process | p50 48 ms, p95 49–64 ms |
| HTTP through a connect-token URL / plain tunnel | p50 107 ms, p95 144–147 ms; no token: 401 |
| Workspace tar out (200 files) | 0.3 s |
| Fresh `block_network` verifier: write tar, check, reward read back | 1.8–2.4 s; outbound really blocked |
| L4 GPU sandbox start (to `nvidia-smi` answering) | 1.5–2.0 s |
| Failed check → sandbox gone | **30 s** with a bare `sleep` as PID 1; **0.4 s** with a main process that exits on SIGTERM |
| Tunnel after `terminate` | closed |

**Verdict: fast enough.** Every row beats its target. Two findings change the design:

- **PID 1 must exit on SIGTERM.** A process that ignores SIGTERM (a bare `sleep` as PID 1) makes Modal
  wait out a 30 s grace period on every `terminate`, billed. Every GymHub sandbox runs
  `sh -c "trap 'exit 0' TERM; while :; do sleep 1; done"` (or the terminal server, which exits on
  SIGTERM) as its main process. That makes fail-fast real: 0.4 s.
- **`block_network=True` refuses open ports.** A session with a terminal port uses
  `outbound_cidr_allowlist=["127.0.0.1/32"]` instead: inbound through the tunnel works and outbound is
  blocked (checked). DNS lookups still resolve, so DNS is a possible leak channel. That's acceptable for
  practice; for scored competitions, a resolver-less image or Modal's outbound policy is a follow-up. The
  verifier has no ports, so it keeps `block_network=True`.

### Spike (`examples/modal-spike/spike.py`)

The spike starts about 10 small sandboxes (0.5 core, 1 GiB, 10 min hard timeout, all terminated at
the end). That is about 10 sandbox-minutes, under $0.05. It reports:

- start time for an uncached image, a cached one (p50/p95) and a session snapshot
- `exec` round trip and keystroke echo through a running process (p50/p95)
- HTTP round trip through a connect-token URL and through a plain tunnel URL
- whether a URL refuses requests without the token
- workspace tar-out time and size, and `snapshot_filesystem` time
- a fresh `block_network` verifier: reward read back, outbound network really blocked
- whether `block_network=True` still allows *inbound* tunnel traffic. This decides how a
  no-network task gets its terminal. If it doesn't, the fallback is an empty outbound allowlist.

It runs in two places:

- **GitHub Actions**: the `Modal spike` workflow runs on pushes to `claude/**` branches that touch
  the spike, or by hand. It needs the repository secrets `MODAL_TOKEN_ID` and `MODAL_TOKEN_SECRET`,
  and skips without them. It measures from a US datacenter.
- **Yury's Mac** (optional, gives the real latency from where people sit):
  `pip install modal && modal setup && python examples/modal-spike/spike.py`

Pass mark: cached start p95 < 5 s, keystroke p95 < 150 ms from the Mac, verifier < 10 s for the
spike task. If the starts miss, the fallback is a small warm pool (`min` 1 idle sandbox per hot task
image). That idle sandbox costs about $0.06/h at the floor request, so the pool would be used only
during competitions.

## Architecture

```
browser ──HTTPS──▶ board (Cloud Run)                 ── no Modal token here
   │                 │  POST /api/env/sessions {mode: remote}
   │                 │  HMAC-signed call
   │                 ▼
   │          gymhub-sessions controller (Modal app, scales to 0) ── holds the Modal token
   │                 │ Sandbox.create(image=ghcr…@sha256, timeout, cpu, memory, tags)
   │                 ▼
   └──wss (tunnel, secret path)──▶ session sandbox: ttyd ─ bash in /app
                                     │ submit: tar /app → controller → normalize → board
                     verifier sandbox (fresh, block_network) ◀─ tests written in at verify time
                     result → board /v1/worker/jobs/{id}/complete (worker token, lease fenced)
```

**Why a controller on Modal, not the Modal SDK inside the board:**

- The Modal token never sits in the public board's environment.
- The board image stays small: one signed HTTPS call, not grpc/protobuf.
- Verification jobs reuse the existing queue unchanged. The controller is a registered **task host
  worker** (owned by the admin) that leases `verify_env` jobs over `/v1/worker`, like the Spark
  would. The board wakes it with a signed call when it queues one. It drains the queue and exits.
  So `jobqueue.lease`/`complete`, lease fencing, "first finished result stands" and
  `service.finish` stay exactly as M1 built them.

**Terminal.** A pinned static `ttyd` (MIT, about 1 MB, checked by SHA-256) is added as one layer on
top of the task image by the controller (`Image.from_registry(digest).run_commands(...)`). It listens
on 7681 with `--base-path /<128-bit random>`, exposed with `encrypted_ports=[7681]`. The board hands
the browser `wss://<tunnel-host>/<secret>/ws` only after checking the session owner. A browser
WebSocket can't send an `Authorization` header, so the tunnel plus secret path is the browser path.
Connect tokens (header auth) are used for the CLI (`gymhub task shell --remote`) and any agent
harness. The spike checks both paths.

**State machine (D6) mapping, no new states:**

| Step | Session state |
|---|---|
| Board accepts the request | `queued` |
| Controller calls `Sandbox.create` | `provisioning` (`lease_id` = sandbox id, fences late callbacks) |
| First command OK and tunnel up | `ready` |
| First terminal connect | `running` |
| Submit | `submitted` (tar stored, sandbox terminated) |
| Verifier leases the job | `verifying` |
| Verifier finishes | `completed` |

- Modal errors and timeouts while provisioning go to `failed` with `fault=infra`, which never counts
  as a zero.
- Hard timeout without a submit goes to `expired`.
- Reconnecting re-issues the URL. It never restarts the clock.

**Adapter (D7).** A new `ModalAdapter` implements `start / connect / snapshot / verify / cancel /
cleanup` by calling the controller. The `docker.py` adapter stays for task hosts and local
practice, and both share `snapshot.normalize` and the harness.

**What stays from M1:**

- the importer and package kind
- task images built by CI and pinned by digest (Modal pulls them; GHCR packages must be public, or
  Modal gets a registry secret)
- snapshot normalization
- the verifier harness
- the sessions/submissions/results store and the routes
- CLI local mode
- the Spark task host (now optional)

## Cost

Modal prices (Dec 2026, sandbox rates):

| Resource | Price |
|---|---|
| CPU | $0.0000394 per core-second, about $0.142 per core-hour (1 core = 2 vCPU) |
| Memory | $0.0000067 per GiB-second, about $0.024 per GiB-hour |

Billing is max(request, actual), so sessions *request* little and *limit* high. Typing in a shell is
mostly idle.

| Item | Request / limit | Per hour | Per 45-min session |
|---|---|---|---|
| CPU session (pilot default) | 0.25 / 1 core, 1 / 4 GiB | $0.06 floor, $0.24 at full use | $0.045 – $0.18 |
| Verifier run (about 30 s) | 1 core, 2 GiB | | about $0.002 |
| GPU session, L4 (default) | L4 + 1 core, 4 GiB | about $0.74 GPU + $0.24 ≈ $1.00 | about $0.75 |
| GPU session, T4 (cheapest) | T4 + 1 core, 4 GiB | about $0.54 + $0.24 ≈ $0.78 | about $0.59 |
| Controller | scales to 0 | cents per month | |

At 1,000 CPU sessions a month, the bill is about $45–180, inside the sponsored credits. It is also
inside the $100/month cap once the credits end, if the daily fuse below is set to about $3.

GPU sessions are invited/sponsored only (budget class `gpu-sponsored`) and have their own fuse.
Batch GPU grading on Modal (L4, under a minute per submission) would let the native GPU gym grade
without anyone's own GPU. That is a later step, but the same controller does it.

## Spend controls

The goal is that credits cannot be burned by a bug or an attacker.

1. **Hard timeout on Modal's side.** Each sandbox is created with `timeout` = session wall time
   (45 min) + 2 min, and `idle_timeout` = 5 min. An orphan is killed by Modal even if the board and
   the controller are both down.
2. **Concurrency caps** (board, in the session transaction): 1 remote session per user,
   `GYMHUB_REMOTE_SESSIONS_MAX` global (staging 3, prod 10), and remote minutes per user per day
   (default 90).
3. **Daily `$` fuse** in `guard.py`, next to reads/writes/egress:
   - Counter `modal_usd` = request × duration × price. It is charged at session start for the full
     timeout (worst case) and refunded at close.
   - `GYMHUB_DAILY_MODAL_USD` defaults to $2 on staging and $5 on prod.
   - When it trips, new remote sessions and GPU sessions get "remote sessions are resting until
     00:00 UTC" and local sessions still work. Running sessions finish (they are bounded by item 1).
   - Admin > Daily limits shows it and can resume it. `gcp.sh guard` also calls the controller's
     `terminate-all`.
4. **Reaper.** Every 10 minutes the controller lists sandboxes by tag (`Sandbox.list`) and kills any
   that no live session owns.
5. **Modal side.** Separate Modal environments `staging` and `prod`, and a workspace spending limit
   in Modal's settings if the sponsored plan offers one.

## Fail fast: invalid code is killed within seconds

Yury's rule: buggy or invalid code must not waste time or money. A container that has nothing
useful left to do is terminated within seconds, not at its timeout.

1. **Cheapest check first, outside any paid sandbox.** On submit, the controller checks the
   normalized tar before starting a verifier:
   - size and file limits
   - an unchanged starter (no edits → reject, no sandbox)
   - for tasks that declare it, a syntax/compile step (`python -m py_compile`, `bash -n`, `g++
     -fsyntax-only`, `nvcc -c` for CUDA)

   The compile step runs in a small CPU sandbox (0.25 core) with a 20 s limit.
2. **GPU only after CPU passes.** A GPU verifier (L4) is started only if the CPU pre-check passed.
   Code that doesn't compile never touches a GPU.
3. **Stop at the first failure.**
   - The harness runs tests in order (cheap and small first) and stops at the first failing or
     crashing test (`pytest -x`, and the same for the gymkit runner).
   - The harness writes the reward and exits, and the controller terminates the sandbox as soon as
     `exec` returns, in a `finally`. It never waits for the timeout.
4. **Tight limits on every test.**
   - Per-test timeout: `[verifier] timeout_sec`, defaulting to 3× the reference solution's time,
     with a floor of 2 s and a cap of 60 s CPU / 30 s GPU.
   - The driver also runs under `ulimit -t` (CPU seconds), a memory limit and a 1 MiB output cap,
     so an infinite loop, a fork bomb or log spam ends in seconds.
   - Whole verifier sandbox: hard `timeout` = sum of the test limits + 15 s (at most 3 min).
5. **Sessions.**
   - `idle_timeout` 5 min: no keystrokes and no running command means terminated. A warning is
     shown at 4 min.
   - If the terminal server or the shell dies, the sandbox is terminated at once.
   - Hard wall clock 45 min, enforced by Modal itself.
6. **Infra vs user.** A kill for a user error (compile error, timeout, crash, failing test) is a
   normal `failed` result with the reason shown. A Modal/infra error is `fault=infra` and is never
   scored.

The spike checks how fast this is: time from a failing command to sandbox gone, which should be
under 2 s.

## Security model

| Threat | Control |
|---|---|
| Escape to host / other tenants | Modal runs sandboxes under gVisor. One sandbox per session, never reused. |
| Participant reaches the internet or private networks | Sessions: `outbound_cidr_allowlist=["127.0.0.1/32"]` (measured: outbound blocked, the terminal port works; DNS still resolves). Verifier: `block_network=True`. Modal drops private ranges by default. |
| Someone else attaches to my terminal | Tunnel host + 128-bit secret path, given only to the session owner over the authenticated board. Lifetime is one session. Connect tokens carry `user_metadata` (session id) for the CLI. |
| Secrets leak into the sandbox | No secrets, volumes or OIDC token in session sandboxes. The Modal token lives only in the controller. The controller ↔ board path uses HMAC + a worker token, and both rotate. |
| Forged reward (T3) | Verification in a fresh sandbox, tests written in after the workspace, root harness never imports `/app`, driver as uid 65534. Unchanged from M0. |
| Tampered workspace between submit and verify | The snapshot's SHA-256 is recorded at submit. The verifier checks it (as `taskhost.verify_job` does). |
| Credit burn (DoS) | The spend controls above. Sign-up waitlist and per-caller limits already exist. |
| Image tampering | Images by digest only, built by CI (D4). The controller refuses tags. |

**Open security questions for the spike:**

- Does a tunnel URL stay reachable after `terminate`? It should not.
- Does `block_network` cover IPv6 and DNS?

## Plan (each a small PR, staging first, merge only on Yury's OK)

1. **S0 spike** (this change): script + workflow. Needs the Modal token as GitHub secrets.
2. **S1 verifier on Modal**: controller app (verify only), `ModalAdapter.verify`, CI pre-warm of
   task images, staging uses it instead of the Spark task host.
3. **S2 remote sessions** (built, `gymhub/envtasks/remote.py`): see "Browser workspaces as built" below.
   Still to do: a `modal_usd` fuse from Modal's billing, and DNS (still resolves inside).
4. **S3**: the rest of M2 as in the RFC: rosters, agent tokens (connect tokens), weekly standings.
5. **S4 GPU, sponsored**: `gpu="L4"` sessions for invited competitions, then batch GPU-gym grading.

## Browser workspaces as built (S2)

- The board never calls Modal. Start, Submit and Give up are jobs (`session_start`, `session_snapshot`,
  `session_stop`) that only an admin's host that says `remote_sessions` leases: the Modal task host,
  which says it only when it has ttyd (pinned 1.7.7 static binary, checked against the release's
  SHA256SUMS when its image is built).
- `session_start`: a sandbox from the task's pinned image whose PID 1 waits for the host to copy ttyd
  in, then becomes `ttyd -W -b /<128-bit secret> -w /app bash -l`; port 7681 through an encrypted
  tunnel; `outbound_policy` that blocks every route (block_network refuses open ports); `timeout` =
  wall clock + 30 s; `idle_timeout` = 300 s (Modal counts an open tunnel connection as activity, so
  it ends 5 minutes after the last terminal closes). The host checks the page answers before it
  reports `{sandbox_id, terminal_url}`; the session is ready and its clock starts then.
- The link is shown only to the session's roster, only while it is open. The task page frames it,
  with "open in a new tab".
- `session_snapshot`: tar of the workdir (16 MiB at most; over that the workspace lives on and the
  page says so), uploaded to `/v1/worker/jobs/{id}/workspace` (lease holder only), stored and
  verified exactly as an uploaded snapshot; then the sandbox is terminated.
- Each drain checks the sandboxes it started (Modal Dict `<app>-live`) and reports any that ended by
  themselves (`/v1/worker/sessions/{id}/ended`): the session expires with the reason.
- Waking: the host's heartbeat carries a wake link (a Modal web endpoint with a key); the board pings
  it whenever it queues a session step or a verification, again (at most every 30 s) when someone looks
  at a session still waiting for the host, and from the admin's **Wake the task host** button. The host
  has **no schedule** (Yury, 2026-12-07): nothing runs and nothing is billed while nobody uses tasks.
  Only an admin's machine may report `remote_sessions` or a wake link.
- Limits: 2 open sessions per person (as before), 10 remote sessions per person per day, 100 per
  board per day (`GYMHUB_REMOTE_SESSIONS_PER_DAY`, `GYMHUB_REMOTE_SESSIONS_BOARD_PER_DAY`); a start no
  host takes within 3 minutes fails as ours, not the participant's.
- Real Modal check: `examples/modal-spike/session_check.py` (the "Modal spike" workflow).

## Asks for Yury

1. In Modal, create a token (preferably in a workspace or environment just for GymHub). Add it in
   GitHub as repository secrets `MODAL_TOKEN_ID` and `MODAL_TOKEN_SECRET` on `ykirpichev/gymhub`
   (Settings → Secrets and variables → Actions). Please don't paste it in chat. The spike then runs
   on its own.
2. Optional: set a spending limit on that Modal workspace, and run the spike once on your Mac for
   real latency from where you are.

## VS Code in browser workspaces (Dec 9)

`gymhub/envtasks/ide.py`. Each workspace also gets VS Code (code-server 4.149.1, MIT) with the Python
extension + basedpyright, rust-analyzer and clangd + its extension, all from one Modal image built once
per host deploy (`ide.warm` in the drain; about 50 s the first time after a change of pins, cached after)
and mounted at `/opt/ide` with `Sandbox.mount_image` after start. It works with any glibc task image and
needs nothing installed at runtime. A node proxy (code-server's own node) serves port 7682 under a secret
path; code-server listens on 127.0.0.1. Memory goes from the task's figure to at least 2 GiB (about
$0.19/h a workspace instead of $0.17 at Modal's sandbox prices). If the editor image or code-server fails,
the session still starts with the terminal alone (`ide_url` ""). `GYMHUB_IDE=0` turns it off.
Checked end to end on real Modal by the "Modal IDE check" workflow (`examples/modal-spike/ide_check.py`).
