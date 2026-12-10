# Bounded expiry discovery slices (schema 2)

`benchmarks/expiry.run_slice(store, *, phase, at, continuation=None, max_items=20,
max_seconds=5)` discovers unfinished schema-2 completion jobs that are due to
expire and applies the existing `completion_v2.expire` to each by job ID. It is
board-internal: there is no scheduler, maintenance hook, route, provider,
executor, budget-ledger or result access, and nothing enables schema 2
(`editions.freeze` and admission still refuse it). It was tested only on
synthetic schema-2 records. The caller owns the trusted board clock, a durable
checkpoint per phase, backoff scheduling and operator alerts. The
[publication recovery slice](recovery-slices.md) and its API are unchanged.

## Phases and query scope

The caller must name one phase; any other value (including `None`, a bool or a
different case) is refused before any I/O.

| `phase` | Filters (string equality) | Due field | Transition by `expire` |
|---|---|---|---|
| `queued` | `status = benchmark_queued`, `requires.benchmark = completion@2` | `grant.start_by` (`S`) | `benchmark_cancelled` at `at >= S` |
| `running` | `status = benchmark_running`, `requires.benchmark = completion@2` | `lease.expires_at` | `benchmark_cleanup` at `at >= lease.expires_at` |

`requires.benchmark` keeps schema-1 jobs (`completion@1`) out of the backend
query. Each returned record must still be an exact integer `schema: 2`, pass the
full `completion_v2._job` reader, be in the queried status, and have a due time
that is at most the cutoff, after the cursor, and equal to the page cursor,
before its identity enters a cursor or report. Anything else (a schema-1 record
relabelled `completion@2`, schema `3`/`true`/`2.0`, a tampered window or grant, a
page with more than one item, a mismatched, malformed or missing cursor, an item past the
cutoff or behind the cursor) raises `ExpiryInterrupted`. `completion_v2._job` and
`completion_v2.expire` are looked up at call time.

## Transition and races

`completion_v2.expire` is unchanged: it rereads the job inside its own
transaction and transitions only if the job is still due at the trusted `at`.
The slice reports what it observed afterwards:

- `stopped`: the job is now `benchmark_cancelled` (queued) or `benchmark_cleanup` (running);
- `not_due`: still running because a lease renewal committed after the query (left for a later pass);
- `changed`: anything else, for example a completion accepted (`benchmark_finishing`) or a queued
  job started after the query. Accepted evidence and its proposal are preserved and stay
  publishable by publication recovery.

Counts describe observed outcomes, not proof that this caller caused them. A
stopped job is not provider-stop proof. The slice never reads or writes the
budget ledger, the journal, admission or results, so it works by job ID when
that context is missing or the ledger is fenced; it never releases, tears
down or settles a hold.

## Bounds, continuation and failures

These mirror the publication recovery slice. Each slice makes at most
`max_items` (default 20, 1–100) one-document `due_page` queries and at most that
many `expire` calls. A cooperative monotonic limit (default 5, 1–30 seconds) is
checked before each query and again before `expire`. A fetched item that runs
out of time is not consumed. The cutoff is fixed for one scan. Work that becomes
due after it, or that is inserted before a consumed cursor, waits for a fresh scan
after `exhausted`.

The continuation is `{schema: 1, kind: benchmark_expiry_scan, phase, cutoff,
after, failures, next_at, failed_at}`. It owns its phase. A continuation for the
other phase, a publication-recovery continuation, or a structurally invalid one
(extra keys, cutoff after `at`, inconsistent backoff, cursor past the cutoff) is
refused before I/O, and publication recovery refuses an expiry continuation. The
store's cursor scope additionally binds the cursor to the phase's
filters/due field, cutoff and namespace.

A recognized storage interruption (`persistence._transient`: SQLite busy/locked,
Firestore aborted/deadline/unavailable) keeps the last consumed cursor and
returns `storage_unavailable` with backoff 2, 4, … 128 s. The eighth consecutive
failure returns `retry_limit`; before `next_at` or after the limit the slice does
no I/O. A lost transaction reply is safe: the next scan no longer matches the
stopped job, and `expire` on a stopped job is a no-op. A successful item resets the
failure state. Missing Firestore indexes, unknown errors, invalid cursors and
corrupt or unrelated records raise `ExpiryInterrupted`. Its `report` keeps
safe partial counts, the phase, oldest due age and the last consumed cursor, and the
private cause is kept only as `__cause__`. A retained checkpoint stops on the
same record again; it is never skipped silently.

## What this does not do

- Missing or malformed due fields can evade the backend range query. A non-integer that
  does match is refused by the store and stops the scan. This is not universal cleanup:
  The read-only [integrity audit](integrity-audit.md) (`integrity.run_slice`, phase `jobs`) reports
  such records by ID order; it repairs nothing, and its scheduling, alerting and any repair remain
  separate gates.
- Discovery of terminal jobs, or of sessions past `VD` with open holds, plus teardown,
  settlement, provider cleanup inventory, retention/deletion fencing and operator resolution,
  remain separate release gates.
- Scheduling, durable checkpoint ownership, alerting on `ExpiryInterrupted`/`retry_limit`,
  backlog monitoring and fairness between the phases are caller obligations.

## Firestore index prerequisite

Each enabled namespace needs two composite indexes, which this change does not
create:

| Phase | Fields (all ascending, then `__name__`) |
|---|---|
| `queued` | `status`, `requires.benchmark`, `grant.start_by` |
| `running` | `status`, `requires.benchmark`, `lease.expires_at` |

As for [recovery pages](recovery-pages.md), a missing index fails, with no fallback scan.

## Tests

`tests/test_benchmark_expiry.py` covers mixed queued/running work with per-phase cursors
next to schema-1 and accepted jobs; exact `S` and lease-expiry boundaries; the fixed cutoff
and item limit; time limits before and after a query; a renewed lease left running; accepted
evidence preserved and then published; a start racing expiry; lost transaction replies;
transient backoff and the retry limit; tampered, relabelled and unsupported records; index,
unknown, cursor and `expire` failures with retained cursors; malformed pages; refused
arguments and continuations, including the phase mismatch, with no I/O; and expiry with
admission, ledger and journal deleted and the ledger fenced, touching only `jobs`. The backend
suite in `tests/test_benchmark_firestore.py` repeats per-phase discovery, renewal, acceptance,
lost-reply recovery and a relabelled-record stop on SQLite and the loopback Firestore emulator.
