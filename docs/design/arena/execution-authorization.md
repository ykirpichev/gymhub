# Execution authorization and launch fence — design for review

Status: proposal. Board-internal records and helpers are implemented in parts ([pricing
records](pricing-records.md), [profile controls](profile-controls.md), [launch records](launch-records.md));
nothing is routed, configured or enabled, and accepting it approves no rollout, provider, credential
or spend. Part of [C2](https://github.com/ykirpichev/gymhub/issues/131),
coordinated in [#123](https://github.com/ykirpichev/gymhub/issues/123); it does not complete #131. It fills
the release gates named in [verification window](verification-window.md): the pricing-profile/execution-
authorization registry, the launch fence and the fence/create/start race barrier. Existing gates stay
closed: freeze and admission refuse schema 2, the [compatibility gate](worker-compatibility.md) refuses
every benchmark job, and no route, scheduler or provider adapter calls the helpers below. No current
schema changes.

## Problem

1. `budgets_v2.hold_verification(envelope_micro_usd=E)` only refuses `E > H`. `E` is a caller number;
   no reviewed, immutable price stands behind it.
2. `budgets_v2.fence` writes a bit in `benchmark_budgets/{session_id}`. `completion_v2.create/start`
   read that ledger in a snapshot *before* their own job transaction. `Store.transact` owns one
   document, so a fence written after the snapshot does not stop a racing `create` or `start`, and
   nothing gates the provider create call.
3. `settle(stop_evidence=…)` takes the caller's word that the resource stopped or never launched.

No provider API joins a local transaction, and `due_page` is not a snapshot. So every barrier below is
either a single-document transition or a scan of a set that a single-document transition has frozen.

## Decision in one paragraph

Five board-internal record kinds. A **pricing profile** is an immutable, content-addressed price and
execution shape for one destination, written only with two **approvals** from distinct authenticated
admin principals over the same canonical candidate bytes; `E` is computed from it with exact integer
ceilings. Its **profile control** record registers, in one bounded document, every job that may ever be
authorized under it; revocation closes registration there and then fences exactly that frozen set.
A **launch record** `benchmark_launches/{job_id}` holds the frozen authorization, the single **permit**
(provider create), the single **start decision** (job lease, with frozen `started_at`), the **launch
fence** and the **stop confirmation**; it is the only linearization point for create and start.
**Pricing evidence** records hold the bounded source material behind a review. The budget fence and job
`cancel` keep their current meaning and are not launch barriers. Stop is proved only by the fence's own
state (no permit ever) or by a complete provider inventory past a fixed create deadline. Profile,
control and launch documents are never deleted: their payloads are compacted to permanent
[tombstones](#tombstones) that refuse every stale call, and none of these IDs is ever reused.

## Time values

Every stored or compared time (`at`, `now`, `valid_from`, `not_after`, `approved_at`, `captured_at`,
`authorized_at`, `start_by`, `deadline`, `issued_at`, `create_by`, `started_at`, `checked_at`, `as_of`,
`due_at`, fence and close `at`) is a non-bool integer of seconds with `0 ≤ t ≤ 2^53 − 1`; anything else
(bool, float, string, null where a time is required, out of range) refuses. Every derived value (`B`,
`units`, `E`, `VD + K`, `issued_at + CREATE_WINDOW_SEC`, `started_at + V`, `create_by +
create_deadline_sec`, backoff `due_at`) must also be `≤ 2^53 − 1` before comparison or storage
(`budgets_v2._bound` style, tighter), otherwise refused.

## Records

### Pricing profile `benchmark_pricing_profiles/{profile_id}`

```json
{"schema": 1, "kind": "benchmark_pricing_profile", "epoch": 0,
 "provider": "modal", "deployment_digest": "sha256:…", "destination_id": "dst_…",
 "shape": {"architecture": "amd64", "cpu_millis": 4000, "memory_mib": 16384, "disk_gib": 20,
           "gpu": null, "network": "none"},
 "images": ["sha256:…"],
 "price": {"unit_sec": 1, "unit_micro_usd": 300, "min_billed_sec": 60, "fixed_micro_usd": 0},
 "headroom": {"provision_sec": 120, "cleanup_sec": 300},
 "contract": {"create_deadline": true, "inventory_by_name": true, "absolute_expiry": true,
              "name_retention_sec": 2592000, "clock_skew_sec": 60, "visibility_sec": 300},
 "valid_from": 1767225600, "not_after": 1769904000,
 "evidence": {"source_digest": "sha256:…", "contract_digest": "sha256:…"},
 "approvals": {"candidate_digest": "sha256:…", "ids": ["pa_…", "pa_…"]}}
```

- `deployment_digest` was opaque in the schema-1 grant and profile. For this launch path it means
  `"sha256:" + H256(canonical deployment descriptor)`, the record retained (created once, no authority
  of its own, like evidence) at `benchmark_deployments/{digest}`:

  ```json
  {"schema": 1, "kind": "benchmark_deployment", "provider": "…", "destination_id": "dst_…",
   "adapter": {"name": "… ≤ 64", "artifact_digest": "sha256:…"},
   "task_units": {"memory_mb": "MiB" | "MB", "storage_mb": "MiB" | "MB"}}
  ```

  `adapter.artifact_digest` names an immutable reviewed implementation artifact (a pinned
  launcher/worker image digest or a source/deployment checksum), not a mutable label. The profile's two
  approvals bind the digest, so they approve the descriptor; there is no new approval. A profile whose
  digest has no retained descriptor, or whose descriptor names another provider or destination, never
  authorizes. The descriptor is a binding, **not worker attestation**: authenticated worker intake and a
  deployment allowlist remain gates. No existing schema changes.
- The **candidate** is the profile without `approvals`; `candidate_digest = "sha256:" + H256(canonical
  candidate)`. `profile_id = "pp_" + H256(canonical profile)`. Created once (absent → write; present →
  byte-equal or refuse, so a [tombstone](#tombstones) at the ID refuses), never updated. `epoch` lets an
  identical price get a fresh ID when a control record is full or the old ID is retired.
- `unit_micro_usd` is the whole shape's price per `unit_sec`, rounded up from component prices;
  `fixed_micro_usd` covers per-create charges. A profile names **one** `destination_id`; there is no
  destination class or registry. `images` is the closed set of verifier image digests the reviewed
  deployment runs on that destination.
- Writer: a board-internal function, called only from an admin path (not built). Its inputs are the
  candidate bytes and two approval IDs; it pre-reads both evidence records and both approvals (all
  immutable, so the snapshot stays valid) and refuses unless each approval's `candidate_digest` equals the
  recomputed one and their `principal_id`s differ. Workers, launchers, entrants and worker/participant
  cost reports never write or select a price, shape or contract flag.

**Bounds** (all non-bool integers; anything else refuses; times per [time values](#time-values)):

| Field | Bound |
|---|---|
| `epoch` | `0 ≤ · ≤ 2^20` |
| `unit_sec` | `1 ≤ · ≤ 3600` |
| `unit_micro_usd`, `fixed_micro_usd` | `0 ≤ · ≤ 10^9` |
| `min_billed_sec` | `0 ≤ · ≤ 86400` |
| `provision_sec`, `cleanup_sec` | `0 ≤ · ≤ 3600` |
| `cpu_millis` / `memory_mib` / `disk_gib` | `1..256000` / `1..2^21` / `1..16384` |
| `gpu` | `null` or `{"model": opaque ≤ 64 chars, "count": 1..16}` |
| `architecture`, `network` | `amd64`/`arm64`; `none` only |
| `images` | 1..16 distinct `sha256:` digests, sorted |
| `approvals.ids` | exactly 2 distinct `pa_` IDs, sorted |
| `clock_skew_sec` / `visibility_sec` | `0..300` / `0..900` |
| `name_retention_sec` | `≥ CREATE_WINDOW_SEC + clock_skew_sec + visibility_sec`, `≤ 31 536 000` |
| `valid_from`, `not_after` | `0 ≤ valid_from < not_after ≤ valid_from + 7 776 000` (90 days), each `≤ 2^53 − 1` |

**Envelope.** For task `T` (verify `V`), policy queue allowance `Q` and profile `X`:

```text
P      = provision_sec
K      = cleanup_sec
B      = P + Q + V + K
units  = (max(B, min_billed_sec) + unit_sec − 1) // unit_sec
E      = fixed_micro_usd + units · unit_micro_usd
```

Computed in exact integers under the [time-value](#time-values) bounds. `E > H` refuses. With
`unit_sec = 1`, `min = 0`, `fixed = 0` this is the window's formula. `E` is a reservation bound only:
never a measured cost, never in a result. A provider can bill more (late teardown, price change,
error); settlement records an overrun (window I6). No dollar cap is promised.

**Task match.** `authorize` refuses unless the task version's verifier descriptor and environment
match the profile: image digest `∈ images`; architecture equal; network required `none`; required CPU,
memory, disk `≤` the shape's; and the grant's
`deployment_digest` and `destination_id` equal the profile's. For the existing schema-1 task manifest,
CPU is `cpus · 1000` milli-CPU; the deployment must bind the task host's memory/storage units to the
profile's MiB/GiB before comparison (no silent MB/MiB conversion). Schema 1 supplies a GPU count but
no GPU model, so this initial matcher refuses nonzero task GPUs and non-null profile GPUs. A later
reviewed manifest/deployment binding must identify and compare GPU model and count before enabling
GPU authorization; no schema change is made here.

As implemented (`pricing.match_task`): "image digest `∈ images`" means **both** the verifier and the
environment image digests (conservative: importers pin both; the launched image is the verifier's).
Units come only from the descriptor's `task_units`: `cpu_millis = cpus · 1000`; MiB is taken as is; MB
becomes `ceil(n · 10^6 / 2^20)` MiB and `ceil(n · 10^6 / 2^30)` GiB (MiB storage: `ceil(n / 1024)`), all
exact integers bounded by `2^53 − 1`. No host storage cap is inferred; no current host enforces
`storage_mb`. The result is the frozen **launch spec**: provider, destination, deployment digest, the
task's pinned verifier image, and the **profile's** shape (what was priced), GPU `null`, network `none`.

### Pricing approval `benchmark_pricing_approvals/{approval_id}`

`{schema, kind, candidate_digest, principal_id, approved_at}`, `approval_id = "pa_" +
H256({candidate_digest, principal_id})`. Created once, never updated.

- `principal_id` is the board's own identity for the authenticated admin session making the request
  (the auth layer's resolved principal under `iap`, `app` or `local`), never a request field; a body that
  carries a reviewer, author or principal ID is refused. `GYMHUB_AUTH=dev` has no authenticated principal
  and cannot approve.
- The request carries the canonical candidate bytes; the board validates them (bounds, both evidence
  records present) and computes `candidate_digest` itself. An approval therefore binds the exact price,
  shape, contract flags, validity and evidence digests that the profile will contain.
- Two approvals are two distinct authenticated principals, not two people; one person holding two admin
  accounts defeats it. Admin roles, the approval endpoint and its UI are a later slice.

### Pricing evidence `benchmark_pricing_evidence/{digest}`

`{schema, kind, provider, captured_at, media_type ∈ {text/plain, application/json, text/csv},
note ≤ 1 KiB, body ≤ 192 KiB (base64)}` with `digest = "sha256:" + H256(body bytes)`. Created once,
never updated, retained while any non-tombstoned profile names it. Price evidence is the provider's
list or contract text; contract evidence is the staging test record for
[provider contract](#provider-contract) flags. Evidence carries no authority: re-creating deleted
evidence yields the same bytes and enables nothing, so it needs no tombstone.

### Profile control `benchmark_profile_controls/{profile_id}`

```json
{"schema": 1, "kind": "benchmark_profile_control", "profile_id": "pp_…",
 "members": ["bj_…"], "closed": null}
```

- `members`: sorted, distinct job IDs, at most `MAX_MEMBERS = 1024` (≈ 70 KiB). Never shrinks until
  [compaction](#tombstones), which happens only after every member is fenced.
- `closed`: `null` or `{reason ∈ {revoked, expired, retired}, at, operator_id}`; first close wins; after
  it `members` is frozen. `operator_id` is the authenticated principal for `revoked`, `board` otherwise.

| Operation | In the control transaction | Effect |
|---|---|---|
| `register(profile_id, job_id)` | profile exists (pre-read, immutable; a tombstone refuses) | absent → create with `[job_id]`; closed or tombstone → refuse; member → return; full → refuse (write a new `epoch`); else insert |
| `close(profile_id, reason, at)` | none | absent → create closed with `[]`; first close sets `closed`; later calls (or a tombstone) return it |

### Launch record `benchmark_launches/{job_id}`

```json
{"schema": 1, "kind": "benchmark_launch", "job_id": "bj_…", "session_id": "bs_…", "profile_id": null,
 "authorization": null, "permit": null, "start": null, "fence": null, "stop": null, "due_at": null}
```

`job_id = completion.job_id(session_id, None)`, so the record can be created from a session ID alone.
`profile_id` is null or the one profile this record is bound to; once set it never changes.
`session_id` is null only on the fenced placeholder `revoke_fence` creates (control members are job
IDs); a later `fence` fills it once and it must then derive `job_id`.

`authorization` (frozen; every field equals what the board re-derives):

| Field | Bound to |
|---|---|
| `grant_id` | the schema-2 job's `grant.id` (digests binding and grant) |
| `window_id`, `start_by`, `deadline` (`VD`) | copies of the job binding's window |
| `hold_id`, `resource_id` | `budgets_v2.verification_identity(session_id)` |
| `worker_id`, `destination_id`, `deployment_digest` | the grant; equal to the profile's |
| `profile_id`, `envelope_micro_usd`, `not_after` | the profile, recomputed `E ≤ H`, its `not_after` |
| `create_deadline_sec` | `clock_skew_sec + visibility_sec` from the profile contract |
| `authorized_at` | board time, `grant.issued_at ≤ authorized_at < start_by` (so `≥ s`) |
| `spec` | the frozen launch spec from the task match; `launch_request` builds the provider create from the record alone |

`permit`: `null` or `{launcher_id, issued_at, create_by}`, `create_by = min(start_by, issued_at +
CREATE_WINDOW_SEC)`, `CREATE_WINDOW_SEC = 300`. At most one, ever.

`start`: `null` or `{lease_id, started_at}`. At most one, ever. `started_at` is the job's start time;
`R = started_at + V`.

`fence`: `null` or `{reason, at, permitted, started}`, `reason ∈ {cancelled, account_deleted,
profile_revoked, worker_revoked, finished, expired, operator}`; `permitted`/`started` record whether a
permit/start existed when the fence committed. First write wins; never cleared.

`stop`: `null` or `{evidence ∈ {never_permitted, inventory_complete}, checked_at, as_of,
inventory_digest}`. Written once. `due_at` drives [discovery](#recovery-retention-and-deletion); `null`
once `stop` is set.

Validator invariants (every transition): `fence.permitted == (permit ≠ null)` and `fence.started ==
(start ≠ null)`; an unpermitted fence carries `stop = never_permitted` (`checked_at = fence.at`, `as_of`
and `inventory_digest` null) and `due_at = null`; `due_at` is `start_by` after authorize, `VD` after
permit and `≥ fence.at` once fenced and permitted. An `inventory_complete` stop needs a fenced,
permitted record, a `sha256:` digest and, with `H = create_by + create_deadline_sec`, `checked_at ≥
max(H, fence.at)` and `H ≤ as_of ≤ checked_at + create_deadline_sec` (the record does not store the
exact `clock_skew_sec`; `confirm_stop` enforces it from the profile when it writes). Every nested object is checked
for exact keys and field types (non-bool integer times, so `true` is never read as `1`) before any
field is compared; malformed data refuses as a contract error and is never overwritten. The stored
authorization keeps `authorized_at < start_by < deadline ≤ not_after`: with `cleanup_sec = 0`, `VD =
not_after` is allowed, as `VD + K ≤ not_after` is.

### Tombstones

Payload deletion never deletes the document. It replaces it, in one transaction on that document, with a
compact tombstone that keeps only opaque IDs:

| Document | Tombstone | Compaction precondition (in the same transaction, or monotonic pre-read) |
|---|---|---|
| launch record | `{"schema": 1, "kind": "benchmark_launch_tombstone", "job_id"}` | `fence` and `stop` set, session known; pre-read: job terminal and its accepted evidence published and the hold settled, all bound to the record; or, for a never-authorized record with no job, a fenced budget ledger that never held the verification hold. A hold without a job is retained ([implemented conditions](launch-records.md#compaction-launch_retentionpy)) |
| profile control | `{"schema": 1, "kind": "benchmark_profile_control_tombstone", "profile_id"}` | `closed` set; pre-read: the [revocation sweep](#profile-revocation-closure-barrier) returned for every member |
| pricing profile | `{"schema": 1, "kind": "benchmark_pricing_profile_tombstone", "profile_id"}` | pre-read: its control is a tombstone (`close(retired)` first if it never had one) and no non-tombstoned launch record names it |

- A tombstone means "fenced and stopped" (launch), "closed" (control) or "retired" (profile). Every
  transition treats it as the permanent refusal: `authorize`, `permit`, `begin`, `register` refuse;
  `fence`, `close`, `revoke_fence`, `confirm_stop` return without writing; the profile writer's create-once
  check refuses (not byte-equal). Nothing converts a tombstone back. A `begin` replay on a tombstone is
  refused: a job whose launch is stopped needs no recovered lease.
- Tombstones are kept forever. They hold no session ID, entrant, timestamps, prices or reasons, so
  account deletion and C1 retention do not remove them; the cost is ~100 bytes per job and per profile.
- Session, job and profile IDs are never reused: session IDs are minted fresh, job IDs derive from them,
  profile IDs are content digests (a re-approved identical price takes a new `epoch`). The tombstone
  enforces this even if an ID were replayed.

## Transitions

Pure `Store.transact` callbacks on the launch record. Every callback reads only its own document and
its arguments. Inputs from other documents are pre-read, and they are of two kinds:

- **Safety inputs** — only these may justify a permit or start decision: the profile, its evidence and
  approvals (immutable; a tombstone refuses) and control membership `j ∈ members(X)` (monotonic until
  compaction, which follows the sweep that fenced `j`). A stale snapshot of these stays true or is made
  harmless by a fence already committed on the launch record.
- **Advisory validation** — the job (exists, matching grant, `queued`), the live hold and the ledger
  fence. These change (a job is cancelled, a hold settles, a ledger is fenced), so a snapshot can be
  stale by the time the launch transaction commits. They only produce early refusals; safety does not
  rest on them. It rests on the launch fence plus the cancellation protocol: every path that cancels the
  job, ends the hold or fences the ledger before `start_by` first commits `launches.fence` on this
  document (see [cancellation](#cancellation--account-deletion), step 7 of
  [ordering](#launch-ordering-board-launcher), discovery); at or after `start_by` the transactions below
  refuse on their own clock check. So an `authorize`, `permit` or `begin` whose advisory snapshot went stale either commits
  before that fence (and the fence records `permitted`/`started` and drives stop) or after it (refused).

| Operation | Precondition in the launch transaction | Effect / replay |
|---|---|---|
| `authorize(session, plan, at)` | advisory pre-read: job with matching grant, live hold. Safety pre-read: valid profile, task match, `job_id ∈ control.members`. In txn: not a tombstone; `fence = null`; `profile_id ∈ {null, plan.profile}`; `authorization = null`; `at < start_by` | writes `authorization`, `profile_id`, `due_at = start_by`. Same plan → saved; different → conflict |
| `permit(job, launcher_id, at)` | `authorization` set; `fence = null`; `permit = null`; `at < start_by`; `at < authorization.not_after` | writes `permit`, `due_at = VD`. Same launcher → saved with **current `fence`**; other → conflict |
| `begin(job, lease_id, worker_id, at)` | `permit` set; `fence = null`; `start = null`; `worker_id = authorization.worker_id`; `at < start_by` | writes `start`. Same lease → saved with **current `fence`**; other → conflict |
| `fence(session, reason, at)` | none | creates if absent; first fence sets `permitted`, `started`; unpermitted → `stop = never_permitted`, `due_at = null`; permitted → `due_at = at`. Later calls (and a tombstone) return the first |
| `revoke_fence(job, X, at)` | none | `profile_id = Y ≠ X` → no-op (record can never hold an `X` authorization); else set `profile_id = X` and `fence(profile_revoked)` |
| `confirm_stop(job, inventory, checked_at)` | `fence` set, `permit` set, `stop = null`, [rule](#stop-confirmation) holds | `stop = inventory_complete`, `due_at = null`; same evidence → saved |
| `reschedule(job, due_at)` | `stop = null` | bounded backoff (≤ 1 h) |

No transition clears `fence`, replaces `permit` or `start`, removes `authorization`, rebinds
`profile_id`, clears `stop` or reverses a tombstone. All callbacks are idempotent under Firestore retries.

Implementation amendments (`launches.py`):

- **No backdated stage.** `authorize` needs `grant.issued_at ≤ at`; `permit` needs `at ≥
  authorized_at`; `begin` needs `at ≥ permit.issued_at`. A fence keeps the caller's board time and never
  refuses.
- **`begin(job, worker_id, grant_id, lease_id, at)`** checks worker and grant against the authorization
  before anything else, also on replay, so a wrong grant never consumes the single start decision.
- **Closed controls.** `authorize` also refuses a closed or tombstoned control (an early refusal; safety
  still comes from the sweep).
- **Replays are read-back.** If an authorization exists, `authorize` makes no pre-read: the same profile
  returns the saved record (after `S`, expiry or cancellation too), another refuses. Every replay
  returns the current fence; callers refuse to act on a fenced record.

### Launch ordering (board launcher)

1. Validate profile and task match; compute `E`; `budgets_v2.hold_verification(envelope_micro_usd=E)`.
2. `completion_v2.create(...)` (unchanged).
3. `controls.register(profile_id, job_id)`, then `launches.authorize`.
4. `launches.permit`. Call the provider only with a permit returned with `fence = null`, while the board
   clock reads `< create_by`.
5. Provider create: name = `resource_id`, provider-side create deadline = `create_by`, absolute expiry
   `≤ VD`, shape/image/destination from the profile. Lost response: retry the same name only if the
   re-read record is unfenced and the clock reads `< create_by`; otherwise look up by name only.
6. Worker start route (the **start wrapper**; `completion_v2.start` has no other caller):
   1. `launches.begin(lease_id, at = now)` with `now` the board clock. Refuse if it returns `fence ≠ null`.
   2. Projection: `completion_v2.start(lease_id, at = start.started_at)` (unchanged helper, frozen
      timestamp, so its `R` equals the launch record's). A lost response replays `begin` (same lease →
      same `started_at`) and the projection (same lease → same job).
   3. Read the board clock again (`now'`). Return the lease only if the projected job is `running` with
      this lease and `now' < lease.expires_at` (which is `≤ R`). Otherwise call
      `completion_v2.expire(at = now')` and refuse.

   Step 3 is needed because the helper's replay checks liveness at the `at` it is given: with the frozen
   `started_at` a lease always looks live (`started_at ≤ at < expires_at`), however old it is. The wrapper
   never hands a worker a lease on the strength of the historical `start` alone. These checks happen at
   `now'`; they do not bind a route or worker that pauses after them. A delayed response can reach a
   worker after the lease expired; its `renew`/`accept` check the current board time and are refused,
   and the provider create deadline and absolute expiry `≤ VD` are the backstops for physical execution.
7. When the job reaches `done`, `error`, `cleanup` or `cancelled`, the board calls
   `launches.fence(finished)` (or the cancel path does), so every launch ends in a fence. No path settles
   the hold before this fence.

### Cancellation / account deletion

1. `launches.fence(reason)` — the authoritative step; needs only the session ID.
2. `budgets_v2.fence(reason)` — refuses new holds (needs valid context; failure does not undo 1).
3. `completion_v2.cancel` if the job exists (absent → nothing to do; see below).
4. If `fence.permitted`: provider stop by `resource_id`; `confirm_stop` when the rule allows.

**What a caller may acknowledge, exactly:**

| After | Guarantee |
|---|---|
| step 1 | **Admission closed**: no authorization, permit or start decision commits later (same document). A permit issued before the fence may still produce a provider create until `create_by` (if `permitted`). A start decided before the fence may still be projected into the job (if `started`). |
| steps 1 + 3 | **Lease authority closed**: no job lease is issued or renewed, and no completion accepted from a fresh lease, afterwards. This is about authority only; **execution stop is separate**. A worker process that already received a lease, or a start response already in flight, can keep running until the provider stops the resource or absolute expiry; its `renew`/`accept` are refused. |
| `stop` set | **Execution stopped**: `never_permitted` (monotonic) or `inventory_complete`. Never inferred from a job state, a ledger fence, a released lock, or steps 1–3 while `permitted = true`. |

Why lease authority is closed after steps 1 + 3, in every order:

- *Job existed at step 3.* Projection and `cancel` are both job transactions, so exactly one order.
  Start-then-cancel → `cleanup`; `renew`/`accept` fail. Cancel-then-start → refused (`completion_v2.start`
  replays only a lease that is still `running`). A projection after `expire` at `S` is refused.
- *Job absent at step 3, or created later from a stale ledger snapshot.* A lease needs a projection,
  which the wrapper makes only after a `begin`; `begin` needs a permit, which needs an authorization,
  whose advisory pre-read saw the job. Jobs are not deleted while their launch record is not a tombstone,
  so a pre-read that saw the job happened before step 3 only if step 3 also saw it. Otherwise the
  pre-read, and therefore the `authorize` transaction, came after step 1 and was refused. So an absent job
  at step 3 has no pre-fence start decision, and no `begin` commits after the fence; a later-created job
  stays `queued` and is cancelled by `expire` at `S`.

### Profile revocation (closure barrier)

1. `controls.close(X, revoked)`. From this commit, `register(X, ·)` refuses, so the closed record's
   `members` list `L` is final; read it after the close commits.
2. For every `j ∈ L` (≤ 1024 launch transactions, any order, restartable): `revoke_fence(j, X)`.
3. When every call has returned, acknowledge **revocation closed** (optionally cache `swept_at` in
   the control record). Permitted records are reported **stop pending** until each has `stop`.

Proof sketch. A permit or start under `X` requires `authorization.profile_id = X`; `authorize` requires
a safety pre-read showing `j ∈ members(X)` (monotonic, so a stale read stays true) and `profile_id ∈
{null, X}` in its own transaction. `register` after the close refuses, so every job that can ever be
authorized under `X` is in `L`. For `j ∈ L`, once `revoke_fence(j, X)` commits the launch record is
either fenced (no later authorize, permit or begin — same document) or bound to `Y ≠ X` (never an `X`
authorization). Both are permanent, and survive compaction (a launch tombstone refuses everything; a
control tombstone refuses `register`).

Race: an `authorize` (or `permit`) has completed its pre-reads, then pauses; the control closes and the
sweep runs; then the paused transaction commits. Its `register` committed before the close (so `j ∈ L`,
and its launch transaction meets the fence) or after (refused). A paused `permit` belongs to an
authorized, hence registered, `j ∈ L` and meets the fence. If the permit committed before the fence,
the fence records `permitted = true` and the job is reported stop pending.

Cross-profile: a job may be registered under several profiles but its launch record binds one.
Revoking `X` while the record is still unbound fences it (conservative: an in-flight authorize under
any profile is lost, and the session is cancelled). Profile expiry uses the same steps with reason
`expired` (and `not_after` is checked inside `permit`, so expiry needs the sweep only for compaction).
The control record is a write hot spot of one write per launch; 1024 members bound its size and
contention. Worker revocation fences per job; a worker-wide "closed" acknowledgement would need the same
registration pattern keyed by worker and is **not** claimed.

### Stop confirmation

The board makes one lookup by name (`resource_id`) and records `checked_at` (board clock at receipt).
`confirm_stop` is accepted only if all of these hold, otherwise it refuses and discovery reschedules:

1. `fence` and `permit` are set and the profile contract has every flag below.
2. The response is **complete**: no error or timeout, no continuation token or truncation, a provider
   `as_of` time, and every listed entry in a known state (`pending`, `running`, `terminated`). Unknown,
   partial or malformed responses refuse.
3. **Horizon**: `as_of ≥ create_by + create_deadline_sec` and `as_of ≤ checked_at + clock_skew_sec`;
   `checked_at ≥ create_by + create_deadline_sec`.
4. Every listed entry is `terminated` (billing ended). Any `pending` or `running` entry refuses; the
   board issues a stop and retries.

`inventory_digest` digests the bounded response; `as_of` is stored.

As implemented (`launches.confirm_stop`, [launch records](launch-records.md#stop-discovery-and-settlement)):
the response is the trusted adapter's **normalized** inventory (states exactly `pending`, `running`,
`terminated`; `complete`, no continuation, `as_of`, scoped by provider, destination, deployment digest
and name; at most 16 entries, a conservative accepted bound and not a completeness claim). Mapping raw
provider states is the reviewed adapter's job, bound through the deployment descriptor; the normalized
reply is not independent attestation. `checked_at` is the board clock read after the reply. The
exact `clock_skew_sec` comes from a pre-read of the record's immutable profile, which must still bind
every frozen authorization field. Stop is first-wins: a later call validates its arguments (reply
shape and scope) and then returns a stopped record (or a tombstone) unchanged, with no profile read.
That is a read-back, not new proof; recovery without a reply reads the record. Discovery's expiry
fence is `launches.expire`, which rechecks the current due time in its transaction.

What this proves, and only this: **no new billable execution for this permit after `as_of`.** The permit
is the only one this launch will ever have and its `create_by` is immutable. Under the
[contract](#provider-contract), every create accepted under this name was accepted at provider time
`< create_by`, so it is in a complete response at `as_of ≥ create_by + visibility_sec` (with skew
margin); every listed one has stopped billing; and any create the provider processes later, queued or
retried, is past the deadline and refused before billing. The name's terminated entries may remain
listed; absence is not required and not claimed. Charges already accrued before termination are
settlement's concern (overrun, I6). Until confirmation, cancellation reports "admission closed, stop
pending"; the hold stays reserved; teardown at `VD` (absolute expiry) remains the backstop, charged in
full.

### Provider contract

A profile's `contract` flags may be true only with contract evidence (`contract_digest`). Any false
flag makes `authorize` refuse; this design does not authorize a provider without all of them, and it
asserts none of them of any provider.

| Flag | Contract the provider must give |
|---|---|
| `create_deadline` | each create carries an absolute deadline; any request — first attempt, queued, accepted-but-not-yet-provisioned, or retried — that the provider processes at or after it is refused **before any billable work** (no fixed or provisioning charge), with provider clock within `clock_skew_sec` of UTC |
| `name_retention_sec` (tombstone) | a name, once used, cannot create a second resource for at least this long, **including after the first is terminated**: a create with a used name returns the existing or terminated resource or refuses. Active-name uniqueness alone is insufficient (a replay before `create_by` but after stop would make a second billable resource) |
| `inventory_by_name` | lookup by name returns an error or a complete, untruncated response with a provider `as_of` time listing every resource and accepted create with that name accepted at provider time `≤ as_of − visibility_sec`, including terminated ones within retention, each in a state `pending`, `running` or `terminated`, where `terminated` means its billing has ended |
| `absolute_expiry` | the provider terminates the resource and stops billing at an absolute time `≤ VD`. Bounds cost; **not** stop proof by itself (a late create could still bill provisioning) |

A relative timeout satisfies none of these. Contract evidence must include provider documentation and
staging records for: a create with a past deadline (refused, no billing line); a create held past its
deadline in the provider's queue or retried after it (refused, no billing line); a same-name create
after termination (no new resource); inventory visibility latency and completeness (`as_of`, no
truncation); and billing end at `terminated`. These are provider calls and need their own approval; CI
tests use a fake provider implementing the contract.

**Impact on planned providers.** Nothing reviewed shows that Modal gives a server-side create deadline,
name tombstones or an as-of-complete inventory; the current staging path (`staging_limits.py`) passes a
relative `timeout`. The compute pool has no named idempotent create, create deadline or inventory. So
**no planned provider can be authorized under this design today**, and schema-2 verification stays off.
The pool server is ours and could implement the database parts of the contract, including name
tombstones. Executor-side creation-deadline and absolute-expiry enforcement remain unsolved;
see the proposed [pool execution contract](pool-execution-contract.md). Launching on a provider without the
contract would mean `stop` is permanently unknown (every hold charged in full, cancellation never
acknowledged as stopped); that is not proposed.

## Trust boundary

- **Board only** calls `authorize`, `permit`, `fence`, `revoke_fence`, `confirm_stop`, compaction,
  control and profile writers, as board code with the board's store credentials; none is an HTTP
  endpoint. The launcher holding provider credentials is board-side.
- **Admins** reach only the approval path (later slice), as authenticated principals; the board, not the
  request, names the principal.
- **Workers** authenticate with worker tokens (authenticated intake is still a gate) and reach only
  `start` (→ start wrapper), `renew` and `accept`, checked against `authorization.worker_id`.
  A worker-reported price, shape, cost or capability is never an input.
- **Direct database writers** can forge any of this; revoking legacy direct-store credentials before
  enablement applies to these collections too.

## Races

| Race | Outcome |
|---|---|
| Fence before hold/job | Fence creates the record with `stop = never_permitted`; authorize/permit/begin refuse. A job created from a stale ledger snapshot never gets a lease and is cancelled at `S`. |
| Fence vs `permit` / vs `begin` | Same document: one order. `fence.permitted` / `fence.started` record it. |
| Fence after permit, before provider create | Permit won; the create can still happen until `create_by`. Stop pending until the confirmation horizon. |
| Fence after `begin`, before projection | Start decided pre-fence (`started = true`); the wrapper refuses a `begin` returned with a fence; a projection that already ran vs `cancel` resolves in the job document (above). |
| Stale `begin` replay | Wrapper returns no lease whose `expires_at ≤ now'`; it expires the job instead. |
| Advisory snapshot stale in `authorize` | Safety from the launch fence (cancellation and finish fence first); see [transitions](#transitions). |
| Ledger snapshot races in `create`/`start` | Irrelevant to launch: no permit/start decision without the launch record. |
| Lost create response | Same-name retry while unfenced and `< create_by`; else lookup. Name tombstone makes a replay after stop harmless. |
| Lost permit / begin response | Replay returns the saved permit / start decision with the current fence. |
| Revocation vs authorize/permit | [Closure barrier](#profile-revocation-closure-barrier). |
| Delayed call after payload deletion | Hits a [tombstone](#tombstones): `register`, `authorize`, `permit`, `begin` and the profile writer refuse; nothing recreates an open control, a profile or an unfenced launch record. |
| Worker death | Job `expire` → cancelled/cleanup → `fence(finished)` → stop and confirm. |
| Cancel vs accept | Job transaction decides as today; accepted evidence publishes after any fence and after `VD`. |
| Corrupt Arena context | Launch fence, revocation sweep and stop confirmation need only IDs; budget fence and settlement fail closed. |
| `VD` passes, no `stop` | Discovery fences (`expired`) any unfenced record; hold expires charged in full; late settlement replaces the charge once `stop` exists. |

## Use of the existing helpers

No current helper or schema changes meaning, and none enforces this protocol today; their internals
stay as they are and stay unrouted:

- `hold_verification`: unchanged; the caller computes `E` from a profile. It still does not store or
  authenticate `E`; the launch record does.
- `completion_v2.*`: unchanged job bytes. `start` is called only by the start wrapper, as the projection
  of `begin` with the frozen `started_at`, followed by the wrapper's current-time check. Until the
  wrapper is its only caller (route wiring is gated), `start` can run without a permit or start
  decision, and its replay accepts a historical `at`.
- `budgets_v2.settle` keeps requiring caller `stop_evidence` and stays an unrouted trusted helper.
  `launch_flow.settle_verification` derives it from a launch-record snapshot (`stop` is monotonic) and
  is meant to be its only caller for verification holds; until routes are wired that is a wiring
  gate, like `completion_v2.start`. Early settlement of a job-less hold on `never_permitted` would
  change window acceptance test 12 and is still refused.

## Recovery, retention and deletion

- **Discovery.** Bounded `due_page` over `benchmark_launches` with `due_at ≤ at` (repeat passes per
  [recovery pages](recovery-pages.md); discovery needs no completeness claim because every transition
  it makes is also reached by its owner path). Unpermitted at `start_by` → `fence(expired)`. Permitted,
  unfenced at `VD` → `fence(expired)`. Fenced and permitted → provider stop by name, then `confirm_stop`
  at the horizon or `reschedule`. Reads no ledger, journal or job. Malformed `due_at` is reported, not repaired,
  by the read-only [integrity audit](integrity-audit.md). Discovery stops compute after every fence reason, including
  `profile_revoked`, `worker_revoked` and `operator`; it never closes a job lease (that is
  cancellation's step 3), so a lease issued before the fence stays valid until it expires. Cleanup is
  eventual: a provider whose inventory never proves the stop leaves the record stop pending, reported
  as overdue; it is never compacted and its hold is never released early.
- **Retention.** Payloads are kept at least until their [compaction precondition](#tombstones) holds;
  how long after that follows budget-ledger retention (C1). Compaction to a tombstone is the only
  deletion of a profile, control or launch document; tombstones are permanent and are not part of the
  C1 decision. Evidence is deleted outright once no non-tombstoned profile names it. A schema-2 job
  document is not deleted while its launch record exists and is not a tombstone (the lease-closure
  argument relies on job existence being monotonic until then). None of these names an entrant.
  `launch_retention.compact` decides mechanical eligibility only and keeps the job and budget ledger.
  Their deletion after compaction needs its own closure contract. Deleting the job would let a delayed
  `completion_v2.create`, whose snapshot saw the held hold, commit a new queued job. Recreating a hold
  would further need the budget ledger itself deleted. That contract is not implemented.
- **Deletion.** Account deletion runs cancellation, waits for `stop` and publication of accepted
  evidence, then compacts the launch record; never compacts one with `stop = null`. Access removal is
  immediate.

## Acceptance tests (implementing slices)

1. Profile ID is the canonical digest; other bytes for the same ID refused; every bound in the table
   at limit accepted and limit ± 1 refused; bools, floats and strings for any integer or time field
   refused; times `0` and `2^53 − 1` accepted, `−1` and `2^53` refused; any derived value `> 2^53 − 1`
   refused; missing evidence refused.
2. Approvals: one approval, two approvals from the same principal, approvals over a different candidate
   (any byte changed), a request body naming a principal, and `GYMHUB_AUTH=dev` are all refused; two
   approvals from distinct authenticated principals over the same candidate write the profile.
3. Envelope: window example (`300 · 2820 = 846 000`), `unit_sec = 60` rounding, `min_billed_sec > B`,
   fixed fee, `E = H` accepted / `H + 1` refused.
4. Task match: each mismatch (image, architecture, network, CPU/memory/disk above shape, nonzero task GPU or non-null profile GPU, deployment, destination) refuses `authorize`; so do any false contract flag, `t < valid_from`,
   `VD + K > not_after`, and a job not in `members`.
5. Control: register after close refused; 1025th member refused; concurrent register/close (16 rounds,
   SQLite and Firestore emulator) — every committed member is in the final list.
6. Revocation race scripted: authorize/permit pre-read, close, full sweep, then the paused transaction
   → refused; a permit that committed first → `permitted = true`, stop pending. `revoke_fence` on a
   record bound to another profile is a no-op.
7. One permit, one start: concurrent calls commit once; replays return saved values with the current
   fence; `begin` without a permit, with another worker, after a fence or at `≥ start_by` refused.
8. Fence vs permit and fence vs begin, concurrently, 16 rounds on both stores: one order, and
   `permitted`/`started` match it.
9. Start wrapper: `R = started_at + V`; projection after `cancel` or `expire` refused; cancel after
   projection → `cleanup`; a `begin` replay returned fenced → no lease; a replay at `now' ≥
   lease.expires_at` → job expired, no lease returned (although the helper alone accepts it).
10. Lease closure with absent job: fence, cancel-if-exists on no job, then `completion_v2.create` from a
    stale ledger snapshot → authorize refused, wrapper returns no lease, job cancelled at `S`. Advisory
    staleness: hold settled or job cancelled after `authorize`'s pre-read but before its transaction,
    with the fence committed first → refused.
11. `confirm_stop` refused before the horizon, unfenced, unpermitted, twice with different evidence, and
    for responses that error, time out, carry a continuation token, lack `as_of`, have `as_of` beyond
    `checked_at + clock_skew_sec` or before the horizon, contain an unknown state, or list a `pending` or
    `running` entry; accepted for a complete response whose entries are all `terminated`. Fake provider:
    past-deadline, queued-past-deadline and same-name-after-stop creates produce no resource and no
    billing.
12. Tombstones: after compaction, `register` refuses (no open control recreated), the profile writer
    refuses the original bytes, `authorize`/`permit`/`begin` refuse, `fence`/`close`/`revoke_fence`
    return without writing; delayed calls scripted from pre-reads taken before compaction all refuse;
    compaction refused while its precondition fails; tombstones hold only the listed fields.
13. Accepted evidence publishes after a launch fence, a budget fence and `VD`.
14. Forced callback retries are pure; only ABORTED retried; no callback reads another document;
    records ≤ 256 KiB at `MAX_MEMBERS`.

No test calls a real provider, launches a verifier or runs a schedule.

## Implementation sequence

1. `pricing.py`: profile/approval/evidence validators, content ID, envelope, task match; tests 1–4
   (approvals as board functions taking an authenticated principal; no endpoint).
2. `launches.py` and controls: records, transitions and tombstones; tests 5–8, 11, 12, 14 on SQLite and
   the emulator.
3. Start wrapper/projection, finish fence, revocation sweep, discovery, compaction; tests 9, 10, 13.
   Still no route.
4. Separate review: settlement `stop_evidence` from the launch record.
5. Later slice: admin roles and the approval endpoint.
6. Per provider, separately approved: contract evidence (staging calls), credentials, rollout, spend.

## Unresolved decisions (owner)

- **Provider contract.** Whether and how Modal, or the pool server (its own design), can give
  `create_deadline`, name tombstones and as-of-complete inventory. Until one does, nothing launches.
- **Stop-unknown launches.** Whether to ever launch without the contract, accepting permanently unknown
  stop and full charges. Not proposed.
- **Retention period** for payloads (launch, control, profile, evidence) after their compaction
  precondition holds follows the open C1 decision. Tombstones are not part of it.
- **Operator staffing.** Two distinct authenticated principals per profile is the default; running with
  one admin would be an explicit owner exception.
