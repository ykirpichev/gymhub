# Recoverable admission — A2 second slice

`gymhub/envtasks/benchmarks/admission.py` adds a bounded reservation ledger and
immutable session intents. It is not connected to routes, provisioning, workers,
legacy sessions or ranking. Callers will need to authenticate and authorize the
entrant, use trusted board time, and enforce host limits before execution.

## Contract and transaction boundary

Each `(edition, entrant, task version)` maps to one full-SHA ledger ID in
`benchmark_admissions`. The edition must be frozen and the task must be an
immutable member of that edition. A request key maps to a stable reservation ID;
the ledger/reservation pair maps to a stable `bs_` session ID. Raw request keys
are not stored. Entrant IDs must be opaque identifiers, not email addresses.

`reserve` atomically checks the attempt cap and records a lease. Only starts in
the half-open edition window `[starts_at, ends_at)` are admitted. The lease is
at most 300 seconds and cannot extend past the edition's close. Concurrent
processes use the same ledger transaction rather than a query/count/create flow.
Repeated request keys return the original reservation, without extending its
lease. An expired key stays released; a genuinely new request needs a new key.

`bind` commits the reserved slot before materializing a session intent. It requires
`reserved_at <= board_time < expires_at`. The saved deadline is the minimum of
edition close and binding time plus the smaller task/edition wall-clock budget.
Repeating a bind returns the same intent and cannot renew that deadline.

```text
reserved ──bind before expiry──> bound ──materialize/recover──> immutable intent
    │                             │
    └──expiry──> released         └──slot remains counted permanently
```

Bound slots count against the edition attempt limit regardless of later results;
this module never refunds a started attempt. Only expired, unbound reservations
are released. Result/denominator accounting and any audited infrastructure retry
policy belong to a later contract and must not silently change this rule.

## Crash recovery and fencing

The Store API promises a single-document transaction, not a cross-document
transaction. The order is therefore deliberate:

1. Commit the ledger's bound state and deterministic session ID.
2. Create `benchmark_session_intents/{session_id}` if absent; otherwise require
   byte-equivalent canonical content.
3. On a lost response or process death, repeat bind or reconciliation.

`reconcile` processes one known ledger: transactionally release expired unbound
leases, then materialize all bound intents. A crash midway through those writes
is safe to retry. A stale binder cannot revive a slot released by another
transaction. A corrupt existing intent is rejected, never overwritten.

Recovery can materialize an already-expired intent for audit consistency. That
is bookkeeping, not permission to start a workspace. The eventual executor must
refuse expired deadlines and preserve idempotency when it provisions resources.
No background scan, sweeper schedule or agent execution is enabled in this PR.

## Bounds, storage and remaining gates

Ledgers retain at most 128 entries, including released-key tombstones. Admission
rejects an edition attempt cap above that bound. When history is full, a new
edition is required; entries are never silently pruned and keys never reused.
The 256 KiB canonical document bound also applies. There are no unbounded queries
inside transaction callbacks; callbacks copy their input and remain pure when
Firestore retries them. Repeated idempotent operations still use Store writes.

An intent snapshots the edition/policy/task/entrant binding, deadlines, task
resources, artifact limits and edition compute/model budgets. Resources are task
requirements, not host availability. A future dispatcher must reject an
undersized host, enforce stricter host artifact/budget/time caps, and maintain
the no-network and verifier isolation contracts. No monetary reservation or
measured-cost accounting is implemented here.

These new collections contain entrant identifiers. Before exposing admission,
add ACLs, account export/deletion handling, retention policy, and appropriately
scoped index exemptions; the existing account-data code does not cover them yet.
Also required: Firestore emulator/integration tests, resource provisioning
idempotency, task/image retention, explicit benchmark job actions and mixed-version
worker rejection. SQLite race/failure tests establish local primitive behavior
only. Legacy competition admission is unchanged.
