# Arena completion protocol — design for review

Status: storage helpers are implemented in [completion storage](completion-storage.md); no executor, queue producer, endpoint or recovery worker is enabled.
Tracks [C1](https://github.com/ykirpichev/gymhub/issues/130), with budget/cleanup work in
[C2](https://github.com/ykirpichev/gymhub/issues/131). The [compatibility gate](worker-compatibility.md)
continues to refuse every benchmark job. This design builds on the existing `jobs`
collection, `Store.transact`, bound admissions and [result journals](result-persistence.md).

## Problem and scope

A worker may lose its lease between a board read and a write. The queue write must
check the worker, status and lease ID atomically ([#158](https://github.com/ykirpichev/gymhub/pull/158),
merged as `38f654a14a82397fe00a5733b0d0dd4cc28b3b13`). That fence alone does not
make result publication recoverable: a board can commit `finishing` and crash before
writing a result. Retrying a worker HTTP request must not rerun an external verifier,
change the admitted start count or guess a new result timestamp.

Use the existing queue for execution and store a bounded, immutable completion
record in the job's own document when it enters `benchmark_finishing`. Reconciliation publishes
that exact record to the result journal idempotently, then closes the job. Do not
hold a database transaction across another document write or a provider operation.
Legacy completion behavior is unchanged until separately reviewed; this protocol is
for the reserved, versioned benchmark action only.

## Authoritative inputs and trust

Before enqueue, the board must resolve all of the following from trusted storage:

- The frozen edition, admitted entrant and task version, bound reservation/session,
  immutable receipt, artifact kind/digest and verifier descriptor. A participant may
  supply bytes, never the authoritative task, policy, verifier or result revision.
- An immutable cohort/identity binding authorizing this entrant and its members.
  Current team membership alone cannot rewrite the historical entrant roster.
- A reviewed executor deployment and artifact-specific capability. Worker ownership
  by an admin or a self-advertised capability alone is insufficient. A pool bridge
  must bind the actual destination and its approved environment identity.
- A compute hold sized for the permitted verification duration and price, plus a
  stable provider resource key and teardown ownership. The current budget helper
  caps holds at the attempt deadline; verification after submission needs an explicit
  reviewed budget/window extension before it can run after that deadline.
- The expected result head, permitted transition/reason and board policy for
  infrastructure classification. A participant failure or timeout does not become
  an infrastructure refund because a worker labels it that way.

The completion endpoint authenticates a worker token using the existing worker
identity mechanism and checks a job-scoped execution grant issued by the board.
The grant binds worker/destination, deployment version, task/policy/verifier,
artifact receipt, expected parent, purpose, budget hold and expiry. Only the board
can create it. Capability advertisement is routing information, not a grant.
The immutable grant and binding live inside the job document; acceptance cannot
rely on an unfenced read of another document. The board resolves their sources
before issuance and owns their later transitions. No public endpoint accepts a
complete `benchmark_result_revision` from a caller.

Legacy worker `/update` and `/complete` routes and the generic direct-store
`jobqueue` paths must explicitly refuse benchmark actions/requirements even after
benchmark leasing is enabled. A dedicated board-authenticated path owns acceptance.
On an enabled board's database, legacy direct-store runner credentials must be
revoked; sharing the `jobs` collection cannot provide credential isolation. Require
a reviewed deployment/credential inventory, drain old board writers and deny their
database access before enablement. An explicit approved rollout configuration is
necessary at startup; a feature flag alone cannot prove external credentials were
revoked. An HTTP authentication check cannot protect against database writers.

The worker reports only a bounded versioned outcome and executor evidence for that
grant. The board validates the evidence and constructs the result's scope, receipt,
parent, revision number and timestamp. Participation remains `declared/unknown`
unless a separately reviewed observation record supports a stronger label. Model
cost stays null unless a scoped declaration or measurement exists; a verification
worker cannot assert participant identity or invent model-cost measurements.

A trusted-worker result means the approved executor is trusted to make this report;
a digest is not remote attestation or proof that arbitrary hardware ran an image.
The grant issuance and evidence validators are release dependencies, not implemented
by this document or by the storage primitives.

## State transitions

Extend the existing queue with disjoint benchmark state values in `jobs`; do not
reuse states selected by old queue queries:

| State | Permitted next states |
|---|---|
| `benchmark_queued` | `benchmark_running`, `benchmark_cancelled` |
| `benchmark_running` | `benchmark_finishing`, `benchmark_cleanup` |
| `benchmark_cleanup` | `benchmark_error`, `benchmark_cancelled`; an authorized retry may return to `benchmark_queued` only after confirmed cleanup |
| `benchmark_finishing` | `benchmark_done`, `benchmark_error` after publication acknowledgement; conflicts remain here with a non-pending publication flag |
| `benchmark_done`, `benchmark_error`, `benchmark_cancelled` | terminal; only an error/cancellation with no accepted completion and confirmed cleanup may enter a separately authorized retry |

A queued cancellation has no provisioned resource. Cancellation of running work
enters cleanup. Old `queued`/`running`/`action=run` scans cannot lease, sweep or TTL
these records. The rollout still must remove old writers: an old by-ID completion
endpoint is not made safe merely by a new state name. These are new transitions in
the existing queue, not a second scheduler. Benchmark completion uses the following
sequence, with pure retryable callbacks:

1. **Prepare.** Validate the report against the authoritative binding. Hash its
   canonical, allowlisted input envelope, including its schema version, as a delivery digest. Construct one bounded
   result proposal using board time. Do not publish or settle resources yet.
2. **Accept atomically in `jobs/{job_id}`.** First check for an already accepted
   identical delivery from the same authenticated worker and lease, and return its
   saved state before any live-expiry checks. This branch is inside the transaction,
   including ambiguous-commit retries. For a new acceptance, recheck `benchmark_running`, the authenticated
   worker, exact non-null lease ID, unchanged grant/binding, no cancellation, and
   the lease/grant expiry against board time. Store the delivery digest, accepted
   time, full canonical result proposal, its revision ID, authenticated worker ID and lease ID together with
   `status=benchmark_finishing`. Do not retain raw verifier output, secrets or hidden tests.
   A competing lease, cancellation or completion can win, but both cannot win.
3. **Publish.** A board reconciler reads the accepted completion and validates its
   schema/digest/binding. Call `persistence.append` with the saved proposal and
   saved expected head. An identical committed revision is a successful retry,
   even if a later revision is now the head. Never rebuild the proposal with a new
   timestamp, substitute current policy or silently rebase onto another head.
4. **Acknowledge atomically in the job.** Require the same accepted completion
   digest and `benchmark_finishing` state, then save the publication revision ID and terminal
   status. A retry returns the saved acknowledgement. It cannot overwrite another
   completion or imply that provider teardown has finished.

A dedicated authenticated renewal path is required because legacy `/update` is
refused. Renewal transacts on the job and requires `benchmark_running`, the exact
worker/lease/grant, no cancellation and a live current lease. It may extend only to
`min(board_time + heartbeat_interval, grant_expiry, hold_expiry, verification_deadline)`.
It cannot resurrect an expired lease, change the executor/binding or create a new
hold. Report renewal refusal as a stop request and let cleanup handle resources.
Test renewal against cancellation, acceptance, expiry and a replacement grant.
The grant's hold expiry is immutable during this first version; extending a hold
requires a separate reviewed authorization rather than an incidental heartbeat.

The immutable delivery digest excludes server-generated acceptance time, so a lost
response can retry the same worker envelope on a board with a different clock.
The first accepted proposal is authoritative. Subsequent identical deliveries from
the same authenticated worker/lease return its saved state; a different envelope or
worker never inherits that acknowledgement. Lease expiry after acceptance does not
invalidate an already committed result. Revoked credentials may be denied further
HTTP access; board reconciliation still finishes previously accepted evidence.

Reverification requires a new board authorization naming the existing parent and
reason. Use one deterministic job ID per **(session, expected parent)**, with a
sentinel for the initial empty parent. The authorized purpose is an immutable
binding validated against that parent's transition rules; a different purpose for
the same parent is refused. Reissuing a grant never creates a competing job. Grant issuance transacts on this same
job document and refuses a different artifact/binding or an existing active or
accepted grant. Thus there is at most one accepted proposal for the next revision,
not two proposals whose reconcilers race to decide the verdict.

Do not let the generic expired-lease sweep requeue benchmark jobs. An expired
benchmark lease must enter a fenced cleanup/retry-required state and request
provider teardown. The first implementation performs no automatic verifier reruns.
A separately authorized retry may replace a grant in the same job only after its
previous execution ended without accepted evidence and all old resources are
confirmed stopped. Hold IDs are deterministic per (job, grant-attempt index), so retrying authorization
cannot allocate another hold. Reserve its new bounded budget first, then atomically issue the
new grant/lease; reconcile an unused hold if issuance loses the race. Preserve a
bounded grant-attempt history and refuse further retries when full. A lost HTTP
response never issues a replacement grant. The grant/hold recovery protocol needs
its own acceptance tests before this retry path is enabled.

For sessions with a receipt, this job path is the sole journal writer; authorized
rechecks also use it. The journal's expected-head transaction still defends against inconsistent storage
or another authorized writer. A conflicting proposal is retained for operator
review, not automatically retried against a different parent. Use typed outcomes
for transient clock skew (saved timestamp ahead of this board), transient backend
errors, permanent head/binding conflicts and corrupt storage; do not parse exception
messages. Persist a `publication_state` (`pending`, `published`, `conflict`, or
`invalid`) plus bounded retry metadata. Only pending, due work is retried;
conflict/invalid work alerts an operator without repeatedly attempting append.
Step 2 must add typed outcomes to `persistence.py`. A missing/unbound admission,
missing task/edition, changed frozen context or corrupted journal after acceptance
is `invalid`, not permission to rebuild the proposal or bypass validation.

## Cancellation and revocation

Cancellation must transact against the same job state. If cancellation commits
before acceptance, the worker report cannot be accepted. If acceptance commits
first, cancellation requests teardown and preserves the accepted evidence; it does
not erase or rewrite a result. In particular, a late legacy `cancel` flag on a
`benchmark_finishing` job must not suppress publication. The new cancellation path must use
the job transaction; the existing generic merge-only cancel path is insufficient.
The UI must distinguish cancelling execution from
withdrawing a published result.

Cross-document worker-token or grant-policy revocation is not atomic with a job
write under the current Store interface. Therefore an implementation must specify
its revocation acknowledgement semantics: stop new grants first, cancel affected
running jobs through their own transactions, and report revocation as complete
only after that bounded reconciliation succeeds. A current worker cache check alone
must not be described as immediate global revocation. Accepted completions remain
immutable; a later invalidation uses an authorized audit/correction policy, never a
silent history edit. That policy is another release dependency.

## Crash and retry acceptance matrix

| Interruption or race | Required behavior |
|---|---|
| Before acceptance commits | No result exists because of this report; retry must still hold the live grant/lease. |
| Transaction callback retries | The candidate and delivery digest stay identical; no provider calls or journal writes occur in the callback. |
| Acceptance commits, HTTP response is lost | Identical delivery recovers the saved proposal/state; no second revision or charge. |
| Board crashes before journal append | `benchmark_finishing` retains all data needed for a board reconciler; no worker resubmission required. |
| Journal append commits, acknowledgement is lost | Append of the exact saved revision succeeds idempotently; job acknowledgement is repaired. |
| A later revision already superseded this one | Finding the saved revision in validated complete history is success; never rewind the head. |
| Another proposal won the expected head | Record a bounded publication conflict; never drop the admitted attempt or change its parent. |
| Separately authorized retry re-leases to the same worker | The old lease's acceptance fails; worker identity alone cannot authorize it. |
| Cancellation and acceptance race | One atomic job transition wins; no cancelled-before-acceptance report is published. |
| Teardown confirmation or cost measurement is lost | Preserve the hold/full conservative charge; retry provider cleanup by stable key and settle once confirmed. |
| Accepted completion or journal is corrupt/oversize | Fail closed, preserve diagnostic identity, alert an operator; never truncate history or fabricate a replacement. |

## Bounded reconciliation and retention

Use the existing board maintenance mechanism, not another execution scheduler.
Before enablement, add a bounded query/index for `benchmark_finishing` jobs, filtering publication state and
due time, a page
cursor, per-pass count/time/read limits, backoff and durable attempt/error metadata.
An operator-visible oldest-age/failure metric must expose stalled publication.
The existing `Store.where` can return an unbounded set and is not sufficient as the
production reconciliation API. Multiple board instances may reconcile the same job;
all publication and acknowledgement operations must be idempotent.

A `benchmark_finishing` job must never be swept back into execution. Do not apply scratch-run
TTL to these jobs. Keep accepted evidence, its grant/binding and artifact references
through the edition's re-verification/audit window. Retention must coordinate job,
journal, artifact and account erasure, with no deletion between acceptance and
publication. Artifact storage uses content identity plus authorized scope; possessing
a digest never grants download access. Index exemptions and bounded record sizes
must be established for Firestore before production writes. The entire new job
record (binding, grant history, accepted proposal and recovery metadata) must pass
the 256 KiB canonical bound, not merely the proposal by itself. No submitted code,
artifact bytes or raw output belongs in that job; store authorized blob references
and bounded status/error codes instead. This leaves headroom below Firestore's
1 MiB document limit without depending on character counts.

The account export/deletion paths currently delete owned jobs and worker records.
Before enablement they need an explicit deletion barrier for accepted, unpublished
benchmark work and its dependencies: the admission ledger, session intent, frozen
edition, immutable task version and accepted artifact/grant records. Coordinate publication or a reviewed erasure
resolution before deleting the job, grant, journal or artifact. A disabled account
loses access immediately; that does not justify silently deleting pending evidence.
The retention/erasure policy must define the final state and retention period.

Compute settlement and provider teardown are separate recoverable effects with
stable hold/resource identities. An accepted verdict is not proof of resource
termination. The budget helper's expiry charges a hold conservatively and lists it
for teardown; it does not stop a resource. Recovery must discover and stop resources
even if job publication is corrupt or conflicted. Because all current budget
operations revalidate the admission/task/edition, cleanup must also have a scoped
provider-side inventory keyed by the stable resource identity, independent of
those documents. Missing/corrupt admissions must not prevent stopping resources;
provider identity and access scope still need validation. Extending the verification
window requires a new budget-ledger schema/validator, not merely passing a later
expiry to the existing helper. No refund from a claimed failure
or elapsed lease alone. Unknown usage remains explicitly unknown in result evidence. The initial version
freezes cost at acceptance: only measurements already finalized and validated then
can be marked measured. Later settlement can update the budget ledger but cannot
silently change a result revision or make it efficiency-eligible. A later cost-only
annotation would require a separate reviewed contract; the existing two revision
reasons do not authorize it. Respect the 32-revision journal bound throughout.

## Implementation sequence and release gates

1. Keep the merged #158 atomic queue fences and existing compatibility regression
   tests. Its legacy path does not enforce lease expiry or supply benchmark-specific
   acceptance semantics; those checks belong in the new path.
2. Add the versioned job/completion envelope and idempotent accept/publish/ack helpers;
   exercise the matrix with separate SQLite connections and forced callback retries.
   Include unique job/grant issuance, identical-delivery recovery before live-expiry
   checks, fenced renewal, disjoint state values, legacy-path refusal,
   typed publication errors and durable conflict flags. No dispatch or route enabled
   in this slice.
3. Run identical acceptance/recovery races against the loopback Firestore emulator.
   Unexpected transaction errors fail tests; retries preserve envelope/grant identity.
4. Implement authenticated entrant artifact intake, frozen cohort authorization,
   approved executor grants, evidence validation and scoped worker completion routes.
   Add the versioned verification budget window/hold schema before issuing any grant
   that can outlive the attempt deadline; until then no such grant is permitted.
   Test anonymous/member/agent tokens, revoked workers, unapproved deployments,
   foreign artifacts, expired grants, forged provenance/cost and parent mismatches.
5. Add bounded recovery/retention, idempotent
   provider teardown and cancellation tests, then sandboxed adapter execution and
   rolling old-board/old-worker rejection tests. Only a separately reviewed opt-in
   rollout may enable dispatch; live staging and provider cost/cleanup evidence are
   still required.

This design supplies no acceptance evidence for live execution, cohort experiments,
licenses, benchmark parity or account-retention behavior. Those remain the owning
roadmap issues' criteria.
