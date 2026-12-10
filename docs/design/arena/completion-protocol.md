# Arena completion protocol — design for review

Status: proposed; no executor, queue producer, endpoint or recovery worker is enabled.
Tracks [C1](https://github.com/ykirpichev/gymhub/issues/130), with budget/cleanup work in
[C2](https://github.com/ykirpichev/gymhub/issues/131). The [compatibility gate](worker-compatibility.md)
continues to refuse every benchmark job. This design builds on the existing `jobs`
collection, `Store.transact`, bound admissions and [result journals](result-persistence.md).

## Problem and scope

A worker may lose its lease between a board read and a write. The queue write must
check the worker, status and lease ID atomically (#158). That fence alone does not
make result publication recoverable: a board can commit `finishing` and crash before
writing a result. Retrying a worker HTTP request must not rerun an external verifier,
change the admitted start count or guess a new result timestamp.

Use the existing queue for execution and store a bounded, immutable completion
record in the job's own document when it enters `finishing`. Reconciliation publishes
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
No public endpoint accepts a complete `benchmark_result_revision` from a caller.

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

The existing queue owns `queued → running → finishing → done/error`. Benchmark
completion uses the following sequence, with pure retryable callbacks:

1. **Prepare.** Validate the report against the authoritative binding. Hash its
   canonical, allowlisted input envelope as a delivery digest. Construct one bounded
   result proposal using board time. Do not publish or settle resources yet.
2. **Accept atomically in `jobs/{job_id}`.** Recheck `running`, the authenticated
   worker, exact non-null lease ID, unchanged grant/binding, no cancellation, and
   the lease/grant expiry against board time. Store the delivery digest, accepted
   time, full canonical result proposal and its revision ID together with
   `status=finishing`. Do not retain raw verifier output, secrets or hidden tests.
   A competing lease, cancellation or completion can win, but both cannot win.
3. **Publish.** A board reconciler reads the accepted completion and validates its
   schema/digest/binding. Call `persistence.append` with the saved proposal and
   saved expected head. An identical committed revision is a successful retry,
   even if a later revision is now the head. Never rebuild the proposal with a new
   timestamp, substitute current policy or silently rebase onto another head.
4. **Acknowledge atomically in the job.** Require the same accepted completion
   digest and `finishing` state, then save the publication revision ID and terminal
   status. A retry returns the saved acknowledgement. It cannot overwrite another
   completion or imply that provider teardown has finished.

The immutable delivery digest excludes server-generated acceptance time, so a lost
response can retry the same worker envelope on a board with a different clock.
The first accepted proposal is authoritative. Subsequent identical deliveries from
the same authenticated worker/lease return its saved state; a different envelope or
worker never inherits that acknowledgement. Lease expiry after acceptance does not
invalidate an already committed result. Revoked credentials may be denied further
HTTP access; board reconciliation still finishes previously accepted evidence.

Reverification requires a new board authorization naming the existing parent and
reason. Initial verification and each authorized recheck have deterministic job IDs
bound to their purpose/parent and grant identity. Response-loss retries reuse that
identity. At most one new revision wins the journal's expected-head transaction;
a conflicting proposal is retained as a publication conflict for reconciliation or
operator review, not automatically retried against a different parent.

## Cancellation and revocation

Cancellation must transact against the same job state. If cancellation commits
before acceptance, the worker report cannot be accepted. If acceptance commits
first, cancellation requests teardown and preserves the accepted evidence; it does
not erase or rewrite a result. The UI must distinguish cancelling execution from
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
| Board crashes before journal append | `finishing` retains all data needed for a board reconciler; no worker resubmission required. |
| Journal append commits, acknowledgement is lost | Append of the exact saved revision succeeds idempotently; job acknowledgement is repaired. |
| A later revision already superseded this one | Finding the saved revision in validated complete history is success; never rewind the head. |
| Another proposal won the expected head | Record a bounded publication conflict; never drop the admitted attempt or change its parent. |
| Sweep re-leases to the same worker | The old lease's acceptance fails; worker identity alone cannot authorize it. |
| Cancellation and acceptance race | One atomic job transition wins; no cancelled-before-acceptance report is published. |
| Teardown confirmation or cost measurement is lost | Preserve the hold/full conservative charge; retry provider cleanup by stable key and settle once confirmed. |
| Accepted completion or journal is corrupt/oversize | Fail closed, preserve diagnostic identity, alert an operator; never truncate history or fabricate a replacement. |

## Bounded reconciliation and retention

Use the existing board maintenance mechanism, not another execution scheduler.
Before enablement, add a bounded query/index for benchmark `finishing` jobs, a page
cursor, per-pass count/time/read limits, backoff and durable attempt/error metadata.
An operator-visible oldest-age/failure metric must expose stalled publication.
The existing `Store.where` can return an unbounded set and is not sufficient as the
production reconciliation API. Multiple board instances may reconcile the same job;
all publication and acknowledgement operations must be idempotent.

A finishing job must never be swept back into execution. Do not apply scratch-run
TTL to these jobs. Keep accepted evidence, its grant/binding and artifact references
through the edition's re-verification/audit window. Retention must coordinate job,
journal, artifact and account erasure, with no deletion between acceptance and
publication. Artifact storage uses content identity plus authorized scope; possessing
a digest never grants download access. Index exemptions and bounded record sizes
must be established for Firestore before production writes.

Compute settlement and provider teardown are separate recoverable effects with
stable hold/resource identities. An accepted verdict is not proof of resource
termination. The budget helper's expiry charges a hold conservatively and lists it
for teardown; it does not stop a resource. Recovery must discover and stop resources
even if job publication is corrupt or conflicted. No refund from a claimed failure
or elapsed lease alone. Unknown usage remains explicitly unknown in result evidence.

## Implementation sequence and release gates

1. Keep #158's atomic queue fences and existing compatibility regression tests.
2. Add the versioned job/completion envelope and idempotent accept/publish/ack helpers;
   exercise the matrix with separate SQLite connections and forced callback retries.
   No dispatch or route enabled in this slice.
3. Run identical acceptance/recovery races against the loopback Firestore emulator.
   Unexpected transaction errors fail tests; retries preserve envelope/grant identity.
4. Implement authenticated entrant artifact intake, frozen cohort authorization,
   approved executor grants, evidence validation and scoped worker completion routes.
   Test anonymous/member/agent tokens, revoked workers, unapproved deployments,
   foreign artifacts, expired grants, forged provenance/cost and parent mismatches.
5. Add bounded recovery/retention, explicit verification budget windows, idempotent
   provider teardown and cancellation tests, then sandboxed adapter execution and
   rolling old-board/old-worker rejection tests. Only a separately reviewed opt-in
   rollout may enable dispatch; live staging and provider cost/cleanup evidence are
   still required.

This design supplies no acceptance evidence for live execution, cohort experiments,
licenses, benchmark parity or account-retention behavior. Those remain the owning
roadmap issues' criteria.
