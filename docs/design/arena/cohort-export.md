# Matched-cohort outcome export — C3 contract proposal

Issue: [#132](https://github.com/ykirpichev/gymhub/issues/132), coordination [#123](https://github.com/ykirpichev/gymhub/issues/123).
This contract includes a [private implementation](#private-registration-and-capture) for synthetic
validation. No production endpoint or permission to use participant data is provided. The [retained team replay](team-replay.md) remains
member-specific and incomplete; it is not an outcome dataset or an ability measure.

## Question and unit

Compare a declared hybrid configuration with separately declared human and agent baselines on the
same frozen task versions and resource policy. Report resolved outcomes, incomplete attempts,
infrastructure failures and cost provenance. Do not infer ability, human-only work, autonomy,
individual contribution or staffing needs from messages, commands, card counts or replay activity.

The primary descriptive unit is an admitted attempt. The matching unit is a predeclared block
containing one entrant configuration in each comparison arm. Repeated attempts, tasks, shared human
members and shared agent configurations are dependent observations; an attempt count is not the
number of independent samples. Reusing members across blocks requires an explicit dependence plan.
Matching on task or budget alone does not establish exchangeability or a causal treatment effect.

## Freeze the protocol before outcomes

A stored protocol must be immutable and content-addressed. A digest is a binding, not proof
that it was registered before data collection. A trusted writer must retain the registration time
and reject admission to a study before its protocol is frozen. The existing admission path has no study-specific permission check.

The protocol must name:

- The frozen edition and policy digest, full task/version list, verifier and executor identities,
  task order or randomization rule, attempt limit, all-start denominator and infrastructure rule.
- Each arm's configured roster type, member count, frozen agent/model/tool versions, permitted human
  assistance, compute/model limits and workspace/network policy. Declared configuration remains
  separate from observed or controlled participation evidence.
- The matching rule and preassigned blocks, including eligibility, training/practice exposure,
  assignment method and any crossover order/washout requirements. No outcome-based rematching.
- Primary and secondary outcomes, the exact contrast, aggregation weights, independent sampling
  unit, missing-data rules, stopping rule and sample-size rationale. Any interval or test must have
  a specified estimator, dependence handling, confidence level and reproducible implementation.
- Which participants authorized the study use and restricted recipients, retention/withdrawal
  rules, and the private linkage needed to honor withdrawal. A boolean in a submitted file is not
  consent verification; the future writer must check the retained authorization records.

A protocol amendment creates a new version. Keep its timing and affected attempts visible; never
silently relabel a post-outcome amendment as a predeclared analysis. Unregistered legacy data can
support an explicitly exploratory report, but cannot be exported as a preregistered experiment.

## Matching and source validation

A first exporter should accept an explicit, authorized protocol and roster, with bounded inputs
(no collection-wide scan). Use one frozen edition for a comparison. For this first contract, every arm's compute/model limits
must equal the edition budget exactly; a budget-as-treatment study requires a later multi-edition contract. The
current readers do not enforce arm configurations. The edition's task, verifier, denominator
and budget bindings must agree with each admission ledger and result journal. Require the same
predeclared task set in each arm; keep never-started tasks visible as coverage gaps. A preassigned
entrant who never starts still gets zero-start rows for every planned task, with null rates; never
drop an entire arm or block because it has no result.

A shared edition alone does not prove matched participation: the protocol also needs member counts,
agent versions, assistance and task-order evidence. Missing or conflicting bindings must refuse a
matched label, rather than being inferred from a result's declared participation mode. Differences
intended as the treatment belong in the protocol; every other mismatch must be reported.

Read all bound admission entries, including entries whose launch was cancelled or never finished. Reserved or released
unbound slots are not attempts. Use complete validated result histories and the latest admissible
revision, preserving revision/source digests in a private provenance record. Re-verification replaces
an outcome; it never creates another attempt. A missing journal keeps its start in the denominator.
An invalid journal or source binding aborts the export; do not silently omit the offending entrant.

Reuse `results.replay` denominator semantics and `ranking.standings` source validation rather than
creating competing scoring rules. Do not accept user-supplied aggregate counts as evidence. The
current readers are consistent per document, not across an edition. A reproducible export therefore
needs retained immutable input bytes and an authenticated capture manifest; source digests alone
cannot make a changing read atomic. Preserve this limitation in captured reports.

## Restricted artifact

The proposed artifact has a versioned schema, protocol digest, capture reference, explicit scope
and completeness flags, then per-block/per-arm/per-task rows. Each row retains:

| Field group | Required meaning |
|---|---|
| Local references | Study-local block/arm/entrant labels; no account, session, team or provider IDs |
| Task binding | Frozen task/version and verifier bindings, or restricted mapped references when disclosing task identity is not authorized |
| Coverage | Planned tasks, admitted starts, completed/scored/resolved counts, unfinished and missing-result counts |
| Denominators | The frozen rule, denominator, infrastructure errors and exclusions; zero denominator produces a null rate |
| Participation | Assigned configuration separately from declared mode and provenance level; missing evidence stays missing |
| Costs | Compute and model costs separately, with unknown/declared/measured provenance and coverage; unknown is not zero |
| Provenance | Opaque capture reference; raw source identifiers and membership linkage live only in the access-controlled capture |

Keep free text, event payloads, code, artifacts, absolute activity times, credentials and raw roster
identifiers out of the artifact. A stable hash of an account ID is still linkable; do not call it
anonymization. Study-local labels, exact outcomes, task identity and rare configurations may still
identify people. This is a restricted research artifact, not a public or anonymous dataset.

The exporter must check both caller access and permitted study use for every included participant,
including members of teams. A production authorization provider, endpoint and release review remain
unimplemented. Do not expose an export merely because its caller can view a team replay.

Withdrawal requires access revocation and regeneration from the retained private membership map.
Before capture, the protocol must specify whether withdrawal deletes captured source bytes or
permits restricted retention for a stated purpose; absent that decision, capture must refuse. Regenerate the export and revoke old access before deleting linkage. Delete bytes and private
linkage when required by that policy, even if exact reproduction becomes impossible.
A regenerated artifact gets a new capture reference and an explicit withdrawal amendment; revoke
access to the original rather than silently replacing its bytes. Report removed units and coverage
effects without exposing who withdrew; do not replace them with new favorable matches. State that a previously downloaded copy cannot be recalled technically.
Public release needs a separate reviewed aggregation/disclosure policy, including protection against
small-cell and differencing attacks; choosing an arbitrary minimum group size is insufficient.

## Results and uncertainty

Show each arm's numerator and denominator, per-task coverage and predeclared matched contrasts.
Preserve incomplete starts and infrastructure exclusions. Report all planned comparisons, including
unfavorable and inconclusive ones. Keep compute and model cost analyses separate, and state how much
cost is actually measured before calculating any efficiency metric.

No confidence interval is implemented by this proposal. Until a predeclared estimator is reviewed
and the required independent units exist, return `uncertainty: unavailable` with an explicit reason.
Do not apply a binomial interval to correlated repeated attempts or interpret zero observed variance
as certainty. A future implementation must reproduce published numerical examples or an independent
reference implementation, test sparse/degenerate cases, and preserve the protocol's clustering and
missingness assumptions. Sample intervals do not remove selection, measurement or participation bias.

A report based on synthetic fixtures must say so. Actual hybrid-versus-baseline evidence requires
approved execution of the registered protocol with real observations; fixture success does not
satisfy that acceptance criterion. Outcome comparisons do not require a complete coordination log,
but any claim about coordination mechanisms or reconstructed actions still does.

## Unregistered proposal checker (first slice)

`benchmarks/cohort.py` checks a private, partial planning declaration. It is not the complete
protocol above, and it is not a registration. `cohort_proposal(value)` validates and returns a
canonical copy of a schema-1 `benchmark_cohort_proposal`:

- The edition binding: edition ID, policy digest, cohort digest, denominator rule, attempt limit
  and task set.
- Two or three arms: exactly one `mixed` arm, plus a `human` baseline, an `agent` baseline or both.
  Each arm declares its human seats and one opaque agent-configuration reference per agent seat
  (repeats are kept), its assistance and its limits.
- A matching classification. Each arm field is either a matching key or a treatment, exactly once.
  `roster_type` is always a treatment and `limits` is always a key.
- A member-reuse policy (`forbidden` or `declared-dependent`).
- Up to 32 blocks, each with one entrant per arm. Each entrant has raw entrant ID and study-local
  member labels.

Only fields defined as unordered are reordered, and nothing is silently deduplicated. Size is
bounded by the 256 KiB record limit and by the ranking entrant and cell limits.

`bind_proposal(proposal, edition_record, task_records)` compares the proposal with the supplied
contents of a frozen schema-1 edition and its exact task records. It checks the policy digest,
cohort digest, denominator rule, attempt limit and task set. It also checks that every arm's limits
equal the edition budget. It checks contents only, not authenticity: a fabricated record that is
internally consistent passes. It reads no store, clock or network.

The output never echoes entrant IDs, member labels, arm or block labels, or configuration
references. It has fixed labels:

- `status: unregistered-proposal`.
- Configuration, membership and assignment are `declared-unverified`.
- The cohort policy is `unresolved-digest`.
- Registration is `absent`.
- Participant use and task order are `unavailable`.
- `matched_label: refused`.

Reuse of labels and configurations is reported as aggregate counts, with
`independent_unit: undetermined`. These counts and the proposal digest are not anonymization, an
authorized release or a sample count.

## Private registration and capture

`benchmarks/cohort_study.py` implements a board-internal, descriptive subset of this
proposal. It has no route, production permission provider, participant recruitment,
or effect on existing edition admission. Use disposable synthetic records only until
an authorized integration supplies those controls.

1. Build a parallel-arm proposal with distinct human members. Use `protocol` with
   `scope="synthetic"` for fixtures. The design digest references retained eligibility,
   practice, assignment, agent configuration, workspace, network and sample-size decisions.
   The use-policy digest references purpose, recipients and retention. The authority must
   resolve both privately. Task order is ascending task ID, stopping is edition end and
   the comparisons and missingness rules below are fixed. No crossover or independent
   sampling claim is supported.
2. Compute `commitment(protocol(...))` with valid placeholders for the proposal's
   policy and cohort hashes. Only these two derived fields are omitted. Put that
   commitment in the edition's cohort digest, freeze and fill in both real hashes.
   `StudyRegistry.register` verifies the complete binding before opening, checks all
   assigned ledgers for prior history and returns the full protocol digest. An exact
   retry can retrieve that digest. A changed experiment needs another edition.
3. Construct the registry inside the trusted board with a private, random key of at
   least 32 bytes, authenticated actor IDs, a trusted integer Unix clock and an
   independent `authorize(actor, action, spec)` resolver. It must verify the actor,
   action, scope, recipients, study policy, actual roster, every human member's current
   authorization and expiry against retained private records for the full protocol.
   Deny by raising `PermissionError`. Success supplies an `access` receipt digest and
   `members`, one distinct receipt per seat with `entrant_id`, `member_label` and
   `receipt_digest`. Submitted declarations cannot supply this evidence. Registration,
   capture and replay require the same member receipts. Retirement requires separate
   operator authority with empty members so withdrawal can always be honored.
4. During the edition use `admit` with a board-authenticated entrant principal and
   an idempotent request key. The resolver checks this entrant's authority and
   study-wide member receipts. The registry records a permit for the reserved
   session before binding. Retry the same request after contention or interruption.
   An unused reservation contributes no start. Capture rejects any bound start
   without prior permission, including direct admissions through the generic API.
   The ledger and study document have separate transactions. A session intent is
   bookkeeping only. A launcher must independently enforce access and withdrawal.
5. After closing, `capture` reads only planned identities through standings. It
   authenticates the exact canonical reads, including absences, grant receipts,
   random capture reference and report digest together with HMAC-SHA256. Reads are
   consistent per document. A retry returns the original reference. `report` replays
   the retained reads, verifies the report digest and rechecks access before return.
   Block, role and task numbers map privately to the registration. Measured and declared
   compute and model amounts are separate exact decimal strings in micro-USD, null
   without coverage. Unknown counts include unfinished starts without results.
   Assignment alone never earns a matched label. Sensitivity bounds are descriptive.
6. On withdrawal, revoke access at the authority first. `retire` replaces the single
   study document with a terminal marker and disables the entire comparison. There
   is no amended release or participant replacement. This does not erase original
   board records, external grants, backups or downloaded copies.

The signed payload is bounded to 256 KiB. Oversize inputs abort capture without
partial output. A concurrent change fails the conditional write. Keep the collection
private. Authentication covers what the board captured, and relies on trusted writers,
storage freshness, key custody and a consistent time source. It provides neither
encryption nor protection against rollback of the whole store. A production launch
still needs launch gating, live authorization and revocation, retention operations,
an independently reviewed study design and disclosure controls.

### Workspace preflight for a registered study

After a study admission, a trusted launcher can call
`StudyRegistry.check_workspace(entrant, edition, task, session)` to check the exact
assignment again. The resolver must explicitly support the separate `workspace` action
for the authenticated entrant. A grant for admission alone is insufficient. The
registry checks the original permit, canonical bound intent, frozen policy and
current member permissions. It refuses completed or submitted starts, expired
deadlines, retired studies and concurrent registration changes. On a concurrent
change, repeat the entire check against fresh records.

The method performs no writes and returns no token. It does not launch a workspace.
The launcher still needs to enforce the decision at provisioning, handle withdrawal
during execution, reserve funds, and apply all existing runtime controls. Synthetic
tests use a simulated resolver. The live provider and launcher remain unconnected.

## Implementation and acceptance work remaining

1. Extend the partial proposal checker into complete protocol/artifact validation, with golden
   synthetic fixtures and adversarial cases: cross-policy input, unmatched configurations, missing
   results, zero-start entrants/arms, corrupt histories, repeat attempts, revisions, withdrawals and
   disclosure fields.
2. Integrate the study admission path with a launcher and a live participant-use authority. Verify
   revocation and retention across the deployment before collecting real outcomes.
3. Select and independently validate the predeclared estimator for a concrete study design. Keep
   exploratory, descriptive and preregistered reports distinguishable.
4. Run the approved hybrid and baseline study, report observations and uncertainty, and independently
   review the restricted artifact. No participant recruitment, spend or public data release is
   authorized by this document. #132 remains open until its acceptance evidence is available.

## Synthetic outcome comparisons

`benchmarks/cohort_outcomes.preview(store, proposal)` is an internal design check for a
disposable synthetic store. It checks the proposal against frozen records, then reads
each assignment through `ranking.standings`. It returns local block and task numbers
in sorted identifier order. Assigned arms and participation claims stay separate.
The check includes every planned cell, latest revisions, cost coverage counts and
all declared baselines. A malformed journal aborts the comparison.

For each baseline, take the mixed resolved rate minus the baseline resolved rate for
each block and task. Average those differences with equal weight per planned pair.
If either denominator is zero anywhere, the overall point difference is null.
The sensitivity range holds each positive denominator and its trusted passes and
failures fixed. Let every remaining included start range from failed to passed.
For a cell with no denominator, allow the full range from zero to one. Subtract
the baseline upper endpoint from the mixed lower endpoint for the smallest
difference and reverse the endpoints for the largest. Average across all planned
pairs. The output uses exact rational strings. A perfect mixed result against a
failed baseline on one task and an empty second task yields a range of 0 to 1.

These bounds describe missing information conditional on fixed denominators.
They do not quantify sampling uncertainty, future starts, changed exclusions or
revisions of scored results. The report refuses a matched label and provides no
confidence interval. It has no endpoint or writer. The private registry wraps the same
comparison. Real data still requires participant authorization and disclosure review.
