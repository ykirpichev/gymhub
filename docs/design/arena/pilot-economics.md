# Arena pilot economics and validation — D2 evidence plan

Issue [#136](https://github.com/ykirpichev/gymhub/issues/136), coordination
[#123](https://github.com/ykirpichev/gymhub/issues/123). The synthetic funnel and cost previews exercise the measurement plan.
A live pilot and interviews remain pending. C2 runtime cost/cleanup evidence and C4 participant
flows remain dependencies. No collection, outreach, spend, price commitment or payment system is
started by this document.

## Existing evidence and the gap

`gymhub/metrics.py` reports board-wide sign-ups, first passed-task activations, signed-in activity and
people active in both adjacent seven-day windows. These are useful product metrics; they do not
identify a fixed Arena pilot cohort or distinguish a new admitted attempt from page activity. The
existing RFC 001 targets are board-wide, not D2 decision criteria. Its manually entered `paying` count
is not payment evidence; never populate it from interview interest or follow-up opt-ins.

`gymhub/envtasks/spend.py` reports host usage priced using configured rates, per UTC day and task. Its
pilot report reads recent sessions and joins a fourteen-day task spend aggregate. Those populations
and windows need not match. Dividing that spend by the displayed starts would not establish Arena
cost per attempt. The estimate also omits some provider charges; a spending fuse is not a provider
hard cap. Preserve these existing views and label their scope.

The admin Tasks panel now also reports **recent environment sessions** by frozen roster kind.
Each start stays in its row, including cancelled and unfinished sessions. A missing roster is
unknown. A session counts as submitted once it has a submission ID. A session and its grading
result can report the same infrastructure failure, counted once. Passes and best grades use
trusted results bound to the session and submission. Account counts include accountable owners
of agent-only sessions and cannot establish human participation.

The panel shows recorded values and subtotals separately for estimated sandbox and check costs
and declared model spend. A component mean requires a value on every sampled start in that
row. A recorded zero counts. Declarations may cover only some seats. There is no combined cost
or allocation from the separate 14-day Modal series. The panel cannot establish Arena enrollment,
returns, settled costs, or coverage of every charge.

The [matched-cohort contract](cohort-export.md) defines comparison studies. This D2 plan asks a narrower
product question: who tried the pilot, who returned, what the admitted work cost, and what opt-in
participants said about a specific future offer. It does not measure ability or causal improvement.

## Freeze a pilot definition before collecting outcomes

An owner-approved pilot definition must fix the cohort enrollment interval, eligibility, edition and
task versions, permitted entrant configurations, resource policy, reporting cutoff, and follow-up
window, admissions-open interval, and the separate cost-cohort start interval. Retain changes as dated amendments. A digest alone cannot prove prior registration.

Use two separate units:

- **Participant:** one authorized enrolled human account, deduplicated across teams. Human members of
  a mixed team are participants; agent identities and service accounts are not human customers.
- **Attempt:** one bound Arena admission, using the admission ledger and result-journal semantics.
  Re-verification is a revision of that attempt. An unbound reserved or released slot is not a start.
  Aborted, cancelled, infrastructure-failed and unfinished admissions remain starts.

Enrollment must have a retained participant-use authorization and private cohort membership record;
board sign-up alone does not enroll someone. An agent-only entrant's attempts may appear in a
separately labeled operational-cost panel, never in the human funnel or returner numerator. Team
rosters are frozen per attempt. A team admission does not establish that every listed human actually
participated; report **roster-associated starts** separately from authenticated human participation.

The future writer must authenticate collection and capture sources, deduplicate identities/events,
check bindings, and retain authorized immutable input bytes. Caller-supplied counts, booleans or
hashes are insufficient evidence. Missing source coverage makes a measure unavailable; a missing
row must not silently mean zero.

## Cohort funnel and returners

The human funnel uses distinct participants in the fixed enrolled cohort, with the same reporting
cutoff. Show raw numerator/denominator and source coverage, even for zero or unavailable rates.

| Stage | Required evidence | Denominator for the displayed rate |
|---|---|---|
| Enrolled | Eligible participant with retained pilot-use authorization | Count only; invitation conversion needs a separately authorized, complete invitation register |
| Started | Participant explicitly initiated at least one bound pilot admission through an authenticated action | All enrolled participants |
| Submitted | A started participant made an authenticated submission in an attempt that same participant initiated | Started participants |
| Resolved | A submitted participant has a trusted successful (`resolved=true`) result on at least one such submitted attempt, using its latest admissible revision | Submitted participants |

This funnel measures initiating/submitting participants, not each member's contribution to team work.
Also report all admitted attempts and roster-associated participants by human, agent and mixed
configuration, without adding overlapping participant counts across those panels. Never attribute an
agent submission to every human on its roster. A participant whose teammate submitted can have a
roster-associated resolved outcome while remaining outside this strict submission funnel.

For **seven-day returners**, anchor each participant at their first authenticated initiation of a
pilot admission, `t0`. A return is their authenticated initiation of a different pilot admission in
`[t0 + 7 days, t0 + 14 days)`, using elapsed UTC seconds. A seven-day interval is exactly 604800 seconds.
The denominator includes only started participants whose full fourteen-day window is observed at the
capture cutoff, whose required source coverage is complete, and for whom admissions were available
under the declared resource policy throughout the return window. Report separately those not yet
mature, those with incomplete coverage, and those whose return opportunity was curtailed (including
closure, downtime or exhausted capacity); show excluded counts and reasons. A mature participant
with complete coverage and no return is a non-returner. Reloads, logins, verifier retries and a later
result on the original attempt do not count. Availability exclusions can bias the retained group; report them
alongside the rate rather than describing that group as the entire cohort. This is a declared D2 definition, distinct from the
existing board's rolling weekly activity metric.

Zero denominators produce null rates. Do not infer retention beyond the observed window or use the
returner rate as a human participation or ability score. Freeze decision thresholds, desired sample
size, observation period and extension/stopping rules before examining outcomes; this proposal does
not invent a validated business threshold. No confidence interval is specified here. Teams/shared
participants create dependence, so a future interval needs an independently reviewed method.

### Testing the calculation

`envtasks/pilot_funnel.py` implements the arithmetic on synthetic fixtures only.
It expects a projection of enrolled humans and bound admissions at one exclusive UTC
cutoff. Each admission already has a single latest trusted outcome, if any. Missing
attribution cannot be supplied as an agent. Duplicate identities must agree. If any
participant lacks continuous source coverage from enrollment to cutoff, the overall
human funnel is unavailable. Roster counts describe only observed records.

The return calculation tests each observed initiator separately. Exclusions are
mutually exclusive in this order — immature, incomplete through day 14, then
curtailed availability. Adjacent capacity intervals cover a window together.
A single second without admission capacity excludes that window. The tests cover
both endpoints, repeated deliveries, agent and teammate submissions and gaps in
source coverage. The module has no connection to live participant data.

## Cost per admitted attempt

Report costs separately for human, mixed and agent-only entrant configurations. Freeze each cost
cohort's eligibility and start interval; deduplicate an attempt shared by several enrolled humans.
The agent-only cohort is an operational panel, separate from the human funnel. No combined headline
is defined here. Capture all admissions in each cost cohort's fixed start interval, including
zero-result and failed starts. Return attempts count in that cost cohort only if admitted within its
start interval; any later follow-up admissions and their costs appear in a separate panel. Retention
event capture must cover the full follow-up window even when the main cost interval has ended.
For each attempt, retain private, deduplicated usage/settlement references binding its compute,
verifier, model/tool and teardown work to the admission. Re-verification costs accrue to the same
attempt. Record partial settlement and unresolved resources explicitly. Budget reservations are not
charges; a release is not evidence of no billing.

Report compute and model/tool components separately. Each component records its amount and currency,
usage interval, source and provenance (provider-billed, usage-priced estimate, declared or unknown),
and whether coverage is complete through the defined settlement cutoff. A measured usage duration
priced at a configured rate remains an estimate, not a provider invoice. Unknown model spend is null,
not zero; an explicit, supported no-model-use record may establish zero model cost.

Use one currency per aggregate. Retain the rate/version and rounding policy for estimates; any
currency conversion needs a frozen source/time policy. Do not silently add amounts from different
currencies or mix billed, estimated and declared totals into a measured total. Shared build, idle
capacity, control-plane and storage costs belong in a separate overhead panel unless a predeclared,
reproducible allocation policy assigns them exactly once. Report unallocated overhead and excluded
charge categories; direct attempt cost is not total operating cost or margin.

For each provenance and component, show the attributable subtotal, covered attempt count, total
admitted count, and pending/unknown count. A mean over fully covered attempts is explicitly a
**covered-subset mean**, with its own denominator and selection limitation. A full
cost-per-attempt is defined separately for each configuration cohort and provenance; it is null unless
all required components for every included attempt have complete coverage at that same provenance
under the declared policy. Billed costs require settled billing; complete usage-priced costs may
support an explicitly estimated mean. If compute is estimated and model cost billed, report the
component means separately, with no combined full mean. When eligible, divide the attributable total
by all admitted starts in that cost cohort, including unsuccessful ones. When the cohort has no starts, the ratio is null even if overhead exists.
Do not divide a partial subtotal by all starts and present it as an observed mean. Report outcome and
cost coverage together; a cheap unfinished attempt is not a successful outcome.

The future report must reconcile included settlements plus separately classified costs to the source
scope. Duplicate/conflicting settlement references, wrong admission bindings or corrupt histories
refuse the report rather than silently dropping records. Late invoices or result revisions produce a
new dated capture; retain the former report's scope instead of overwriting its evidence.

### Rehearsing settlement coverage

Use `gymhub.envtasks.pilot_costs.preview` with synthetic, privately attributed fixtures.
Run `python -m pytest -q tests/test_pilot_costs.py tests/test_pilot_funnel.py` for examples.
The helper performs no collection, enrollment, provider requests or writes. The report
omits account, admission, source and settlement identifiers. Aggregates still need
disclosure review before sharing.

Freeze one USD source scope and two adjacent UTC start windows. Pass the funnel's
participants and admissions with a single latest outcome per start. A later verifier
charge follows the original start. A later admission goes into the follow-up panel.
Separate compute (including verification and teardown) from model and tool costs.
Amounts are integer micro-USD and means are exact fractions in those units.

Supply three independent inputs from that capture.

- `Line` records carry a source-qualified unique reference, start and end, component,
  provenance and amount. Use a null amount for pending settlement. Never import a
  hold as a cost. For estimates, identify the frozen pricing and rounding policy.
- `source_totals` gives the known amount per source and provenance including overhead
  and exclusions. An unmatched total refuses the report. Reconciliation alone cannot
  establish complete source coverage.
- `Closure` attests complete usage for one admission, component and provenance.
  Include every matching reference exactly once. Require upstream confirmation of
  teardown and settlement before closing a billed component. A verified no-use
  component needs an explicit zero line. Without a closure the component stays
  incomplete even when all observed lines have amounts.

The covered subset can be selective. The full mean is available only with complete
coverage of all starts. For example, one complete attempt costing seven micro-USD
and one unfinished attempt with unknown model cost produce a covered-subset mean
of seven and no full mean. Missing admissions, false closures and withdrawal must
be handled by an authorized capture service before any use with real data.

## Opt-in paid-pilot interviews

The existing [task interview guide](../stateful-tasks/interviews.md) is background. For this Arena
pilot, an operator must explicitly authorize outreach and retain each person's opt-in for contact,
collected through a voluntary enrollment/product control or their own inbound request before the
first invitation. No opt-in collection control is implemented by this proposal.
Participation, recording, use of quotations and follow-up are separate choices; do not infer any of
them from an account, a team roster, or permission to view a replay. Interview notes and contact data
remain in an approved private workspace, not GitHub. Establish recipients, retention and withdrawal
handling before collecting them. Do not promise confidentiality or deletion beyond that policy.

The proposed interview covers:

1. The participant's most recent pilot attempt: their role, what they tried, where they stopped,
   and what failed or helped. Distinguish their own actions from teammate or agent actions.
2. What they currently use for the same job, including a recent actual purchase or budget decision.
3. A concrete draft paid-pilot offer: named capabilities, duration, seat/usage limits, support,
   exclusions and price/currency. Yury must approve that offer before it is shown; this plan sets no
   price and authorizes no sale. Ask who could approve it, which budget it would use and what evidence
   they would need. Preserve objections and negative responses.
4. Whether they separately opt in to a follow-up about that offer. A stated willingness to pay,
   interview booking, or follow-up request is not a purchase, revenue or a paying customer.

Record counts of authorized invitations, responses, completed interviews, evaluated offers and
explicit follow-up opt-ins, with denominators and the number declining or not responding. Retain
which offer version each person saw. Do not infer general market demand from this self-selected
sample, merge several interviews into additional customers, or replace unfavorable respondents.
No messages are sent and no payment integration is built as part of this work.

## Acceptance evidence still required

Before #136 can close, the implementation and owner-approved pilot must provide:

- Authenticated, authorized cohort capture and report generation, with tests for identity overlap,
  team attribution, missing coverage, zero starts, window boundaries, immature cohorts, revisions,
  withdrawal, duplicate settlements and unknown costs. Publication needs its own disclosure review.
- An observed cohort funnel and mature returner report with scope, denominators, coverage and capture
  provenance; fixture data alone cannot satisfy this.
- Attributable cost-per-attempt evidence with settlement coverage, unallocated overhead and explicit
  unknowns, after C2 runtime/cleanup and C4 participant-flow validation.
- Actual authorized opt-in interviews, a privately retained offer and evidence summary, limitations,
  and an owner decision against the predeclared business criteria. No invented quotes or customers.

Participant withdrawal requires the registered private linkage and policy to revoke access and
regenerate affected reports; disclose changed coverage without identifying the person. Do not call
study-local identifiers anonymous or publish small-cell data by default. The C3 contract's capture,
withdrawal and release gates also apply when a D2 report uses study data.
