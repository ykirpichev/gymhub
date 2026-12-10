# Held-out assessment and signed outcome prototype — D1

Issue [#135](https://github.com/ykirpichev/gymhub/issues/135), coordination
[#123](https://github.com/ykirpichev/gymhub/issues/123).

`gymhub/envtasks/benchmarks/assessments.py` implements a bounded offline prototype with synthetic evidence. It
provides a held-out plan schema, a scoring rubric bound by schema 1 and the plan digest and Ed25519-signed outcome/status
records. It adds no endpoint, profile write, key store, real-person credential or public release.
Existing `gymhub/envtasks/profiles.py` ranges remain practice observations. Activity counts, team roles, declared
agent names and shared-profile links are not inputs to claim issuance.

## Assessment schema and declared hold-outs

A schema-1 `synthetic_assessment_plan` contains:

| Field | Meaning |
|---|---|
| `practice` | Up to 64 declared task-version/family-digest pairs |
| `held_out` | 1–64 task-version/family-digest pairs, in planned assessment order |
| `resource_policy_digest` | Binding to a proposed budget/resource policy |
| `participation_policy_digest` | Binding to a proposed assistance/participation policy |
| `rubric` | `resolved-count@1`, minimum resolved tasks, all-planned-tasks completion, uncalibrated |

Task identities and declared families must not overlap between the two splits. Duplicate task
versions refuse. Order is retained in the digest. Different held-out tasks can share a family;
that dependence must be considered during calibration. A digest and a disjoint list do not prove
registration before outcomes, hidden-test secrecy, source authenticity, unseen task families,
absence from model training or a participant's complete practice history. An empty practice list
means no practice was declared, not that there was none.

A real assessment protocol must additionally freeze its purpose, eligibility, task sampling/order,
allowed assistance, accommodations, resource limits, verifier identities, retest policy, exposure
history and analysis plan before collection. Those require trusted registration and private capture
work from C1/C3. The prototype's policy digests are references, not enforcement.

## Scoring and calibration rubric

The synthetic capture has at most one admitted attempt per held-out task. Each has a local attempt
reference and either a resolved, unresolved or infrastructure-error result digest, or an unfinished
outcome with a null result digest. Repeated task/attempt references and undeclared tasks refuse.
Missing tasks remain not started. Reverification/history ingestion is not implemented; a production
writer must select the validated latest revision using existing result-journal semantics and must
not turn a revision into another attempt. One claim says nothing about other attempts or claims
for the same subject and plan; a presenter could selectively show their best outcome. The prototype
does not enforce a retest or claim-selection policy.

The outcome reports planned, started, completed, resolved, infrastructure-error, unfinished and
not-started counts. Resolved rate is resolved/started with no infrastructure exclusion; zero starts
produce a null rate. `rubric_met` requires every planned task to finish and at least the declared
minimum to resolve. An infrastructure error is completed but unresolved, and does not leave the
denominator. This is a stated exercise rule, not a percentile or evidence of general ability.
The fixture's threshold is illustrative and has no empirical calibration.

Before any real assessment or certificate, use this calibration rubric:

| Dimension | Required evidence and decision |
|---|---|
| Intended construct | State the narrow task outcome being assessed and how items cover it; do not substitute activity or staffing proxies |
| Separation | Audit declared task and family splits, exposure records and leakage risks; report unknown training exposure |
| Scoring validity | Validate reference, starter and wrong-answer cases against independently reviewed verifiers; record failures and missingness |
| Threshold | Predeclare the decision criterion and justify it from an authorized calibration study; do not tune it on the held-out evaluation outcomes |
| Reliability | Assess repeatability and sensitivity to tasks, hardware, assistance and graders; distinguish repeated attempts from independent units |
| Uncertainty | Specify and independently validate an estimator respecting task/family/member dependence; no confidence interval is supplied here |
| Fairness and access | Review task relevance, accommodations and group-specific measurement limits using appropriate authorized data; do not infer protected traits |
| Decision use | Validate the intended use separately; this prototype does not establish employment, educational or identity eligibility |
| Change control | New tasks, limits, assistance or grading rules create new assessment/rubric identities and require review; retain supersession and revocation reasons privately |

Failure to establish these requirements leaves calibration `uncalibrated`. No amount of signatures,
practice counts or passing synthetic tests changes that label.

## Signed claim and trust boundaries

`issue(plan, observations, key=..., issuer=..., claim_id=..., subject_ref=..., issued_at=...,
expires_at=...)` returns a claim and an initial signed status. The caller supplies an Ed25519 private
key object; the module never generates, serializes, logs or persists a production key. Test keys
are public fixtures and must never be used for real signing. Claims expire within seven days.

The claim binds issuer, local claim/subject references, assessment and capture digests, outcome
counts and lifetime. Its fixed labels are `synthetic`, `unverified` identity and `uncalibrated`.
There is no field for a person's name, email, verified identity, ability level, employer decision,
raw task data, event text or code. Local references and digests are still linkable; this is not an
anonymous artifact or permission to disclose it. There is no holder binding: possessing or presenting
a claim does not prove the presenter is its subject. Task/attempt details stay in the separate capture,
but verification requires that capture, so a verifying relying party sees those details. This is not
a selective-disclosure protocol.

Signatures use [cryptography's Ed25519 implementation](https://cryptography.io/en/latest/hazmat/primitives/asymmetric/ed25519/)
([RFC 8032](https://www.rfc-editor.org/rfc/rfc8032)), with domain-prefixed canonical payload bytes.
The payload kind distinguishes claim and status. The only algorithm is Ed25519; the key ID is the
SHA-256 of the raw public key. No embedded key, key URL, algorithm switch or network lookup is trusted.
The module uses the repository's schema-1 canonical JSON (integer values, NFC strings, sorted keys,
compact UTF-8, bounded size). Signed records are mappings; a future byte-level transport must define
strict duplicate-key parsing and request limits before exposing an endpoint.

`verify` requires the independently trusted issuer public key, expected issuer/claim/subject,
expected plan, supplied synthetic capture, current time and minimum accepted status version. It
checks both signatures, all bindings, the capture-derived score, claim lifetime and status freshness.
The trust mapping, reliable clock and version floor belong to the caller; signature bytes cannot
establish those. An issuer can sign false evidence, and a key ID does not prove who controls it.
The verifier returns `scope: prototype-only`, `source_authenticity: not-established`,
`split_assurance: declared-disjoint` and the fixed synthetic/uncalibrated/unverified labels.
It does not return a real credential or establish that a human worked without assistance.

## Revocation, freshness and rollback

`advance_status` authenticates the prior signed status, increments its version and refreshes it,
or sets `revoked`. Revocation is sticky within the supplied history; a later refresh cannot
reactivate it. Status binds the exact claim payload digest, not just a reusable claim ID. Backward
status timestamps, cross-claim substitution, wrong keys and inconsistent lifetimes refuse.

Status lasts at most five minutes and never past claim expiry. Verification refuses missing,
expired, future, revoked or below-floor status. At the exact expiration boundary it is expired.
Successful verification means **active as of the signed status time**, not currently unrevoked.
An old active status can remain acceptable to a new verifier within its freshness window even if
revocation has occurred elsewhere. A verifier retaining a newer version floor rejects a lower-version
rollback. The floor does not detect conflicting active and revoked statuses signed at the same version
from one predecessor; the pure helper permits such forks. Tests demonstrate both the replay window
and this same-version fork limitation. Offline verification cannot discover withheld updates.

This is a pure prototype, not a durable revocation service. A production writer must serialize
updates, persist the latest state and never sign from an obsolete predecessor or sign competing
successors. Production anti-rollback state must bind status content as well as its version. Issuers and relying
parties need authenticated status retrieval, durable anti-rollback state, key rotation/revocation,
a defined outage policy and audit/retention controls. A copied artifact cannot be remotely erased.
No production or signing-service enablement is implied by the helper API.

## Validation and remaining work

Synthetic tests cover split/family overlap, duplicates and disclosure fields, zero starts,
unfinished/infrastructure outcomes, context/capture tampering, stronger assurance injection,
wrong algorithms/keys/signatures, cross-claim statuses, freshness/expiration boundaries, sticky
revocation and the bounded replay limitation. Node's independent crypto interface verifies the
prototype's signed wire bytes. Existing profile and ranking tests check compatibility separately.

The D1 prototype supplies schema/rubric/signature mechanics; it does not satisfy C1/C3 execution,
authenticated source capture, empirical calibration, identity assurance or real credential issuance.
Those remain prerequisites for an actual skill-profile certificate product. Keep real participants,
public publication and production signing out of this prototype.
