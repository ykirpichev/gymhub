# Bounded publication recovery slices

`benchmarks/recovery.run_slice` discovers and republishes only already accepted
completion proposals, schema 1 and schema 2 (see [schema dispatch](#schema-dispatch)). It is board-internal and has no scheduler, maintenance hook,
API, verifier dispatch, provider access or budget settlement. The caller must own
the namespace, trusted board clock and durable checkpoint. The existing execution
and rollout gates in [completion storage](completion-storage.md) still apply.

Each slice makes at most `max_items` one-document `due_page` queries and at most
that many publish calls (default 20, hard maximum 100). Single-item
pages deliberately trade query overhead for a checkpoint after every processed job;
there is no buffered page to lose when time runs out. Each publication still reads
and validates its bounded context/history and uses backend transactions/SDK retries.
The query count is not a count of all database reads or transaction attempts.

A default five-second monotonic budget (integer 1–30 seconds) is checked before each
query and again before publication. If a query consumes the budget, its item is not
published and its cursor is not consumed. An in-flight storage call cannot be
interrupted: configure backend RPC/transaction timeouts and an outer worker deadline
before enabling this helper. This cooperative limit is not a hard wall-time SLA.

## Schema dispatch

The query filters (`status`, `publication.state`, due field) carry no schema, so one
scan returns accepted, pending jobs of schema 1 and schema 2 in a single
`(due time, document ID)` order. Each returned record is dispatched by its own
`schema` field: an exact integer `1` is validated by `completion._job` and published by
`completion.publish`; an exact integer `2` by `completion_v2._job` and
`completion_v2.publish`. Both modules are looked up per record at call time. Any other
value (missing, `3`, `true`, `2.0`, a string) or a record that fails its schema's full
validation (binding, window, grant, lease, accepted proposal or publication metadata)
raises `RecoveryInterrupted` with the last consumed cursor, exactly like a corrupt
schema-1 job. The publisher rereads with the same schema's reader, so a record replaced
by another schema between discovery and publication also stops before any append.

Schema-2 publication reads no budget ledger: accepted evidence publishes after the
lease, `R`, `VD`, cancellation or a fence, and the slice never releases, settles or
tears down a hold. A schema-2 context that no longer validates is recorded as a typed
`invalid_publication` and reported in `blocked`, as for schema 1. A stuck or blocked
job of either schema leaves the pending query or moves past the cutoff; it does not
starve later work of the other schema.

The continuation format (`schema: 1`, `kind: benchmark_recovery_scan`) and the query
scope are unchanged, so checkpoints written before schema dispatch remain valid and
resume into mixed work. This slice recovers publication of already accepted evidence
only. Expiry of queued/running schema-2 jobs is a separate slice with its own per-phase
continuation ([expiry slices](expiry-slices.md)); the two continuations refuse each other.
Discovery of sessions past `VD` with open holds, teardown and settlement remain separate gates.

## Continuation and interruptions

Persist the returned continuation under a single owner's checkpoint or equivalent
fencing. Reuse it until `reason == exhausted`, then start a fresh scan at a new cutoff.
The cutoff remains fixed across slices even as trusted current time advances.
Inserted/rescheduled work before the cursor is discovered on a later fresh pass.
An exactly full final slice requires one subsequent empty query to prove exhaustion.
The cursor validates its query/namespace at the store boundary. A continuation with
no cursor is not namespace-bound; never transfer checkpoints between namespaces.
Checkpoints are internal state, not caller authorization or public tokens.

A recognized storage interruption leaves the last consumed cursor unchanged and
returns `storage_unavailable`. It includes service backoff of 2, 4, 8, ... 128 seconds
for the first seven interruptions and stops on the eighth consecutive failure with
`retry_limit`. Calling before `next_at` or after the limit does no I/O. Persist this
state before scheduling another slice; discarding it defeats the service retry cap.
The helper never sleeps and never retries in a loop within a failed slice.

Lost replies can leave a publication committed. Repeating discovery will either
skip the already published job or recover its identical saved proposal; it never
runs a verifier or appends a second result. A successful item resets service failure
state. The failure time, count and next-at equation are validated together so a corrupt
checkpoint cannot silently postpone work indefinitely. Per-job publication backoff/32-attempt limits remain independently durable
in the completion record. Such pending work moves to a later fresh scan.

Unknown errors, corrupt jobs, permission failures and missing Firestore indexes
raise `RecoveryInterrupted` for operator intervention. Its `report` preserves safe
partial counts, prior blocked observations and the last consumed cursor even if a
later item fails; the original exception is retained only as the private cause. Do
not publish that cause or its traceback. These errors do not consume the failing item's cursor
or cause an unbounded fallback. Retrying the prior checkpoint may replay earlier
successful items safely. A corrupt head item can stop the scan: do not blindly
retry it or silently skip it. Operator resolution and retention/deletion fencing
remain release prerequisites, including a job deleted between discovery and publish.

## Observations and caller obligations

Results contain fixed reason codes, query/attempt/outcome counts, a bounded list of
observed blocked job IDs with fixed publication error codes, and the maximum due age
among jobs observed in this slice. No raw exception, verifier output or proposal is
returned in the report. Counts describe outcomes observed by this slice, not proof
that this caller caused a transition; another publisher may win concurrently. Age measures scheduled due time, not submission age or a global backlog
estimate. A later slice cannot reconstruct a missed alert for a blocked job, since
blocked jobs leave the pending query.

Before enablement, the caller must durably retain/alert blocked outcomes, halt and
alert on `RecoveryInterrupted` (retaining its partial report) or `retry_limit`, checkpoint progress, enforce idle cadence
and fairness across fixed-cutoff passes, monitor pending/blocked backlog separately,
and provision the reviewed indexes from [recovery pages](recovery-pages.md). This
helper provides bounded observations, not that monitoring/alerting service. It does
not acknowledge cleanup, resolve conflicts, alter accepted evidence or release holds.

Tests cover multi-slice exhaustion, deleted cursors, insertion before the cursor,
time limits before/after a query, interrupted acknowledgement before/after commit,
service retry exhaustion, durable job backoff, fixed-code conflict observations,
namespace isolation and fail-closed index/corruption errors. The required backend
suite exercises a real accepted result through discovery/publication/continuation
on SQLite and the loopback Firestore emulator, with its compute hold unchanged.
`tests/test_benchmark_recovery_v2.py` covers mixed-schema order and one-item paging,
item/publish bounds, schema-2 publication after `VD`, cancellation and a fence, lost
append/acknowledgement replies, an old schema-1 checkpoint resuming into mixed work,
stuck schema-2 work not starving schema-1 work, unsupported or tampered records of
both schemas (retained cursor and counts, no quiet skip) and a schema swap between
discovery and publication. The backend suite repeats mixed dispatch, a schema-3 stop
and checkpoint resumption on both backends. Schema-2 jobs there are synthetic: freeze
and admission still refuse schema 2, and none of this is execution evidence.
