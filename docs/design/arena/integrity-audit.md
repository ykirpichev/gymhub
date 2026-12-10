# Read-only integrity audit of records the due queries miss

[Expiry discovery](expiry-slices.md) and [launch discovery](launch-records.md) find work only through
`Store.due_page`: equality filters plus an integer range on a due field. Some malformed records
no longer match those queries; others match and are rejected by the strict reader. This slice
reports malformed records without relying on those fields for discovery. It does **not** repair
them, and nothing schedules or enables it.

## Store primitive: `Store.id_page`

`Store.id_page(collection, *, limit=20, after=None)` returns `{items: [(id, doc)], next}`: at most
`limit` (1–100) documents of one collection in document-ID order, with no filter. No field of a
document decides whether or where it appears, so missing or malformed fields cannot hide it.

| Backend | Query |
|---|---|
| SQLite | `select id, data from docs where coll = ? [and id > ?] order by id limit ?` (never `_all`) |
| Firestore | `collection.order_by("__name__")[.start_after([DocumentReference])].limit(limit)`; single-field order, so no composite index |
| `PrefixedStore` | delegates with the prefixed collection |

- **Cursor.** `{scope, id}`: `scope` is a digest of the (prefixed) collection name and of the page
  kind, so a cursor from another collection, namespace or a `due_page` cursor is refused (and the
  reverse). `id` is the last returned document ID; deleting that document does not break the
  cursor. A cursor is a continuation marker, not an authorization token.
- **Validation before I/O.** Collection `[A-Za-z0-9_-]{1,128}`, `limit` an exact integer 1–100,
  cursor with exactly `scope` and `id`, `id` a string of 1–1500 UTF-8 bytes with no `/` or NUL, not
  `.` or `..`; lone surrogates are refused. These are this paging API's constraints; backend-specific
  restrictions still apply.
- **Validation of the result.** At most `limit` items; every ID satisfies the cursor rules; IDs are
  strictly increasing by UTF-8 bytes (the order of Firestore and of SQLite's `BINARY` collation) and
  after the cursor. Anything else raises `ValueError`; there is no fallback query. A store-returned ID
  a cursor could not hold (possible only in SQLite, for example one containing `/`) raises without
  naming it.
- **Exhaustion.** `next` is `None` on a short page; an exactly full final page needs one empty read.
- **Not a snapshot.** A document inserted (or rewritten) behind a consumed cursor is seen only by a
  later pass from the start; one inserted ahead is seen by this one.
- **Bound.** At most `limit` documents are returned and read per call. SQLite's physical plan may
  still walk the `(coll, id)` primary-key index; this bounds returned documents, not database CPU.

## Audit slice: `integrity.run_slice`

`benchmarks/integrity.run_slice(store, *, phase, at, continuation=None, max_items=100, page_size=20,
max_seconds=5)` audits one caller-named phase. Its only storage call is `id_page`: no state write,
repair, expiry, fence, reschedule, stop confirmation, job lease, result, publication or settlement.

| `phase` | Collection | Targets | Strict reader |
|---|---|---|---|
| `launches` | `benchmark_launches` | every document | `launches.launch` (live record or tombstone) |
| `jobs` | `jobs` | a `bj_` ID, a `benchmark_*` kind/action/status, `requires.benchmark`, or exact integer `schema: 2` | schema 2: `completion_v2._job`; schema 1: `completion._job` (looked up at call time) |

Other jobs are counted as `ordinary` and not read further. The job signals include those of
`routing.benchmark_job` (a `benchmark_*` action, any `requires.benchmark`), so a stored JSON document
the legacy queue refuses as a benchmark envelope is audited.

### Outcomes and codes

Every inspected document adds to exactly one count: `valid`, `tombstone` (launches), `valid_v1` and
`ordinary` (jobs), `invalid`, `ambiguous` or `malformed_id`. Findings are `{job_id, code}` and only
for IDs that match the benchmark job-ID pattern `bj_[0-9a-f]{64}`:

| Code | Meaning |
|---|---|
| `not_object` | the stored value is not a document (SQLite only) |
| `schema` | `schema` is not the exact integer 1 (launches) or 1/2 (jobs); `true`, `1.5`, `2.0` included |
| `kind` | not `benchmark_launch`/tombstone, or not `benchmark_completion_job` |
| `identity` | the stored `job_id`/`id` names another job |
| `status` | job status not one of the benchmark states (escapes both expiry phases) |
| `requires` | job `requires` differs from its schema's dispatch fence |
| `due_field` | launches: the record is valid with a due time derived from its own fields (null, `fence.at`, `deadline`, `start_by`), so only `due_at` is missing, malformed or inconsistent. Schema-2 jobs: a queued job without an integer `grant.start_by`, or a running job without a lease or an integer `lease.expires_at` |
| `invalid` | anything else the strict reader refuses |
| `validator_error` | the reader failed with something other than `ContractError` (a reader bug on hostile data) |
| `ambiguous` | a `bj_` ID that holds no benchmark job, listed; benchmark content under a non-`bj_` ID, or a non-document under one, only counted |

IDs that do not match the pattern (a `bj_` prefix with a malformed rest, or any launch-record ID that
is not a job ID) are only counted as `malformed_id`. Reports never contain documents, exception text,
sessions, entrants, grants or other payload. A record with several defects gets one code, from the
first check that fails (shape and header first, then the strict reader, then the field the reader's
refusal most likely concerns); the code is a triage hint, not a full diagnosis.

### Bounds, continuation and failures

- Each query asks for `min(page_size, items left)` documents (page 1–100, items 1–500), so a slice
  makes at most `ceil(max_items / page_size) + 1` queries. The cooperative time limit (1–30 s) is
  checked before each query; a fetched page is always validated in full (pure, bounded) and consumed.
- A corrupt record is reported and passed: it cannot stall the pass.
- The continuation is `{schema: 1, kind: benchmark_integrity_scan, phase, started_at, after, failures,
  next_at, failed_at}` and is refused by the other slices (and theirs by this one). It holds the last
  consumed document ID verbatim, as it must to resume: it is private durable state, never a report.
- `persistence._transient` failures keep the last consumed cursor and back off 2, 4 … 128 s; the
  eighth consecutive failure returns `retry_limit`; before `next_at` or after the limit there is no
  I/O; a successful page resets the count. A malformed page, an unpageable ID or any other error
  raises `IntegrityInterrupted` with the partial report (prior cursor) and the cause only as
  `__cause__`.
- Reasons: `exhausted` (continuation `None`; start the next pass with `None`), `item_limit`,
  `time_limit`, `backoff`, `storage_unavailable`, `retry_limit`, and `operator_required` (raised).

## What this does not claim or do

- **No integrity claim.** A slice covers at most `max_items` documents. `exhausted` means the cursor
  reached the end of the ID order during a non-snapshot pass, not that the collection is healthy;
  every report carries `snapshot: false`. Findings from one pass can be stale by the time they are
  read (a record may have been repaired or deleted since).
- **No repair or enablement.** Deciding what to do with a finding (rewrite, fence by job ID, stop the
  resource, compact) is an operator decision and stays a separate gate, as do the scheduler,
  durable checkpoint ownership, alerting and cadence (how often a full pass must complete).
- **Strict readers decide validity.** A record forged to pass the reader is valid here too; the
  readers bind identities and digests, they do not authenticate the writer.
- **Not covered.** Other Arena collections (budgets, journals, ledgers, profiles, controls), terminal
  job recovery and sessions past `VD` with open holds, and the cross-document consistency of a valid launch
  record with its job remain separate gates.
- **Cost.** A full pass reads every document of the collection once (`jobs` includes ordinary jobs).

## Tests

`tests/test_store_id_pages.py`: ID order with malformed due/schema/kind/bool/empty documents
returned verbatim, deleted cursor, insertions behind and ahead of the cursor, exact final page,
`_all`/`where_all` never used, UTF-8 order, namespace and collection scope, `due_page`/`id_page`
cursors refusing each other, every invalid argument refused before storage, unpageable SQLite IDs
refused without echo, and a fake Firestore client for the query shape (`__name__` order, reference
cursor, limit, no filter), misbehaving results and propagated errors.
`tests/test_benchmark_integrity.py`: launch and job corruption shown to evade the due queries and
then reported with the expected codes; valid launch records, tombstones, schema-1 and schema-2
jobs; ordinary jobs; malformed and private IDs never in reports; non-documents and reader errors;
item and query bounds; cursor resumption with deletion and insertion behind the cursor; time limit;
transient backoff to the retry limit with no I/O while waiting; unexpected errors and misbehaving
pages stopping with the prior cursor and no private text; continuation and argument checks before
I/O. Every audit store refuses calls other than `id_page`, and the stored documents are compared
before and after. The exercise in `tests/test_store_id_pages.py` and the two collection tests run on
SQLite and the loopback Firestore emulator (`.github/workflows/benchmark-firestore.yml`).
