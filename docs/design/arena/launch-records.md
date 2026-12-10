# Launch records and launch ordering

`gymhub/envtasks/benchmarks/launches.py` implements the [launch record](execution-authorization.md#launch-record-benchmark_launchesjob_id)
and `launch_flow.py` composes the existing helpers in the design's
[launch ordering](execution-authorization.md#launch-ordering-board-launcher). `pricing.py` gains the
deployment descriptor and the CPU-only task matcher, and `pricing_registry.py` stores descriptors at
`benchmark_deployments/{digest}`. This does not complete [#131](https://github.com/ykirpichev/gymhub/issues/131).
There is no route, endpoint, scheduler, provider call or SDK import, credential, runtime flag, stop
confirmation, settlement change, discovery or compaction. Freeze and admission still refuse schema 2,
and the compatibility gate still refuses every benchmark job.

## Records (`launches.py`)

| Function | Effect |
|---|---|
| `authorize(store, session_id, profile_id, at=)` | Pre-reads (below), then writes the frozen authorization with its launch `spec`. A record that already has one is read back with its current fence, with no pre-read; another profile refuses. |
| `permit(store, job_id, launcher_id=, at=)` | The single create permit, `create_by = min(S, at + 300)`, `authorized_at ≤ at < min(S, not_after)`. Same launcher replays. |
| `begin(store, job_id, worker_id=, grant_id=, lease_id=, at=)` | The single start decision; worker and grant checked first; `issued_at ≤ at < S`. Same lease replays. |
| `fence(store, session_id, reason, at=)` | First fence wins and records `permitted`/`started`; unpermitted → `stop = never_permitted`. Creates the record if absent; fills a placeholder's null session once. |
| `revoke_fence(store, job_id, profile_id, at=)` | Absent → fenced placeholder bound to the profile with a null session; bound elsewhere, fenced or tombstone → unchanged. |
| `read`, `launch` | Strict read and validator (exact keys, invariants of the design, tombstone shape). |
| `request(record, …)`, `launch_request(store, job_id, launcher_id=, now=)` | `{name: resource_id, create_by, expires_at: VD, **spec}` only for an unfenced permit to this launcher, `issued_at ≤ now < create_by`; no task or request input. |

Pre-reads classify as in the design. Safety: the profile and its linked records, the deployment
descriptor, the content-addressed task manifest (rechecked against the job binding), the job's
immutable grant and binding, and control membership. Advisory (early refusal only): job status, the
live hold, the ledger fence and the verdict head. Callbacks read only the launch document and their
arguments.

## Flow (`launch_flow.py`)

- `prepare(store, ledger_id, reservation_id, profile_id, worker_id=, artifact_ref=, at=)`: computes `E`
  from the stored profile, descriptor and task, and runs every profile check before
  `hold_verification(E)`, `completion_v2.create`, `profile_controls.register` and `authorize`. Anything
  those later steps would refuse is refused before the hold: profile validity and `VD + K ≤ not_after`,
  a profile destination the grant's stricter ID rule refuses, an existing verdict, a fenced ledger, a
  closed, tombstoned or full control (advisory where it can change). A retry
  after the authorization exists reads it back (also after `S` or a fence) and refuses a different
  worker, artifact or profile; a retry before it replays the same keyed hold and job.
- `start_verification(store, job_id, worker_id=, grant_id=, lease_id=, clock=, lease_sec=)`: advisory
  early refusals (fresh start only), `begin(at = clock())`, refuse a fenced result, project with
  `completion_v2.start(at = started_at)`, read `clock()` again and return the lease only if the job is
  running with it and `now' < lease.expires_at`; otherwise `expire(now')` and refuse. A clock that went
  backwards refuses without expiring. A response delayed after that check is bounded by `renew`/`accept`
  and the provider's create deadline and absolute expiry, not by this function.
- `cancel_session(store, session_id, reason, at=)`: launch fence, then budget fence, then job cancel.
  The report says exactly what happened: `admission_closed`; `budget_fenced`/`budget_error`;
  `job`/`job_error`; `lease_closed` only when the job step succeeded or found no job; `stopped` only
  for `never_permitted` (or a tombstone), else `stop_pending`. Never execution stop. Retrying is safe.
- `finish(store, session_id, at=)`: `fence(finished)` once the job is done, error, cleanup or cancelled.
- `revoke_profile(store, profile_id, operator_id=, at=)`: close registration, then `revoke_fence` each
  frozen member. A member whose record refuses validation is reported as `errors[job_id] = {error,
  detail}` (left untouched) and the sweep continues. `revocation_closed` (no per-member error) means no authorization, permit or start
  under the profile can ever commit; it does not close leases (`started`) or stop compute
  (`stop_pending`).

## Tests

`tests/test_benchmark_pricing.py` (pure matcher: units, boundaries, every mismatch, spec),
`tests/test_benchmark_pricing_registry.py` (descriptor storage), and on SQLite and the Firestore
emulator `tests/test_benchmark_launches.py` (exact authorization and `E`, every authorize refusal
writes nothing, single permit/start with no backdating, wrong-grant start not consumed, fence and
placeholder semantics, corrupt records and tombstones, `launch_request` edges, 16 rounds of fence vs
permit and fence vs begin, pure callbacks, lost responses) and `tests/test_benchmark_launch_flow.py`
(end-to-end ordering, `E` passed to the hold, refusals before any hold, read-back retries, partial
runs, current-time lease checks, fenced/cancelled/expired projections, partial cancellation reports,
finish and publication after fences, stale-ledger jobs, a paused authorize closed by a fence and by a
revocation sweep, stop-pending and bound-elsewhere sweeps). Synthetic profiles name a synthetic
provider whose contract flags are test fixtures; no real provider is claimed to meet the contract.
