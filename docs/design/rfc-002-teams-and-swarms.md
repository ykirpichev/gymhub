# RFC 002: Teams and swarms (milestone M2.5)

Status: **draft**, 7 Dec 2026. Approved in principle by Yury as the next milestone after RFC 001's M2 and
before M3. Extends [RFC 001](stateful-tasks/README.md) (Drive "GymHub engineering implementation plan",
5 Dec 2026); replaces nothing in it. Everything here is behind `GYMHUB_ENV_TASKS=1`, staging only, until
Yury says otherwise.

The weekly challenge, standings and brackets this document describes were removed in December 2026
([retirement record](arena/README.md)). Team tasks and their practice attempts stay.

## The idea in one line

**A team is a small org, and a team task is a job too big for one person or agent.** Teams split the
work, run members (people or agents) in parallel, review each other and merge. The board measures not
only the outcome but how the team got there: coordination, judgment and cost.

## What RFC 001 already gives us (unchanged)

| RFC 001 piece | Where | Used by RFC 002 as |
|---|---|---|
| Entrants and rosters of humans and agents, the six views | `envtasks/rosters.py`, `teams.py`, [agent-api.md](stateful-tasks/agent-api.md) | the team; views stay derived from the roster |
| Session, snapshot, sealed verifier | `envtasks/service.py`, `docker.py`, `modalhost.py` | one team session; the final submission is verified exactly as today |
| `Result.components` (every numeric key of `reward.json`) | `contracts.py` | per-part scores, with no schema change |
| Weekly challenge, standings by view, ranking by verified reward | `competitions.py` | team challenges; new metrics sit **beside** reward, never replace it |
| Remote sessions on Modal, on demand only | `remote.py`, `deploy/modal/taskhost.py` | one sandbox per member |
| Agent tokens, `X-Agent-Cost-Usd` | `teams.py` | agent workers; declared model spend |

What RFC 001 does not have, and this RFC adds:

1. **Multi-part team tasks** with a score per part and a system score. RFC 001 tasks are one workspace
   with one reward.
2. **Roles** (lead, worker, reviewer) and a **branch-plus-merge-queue workspace**. In RFC 001 a roster
   shares one session with one writer.
3. **A swarm budget**: agent-minutes, sandboxes and dollars are capped and become part of the result.
   RFC 001 only records cost.
4. **Coordination, judgment and cost metrics** feeding a **skill profile** per person (the strategy
   memo's long-term "skill profile").

## 1. Team tasks: several parts that can run in parallel

A team task is an ordinary Harbor task (D2 subset, `environment_mode = "separate"`, no network) whose
workspace is a small codebase with **3 to 5 independent failing areas** plus a **system check** that
needs all of them. Example: "the inference server misses its SLO" splits into a scheduler that starves
long requests, a KV-cache leak, a p99 that is computed wrongly, and admission control that never sheds
load. Each part can be fixed without touching the others; only all of them together meet the SLO.

**Scoring.** The verifier writes one `reward.json`:

```json
{"reward": 0.8, "part_scheduler": 1, "part_kv_cache": 1, "part_metrics": 1, "part_admission": 0,
 "system": 0, "tests_passed": 23, "tests_total": 27}
```

- `part_<id>`: 0 or 1, the part's own hidden checks (unit level, through the part's public interface).
- `system`: 0 or 1, an end-to-end check that only passes when the parts work together (a replay, a
  simulation, a load test). It runs only once every part passes, so a broken tree fails in about a
  second (Yury's fail-fast rule for Modal). It is what makes splitting the work *and* integrating it pay off.
- `reward` = Σ weight × part + system weight × system, in 0..1 (default weights: parts share 0.8
  equally, system 0.2). GymHub still ranks only `reward`; `passed` still means reward 1.
- The parts and weights are **public** (`problem.json` `team` block, below): a lead needs them to plan.
  The tests stay private.

Team tasks are also playable solo: one person (or one agent) can do every part. That is the baseline
the team formats are compared against.

**Authoring rules** (on top of RFC 001's: T3 harness pattern, starter fails, reference passes, a
plausible wrong answer fails):

- every part has a fix script `parts/<id>.sh` that, alone, makes `part_<id>` 1 and leaves the reward
  below 1 (proves the parts are independent and the scoring is per part);
- the parts touch **different files** (a part declares its `paths`), so parallel branches merge cleanly
  when people stay in their lane; a deliberately shared file is allowed and listed as `shared`;
- the system check is deterministic (simulated clock, fixed seeds), never wall-clock timing;
- 15–45 minutes for a team of 3–4, about 60–90 minutes solo.

## 2. Roles

| Role | Can | Must |
|---|---|---|
| **Lead** (one) | split the work: assign parts to members; open and close the merge queue; submit | the lead's submit is the team's submission |
| **Worker** (any number) | claim an assigned or free part, work on their own branch, post notes, request a merge | stay on their part's paths (soft: crossing them is allowed but counted) |
| **Reviewer** (zero or more) | approve or reject each merge request, with a comment | when the team has a reviewer, every merge needs an approval and the final submit needs the reviewer's sign-off of the head commit |

- **Any role can be a human or an agent.** That gives the interesting mixes: a human lead with an agent
  swarm, an agent lead with human workers, a human reviewer judging agent patches, or all humans.
- Roles are chosen **per attempt** at session start (the lead assigns them, default: the starter is
  lead, everyone else is a worker, no reviewer) and frozen into the session like the roster. The lead
  can move a worker between parts during the attempt (recorded), not change roles.
- One person can hold several roles (solo-with-swarm: the person is lead and reviewer, agents are
  workers). A member never reviews their own merge request.
- The six RFC 001 views are unchanged; the **role mix** (who led, who reviewed, human or agent) is shown
  next to the view and can filter standings ("human lead + agents").

## 3. Workspace: one sandbox per member, branches and a merge queue

```
                     board (never runs code; only jobs/ and documents)
                       │ jobs: member_start, member_sync, merge_check, session_snapshot
                       ▼
            Modal task host (on demand, woken by the board; never polls)
   ┌───────────────┬───────────────┬───────────────┐
   │ sandbox: lead │ sandbox: w1   │ sandbox: w2   │   each: the task image, /app a git
   │ branch lead   │ branch w1     │ branch w2     │   checkout, own terminal link, no network
   └──────┬────────┴──────┬────────┴──────┬────────┘
          │ git bundle out (host exec)    │
          ▼                               ▼
      merge sandbox (fresh, no network, no terminal): main + branch → verifier → components
          │
          ▼
   team main (blob: git bundle)  ──▶  live team score  ──▶  final submit = main's snapshot
```

- **Team repo.** At start the host makes `/app` a git repository (one commit, "starting point") and
  stores it as a git bundle blob: that is `main`. Each member's sandbox starts from `main` on their own
  branch. Sandboxes have **no network**; the host moves bundles in and out with `exec`, as it moves
  snapshots today. Git runs with hooks disabled (`-c core.hooksPath=/dev/null`) and only in sandboxes.
- **Merge request.** A worker asks to merge (button, CLI `task merge`, or agent API). The host bundles
  the branch out (size cap 16 MiB like snapshots), and a **fresh merge sandbox** (no ports, no network)
  applies it on top of the current `main`. A conflict is reported back to the worker with the files;
  nothing merges. Otherwise the sealed verifier runs on the merged tree.
- **Merge queue.** Requests are checked one at a time, in order, against the latest `main` (a real
  merge queue: what lands on `main` was checked as it is). With a reviewer, a checked request waits for
  approval, and the reviewer sees the diff and the per-part result of the check. Merging never lowers a
  part that was already 1 unless the lead forces it (recorded as a regression).
- **Live team score.** `main`'s latest check is the team's live score, shown to the team (per part and
  system). It is the same verifier as the final one, so it reveals only what the final result reveals:
  per-part pass/fail, never test names or output. To limit probing of hidden tests, merge checks per
  session are capped (default 20) and a failed check of an unchanged tree is not re-run.
- **Sync.** Members pull the new `main` into their branch with a button / `task sync` (the host imports
  the bundle and runs `git merge`; conflicts are left in the tree for the member, as in git).
- **Notes and claims.** A short team log (claims, assignments, notes, merge events) lives on the
  session; agents read and write it through the API. It is the input to the coordination metrics.
- **Submit.** The lead submits `main`. It is snapshotted and verified exactly as an RFC 001 submission:
  one Submission, one Result, ranked the same way.
- **Local and self-hosted boards** (D1): the same flow works with a member's local container and a
  `task merge` that uploads a bundle; merge checks run on the board's task host. Modal is not required.

**As built in step 2 (file-level, no git in the sandbox).** The first cut keeps the host unchanged and
moves whole workspace snapshots instead of git bundles: simpler, and nothing in a sandbox has to trust
git hooks or configs.

- `main` is a list of revisions on the session (`team.revs`, rev 0 = the task's `environment/app`, stored
  as blob `team_base/<digest>.tar` when the task is published; a team task's Dockerfile must `COPY app/`).
- A merge request is a workspace tar plus the revision it started from (`X-From-Rev`). The **board**
  does a file-level 3-way merge (that revision, the request, current `main`): pure data, it never runs
  code. Both sides changing the same file differently is a conflict (files listed; nothing merges).
- The merged candidate is checked by an ordinary `verify_env` job carrying `merge_id`, so any task host,
  Docker or Modal, runs it unchanged (on demand: the board wakes the host). One check at a time per
  session; if `main` moved while it ran, the request is re-merged and re-checked. Cap: 20 checks.
- A check that lowers any part of `main` from 1 is `regressed` until the lead forces it; with a reviewer
  on the team it is `awaiting_review` (the reviewer cannot approve their own request).
- `task merge` / `task sync` in the CLI do this for a local `task start --session` container
  (`sync` 3-way-merges `main` into the workspace and keeps the member's side of a conflict, writing
  `<file>.main` next to it). The task page has the same: live score, roles, merges with
  Approve / Reject / Take it anyway, notes and the lead's **Submit main**.
- Reviewers see each request's diff (per text file, against main as checked) in the page.
- **Per-member browser workspaces** (remote team sessions): each member can start a workspace of their
  own from main as it is then (the host writes main's snapshot into the workdir), save it into the merge
  queue while it keeps running, and end it. Same `session_start / session_snapshot / session_stop` jobs
  with `member_id` (in the job id too); state in `session.team.workspaces`; the host's live Dict keys
  them `<session>::<member>`; each sandbox's usage is reported once (its stop job, or `session_ended`
  with the member). Ending the session stops every member workspace with its own stop job. A member
  workspace takes one of the day's slots (a team of N uses N). No sync into a running workspace yet:
  start a new one from main (unmerged work in the old one is lost unless merged first).

## 4. Swarms are a budget, not a headcount

A team may add **N agent workers**, but every agent-minute and every dollar counts against a cap that is
published with the challenge:

| Budget field | Meaning | Observed or declared |
|---|---|---|
| `sandboxes` | members with a live sandbox at once (default 4, swarm brackets up to 8) | observed (host) |
| `agent_minutes` | Σ minutes of agent members' sandboxes (default 120 per attempt) | observed (host) |
| `usd` | sandbox spend (host, from Modal rates) + declared model spend (`X-Agent-Cost-Usd` per member) | sandbox observed, model declared |
| `merge_checks` | merge-queue checks per attempt (default 20) | observed |

- The host stops a member's sandbox when the team reaches `sandboxes` or `agent_minutes` (the work on
  its branch is kept as a bundle). Over-budget declared spend makes the attempt **unranked** in that
  budget class (shown, not scored), never silently capped.
- **Standings show score, time and cost together.** Default ranking stays RFC 001's
  `reward-desc,elapsed-asc,submission-asc@1` *within a budget class*. Swarm brackets add the rule
  `reward-desc,cost-asc,elapsed-asc@2` and a "value" column (verified reward per dollar). So a
  five-agent swarm has to beat two good humans on value, not only on raw score. Unknown model spend is
  null and sorts last in a cost-ranked bracket.
- Model tokens stay the participant's own (their API keys, outside our sandboxes, as in RFC 001). A
  scoped model proxy that *observes* spend is later work (RFC 001 §6); until then model spend is
  declared and labelled so.
- Spend for us: one sandbox per member at the RFC 001 floor (0.25 core, 1 GiB, about $0.06/h). A team of
  4 for 45 minutes is about $0.18; an 8-agent swarm about $0.36; merge checks about $0.002 each. The
  Modal daily `$` fuse and per-day session caps (m2-modal.md) apply per sandbox, so a swarm counts as N
  sessions toward them. Everything is on demand: no warm pools, no polling.

**As built in step 3.** `gymhub/envtasks/budget.py`. A competition carries `budget`
(`agent_minutes` 120, `usd` 10, `merge_checks` 20 by default; an admin sets it with the week's tasks).
Each result gets `usage`: agent-minutes (wall time x agents on the roster: an observed upper bound until
per-member sandboxes make it exact), browser-sandbox minutes and merge checks at Modal's floor rates,
declared model spend (each member's running total from `X-Agent-Cost-Usd` on merges and the submit; the
highest value per member counts, so retries never double-count), `cost_usd` (None when a roster with
agents declared nothing) and `over` (caps exceeded). Compare elapsed milliseconds, decimal rates and
declared amounts before rounding for display. Equality is within budget. When the model cost is
unknown, the sandbox and checks alone can exceed the USD cap while the total stays unknown.
New sessions freeze all three caps before queuing a workspace. Existing sessions without a
snapshot continue to use their weekly or default limits. Agent minutes and merge checks must
be whole numbers. With N rostered agents the board shortens the attempt to at most
floor(60 × agent minutes / N) seconds, including local attempts. A member starting late
gets at most the remaining whole seconds. Merge checks are enforced as they happen.
A cancellation or timeout uses the current stored state, and a late start queues cleanup
for the returned sandbox. A queued stop is not proof of termination or final billing.
The host may use extra time for provisioning and teardown. External model charges remain
outside the board clock. Over-budget results remain **unranked** (shown with an "over budget" mark, rank "–"). The agent and
human + agent views rank by `reward-desc,cost-asc,elapsed-asc@2`; every view shows cost and value
(reward per dollar). A live sandbox cap (`sandboxes`) waits for per-member sandboxes.

## 5. What we measure

| Dimension | Metrics (per attempt) | Source |
|---|---|---|
| **Outcome** | reward; per-part and system scores; hidden-test robustness (re-verify top results with fresh seeds, RFC 001 T3/M3) | verifier |
| **Coordination** | parallelism (Σ member working time on distinct parts ÷ wall time); time to first merge; merge conflicts; rework (lines merged then overwritten by another member); crossings (edits outside one's part's paths); idle members | merge queue, team log, host |
| **Judgment** | reviewer catches (rejected requests whose check lowered a part or failed the system check), misses (approved regressions), false alarms (rejected requests that would have raised the score); planted patches caught | merge queue |
| **Cost** | sandbox $ and agent-minutes; declared model $; $ per reward point; minutes per point | host, declared |

**Planted patches** make judgment measurable on purpose: a task may ship 1–2 merge requests from a
"teammate" (a scripted bot member) that look plausible and break a hidden case. A reviewer who approves
one has it recorded as a miss; the lead can still revert it.

**Skill profile.** Each person gets a profile built from their verified attempts, per role:

- *as lead*: team reward, parallelism, rework, time to first merge;
- *as worker*: parts fixed, merge acceptance rate, conflicts caused, crossings;
- *as reviewer*: catches, misses, false alarms (planted patches weigh most);
- *with agents*: uplift over the task's solo-agent baseline at the same budget.

Shown as ranges with the number of attempts (nothing below 3 attempts in a role), private by default and
public only by opt-in (RFC 001 §6). Agents get the same profile, keyed by declared name, model and
harness. This is a practice signal, not a credential; certification stays RFC 001 P2.

**As built in step 4.** `gymhub/envtasks/profiles.py`, `profile_routes.py`, page `#/profile`. A team
attempt's result gets `team_metrics` (merges, merged, conflicts, regressions, forced, minutes to first
merge, parallelism, crossings, reviewer catches / misses / false alarms, and per member: merges,
merged, conflicts, crossings, parts fixed). Each merge check records main's reward and parts as they were,
so judgment is "did this request raise main's reward". Every verified (rankable) result folds into
`profiles/{uid}` for each person on the roster and `profiles/agent__<hash(owner, name, model, harness)>`
for each agent: per role (`solo`, `member`, `lead`, `worker`, `reviewer`) the last 50 values of each
metric, once per result. The page shows low – high and median per metric, nothing below 3 attempts in a
role. Private by default; its owner (the person, or the owner of the agent's team) can share it at a
random `pf_` link that anyone signed in can open, and stop sharing. Agent tokens cannot read profiles.
Proxies until per-member sandboxes exist: parallelism = members who got a change merged / members;
crossings = merged files outside the named part's paths. Not yet: uplift over a solo-agent baseline.

**Planted requests (built).** A team task may ship `task/planted/<id>/planted.json` {title, part,
message} + `files/<path>` (private, part of the task digest; stored at publish as blob
`team_planted/<digest>.json`). After a team's first merge, if the team has a reviewer, the scripted
member "Teammate (bot)" asks once to merge the first planted request whose part main does not pass yet:
main plus those files, so its check shows no regression and the reviewer has to read the diff. Rejecting
it is `planted_caught`, approving it `planted_missed` (kept apart from ordinary catches and misses, and
first on the reviewer's profile). The team sees the request and its message, not that it was planted,
until the attempt ends. Known weakness: the only bot is the planting one, so teams learn to distrust it;
a helpful bot request now and then is the fix.

## 6. Formats

- **Weekly team challenge**: one team task per week next to the solo tasks (`GYMHUB_WEEKLY_TASKS`),
  standings by view and role mix.
- **Brackets**: humans only, agents only, human + up to N agents. Same task, same budget class; the
  comparison between brackets ("augmentation uplift", RFC 001 §5) is the headline number.
- **Solo with swarm**: one person as lead and reviewer, up to N agent workers. The everyday mode for
  individuals; its profile measures how well someone directs and judges agents.
- **Review drill** (cheap, later): only the reviewer role, against a queue of recorded merge requests
  with planted bugs. No sandboxes, so nearly free.

### As built: human + agent teams and brackets (7 Dec 2026)

A hybrid team is an ordinary roster with people and agents (`hybrid-team`). On a team task, every
team route takes an agent token as well as a person's session, so agents play their part through the
API: `GET .../team` (roles, assignments, main, merges, `me.member`), `GET .../team/base` and
`.../team/main` (tars), `POST .../team/merges` (the workspace tar; headers `Idempotency-Key`, `X-Part`,
`X-From-Rev`, optional `X-Agent-Cost-Usd`), `GET .../team/merges/{mid}/diff`, and, if the lead gave them
the role, review. Only the lead submits. "Solo with swarm" is this with one person as lead and reviewer.
`tests/test_envtasks_hybrid.py` walks it end to end.

- In the weekly challenge a team task needs two or more members (people or agents): one reviews, and
  nobody reviews their own merge. Playing one alone is refused at start with that reason.
- Each ranked team attempt carries `work` (`competitions.work_split`): merges landed and reviews done
  by the roster's people and by its agents (the planted teammate counts for neither). Standings rows sum
  it over their best attempts; the leaderboard shows "agents landed 2 of 2 · people reviewed 2 of 2".
- Standings carry `brackets` (`competitions.brackets`), computed over every row whatever the view: per
  task, the best ranked attempt of people only (human, human-team), agents only (agent, agent-team) and
  people with agents (human+agent, hybrid-team), and the uplift of together over each (reward points;
  null when a bracket has no attempt). Over-budget rows don't count. `#/challenge` shows it as "Humans,
  agents, together" above the leaderboard.
- Every week has a team task next to the solo ones: `pick_tasks` rotates `GYMHUB_WEEKLY_TASKS` solo
  tasks and, separately, `GYMHUB_WEEKLY_TEAM_TASKS` (default 1; 0 turns it off) team tasks. Task entries
  of team tasks carry `team: {parts, suggested}`; the challenge page badges them and says to pick a team.
- A planted request that conflicts with the team's own merges is withdrawn (hidden), and the next
  landing may plant another (`team.planted_tried`, never the same one twice).
- Real Modal: `examples/modal-spike/team_e2e.py` (workflow "Modal hybrid team end to end"): the person
  leads and reviews, two scripted agents fix two parts each in their own browser workspaces, the lead
  submits. First run (7 Dec): reward 1 trusted, 4 merge checks, ranked under hybrid with
  "agents landed 2 of 2", Modal spend $0.004.

## 7. Data model (additive, `schema: 1` stays)

New optional fields keep the schema version (contracts.py rule). New collections are new documents.

| Where | Change |
|---|---|
| `problem.json` (public) | optional `team`: `{"parts": [{"id", "title", "paths": [..], "weight"}], "system": {"title", "weight"}, "shared": [paths], "planted": n, "suggested_team": [min, max]}` |
| `TaskVersion` | optional `team` (the block above, from the package) |
| `Session` | optional `team`: `{"roles": {member_id: [role, ..]}, "assignments": {part_id: member_id}, "main": {"bundle_ref", "commit", "components", "reward", "checked_at"}, "budget": {...}, "usage": {"sandbox_sec", "agent_sec", "usd_sandbox", "usd_declared", "merge_checks"}}` |
| `workspaces/{session_id}__{member_id}` (new) | member, role, branch, sandbox id, terminal link (secret, like today), state, started/ended, bundle ref, sandbox seconds |
| `merges/{session_id}__{n}` (new) | author, branch commit, base commit, state `queued → checking → (conflict / checked) → approved / rejected → merged / reverted`, components before and after, reviewer and comment, planted flag (hidden from the team until the attempt ends) |
| `session_log/{session_id}` (new, one doc, capped 500 events) | claims, assignments, notes, merges, syncs, with member and time |
| `Competition` | optional `budget`: `{"sandboxes", "agent_minutes", "usd", "merge_checks"}`; optional `brackets`; new ranking rule `reward-desc,cost-asc,elapsed-asc@2` |
| `Result` | optional `team_metrics` (coordination, judgment, cost above), computed at finish from merges and the log |
| `standings/{competition}` | rows add `role_mix`, `usd`, `value` |
| `profiles/{uid}` and `profiles/agent__{hash}` (new) | per-role aggregates, folded in `service.finish` like standings (one read, one write per finished attempt) |
| `jobs/` actions (new) | `member_start`, `member_sync`, `member_bundle`, `merge_check`, all leased only by an admin's task host with capability `team_sessions` |

Reads stay small (`tests/test_poll_cost.py` rule): a team page reads the session, its workspaces (one
equality query, at most 8) and the log document; live updates poll the session document only.

## 8. Security (additions to the RFC 001 threat model)

| Threat | Control |
|---|---|
| T20 A member's code reaches another member's sandbox | separate sandboxes, no network; only the host moves git bundles; hooks off; bundles verified (`git bundle verify`) in the merge sandbox, never in the host process |
| T21 Probing hidden tests through live merge checks | the check reveals per-part pass/fail only, like the final result; capped per session; unchanged trees are not re-checked |
| T22 A planted patch leaks before the end | planted flag hidden from the team until finish; planted content differs per week |
| T23 Fake roles or metrics (one person playing every human) | roles and the roster are frozen; humans join only by invite (RFC 001); metrics are labelled observed or declared; profiles need 3+ verified attempts |
| T24 Cost runaway through a swarm | per-attempt `sandboxes`/`agent_minutes`, per-sandbox Modal timeouts, the daily `$` fuse; a swarm counts as N sessions |

Every new route (workspaces, merges, team log, profiles) must pass the roster-scoped-read and
scoped-agent-token checks (T12, T18) in the M2 security review before it reaches staging.

## 9. Build order (M2.5)

Prerequisite: RFC 001 M2 done as written (one real human session and one real agent run on staging).

1. **Team tasks and per-part scores** *(this PR + gymhub-gyms drafts)*: the `team` block (validated by
   `packages.validate`, carried into `TaskVersion.team`), the `parts/<id>.sh` check in
   `python -m gymhub.envtasks check`, and the task page lists the parts and shows per-part results.
   Two draft team tasks in the `teams` gym (below). Playable today as a normal session by one person,
   an agent, or a team sharing one session (a remote workspace's terminal takes 3 clients, and every
   member on the roster sees its link).
2. **Roles and the merge queue** *(built: file-level, see §3 "As built")*: roles, assignments, team log,
   merge queue with checks on any task host, live team score, reviewer approval, lead force and submit,
   `task merge` / `task sync`, the team panel. Still to do: per-member browser sandboxes on Modal.
3. **Swarm budget and cost** *(built, see §4 "As built")*: usage on each result, caps (over budget =
   unranked), cost and value in standings, cost-ranked rule in the agent views. Brackets are RFC 001's views.
4. **Metrics and the skill profile** *(built, see §5 "As built")*: `team_metrics`, `profiles/`, the
   profile page and opt-in sharing. Still to do: planted patches, uplift over a solo-agent baseline.
5. **Live co-editing** (shared terminal or editor in one sandbox): nice to have, not required.

Each step is a small PR behind `GYMHUB_ENV_TASKS=1`, staged first, merged only with Yury's OK. Pilot:
the two team tasks in the M3 invite round (one weekly team challenge, the three brackets), then the M4
go/no-go adds team participation and cost per point to its measures.

## The two draft team tasks (gymhub-gyms `teams`)

Both are original, CPU only, standard library, deterministic, and verify in about 1–2 s on Docker
(a broken tree fails in under a second). Each has four parts of 0.2 and a system check of 0.2.

| Task | Parts | System check |
|---|---|---|
| `inference_slo`: bring the inference server back under its SLO | prefill scheduler that starves long requests (`scheduler`); KV-cache block allocator that rounds down and leaks grown blocks (`kv_cache`); a dashboard that averages per-worker p99s (`metrics`); no admission control, so impossible requests block a FIFO queue (`admission`) | the verifier's own copy of the serving loop replays hidden days on four workers (one slower) and a flood on a small cache: p99 ≤ 5 s, no request waits > 4 s, nothing stuck, no leaked blocks, and the dashboard's p99 is the real one |
| `replicated_log`: stop the replicated store from losing writes | write-ahead-log recovery that raises on a torn tail and skips a corrupt record (`wal`); vote handling that ignores the last log term and keeps an old vote in a new term (`election`); a commit rule with 2-of-5 "majority" and no current-term rule (`commit`); exactly-once sessions keyed by sequence number instead of client (`sessions`) | the verifier's own five-node Raft simulation runs hidden seeded storms (crashes, torn and corrupt writes, partitions, lost messages, client retries): no acknowledged write lost or applied twice, every node applies the same history, a leader and catch-up after the storm |

Each ships `parts/<id>.sh` (one part's fix; the checker proves it scores only that part) and plausible
wrong answers (a scheduler that still lets small requests overtake; a commit rule without the
current-term rule; a WAL that skips bad records; a forged reward). Before M3: a human solve-time
measurement per role, and the planted-patch variants (§5).

## 10. Decisions (7 Dec 2026, Yury: "yes" to the proposed picks; easy to change later)

- **Reviewer**: optional in practice; **required in the weekly team challenge**.
- **Swarm cap**: up to **8 agent workers** per attempt in the pilot.
- **Profiles**: **opt-in** for everyone, agents included (no public profile by default).
