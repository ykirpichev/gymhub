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

### Submission and revision counts

The preview reports counts per entrant and per task from the validated journals already
read for ranking. `accepted_submissions` counts bound starts with an accepted receipt.
`awaiting_result` counts the subset with no recorded result yet. This describes the evidence
at read time and makes no claim that a verifier is running. `revised_starts` counts starts with
at least one superseding revision, including infrastructure corrections. Repeated delivery adds
nothing. Multiple revisions of one result contribute one revised start. Only the latest result
contributes to the outcome counts. The preview omits session identifiers and receipt contents.

The browser checks the task totals against each entrant, verifies coverage and participation
counts, and recomputes competition ranks by comparing exact fractions before showing the report.
Inconsistent data invalidates the entire preview. These checks do not authenticate the writer.

## Admin preview endpoint

With both `GYMHUB_ENV_TASKS=1` (or `pilot`) and `GYMHUB_ARENA_PREVIEW=1`, the board
mounts `POST /api/admin/arena/editions/{id}/standings-preview`. It requires the
existing administrator session/IAP identity and `X-Gymhub: 1`. Personal publisher,
agent and worker bearer tokens are not admin credentials. Local development auth
retains the board's local-admin behavior. The route is absent by default and is
not available on the worker-only surface. This change sets no deployment flags.

The request is exactly `{"entrant_ids": ["entrant-one", "entrant-two"]}`. The
body is streamed with a 16 KiB limit, including chunked requests; unknown or
duplicate fields, duplicate IDs and invalid rosters are refused before benchmark
storage is read. The response wraps the report in `preview` and has `Cache-Control:
no-store`. Missing editions return 404; drafts, unsupported policies, inconsistent
data or exceeded projection limits return 409 without a partial ranking.

This is an explicit administrator preview, not a public leaderboard or a polling
API. Immutable edition/task records are cached only within the request, while each
admission and journal is read fresh. For E entrants, T tasks and S bound starts,
benchmark reads are bounded by `1 + T + E*T + S`; no process-wide result cache hides
new results. Authentication may perform its own board reads. Larger deployments
still need a sealed materialized ranking and controlled refresh budget. The route
creates no jobs, admissions, receipts or results and exposes no participant write
path. An administrator's selected roster is not a certified cohort.


## Admin preview page

When the same preview gate is enabled, administrators see an **Arena standings preview** link on
Admin (`#/admin/arena`). `/api/me` advertises this capability only to admins with environment tasks
and the preview flag enabled. No deployment flag is set by this change. Non-admins and disabled
sessions do not issue preview requests from the page; the server independently enforces access.

**Load editions** calls `POST /api/admin/arena/editions-preview` with exactly `{"after": null}`.
Each call reads at most 20 edition documents in document-ID order, and returns their validated
policy/state and a collection-scoped `next` cursor. **Next page** submits that cursor. A full last
page may require an empty next read. Pages are not a snapshot: reload from the beginning to see
insertions behind the cursor. No task, admission or result collection is scanned to populate the
picker. Unreadable records are omitted with an explicit count; they never become selectable policies.
The cursor advances over them, including a page with no readable editions, so one corrupt record
cannot hide later pages. Standings still refuse invalid data without any partial result. Cursor
shape and streamed body size are checked before the page read. Both paged store APIs now count their
returned documents (or one for an empty query) in the board usage meter.

The administrator selects an edition and enters one entrant ID per line. Only supported frozen
schema-1 policies can request standings; drafts and unsupported policies are explained without
activating execution. Policy limits are shown separately from measured costs. **Load standings
preview** uses the existing bounded endpoint above, once per explicit request. There is no polling,
local-storage persistence, result export, task execution or write to benchmark records.

The page binds the response to the selected policy and exact roster. Editing the selection clears
old results and makes pending responses stale. Requests abort after 30 seconds so a hung response
cannot indefinitely block another request. Leaving the page also discards pending responses.
Invalid responses and failures show no partial standings; a denied admin session clears the roster,
policy and result display, even if the selection changed during the denied request. The advertised
capability is cleared until the next authenticated session refresh.

Results retain zero-start entrants with no rank/rate, unfinished starts, infrastructure exclusions,
unverified results, per-task coverage, and participation-claim histograms. Unknown costs remain
unknown; this projection has no charge amounts. Neither preview ranks nor participation labels are
certificates of ability or proof of a matched cohort. Frozen task identity and stored writer claims
are displayed as their stated evidence, not as independently attested execution.

Validation covers the authenticated API, gates/CSRF/worker surface, bounded paging and query metering,
plus real Chromium rendering of synthetic persisted standings at 1000 and 390 pixels. Keyboard focus,
duplicate submission, stale responses, zero-start/unfinished rows, malformed data and access loss are
exercised. This is the admin review surface; the participant Arena flow and runtime acceptance under
#133 remain open.


### Reviewing changes to a verdict

The authenticated preview counts distinct starts with a reverification (`rechecked_starts`),
a change between passed and failed during any reverification (`changed_verdict_starts`), and
an infrastructure correction (`corrected_starts`). A correction followed by two rechecks is
one revised start in both categories. A verdict that changes twice and returns to the original
still counts as changed. A reward-only adjustment with the same status leaves that count alone.
The last revision supplies the score. Previous revisions remain in the journal.

The `references-only` trace label describes the latest participation claim per start. Observed
workspace and controlled claims require an evidence digest. Neither the existence of a digest
nor a hosted workspace proves a complete trace. The preview reads no trace payload or raw
identifiers from the evidence store. It cannot authenticate the writer or certify participation.

The C1 integration test in `tests/test_benchmark_routes.py` exercises a frozen edition, admission,
submission, compute holds, grants, leases, duplicate delivery, publication and an authenticated
standings read. It checks the saved history and exact rank after an infrastructure error,
a correction and two changes of verdict. The test uses local data and simulated worker reports.
