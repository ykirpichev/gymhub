# Result revisions and attempt-count replay — A2 fixtures

`benchmarks/results.py` supplies pure validators and a deterministic per-ledger
projection. It has no storage writers, API callers, worker dispatch, leaderboard
or persistence migration. This is executable evidence for A2's fifth fixture;
it does not complete C1's durable result history or ranking implementation.

## Revision identity

Every result, including infrastructure errors, is a full schema-1
`benchmark_result_revision`. Its `br_` ID is the full SHA-256 of the canonical
record. Identity binds the admitted session, task and frozen policy; artifact
and verifier digests and submission receipt time; outcome and upstream reward; evidence and cost fields;
recorded time; revision number; predecessor and reason. Unknown keys are rejected.

The initial revision has number 1, no predecessor and reason `initial`.
Subsequent revisions name the preceding revision's ID and have an explicit
`reverification` or `infrastructure_correction` reason. Complete histories must
have contiguous numbers, monotonic recording times and one session/task/policy.
Forks and missing parents are errors. Identical deliveries deduplicate, and input
ordering has no effect. Artifact digest and `submitted_at` are an immutable pair,
including null: a later revision cannot introduce the first artifact. A failure
before any artifact receipt exists may carry both fields as null, but cannot
later become scored. A writer must capture the trusted receipt before recording
the initial result if this attempt is to be graded.

`reverification` permits only passed/failed → passed/failed. An
`infrastructure_correction` starts from infra_error and may remain infra_error or
become passed/failed using the same receipt. Scored attempts cannot be relabelled
as infrastructure errors or unfinished to remove them from the denominator.
An explicit unfinished result is terminal and requires no accepted submission
receipt, unlike the absence of any result. A submitted artifact whose verifier
did not finish is an infrastructure error, retaining its receipt and correction
path; labelling it unfinished is rejected.
An unverified recheck cannot supersede a trusted verdict; such failed rechecks
need separate audit records rather than a replacement scoring revision.

Recording may occur after the edition closes, but a non-null submission time must
lie in `[bound_at, deadline)` and not postdate its result. Re-verification preserves
that receipt. These are structural checks, not proof of an honest clock or receipt.

`tests/fixtures/benchmarks/result-v1.json` is synthetic. Its golden ID is
`br_1b4f6f1775d77f8fd1dfa44b8378e719b5dcc2904b610e7663fcc54976c2fb89`.

## Evidence and costs

Outcome verification (`unverified` or `trusted_worker`) is independent of
participation provenance. A declared human/agent/mixed mode stays a declaration.
Observed-workspace or controlled evidence requires a digest, but neither changes
the outcome's verification level nor proves human-only/autonomous participation.
These fields describe supplied claims: the validator does not authenticate them.

Upstream reward is a nullable rational numerator/denominator, separate from the
passed/failed status and GymHub metrics. Signed rewards are preserved; floats,
boolean numbers and zero denominators are rejected. Ungraded statuses have no
reward. A pass can have unknown reward; resolved rate uses trusted passed status,
not a guessed threshold on an upstream reward.

Model and compute costs use integer micro-USD plus independent sources:
`unknown`, `declared` or `measured`. Unknown means null; measured zero is distinct.
The projection counts efficiency-eligible attempts only when their outcome is
scored and both costs are measured. It calculates no cost-efficiency ratio or
ranking, including for known zero costs. A future writer must verify measurements.
Unknown-cost counts include admitted attempts with no result yet.

## Replay semantics

`replay(ledger, policy, records, manifest=...)` validates an admission ledger and
matches the full policy digest, task identity and pinned verifier descriptor
digest before counting. Schema 1 permits scoring only with that verifier, including
re-verification. A changed verifier needs a new task/edition or a future explicitly
versioned approval policy; arbitrary new verifier digests cannot score the frozen
edition. It uses all bound entries as the start set;
reserved and released slots do not count. Results for unknown/unbound sessions,
other tasks/policies or times before admission are rejected. Each attempt uses
its latest valid revision. Missing results stay unfinished in the denominator.

| Count | Meaning |
|---|---|
| started | Bound admission slots, independent of result count |
| completed | Latest status is passed, failed or infra_error |
| unfinished | Started minus completed, including missing result histories |
| scored | Latest passed/failed result has trusted-worker verification |
| resolved | Latest passed result has trusted-worker verification |
| infra_errors | Latest reported infrastructure errors, including unverified ones |
| infra_excluded | Trusted infrastructure errors excluded by the frozen rule |
| unverified_results | Attempts whose latest recorded result is unverified |

Two explicit denominator rules are implemented: `all-starts@1` counts every
start; `exclude-infra@1` removes only trusted infrastructure errors. Unverified
errors never remove an attempt. Unsupported rule versions fail closed.
The resolved-rate fraction is null when its denominator is zero. This is an
attempt-level fixture, not task-level best-of-attempt ranking or a claim of
official upstream parity. Re-verification rebuilds counts; it does not create
another start or refund an admission slot. No infrastructure retry policy is
implemented by excluding an attempt from a denominator.

## Bounds and remaining gates

One history accepts at most 32 input records, including duplicates, and replay
accepts at most 128 × 32 records for one admission ledger. This is a bounded batch
contract, not edition-wide pagination. Callers must deduplicate/page safely and
retain complete histories. Projection output is also canonical-size checked.

Hash links detect inconsistent supplied histories, not omitted trailing revisions
or a forged replacement chain. C1 needs an authenticated append-only writer,
optimistic head checks, durable revision/head recovery and complete snapshot reads
before using this projection. It must persist trusted submission receipts and bind verifier/artifact attestations, approve
supersession reasons, redact evidence and enforce retention. A2 still requires
Firestore integration; trust/version gates, actual executors and scoped staging
remain prerequisites for benchmark execution. Legacy results and weekly ranking
remain unchanged.
