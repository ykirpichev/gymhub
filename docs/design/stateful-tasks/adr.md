# ADR 001: Stateful environment tasks (terminal and repository tasks)

Status: **proposed** (M0, 6 Dec 2026). Decisions marked **[Yury]** need approval before M1 merges.
Context: RFC 001 "GymHub engineering implementation plan" (5 Dec 2026); audit in [audit.md](audit.md);
threats in [threat-model.md](threat-model.md); the Harbor spike in [harbor-spike.md](harbor-spike.md).
Code: `gymhub/envtasks/` (contracts, states, adapter interface, snapshots, Harbor layout), off unless
`GYMHUB_ENV_TASKS=1`, and imported by nothing else yet.

## Context

GymHub grades code by running a grader against a submitted file, in a batch job, on a Docker worker
that grades only its owner's runs (workers only since 2026-11-29; the pool is off). RFC 001 adds tasks
whose state is a whole machine: a repository to fix, a service to debug, a terminal to work in. The
learner (or an agent, or a team) works in an environment, submits a snapshot, and a verifier scores it.

Constraints: Harbor-compatible, not Harbor-dependent; no new scheduler, database or framework; under
$100/month extra; no GPU purchases; workers stay Docker containers; no Docker socket in participant
containers; every existing GPU, course, CLI and board feature unchanged.

## Decisions

### D1. Where sessions and verification run (**approved by Yury, 6 Dec 2026: option A**)

| Option | Cost | Isolation | Work | Verdict |
|---|---|---|---|---|
| **A. Local-first sessions + verification on a trusted Docker worker in an opt-in "task host" mode** | $0 extra (Yury's Spark/Jetson; learners' own Docker) | Hardened sibling containers (below); trusted pilot only | Small: reuse jobs/ for verify; a CLI for local sessions | **Recommended for M1** |
| B. Re-enable `pool/` for sessions | $0 | Same Docker hardening | Large: pool jobs have no interactive I/O; protocol change; reverses the workers-only decision | Not now |
| C. Hosted sandbox provider (E2B, Modal, Daytona; Harbor supports them) | Per-minute; ~$0.05-0.10 per 45-min session, more with idle | microVM / gVisor | Medium | Later, for public untrusted sessions, behind the adapter |
| D. Cloud Run Jobs as the verifier | ~$0.001 per 1-min verify; first ~4,000 vCPU-min/month free | gVisor, no host to trust | Medium: images in Artifact Registry, no-egress VPC | Spike in M2 for verified scores without volunteer hosts |

The recommendation, concretely:

- **M1: sessions run on the participant's own machine.** `gymhub task start <task>` pulls the task's
  public image (pinned by digest), starts it with the hardening below, and opens a shell; `gymhub task
  submit` snapshots the workspace (`docker cp`, made by the daemon, not the participant's tools),
  uploads it, and the board queues a verification job. Agents use the same CLI/API. No board cost
  while people work, no relay, nothing to abuse on our machines. Such a session's *workspace* is
  self-hosted; its *verification* is still ours.
- **Verification is a batch job** (`jobs/`, action `verify_env`) leased by a worker in **task-host
  mode**: the worker container gets access to the host's Docker engine (the socket, opt-in, owner's
  own machine) and starts **sibling** containers for the verifier. The participant's snapshot only
  ever runs inside those sibling containers, which never get the socket. Only admin-owned task hosts
  produce `trusted_worker` results (the rule `leaderboard.trusted` already applies).
- **M2: remote sessions** run on the same task hosts as long-lived sibling containers, with a terminal
  relayed by the board (D3). Only for invited users.
- Public untrusted execution waits for option C or D plus the threat-model gate (no public sessions on
  ordinary Docker).

Hardening of every participant and verifier container (spike: `examples/harbor-spike/spike.py`):
`--network none`, `--cap-drop ALL` (the verifier adds back only SETUID/SETGID/CHOWN/FOWNER to drop
participant code to uid 65534), `--security-opt no-new-privileges`, `--pids-limit 256`, `--cpus`,
`--memory`, a label per session for cleanup, `--runtime runsc` where gVisor is installed, no host
mounts (files go in and out with `docker cp`), no socket, no credentials in the environment.

### D2. Harbor: compatible, not a dependency **[Yury]**

- GymHub reads Harbor's task layout (`task.toml` schema 1.4, `instruction.md`, `environment/`,
  `tests/test.sh`, `solution/solve.sh`) and its reward files (`/logs/verifier/reward.json` or
  `reward.txt`) itself: `gymhub/envtasks/harbor.py`, ~150 lines, standard library.
- Harbor (pinned `0.28.0`) is a **dev/CI tool** only: `harbor lint` and `harbor run -a oracle` / `-a nop`
  as a conformance check that our tasks also work in Harbor. It is not in the board, runner or worker
  images (Python >= 3.12, 119 dependencies; the L4T worker has Python 3.10).
- GymHub accepts a subset of Harbor (enforced by `harbor.validate`): `environment_mode = "separate"`
  (tests never enter the participant's container), `network_mode = "no-network"`, `artifacts` naming
  the workspace, single-step, no GPUs (native `gpu_gym` keeps GPU grading), no symlinks. GymHub ranks
  only the `"reward"` key (Harbor treats every key as a reward), and requires 0 <= reward <= 1.
- **Authoring rule** (threat T3): a scored task's tests must not import participant code into the
  process that writes the reward. The spike task shows the pattern: a root harness that never imports
  `/app`, and a driver run as uid 65534 that cannot read `/tests` or write `/logs/verifier`.

### D3. Terminal relay for remote sessions (M2) (**superseded 6 Dec 2026: Yury chose Modal Sandboxes, see [m2-modal.md](m2-modal.md)**)

The board runs on Cloud Run with several instances; a browser and a worker may land on different
instances, and terminal bytes must not go through Firestore. Proposed: a separate Cloud Run service
`gymhub-relay` with `max-instances=1`, WebSockets, both ends authenticated by short-lived tokens the
board mints per session; the worker connects outbound. Cost ceiling: one instance at 1 vCPU active
all month is about $62 (request-based billing, $0.000024/vCPU-s, us-central1, less the free tier),
idle costs nothing; sessions are capped at 45 min, the Cloud Run request limit is 60 min. If M1's
local sessions are enough for the pilot, D3 slips to M3.

### D4. Task images are built by trusted CI, pinned by digest

`gymhub-gyms` CI builds each task's `environment/` for amd64 and arm64 (Spark and Jetson are arm64),
pushes to GHCR, and the task version records `image@sha256:...`. Workers never build a Dockerfile
from a task or an upload. Uploaded environment tasks are out of scope until a review step exists.

A task whose base image exists for one architecture only (the Terminal-Bench 2 tasks: amd64) sets
`env.requires.arch` (`amd64` or `arm64`) in `problem.json`; CI builds only that platform. Every job of
such a task (workspace start, save, verification, re-verification, team merge check) carries
`requires.arch`, and `routing.unmet` gives it only to a machine that reports that architecture
(`x86_64`/`amd64`, `aarch64`/`arm64`). A machine that reports no architecture, or an architecture value
nobody can read, gets none of them. Tasks that name no architecture are unchanged.

### D5. Contracts and storage (this PR)

Versioned documents, `schema: 1`, additive; readers refuse newer versions (`contracts.py`):

| Document | Collection | Key points |
|---|---|---|
| TaskVersion | `task_versions/{gym}__{task}__{digest16}` | immutable; image and verifier by digest; `verifier_ref` private |
| Entrant | `entrants/{id}` | members `{kind: human|agent, id, model, harness, declared}`; the view (human, agent, human+agent, human-team, agent-team, hybrid-team) is derived, not stored |
| Session | `sessions/{id}` | roster snapshot frozen at start; `lease_id` fences the worker; `started_at` set once; `fault` user/infra |
| Submission | `submissions/{sha256(session, idempotency key)}` | the same key never creates a second submission; snapshot hash is the identity |
| Result | `results/{submission_id}` | `reward` is null for any error; `tier` self_reported or trusted_worker; only trusted, finished results rank |
| Competition | `competitions/{id}` | task versions, UTC window, attempt limit, budget class, ranking rule version |

Native exercises get a TaskVersion only as a view (`native_task_version`), never stored; nothing about
`gyms/`, `problems/`, `jobs/`, `progress/` or `leaderboard/` changes. SQLite and Firestore behave the
same: the store has `claim` (compare-and-set) and `transact` (transaction) on both.

### D6. Session lifecycle

```
queued ─▶ provisioning ─▶ ready ─▶ running ─▶ submitted ─▶ verifying ─▶ completed
   └──────────┴──────────────┴────────┴───────────┴─────────────┴──▶ failed | expired | cancelled
                                                    verifying ─▶ submitted   (verifier lease lost)
```

`gymhub/envtasks/states.py`: every transition names who may cause it (worker with the current lease,
entrant, board sweep, admin), is idempotent, and is recorded in `history`. Reconnecting is not a
transition and never restarts the clock. The workspace is frozen at `submitted`; verification uses the
stored snapshot in a fresh container, so a lost verifier re-verifies the same bytes. `failed` carries
`fault = user | infra`; an infra failure or verifier error is never a zero. A submitted session never
expires. Pilot defaults: 2 vCPU, 4 GiB, 10 GiB disk, 45 min wall, 5 min idle, 2 concurrent sessions
per user.

### D7. Adapter interface

`validate, requirements, start, connect, snapshot, verify, cancel, cleanup` (`adapter.py`). Runtimes
declare capabilities: native `gymkit`/`gpu_gym` are batch only and keep today's code path; `harbor`
adds the session operations. Unsupported operations and full capacity are explicit errors
(`Unsupported`, `NoCapacity`), shown to the user as such.

### D8. API (M1 local, M2 remote), all behind `GYMHUB_ENV_TASKS=1`

`POST /api/env/sessions` (create; local or remote), `GET /api/env/sessions/{id}`,
`POST /api/env/sessions/{id}/submit` (snapshot upload, `Idempotency-Key` header),
`POST /api/env/sessions/{id}/cancel`, `GET /api/env/results/{submission}`,
`GET /api/env/competitions/{id}/standings?view=...`, and in M2
`POST /api/env/sessions/{id}/terminal` (a relay token). The browser never receives `verifier_ref`,
tests, solutions or pool/worker tokens.

## Consequences

- Nothing changes for existing users until the flag is on; the compatibility tests in
  `tests/test_envtasks.py` pin that (runtimes, routing of old documents, no imports of the new code).
- Verified scores need a task host with Docker access. Yury's Spark is the first one.
- Local sessions cannot prove how the work was done; RFC 001 already treats remote events as honour
  system unless supervised, and verified execution only proves that the snapshot passes.

## Proposed M1 sequence (local vertical slice), each a small PR

1. **Contracts** (this PR): ADR, threat model, spike, `gymhub/envtasks/`, compatibility tests.
2. **Importer + package kind**: a `harbor` runtime gym in `gymhub-gyms` (one folder per task in Harbor
   layout), `packages.validate` and `pack` accept it only with the flag; public/private split
   (`instruction.md`, image digest public; `tests/`, `solution/` private); `harbor.validate` in CI;
   starter fails, reference passes, one plausible wrong answer fails.
3. **Task images in CI** (gymhub-gyms): multi-arch build, push to GHCR, write digests into the package.
4. **Verifier on a task host**: worker flag `--task-host` (Docker socket opt-in), `verify_env` jobs,
   hardened sibling containers, normalized `results/`, cleanup by label on start and on cancel.
5. **Board API + CLI for local sessions**: create/poll/submit/cancel, idempotent submit, snapshot to
   blobs, quotas in `guard.py`; `gymhub task start|submit|status` in the CLI.
6. **Board page**: a task page (instructions, "Start locally" command, submit status, result),
   feature-flagged; then two pilot tasks (one terminal, one repository bug fix), end to end on staging.

M2 then adds remote sessions (D3), rosters and the six views, agent tokens and weekly standings.
