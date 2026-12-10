# Pricing record and arithmetic helpers

`gymhub/envtasks/benchmarks/pricing.py` implements the pure record-validation and cost-calculation
part of the [execution-authorization proposal](execution-authorization.md). It does not complete
[#131](https://github.com/ykirpichev/gymhub/issues/131) or authorize any execution.

- `candidate`, `approval`, `evidence` and `profile` return independent, canonical copies and reject
  unknown fields, unsupported types, invalid identities and out-of-range values. Evidence holds at
  most 192 KiB of canonical base64, leaving room for metadata below the 256 KiB record limit.
- Candidate and profile identities bind all their canonical fields. Approval IDs bind candidate digest
  and principal; the future immutable writer must reject different bytes at an existing ID, including
  a different approval time. Evidence IDs bind the decoded body bytes; metadata is retained separately
  in the immutable record and does not affect that body identity.
- `validate_bindings` checks the exact linked evidence and approval set: matching body/approval IDs,
  provider and candidate identities, two distinct principals, and evidence captured at or before approval.
  Approval must precede profile expiry. These checks establish consistency only. Dictionaries cannot
  prove that an admin approved anything, that a price is accurate, or that a provider meets its contract.
- `reservation` calculates `E = fixed + ceil(max(P + Q + V + K, minimum) / unit) * rate` using integers.
  It refuses `E > H` and returns a hold of exactly `H`, keeping the verifier reserve intact when the
  estimate is cheaper. It reports neither measured spending nor a provider-enforced spending cap.

The schema-2 queue and verification limits apply to the calculation. Price and duration bounds keep
all supported products within the exact-integer range, with an explicit final bound check. A profile
with false provider-contract flags or a validity interval outside the present time can still be priced:
calculation is not authorization. Future launch callers must use stored profiles with validated linked
evidence and approvals, never request-supplied profile dictionaries. GPU shape descriptions are structurally supported; no task matcher
or GPU authorization is provided here.

The future board registry must read evidence and approvals from authenticated immutable storage and
check current validity, task/image/resource/deployment binding, explicit memory/storage units, provider
capabilities, profile revocation and launch fencing before issuing authority. No writer, endpoint,
scheduler, provider integration, settlement proof or runtime enablement is added by these helpers.

Pure-helper validation covers strict nested fields and types, identity and linked-record tampering, base64 and
record limits, distinct approval principals, the verification-window worked example, minimum billing,
rounding, fixed fees, the exact reserve boundary and maximal supported arithmetic. It uses no provider,
credential, database or imported task data.

## Board-internal registry

`gymhub/envtasks/benchmarks/pricing_registry.py` stores these records immutably in
`benchmark_pricing_evidence/{sha256 body digest}`, `benchmark_pricing_approvals/{pa_…}` and
`benchmark_pricing_profiles/{pp_…}`. It still adds no route, role, task matcher, launch, provider call
or enablement.

- `retain_evidence(store, record, at=)`, `record_approval(store, candidate, principal_id=, at=)` and
  `publish_profile(store, candidate, approval_ids, at=)` create a record at its content ID: absent →
  write; byte-equal → return it (a retry whose response was lost); different bytes, a tombstone or a
  corrupt/unknown document → refuse without overwriting. Evidence metadata and approval time are part
  of the stored bytes, so changing either at the same ID refuses; after a lost approval response at a
  later board time, read the approval back by ID.
- `principal_id` and `at` are trusted arguments, not authentication. Only future authenticated board
  code may call these functions, passing the auth layer's resolved admin principal and the board's own
  clock; no request body may choose either, and `GYMHUB_AUTH=dev` has no principal that may approve.
  Tests pass arbitrary strings, which proves nothing about admins.
- Approval pre-reads the candidate's (at most two) evidence records and refuses missing, mismatched,
  wrong-provider or future-captured evidence, and approval at or after `not_after`. Publication pre-reads
  both evidence records and both approvals, refuses future capture or approval relative to `at`, `at` at
  or after `not_after`, a different candidate and anything but two distinct exact principals. A future
  `valid_from` is allowed: publication is not current validity or launch authority.
- `read_profile`, `read_approval` and `read_evidence` validate the ID, the stored bytes and (for
  profiles) every linked record; missing, corrupt or tombstoned records refuse.
- Transaction callbacks see only their one document, compare it with bytes computed beforehand and read
  no other document or clock, so SDK retries and delayed calls are safe.
- Nothing deletes or retires a record. Publication and strict reads rely on evidence and approvals
  staying retained and immutable; coordinated retirement, tombstoning and garbage collection belong to
  the launch/control slice.

`tests/test_benchmark_pricing_registry.py` runs on SQLite and, in the Firestore emulator CI job, on
Firestore: identical replay, conflicts at the same ID, tombstoned/corrupt existing records, lost
responses, replayed callbacks without side reads, concurrent writers, mutation isolation, malformed IDs,
missing or tampered links, wrong provider or candidate, duplicate principals and future times.
