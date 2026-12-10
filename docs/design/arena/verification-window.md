# Post-submission verification window — design for review

Status: implementation steps 1–3 exist as board-internal helpers (see [Current implementation](#current-implementation));
nothing is enabled, and accepting this design enables nothing:
deployment, configuration and spend approval are separate decisions. Tracks
[C2](https://github.com/ykirpichev/gymhub/issues/131), coordinated in
[#123](https://github.com/ykirpichev/gymhub/issues/123). It builds on [budgets](budgets.md),
[completion protocol](completion-protocol.md), [completion storage](completion-storage.md),
[admission](admission.md) and [result persistence](result-persistence.md). The
[compatibility gate](worker-compatibility.md) continues to refuse every benchmark job.

## Current implementation

`contracts.edition_policy` accepts strict schema-1 or schema-2 policy records;
`verification_terms` validates a referenced task's window and returns its frozen
numeric terms. Draft save/edit/replay works for v2 policies. Pure result replay can
validate those policies and keeps the existing ranking math and scoped ID formulas.
No general schema-1 header was widened for other record kinds.

`editions.freeze` validates every referenced task and window, then explicitly
refuses schema 2. `admission._context` also refuses it, including manually written
frozen records, so legacy budget/completion creation cannot bypass the missing v2
reserve. There is no flag to lift these gates. Tests exercise policy bounds, unchanged v1 bytes, draft idempotency/stale edits,
pure replay and freeze/admission refusal on SQLite and the Firestore emulator.

### Budget ledger schema 2 (implementation step 2)

`gymhub/envtasks/benchmarks/budgets_v2.py` is a board-internal module with no route, scheduler,
dispatcher or provider call. Freeze and admission still refuse schema 2, so a v2 session can exist only as
a synthetic test fixture (`tests/test_benchmark_budgets_v2.py::seed`). What it does:

- **Context.** `admission._frozen_context(..., schema=2)` is a private read validator. It returns the
  schema-1-shaped context plus the policy and task, and re-checks `Q + V <= 21600`. `admission._context`
  is now a strict schema-1 wrapper around it, so `reserve`, `persistence`, `budgets` and `completion`
  still refuse v2 sessions with "schema 2 admission is not enabled". `budgets._admitted` (shared with v1,
  behavior unchanged) checks the bound admission and immutable intent. `terms` come from
  `contracts.verification_terms`. Before the transaction, each call validates the result journal
  (`persistence._journal`) and derives the receipt window from it. The callback is pure over that
  snapshot and the budget document, with no cross-document reads and no claim of atomicity across
  documents. A ledger whose caps, times, terms or window differ is refused, never repaired. A v1
  ledger under a v2 session, and the reverse, are refused. Nothing is migrated.
- **`hold_workspace`**: I1 (`K + a + H·(1 − n_v) <= C`), `admitted_at <= t < D`, lease ≤ 3600 s clamped
  to `D`, at most 63 workspace holds. The verification hold key and resource ID are reserved.
- **`hold_verification(envelope_micro_usd, at)`**: the amount is exactly `H`. Job ID, hold key, hold ID
  and resource ID are derived (`verification_identity`). It needs a receipt, `n_v = 0`, no fence and
  `s <= t < S`, then checks I2 (`K + H <= C`), opens the window once and sets `expires_at = VD`.
  The envelope argument is the caller's already-validated `E_T,X`. It is refused only if `E > H`; it is
  neither stored nor authenticated. **No pricing-profile or execution-authorization registry exists yet.**
- **`fence(reason, at)`**: creates the ledger if absent. The first reason and time are kept; later calls
  return them unchanged. It refuses every new hold, including before any hold or window exists.
  It cancels no job and stops no resource.
- **Replays** of an existing hold key return the same hold, also after `S` or a fence. The result
  carries `fence`. A replay recovers accounting only and does not authorize a launch.
- **`settle(..., stop_evidence="stopped" | "never_launched")`**: the caller must state stop evidence. It is
  not stored or verified here. Workspace settlement is as in schema 1. **Verification settlement
  before `VD`** needs a validated schema-2 completion job snapshot (step 3 below) read before the
  budget transaction, in a state that can never execute again: `cancelled`, `cleanup`, `finishing`
  (accepted evidence) or terminal. A missing, queued, running or corrupt job is refused, and
  `never_launched` is refused for a job that started. Otherwise the hold stays reserved and is charged
  in full once it expires at `VD`; late settlement at or after `VD` replaces that charge and reads no
  job. A different second settlement conflicts. Because early settlement is now reachable, the ledger
  validator no longer treats a stored verification settlement before `VD` as corrupt by itself; a
  privileged rewrite of the ledger is not detectable from that document alone (acceptance test 12).
- **`teardown`**: lists expired holds, held workspace holds at `D`, the verification hold at `VD`, and
  every held hold once fenced, each with `kind` and `job_id`. Listing is not cleanup. Provider cleanup
  by resource ID (the hold key) must not depend on this ledger, whose reads fail closed on corrupt context.
- **`usage`/`read`**: the schema-1 totals and `over` (aggregate only), plus `by_kind`,
  `overrun_micro_usd`, `reserved_micro_usd`, `window` and `fence`. Model spend stays `null` until
  declared (`declare_model`, as in schema 1).
- Every derived stored value (`S`, `VD`) must fit in a signed 64-bit integer before it is written.
  Records are canonical (size/depth bounded), and every operation re-validates the full ledger.

### Completion job schema 2 (implementation step 3)

`gymhub/envtasks/benchmarks/completion_v2.py` is board-internal, with no route, scheduler, dispatcher,
provider or executor call. Freeze and admission still refuse schema 2, so a v2 job exists only from
synthetic fixtures (`tests/test_benchmark_completion_v2.py`). What it does:

- **Scope.** Only the initial verdict (`expected_head = None`, reason `initial`) and one grant.
  `create` refuses any parent or other reason; there is no reverification, replacement, grant list or
  transition back to `benchmark_queued`.
- **Records.** `schema: 2`, `requires = {benchmark: completion@2}`, `action = benchmark_verify`. The
  binding adds `window {window_id, start_by, deadline, queue_sec, grant_micro_usd}`, re-derived from
  the receipt on every read. The grant adds `start_by = S` and fixes `expires_at = hold_expires_at =
  verification_deadline = VD`; `authorization.expires_at` must equal `VD`. The grant ID digests
  `{schema: 2, binding, grant}`. The lease adds `run_deadline = started_at + V`. Job, hold and resource
  IDs are the unchanged derived identities (`budgets_v2.verification_identity`); the resource ID is
  the hold key. `completion._job` rejects these jobs and `completion_v2._job` rejects schema-1 jobs.
- **Transitions.** `create` needs `s <= hold.held_at <= t < S`; `start` needs `t < S` and fixes `R`;
  `renew` sets `max(old, min(t + lease, R))` only while the lease is live; `accept` needs
  `t < lease.expires_at <= R`; `expire` cancels a queued job at `S` and moves running work to cleanup
  at its lease expiry. `cancel` is as in schema 1.
- **Context.** `create`, `start`, `renew` and a fresh `accept` take a validated snapshot before the
  job transaction: schema-2 admission (`persistence._context_v2`), journal and receipt, budget
  context and ledger. The job binding must equal what it derives, the journal must have no verdict,
  the ledger must be unfenced and the verification hold held and live. The fence check on `renew`
  and `accept` is more conservative than this design requires. **These are cross-document reads,
  not a fence/create/start atomic barrier**; a fence written after the snapshot does not stop a
  racing transition. Authenticated execution and the race barrier remain separate release gates.
- **Stopping and recovery do not need a healthy ledger.** `cancel`, `expire`, an exact `accept`
  replay (same digest, worker and lease) and `publish` read no budget ledger. Accepted evidence
  stays recoverable and publishable after the lease, `R`, `VD`, cancellation or a fence; a fresh
  acceptance after any of them is refused.
- **Publication** reuses the schema-1 typed, bounded metadata (`completion._guarded`/`_publish`)
  through a private schema-2 journal entry, `persistence._append_v2`. `persistence.append`, `receive`
  and `read` still refuse schema 2. A context that no longer validates is a typed
  `invalid_publication`; no exception text is stored.
- **Shared private primitives.** `completion._evidence` (accepted/publication consistency) and
  `completion._guarded` were extracted from the schema-1 code without changing its behavior or bytes.
- **Publication discovery.** `recovery.run_slice` dispatches each discovered record by its own
  schema: 1 to `completion`, 2 to `completion_v2` (reader and publisher). Accepted schema-2 evidence
  is republished after `VD`, cancellation or a fence without a ledger read. Any other schema, or a
  record failing its schema's validation, stops for an operator with the last cursor retained
  ([recovery slices](recovery-slices.md#schema-dispatch)). The query and continuation format are
  unchanged. Tested only on synthetic schema-2 records.
- **Expiry discovery.** `expiry.run_slice` scans one caller-named phase: queued jobs due at
  `grant.start_by` or running jobs due at `lease.expires_at`, schema 2 only (`requires.benchmark =
  completion@2`). It applies the unchanged `expire` by job ID with no ledger read, and has its own
  per-phase continuation and bounds ([expiry slices](expiry-slices.md)). A lease renewed or a
  completion accepted after the query is left as it is. Records with missing or malformed due
  fields can evade the range query; malformed values returned by the backend fail closed. Tested only on synthetic schema-2 records.

Still not implemented, and still release gates: the pricing-profile/execution-authorization registry
and the launch fence, the fence/job creation/start race barrier, authenticated execution intake,
scheduling and acting on the read-only [integrity audit](integrity-audit.md) that reports jobs whose
due fields evade the expiry query (it repairs nothing), bounded discovery of terminal
jobs and of sessions past `VD` with open holds to tear down and settle (neither publication recovery
nor expiry discovery does this), the scheduler and alerting for both slices, provider cleanup inventory,
deletion/retention barriers, and v2 freeze/admission themselves. Early verification settlement uses the job snapshot
above; provider-stop proof is still only the caller's assertion. The pricing profile, execution authorization,
per-profile registration/revocation closure, launch fence, start decision and the provider create-deadline
contract that stop proof needs are proposed (not implemented) in [execution authorization](execution-authorization.md);
no planned provider is shown to meet that contract.

## Problem

Today a verification can't outlive the participant attempt:

- `admission.bind` fixes the attempt deadline `D = min(bound_at + wall_sec, ends_at)`.
- `persistence.receive` accepts the first receipt only if `bound_at <= s < D`.
- `budgets.hold` refuses a hold at or after `D` and clamps every hold to `expires_at <= D`.
- `completion.create` sets `verification_deadline = min(D, s + verify_sec)` and requires
  `hold_expires_at <= D`.

So a receipt accepted at `s = D - 1` leaves one second of verifier time. `budgets.teardown` also lists every
open hold for teardown once `D` passes, which would kill a verification that is still running. The attempt
can also spend the whole compute cap on its workspace, leaving nothing for the verifier.

This design adds a small, versioned **first-verification window** for each session, with exactly one
execution grant. Its bounds come only from the frozen edition policy, the immutable task version and the
session's accepted immutable receipt. It doesn't move `ends_at`, `D`, the admission window or the
submission window, and it doesn't change the meaning of any existing policy digest, ledger, intent,
journal or job.

Out of scope for rule `post-submission-window@1`, and each left to a future, separately reviewed rule (see
[Future rules](#future-rules-not-in-post-submission-window1)):

- replacement grants (a second execution after a lost lease or an unclaimed grant);
- reverification (a verdict on an existing parent), before or after `D`.

## Summary of the proposal

1. **Opt-in policy version.** Edition policy schema 2 adds one required key, `verification`. Schema 1
   policies keep their bytes, digests and semantics: no window, single grant, everything bounded by `D`.
2. **One grant, one window from the receipt.** For a schema-2 session with receipt time `s`, task
   `verify_sec = V` and policy `queue_sec = Q`: the start allowance ends at `S = s + Q` and the window at
   `VD = s + Q + V`. The single grant must start before `S`, and the execution then has a hard runtime
   deadline `R = started_at + V <= VD`. The verification hold and the grant both last until exactly `VD`,
   so neither can cut that time short. `VD` may be later than `D` or `ends_at`.
3. **One cap, with a reserve for one hold.** `compute_micro_usd = C` still caps everything. Until the
   verification hold exists, workspace holds must leave `H = grant_micro_usd` free. `H` is a fixed,
   reviewed amount that covers the verifier's whole billable envelope; the hold always reserves exactly `H`.
4. **Versioned records.** Budget ledger schema 2 adds hold kinds, window terms and a creation fence.
   Completion job schema 2 adds the window to the binding, a start deadline to the grant and a runtime
   deadline to the lease. Schema-1 helpers reject schema-2 documents and the reverse, and nothing is migrated.
5. **No replacement, no reverification.** `max_grants` must be exactly `1` and both reverification fields
   exactly `0`. There is no replacement transition, API or grant history.

What the window does and doesn't promise: it guarantees that an accepted receipt's single verifier, if it
starts in time, is not cut off by `D`, `ends_at`, the hold expiry or the grant expiry before `V` seconds
have passed, and that (absent measured overruns) the ledger can fit its hold. It does not promise that a
worker or provider has capacity, that the verifier starts, that its lease survives, or that it produces a
verdict.

## Schema changes

### Edition policy schema 2 (`contracts.edition_policy`)

Schema 2 has exactly the schema-1 keys plus `verification`:

```json
"verification": {
  "rule": "post-submission-window@1",
  "queue_sec": 600,
  "max_grants": 1,
  "grant_micro_usd": 1000000,
  "reverification": {"max_per_session": 0, "compute_micro_usd": 0}
}
```

Validation (all integers, fail-closed; every bound is frozen by the rule, never configuration):

| Field | Rule |
|---|---|
| `rule` | exactly `post-submission-window@1` |
| `queue_sec` (`Q`) | `60 <= Q <= 3600`: the one queue/start allowance, measured from the receipt |
| `max_grants` | exactly `1` under this rule. The key exists so a future rule can change it; this one can't. |
| `grant_micro_usd` (`H`) | `1 <= H <= budget.compute_micro_usd = C <= MAX_MICRO_USD = 2^53 − 1` |
| `reverification` | both fields exactly `0` under this rule |

The edition **freeze** checks `Q + V_T <= MAX_WINDOW_SEC = 21600` (6 h) for every
referenced task. `admission._context` re-checks this bound. Policy validation checks the numeric
reserve `H <= C`. Neither freeze nor admission promises an affordable, available executor.
The billable-envelope check belongs to trusted execution authorization before a hold/provider launch
(see [Sizing H](#sizing-h)); it is not a hidden mutable input to the policy digest.

Compatibility:

- The schema-1 validator stays byte-for-byte the same. A schema-1 policy digest always means "no window".
- `contracts._header` currently hard-codes schema 1. The implementation needs a versioned header check
  that accepts `{1, 2}` for `benchmark_edition_policy`. Budget/completion dispatch gets separate
  kind-specific schema-2 readers in its later slices; no generic widening of all schema-1 readers.
- The edition record (`benchmark_edition`, schema 1) is a container, so its schema doesn't change. The
  policy's own `schema` decides the behavior.
- **Admission records have the same shape, not the same bytes.** The context and intent carry the
  schema-2 policy digest. Identity formulas stay unchanged: the ledger hashes `(edition_id, entrant_id,
  task_version_id)`, the reservation key hashes the request key, and the session hashes ledger/request
  IDs. The policy digest is validated context, not an extra ID salt. Adopting the rule requires a new
  edition ID because frozen editions cannot change; request-key hashes may repeat within their separate
  ledger scopes. Admission needs no new fields, but must accept the schema-2 validator. Existing v1
  records retain their bytes and identities.
- **`results.replay` needs integration.** It calls `c.edition_policy(policy)` (`gymhub/envtasks/benchmarks/results.py`),
  which today accepts only schema 1. It must call the versioned validator, so that a schema-2 edition can be
  replayed at all. The ranking math and the `starts_at`/`ends_at`/`attempt_limit` comparison don't change.

### Sizing H

`H` must cover the most the single verifier can bill, not what a participant chooses. For the executor
class `X` that will run task `T`, using a **trusted, reviewed pricing record** (an operator-reviewed table of
executor classes with an integer `rate_micro_usd_per_sec`, resource shape, provisioning headroom `P_X` and
cleanup headroom `K_X`; never supplied by a participant or a worker report):

```text
E_T,X = rate_X · (P_X + Q + V_T + K_X)       (exact integers, rounded up, refused if >= 2^53)
```

- `P_X` covers billing before `start` (provisioning, image pull) and `Q` covers the whole queue allowance,
  because a resource may be billed while queued. `V_T` covers the full runtime. `K_X` covers the time from
  `VD` (or an earlier stop) until the provider confirms the resource is gone.
- Before authorizing an executor for a task, the board must establish `H >= E_T,X`. An edition can
  freeze without such an authorization, but cannot launch an unaffordable verifier.
- At verification hold time, the board recomputes `E_T,X` for the executor class named in the board's
  authorization, from the immutable pricing profile bound to that execution authorization, and refuses the hold
  if `E_T,X > H` or the class is not approved. A cheaper amount is never accepted: the hold amount is exactly `H`, so the caller has no
  amount to choose. The hold is accounting only; it does not store or approve the executor class.
  Recovering a hold for another proposed executor never skips the immutable authorization/profile check
  at launch.
- The profile must bind the resource shape, deployment, rate, billing granularity/rounding and finite
  provisioning/cleanup headroom. Its immutable identity must be retained with the execution authorization
  and revalidated before launch; a mutable price table or a worker-claimed cost is insufficient. The
  profile/authorization storage schema, validity rules and launch fence are separate reviewed release
  prerequisites, not supplied by this policy/ledger design. If a provider cannot supply a bounded cost
  envelope, this rule does not authorize its launch.
- **This is accounting, not provider-side enforcement.** The hold reserves ledger budget; it doesn't stop
  the provider from billing more. Hard limits (an execution timeout at `R`, deleting the resource after
  `VD`, provider-side spend caps) are the executor's job and an enablement gate. When a provider bills more
  than `H`, the measured settlement records it (see I6).

### Budget ledger schema 2 (`benchmark_budgets/{session_id}`)

Schema-2 sessions use schema-2 ledgers. Schema-1 sessions keep schema-1 ledgers. Using either kind of
ledger for the other kind of policy is refused, and no ledger is upgraded in place.

```json
{
  "schema": 2, "kind": "benchmark_budget", "session_id": "bs_…",
  "caps": {"compute_micro_usd": 5000000, "model_micro_usd": 0},
  "admitted_at": 10000, "deadline": 13600,
  "terms": {"rule": "post-submission-window@1", "verify_sec": 1800, "queue_sec": 600,
            "max_grants": 1, "grant_micro_usd": 1000000},
  "window": null,
  "fence": null,
  "holds": {"<hold_id>": {"state": "held", "kind": "workspace", "job_id": null,
                          "resource": "…", "micro_usd": 0, "held_at": 0, "expires_at": 0,
                          "settled_at": 0, "measured": null, "charged": 0}},
  "model": {}
}
```

- `terms` is derived from the frozen policy and task when the ledger is created. Every operation
  re-derives it and refuses a mismatch, the same way `caps`, `admitted_at` and `deadline` are checked.
- `window` is `null` until the verification hold. The hold derives it from the result journal's immutable
  receipt (`persistence._journal`) from a validated snapshot taken before the budget transaction;
  the callback atomically writes the window and hold in the budget document, and the window never changes:
  `{"window_id", "artifact_digest", "submitted_at", "start_by", "deadline"}`, with
  `window_id = "bw_" + H256({session_id, artifact_digest, submitted_at})`, `start_by = S` and
  `deadline = VD`. Each operation re-checks it against the journal. The current Store transaction owns one document:
  do not put untracked journal reads in its callback or claim cross-document atomicity. Immutable receipt
  retention and the deletion/creation barrier below are required before this snapshot can authorize work.
- `fence` is `null` or `{"reason": "cancelled" | "account_deleted", "at"}`. It is monotonic: once set it never
  clears or changes. A set fence refuses every new workspace or verification hold (see
  [Cancellation and deletion](#cancellation-account-deletion-and-the-creation-fence)).
- A hold's `kind` is `workspace` or `verification`. Workspace holds have `job_id = null`. The single
  verification hold has `job_id = completion.job_id(session, None)`, hold key
  `completion.hold_key(job_id)` (as in schema 1), and `resource` equal to that hold key.
- `MAX_HOLDS` stays 64, with one slot kept for verification: a workspace hold is refused once
  `count(workspace holds) >= 63`.

### Completion job schema 2 (`jobs/{job_id}`)

The identity is unchanged: `job_id(session, expected_head)`. Under rule @1 only `expected_head = None`
(the initial verdict) gets a schema-2 job. The changes from schema 1 are:

- Dispatch remains `action=benchmark_verify`, with a distinct `requires={benchmark: completion@2}`.
  A v1 completion reader/consumer must reject it; legacy benchmark guards still refuse it.

- `binding` gains `window: {window_id, start_by, deadline, queue_sec, grant_micro_usd}`. It is built from
  the budget ledger's window and terms and checked against them again on every transition.
- `grant` keeps the schema-1 fields and its single-grant shape, with fixed values instead of caller-chosen
  ones: `start_by = S`, `expires_at = VD`, `hold_expires_at = VD`, `verification_deadline = VD`. The
  authorization's `expires_at` must equal `VD`; any other value is refused, so no shorter grant can be
  presented as a full-time grant.
- The grant ID is the canonical digest of `{schema: 2, binding, grant-without-id}`.
  Every job and enclosing record still obeys the 256 KiB canonical bound.
- `lease` gains `run_deadline = started_at + V`, fixed at `start`.
- `cancel` stays a boolean, as in schema 1. There is no grant list, `replaces`, `reason` or replacement
  state.

Deterministic identities:

| Identity | Derivation |
|---|---|
| job | `"bj_" + H256({session_id, expected_head: null})` (unchanged) |
| hold key | `completion.hold_key(job_id)` (unchanged) |
| hold ID | `H256({hold_key})` (unchanged) |
| provider resource ID | exactly the hold key; the caller can't choose it |
| window | `"bw_" + H256({session_id, artifact_digest, submitted_at})` |

## Invariants

Notation for a schema-2 session: `C` is the compute cap, `D` the attempt deadline, `s` the receipt time,
`V` the task `verify_sec`, `Q` and `H` the policy terms, `S = s + Q`, `VD = s + Q + V`. A hold `h` has a
committed amount `k(h) = micro_usd` while it is `held` or `expired`-before-settlement, and `k(h) = charged`
once settled. `K = Σ k(h)` over all holds. `n_v ∈ {0, 1}` is the number of verification holds in any state.

All amounts are integers in `[0, 2^63)` per entry, as today (`c._integer`), and `C, H <= 2^53 − 1`. Sums
like `K` are computed with exact integers and are only compared, never stored. A derived value that must be
stored or published (`window.deadline`, `run_deadline`, `E_T,X`, a reported total) is checked to fit before
the write, and the operation refuses if it doesn't.

**I1. Workspace hold admission.** A new workspace hold of amount `a` at time `t` needs
`fence = null`, `admitted_at <= t < D`, `expires_at = min(t + lease, D)` (`lease <= MAX_LEASE_SEC = 3600`), and

```text
K + a + H·(1 − n_v) <= C
```

**I2. Verification hold admission.** The verification hold at time `t` needs, in one ledger transaction:
a validated immutable receipt snapshot (`window` set or opened now), `fence = null`, `n_v = 0`, `s <= t < S`,
amount exactly `H`, `E_T,X <= H` for the authorized executor class, the derived hold key and resource,
`expires_at = VD` exactly, and

```text
K + H <= C
```

The reserve isn't subtracted from the verification hold, because that hold is what the reserve was kept for.
The hold lifetime `VD − t <= Q + V <= MAX_WINDOW_SEC` is bounded by this rule's own constant. It does
**not** reuse `budgets.MAX_LEASE_SEC = 3600`, and it is not a `lease_sec` argument: a verification hold
longer than 3600 s is valid only because rule @1 bounds it by 21600 s and fixes its expiry at `VD`.

**I3. The reserve.** The inductive invariant for rule @1 is

```text
K + H·(1 − n_v) <= C
```

- It holds when the ledger is created (`K = 0`, `H <= C`).
- A workspace hold keeps it by I1.
- `_expire` keeps `k(h)` equal to `micro_usd`, so `K` doesn't change.
- A settlement with `measured <= micro_usd` (or `None`, charged in full) doesn't raise `K`.
- The verification hold moves `n_v` from 0 to 1 and adds exactly `H` to `K`, so the left side is unchanged.
- Only a settlement with `measured > micro_usd` (a measured overrun) can break it.

So, absent measured overruns, when a receipt arrives (even at `s = D − 1`) `K + H <= C` holds and the
verification hold fits I2's budget check. That is all the reserve means: a hold of at most `H` fits the
ledger. It is not a promise of capacity, time or a verdict. Each check and the write it guards happen in one
ledger transaction, so concurrent holds can't both use the same headroom.

**I4. Time bounds.** For a schema-2 job:

```text
D  = min(bound_at + wall_sec, ends_at)                    (unchanged)
S  = s + Q,   VD = s + Q + V,  with bound_at <= s < D     (so VD < ends_at + 21600)

workspace hold:     admitted_at <= held_at < expires_at <= D
verification hold:  s <= held_at < S,  expires_at = VD
create:             hold.held_at <= issued_at < S,  grant.start_by = S,
                    grant.expires_at = grant.hold_expires_at = VD
start:              issued_at <= started_at < S                (refused at or after S)
                    run_deadline R = started_at + V < VD
lease at start:     lease.expires_at = min(started_at + lease_sec, R)
renew:              new_expiry = max(old_expiry, min(at + lease_sec, R)), only while at < old_expiry
accept:             started_at <= accepted_at < lease.expires_at <= R
```

- **Earliest start** is the issue time of the grant, which is at or after the hold and the receipt.
  **Latest start** is any time strictly before `S`. A queued job is expired at `S` (`expire`, `at >= S`).
- **Execution timeout:** the execution gets at most `V` seconds, ending at `R`. Lease renewals are clamped to
  `R`, never to a shorter grant or hold expiry, because both are `VD > R`. A heartbeat can't extend past `R`;
  `accept` at or after `R` is refused, and the executor must stop the resource at `R`.
- **Nothing truncates `V`:** the hold and the grant are both fixed to expire at `VD`, and `R < VD`, so a
  started execution always has its hold and grant live until `R`. The hold can't be torn down or expire
  before `VD` by time alone (I5). Lease loss or job cancellation can end it earlier, and then there
  is no verdict, not a shorter one.
- No verification hold is created at or after `S`, and no admission, receipt or workspace hold is accepted
  at or after `D`. `ends_at` keeps gating admission and the edition. Only an already-received artifact's
  verifier may run after it, and only until its own `VD`.

**I5. Teardown.** A held verification hold is listed for teardown only once `at >= VD` (it is then
`expired` by `_expire`) or immediately when the ledger is fenced (see below). The ledger-only
`teardown` does not inspect job state. An earlier job stop uses the executor cleanup/settlement path. It is **never** listed at `D` alone.

**I6. Accounting.** `usage()` reports `compute_micro_usd`, `held_micro_usd` and `over` over **all** holds,
plus a breakdown by kind. `over` keeps its existing meaning exactly: the aggregate `K > C` (and the model
cap). A single hold whose `measured > micro_usd` is a **per-hold overrun**. It is visible from that hold's
fields, and the schema-2 breakdown reports `overrun_micro_usd = Σ max(0, measured − micro_usd)`, but it does
not set `over` unless the aggregate exceeds `C`. A per-hold overrun can use up the verifier reserve while
`over` stays empty (example B). Model spend stays separate and null until it is declared.

## Transitions

### Budget ledger (schema 2)

| Operation | Change from schema 1 |
|---|---|
| `hold(kind="workspace")` | I1 instead of the plain cap check; 63-slot limit |
| `hold(kind="verification", job_id, executor_class)` | new. Validate the receipt/profile snapshot first; the pure budget transaction opens `window` if null, checks its existing snapshot, fence and I2, and derives key, resource and expiry. A replayed key returns the same hold; different stored resource, kind, amount or job bindings are refused. A recovered hold is not launch authorization. |
| `fence(reason)` | new. Materializes the admitted ledger if absent and sets `fence` once; later fence requests preserve the first reason/time; never cleared. No hold is needed to fence. |
| `settle` | unchanged for workspace holds. For the verification hold before `VD`: only after its job is stopped, finishing with accepted evidence, or terminal (a validated snapshot; none can return to execution). After `VD`, late settlement is allowed. Every settlement, at any time, still requires trusted confirmation that the provider resource stopped; a timestamp/job state alone is not proof. |
| `_expire` | unchanged: a held hold past its `expires_at` becomes `expired` and is charged in full |
| `teardown(at)` | returns expired holds, held **workspace** holds once `at >= D`, and the held verification hold once `at >= VD`; a set fence lists every held resource immediately. Each entry includes `kind` and `job_id`. |

### Completion job (schema 2)

| From | To | Condition |
|---|---|---|
| (none) | `benchmark_queued` | `create`: receipt exists, `expected_head = None`, fence not set, live verification hold, I4 |
| `benchmark_queued` | `benchmark_running` | `start` with `at < S`; sets `run_deadline` |
| `benchmark_queued` | `benchmark_cancelled` | `expire` at `at >= S` (never started) |
| `benchmark_queued`/`running` | `benchmark_cancelled`/`cleanup` | `cancel`, as in schema 1 |
| `benchmark_running` | `benchmark_cleanup` | `expire` at `at >= lease.expires_at` (lease lost or `R` reached) |
| `benchmark_running` | `benchmark_finishing` | `accept`, as in schema 1, with `at < lease.expires_at <= R` |
| `benchmark_finishing` | `benchmark_done`/`benchmark_error` | `publish`, as in schema 1 |

There is no transition out of `benchmark_cleanup` or `benchmark_cancelled` back to `benchmark_queued`. A job
that stops without accepted evidence stays stopped, the session gets no verdict from this window, and an
operator is alerted. No verdict is synthesized.

When a job stops before `VD`, the executor stops the resource by its stable ID and settles the hold (`None`
or measured). If a hold exists but no job was committed, early settlement is deliberately refused under
this first rule: cleanup may stop any matching resource immediately, but the hold remains reserved until
`VD`. Then settlement still needs trusted stopped/never-launched evidence and a launch fence that prevents
an in-flight authorization from creating a resource afterwards. A ledger fence bit alone is not that
cross-document proof. Teardown at `VD` is the backstop for any hold that was not settled.

### Cancellation, account deletion and the creation fence

Cancelling an existing job is not enough: a cancellation or account deletion that arrives **before** any
job, hold or window exists must also stop one from being created later.

- Cancellation and account deletion first write the ledger fence (`fence(reason)`), then cancel the job if
  one exists. A fenced ledger refuses both kinds of new hold. Replaying an existing hold only recovers accounting;
  it does not authorize a new launch or bypass the fence.
- `create` and `start` also refuse when they read a set fence. The fence does not itself atomically
  cancel the job: renewal/acceptance racing before the job-side cancellation may still succeed, and
  accepted evidence remains publishable. The race barrier must define this ordering before enablement.
  This new ledger fence applies only to schema-2 sessions; it does not silently change v1 semantics.
- What this doesn't close: `create` and `start` read the ledger outside the job transaction, so a hold
  created before the fence, followed by a `create` that read the ledger before the fence was written, can
  still produce a job. **An explicit frozen execution authorization, and a cross-document race and retention
  barrier between the fence and job creation/start, is a release gate.** It needs its own review (for
  example: single-document fencing, or a job-side fence check that `cancel` also writes, with an ordering
  proof). The reserve doesn't provide any of this. [Execution authorization](execution-authorization.md)
  proposes single-document fencing in a per-job launch record (permit and start decision; the job's
  `start` becomes a projection of a pre-fence decision, returned only while live at current board time),
  with permanent tombstones in place of deleted launch, control and profile records; it is under review
  and not implemented. A launch fence closes admission only; with job `cancel` it closes lease authority,
  not execution. A permit issued earlier can still create until its deadline, and stop is proved only by
  `never_permitted` or a complete as-of provider inventory past that fixed create deadline, under a
  provider contract no planned provider is shown to meet.

### Cleanup and late settlement

- Teardown at `VD` is required for the remaining open verification hold. The board calls `teardown` when it
  handles the session or job (open/submit/finish/publish), never on a timer, as `budgets.md` requires.
  Bounded discovery of sessions whose `VD` has passed and that have open holds uses the
  [recovery pages](recovery-pages.md) mechanism and is a release gate. (Publication recovery of
  accepted schema-2 evidence and [expiry discovery](expiry-slices.md) of queued/running schema-2
  jobs exist; neither discovers open holds or tears anything down.)
- Late settlement: `settle` stays valid after `VD`. An expired hold is charged in full until a measurement
  replaces it. A result revision's cost is frozen at acceptance (unknown) and is never rewritten by settlement.
- Provider cleanup must work from the stable resource ID (the hold key) even when the admission, edition or
  journal can't be validated, as the protocol already requires.

## Examples

Policy: `C = 5 000 000`, `H = 1 000 000`, `max_grants = 1`, `Q = 600`. Task: `V = 1800`, `wall_sec = 3600`.
Admitted at `bound_at = 10 000`, with `ends_at = 13 600`, so `D = 13 600`.
Reviewed pricing for the authorized executor class: `rate = 300`, `P = 120`, `K = 300`, so
`E = 300 · (120 + 600 + 1800 + 300) = 846 000 <= H`.

**A. Last-second receipt, verified after `D`.**

| t | Action | Result |
|---|---|---|
| 10 000 | workspace hold `4 000 001` | refused: `0 + 4 000 001 + 1M > 5M` (I1) |
| 10 000 | workspace hold `4 000 000`, lease 3600 | held, `expires_at = 13 600` |
| 13 599 | receipt | `s = 13 599`, `S = 14 199`, `VD = 15 999` |
| 13 600 | `teardown` | workspace hold listed. No verification hold exists yet. |
| 13 610 | workspace settled at `3 600 000` | `K = 3.6M` |
| 13 700 | verification hold, `H = 1 000 000` | `3.6M + 1M <= 5M`, `expires_at = VD = 15 999`, window opened |
| 13 700 | `create` | queued, `start_by = 14 199`, grant `expires_at = 15 999` |
| 13 720 | `start`, lease 30 s | running, `R = 13 720 + 1800 = 15 520`, lease `expires_at = 13 750` |
| …      | renewals | each lease expiry `max(old_expiry, min(at + 30, 15 520))` |
| 15 000 | `accept` | `finishing`. `recorded_at = 15 000 > ends_at` is allowed. |
| 15 100 | verification hold settled `700 000` | `K = 4.3M`, `over = []` |

**B. A per-hold overrun uses up the reserve without `over`.** As in A, but the workspace settles with a
**measured** `4 200 000`, above its `4 000 000` hold. That hold shows `measured > micro_usd`
(`overrun_micro_usd = 200 000`). `K = 4.2M <= C`, so `usage.over = []`. The verification hold at 13 700
needs `4.2M + 1M = 5.2M > 5M` and is refused. No job is created, the session gets no verdict from the
window, and an operator is alerted. There is no top-up.

**C. Start too late.** As in A, but `create` happens at 14 100 and the worker calls `start` at 14 199
(`= S`): refused. `expire` at 14 199 moves the queued job to `benchmark_cancelled`. The resource is stopped
and the hold settled (`None` charges the full `1M`). No verdict, no replacement.

**D. Lease lost.** As in A, but heartbeats stop and `expire` at 14 500 moves the job to `benchmark_cleanup`.
The executor stops the resource and settles `300 000`. The job stays in cleanup: no replacement grant, no
verdict.

**E. Runtime deadline.** As in A, but the worker keeps renewing until 15 520: the last lease ends at
`R = 15 520`. `accept` at 15 520 is refused, `expire` moves the job to cleanup, and the executor must stop the
resource. `VD = 15 999` is still later, so neither the hold nor the grant cut the run short.

**F. Schema-1 edition.** The same receipt at 13 599 under a schema-1 policy:
`verification_deadline = min(13 600, 13 599 + 1800) = 13 600`, exactly as today. A schema-2 ledger or
job for this session is refused.

**G. Policy/window and execution-authorization refusals.** `Q = 3600` and a task with `V = 19 000`: `22 600 > 21 600`, refused. Or `H = 800 000`
with the pricing above (`E = 846 000 > H`): executor authorization is refused, even if the numeric policy can freeze. `max_grants = 2`, or any non-zero reverification:
refused.

## Compatibility

- Stored schema-1 policies, admission ledgers, intents, budget ledgers, journals and completion jobs keep
  validating with today's code paths and keep today's bytes and meaning. No migration, backfill or
  reinterpretation.
- Schema-2 admission records have the schema-1 shape and existing scoped ID formulas, with a new
  edition ID and the new policy digest in their validated context.
- Schema-1 helpers already reject `schema: 2` through `_header`. Schema-2 helpers must reject schema-1
  ledgers and jobs for schema-2 sessions, and refuse to create schema-2 records for schema-1 sessions.
- Schema-1 completion (single grant, `min(D, s + V)`) stays the only path for schema-1 editions.
- Result revisions and journals don't change. `replay` must accept the schema-2 policy validator; its
  comparisons and ranking math don't change. `recorded_at` after `ends_at` is already allowed, and the
  receipt is still checked against `[bound_at, D)`.
- Ranking: a schema-2 edition's numbers can change until every session with a receipt has passed `VD` and
  its job is terminal and published. Results reported before then are labelled **provisional**. The latest
  possible `VD` is bounded by `ends_at + Q + max_T V_T <= ends_at + 21600`.

## Account deletion and retention

- Budget ledgers and jobs name no person. They link to an entrant through the session intent.
- The window bounds only **new execution authority**: no verification hold can be created at or after `S` and no execution can
  run after `VD <= D + 21600`. It does **not** bound how long the entrant link is kept. That can be longer
  than six hours past `D` while publication is pending or retrying, while an expired hold is unsettled,
  while provider cleanup is unconfirmed, or while an operator backlog delays any of these.
- Deletion: an entrant account deletion writes the fence first (no new hold or job; see the release gate
  above), cancels any non-accepted job, waits for teardown and settlement of its holds, and lets accepted
  evidence publish, before deleting the job, grant, artifact or journal. Access is removed immediately.
  Pending evidence is never deleted silently.
- The budget ledger is kept while any hold is `held` or `expired`, while the window is open, or while a job
  isn't terminal or is unpublished. After that it follows the journal's retention period, which is still a
  C1/retention decision.
- The window doesn't widen artifact access. Artifact references stay scoped and hold only digests.

## Future rules (not in `post-submission-window@1`)

Neither of these is part of rule @1. No job, hold, window or API described above can be used for them, and
an edition frozen under rule @1 never gains them by reinterpretation. Each needs a new rule (and policy
schema or rule string) and its own review.

**Replacement grants.** A future rule allowing `max_grants > 1` must define at least:

- **Authorization:** who may authorize a replacement (a trusted board rule or an operator, never a worker or
  the entrant), from which stops only (lease loss, unclaimed grant; never cancellation), stored immutably.
- **Settled prior hold:** a replacement only after the previous grant's hold is `settled` (provider
  confirmed the resource stopped), not merely `expired`.
- **Shared budget:** whether replacements draw on `C` (reserve `N·H` with invariant
  `K + H·(N − n_v) <= C`) or on a separate operator budget, and the window length (`N` grants inside one
  window, or a per-grant start allowance).
- **Deterministic index:** contiguous grant indices with per-index hold keys and resource IDs, a bounded
  grant history, replay of a lost response that never creates the next index, and old-lease acceptance
  refused.

**Reverification.** A future rule must define:

- **Authority:** an edition-operator authorization naming the session, parent revision and reason
  (`reverification` or `infrastructure_correction`), stored immutably. A worker or the entrant can't create
  one.
- **Budget:** a separate frozen cap that never draws on the entrant's `C`, plus a per-session limit, with its
  own ledger or ledger section and deterministic holds under the parent-specific job ID.
- **Window:** each authorization gets its own bounded window. It never reopens or extends a
  first-verification `VD`, and never moves `D` or `ends_at`.

## Acceptance tests (for the implementing slices)

Contracts and admission:

1. A schema-1 policy validates byte-identically, and its digest is unchanged by the new code.
2. Schema-2 policies are refused for: an unknown rule, `max_grants != 1`, `Q < 60` or `Q > 3600`, `H < 1`,
   `H > C`, `C > 2^53 − 1`, non-zero reverification, an extra or missing key, a non-integer or bool field.
3. Freeze refuses `Q + V > 21600` for any task. Execution authorization separately refuses
   `H < E_T,X`, an unapproved executor, or a mutable/missing pricing-profile binding. `admission._context` refuses a tampered frozen record that violates
   the window bound.
4. For a valid schema-2 policy, admission records retain the schema-1 shape and scoped ID formulas;
   context/intent include the new policy digest. Adopting it requires a new edition ID. Existing v1
   admission fixtures stay byte-identical; a policy rewrite under an existing ledger is refused.
5. `results.replay` accepts a schema-2 edition through the versioned validator and gives the same ranking as
   the equivalent schema-1 records.

Budget ledger:

6. Reserve: with `C = 5M, H = 1M`, a workspace hold of 4M succeeds and 4M + 1 is refused. After the
   verification hold exists, the reserve term is 0.
7. 16 concurrent workspace holds against the reserve: exactly the I1-permitted number commit. Concurrent
   identical verification holds commit once; a concurrent workspace hold and verification hold never both
   use the same headroom.
8. Last-second receipt at `D − 1`: the verification hold succeeds after `D`, with `expires_at = VD` exactly,
   even when `VD − t > 3600`. A verification hold before any receipt is refused.
9. `teardown` at `D` lists workspace holds and not the live verification hold. At `VD` it lists the
   verification hold.
10. Refusals: a second verification hold, an amount other than `H`, `E_T,X > H`, an unknown executor class,
    `t >= S`, a set fence, a mismatching resource ID or hold key, a workspace hold after `D`, a workspace hold
    beyond 63 slots.
11. Tampering: a changed `terms`, `window` (receipt time/digest, `start_by`, `deadline`), a malformed `fence`, hold kind or job ID, a schema-1 ledger for a schema-2 session and the reverse. Every operation
    refuses and writes nothing.
12. Late settlement after `VD` replaces an expired full charge, and a different second settlement conflicts.
    Settling the verification hold before `VD` while its job is running is refused; finishing with
    accepted evidence permits settlement only after trusted provider-stop confirmation. API attempts
    to clear/change a fence preserve the original; arbitrary privileged database rewrites are not
    detectable from a mutable document alone and require separate writer/authorization controls. A hold
    with no committed job stays reserved before `VD`, even if cleanup stops its resource earlier; after
    `VD`, settlement requires stopped/never-launched evidence and a fence against late launch.
13. Per-hold overrun (example B): the workspace hold shows `measured > micro_usd`, `overrun_micro_usd` is
    reported, `usage.over` is empty because `K <= C`, and the verification hold is refused because
    `K + H > C`. A separate case where the aggregate exceeds `C` sets `over`.
14. Integer bounds: an amount or derived time at or above its bound is refused; sums over 64 maximal holds are
    compared exactly without overflow. Reported totals must fit signed 64-bit integers; a settlement or
    declaration that would exceed that bound is refused atomically, without clamping or discarding costs.

Completion job:

15. `create` binds the window; grant `start_by = S`, `expires_at = hold_expires_at = VD`. An authorization
    whose `expires_at != VD` is refused, and so is `create` at or after `S` or with a set fence.
16. `start` at `S − 1` succeeds with `run_deadline = started_at + V < VD`; `start` at `S` is refused; `expire`
    at `S` cancels a queued job.
17. Renewals clamp the lease to `run_deadline`, never shorten a live lease, and can't pass it; `accept` at or
    after `run_deadline` is refused (example E).
18. Example A end to end: hold → create → start → renew → accept → publish after `ends_at`. Job ID, hold ID and
    resource ID are deterministic.
19. Examples C and D: the job stays cancelled/cleanup, no transition back to queued exists, and no verdict is
    synthesized.
20. Schema-1 jobs: every existing completion test passes unchanged, and a schema-2 job never validates under
    the schema-1 reader. Legacy creation helpers presented with a schema-2 session must refuse or
    explicitly dispatch to the v2 helper, never create a reserve-free v1 ledger or v1 job.
21. Oversized schema-2 jobs are refused. Forced callback retries (pure transactions) for `hold`, `fence`, `create`, `start` and `expire`, on
    SQLite and the Firestore emulator, with only explicit ABORTED retried.

Cancellation and retention:

22. Cancellation or account deletion before any hold: the fence is written and later workspace/verification holds and
    `create` are refused. Different subsequent fence reasons retain the first timestamp/reason.
23. Account deletion during an open window fences, cancels the non-accepted job and keeps the ledger/job
    until settlement and publication. Tests cover this ordering, not live deletion.

No test starts a verifier, uses a real provider or runs a schedule.

## Implementation order and gates

1. Contracts: policy schema 2 validator, versioned header, freeze checks, and `results.replay` integration
   (no edition may be frozen with schema 2 until step 4 is reviewed).
2. Budget ledger schema 2 with I1–I6, the fence, teardown by kind, tests 6–14.
3. Completion job schema 2, tests 15–21.
4. Enablement is separate and stays blocked by the existing gates plus these: authenticated intake, approved
   executors with a reviewed pricing record and provider-side timeouts at `R` and deletion after `VD`, the
   frozen execution authorization and fence/creation race barrier, bounded recovery discovery including
   sessions past `VD`, provider-side cleanup inventory, deletion barriers, Firestore index exemptions, and
   live staging cost/cleanup evidence. Deployment, configuration and spend approval are separate decisions.

## Conservative defaults chosen for this release

These are the implementation choices of this design, not open questions:

| Topic | Choice |
|---|---|
| Grants | exactly one (`max_grants = 1`); replacements only under a future rule |
| Reverification | none (`0/0`); only under a future rule |
| Window | `VD = s + Q + V`, start before `s + Q`, run at most `V`, `Q + V <= 21600` |
| Verifier budget | exactly `H` from `C`, reserved from admission, `H` covering the reviewed billable envelope |
| No verdict in the window | nothing synthesized; the session stays unscored (counts as unfinished) and an operator is alerted |
| Ranking during open windows | labelled provisional until every `VD` has passed and every job is terminal and published |
