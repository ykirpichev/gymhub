# Admission-driven standings

`benchmarks/ranking.standings(store, edition_id, entrant_ids)` projects a bounded,
explicit roster from a frozen edition. It is a board-internal read API. The caller
must authenticate, authorize the roster, and restrict access to the returned
entrant IDs and claims. Passing IDs is not authorization, and the supplied roster
is not proof that every eligible cohort member has been included.

The only ranking policy implemented is `resolved-rate@1`: trusted passed attempts
divided by admitted bound starts, summed across the edition's tasks. Every bound
start counts once. `all-starts@1` keeps infrastructure failures in the denominator;
`exclude-infra@1` removes only infrastructure failures labeled by the trusted
writer. Unverified successes do not score, and unverified infrastructure claims do
not exclude starts. Unknown ranking or denominator policies are refused.

Each entrant/task ledger is addressed from its deterministic admission identity.
The projection does not scan results to discover starts. Missing journals remain
unfinished attempts. Unbound reservations are not starts. Each complete journal is
validated against its receipt, admission, task and policy, then its latest revision
is used. Duplicate delivery cannot add a second score; reverification can replace
the current outcome without deleting its history. Corrupt journals fail the whole
projection instead of silently omitting failed attempts.

Rates remain exact integer fractions. Equal rates share competition rank, with
entrant IDs used only to order the display. A zero denominator gives no rate or
rank. The response includes started/completed/scored/failed/unfinished counts,
per-task counts, task coverage, unknown cost counts, and participation claim
histograms. Neither a claimed human mode nor a controlled-evidence label promotes
an unverified result. Cost eligibility is reported by the existing replay contract;
this module does not rank efficiency or interpret missing cost as zero. It does
not aggregate heterogeneous upstream rewards, select best attempts, or infer a
cohort policy from its digest.

The response labels its scope as `caller-selected-roster`, verification basis as
`stored-writer-claims`, and consistency as `per-document`. The policy and cohort
digests identify the frozen rules; a separate roster digest identifies the exact
requested entrant set. The source digest covers every loaded ledger and complete
journal (including receipts with pending results). These are reproducibility
identifiers, not attestations or an edition-wide atomic snapshot. A concurrent
admission or reverification may appear on the next read. Final published standings
need a sealed snapshot or an equivalent consistency protocol before certification.

Limits are 64 entrants, 128 entrant/task cells, 512 bound starts and the existing
256 KiB canonical output bound. Exceeding a bound raises an error; it never returns
a truncated leaderboard. The function writes nothing and leaves legacy weekly
standings unchanged. Authentication, trusted result writers, frozen cohort
membership, archival/export/deletion and final publication remain C1 runtime work.
