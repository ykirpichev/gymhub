# Benchmark contract primitives — first A2 slice

Implementation: `gymhub/envtasks/benchmarks/{contracts,editions}.py`.
Proposal: [ADR 001](adr-001-benchmark-contracts.md).

This slice supplies data validation and storage primitives only. No routes,
sessions, workers or jobs import it. Legacy `task_versions`, `competitions`,
snapshots, native grading and ranking are unchanged. A2 remains open for admission,
capability routing, result revisions and Firestore integration evidence.

## Identity and validation

`task_manifest` validates and deep-copies the synthetic fixture shape in
`tests/fixtures/benchmarks/task-v1.json`. It accepts only schema 1 and known keys.
Source/release/instance identity, license reference, source revision, task bytes
digest, artifact limits/paths/base, verifier configuration, environment image,
resources, limits and team metadata all participate in identity. Team metadata is
an opaque integer-only object here; an importer must also apply the existing team
schema validation before publication. No upstream content or parity claims ship
in the fixture. A source/license string is provenance, not a license review.

Artifact kinds are `snapshot`, `git_patch`, and `native_solution`. Their explicit
capabilities are `benchmark/<kind>@1`; this is metadata, not an implementation of
worker routing. Patches require a full Git commit ID, literal relative paths and
positive byte/file limits. Paths are sorted before hashing; duplicate/overlapping
roots and non-printing path characters are rejected. Execution must still safely inspect actual patch or
archive contents and reject escapes. Schema 1 permits only digest-pinned images,
amd64/arm64 and no network.

Identity encoding uses Python JSON's compact escaping, keys sorted by Unicode
code point, UTF-8 and NFC-normalized strings (this is not RFC 8785). Arrays retain
order except artifact paths, which are a sorted set. Numbers are signed 64-bit
integers; floats/NaN are rejected. Key
collisions after Unicode normalization are rejected. Records are capped at
256 KiB and nesting at 16 levels, including the stored wrapper. Reserved field
names, oversized field names/paths and directly nested arrays are rejected for
Firestore Standard compatibility ([limits](https://firebase.google.com/docs/firestore/quotas),
[data types](https://firebase.google.com/docs/firestore/manage-data/data-types)).
IDs retain all 64 hex digits of SHA-256, prefixed
with `bt_`; the schema and kind are inside the hashed envelope. Display text is
not accepted in identity records and can be stored separately by a future UI.

## Storage

`publish_task(store, manifest)` uses `benchmark_tasks` and publishes transactionally.
Repeating the same publication is idempotent; differing contents under an existing
ID are refused. There is no update/delete interface. The shared Store API still
commits a write for an identical publication; account for that cost at import time.

`save_draft(store, id, policy, expected_digest=None)` creates a new draft in
`benchmark_editions`. An existing draft requires its current digest for an edit;
stale edits fail, unless the stored draft already exactly matches the requested
document (a safe retry after a lost success response). Policies bind 1–100 unique task IDs, integer UTC window bounds,
a positive attempt cap, versioned ranking/denominator names, cohort digest and
integer budgets (seconds and micro-USD). Budget zero means an explicit zero cap;
these are policy ceilings, not measured/declared participant cost. Unknown measured
cost must still remain null in the later result contract.

`freeze(store, id, expected_digest=...)` checks immutable referenced task records,
then freezes the exact reviewed policy in one edition transaction. An intervening
edit fails the digest guard. Repeat freeze is idempotent; any edit to a frozen
edition fails. New rules require a new edition. This API does not admit a run,
verify host availability, or guarantee operational image retention. A trusted
operator deleting a referenced record can break an edition; enabling competitions
requires retention policy and enforcement first. Freeze validates window ordering,
not wall-clock freshness, so archived policies can be reproduced. Admission must
reject starts outside the window and enforce the minimum of edition, task and
host time/resource limits; upload byte/file limits also need executor hard caps.

Callbacks are pure under retries and replace whole documents. They do not rely
on backend-specific nested merging. Unit tests exercise SQLite, forced callback
retry and an interleaved edit/freeze; they do not substitute for a Firestore
emulator/integration run. No new collections contain participant identities yet.

## Next implementation gates

1. Codex: per-edition/entrant/task admission ledger, stable reservation/session IDs,
   bounded reconciliation, window semantics and retry fixtures; Claude reviews.
2. Codex + Claude: explicit new job actions and rejection by old boards/workers;
   no enqueue path until mixed-version compatibility tests pass.
3. Codex: SWE-bench patch validation and verifier adapter after the above contract
   gate; Claude: Terminal-Bench compatible subset and parity evidence.
4. Both: independent isolation review, real backend validation and scoped staging
   runs before enabling new behavior. Merges/deployment remain owner decisions.
