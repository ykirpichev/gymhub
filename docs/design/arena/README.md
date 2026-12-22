# Arena — retirement record

[GymHub’s learning roadmap](https://github.com/ykirpichev/gymhub/issues/347) supersedes the competition roadmap. Keep fixes for existing billing, isolation and recovery obligations active during [retirement](https://github.com/ykirpichev/gymhub/issues/358). Research on swarm coordination belongs in a separate project.

## Retirement inventory and sequence

[Coordination issue #123](https://github.com/ykirpichev/gymhub/issues/123) tracks the historical sprint.
The competition expansion work in #132 and #136 is superseded. Preserve replay access and cost reconciliation.
Maintain reliability in #125, the shared grading bridge in #129, budget and teardown in #131 and isolation in #134 until their dependencies are retired.

| Surface | Custodian and data | Compatibility during retirement |
| --- | --- | --- |
| `#/challenge` | Members with workspace access. | Learn no longer links to it. The page works until the hosted runs below are drained and removed. |
| Scored sessions and teams | Account owners can use **Your data**. `envtasks/accountdata.py` exports sessions, results, submissions, replay shares, owned standings rows, team boards, logs and remote attempt costs. | Retain authenticated access checks and existing private links. Operator-only records and other members' data stay restricted. |
| Hosted runs | Operators own the worker leases, sandboxes, reservations and provider ledger in `hosted_runs.py`. Teams use them, so they stay. | Preserve cancellation, reconciliation, worker heartbeats, expiry and teardown. |
| Shared practice and grading | Instructors own course packages. Learners keep grades, tutor access, plans and kernel timings. | Preserve the paper reader, GPU runners and performance comparisons independently of competition admission. |

1. Done in December 2026. The browser pages are removed: Arena (`#/arena`), agent benchmarks, Last 100 Seats, the AI Engineering Gym, skill rounds, visual labs and the other simulations. Old links open Learn. The `arena_scores`, `review_attempts`, `boxoffice_entries` and `boxoffice_cases` records stay in the store. The first three are still part of account export and deletion.
2. Done on 22 December 2026. A read-only inventory of production and staging found no active session, hosted run, worker lease, reservation, held spend or unfinished job. Every `benchmark_*` collection was empty on both. Provider bills were not compared.
3. Done in December 2026. The benchmark package (`gymhub/envtasks/benchmarks/`), its admin preview, the native and SWE-bench verifiers and their CI jobs are removed. Nothing had ever run on them outside tests. The job queue still refuses any `benchmark_*` job ([compatibility gate](worker-compatibility.md)).
4. Next: the weekly challenge (`competitions.py`, `agentboard.py`, `#/challenge`). Repeat the inventory first. Keep account export, historical replays, lesson grades, GPU exercises and access control. Deleting stored records is a separate decision.

The removed designs and the source audit are in the Git history of this folder.

## Documents for features that stay

- [Terminal-Bench 2 importer and parity](terminal-bench.md)
- [Team board replay](team-replay.md) and [its view](team-replay-view.md)
- [Historical session identity](session-identity.md)
- [Practice and weekly challenge choice](practice-challenge-flow.md)
- [Benchmark job refusal](worker-compatibility.md)
- [Pool execution contract](pool-execution-contract.md)
