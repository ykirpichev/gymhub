# Launch records and launch ordering

`gymhub/envtasks/benchmarks/launches.py` implements the [launch record](execution-authorization.md#launch-record-benchmark_launchesjob_id)
and `launch_flow.py` composes the existing helpers in the design's
[launch ordering](execution-authorization.md#launch-ordering-board-launcher). `pricing.py` gains the
deployment descriptor and the CPU-only task matcher, and `pricing_registry.py` stores descriptors at
`benchmark_deployments/{digest}`. This does not complete [#131](https://github.com/ykirpichev/gymhub/issues/131).
There is no route, endpoint, scheduler, real provider adapter or SDK import, credential, runtime
flag, compaction policy or schedule, or index deployment ([compaction](#compaction-launch_retentionpy)
is a mechanical, unrouted helper). Freeze and admission still refuse schema 2, and the compatibility
gate still refuses every benchmark job. [Stop, discovery and settlement](#stop-discovery-and-settlement)
run only against injected adapters, which only test fakes implement.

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

## Stop, discovery and settlement

| Function | Effect |
|---|---|
| `launches.inventory(reply)`, `scoped_inventory(reply, record)` | Pure. The adapter's normalized reply `{schema, kind: benchmark_provider_inventory, provider, destination_id, deployment_digest, name, complete: true, continuation: null, as_of, entries: [{id, state}]}`, states exactly `pending`/`running`/`terminated`, ≤ 16 entries, distinct IDs; scope must equal `launches.scope(record)`. Refusals are `InventoryRefused` with a fixed `code` (shape, incomplete, continuation, as_of, oversize, duplicate, state, scope). |
| `launches.expire(store, job_id, at=)` | Discovery's `fence(expired)`, decided in the transaction: only an unfenced record with `at ≥` its current `due_at` (S unpermitted, VD permitted). A permit committed after the caller's snapshot leaves it unfenced until VD; an existing fence or a tombstone is returned unchanged; an absent record refuses. |
| `launches.confirm_stop(store, job_id, reply, checked_at=)` | Profile pre-read (exact skew; every frozen binding rechecked), then one transaction: fenced and permitted, `checked_at ≥ max(H, fence.at)`, `H ≤ as_of ≤ checked_at + clock_skew_sec`, every entry terminated → `stop = inventory_complete`, `due_at = null`. Not yet proof → `StopUnproven` (`unfenced`, `horizon`, `clock`, `active`). **Readback contract:** arguments (job ID, `checked_at`, reply shape, and scope against the stored authorization) are always validated first; then a stopped record or tombstone is returned as saved: first wins, no profile or evidence read, no write, `never_permitted` never overwritten, the reply's entries and times not compared. That is a read-back, not new proof, and a profile broken after the stop cannot block it. Recovery without a fresh reply uses `launches.read`. |
| `launches.reschedule(store, job_id, due_at=, at=)` | Fenced, stop pending, `at ≥ fence.at`, `at < due_at ≤ at + 3600`; never moves `due_at` earlier (an older or replayed call returns the saved record). Stop or tombstone: no-op. |
| `launch_stop.create_resource(store, job_id, provider, launcher_id=, clock=, attempts=, max_seconds=)` | `permit`, then up to 3 creates with the same request, each after a fresh strict read followed by `clock()` (read after the record, so a slow read cannot carry an older time past `create_by`): a fence → `fenced`, `now ≥ create_by` → `expired`, never another call. Only `ProviderUnavailable` is retried; a reply not bound to the request's scope and name, or any other adapter error, propagates. Stores nothing about the create. |
| `launch_stop.cleanup(store, job_id, providers, at=, now=, budget=)` | One record (fresh strict read): `launches.expire` at `S` (unpermitted) or `VD` (permitted), rechecked atomically; a fence from another path is kept and acted on; no adapter → reschedule, `blocked`; before H → provider stop, reschedule to `min(H, backoff)`; from H → inventory, then `confirm_stop`, or stop and reschedule (`stopping`), or reschedule (`unproven` + code). Backoff `min(3600, max(60, (at − fence.at) // 2))`. |
| `launch_discovery.run_slice(store, providers, at=, now=, continuation=, …)` | `expiry.run_slice`'s structure over `benchmark_launches` (`kind == benchmark_launch`, `due_at ≤ cutoff`), one strict-validated document per page, `cleanup` per item. Storage interruptions back off (2^n, 8 failures); corruption, malformed pages and unexpected adapter errors raise `LaunchDiscoveryInterrupted` with the last consumed cursor. Reports `unproven`/`blocked` `{job_id, code}` and `overdue` (fenced over a day). |
| `launch_flow.settle_verification(store, session_id, hold_id, measured, at=)` | `stop_evidence` from the record: `never_permitted` → `never_launched`, `inventory_complete` → `stopped`; no record or no stop → `StopPending`, also after `VD`. A tombstone only replays an already settled hold. Then `budgets_v2.settle`, unchanged. |

Limits, stated plainly:

- **Adapters are trusted, not attested.** The validator refuses malformed, partial and mis-scoped
  replies; it cannot detect a complete reply that omits a billing resource or a false `terminated`.
  Safety rests on the reviewed provider contract and the reviewed adapter the descriptor binds. No
  real provider is claimed to meet the contract, and none is implemented.
- **Timeouts are cooperative.** Provider methods take `timeout_sec` (at most 30, and at most the
  remaining budget or `create_by − now`), which adapters must honor; the budget is checked between
  storage and provider calls and is not a process kill.
- **The record's weaker bound.** The validator checks `as_of ≤ checked_at + create_deadline_sec`; only
  `confirm_stop` knows the exact skew.
- **Cleanup is eventual and does not close leases.** Discovery stops compute after any fence (also
  `profile_revoked`, `worker_revoked`, `operator`); job leases are cancellation's concern. A stop that is
  never provable stays pending and is reported overdue; the hold stays reserved, or expires charged in
  full, until proof exists.
- **Known wiring gates, unchanged:** scheduling and acting on the read-only
  [integrity audit](integrity-audit.md) (phase `launches`), which reports missing or malformed `due_at` but repairs nothing, the
  Firestore composite index `(kind, due_at, __name__)`, and routing `budgets_v2.settle` only through
  the wrapper.

## Compaction (`launch_retention.py`)

`compactable(store, job_id)` returns `{eligible, code}` with no write. `compact(store, job_id)` repeats
the same pre-reads (it never accepts a caller's eligibility result). It then makes one launch
transaction whose callback reads only the record. That transaction writes the permanent tombstone
`{schema: 1, kind: benchmark_launch_tombstone, job_id}`. The tombstone has no session, times,
profile or reason.

Eligibility is **mechanical only**. It says the tombstone loses nothing a later call needs. When to
compact (the retention period, C1), who may ask, scheduling and routes are not here. Nothing deletes
or changes the job, budget ledger, profile, control or evidence. Those supporting records are
retained. Deleting them, and the closure contracts that deletion needs, are separate gates.

Every predicate below is monotonic, so a stale pre-read stays true:

| Proven | How |
|---|---|
| Launch | Strict `launches.launch`. Fenced, `stop` set (`never_permitted` or `inventory_complete`), session known. A stopped record **with a known session** never changes except by compaction. (A session-null `revoke_fence` placeholder can still gain its session once through `fence`, but such a record is refused as `session_unknown` and never proven.) So the transaction requires the current record to equal the proven one (`changed` otherwise). A concurrent tombstone is returned unwritten. |
| Job, present | Strict `completion_v2._job`. Either `cancelled`/`cleanup` without accepted evidence, or `done`/`error`, which means the evidence is published. It must be bound to the record's session, hold and resource, and to the authorization's grant ID, window ID, `S`, `VD`, worker, destination and deployment. A job lease must be the projection of the launch's start decision: `start` set (and so a permit) with the same lease ID and `started_at`. A `never_permitted` record has no start, so any lease refuses. A `start` without a job lease is allowed: the projection was interrupted and the queued job was then cancelled. |
| Job, absent | Refused for an authorized record: `authorize`'s pre-read saw the job, and jobs are not deleted before compaction. Allowed only for a never-authorized record whose ledger proof below holds. |
| Ledger | Strict `budgets_v2._ledger`, present. With a job, the session's verification hold must be `settled` (final). The ledger's admission time and deadline, its window and receipt, its terms and `H` must all equal the job binding's; each can be changed coherently in a ledger that still passes its own strict reader, so each is compared. The authorized envelope only needs `E ≤ H`. Without a job, the ledger must be fenced and must never have held the verification hold. Holds are never removed, and a fenced ledger refuses every new hold inside its own transaction. So every `completion_v2.create` snapshot, past or future, sees no hold, and no job can follow. |

Refusal codes are `launch_retention.CODES`, raised as `Retained(code)`. The message holds only the
code. The codes are:

| Code | Meaning |
|---|---|
| `absent`, `corrupt_launch` | No launch record, or one the strict reader refuses |
| `unfenced`, `stop_pending`, `session_unknown` | No fence, no stop, or a `revoke_fence` placeholder whose session is still null |
| `corrupt_job`, `job_missing`, `job_active` | Corrupt job; no job under an authorized record; job queued or running |
| `unpublished` | `finishing` with publication pending; publish first |
| `unpublishable` | `finishing` with publication `conflict`/`invalid`; permanent until an operator-resolution contract exists |
| `ledger_missing`, `corrupt_ledger`, `ledger_unfenced` | No ledger, a corrupt one, or (job absent) an unfenced one |
| `hold_open` | Verification hold `held` or `expired` |
| `hold_without_job` | A verification hold exists, in any state, without a job |
| `binding`, `changed` | Cross-document mismatch; record rewritten after the proof |

Malformed data is never overwritten. Storage errors propagate unchanged. A tombstone replays with no
write and reads neither the job nor the ledger.

**Still gated (closure and policy):**

- **`hold_without_job`.** A `completion_v2.create` whose pre-read saw the hold `held` (with `at < S`)
  checks nothing in its own transaction. It can commit a queued job after the cancellation, budget
  fence and settlement, with no deletion involved; a synchronized test shows this. These records stay
  until a job-side closure exists.
- **Deleting supporting records.** Both proofs need the job and ledger to be **kept**, and the two
  deletions open different doors:
  - **Job deletion.** While a terminal job exists, a stale `create` only replays it (`same(current)`).
    Once it is deleted, a delayed `create` whose snapshot saw the held hold could commit a new queued
    job under the tombstone. `begin` refuses a tombstone, so that job would get no lease through the
    start wrapper, but this is neither tested nor claimed safe here.
  - **Ledger deletion.** Recreating a verification hold needs more than job deletion. While the ledger
    exists, its hold entry is never removed, and `hold_verification` only replays it (or a fence
    refuses). Only deleting the budget ledger itself would let a delayed `hold_verification`, with its
    admission and receipt still present, recreate the ledger and a held hold.

  Before any job, ledger, admission or receipt deletion, a separate contract must close these.
- **No terminal state for `unpublishable`.** There is no defined operator resolution for accepted
  evidence that can never publish.
- **Not implemented here.** Profile, control and evidence compaction, account-deletion wiring, and
  the C1 retention period.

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

Stop, discovery and settlement, on both stores, with fake providers only
(`tests/benchmark_fake_provider.py`: a contract fake with provider clock offset, delivery delay,
visibility latency, name retention, absolute expiry and a billing log, plus negative controls that
violate the contract; the create deadline, `accepted_at` and inventory `as_of` use the provider
clock, while the billing log and absolute expiry use board (UTC) seconds, so billing ends by `VD`
whatever the skew): `tests/test_benchmark_launch_stop.py` (every malformed reply, horizon and skew
boundaries, first-wins, never_permitted and tombstones byte-identical, profile binding, validator
invariants, reschedule bounds and monotonicity, races, pure callbacks, lost responses, bounded create
with lost responses and fences between attempts, a create racing the fence, queued and past-deadline
creates, delayed visibility with a provider clock behind by the skew, absolute expiry, negative
controls, missing adapters and adapter errors, revocation leaving the lease; regressions: a permit
committed after cleanup's snapshot is never fenced early, `expire` vs `permit` races, a slow record
read past `create_by` sends no create, absolute expiry by UTC at ±60 s provider skew, readback after
the profile breaks),
`tests/test_benchmark_launch_discovery.py` (one pass, limits and cursors, corrupt pages, backoff,
reports, argument checks) and `tests/test_benchmark_launch_settlement.py` (no stop refuses after `VD`,
late proof replaces the full charge, the unchanged early rules, tombstone replay only, publication
after the fence).

`tests/test_benchmark_launch_retention.py` covers compaction on both stores:
- **Eligible:** `never_permitted` and `inventory_complete` stops; `cancelled`, `cleanup` and published
  `done`/`error` jobs; never-authorized records with a cancelled job and a settled hold; and the
  fenced, never-held ledger with no job, after which later `hold_verification`, `create` and `prepare`
  all refuse.
- **Retained:** every refusal code. Pending evidence is retained until published; `conflict`/`invalid`
  publication is retained permanently. Held, expired and settled jobless holds are all retained.
  Cross-document binding mismatches are refused:
  - **Ledger mismatches:** a ledger that passes its own strict reader but differs from the job in
    admission time, deadline, a coherently changed `H` (terms, hold amount and charge), or another
    receipt digest with its recomputed window.
  - **Authorization mismatches:** grant, worker, or `E > H`.
  - **Lease mismatches:** a job lease whose launch `start` has another lease ID or `started_at`, or
    no `start` at all, including a started job under a `never_permitted` stop.

  A `start` without a job lease (interrupted projection, then cancellation) compacts. No document
  changes on any refusal.
- **Replay:** a tombstone replays with no transaction and no job or ledger read, even with both
  deleted (test-only).
- **Races and delayed calls:** a concurrent tombstone after the proof; a rewrite after the proof;
  pure, single-document callbacks under forced replay; and compactions racing `fence`,
  `revoke_fence`, `confirm_stop` and `reschedule`. Delayed calls cannot resurrect the record:
  - An `authorize` replay of the fenced record, plus `permit`, `begin`, `expire`, `prepare` and the
    start wrapper.
  - A genuinely paused pre-fence `authorize`: its pre-reads saw the queued job and the held hold, and
    it is held before its launch transaction while the session is cancelled, settled and compacted.
    On release it meets the tombstone and refuses.

  A delayed `prepare` read-back carries the fence and writes nothing.
- **The jobless-hold gap:** a `create` paused after its pre-read of the held hold commits a queued job
  after cancellation and settlement, with no deletion. Compaction refused that record
  (`hold_without_job`), and it is still there.
- **Afterwards:** settled-hold replay; the integrity audit counts the tombstone, and due discovery
  omits it.
