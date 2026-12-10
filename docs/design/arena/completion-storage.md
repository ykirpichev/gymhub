# Gated completion storage

`benchmarks/completion.py` implements board-internal job storage from the
[completion protocol](completion-protocol.md). No route, queue consumer, scheduler,
provider action or approved-executor registry calls it. Benchmark dispatch remains
refused by existing compatibility guards. Synthetic fixtures supply trusted inputs;
the helpers do not authenticate a caller or verify an executor attestation.

These helpers are schema 1 only. The schema-2 job for rule `post-submission-window@1`
(`requires = {benchmark: completion@2}`) lives in `benchmarks/completion_v2.py`, described in
[verification window](verification-window.md#completion-job-schema-2-implementation-step-3);
each reader refuses the other schema's jobs. Publication recovery (`recovery.run_slice`) picks
the reader and publisher per record by its schema ([recovery slices](recovery-slices.md#schema-dispatch)).

## Trust and scope

The caller must authenticate the worker and authorize the historical cohort,
approved deployment/destination, scoped artifact reference and outcome evidence.
The grant's hashes bind those decisions; they do not prove the decisions are true.
`accept` must only receive reports already validated by that trusted board path.
A report contains schema, grant ID, outcome and an evidence digest. It cannot supply
a result's task/policy, receipt, parent, timestamp, participation or cost claims.
The board builds the proposal with trusted-worker verification; participation is
unknown/declared and both costs remain unknown. Infrastructure classification is
also the trusted caller's responsibility. Do not expose these functions directly
as an API or treat a self-advertised worker capability as authorization.

## Single grant and deterministic job

`job_id(session, expected_head)` fixes one job for each next revision. `hold_key(job)`
fixes its first grant's compute reservation. Reserve that hold before `create`,
with a scoped stable provider resource ID and the reviewed worst-case price.
`create` validates the frozen task/policy, bound admission, receipt, purpose/parent
and live held budget, then atomically persists an immutable grant. Repeating the
same authorization returns the original grant, even after expiry/publication;
different authorization is refused. It never releases a losing caller's hold,
which could be referenced by the winner. An unused hold must be reconciled against
the committed job before any later resource settlement.

Only one grant is supported. No replacement-grant authorization, resource provisioning,
verifier rerun or automatic requeue exists. A job that needs cleanup remains there
for a future reviewed provider-cleanup path. An error/cancellation cannot be reused
to start another execution. Explicit retry authorization/history remains future work.

The initial verification deadline is the earlier of the attempt deadline and the
receipt time plus the frozen verifier limit. Grant expiry cannot exceed that or
the immutable hold expiry. This deliberately cannot execute beyond the existing
attempt deadline; C2's versioned post-submission window is still required. Budget
and job documents are not one transaction. Provider cleanup/settlement or revocation
must first fence/cancel affected jobs, then reconcile their resources. A checked
hold is a reservation snapshot, not a live metering or cross-document revocation lock.

## Acceptance and recovery

`start` assigns one exact non-null lease. `renew` cannot replace or resurrect it,
shorten it under a slower heartbeat, or extend past the grant's immutable limits.
`cancel` and `expire` transact on the same job as `accept`. An early cancellation
refuses acceptance; cancellation after acceptance preserves the evidence and allows
publication. An expired running lease enters `benchmark_cleanup`, never queued. An expired queued
grant enters `benchmark_cancelled`; no execution was started. Neither action releases
a hold. Cancelling a published terminal job is a no-op.

Acceptance saves the full bounded board-built proposal, delivery digest, timestamp,
worker/lease and revision ID with `benchmark_finishing` in one transaction. An exact
delivery from that same worker/lease recovers the saved record before checking live
expiry or cancellation. A changed delivery never inherits another acknowledgement.
The full job, including binding, grant and completion, passes the 256 KiB bound.
Raw output, submitted bytes, secrets and hidden tests do not belong in this record.

`publish(job_id, at)` makes at most one append attempt for pending, due work and then
acknowledges the saved proposal atomically. A lost response or a later journal head
cannot change that proposal or rewind history. A passed or failed grade ends in
`benchmark_done`; an infrastructure error ends in `benchmark_error`. Neither means
provider teardown finished, and publication does not settle its budget hold.

Typed clock/storage interruptions persist bounded exponential backoff (at most one
hour between attempts). After 32 recorded failures the job needs operator resolution.
Head conflicts and invalid context/journals are retained immediately without another
automatic append. Only fixed error codes are stored, and inconsistent state/code/count/due metadata is
rejected. Recognized storage failures in the initial job read or acknowledgement
raise `TransientPublicationError`: a failing store cannot reliably save backoff.
The caller must use bounded service-level backoff on that same job ID. Ambiguous
acknowledgement retries preserve the saved result. Unexpected errors propagate;
the future caller must alert an operator, not repeatedly retry every exception.
Concurrent reconcilers cannot overwrite a published acknowledgement with an error,
and identical concurrent failures cannot increment one attempt multiple times.

## Tests and remaining gates

SQLite tests cover grant/delivery/cancellation races, expiry and renewal fences,
crashes or response loss at acceptance/append/acknowledgement, pure repeated callbacks,
old-revision replay, rejected forged fields, corruption, permanent conflicts and
bounded transient recovery. The required Firestore integration suite repeats delivery
and cancellation races, response loss, competing reconcilers and expired-lease refusal
on both backends. No test launches a verifier or uses a real provider.

Before enablement: authenticated intake/evidence validation and deployment approval;
old writer credential revocation; bounded indexed recovery discovery and metrics;
explicit operator resolution of blocked jobs; provider cleanup independent of corrupt
Arena context; resource inventory; grant retry authorization; account deletion and
artifact retention barriers; Firestore index exemptions; budget-window extension;
and live staging/cleanup/cost evidence. These helpers complete none of those gates.
