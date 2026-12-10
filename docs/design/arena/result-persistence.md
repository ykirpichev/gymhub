# Receipt and result persistence

`benchmarks/persistence.py` adds board-internal storage for one admitted attempt.
There are no public routes or worker callers yet. The caller must authenticate and
authorize the entrant/verifier, use trusted board time, validate the artifact and
verifier attestations, and approve evidence, cost and supersession claims. An
entrant-ID match checks scope; it does not authenticate a person. In particular,
passing a `trusted_worker` label to this module is not proof of worker identity.

## One atomic journal

`benchmark_result_journals/{session_id}` owns the accepted receipt, complete ordered
result history, and its latest revision ID. Each write replaces the whole document
through `Store.transact`, with pure retryable callbacks. This avoids a cross-document
head/revision or receipt/result race and SQLite/Firestore nested-merge differences.
The existing 256 KiB canonical document bound and 32-revision bound apply. History
is never truncated to fit. The journal is an application-level append-only record;
it does not defend against an administrator directly rewriting or deleting storage.

`receive` accepts the first artifact digest and trusted board timestamp within
`[bound_at, deadline)`. A matching retry returns the original receipt, even after
the deadline; another digest is rejected. A result with no artifact permanently
closes submission. A receipt and a no-artifact result racing each other cannot both
commit. Artifact upload and attestation occur before receipt acceptance; failed
uploads must not call this function.

`append` requires trusted board time (`at`) and rejects new future-dated records.
An already committed retry returns its saved identity even on an instance with a
slightly slower clock. It also requires an explicit expected head matching the proposed parent, the
persisted receipt, the bound admission and the frozen task/policy/verifier. The
existing transition and denominator rules apply. An identical committed revision
is a successful retry even if a later revision is now the head; it never rewinds
that head. Two competing new revisions have at most one winner. An `unfinished`
result cannot be recorded before the attempt's deadline.

`read` fetches the complete journal in one store read and checks scope, canonical
ordering, uniqueness, receipt binding and head consistency. A missing journal is
an unfinished admitted attempt, not a missing start. A read is a point-in-time
view of one attempt; it does not claim edition-wide snapshot consistency. A future
ranking projection must enumerate starts from admission, not just result journals.

## Recovery and compatibility

There is no separately materialized result index or head to repair. A failure
before commit leaves the old journal; a lost response after commit is recovered by
retrying the same receipt/revision. Reads and writes refuse corrupt or incomplete
journals instead of synthesizing replacement history. Inputs and stored histories
are copied, and no callback performs provider calls or mutates its input.

Only the new collection is written. Existing result documents, sessions, weekly
standings and admission accounting are unchanged. Bound starts are never refunded.

Tests cover separate SQLite connections racing receipts/results and competing
revisions, crashes before/after commit, transaction retries, old-delivery retries,
corruption, deadline checks, foreign scope and immutable receipt enforcement.
Firestore emulator evidence is still a separate integration gate.

### Typed append outcomes

`append` exposes distinct exception types for the completion reconciler:

| Type / stable `code` | Recovery rule |
|---|---|
| `ClockAhead` / `clock_ahead` | Wait for board time to reach the saved proposal timestamp; retry the same proposal. |
| `HeadConflict` / `head_conflict` | The supplied parent differs or another proposal won it; retain a conflict for operator resolution, never rebase. |
| `InvalidPublication` / `invalid_publication` | Invalid proposal, receipt, journal or admission/frozen context; retain an invalid state for operator resolution. |
| `TransientPublicationError` / `storage_unavailable` | Recognized storage interruption; commit may have occurred. Retry the exact identity with bounded backoff. |

The first three remain `Conflict`/`ContractError` subclasses for existing callers.
Recovery/race callers must catch the specific type: a broad `Conflict` handler must
not treat clock skew or invalid storage as a benign losing writer.
Only SQLite BUSY/LOCKED numeric result codes and Firestore Aborted, DeadlineExceeded,
ServiceUnavailable (including the SDK's ValueError caused by Aborted) are classified
as transient. Permission, configuration, arbitrary runtime/programming errors and
exception text are not treated as retry signals. Other SDK wrappers (for example
RetryError or rollback failures that mask an earlier failure) remain unknown;
this is deliberately narrower than every outage the Firestore SDK may surface. Unknown errors propagate and must
alert an operator rather than trigger an unbounded retry. Exception causes are for
local diagnostics; only the fixed `code` belongs in durable recovery metadata.
An already committed identical record still succeeds before clock/head checks,
including after a later revision, but cannot bypass context or journal validation.
`receive` and `read` retain their existing exception behavior.

These types do not themselves schedule retries or persist recovery state. The job
completion helpers must supply bounded backoff and durable conflict/invalid flags.

## Remaining runtime work

Before exposing this to execution: authenticated submission/verifier entry points,
artifact retention and attestation, worker lease/version fencing, authorization for
reverification and cost evidence, account export/deletion and collection retention,
Firestore index exemptions and emulator tests, and complete ranking/replay APIs.
The module does not enable a benchmark executor or establish upstream parity.

The proposed [completion protocol](completion-protocol.md) specifies authenticated lease fencing,
durable completion evidence and recoverable journal publication. It is a design for review,
not an enabled writer or executor.
