# Arena ADR 001 — benchmark artifacts and immutable editions

Status: **proposed**, A2; Codex draft for Claude review and Yury's architecture
decision. No runtime or persisted schema changes are introduced by this document.
Baseline and evidence: [audit](README.md). Tracking: [A2](https://github.com/ykirpichev/gymhub/issues/126).

## Problem

Current sessions and verification support snapshot-based Harbor tasks, native
practice and mutable weekly challenges. Benchmark comparisons additionally need
an immutable dataset/verifier identity, artifact-specific capabilities, fixed
rules and an auditable denominator. Adding optional fields alone is insufficient:
old typed writers discard unknown fields, and an old verifier must not interpret
a Git patch as a tar snapshot.

## Proposed boundaries

Retain existing task catalog, session service, roster, job queue, task hosts and
pool. Source adapters under `gymhub/envtasks/benchmarks/` produce validated task
metadata, an artifact contract and a verifier descriptor. They never provision
resources or score attempts in the web process. Existing task hosts execute
supported jobs; unsupported capabilities fail before allocating a workspace.
Current routing ignores unknown requirement keys, so merely adding a patch flag
is insufficient. Codex owns a distinct benchmark job action and explicit capability
gate proposal; Claude reviews old-board/old-worker rejection fixtures before any
enqueue path is enabled. New record types live in separate collections, keeping
schema 1 records readable throughout rolling deployment.

| Contract | Proposed fields / constraints | Compatibility |
|---|---|---|
| Benchmark reference | source, release, instance ID, source revision, license/source references, equivalence claim (`adapted` or `upstream_equivalent`) | Absent for legacy tasks. Equivalence remains adapted until pinned differential evidence exists. No hidden test material in public fields. |
| Artifact contract | version, kind (`snapshot`, `git_patch`, `native_solution`), byte/file limits, allowed paths, base revision when required | Absence means legacy snapshot for Harbor; native practice retains its existing path. A patch requires an explicit worker capability; never infer from file extension. |
| Verifier descriptor | versioned harness ID, harness revision, environment image digest, configuration digest, required architecture and capability | Trusted private descriptor; allowlisted executable configuration, not arbitrary participant commands. Public projection contains only non-secret identity. |
| Competition edition | immutable task-version IDs, policy digest, cohort policy, window, attempt/denominator rule, budget policy, ranking algorithm version | New collection and explicit opt-in path; legacy `competitions` and weekly ranking unchanged. |
| Session / submission / result binding | edition ID and policy digest, task-version ID, artifact kind/version/hash, verifier identity, result revision | Bind at admission and preserve through retries and re-verification. Reject mismatches rather than silently using the latest policy. |

New task identity must bind the benchmark reference, artifact contract and verifier
descriptor as well as current task bytes. Preserve existing task IDs when no new
contract is present. For new tasks, hash a canonical versioned envelope; store the
legacy task-bytes digest separately so existing task-host byte checks can remain
explicit. Include image digest, limits, resource requirements and team parts.
Exclude timestamps and display-only labels from identity. Use a versioned envelope,
full SHA-256 IDs, sorted-key compact UTF-8 JSON and NFC-normalized strings; reject
floats, non-finite values and normalized-key collisions in identity records.
Limits use integer units. Pin fixtures before an importer implements this envelope.

## Edition lifecycle and admission

Proposed states: draft → frozen → closed. An admin can edit only a draft; a change
to frozen rules creates a new edition. Freeze validates nonempty unique task IDs,
their existence and verifier capabilities, finite budgets, time window, cohort
policy and denominator rules. A transaction on the edition document binds the
canonical policy digest and immutable manifest. A digest identifies rules; it is
not a signature or proof of trusted execution.

Admission first freezes or reads the frozen edition transactionally. Each start
uses an idempotent admission key and binds the immutable edition/digest. A separate
per-entrant admission ledger reserves attempts transactionally. Because the store
API does not promise a multi-document transaction, session creation must be an
idempotent second step with durable reservation state and retry/reconciliation.
Never implement a check-then-create count that permits concurrent starts to exceed
the limit. Bound ledger growth; define cleanup only after retention requirements.

Codex owns the proposed ledger shape, Claude reviews it: one keyed document per
(edition, entrant, task), with reserved → bound(session_id) → consumed/released
entries. Freeze writes the edition once; admissions must not rewrite that hot
document. Finalize timeout, reconciliation ownership and stable session-ID reuse
before admission code. Transaction callbacks must be pure under retries and cannot
assume cross-document query/update support in the Store interface.
Acceptance requires concurrent freeze/edit/start tests,
duplicate admission, crash after reservation, retry after session creation, and
budget release without restoring a consumed scored attempt. A failed reservation
must never provision a workspace. Force transaction callback retries in fixtures.
Set ledger and standings size bounds below Firestore's document limit; define
partitioning before allowing unbounded entries. Retain pinned task documents,
images and verifier descriptors through the event and re-verification window.
Freeze uses board time; admission and submission window boundaries require
explicit fixtures, including a start immediately before closing.

## Results, evidence and denominators

Preserve the existing weekly ranking and trusted-worker gate. Benchmark editions
explicitly distinguish started, completed, scored, infrastructure-excluded and
unfinished attempts. Predeclare which failures and budget exhaustion count as
unsolved and which infrastructure errors receive a bounded retry. Replay must
produce the same counts; duplicate completion cannot add a second attempt.

Keep outcome verification separate from participation provenance (declared BYO,
observed workspace, controlled tooling/identity). Hosted activity alone does not
prove human-only or autonomous participation. Unknown model cost stays null and
is excluded from efficiency ranking, never treated as free. Preserve upstream
resolved rate / reward separately from GymHub time, cost and team metrics.

Today `service.finish` preserves the first passed/failed result, while a prior
error can be replaced by a later completion. Re-verification changes standings
in place and retains a single original value; it does not create result revisions.
For new editions, treat every recorded status, including infrastructure errors,
as an immutable revision. Do not overwrite a published verdict when a new verifier runs: store immutable
result revisions with explicit supersession and reason, then update a projection.
The current re-verification path is not evidence that revision history is already
implemented. C1 owns this delta after A2.

## Rolling compatibility and fixtures

The current `_Doc.from_dict` selects only declared dataclass fields, so typed
read → write drops unknown keys. Existing records must remain readable, but new
benchmark data must not be written through old typed models. Use dedicated new
records plus whole-document transactions for bindings, and route new jobs only
to explicitly capable workers. If an existing field is renamed, retyped or given
new execution semantics, bump that contract's schema and supply an explicit old
reader after coordinating every reader; do not silently reuse schema 1. A schema 1 reader cannot be assumed to
reject a new optional artifact kind.

Before implementing B1/B2, A2 must publish executable fixtures for:

1. Legacy task/session/submission/result/competition records retaining behavior;
   unknown-field handling tested at actual writer call sites, not only dataclasses:
   full-session transition writes, `service.create_session` member allowlists,
   `service.finish` result construction, and `competitions.set_week` replacement.
2. A pinned benchmark task envelope with deterministic digest; metadata changes
   affecting verdicts change identity, display-only changes do not.
3. Snapshot versus patch versus native artifact dispatch; old worker rejects a
   new capability; no patch/snapshot fallback or hidden test leakage.
4. Frozen edition edit rejection and idempotent/concurrent admission with durable
   reservation recovery on SQLite and a Firestore emulator or equivalent test.
5. Evidence axes, nullable cost, infrastructure status and replayed denominators;
   duplicate completion and re-verification do not rewrite history.

## Delivery sequence and decisions

This draft is the review gate, not A2 completion. Next: agree the identity and
admission shapes; implement records/helpers and fixtures in a small separate PR;
then capability routing and API behind a default-off flag; only then B1/B2.
Do not change `gyms.lock`, deploy a provider, or claim official benchmark parity
as part of the schema work.

Reviewers should resolve: (1) new-record versus additive-binding ownership,
(2) admission ledger and recovery shape, (3) precise canonical envelope,
(4) result revision retention, and (5) a pinned license-reviewed benchmark sample.
Yury's acceptance is required before adopting the architecture or merging.
