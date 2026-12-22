# Pool execution contract — proposed C2 implementation

Issue [#131](https://github.com/ykirpichev/gymhub/issues/131), coordination
[#123](https://github.com/ykirpichev/gymhub/issues/123). This is a proposed implementation path for
our compute pool, not provider qualification or runtime enablement. The existing
execution authorization contract (removed with the benchmark package; see Git history) remains the gate.
`pool/` stays independent of `gymhub/`; its records and APIs must use generic execution terms.

## What exists, and what the new path must distinguish

At platform `994c680df871bbd5ce56d2d18a4d22a0b4604c92`:

- `pool/server.py:create_jobs` assigns new random job IDs. Job names are display labels, not
  idempotency keys. Retrying a submission can queue another job.
- `scheduler.claim` conditionally assigns a queued job. `expire_leases` and preemption can requeue
  it; a lost heartbeat is not evidence that an old process stopped.
- The cancellation route marks the job cancelled before the agent acknowledges termination.
  The current agent skips the ordinary completion report for a cancelled job.
- The Docker agent uses a relative timeout inside its execution thread, after preparation. It
  attempts cleanup on restart. This does not establish an absolute execution deadline if the
  agent dies or a delayed container create completes later.
- `DB.lock` serializes one process. Cross-process correctness needs database transactions and
  unique/conditional writes. SQLite and Postgres both expose `DB.transaction()`.

Keep these ordinary-job semantics compatible. The proposed stronger path must be explicitly opted
into by a trusted submitter and scheduled only to qualified executors. Existing agents, process
runtime, gangs, actor replicas, elastic scaling, automatic retry and preemption/requeue are outside
its first supported subset. A failure consumes this execution; a separately authorized retry needs
a new name and resource reservation.

## Durable identity and request admission

Append a migration; never modify a shipped migration. Add a dedicated execution ledger with a
unique key `(pool_id, authenticated_submitter_id, execution_name)`. Authenticate and check pool
membership for new creates. The submitter comes from the credential, not the body. Existing-name
cancel, inventory and receipt read-back use retained ownership, independently of later membership
or role changes; they still require a currently valid credential for that identity. Credential
revocation never leaves the old credential usable. An operator recovery principal must be able to
cancel and read back existing executions when a submitter can no longer authenticate. Pool admins
also get contract-path cancellation, with audited scope checks. A recovery/admin operation explicitly
names the target submitter after authorization; it always reads/writes the target's unique key,
including absent-name tombstones. Never substitute the recovery principal's ID for that target.
Pool deletion must refuse while executions are unsettled; later archival retains name, ownership
and recovery records. A name is an opaque bounded identifier, independent of the legacy job label.

The immutable request binds a canonical digest of the fully resolved execution specification
(including image digest, input digests, resource limits and isolation/network policy), deployment
identity, destination, absolute `create_by` and `expires_at`, retention requirement and contract
version. Reject unknown fields, mutable image tags, unsupported features and unreasonable bounds.
Do not log credentials, task contents or input bytes. Digests remain private linkable identifiers.

In one database transaction, check for the name and either return the existing compatible record
or insert both the ledger and its one non-dispatchable job. Use a dedicated status excluded from
the ordinary queue; it must stay non-dispatchable until the qualified path exists. The unique
constraint settles concurrent creates; after rolling back a conflicting transaction, read and
compare the winning record in a new transaction. Different immutable terms under the same name
are a conflict. Do not use only a process lock, a pre-insert lookup or the autocommit `create_jobs`
helper. Ledger/job insertion must roll back together on either backend.

New names, including absent-name cancel/inventory tombstones, consume the same operator-configured
per-submitter retained-name quota and rate allowance. Enforce the quota atomically with first-name
insertion across processes; roll back capacity on failed insertion, and never count retries twice.
A full quota refuses a new name and any complete-inventory/stop assertion which would require that
name. Existing-name read-back and closure must remain possible at the limit. Recovery acts against
the target submitter's capacity; it cannot bypass quotas by changing principal. Operators may
increase capacity explicitly, but must not evict retained names to make room. Admission integration
must handle exhaustion before issuing new work permits. No unbounded permanent-row allocation.

Provider time means Postgres `clock_timestamp()` read after the relevant row/key lock (not the
transaction-start `now()`), or the single SQLite host's UTC clock. Clock health must be monitored
against the profile's UTC skew bound; refuse new admission/dispatch and complete inventory claims
when that bound is unknown. Qualified executors need their own measured bound and fail-closed
recovery behavior. Ordinary unsynchronized server `time.time()` is not interchangeable with this
contract clock in a multi-process deployment.

For a new name, provisionally reserve the unique key inside the transaction, then read authoritative
provider time and compare it with `create_by`. At or after the deadline, roll back the entire
transaction, including quota/ledger/job writes, without reserving a machine or starting preparation.
Only a successful pre-deadline decision can commit a new create. That transaction may commit after
the deadline: it is an accepted pending create, must be included in inventory, and still cannot
start after the execution-side deadline below.
Reading a prior compatible name after the deadline never launches or recreates work. The board may
still refuse that read-back under its own stricter rules.

Name tombstones survive job/artifact cleanup and remain at least through the agreed retention
horizon. For the initial implementation, retain them indefinitely; do not invent name reuse or
payload deletion until retention and replay horizons are reviewed. A rejected request creates no
resource, but its rejection is not stop evidence: a transient refusal can be followed by a new
accepted request before the deadline. Only the explicit closed-name protocol below proves that
future creation is fenced. Deleting or restoring a database is a change of deployment identity:
do not accept old permits against a restored deployment without a reviewed recovery barrier
preserving all used names.

## Single dispatch and delayed work

The server transaction grants one execution ticket to one qualified machine, bound to the ledger,
request digest, machine identity, deployment identity and both absolute deadlines. A durable
conditional transition prevents a second dispatch and rechecks `create_by` on the provider clock.
At or after that deadline the transition refuses and closes an undispatched entry. An uncertain or
lost dispatch response is read back using the same ticket; it is never reassigned to another machine merely because a lease
expired. Exclude these jobs from ordinary `claim`, `expire_leases`, `requeue_preempted`,
`requeue_siblings`, `fail_siblings`, actor `cancel_live`/`cancel_queued`, heartbeat cancellation and
the agent's `SUPERSEDED` re-lease handling. Route their cancellation through the contract path.
`drop_machine` must refuse removal of a qualified executor with an open ticket; retiring it later
preserves its identity and receipt-verification records for the retention horizon. Pin inputs and
other required evidence through the ledger until actual stop/retention permits release, including
when a logical outcome is already cancelled; ordinary `collect_garbage` job-status checks do not
cover this lifecycle.

The executor must persist acceptance of that ticket before preparing inputs or launching code.
Replays return its durable state. It checks clock health and the create deadline before accepting
and again at the last enforceable boundary before *any charged preparation or execution*. A request
received earlier but queued beyond the deadline must refuse. Checking a timestamp immediately
before an asynchronous Docker call is insufficient: the downstream authority which can eventually
create a container must enforce the deadline, including queued calls and crash/restart recovery.

This is an unsolved executor qualification requirement, not a property of the current Docker API or
agent. An implementation must either supply a reviewed authority which serializes deadline checks
with the actual creation decision, or refuse the contract flag. A helper process checking a clock
and then invoking ordinary `docker run` does not close the delayed-create gap.

Cancellation atomically closes admission and future dispatch, then requests stop using the original
ticket. If dispatch already won, keep the execution pending/running until trusted stop evidence
arrives. If no dispatch ticket was ever granted, cancellation or reaching `create_by` can instead
atomically close dispatch and record a server-issued `never_dispatched` termination receipt. That
receipt is zero **execution** charge only under a profile with no admission/fixed charge and no
preparation before dispatch; it says nothing about the host VM invoice. Dispatch and this closure
contend on the same row, so exactly one wins. Missing receipts are never inferred from a terminal
job status. Once a ticket has been granted, the server can never issue `never_dispatched`, even if
the executor never acknowledges it. An irretrievably lost executor leaves stop unknown indefinitely
and the hold charged under Arena's existing policy. A cancelled database job, expired lease,
missing heartbeat, disconnected host or successful HTTP cancellation request is not terminal evidence. Never redispatch to make progress while the
first resource's state is uncertain.

## Expiry, inventory and charges

The executor must enforce `expires_at` outside the ordinary agent execution thread, including during
agent death, network partition, daemon restart, machine reboot and clock faults. Qualification must
state its trust/failure model and maximum clock skew. A supervisor or watchdog is a candidate, not
proof: an unbounded failure to schedule/kill or a daemon that can start a delayed create after expiry
invalidates the guarantee. Freeze/reboot recovery must refuse expired tickets before starting work.
Do not silently weaken Arena's absolute-expiry contract to a best-effort timeout.

Qualified executors must be operator-controlled hosts with separately provisioned, scoped receipt
and enforcement identities. Registration as an ordinary member-owned machine, possession of a
`pa_` agent token or a machine profile claim gives none of that authority. The operator fixes the
approved deployment and clock/enforcement policy; owners cannot convert ordinary agents into
qualified executors through self-reported capabilities. Issuer revocation stops new dispatch and
triggers recovery; retained verification material allows authentication of already-issued evidence.

Track logical job outcome separately from execution state and accounting. A trusted stop receipt
must bind the ticket, machine/deployment/request identities, all resources created for it, the
termination observation and final charge cutoff. It must account for preparation, descendant
processes and any billable cleanup. User code and ordinary result writers cannot issue receipts.
Retries return the same durable receipt; contradictory evidence refuses and requires investigation.
A missing receipt leaves stop unknown and the Arena hold reserved or conservatively charged under
its existing policy. Costs marked unknown stay unknown, not zero.

## Closed-name inventory

Cancel for an absent name must insert a closed tombstone under the same unique key used by create.
Bind the expected immutable request terms; any conflicting existing binding refuses, rather than
closing an unrelated execution. If create is in flight, the unique-key conflict either waits for
its commit and closes/reads that record, or closure wins and the create refuses. A failed or timed
out transaction produces no stop assertion. A closed tombstone cannot be reopened by any retry.

On Postgres, use `INSERT ... ON CONFLICT DO NOTHING` followed by `SELECT ... FOR UPDATE` under
READ COMMITTED for closure/inventory. A conflicting insertion waits for the other transaction;
the following statement sees and locks its committed row. A plain unique violation requires
rollback and a new transaction before reading; never continue in an aborted transaction. Any
serialization failure under stronger isolation must retry from the beginning or refuse, without
returning an inventory assertion. Read `as_of` only after the final successful lock.

For the first single-resource subset, require the caller's expected immutable terms for inventory
and serve a complete answer only at provider time at or after their `create_by`. Before that,
return an explicit incomplete/pending response. Under a transaction, insert a closed tombstone if
absent, or lock the existing name, verify the binding, and close it if never dispatched. Capture
`as_of` from the provider clock after acquiring that key/row and closing dispatch; return only after
a successful commit. Use the database unique constraint and row locking/conditional updates across
Postgres processes, or SQLite `begin immediate`. A concurrent create cannot be invisible: it either
wins the key and is read, or loses to the tombstone and cannot create. No assumed commit-latency
bound or timestamp on an ordinary read supplies this guarantee. A lock timeout refuses completeness.
The tombstone may be represented as a terminated, never-dispatched entry with its server receipt;
never return empty inventory for an unresolved name. This is provider-side bookkeeping, not resource
creation. The board still checks its stricter confirmation horizon and clock-skew bounds.

Inventory is scoped by the target submitter and exact name, after authorizing the caller to that
scope. It reports a transactionally consistent, complete ledger view with a provider `as_of` and no hidden pagination. Unknown or
malformed state refuses completeness. An accepted queued job is `pending`; an execution that might
still exist must not be mapped to `terminated`. Retained completed records remain in inventory.
The first subset permits one execution resource; rejecting unsupported multiplicity is preferable
to returning only the first resource. Any later multi-resource implementation needs a bounded,
complete inventory of every accepted create under that name.

A future multi-resource design must separately prove its inventory watermark and visibility bound;
this single-name serialization argument is not sufficient for paginated or independently committed
child resources. Keep that extension unsupported until reviewed.

Separate a pool's internal usage accounting from an upstream cloud invoice. A container stopping
does not stop billing for its host VM. The qualified profile must identify which resource is
charged, its rate and charge boundary, and prove that its stated termination ends that charge.
Do not retrofit arbitrary dollar estimates or zero-cost claims to ordinary volunteer machines.

## Implementation and qualification sequence

1. Add the bounded ledger and named-create transaction with synthetic specs, a non-dispatchable job
   status and no execution route.
   Test SQLite and real Postgres concurrent callers, conflicting retries, deadline boundaries,
   rollback between ledger/job writes, lost responses, terminal-name replay, retained tombstones,
   cancel-before-create, never-dispatched closure, quota races/exhaustion and invisibility to ordinary
   scheduler paths.
2. Wire authenticated opt-in submission and inventory only after their semantics are implemented;
   keep the provider profile unqualified. Test cross-pool/submitter denial, bounded reads, obsolete
   deployment permits, ownership/credential changes, and inventory racing an uncommitted create.
   Exercise both lock-order outcomes and refusal on lock timeout. No ordinary-job regression.
3. Implement and review the qualified executor boundary and durable single-dispatch protocol.
   Prove refusal of delayed creates and actual termination independently of the agent thread.
   Exercise cancel-versus-dispatch, lost replies, old tickets, post-stop replay, unavailable clocks,
   agent/daemon death, reboot and partition. Do not accept fake-provider success as host evidence.
4. Implement authenticated stop receipts, accounting settlement and retention, then run the reviewed
   staging qualification matrix with explicit owner-approved configuration and spend. Verify
   upstream billing boundaries where applicable, not just database state.
5. Only after every required flag has evidence, register the approved immutable deployment/profile
   and integrate the existing Arena launcher. Runtime enablement remains a separate decision.

### Implementation status

Step 1 is implemented as an internal module, `pool/executions.py`, with migration 4 (`executions`,
`execution_pins`, `execution_quota`) and `tests/test_pool_executions.py` (SQLite locally, Postgres in
CI's `pool-postgres` job, two independent DB instances per concurrency test). It has no route, no
dispatch and no executor; `production_gate()` always refuses. Its callers are trusted: they supply
an authenticated submitter, have authorized every artifact and pass the operator's retained-name
quota (no default). Specs must be exactly `pool.spec.normalize` output, with a pinned image, no
floats, no gang, retries 0, network `none` and fully resolved `sha256:` artifacts; deadlines are
integer UTC microseconds. A create takes the key, then the quota row, then each artifact's row
(sorted, `for share`), and requires each artifact to still exist and be owned by the submitter;
then it reads provider time (Postgres `clock_timestamp()`, or the SQLite host clock; health not
measured). Garbage collection deletes ownership or artifact rows one artifact per transaction,
after locking that artifact's row and re-reading the pins, so a concurrent create either pins first
or sees the deletion and refuses; chunk files are still deleted outside transactions. Pins are
derived from the terms, and reads verify each record's state, pins and held job, refusing on any
inconsistency (the database itself remains trusted). Retained terms are read with a stable
structural check, not today's `normalize`. Absent-name and never-dispatched closures record
`never_dispatched` bookkeeping, not a receipt; `get` is a plain read, not complete as-of inventory.
Every name, its terms and the artifacts of every accepted execution (pending or closed) are retained
indefinitely, bounded only by quota.

Part of step 2 is implemented as internal code only: `executions.inventory` (with
`tests/test_pool_execution_inventory.py`). It keeps step 1's trusted scope and quota inputs; there is
still no authentication, route, audit or consumer. In one transaction it takes the name's key
(inserting a closed tombstone, which uses quota, or locking and checking the existing record and its
held job against the caller's exact expected terms), then reads the provider clock. Before
`create_by` it rolls back and answers incomplete, with no `as_of`. At or after it, it closes a
never-dispatched pending record, reads the clock again as `as_of`, and answers complete only after
commit, and only if `as_of` is not before `create_by` or any time in the record (else it rolls back
and answers `clock_regressed`). Each answer is one bounded entry, marked `ledger_only_unqualified`
and clock `unmeasured`. It describes this database's record of one name, not provider resources,
physical termination or billing, and it is not the provider contract's `inventory_by_name`.
`DB.transaction(lock_timeout_ms=...)` bounds each database lock wait (SQLite busy timeout, Postgres
`set local lock_timeout`). It does not bound the process lock, connecting or total time. A wait that
runs out rolls back and raises `LockTimeout`. A timed transaction is top-level only. It checks the
connection's actual state (sqlite3 `in_transaction`, psycopg `transaction_status`, so a raw `BEGIN`
counts) and refuses before changing any setting. So inventory never answers after a savepoint release
that an outer transaction could undo, and a shorter lock timeout never outlives its transaction.
Inventory reports this refusal as `AmbientTransaction`. Untimed nested transactions behave as before.
`executions.inventory` itself takes trusted inputs. Authentication, recovery principals, operator
configuration and audit are provided by the access library described below. Rate limits, clock
health and steps 3 to 5 remain open, and `production_gate()` still refuses.

The rest of step 2's ledger access is implemented as an internal library only:
`pool/execution_access.py` (with `tests/test_pool_execution_access.py`), migration 5 and
`DB.savepoint()`. There is still no route, CLI, configuration switch, consumer or deploy flag, and
`production_gate()` still refuses. Every call takes a member token and an operator `LedgerConfig`
(fixed deployment and destination, a positive bounded per-submitter name quota and lock timeout,
re-validated at each use) and runs in one timed top-level transaction. In it, before any ledger
lock, it reads and locks the authority rows: the token's member (by token hash), the target member,
the pool and the target's pool role (Postgres `for share`; SQLite's `begin immediate` holds the
database). No authority snapshot taken before the transaction is used, and nothing transferable is
issued. Owners submit only with an explicit `admin` or `member` role in an existing pool (no
server-admin fallback) and only for the configured deployment and destination. A scope's existing
names stay readable and closable with a valid token. An absent name needs a fence: a current
submit role, or at least one retained name in that scope. So a former owner keeps their names, and
an unrelated scope refuses. Server admins (`members.is_admin`) recover a target's original key
(read, close, inventory) in an existing pool when the target scope is fenced in the same way, which
includes deleted or removed targets that retained names. Tombstones count against the target's
quota. Pool admins can close a target's names (see the pool-admin section below) but cannot read
or inventory them. Every authority refusal has one fixed message and rolls the whole transaction
back before any audit row. Revocation is a direct database change for now
(token, admin flag, member, role or pool rows). A call that locked the rows first finishes and the
revocation waits for its commit; a call waiting on an uncommitted revocation sees it. Both orders are
tested on two independent DB instances; the Postgres behaviour is shown only by CI's
`pool-postgres` job.

Audit is bounded aggregates, not access history. `execution_transitions` holds at most one
`accepted` and one `closed` row per retained name, with the actor kind (`owner`, `recovery`,
`pool_admin`, `trusted_internal`, or `pre_audit` for records from before migration 5) and the
member when known.
Reads refuse a record whose transitions are missing or do not match it. An `owner` actor must be the
record's own submitter, and acceptance is never by `recovery`; a recovery closure names the admin.
These checks use only the record itself, never today's members or roles, so history stays valid after
a member or role is removed. A record and its transitions are read in one joined statement (one
snapshot, also under Postgres READ COMMITTED), so a read that races a committed closure answers with
the state it read rather than a false CorruptLedger. The pins and held job, read afterwards, never
change after the commit that created them. Reads take no key lock and never retry.
`execution_access` counts authorized server-admin recovery calls (and pool-admin closes, below)
per (admin, pool, submitter, name or one `''` bucket for
names not retained afterwards, action, outcome). So rows are bounded by the admins who ever made
such a call, eligible scopes and the retained names (the historical maximum, not today's quota),
and arbitrary absent names never allocate rows. Authorized recovery calls are counted whether they
end ok, incomplete or with a defined ledger refusal. Authorization refusals, timeouts and unexpected
failures leave no aggregate. A count rises by one per call up to 2**53 - 1; the call that reaches
the cap is counted with `saturated` still 0. Every later call leaves the count at the cap and sets
`saturated` to 1 ("one or more calls were not counted"). This never fails a call or blocks a
closure. A counter row that breaks these rules refuses (CorruptLedger) and rolls
everything back. `min_observed_at_us` and `max_observed_at_us` are the lowest and highest clock
values observed, not first and last events: the clock is unmeasured and may move backwards.
Recovery runs its ledger work in a savepoint taken after the authority locks. An incomplete
inventory or a defined ledger refusal (Conflict, QuotaExceeded, CorruptLedger, ...) rolls the
savepoint back, then commits its counter before answering or raising. Authority refusals, lock
timeouts and other database failures roll back everything. Complete answers are built only after
the top-level commit; a savepoint release is not a commit. Database I/O or commit failures can
still lose bookkeeping, and nothing here says anything about physical teardown. Migrating to
migration 5 backfills one `pre_audit` row per recorded `accepted_at`/`closed_at`, with no actor.
Stop every older ledger writer before migrating: older code writes no transitions, so its new
records would read as corrupt. Running old and new ledger writers together is not supported
(nothing writes the ledger in production yet). Not in this slice: per-event history, audit
retention or deletion, rate limits, clock health, restore detection, executors and any enabled
service.

Pool-admin contract-path cancellation is implemented in the same internal library, close only:
`close(..., target=..., authority="pool_admin")` (with `tests/test_pool_execution_pool_admin.py`).
Owner calls (no target) and server-admin recovery (a target with no authority, or
`authority="server_admin"`) are unchanged. An authority without a target, or any value other than
those two strings, is refused before the database is touched. In the same timed transaction, the
caller must hold a valid member token and role `admin` in the existing pool. There is no fallback in
either direction: `members.is_admin` grants nothing here, and a pool admin gains nothing on the
server-admin path. The target scope must be fenced as for server recovery: a current submit role,
or a retained name, so a deleted or removed target that still has retained names stays closable.
The caller may be the target; the call is still audited as a pool-admin close. The call closes the
target's original key, absent names included: a tombstone counted against the target's quota.
`read` and `inventory` are unchanged; their explicit-target path stays server-admin only, so pool
admins get no read-back or inventory authority.

Locks are taken in this order: the caller's member row, the target's member row, the pool row, then
the caller's and the target's `pool_members` rows in one statement in member-id order. The ledger's
key, quota and clock, and every ledger write, then run inside the recovery savepoint; the counter is
written after it, and the response is built after the outer commit. The server's single-row role
change route and direct revocations serialize with a call in both orders (tested on two
independent DB instances; Postgres only in CI). The sorted statement orders a call only against
transactions that lock those role rows in the same order. A direct revocation that changes several
authority rows in another order can still deadlock with a call. The database then rolls one side
back; on the call's side everything rolls back and no aggregate is written.

The audit needs no new table or column. A closure records actor kind `pool_admin` (closed only, any
member id, the target included), and its counter uses the action key `pool_admin_close`, so the
authority used at the time is kept even for a member who is both a server admin and a pool admin.
Validation never re-reads roles, and existing rows are kept unchanged. The counter bound becomes a
sum, over every member who ever made an authorized call and each of the four action keys it used,
of eligible scopes × (retained names + 1) × 3 outcomes. Code from before this change reads a
`pool_admin` transition as corrupt: stop and upgrade every ledger reader and writer before the first
pool-admin closure.

What exists now: owner submit, read, close and inventory; server-admin read, close and inventory of
a target's key; pool-admin close of a target's key. What does not: pool-admin read or inventory,
closing by request digest instead of full terms, the pool-deletion guard (a deleted pool blocks
both server-admin and pool-admin recovery), per-event history, audit retention or deletion, rate
limits, clock health, restore detection, executors, receipts, and any route, consumer or enabled
service. `production_gate()` still refuses, and nothing serves or calls this library.

The first ledger slice can be built and tested locally/CI without creating real resources. It will
not by itself satisfy any execution guarantee beyond its demonstrated database behavior. If the
executor cannot supply deadline or expiry guarantees, leave the provider unqualified and report
that limitation; do not weaken the existing Arena contract through implementation shortcuts.

### Single-dispatch ticket bookkeeping

The next part of step 3 records a single dispatch decision in the database. It does not dispatch
work to a machine. Migration 6 adds internal executor registrations and execution tickets; the
ordinary job remains `ledger_held`, with no machine, lease, start time or execution attempt. There
is no scheduler, agent, route or provider consuming a ticket. `production_gate()` still refuses.
Registration means an operator-selected database binding, **not executor qualification**.

A trusted internal caller registers a machine against a pool, deployment and destination. The
registration also binds the machine's retained identity, including its owner, credential identity
and creation time. Ordinary registration, a machine token or self-reported capabilities cannot
create this separate binding. A changed machine identity refuses a fresh ticket. Removing a
machine without a ticket removes its executor registration in the same transaction, so a later
machine cannot inherit that registration by reusing an ID. No new credential or approval endpoint
is supplied here.

`dispatch` checks the accepted execution's exact immutable terms and issues one immutable ticket,
with at least 128 random bits in its ID. The ticket binds the scoped name, request, held job,
machine, executor registration snapshot, deployment and both deadlines. It uses the existing
provider clock only after taking the execution, machine and registration locks. A time before
acceptance or registration refuses without writing. Otherwise, at or after `create_by`, it commits
a never-dispatched closure instead of a ticket. A successful ticket insert, state change
and audit transition commit together. Failure rolls them all back. This demonstrates ordering
on the database's **unmeasured** clock; it establishes no physical creation deadline.

| Ledger state | Ticket | Close request | Meaning |
|---|---|---|---|
| `pending` | Absent | Closes as `never_dispatched` | Accepted bookkeeping, no dispatch decision |
| `closed` | Absent | Returns the retained closure | The name cannot be reopened |
| `dispatched` | Exactly one | Records `stop_requested`, remains `dispatched` | One decision; physical execution and stop are unknown |

A ticket has no terminal transition in this slice. Passing either deadline, cancellation, a lost
heartbeat or a terminal ordinary-job status cannot turn it into a stopped resource. After a ticket
exists, no call may write `never_dispatched`. Close through owner, server-admin recovery or pool-admin
recovery returns the dispatched state with bounded stop-request metadata. New stop-request times,
like registration and grant times, must be integer microseconds within 2020–2100; readers also
reject stored stop-request times outside those bounds. A successful close call
then means that the stop request was recorded, not that execution stopped. Inventory remains
incomplete with `dispatched_stop_unknown`, even after `expires_at`; it is never provider stop proof.
Quota and artifact pins survive dispatch and stop requests.

A lost-response retry recovers the same ticket only for the same machine and terms. It does not
recheck the live machine's eligibility, read the clock, issue a second ticket or reassign work.
The retained ticket carries enough immutable registration information to validate independently
of live machine state. Its reply includes the current stop request. `new` distinguishes the one
database decision from replay; neither a replay nor a fresh ticket is runtime authorization.
An actual executor still needs a separately reviewed acceptance and enforcement protocol.
Revoking a submitter's membership is not this dispatch barrier: trusted cancellation must close
the execution name. No new authenticated dispatch interface is enabled.

The locking order is deliberately narrow:

- Fresh dispatch: execution key, machine shared row lock, executor registration shared row lock,
  then provider time. Registration takes the machine exclusively before the registration row,
  so a concurrent fresh grant waits for that registration decision.
- Machine removal: process lock, timed top-level database transaction, machine exclusive row lock,
  then a separate ticket query. That query observes a ticket committed while removal waited.
- Close and inventory contend on the execution key; they need no machine lock. Existing access
  authority locks and artifact-GC ordering remain unchanged.

Both member machine removal and agent self-unregister return 409 for a machine with any ticket.
There is no receipt or retirement path that releases this guard, so it lasts indefinitely in
this slice. A lock timeout returns 503 without deleting anything. The process database lock is held during
that bounded wait, so other database work in the same process may wait too. The existing machine
authentication liveness update can also wait behind a dispatch/registration row lock; the deletion
transaction's timeout does not bound that earlier authentication step or the whole HTTP request.
Removal rechecks the
authorized machine identity under its row lock; a stale request cannot remove a replacement with
the same ID. Machines without tickets keep
ordinary removal behavior: registration, machine and cache-location removal and lease invalidation
commit together, then ordinary lease recovery runs after that commit. A lease-recovery error does
not undo the committed deletion. Neither removal route can bypass the ticket guard. The existing
agent uninstaller can still remove local configuration after a refused unregister request; this
does not remove the server record, release a ticket or prove stop. Retain operator recovery access
and resolve the server-side refusal before uninstalling a ticketed machine.

Migration 6 leaves existing execution rows and terms unchanged. Readers validate the execution,
its ticket and transitions from a consistent statement snapshot, rejecting missing tickets,
tickets on pending/closed records, inconsistent bindings and contradictory transitions. Older
servers refuse the newer migration version; older already-connected ledger writers do not
understand dispatched states. Stop and upgrade all ledger readers and writers before using this
slice, as with migration 5. The database and its direct writers remain trusted.

Tests cover independent connections on SQLite and real Postgres in `pool-postgres`: competing
grants, close-versus-grant and machine-removal races in both orders, deadline boundaries, clock
regression, rollback and lock timeout, immutable replay, machine identity changes, ordinary scheduler
exclusion, quota/pin retention, and all three access-layer close paths. These are database and HTTP
integration tests, not executor qualification. No test result in this section establishes a
physical stop, billing cutoff, absolute expiry, measured clock or complete provider inventory.

Still required: executor-side durable ticket acceptance, deadline enforcement at the actual
creation authority, independent expiry through the stated failure model, authenticated stop
receipts, scoped executor credentials, retirement/recovery, reviewed billing boundaries, and
runtime qualification. The rejected container-init timeout proposal does not supply these:
its code runs after creation, exec can race its check, a paused host can delay its timer, and a
Docker listing with a timestamp cannot account for accepted but invisible creates.
