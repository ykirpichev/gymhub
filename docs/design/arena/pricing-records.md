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

Validation covers strict nested fields and types, identity and linked-record tampering, base64 and
record limits, distinct approval principals, the verification-window worked example, minimum billing,
rounding, fixed fees, the exact reserve boundary and maximal supported arithmetic. It uses no provider,
credential, database or imported task data.
