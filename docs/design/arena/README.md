# Arena — implementation baseline and first sprint

This document records the previous Arena plan. [GymHub’s learning roadmap](https://github.com/ykirpichev/gymhub/issues/347) supersedes the competition roadmap. Keep fixes for existing billing, isolation and recovery obligations active during [retirement](https://github.com/ykirpichev/gymhub/issues/358). Research on swarm coordination belongs in a separate project.

## Retirement checklist

- Review #123, #132 and #136 for work specific to growing competitions. Preserve any shared replay and evaluation capabilities used in lessons.
- Before closing #125, #129, #131 or #134, check for outstanding reliability, worker isolation, spend and teardown obligations. Track any remaining maintenance independently.
- Find promotions and bookmarks in `home.js`, `guest.js`, `index.html`, `practice.js` and `app.js`. Keep a working destination for existing links. Separate the paper exercises and shared simulation code from the competition routes before removing navigation.
- Audit `agent-bench.js`, `agent-runs.jsonl`, `agent_bench.py`, `envtasks/benchmark_routes.py` and `envtasks/benchmarks/`. Identify which records are browser-local, which are shared, and who needs access or export before any deletion. Retain learner grades, study plans and GPU kernel benchmarks.
- Before disabling new entries, document rollback, check outstanding sessions and verify browser, API and billing tests. Deprecation by itself changes no permissions, charges or stored data.

## Historical planning links

- [Project dashboard](https://github.com/users/ykirpichev/projects/1)
- [Coordination issue](https://github.com/ykirpichev/gymhub/issues/123)
- [A0 baseline audit](https://github.com/ykirpichev/gymhub/issues/124)
- [A1 independent validation](https://github.com/ykirpichev/gymhub/issues/125)
- [A2 proposed contracts](adr-001-benchmark-contracts.md)
- [Benchmark worker compatibility gate](worker-compatibility.md)
- [Result revisions and count replay fixtures](result-contracts.md)
- [Terminal-Bench 2 importer and parity (B1)](terminal-bench.md)
- [Compute budgets and teardown (C2)](budgets.md)
- [Native GPU/CPU exercises as benchmark tasks (B3)](native.md)
- [Native verifier isolation proposal (B3/C5)](native-verifier-isolation.md)
- [Team board replay, first slice (C3)](team-replay.md)
- [Matched-cohort outcome export proposal (C3)](cohort-export.md)
- [Held-out assessment and signed outcome prototype (D1)](assessment-claims.md)
- [Pilot economics and validation evidence plan (D2)](pilot-economics.md)

## Reproducible starting point

Platform: `96096edf691caffd67bc7febcf6b1a92275eaa0d`.
Gym content: `ykirpichev/gymhub-gyms` at
`f7f737e8fb197889feb9c4619763d98515dfa433`, as recorded in `gyms.lock`.
The repositories remain separate; no content-version bump is part of this work.

The existing [tests run](https://github.com/ykirpichev/gymhub/actions/runs/48465361865)
and [deployment run](https://github.com/ykirpichev/gymhub/actions/runs/48466212409)
completed successfully for that platform SHA. A successful workflow is evidence of
that workflow's completion, not independent verification of live product behavior,
provider costs, security, or all entrant modes.

## Source audit

Paths below refer to the pinned baseline. Local validation is recorded separately.

| Area | Existing implementation | Arena delta / unresolved evidence |
|---|---|---|
| Documents | `gymhub/envtasks/contracts.py`: schema 1, typed readers, frozen entrant snapshots, native task views | Explicit benchmark identity and artifact kinds are absent. Typed round-trips discard unknown fields, although current callers primarily validate/read. Actual writer risks include stale full-session writes and field allowlists in `create_session` / `finish`. |
| Task identity | `catalog.py:task_digest`, `versions`, `publish`: task versions keyed by task digest; reference solution excluded | Digest covers `task/` except solution/cache. Image, limits, requirements and team metadata outside that folder do not change it; publishing the same ID preserves the old version doc. New identity must bind these inputs without changing legacy task IDs. |
| Harbor | `harbor.py`: pinned 0.28.0/schema 1.4 subset; separate verifier, no network, no GPU tasks, no symlinks | Import support does not establish official Terminal-Bench parity. Source release, supported sample, licenses and differential oracle/starter/wrong-answer evidence are outstanding. |
| Verification | `service.py:queue_verification`, `finish`: existing job queue and task hosts, deterministic submission job IDs, trusted/self-reported result tiers | Existing artifact is a snapshot tar. B2 needs bounded patch validation, pristine base application and official harness evidence. No second scheduler. |
| Weekly competition | `competitions.py:ensure_week`, `set_week`, `start`, `record`: version-pinned tasks, roster views, standings, re-verification | `set_week` intentionally allows replacement during a week. New benchmark editions need separate immutable semantics; legacy behavior must remain compatible. |
| Attempts | `competitions.py:start` counts sessions with a submission ID; `agentboard.py` tracks scored attempts | Legacy count-then-create does not reserve concurrent starts. New admission must account for starts, incomplete attempts, infrastructure exclusions and retries, and explicitly replace the legacy open-session reuse key. |
| Team and remote execution | `remote.py`, `teams.py`, `teamboard_routes.py`; RFCs 002/003 | Existing implementation should be validated before new adapters. Local tests alone do not prove sandbox cleanup, live revocation or all staging modes. |
| Storage | `gymhub/store.py`: SQLite and Firestore with `claim` and `transact` | No cross-document atomicity assumption. SQLite merges top-level keys; Firestore merges nested maps and interprets dotted update paths. New records use whole-document transactions, not nested merge assumptions. |
| Native practice | `contracts.native_task_version`, `runner/adapters.py`, `runner/pooled.py` | Preserve grading, progress and medals. B3 is an additive bridge with hardware evidence, not a Harbor conversion. |

`docs/design/stateful-tasks/README.md` still describes M2.5 as designed / step 1 in
progress, while the current source and RFC 003 include team orchestration. Treat
that milestone table as historical. Actual staging/pilot completion remains an A1
evidence gate; do not relabel it complete merely because endpoints exist.

## Validation performed by Codex

Python 3.13 from an existing development virtual environment, with this checkout
first on `PYTHONPATH`; no changes to the shared dependency environment:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. /Users/ykirpichev/sources/gymhub/.venv/bin/python \
  -m pytest -q tests/test_envtasks.py tests/test_envtasks_import.py \
  tests/test_envtasks_competitions.py
```

Result: **61 passed, 3 skipped**, 1.83 seconds. The skips cover missing local gym
content and two opt-in Docker checks. One Starlette/httpx deprecation warning was
reported. This was a focused baseline, not the full suite or an upstream benchmark
comparison.

Claude independently validated the same platform SHA in a separate worktree and
fetched gym content at the existing pin. Its [A1 handoff](https://github.com/ykirpichev/gymhub/issues/125#issuecomment-7574777673)
records **116 passed, 2 skipped** in the eight target suites, then **178 passed,
4 skipped** across all 23 environment-task modules. All four remaining skips are
opt-in Docker checks. These tests use stand-ins for task hosts; they establish
local behavior, not official benchmark parity or live sandbox isolation.

Still required: pinned gym content validation, full CPU/browser suites, actual GPU
checks, Firestore integration evidence, staging human/agent/mixed/agent-team flows,
provider cleanup/cost verification, and independent security review. Existing
open issues #2, #3 and #4 need evidence-based reconciliation; this audit does not
close them or assume their historical deployment blockers are still current.

## Coordination and next gate

Codex owns A0 and drafts A2; Claude owns A1 once it posts a claim and reviews A2.
Both independently review C5. B1 (Claude) and B2 (Codex) wait for the reviewed
contract and compatibility fixtures. Other tasks remain on the Project dashboard.

Each session reads its issue and PR first, posts a CLAIM (agent, branch, base SHA,
scope, expected files), then CHECKPOINT / BLOCKED / HANDOFF with evidence and the
next action. Claims are advisory, so read back for races. Use separate worktrees,
small draft PRs, and cross-agent review. A Project field is ownership metadata,
not an agent scheduler or proof that an agent accepted a task.

Yury approves architecture adoption, merges, deployment, production changes,
new infrastructure spend and gym-content pin changes. No such action is included
in this initial audit and proposal. Keep private roadmap links, credentials,
hidden answers and sensitive security findings out of public GitHub discussions.
