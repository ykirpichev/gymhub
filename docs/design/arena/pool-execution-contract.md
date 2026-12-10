# Pool execution contract — proposed C2 implementation

Issue [#131](https://github.com/ykirpichev/gymhub/issues/131), coordination
[#123](https://github.com/ykirpichev/gymhub/issues/123). This is a proposed implementation path for
our compute pool, not provider qualification or runtime enablement. The existing
[execution authorization contract](execution-authorization.md#provider-contract) remains the gate.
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
membership on every operation, including read-back. The submitter comes from the credential, not
the body. A name is an opaque bounded identifier, independent of the legacy job display name.

The immutable request binds a canonical digest of the fully resolved execution specification
(including image digest, input digests, resource limits and isolation/network policy), deployment
identity, destination, absolute `create_by` and `expires_at`, retention requirement and contract
version. Reject unknown fields, mutable image tags, unsupported features and unreasonable bounds.
Do not log credentials, task contents or input bytes. Digests remain private linkable identifiers.

In one database transaction, check for the name and either return the existing compatible record
or insert both the ledger and its one queued job. The unique constraint settles concurrent creates;
retry a conflicting transaction by reading and comparing the winning record. Different immutable
terms under the same name are a conflict. Do not use only a process lock or a pre-insert lookup.

For a new name, compare authoritative provider time with `create_by` immediately before the guarded
insert. At or after the deadline, refuse without reserving a machine or starting preparation.
A transaction admitted before the deadline may commit afterward: it is an accepted pending create,
must be included in inventory, and still cannot start after the execution-side deadline below.
Reading a prior compatible name after the deadline never launches or recreates work. The board may
still refuse that read-back under its own stricter rules.

Name tombstones survive job/artifact cleanup and remain at least through the agreed retention
horizon. For the initial implementation, retain them indefinitely; do not invent name reuse or
payload deletion until retention and replay horizons are reviewed. Rejected requests need no
permanent tombstone because their expired immutable deadline cannot authorize a later create.
Deleting or restoring a database is a change of deployment identity: do not accept old permits
against a restored deployment without a reviewed recovery barrier preserving all used names.

## Single dispatch and delayed work

The server transaction grants one execution ticket to one qualified machine, bound to the ledger,
request digest, machine identity, deployment identity and both absolute deadlines. A durable
conditional transition prevents a second dispatch. An uncertain or lost dispatch response is
read back using the same ticket; it is never reassigned to another machine merely because a lease
expired. Ordinary scheduler retry/preemption paths must exclude these jobs in every entry point.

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
arrives. A cancelled database job, expired lease, missing heartbeat, disconnected host or successful
HTTP cancellation request is not terminal evidence. Never redispatch to make progress while the
first resource's state is uncertain.

## Expiry, inventory and charges

The executor must enforce `expires_at` outside the ordinary agent execution thread, including during
agent death, network partition, daemon restart, machine reboot and clock faults. Qualification must
state its trust/failure model and maximum clock skew. A supervisor or watchdog is a candidate, not
proof: an unbounded failure to schedule/kill or a daemon that can start a delayed create after expiry
invalidates the guarantee. Freeze/reboot recovery must refuse expired tickets before starting work.
Do not silently weaken Arena's absolute-expiry contract to a best-effort timeout.

Track logical job outcome separately from execution state and accounting. A trusted stop receipt
must bind the ticket, machine/deployment/request identities, all resources created for it, the
termination observation and final charge cutoff. It must account for preparation, descendant
processes and any billable cleanup. User code and ordinary result writers cannot issue receipts.
Retries return the same durable receipt; contradictory evidence refuses and requires investigation.
A missing receipt leaves stop unknown and the Arena hold reserved or conservatively charged under
its existing policy. Costs marked unknown stay unknown, not zero.

Inventory is scoped by the authenticated submitter and exact name. It reports a transactionally
consistent, complete ledger view with a provider `as_of` and no hidden pagination. Unknown or
malformed state refuses completeness. An accepted queued job is `pending`; an execution that might
still exist must not be mapped to `terminated`. Retained completed records remain in inventory.
The first subset permits one execution resource; rejecting unsupported multiplicity is preferable
to returning only the first resource. Any later multi-resource implementation needs a bounded,
complete inventory of every accepted create under that name.

A wall-clock timestamp on a query is not by itself an as-of guarantee. The implementation must
prove that every accepted create at or before `as_of - visibility_sec` is visible, including
transactions that commit after their admission check. Set a bounded transaction lifetime, use a
safe inventory watermark behind all potentially invisible accepted transactions, and refuse a
complete answer when that bound or clock health cannot be established. Exact watermark mechanics
must be reviewed with multi-process Postgres tests before setting `inventory_by_name=true`.

Separate a pool's internal usage accounting from an upstream cloud invoice. A container stopping
does not stop billing for its host VM. The qualified profile must identify which resource is
charged, its rate and charge boundary, and prove that its stated termination ends that charge.
Do not retrofit arbitrary dollar estimates or zero-cost claims to ordinary volunteer machines.

## Implementation and qualification sequence

1. Add the bounded ledger and named-create transaction with synthetic specs and no execution route.
   Test SQLite and real Postgres concurrent callers, conflicting retries, deadline boundaries,
   rollback between ledger/job writes, lost responses, terminal-name replay and retained tombstones.
2. Wire authenticated opt-in submission and inventory only after their semantics are implemented;
   keep the provider profile unqualified. Test cross-pool/submitter denial, bounded reads, obsolete
   deployment permits, and inventory racing an uncommitted create. No ordinary-job regression.
3. Implement and review the qualified executor boundary and durable single-dispatch protocol.
   Prove refusal of delayed creates and actual termination independently of the agent thread.
   Exercise cancel-versus-dispatch, lost replies, old tickets, post-stop replay, unavailable clocks,
   agent/daemon death, reboot and partition. Do not accept fake-provider success as host evidence.
4. Implement authenticated stop receipts, accounting settlement and retention, then run the reviewed
   staging qualification matrix with explicit owner-approved configuration and spend. Verify
   upstream billing boundaries where applicable, not just database state.
5. Only after every required flag has evidence, register the approved immutable deployment/profile
   and integrate the existing Arena launcher. Runtime enablement remains a separate decision.

The first ledger slice can be built and tested locally/CI without creating real resources. It will
not by itself satisfy any execution guarantee beyond its demonstrated database behavior. If the
executor cannot supply deadline or expiry guarantees, leave the provider unqualified and report
that limitation; do not weaken the existing Arena contract through implementation shortcuts.
