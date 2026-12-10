# Bounded recovery query pages

`Store.due_page(collection, filters, due_field, at, limit=20, after=None)` prepares
bounded discovery for the completion reconciler. No maintenance hook, scheduler or
provider operation invokes it yet.

The query uses one to four string equality filters, a nonnegative integer Unix-time
cutoff, and a page size of 1–100. Results are ordered by `(due time, document ID)`.
It returns `items` and a `next` cursor. At most `limit` documents are returned/read
from Firestore per call, with no additional look-ahead document. An exactly full
final page therefore needs one empty next call to discover exhaustion. SQLite uses
a limited SQL query, never the `_all` materialization path; its physical query plan
may still scan/sort matching rows. This is a returned-document bound, not a promise
of constant database CPU time or a network time limit.

A cursor contains the last due time/document ID and a digest of the collection,
filters, order field and fixed cutoff. It survives deletion of the prior document.
Reusing it for another cutoff, query or PrefixedStore namespace is rejected. Page
size may change. The cursor is an internal continuation marker, not an authorization
token: callers must authorize the query scope. Supported due fields contain integer
seconds; malformed numeric values returned by the backend fail validation.

## Moving work

Pages are not a snapshot across calls. Publication changes pending jobs to published;
retries move due times forward; new work can appear before a consumed cursor. A
complete later pass must restart from the beginning to see such work. A future
reconciler must retain a fixed cutoff for a scan, cap pages/items/elapsed time per
pass, retain its cursor between bounded slices and reset after exhaustion. It must
also track oldest pending age and blocked jobs so continuously arriving work cannot
hide stalled publication. The separate [recovery slice](recovery-slices.md) implements fixed-cutoff continuation,
item/time checks and bounded service backoff. Durable scheduling, global backlog
monitoring and operator alerts remain caller obligations; no maintenance hook is enabled.

For Arena the intended query is:

```python
store.due_page(
    "jobs",
    {"status": "benchmark_finishing", "publication.state": "pending"},
    "publication.next_at", cutoff, limit=20, after=cursor,
)
```

The query returns schema-1 and schema-2 jobs alike; every returned job must still
pass its own schema's completion module's full schema/binding validation before
publication (see [schema dispatch](recovery-slices.md#schema-dispatch)). The query does not authenticate a grant or make
corrupt jobs safe. Unknown/blocked outcomes require operator attention, not a scan
that silently drops them.

## Firestore index prerequisite

The production query needs a composite collection-scope index for each enabled
namespace (`jobs` or `staging-jobs`):

| Field | Ordering |
|---|---|
| `status` | ascending |
| `publication.state` | ascending |
| `publication.next_at` | ascending |
| `__name__` | ascending (implicit final document-ID ordering) |

Schema-2 [expiry discovery](expiry-slices.md#firestore-index-prerequisite) needs two
more indexes per namespace: (`status`, `requires.benchmark`, `grant.start_by`) and
(`status`, `requires.benchmark`, `lease.expires_at`).

Missing indexes raise `FailedPrecondition`. There is deliberately no fallback to
reading the collection and filtering it locally. This change creates no production
indexes and grants no credentials; index creation remains an explicit release
prerequisite. The local emulator validates API and pagination behavior, but does
not prove that a production composite index exists or enforce all production index
requirements. Large opaque grant/proposal fields also need reviewed index exemptions
before execution is enabled.

The read-only [integrity audit](integrity-audit.md) uses a separate primitive, `Store.id_page`:
unfiltered document-ID pages with a collection-scoped cursor and a single-field `__name__` order,
so it needs no composite index and no due, kind, schema or status field can hide a document from it.

Tests exercise equal-time ordering, deleted cursor records, scope isolation,
exact-page exhaustion, moving-query behavior and fail-closed query validation.
The required backend suite runs the same pagination case on SQLite and the real
loopback Firestore emulator. A separate failure-injection test proves a missing
index cannot invoke an unbounded fallback.
