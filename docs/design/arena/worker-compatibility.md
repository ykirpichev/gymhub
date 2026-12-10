# Benchmark worker compatibility gate

Benchmark dispatch remains disabled. The `benchmark_*` action namespace is
reserved (`benchmark_verify_v1` is the proposed verification action). Any job
with one of these actions, or with a `requires.benchmark` key, is refused by the
updated queue regardless of advertised capabilities. This includes empty,
malformed and future requirement values. A benchmark requirement attached to a
legacy action cannot fall through to snapshot verification or native grading.
Non-object job requirements are also unrunnable, so a malformed queued record
does not crash leasing or block valid jobs behind it. Missing requirements remain
valid for legacy jobs.

For capability diagnostics, `requires.benchmark` is a single exact string:
`benchmark/snapshot@1`, `benchmark/git_patch@1`, or
`benchmark/native_solution@1`. Workers would advertise a `capabilities.benchmarks`
list. An absent list, a string instead of a list, another artifact kind or another
version cannot satisfy it. A match is necessary but does not enable execution.
No shipped runner advertises these capabilities yet.

The legacy worker bundle/snapshot download and workspace-upload endpoints also
refuse benchmark envelopes already in storage, before opening blobs, reading an
upload body or invoking legacy submission/merge handlers. Matching the current
worker alone does not authorize benchmark artifact access.

Both the ordinary runner and Modal host reject benchmark envelopes before
fetching bundles/snapshots, parsing legacy job fields or allocating workspaces.
They report an execution error, not a grading verdict. The legacy `bench` action
(kernel timing) is unchanged. Tests cover direct queue access, worker API leasing,
runner dispatch and Modal dispatch without starting workloads.

These changes cannot retrofit already deployed binaries. Old boards ignore
unknown requirement keys, and old runners may fall through to legacy adapters.
Therefore do not enqueue benchmark jobs into a store accessible to old direct
runners, or enable a benchmark producer during a rolling board upgrade. Before
dispatch is enabled, require upgraded board/worker versions, an explicit trusted
worker gate, a real artifact-specific executor, validated immutable task/policy
context, deadline/resource enforcement and rollout tests. Claiming a capability
alone must never confer trust. Pool bridges must validate the actual destination's
capability rather than inheriting the bridge's claim.

The admission and intent collections remain separate and produce no queue jobs.
Firestore integration, retention rules and scoped staging remain release gates.

The generic queue update and completion functions also refuse benchmark envelopes,
including records already present with a matching worker and lease. The worker API
returns a stop request for updates and 409 for completion; neither path changes
the record or invokes legacy grading, session, usage or progress side effects.
Generic completion accepts only `running`, so unknown/future states cannot be
claimed as legacy work. This does not retrofit older deployed binaries or protect
a database from a principal with direct write credentials; the rollout gates above
still apply.

The proposed [completion protocol](completion-protocol.md) specifies authenticated lease fencing,
durable completion evidence and recoverable journal publication. It is a design for review,
not an enabled writer or executor.
