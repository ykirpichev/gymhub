"""Authenticated internal access to the execution ledger (#131; docs/design/arena/pool-execution-contract.md).

An internal library over pool/executions.py, with no HTTP route, CLI, config switch or consumer: nothing
calls it yet, and `executions.production_gate()` still refuses every contract admission. Every answer is
ledger-only (`evidence` ledger_only_unqualified) on an unmeasured clock, and never holds a spec, a token
or a credential.

Who may do what (a member token, checked in the same transaction as the ledger work)
  submit(db, token, pool, name, request, config=...)          owner: create, or read back the same terms
  read(db, token, pool, name, config=..., target=None)        owner, or server-admin recovery of `target`
  close(db, token, pool, name, request, config=..., target=None, authority=None)
                                                              owner, server-admin recovery, or pool-admin close
  inventory(db, token, pool, name, expected, config=..., target=None)

  Owner (target None): the scope is (pool, the token's member). submit needs an explicit role row of
  admin or member in an existing pool (a server admin's is_admin is not a role here) and terms for this
  deployment's exact `config.deployment` and `config.destination`. read/close/inventory need only a valid
  token when the scope is fenced: the member currently holds a submit role there, or has ever retained
  a name there (execution_quota used >= 1). So a former owner can still read and close the names they
  hold, and a scope that never held anything refuses.
  Recovery (target given): the token's member must be a server admin (members.is_admin), the pool must
  exist and the target scope must be fenced in the same way (a current submit role, or a retained name:
  so a deleted or removed target's retained names stay recoverable). It acts on the target's original
  key and counts against the target's quota. This is the default when a target is given
  (authority None or "server_admin").
  Pool-admin close (close only, authority="pool_admin", target required): the token's member must
  hold role `admin` in this existing pool, read and locked now (members.is_admin is not consulted: no
  fallback either way). The target scope must be fenced as above; the actor may be the target (audited
  as pool_admin, the authority chosen). It closes the target's original key, absent names included
  (a tombstone counting against the target's quota). read and inventory have no pool-admin authority:
  their explicit-target path stays server-admin only. An authority without a target, or one that is
  not one of these strings, is refused (InvalidRequest) before the database is touched.
  Every refusal of authority (Unauthenticated, NotPermitted) has one fixed message and rolls the whole
  transaction back: nothing is written, not even an audit row.

Locks and authority (one top-level transaction, timed by config.lock_timeout_ms)
  The authority rows are read and locked inside the ledger's own transaction, never from a snapshot
  taken before it: the actor's members row (by token hash), the target's members row, the pools row,
  the target's pool_members row and, for a pool-admin close, the actor's, both in one statement in
  member-id order (Postgres: `for share`; SQLite: `begin immediate` holds the database), then (in the
  recovery savepoint) the ledger's key, quota and artifact locks and the clock. The quota fence is a plain read:
  execution_quota.used never decreases. Revocation is a direct database change for now (clearing or
  changing members.token_hash, members.is_admin, deleting the member, deleting or changing its
  pool_members row, deleting the pool), each in its own transaction. Whichever takes the row first
  decides: a call that locked the authority first finishes with it and the revocation waits for its
  commit; a call that waits on an uncommitted revocation sees its committed result (Postgres re-reads
  the changed row, so a cleared token, a removed admin flag or a deleted role refuses). The server's
  own role change (PUT /v1/pools/{pool}/members/{member}) is one single-row update and serializes the
  same way. The sorted role-row statement orders this call only against transactions that lock those
  rows in member-id order too; a revocation that changes several authority rows in another order (or
  mixes members, pools and pool_members rows in a different order than above) can still deadlock with
  a call. The database detects it and rolls one side back; on this side that is an unexpected database
  error: everything rolls back and no aggregate is written. Lock waits over the timeout raise
  LockTimeout with everything rolled back; called inside another transaction, AmbientTransaction.

Audit (migration 5): bounded aggregates, not a history
  execution_transitions holds, per retained name, at most one `accepted` and one `closed` row with the
  actor kind (owner, recovery for a server admin, pool_admin, trusted_internal, or pre_audit for records
  from before migration 5) and the member id when known; recovery and pool_admin appear on `closed`
  only. The kind records the authority used at the time; validation never re-reads roles.
  execution_access holds counters of recovery calls that passed authorization: one row per (actor,
  pool, submitter, name_key, action, outcome), where name_key is the name when it is retained after
  the call and '' (one bucket) when it is not, action is read, close or inventory (server admin) or
  pool_admin_close (pool admin), and outcome ok, incomplete or refused (a defined ledger refusal:
  Conflict, QuotaExceeded, CorruptLedger, ...). Rows are therefore bounded by the sum, over every
  member that ever made an authorized call and each action key it used, of (scopes it could act on
  under that key's authority) x (retained names + 1) x 3; the action keys are a fixed set of four, and
  nothing an unauthorized caller sends allocates a row. No new table or column: pool-admin closures
  add only the new kind and action values, and every existing row is kept as it was.
  Each row keeps `count` and `saturated`: `count` goes up by one per call until it reaches
  MAX_COUNT = 2**53 - 1 (the call that brings it to MAX_COUNT is counted and leaves `saturated` 0);
  every later call leaves `count` at MAX_COUNT and sets `saturated` to 1, meaning "one or more calls
  after the cap were not counted". A saturated counter never fails a call or blocks a closure. Each
  row also keeps min/max_observed_at_us, the lowest and highest clock values observed; the clock is
  unmeasured and may move backwards, so they are not first/last event times.
  What is counted: every server-admin recovery or pool-admin close that passed authorization and committed, whether
  its outcome was ok, incomplete or a defined ledger refusal (refused). What leaves no aggregate:
  owner calls, authorization refusals (Unauthenticated, NotPermitted), lock timeouts, ambient
  transactions, and unexpected or database failures (including a failed commit). Rows are kept: there
  is no retention deletion, no rate limit and no per-event history in this slice.

Recovery transactions
  After the authority locks, the ledger work runs in a savepoint (DB.savepoint). Complete: the counter
  is written and the transaction commits, then the answer is built. Incomplete inventory, or a defined
  ledger refusal: the savepoint is rolled back (its provisional writes are gone), the counter is
  written and committed, then the incomplete answer is returned or the refusal raised. Authority
  refusals, lock timeouts and any other database failure (a corrupt counter row included) roll the
  whole transaction back. A commit that fails leaves neither the ledger change nor its counter. None of
  this promises that bookkeeping survives database I/O failures, or anything about physical teardown.

Dispatched names (migration 6; tickets are granted only by executions.dispatch, never here)
  close of a dispatched name, by any of the three authorities, records one `stop_requested` transition
  with that actor kind (counted `ok` for recovery and pool-admin calls) and returns the name still
  `dispatched` with closed_reason None: nothing here ever reports such a name closed or
  never_dispatched. inventory of it is incomplete (`dispatched_stop_unknown`; counted `incomplete`)
  and writes nothing. Views show stop_requested, its time and actor kind (only for dispatched names:
  every other view keeps its shape). A stop request is not a stop, a receipt or evidence of anything
  physical.

Migrating: migration 5 backfills one pre_audit transition for each accepted_at / closed_at already
recorded (no actor). Stop every process that writes the ledger with older code before migrating:
older code does not write transitions, and its records would then read as CorruptLedger. Running old
and new ledger writers together is not supported (nothing writes the ledger in production yet).
Pool-admin closures need no migration, but code from before them reads a `pool_admin` transition as
CorruptLedger: stop and upgrade every ledger reader and writer before the first pool-admin closure.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from pool import executions as ex
from pool.credentials import member_token_hash
from pool.db import DB
from pool.executions import (CLOCK, EVIDENCE, ID, MAX_INVENTORY_LOCK_TIMEOUT_MS, MAX_QUOTA, OPAQUE, Conflict, CorruptLedger,
                             DeadlineReached, Execution, InvalidRequest, Inventory, LedgerError, MissingArtifact, NameClosed,
                             QuotaExceeded, Scope, Terms, provider_time)

SUBMIT_ROLES = ("admin", "member")
ACTIONS = ("read", "close", "inventory", "pool_admin_close")  # pool_admin_close: close under pool-admin authority
AUTHORITIES = ("server_admin", "pool_admin")  # close's explicit-target authorities; read/inventory: server_admin only
OUTCOMES = ("ok", "incomplete", "refused")
ABSENT = ""  # the one name_key of every recovery call whose name is not retained afterwards
MAX_COUNT = 2 ** 53 - 1
MAX_OBSERVED_US = 2 ** 62  # a clock value the counters can hold (BIGINT); anything else refuses
REFUSALS = (Conflict, NameClosed, QuotaExceeded, MissingArtifact, DeadlineReached, CorruptLedger)  # defined ledger refusals


class AccessError(LedgerError):
    """An authority refusal. Fixed messages: they never say which check failed."""


class Unauthenticated(AccessError):
    def __init__(self):
        super().__init__("unknown or revoked member token")


class NotPermitted(AccessError):
    def __init__(self):
        super().__init__("not permitted")


@dataclass(frozen=True)
class LedgerView:
    """A retained name, as the access layer shows it: digests and state, never the spec or a credential."""

    pool: str
    submitter: str
    name: str
    request_digest: str
    spec_digest: str
    state: str
    origin: str
    accepted_at_us: int | None
    closed_at_us: int | None
    closed_reason: str | None
    new: bool
    evidence: str = EVIDENCE
    clock: str = CLOCK
    stop_requested: bool = False  # dispatched names only (as_dict shows these three only then)
    stop_requested_at_us: int | None = None
    stop_requested_by: str | None = None  # actor kind; a request, never evidence that anything stopped

    def as_dict(self) -> dict:
        return ex._bounded_dict(self)


class ClosedName(AccessError):
    """submit of a closed name: it never reopens. `view` is its retained state (no spec)."""

    def __init__(self, view: LedgerView):
        LedgerError.__init__(self, "this execution name is closed")
        self.view = view


@dataclass(frozen=True)
class LedgerConfig:
    """The operator's fixed settings for this deployment. Checked again wherever it is used, so an
    instance built around __post_init__ is refused like any other bad value."""

    deployment: str
    destination: str
    names_per_submitter: int  # each submitter's retained-name quota in a pool
    lock_timeout_ms: int = ex.DEFAULT_LOCK_TIMEOUT_MS

    def __post_init__(self):
        _check_config(self)


def _check_config(config) -> LedgerConfig:
    if not isinstance(config, LedgerConfig):
        raise InvalidRequest("config must be a LedgerConfig")
    if not (ex._is(OPAQUE, config.deployment) and ex._is(OPAQUE, config.destination)):
        raise InvalidRequest("config.deployment and config.destination must be opaque identities")
    if type(config.names_per_submitter) is not int or not 1 <= config.names_per_submitter <= MAX_QUOTA:
        raise InvalidRequest(f"config.names_per_submitter must be an integer from 1 to {MAX_QUOTA}")
    if type(config.lock_timeout_ms) is not int or not 1 <= config.lock_timeout_ms <= MAX_INVENTORY_LOCK_TIMEOUT_MS:
        raise InvalidRequest(f"config.lock_timeout_ms must be an integer from 1 to {MAX_INVENTORY_LOCK_TIMEOUT_MS}")
    return config


def _check_id(value, what: str) -> str:
    if not ex._is(ID, value):
        raise InvalidRequest(f"{what} must be an id")
    return value


def _view(record: Execution) -> LedgerView:
    return LedgerView(record.pool, record.submitter, record.name, record.request_digest, record.terms.spec_digest,
                      record.state, record.origin, record.accepted_at_us, record.closed_at_us, record.closed_reason,
                      record.new, stop_requested=record.stop_requested, stop_requested_at_us=record.stop_requested_at_us,
                      stop_requested_by=record.stop_requested_by)


# ---- authority, locked in the ledger's transaction ---------------------------------------------------


def _share(db: DB) -> str:
    return " for share" if db.dialect == "postgres" else ""  # SQLite: begin immediate holds the database


def _authenticate(db: DB, digest: str | None) -> dict:
    """The token's member row, locked. `digest` was computed before the transaction (pure)."""
    row = db.one("select id, is_admin from members where token_hash=?" + _share(db), digest) if digest else None
    if row is None or not ex._is(ID, row["id"]):
        raise Unauthenticated()
    return row


@dataclass(frozen=True)
class _Authority:
    pool_exists: bool
    submit_role: bool  # the target exists and holds an explicit admin/member row in the existing pool
    retained: bool  # the target has retained at least one name in the pool (execution_quota used >= 1)
    actor_role: str | None = None  # pool-admin calls only: the actor's own role in this pool, locked

    @property
    def fenced(self) -> bool:
        return self.submit_role or self.retained


def _authority(db: DB, scope: Scope, actor: str | None = None) -> _Authority:
    """Lock the target's members row, the pools row, then the pool_members rows of the target and (for a
    pool-admin call) the actor, in one statement in member-id order; then read the quota fence (plain
    read: `used` only grows). All after the actor's members row."""
    share = _share(db)
    member = db.one("select id from members where id=?" + share, scope.submitter)
    pool = db.one("select id from pools where id=?" + share, scope.pool)
    who = sorted({scope.submitter, actor} - {None})
    roles = {r["member"]: r["role"] for r in db.all(
        f"select member, role from pool_members where pool=? and member in ({', '.join('?' * len(who))}) order by member"
        + share, scope.pool, *who)}
    quota = db.one("select used from execution_quota where pool=? and submitter=?", scope.pool, scope.submitter)
    retained = quota is not None and type(quota["used"]) is int and quota["used"] >= 1
    role = roles.get(scope.submitter)
    return _Authority(pool is not None, bool(member and pool and role in SUBMIT_ROLES), retained,
                      roles.get(actor) if actor else None)


def _owner(db: DB, digest: str | None, pool: str) -> tuple[Scope, tuple[str, str], _Authority]:
    actor = _authenticate(db, digest)
    scope = Scope(pool, actor["id"])
    return scope, ("owner", actor["id"]), _authority(db, scope)


# ---- recovery counters ------------------------------------------------------------------------------


def _count(db: DB, admin: str, scope: Scope, name_key: str, action: str, outcome: str, clock: Callable[[DB], int]) -> None:
    """One more authorized recovery call in its bucket. Saturates at MAX_COUNT (sets `saturated`);
    refuses (CorruptLedger, rolling everything back) on a row that breaks these rules."""
    if action not in ACTIONS or outcome not in OUTCOMES or not (name_key == ABSENT or ex._is(ex.NAME, name_key)):
        raise ValueError("not an access counter key")
    at = ex._read_clock(db, clock)
    if not 0 <= at <= MAX_OBSERVED_US:
        raise CorruptLedger("the clock returned a value the access counters cannot hold")
    key = (admin, scope.pool, scope.submitter, name_key, action, outcome)
    where = "actor=? and pool=? and submitter=? and name_key=? and action=? and outcome=?"
    if db.run("insert into execution_access (actor, pool, submitter, name_key, action, outcome, min_observed_at_us, "
              "max_observed_at_us, count, saturated) values (?, ?, ?, ?, ?, ?, ?, ?, 1, 0) "
              "on conflict (actor, pool, submitter, name_key, action, outcome) do nothing", *key, at, at):
        return
    lock = " for update" if db.dialect == "postgres" else ""
    row = db.one("select min_observed_at_us as lo, max_observed_at_us as hi, count, saturated from execution_access "
                 f"where {where}" + lock, *key)
    if row is None or not _counter_ok(row):
        raise CorruptLedger("an access counter row is inconsistent")
    count, saturated = (row["count"], 1) if row["count"] == MAX_COUNT else (row["count"] + 1, row["saturated"])
    db.run(f"update execution_access set min_observed_at_us=?, max_observed_at_us=?, count=?, saturated=? where {where}",
           min(row["lo"], at), max(row["hi"], at), count, saturated, *key)


def _counter_ok(row: dict) -> bool:
    lo, hi, count, saturated = row["lo"], row["hi"], row["count"], row["saturated"]
    return (all(type(v) is int for v in (lo, hi, count, saturated)) and 0 <= lo <= hi <= MAX_OBSERVED_US
            and 1 <= count <= MAX_COUNT and saturated in (0, 1) and (saturated == 0 or count == MAX_COUNT))


def _recover(db: DB, digest: str | None, scope: Scope, name: str, action: str, config: LedgerConfig,
             clock: Callable[[DB], int], body: Callable[[tuple[str, str]], object], authority: str = "server_admin"):
    """Recovery on the target's original key: authority locks, then `body` (every ledger lock, the
    clock and every ledger write) in a savepoint, then the counter, then the commit. Returns ("ok",
    result) or ("incomplete", _Incomplete), after the commit; raises a defined ledger refusal after
    committing its counter. `authority`: server_admin (members.is_admin; actor kind recovery) or
    pool_admin (the actor's own role in this pool is admin; actor kind pool_admin, close only)."""
    refusal = None
    with ex._top_level(db, config.lock_timeout_ms):
        actor = _authenticate(db, digest)
        if authority == "server_admin":
            if actor["is_admin"] not in (1, True):
                raise NotPermitted()
            held = _authority(db, scope)
            kind = "recovery"
        else:  # pool_admin: no fallback to is_admin, and is_admin grants nothing here
            held = _authority(db, scope, actor["id"])
            if held.actor_role != "admin":
                raise NotPermitted()
            kind = "pool_admin"
        if not (held.pool_exists and held.fenced):
            raise NotPermitted()
        outcome, result = "ok", None
        try:
            with db.savepoint():
                result = body((kind, actor["id"]))
        except ex._Incomplete as incomplete:  # its provisional writes are rolled back with the savepoint
            outcome, result = "incomplete", incomplete
        except REFUSALS as exc:
            outcome, refusal = "refused", exc
        retained = db.one("select 1 as x from executions where pool=? and submitter=? and name=?",
                          scope.pool, scope.submitter, name)
        _count(db, actor["id"], scope, name if retained else ABSENT, action, outcome, clock)
    if refusal is not None:  # committed with its counter
        raise refusal
    return outcome, result


# ---- the operations -------------------------------------------------------------------------------------


def _prepare(config, pool, name, target) -> tuple[LedgerConfig, Scope | None]:
    config = _check_config(config)
    _check_id(pool, "pool")
    ex._check_name(name)
    return config, (None if target is None else Scope(pool, _check_id(target, "target")))


def submit(db: DB, token: str, pool: str, name: str, request, *, config: LedgerConfig,
           clock: Callable[[DB], int] = provider_time) -> LedgerView:
    """Create a named execution in the token member's own scope, or read back the same terms.
    The terms must be for this deployment (config.deployment and config.destination, exactly)."""
    config, _ = _prepare(config, pool, name, None)
    terms = Terms.parse(request)
    if terms.deployment != config.deployment or terms.destination != config.destination:
        raise InvalidRequest("the request is not for this deployment and destination")
    digest = member_token_hash(token)
    try:
        with ex._top_level(db, config.lock_timeout_ms):
            scope, actor, authority = _owner(db, digest, pool)
            if not authority.submit_role:
                raise NotPermitted()
            record = ex._create_in(db, scope, name, terms, config.names_per_submitter, clock, actor)
    except NameClosed as closed:
        raise ClosedName(_view(closed.record)) from None
    return _view(record)  # after the commit


def read(db: DB, token: str, pool: str, name: str, *, config: LedgerConfig, target: str | None = None,
         clock: Callable[[DB], int] = provider_time) -> LedgerView | None:
    """The retained name, or None. Owner, or (target) server-admin recovery, which is counted."""
    config, scope = _prepare(config, pool, name, target)
    digest = member_token_hash(token)

    def body(scope: Scope) -> Execution | None:
        return ex._fetch(db, scope, name)  # one snapshot of the row and its transitions, no key lock

    if scope is None:
        with ex._top_level(db, config.lock_timeout_ms):
            own, _, authority = _owner(db, digest, pool)
            if not authority.fenced:
                raise NotPermitted()
            record = body(own)
    else:
        _, record = _recover(db, digest, scope, name, "read", config, clock, lambda actor: body(scope))
    return None if record is None else _view(record)


def close(db: DB, token: str, pool: str, name: str, request, *, config: LedgerConfig, target: str | None = None,
          authority: str | None = None, clock: Callable[[DB], int] = provider_time) -> LedgerView:
    """Close a name that was never dispatched (an absent name gets a tombstone that counts against the
    scope's quota). Owner (no target, no authority), or recovery of the target's original key under the
    explicitly chosen `authority`: server_admin (the default when a target is given) or pool_admin.
    A dispatched name is never closed: the call records one stop request and the view stays
    `dispatched` (closed_reason None, stop_requested set). Read `state`; a return is not a closure."""
    if authority is not None and (type(authority) is not str or authority not in AUTHORITIES):
        raise InvalidRequest(f"authority must be one of {', '.join(AUTHORITIES)}")
    if authority is not None and target is None:
        raise InvalidRequest("an authority needs an explicit target")
    config, scope = _prepare(config, pool, name, target)
    terms = Terms.parse(request)
    digest = member_token_hash(token)
    quota = config.names_per_submitter
    if scope is None:
        with ex._top_level(db, config.lock_timeout_ms):
            own, actor, authority = _owner(db, digest, pool)
            if not authority.fenced:
                raise NotPermitted()
            record = ex._close_in(db, own, name, terms, quota, clock, actor)
    else:
        chosen = authority or "server_admin"
        _, record = _recover(db, digest, scope, name, "close" if chosen == "server_admin" else "pool_admin_close", config,
                             clock, lambda actor: ex._close_in(db, scope, name, terms, quota, clock, actor), chosen)
    return _view(record)


def inventory(db: DB, token: str, pool: str, name: str, expected, *, config: LedgerConfig, target: str | None = None,
              clock: Callable[[DB], int] = provider_time) -> Inventory:
    """One name's ledger inventory (executions.inventory's rules), owner or server-admin recovery.
    Complete answers are built only after the commit. Incomplete: the owner's call rolls back entirely;
    a recovery call rolls back its ledger work and commits its counter."""
    config, scope = _prepare(config, pool, name, target)
    terms = Terms.parse(expected)
    digest = member_token_hash(token)
    quota = config.names_per_submitter
    if scope is None:
        own = None
        try:
            with ex._top_level(db, config.lock_timeout_ms):
                own, actor, authority = _owner(db, digest, pool)
                if not authority.fenced:
                    raise NotPermitted()
                draft = ex._inventory_in(db, own, name, terms, quota, clock, actor)
        except ex._Incomplete as incomplete:  # rolled back entirely
            return ex._view(own, name, incomplete.before, False, incomplete.reason, None)
        return ex._view(own, name, draft.record, True, None, draft.as_of)  # after the commit
    outcome, result = _recover(db, digest, scope, name, "inventory", config, clock,
                               lambda actor: ex._inventory_in(db, scope, name, terms, quota, clock, actor))
    if outcome == "incomplete":
        return ex._view(scope, name, result.before, False, result.reason, None)
    return ex._view(scope, name, result.record, True, None, result.as_of)
