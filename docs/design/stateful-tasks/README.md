# Stateful environment tasks (RFC 001)

Terminal and repository tasks in Harbor's layout: start an environment, work, submit a snapshot, get an
objective score; humans, agents and teams on the same tasks and standings. Off unless `GYMHUB_ENV_TASKS=1`.

- [audit.md](audit.md): what exists on `main` (367f5e9) and what the RFC reuses
- [adr.md](adr.md): decisions (where sessions run, Harbor, contracts, lifecycle, API) and the M1 sequence
- [threat-model.md](threat-model.md): assets, actors, threats T1-T19, gates
- [harbor-spike.md](harbor-spike.md): Harbor 0.28.0 pinned; one CPU task end to end
- [agent-api.md](agent-api.md): M2 teams (entrants of people and agents, the six views), invites, agent tokens and the agent API
- [m2-modal.md](m2-modal.md): M2 on Modal Sandboxes (remote sessions, verifier, spend caps, fail fast); spike in `examples/modal-spike/`
- [agent-leaderboard.md](agent-leaderboard.md): the open agent leaderboard: setups (harness + model) by pass rate over every scored attempt, trust labels, fair-play rules, open data

- [../rfc-002-teams-and-swarms.md](../rfc-002-teams-and-swarms.md): RFC 002, milestone M2.5 (team tasks,
  roles, merge queue, swarm budget, skill profile)

## Milestones

| Milestone | What | Status |
|---|---|---|
| M0 discovery | audit, ADR, threat model, Harbor spike | done (#36) |
| M1 local vertical slice | import, local sessions, snapshot, verifier, results; pilot `terminal` gym | done (#38) |
| M2 invited competition | Modal remote sessions and verification, rosters and six views, agent API, weekly challenge | finishing: one real human session and one real agent run on staging still to do |
| **M2.5 teams and swarms** | RFC 002: multi-part team tasks with per-part scores; lead/worker/reviewer roles; per-member Modal sandboxes on branches with a merge queue and a live team score; swarm budget and cost in the score; coordination, judgment and cost metrics and the skill profile | designed ([RFC 002](../rfc-002-teams-and-swarms.md)); step 1 in progress |
| M3 pilot | 10 tasks plus the 2 team tasks, weekly solo and team challenges, hints, analytics, security review, budget controls; invite 10–20 engineers | next |
| M4 validation | returning use, willingness to pay, team participation, cost per point; continue or pivot | |

Code: `gymhub/envtasks/` (contracts, states, adapter, snapshot, harbor), `examples/harbor-spike/`,
`tests/test_envtasks.py`.

## Writing an environment task (M1)

A gym of environment tasks is a package with `"runtime": "harbor"` whose exercises are `"kind": "env"`.
Each exercise keeps a Harbor task (layout: [harbor-spike.md](harbor-spike.md)) under `task/`:

```bash
python -m gymhub.envtasks import path/to/harbor-task gyms/<gym> <slug> --title "..." --difficulty easy --minutes 20
python -m gymhub.packages validate gyms/<gym>          # static checks (GymHub's Harbor subset, image pinned)
python -m gymhub.envtasks check gyms/<gym>/problems/<slug>   # Docker: starter fails, reference passes,
                                                              # every wrong/*.sh fails
```

`problem.json` gets a public `env` block (requirements, limits, workdir, image, source). `task/` is
private, like any grader. Add at least one plausible wrong answer as `wrong/<name>.sh`, a script that
runs in the workspace. Such gyms validate, but `packages.discover()` leaves them out unless asked
(`include_env=True`), so runners, courses and hosted boards don't see them until verification and the
board routes ship.

## Running a task host (M1)

A task host is an ordinary Docker worker started with two more flags: the host's Docker socket and
`GYMHUB_TASK_HOST=1`. It then also verifies environment-task snapshots (`verify_env` jobs) in sibling
containers that get no socket, no network and no capabilities beyond dropping to uid 65534
(`gymhub/envtasks/docker.py`). An admin's task host verifies anyone's submissions (trusted results);
a member's own task host verifies only their own (self-reported).

```bash
docker run -d --name gymhub-worker --restart unless-stopped \
  -v gymhub-worker:/state -e GYMHUB_API=... -e GYMHUB_CODE=... \
  -v /var/run/docker.sock:/var/run/docker.sock --group-add "$(stat -c %g /var/run/docker.sock)" \
  -e GYMHUB_TASK_HOST=1 ghcr.io/ykirpichev/gymhub/worker:cpu
```

The socket makes the worker container root-equivalent on its host (threat T7): use it only on a
machine you own and trust. Add `-e GYMHUB_ENV_RUNTIME=runsc` where gVisor is installed. Task hosts
need Python 3.11+ in the worker image (the cpu and cuda images; not l4t-r36).

## Practising locally (M1, board with `GYMHUB_ENV_TASKS=1`)

```bash
python -m gymhub.cli login --board https://<board> --token gp_...
python -m gymhub.cli task list
python -m gymhub.cli task start terminal/log_report --shell       # a hardened container in your Docker
python -m gymhub.cli task submit <session>                         # freeze, upload, wait for the verdict
python -m gymhub.cli task snapshot <session> -o work.tar           # or upload the file on the task page
```

The board publishes env gyms from the deploy's packed bundles (`<GYMHUB_COURSES_DIR>/env/`, written by
`python -m gymhub.courses pack`) at start, as immutable `task_versions/` (public parts only). A
session is created ready with a 45-minute clock (the task's `[agent] timeout_sec`), at most two open
at once; one snapshot per session (16 MiB at most), submitted with an `Idempotency-Key`. A task host
whose copy of the task differs from the published digest refuses the job (infra error, not scored).

On a board behind a sign-in proxy (staging's IAP) the CLI can't reach the board: open **Tasks** in the
board's menu, start the session on the task page, and it shows the command that starts the workspace
for that session (`task start <gym>/<slug> --session <id> --image <pinned image>`, no board call). Then
`task snapshot <id> -o work.tar` and upload the file on the same page; it shows the verdict.

## Staging (M1 preview)

`deploy/gcp.sh` deploys staging with `GYMHUB_ENV_TASKS=1` (`STAGING_ENV_TASKS=0` turns it off);
production runs it as a pilot by default (`PRODUCTION_ENV_TASKS=pilot`: admins and invited pilot members
only; `1` for every member, `0` off; [pilot.md](pilot.md)). The pilot gym is `terminal` in gymhub-gyms
(`log_report`, `fix_rate_limiter`); its images are built for amd64 and arm64 by that repository's
**Task images** workflow and pinned by digest. Verification needs a task host the staging admin owns
(the Spark's staging worker with the two flags above) until M2 verifies on Modal ([m2-modal.md](m2-modal.md)).

## Weekly challenge and leaderboard (M2)

`#/challenge` on a board with `GYMHUB_ENV_TASKS=1` (linked from **Tasks**). Code:
`gymhub/envtasks/competitions.py`, `competition_routes.py`; tests `tests/test_envtasks_competitions.py`.

- **A week** is an ISO week in UTC, Monday 00:00 to the next Monday: `competitions/week-YYYY-Www`, an M0
  `Competition` plus the task list for the page. The first request in a week makes it from the
  published tasks in rotation, `GYMHUB_WEEKLY_TASKS` of them (default 2), pinning each task's current
  version. An admin can choose instead: `PUT /api/env/competitions/week-2026-W50` with
  `{"tasks": [{"gym": "terminal", "slug": "log_report"}], "title": "...", "attempt_limit": 3}`.
- **An attempt** is a local session with `mode: "competition"` and `competition_id`
  (`POST /api/env/competitions/{id}/sessions`), separate from practice on the same task, its clock capped
  at the week's end. It is submitted and verified like any session.
- **Ranking** (`reward-desc,elapsed-asc,submission-asc@1`): per entrant, each task's best verified
  reward (ties: shorter elapsed time, session ready to submit); entrants by the sum of those rewards,
  then the sum of their elapsed times, then who submitted their last best first. Only
  `Result.rankable()` results count: trusted task host, passed or failed. Infra and verifier errors
  and self-reported results never rank.
- **Views**: `?view=human|agent|hybrid` groups the six roster views (human: human, human-team; agent:
  agent, agent-team; hybrid: human+agent, hybrid-team); an exact view name also works. The view comes
  from the roster frozen into the session at start (`Entrant.snapshot()`); rows show names, views,
  member counts, declared agents (name, model, harness) and summed `agent_cost_usd` (unknown if any
  attempt did not report one), never uids or emails.
- **Cost**: `service.finish` folds a rankable result into one `standings/{competition_id}` document by
  transaction (one read and one write per verification). A leaderboard request reads that document and
  the competition through a 15 s per-instance cache, plus the caller's own sessions in the week
  (equality filters, no composite index). One standings document holds a few thousand entrants
  (Firestore's 1 MiB limit), enough for the pilot.
