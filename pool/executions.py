"""The execution ledger: named, idempotent execution records and their single-dispatch tickets (#131).

docs/design/arena/pool-execution-contract.md, steps 1 and 3 of its implementation sequence (database
part only), plus the internal single-name ledger inventory of step 2. This module is an internal
database foundation only. It has no HTTP route, no executor, no receipt and no consumer: nothing here
can start, stop or bill anything, and a ticket is bookkeeping, never authority to run.

What it does
  create(db, scope, name, request, quota=...)   accept a new named execution, or read back the same one
  close(db, scope, name, request, quota=...)    close a name that was never dispatched; an absent name
                                                gets a closed tombstone under the same key; a dispatched
                                                name only gets a stop request recorded (see Tickets)
  get(db, scope, name)                          read a record back (not an as-of inventory assertion)
  inventory(db, scope, name, expected, quota=...)
                                                one name's ledger state, complete only at or after
                                                create_by and never for a dispatched name; marked
                                                ledger_only_unqualified and clock unmeasured (it
                                                describes this database, never provider resources,
                                                physical termination or billing)
  register_executor(db, pool=, machine=, deployment=, destination=)
                                                an internal, unqualified executor registration
  dispatch(db, scope, name, expected, machine=) the single ticket of a pending name, or read it back
  ticket(db, scope, name)                       a name's ticket, or None (a plain checked read)
  refuse_ticketed_machine(db, machine)          machine removal's guard (pool.server)
  unless_pinned(db, artifact, action)           garbage collection's guarded deletion (pool.server)

Every name is unique per (pool, submitter, name) and retained indefinitely: no deletion, no reuse.
A created name holds one job in the `jobs` table with status HELD, which no ordinary scheduler path
reads (claim and fair_order take 'queued'; lease expiry, preemption, gang and actor paths take
'queued'/'running'). A ticket lives in its own table: dispatch never changes the HELD job (its machine
stays null), so a dispatched name stays invisible to every ordinary scheduler path too.

Tickets (migration 6; trusted internal callers only, no route, no flag, no consumer)
  States: pending (accepted, no ticket) -> closed (never_dispatched), or pending -> dispatched (exactly
  one ticket). There is no way out of `dispatched` in this slice: no time, timeout, expiry, lease,
  job status or closure ever makes it stopped. A close of a dispatched name records one
  `stop_requested` transition (its time and actor kind are shown on the record) and leaves the state
  `dispatched` with closed_reason null; it never writes `closed` or never_dispatched. inventory of a
  dispatched name is incomplete (`dispatched_stop_unknown`) and writes nothing.
  register_executor records that the operator's trusted code chose `machine` to hold tickets for one
  (pool, deployment, destination). It binds the machine's current identity: a digest over its id,
  pool, owner, token hash and created_at (the token hash itself is never stored or returned), so a
  later machine reusing the id, or a credential change, voids it for new grants. It is unqualified
  bookkeeping: nothing measures, attests or authenticates the executor, and no agent can register
  itself (there is no route). Machine removal (pool.server) deletes a ticketless machine's registration.
  dispatch grants at most one ticket per name, ever: one timed top-level transaction locks the key,
  answers a replay (the existing ticket, for the same machine only: another machine is a Conflict,
  never a reassignment) before looking at any machine, registration or clock, and otherwise locks the
  machine row (for share; it must be in the pool, not drained, with the registered identity), then
  the registration (for share; same pool, deployment and destination as the terms), then reads the
  provider clock. Before max(accepted_at, registered_at): ClockRegressed, nothing written. At or after
  create_by: the name is closed never_dispatched, that commits, then DeadlineReached. Otherwise the
  ticket (a random 128-bit id, every binding field, an immutable snapshot of the registration and a
  digest) is inserted with the state change and one `dispatched` transition (trusted_internal).
  `Dispatched.new` True means only that this call made the single database decision; a replay
  (`new` False) never grants anything and carries the record's current stop request. Neither is
  runtime authority: the executor, its acceptance, receipts and stop evidence do not exist yet.
  Readers check a ticket only against its record and its own snapshot, never against the live
  machine or registration rows (which may change or go), and refuse (CorruptLedger) any mismatch: a
  ticket on a pending or closed record, a dispatched record without one, a field, snapshot or digest
  that disagrees, or transitions that do not match. Code from before migration 6 reads `dispatched`
  as an unknown state (CorruptLedger) and cannot close it as never_dispatched; older servers refuse
  the migrated database. Stop every ledger reader and writer before migrating.

Trusted caller preconditions (not checked here, and no argument here authenticates anyone)
  - `scope.submitter` comes from a verified credential, never from a request body, and that
    identity is a member of `scope.pool` allowed to submit (for create).
  - The caller has authorized the submitter to read every artifact in the spec (the server's
    `member_reads`). At acceptance the ledger additionally requires, under lock, that each artifact
    still exists and has an ownership row for the submitter (shared model/ref artifacts owned only by
    someone else are refused in this slice). The check is scoped to the submitter, so a refusal
    reveals nothing about what other members stored.
  - `quota` is the operator's configured retained-name capacity for this submitter. There is no
    default: an unbounded ledger is not possible.
  - Nothing else writes the ledger tables or the HELD jobs. Reads verify the stored invariants and
    refuse (CorruptLedger) on any inconsistency, but a writer with direct database access could still
    forge a fully consistent record: the database is trusted.

Transitions: every acceptance and every closure writes one execution_transitions row (at most one
`accepted` and one `closed` per name) with its actor: these helpers write `trusted_internal` with no
member id; pool/execution_access.py writes `owner`, `recovery` (server admin) or `pool_admin` with the
member; migration 5 backfilled `pre_audit` rows for records that existed before. Reads require them to
match the record exactly. Code older than `pool_admin` reads such a closure as CorruptLedger: upgrade
every ledger reader and writer before the first pool-admin closure.

Not implemented (gates that stay closed)
  - Authentication here. pool/execution_access.py is the authenticated internal layer (member tokens,
    pool roles, server-admin recovery, pool-admin close), with no route or consumer yet; these helpers
    trust their caller.
  - Clock health. `provider_time` reads Postgres `clock_timestamp()` after the key, quota and artifact
    locks, or the single SQLite host's clock. Nothing measures skew, so `production_gate()` always
    refuses: no endpoint may admit contract executions until an authenticated clock-health policy exists.
  - Executors, executor qualification, expiry enforcement, stop receipts, billing and any provider
    inventory. A closure here records `never_dispatched` bookkeeping; it is not a certified receipt.
    A ticket is not a receipt, not evidence of anything physical and not permission to start.
    `inventory` is complete only about the one named ledger record, on an unmeasured clock: it is
    not the provider contract's inventory_by_name, and nothing may treat it as qualified evidence.
  - Requests are checked against today's rules (pool.spec.normalize); retained records are read with
    a stable structural check of contract version 1 instead. If the request rules change, a retained
    name can still be read, but create/close of it need a request that is valid under the new rules.

Retention: names, terms and closures are kept forever (bounded only by each submitter's quota), and
the artifacts of an accepted execution (`execution_pins`, derived from its terms) stay pinned against
garbage collection while its record exists, closed or not, until a reviewed retention/release
protocol exists. Terms hold digests and the full spec: treat them as private.

Concurrency: every write is one transaction (`DB.transaction()`: SQLite `begin immediate`, Postgres
READ COMMITTED). A ledger write takes its locks in one order: the name's key (insert ... on conflict
do nothing, then select ... for update), then the submitter's quota row (a conditional update), then
its artifacts' rows in sorted order (select ... for share), then reads the provider clock. Garbage
collection takes one artifact row (select ... for update) per transaction and then, in a new
statement, reads the pins; it never waits on a key or quota row. Neither side can wait in a cycle,
and whichever takes an artifact's row first decides: a pin committed first keeps the artifact; a
deletion committed first makes the create refuse. Chunk files are deleted outside these
transactions, as before, only once no artifact row uses them. `inventory` takes the same key, then
(for a new tombstone) the quota row, then reads the clock; it locks no artifact rows. Its
`lock_timeout_ms` bounds each database lock wait (DB.transaction); a wait that runs out rolls the
transaction back and raises LockTimeout. Inventory's transaction is top-level only: inside another
transaction on the same connection it raises AmbientTransaction, never answering on a savepoint.
Tickets add, each in its own timed top-level transaction (LockTimeout, AmbientTransaction):
  dispatch            key -> machines row (for share) -> execution_executors row (for share) -> clock
  register_executor   machines row (for update) -> execution_executors row (read / insert) -> clock
  machine removal     machines row (for update) -> tickets (new statement) -> delete registration,
                      machine, chunk locations (pool.server; refuse_ticketed_machine takes the lock)
A removal holds the machine row and waits on nothing a dispatch holds before it, so they serialize on
that row: removal first, the dispatch finds no machine (NotDispatchable); dispatch first, the
removal's later statement sees the ticket (MachineHasTicket). No ledger path locks a machine or
registration before a key, and dispatch locks no quota or artifact row (the pins were taken at create).
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import secrets
import time
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from typing import Callable

from pool import spec as specs
from pool.db import DB, NoTransaction, TransactionActive, new_id

CONTRACT_VERSION = "pool-execution/1"
RETENTION = ("indefinite",)  # the only retention the first slice supports
HELD = "ledger_held"  # the job status of a ledger execution: never queued, never claimed
STATES = ("pending", "closed", "dispatched")  # dispatched: one ticket, stop unknown, permanent in this slice
ORIGINS = ("create", "absent")  # an accepted create, or a tombstone closing an absent name
CLOSED_REASON = "never_dispatched"

# Every identifier is checked with fullmatch: `$` alone would accept a final newline.
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}")  # opaque execution names, used exactly as given
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")  # pool and member ids
OPAQUE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/@-]{0,127}")  # deployment and destination identities
PINNED_IMAGE = re.compile(r"[a-z0-9][a-z0-9._/:-]{0,180}@sha256:[0-9a-f]{64}")
DIGEST = re.compile(r"sha256:[0-9a-f]{64}")
TICKET = re.compile(r"t[0-9a-f]{32}")  # "t" + 128 random bits
SPEC_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
INPUT_PATH = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
ENV_KEY = re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,63}")

FIELDS = ("contract_version", "deployment", "destination", "create_by_us", "expires_at_us", "retention", "spec",
          "spec_digest")
MIN_US = 1_577_836_800_000_000  # 2020-01-01T00:00:00Z
MAX_US = 4_102_444_800_000_000  # 2100-01-01T00:00:00Z
MAX_WINDOW_US = 7 * 24 * 3600 * 1_000_000  # expires_at - create_by
MAX_QUOTA = 1_000_000
MAX_SPEC_BYTES = 64 * 1024
MAX_DEPTH = 8
MAX_NODES = 4096
MAX_STRING = 4096
MAX_INT = 2 ** 53
SPEC_KEYS = {"name", "image", "command", "resources", "code", "inputs", "env", "timeout_minutes", "retries", "network",
             "priority", "cost"}
RESOURCE_KEYS = {"gpus", "gpu_memory_gb", "cpus", "memory_gb", "labels", "shm_gb", "tmp_gb", "pids"}


class LedgerError(Exception):
    """Base class. Messages are safe to log: they never hold a spec, a digest or a credential."""


class InvalidRequest(LedgerError, ValueError):
    """Refused before touching the database."""


class Conflict(LedgerError):
    """The name is already bound to different terms."""


class NameClosed(LedgerError):
    """The name is closed; it never reopens. `record` is its durable state."""

    def __init__(self, record: "Execution"):
        super().__init__("this execution name is closed")
        self.record = record


class QuotaExceeded(LedgerError):
    """The submitter's retained names are at the configured quota; nothing was written."""


class MissingArtifact(LedgerError):
    """An artifact of the spec is gone or not owned by the submitter at acceptance; nothing was written."""


class DeadlineReached(LedgerError):
    """Provider time was at or after create_by when a create or a first dispatch was decided. A create
    wrote nothing. A dispatch committed the name's never_dispatched closure first: `record` is it."""

    def __init__(self, message: str = "create_by has passed", record: "Execution | None" = None):
        super().__init__(message)
        self.record = record


class NotDispatchable(LedgerError):
    """No ticket can be granted: no accepted name, or the machine or its registration is missing, in
    another pool, drained, bound to other terms, or no longer the registered identity. Nothing was
    written. Also refuses a registration of a machine that is missing, in another pool or unusable."""


class ClockRegressed(LedgerError):
    """The provider clock read before the name's acceptance or the executor's registration: nothing
    was written."""


class MachineHasTicket(LedgerError):
    """A machine named by an execution ticket cannot be removed: its stop is unconfirmed."""


class GateUnavailable(LedgerError):
    """Contract admission is not available in this deployment."""


class CorruptLedger(LedgerError):
    """A stored record or its job/pins break the ledger's invariants: refuse rather than guess."""


# ---- terms ----------------------------------------------------------------------------------------


def canonical(value) -> str:
    """The canonical JSON of bounded canonical data (see _check_data)."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False)


def sha256(text: str) -> str:
    return "sha256:" + hashlib.sha256(text.encode("ascii")).hexdigest()


def _is(pattern: re.Pattern, value) -> bool:
    return type(value) is str and pattern.fullmatch(value) is not None


def _check_data(value, where: str) -> None:
    """Only dicts with string keys, lists, strings, integers, booleans and null; bounded in depth,
    size and count. No floats: their encodings are not settled as identities."""
    nodes = 0
    stack = [(value, 0)]
    while stack:
        item, depth = stack.pop()
        nodes += 1
        if nodes > MAX_NODES or depth > MAX_DEPTH:
            raise InvalidRequest(f"{where} is too large or too deeply nested")
        if item is None or isinstance(item, bool):
            continue
        if type(item) is int:
            if not -MAX_INT <= item <= MAX_INT:
                raise InvalidRequest(f"{where} holds an integer out of range")
        elif type(item) is str:
            if len(item) > MAX_STRING:
                raise InvalidRequest(f"{where} holds a string longer than {MAX_STRING}")
        elif type(item) is list:
            stack.extend((child, depth + 1) for child in item)
        elif type(item) is dict:
            for key, child in item.items():
                if type(key) is not str or len(key) > 128:
                    raise InvalidRequest(f"{where} has a key that is not a short string")
                stack.append((child, depth + 1))
        else:  # floats, tuples, bytes, sets, subclasses, custom objects
            raise InvalidRequest(f"{where} holds a {type(item).__name__}; only objects, lists, strings, "
                                 "integers, booleans and null are allowed")


def pins_of(spec: dict) -> tuple[str, ...]:
    """The artifacts a spec uses, derived structurally (code and inputs[].artifact), sorted and unique.
    Raises ValueError unless every reference is a sha256: id. Stable: it never consults normalize."""
    found = []
    if spec.get("code") is not None:
        found.append(spec["code"])
    inputs = spec.get("inputs")
    if type(inputs) is not list:
        raise ValueError("inputs")
    for item in inputs:
        if type(item) is not dict or set(item) != {"path", "artifact"} or not _is(INPUT_PATH, item["path"]):
            raise ValueError("inputs")
        found.append(item["artifact"])
    if not all(_is(DIGEST, a) for a in found):
        raise ValueError("artifacts")
    return tuple(sorted(set(found)))


def _check_spec(spec) -> str:
    """The spec's canonical JSON. The spec must already be exactly what pool.spec.normalize returns
    (every default explicit): nothing is filled in or rewritten here."""
    if type(spec) is not dict:
        raise InvalidRequest("spec must be an object")
    _check_data(spec, "spec")
    text = canonical(spec)
    if len(text) > MAX_SPEC_BYTES:
        raise InvalidRequest(f"spec is larger than {MAX_SPEC_BYTES} bytes")
    unsupported = set(spec) - SPEC_KEYS
    if unsupported:
        raise InvalidRequest(f"spec fields not supported for contract executions: {', '.join(sorted(unsupported))}")
    try:
        resolved = specs.normalize(spec)
    except specs.SpecError as exc:
        raise InvalidRequest(f"spec: {exc}") from None
    if canonical(resolved) != text:
        raise InvalidRequest("spec must be fully resolved: exactly as pool.spec.normalize returns it, every default explicit")
    if not _is(PINNED_IMAGE, spec["image"]):
        raise InvalidRequest("spec.image must be pinned by digest (name@sha256:...)")
    if not _is(SPEC_NAME, spec["name"]) or not all(_is(ENV_KEY, key) for key in spec["env"]):
        raise InvalidRequest("spec.name and spec.env keys must be plain identifiers")
    if set(spec["resources"]) - RESOURCE_KEYS:
        raise InvalidRequest(f"spec.resources may hold only {', '.join(sorted(RESOURCE_KEYS))} for contract executions")
    if spec["network"] != "none":
        raise InvalidRequest("spec.network must be none")
    if spec["retries"] != 0:
        raise InvalidRequest("spec.retries must be 0: a failure consumes the execution")
    try:
        pins_of(spec)
    except ValueError:
        raise InvalidRequest("spec.code and spec.inputs must be fully resolved artifacts (sha256: ids, {path, artifact})") from None
    return text


@dataclass(frozen=True)
class Terms:
    """A request's immutable terms. Build with Terms.parse (requests) or from a stored record;
    an instance built any other way is re-validated wherever it is accepted."""

    contract_version: str
    deployment: str
    destination: str
    create_by_us: int
    expires_at_us: int
    retention: str
    spec_json: str  # canonical JSON
    spec_digest: str

    @property
    def spec(self) -> dict:
        return json.loads(self.spec_json)

    @property
    def artifacts(self) -> tuple[str, ...]:
        return pins_of(self.spec)

    def as_request(self) -> dict:
        return {"contract_version": self.contract_version, "deployment": self.deployment,
                "destination": self.destination, "create_by_us": self.create_by_us,
                "expires_at_us": self.expires_at_us, "retention": self.retention, "spec": self.spec,
                "spec_digest": self.spec_digest}

    def canonical(self) -> str:
        return canonical(self.as_request())

    @property
    def digest(self) -> str:
        return sha256(self.canonical())

    @classmethod
    def parse(cls, request) -> "Terms":
        if isinstance(request, Terms):  # never trusted as built: check it like any request
            try:
                request = request.as_request()
            except (TypeError, ValueError):
                raise InvalidRequest("the terms do not parse") from None
        if type(request) is not dict:
            raise InvalidRequest("the request must be an object")
        if set(request) != set(FIELDS):
            missing, unknown = set(FIELDS) - set(request), set(request) - set(FIELDS)
            raise InvalidRequest("request fields: " + "; ".join(
                part for part in (f"missing {', '.join(sorted(missing))}" if missing else "",
                                  f"unknown {', '.join(sorted(map(str, unknown)))}" if unknown else "") if part))
        if type(request["contract_version"]) is not str or request["contract_version"] != CONTRACT_VERSION:
            raise InvalidRequest(f"contract_version must be {CONTRACT_VERSION}")
        for key in ("deployment", "destination"):
            if not _is(OPAQUE, request[key]):
                raise InvalidRequest(f"{key} must be an opaque identity: letters, digits and ._:/@-, at most 128")
        for key in ("create_by_us", "expires_at_us"):
            if type(request[key]) is not int or not MIN_US <= request[key] <= MAX_US:
                raise InvalidRequest(f"{key} must be integer microseconds since the Unix epoch (UTC), 2020 to 2100")
        if not 0 < request["expires_at_us"] - request["create_by_us"] <= MAX_WINDOW_US:
            raise InvalidRequest("expires_at_us must be after create_by_us, by at most 7 days")
        if type(request["retention"]) is not str or request["retention"] not in RETENTION:
            raise InvalidRequest(f"retention must be one of {', '.join(RETENTION)}")
        text = _check_spec(request["spec"])
        if type(request["spec_digest"]) is not str or request["spec_digest"] != sha256(text):
            raise InvalidRequest("spec_digest is not the sha256 of the spec's canonical JSON")
        return cls(request["contract_version"], request["deployment"], request["destination"], request["create_by_us"],
                   request["expires_at_us"], request["retention"], text, request["spec_digest"])


def _stored_terms(text) -> Terms:
    """Retained terms, checked structurally against contract version 1: stable, independent of
    today's request rules (normalize may change; retained names must stay readable)."""
    try:
        stored = json.loads(text)
        ok = (type(stored) is dict and set(stored) == set(FIELDS) and stored["contract_version"] == CONTRACT_VERSION
              and _is(OPAQUE, stored["deployment"]) and _is(OPAQUE, stored["destination"])
              and all(type(stored[k]) is int and MIN_US <= stored[k] <= MAX_US for k in ("create_by_us", "expires_at_us"))
              and 0 < stored["expires_at_us"] - stored["create_by_us"] <= MAX_WINDOW_US
              and stored["retention"] in RETENTION and type(stored["spec"]) is dict
              and _is(PINNED_IMAGE, stored["spec"].get("image")) and _is(DIGEST, stored["spec_digest"]))
        if not ok:
            raise ValueError("terms")
        _check_data(stored["spec"], "stored spec")
        pins_of(stored["spec"])
        terms = Terms(stored["contract_version"], stored["deployment"], stored["destination"], stored["create_by_us"],
                      stored["expires_at_us"], stored["retention"], canonical(stored["spec"]), stored["spec_digest"])
    except (TypeError, ValueError, KeyError, AttributeError, InvalidRequest):
        raise CorruptLedger("an execution record's terms do not parse") from None
    if terms.canonical() != text or sha256(terms.spec_json) != terms.spec_digest:
        raise CorruptLedger("an execution record's terms are not canonical or do not match their spec digest")
    return terms


@dataclass(frozen=True)
class Scope:
    """Whose names: a pool and the submitter. Trusted input: the caller authenticated the submitter."""

    pool: str
    submitter: str

    def __post_init__(self):
        for key in ("pool", "submitter"):
            if not _is(ID, getattr(self, key)):
                raise InvalidRequest(f"scope.{key} must be an id")


@dataclass(frozen=True)
class Execution:
    pool: str
    submitter: str
    name: str
    terms: Terms
    request_digest: str
    state: str  # pending | closed | dispatched
    origin: str  # create | absent
    job: str | None
    accepted_at_us: int | None
    closed_at_us: int | None
    closed_reason: str | None  # never_dispatched (bookkeeping, not a certified receipt); never set once dispatched
    ticket: "Ticket | None" = None  # exactly when dispatched
    stop_requested_at_us: int | None = None  # dispatched only: when a close asked for a stop (unmeasured clock)
    stop_requested_by: str | None = None  # its actor kind; a request, never evidence that anything stopped
    new: bool = field(default=False, compare=False)  # this call wrote the record (or its stop request)

    @property
    def stop_requested(self) -> bool:
        return self.stop_requested_at_us is not None


@dataclass(frozen=True)
class Ticket:
    """The one dispatch ticket of a name, as stored: immutable once granted. `executor_*` is a snapshot of
    the registration it was granted under (identity digest, registration time, binding digest), so it can
    be checked without the live machine or registration rows. Bookkeeping only: not a receipt, not
    authority to start, and nothing physical."""

    ticket: str
    pool: str
    submitter: str
    name: str
    request_digest: str
    job: str
    machine: str
    deployment: str
    destination: str
    executor_identity: str
    executor_registered_at_us: int
    executor_digest: str
    create_by_us: int
    expires_at_us: int
    granted_at_us: int
    digest: str

    def body(self) -> dict:
        return {key: getattr(self, key) for key in self.__dataclass_fields__ if key != "digest"}


@dataclass(frozen=True)
class Executor:
    """An internal, unqualified executor registration. `identity` is a digest of the machine row it was
    made for (id, pool, owner, token hash, created_at); no credential material is kept."""

    machine: str
    pool: str
    deployment: str
    destination: str
    identity: str
    registered_at_us: int
    digest: str
    new: bool = field(default=False, compare=False)  # this call wrote it


@dataclass(frozen=True)
class Dispatched:
    """dispatch's answer. `new` True: this call made the single database grant decision. False: a replay,
    which grants nothing. Either way not runtime authority; a set stop request means: do not start."""

    ticket: Ticket
    record: Execution
    new: bool
    stop_requested: bool
    stop_requested_at_us: int | None
    stop_requested_by: str | None


def _check_name(name) -> str:
    if not _is(NAME, name):
        raise InvalidRequest("name must be an opaque name: letters, digits and ._:-, at most 128")
    return name


def _check_quota(quota) -> int:
    if type(quota) is not int or not 1 <= quota <= MAX_QUOTA:
        raise InvalidRequest(f"quota must be the operator's configured retained-name capacity, 1 to {MAX_QUOTA}")
    return quota


def _check_call(scope, name, request, quota) -> Terms:
    if not isinstance(scope, Scope):
        raise InvalidRequest("scope must be a Scope")
    Scope(scope.pool, scope.submitter)  # a Scope built around __post_init__ is checked again
    _check_name(name)
    terms = Terms.parse(request)
    _check_quota(quota)
    return terms


# ---- the clock --------------------------------------------------------------------------------------


def provider_time(db: DB) -> int:
    """Microseconds since the epoch on the provider clock, read now (call it after taking locks).
    Postgres: clock_timestamp(), not the transaction's now(). SQLite: this host's clock. Its health is
    not measured: see production_gate."""
    if db.dialect == "postgres":
        return int(db.one("select (extract(epoch from clock_timestamp()) * 1000000)::bigint as us")["us"])
    return time.time_ns() // 1000


def production_gate() -> None:
    """Refuses always: contract admission needs an authenticated clock-health policy, executor
    qualification and receipts, none of which exist yet. Any future endpoint must call this first."""
    raise GateUnavailable("contract executions are not available: no authenticated clock-health policy, "
                          "qualified executor or stop receipts exist")


def _read_clock(db: DB, clock: Callable[[DB], int]) -> int:
    value = clock(db)
    if type(value) is not int:
        raise CorruptLedger("the clock did not return integer microseconds")
    return value


# ---- the ledger ---------------------------------------------------------------------------------------


_TICKET_COLUMNS = ("ticket", "request_digest", "job", "machine", "deployment", "destination", "executor_identity",
                   "executor_registered_at_us", "executor_digest", "create_by_us", "expires_at_us", "granted_at_us", "digest")
_RECORD = ("select e.*, t.transition as t_transition, t.actor_kind as t_actor_kind, t.actor as t_actor, t.at_us as t_at_us, "
           + ", ".join(f"k.{c} as k_{c}" for c in _TICKET_COLUMNS) + " "
           "from executions e left join execution_transitions t "
           "on t.pool=e.pool and t.submitter=e.submitter and t.name=e.name "
           "left join execution_tickets k on k.pool=e.pool and k.submitter=e.submitter and k.name=e.name "
           "where e.pool=? and e.submitter=? and e.name=?")


def _fetch(db: DB, scope: Scope, name: str) -> Execution | None:
    """The record under a key, or None, checked. Its row, its transitions and its ticket come from ONE
    statement, so they are one snapshot (Postgres READ COMMITTED takes a snapshot per statement; SQLite
    outside a transaction reads each statement on its own snapshot). A closure, a grant and a stop
    request are the only changes a committed record can see (each with its rows, all in this statement);
    its pins and held job, read in later statements, never change after the commit that created them.
    No lock is taken and nothing is retried: a caller that needs the key held uses _locked."""
    rows = db.all(_RECORD, scope.pool, scope.submitter, name)
    if not rows:
        return None
    row = {key: value for key, value in rows[0].items() if not key.startswith(("t_", "k_"))}
    transitions = [{"transition": r["t_transition"], "actor_kind": r["t_actor_kind"], "actor": r["t_actor"],
                    "at_us": r["t_at_us"]} for r in rows if r["t_transition"] is not None]
    ticket = None if rows[0]["k_ticket"] is None else {c: rows[0]["k_" + c] for c in _TICKET_COLUMNS}
    return _load(db, row, transitions, ticket)


def _load(db: DB, row: dict, transitions: list[dict], ticket_row: dict | None = None) -> Execution:
    """A stored record, after checking it against everything the ledger promises about it: its own
    fields, its retained terms, its transitions and ticket (read with the row: see _fetch), its pins and
    (for an accepted create) its HELD job."""
    terms = _stored_terms(row["terms"])
    if row["request_digest"] != terms.digest:
        raise CorruptLedger("an execution record's digest does not match its terms")
    state, origin, job = row["state"], row["origin"], row["job"]
    accepted, closed, reason = row["accepted_at"], row["closed_at"], row["closed_reason"]
    times_ok = all(t is None or type(t) is int for t in (accepted, closed))
    if origin == "create":
        shape = (type(job) is str and type(accepted) is int and accepted < terms.create_by_us
                 and ((state in ("pending", "dispatched") and closed is None and reason is None)
                      or (state == "closed" and type(closed) is int and reason == CLOSED_REASON)))
    elif origin == "absent":
        shape = (state == "closed" and job is None and accepted is None and type(closed) is int and reason == CLOSED_REASON)
    else:
        shape = False
    if not (times_ok and shape):
        raise CorruptLedger("an execution record is in an inconsistent or unknown state")
    if (state == "dispatched") != (ticket_row is not None):
        raise CorruptLedger("an execution record's ticket does not match its state")
    ticket = None if ticket_row is None else _load_ticket(row, terms, ticket_row)
    stop = _check_transitions(row, transitions, ticket)
    pins = tuple(r["artifact"] for r in db.all("select artifact from execution_pins where pool=? and submitter=? and name=? "
                                               "order by artifact", row["pool"], row["submitter"], row["name"]))
    if pins != (terms.artifacts if origin == "create" else ()):
        raise CorruptLedger("an execution record's artifact pins do not match its terms")
    if origin == "create":
        held = db.one("select * from jobs where id=?", job)
        if (held is None or held["status"] != HELD or held["pool"] != row["pool"] or held["owner"] != row["submitter"]
                or held["spec"] != terms.spec_json or held["name"] is not None or held["machine"] is not None
                or held["gpus"] is not None or held["lease_expires"] is not None or held["started_at"] is not None
                or held["finished_at"] is not None or held["tries"] != 0 or held["preemptions"] != 0):
            raise CorruptLedger("an execution record's job is missing or no longer the held job it created")
    return Execution(row["pool"], row["submitter"], row["name"], terms, row["request_digest"], state, origin, job,
                     accepted, closed, reason, ticket=ticket,
                     stop_requested_at_us=None if stop is None else stop["at_us"],
                     stop_requested_by=None if stop is None else stop["actor_kind"])


def _executor_digest(machine: str, pool: str, deployment: str, destination: str, identity: str,
                     registered_at_us: int) -> str:
    return sha256(canonical({"machine": machine, "pool": pool, "deployment": deployment, "destination": destination,
                             "identity": identity, "registered_at_us": registered_at_us}))


def _load_ticket(row: dict, terms: Terms, k: dict) -> Ticket:
    """A stored ticket, checked against its record and terms and against its own registration snapshot
    and digest. Never against the live machine or registration rows: they may change or be removed."""
    ints = ("executor_registered_at_us", "create_by_us", "expires_at_us", "granted_at_us")
    try:
        ok = (all(type(k[c]) is int for c in ints) and all(type(k[c]) is str for c in _TICKET_COLUMNS if c not in ints)
              and _is(TICKET, k["ticket"]) and _is(ID, k["machine"]) and _is(DIGEST, k["executor_identity"])
              and _is(DIGEST, k["executor_digest"]) and _is(DIGEST, k["digest"])
              and k["request_digest"] == row["request_digest"] and k["job"] == row["job"]
              and k["deployment"] == terms.deployment and k["destination"] == terms.destination
              and k["create_by_us"] == terms.create_by_us and k["expires_at_us"] == terms.expires_at_us
              and MIN_US <= k["executor_registered_at_us"] <= k["granted_at_us"] < terms.create_by_us
              and row["accepted_at"] <= k["granted_at_us"]
              and k["executor_digest"] == _executor_digest(k["machine"], row["pool"], k["deployment"], k["destination"],
                                                           k["executor_identity"], k["executor_registered_at_us"]))
        if not ok:
            raise ValueError("ticket")
        ticket = Ticket(k["ticket"], row["pool"], row["submitter"], row["name"], k["request_digest"], k["job"], k["machine"],
                        k["deployment"], k["destination"], k["executor_identity"], k["executor_registered_at_us"],
                        k["executor_digest"], k["create_by_us"], k["expires_at_us"], k["granted_at_us"], k["digest"])
    except (TypeError, ValueError, KeyError):
        raise CorruptLedger("an execution record's ticket is inconsistent") from None
    if sha256(canonical(ticket.body())) != ticket.digest:
        raise CorruptLedger("an execution record's ticket is inconsistent")
    return ticket


def _locked(db: DB, scope: Scope, name: str) -> Execution:
    """The existing record of a key, locked for this transaction (its insert just conflicted), then read
    while the lock is held (every closure needs the same lock, so nothing changes between its reads)."""
    if db.dialect == "postgres":  # SQLite: begin immediate holds the database
        db.one("select name from executions where pool=? and submitter=? and name=? for update", scope.pool, scope.submitter, name)
    record = _fetch(db, scope, name)
    if record is None:
        raise CorruptLedger("the execution name conflicted but no record is visible")
    return record


def _claim_key(db: DB, scope: Scope, name: str, terms: Terms, state: str, origin: str, job: str | None) -> bool:
    """Insert the key, or wait for and lose to the transaction that holds it. True if inserted."""
    return bool(db.run(
        "insert into executions (pool, submitter, name, request_digest, terms, state, origin, job) "
        "values (?, ?, ?, ?, ?, ?, ?, ?) on conflict (pool, submitter, name) do nothing",
        scope.pool, scope.submitter, name, terms.digest, terms.canonical(), state, origin, job))


def _reserve_name(db: DB, scope: Scope, quota: int) -> None:
    """Count one more retained name, atomically against every process, or refuse."""
    db.run("insert into execution_quota (pool, submitter, used) values (?, ?, 0) on conflict (pool, submitter) do nothing",
           scope.pool, scope.submitter)
    if not db.run("update execution_quota set used=used+1 where pool=? and submitter=? and used < ?",
                  scope.pool, scope.submitter, quota):
        raise QuotaExceeded("the submitter's retained execution names are at quota")


def _hold_artifacts(db: DB, scope: Scope, artifacts: tuple[str, ...]) -> None:
    """Lock each artifact's row against garbage collection (sorted order), then check, in new
    statements, that it still exists and the submitter still owns it."""
    share = " for share" if db.dialect == "postgres" else ""
    for artifact in artifacts:
        if not db.one("select id from artifacts where id=?" + share, artifact):
            raise MissingArtifact("an artifact of the spec is not available to the submitter")
    for artifact in artifacts:
        if not db.one("select 1 as x from artifact_owners where artifact=? and member=?", artifact, scope.submitter):
            raise MissingArtifact("an artifact of the spec is not available to the submitter")


def _insert_job(db: DB, scope: Scope, job_id: str, terms: Terms, accepted_at_us: int) -> None:
    db.run("insert into jobs (id, pool, owner, name, priority, spec, status, created_at) values (?, ?, ?, ?, ?, ?, ?, ?)",
           job_id, scope.pool, scope.submitter, None, terms.spec["priority"], terms.spec_json, HELD, accepted_at_us / 1e6)


def _insert_pins(db: DB, scope: Scope, name: str, terms: Terms) -> None:
    db.many("insert into execution_pins (pool, submitter, name, artifact) values (?, ?, ?, ?)",
            [(scope.pool, scope.submitter, name, artifact) for artifact in terms.artifacts])


def _same_terms(record: Execution, terms: Terms) -> None:
    if record.request_digest != terms.digest or record.terms != terms:
        raise Conflict("this execution name is bound to different terms")


def create(db: DB, scope: Scope, name: str, request, *, quota: int,
           clock: Callable[[DB], int] = provider_time) -> Execution:
    """Accept a named execution, or read back the one already under this name.

    New name: in one transaction, take the key, count it against `quota`, lock and check its
    artifacts, read the provider clock and refuse at or after create_by (everything rolls back), else
    insert the ledger record, its HELD job and its artifact pins. Existing name with the same terms:
    returns it (`new` False) whenever asked, even after create_by; nothing is re-created. Different
    terms: Conflict. Closed: NameClosed, never reopened."""
    terms = _check_call(scope, name, request, quota)
    with db.transaction():
        record = _create_in(db, scope, name, terms, quota, clock, TRUSTED)
    return record


def close(db: DB, scope: Scope, name: str, request, *, quota: int,
          clock: Callable[[DB], int] = provider_time) -> Execution:
    """Close a name so that no execution can ever be created or dispatched under it.

    Absent name: insert a closed tombstone bound to these terms (it counts against `quota`, like a
    create; it pins nothing). Pending, never-dispatched name with the same terms: close it (no quota
    needed). Closed already: return it unchanged. Different terms: Conflict, nothing closes.
    Dispatched name: NOT closed. The first call records a stop request (`new` True) and every call
    returns the record still `dispatched`, closed_reason None, stop_requested set: a request, not a
    stop. Callers must read `state`, never treat a successful return as closed."""
    terms = _check_call(scope, name, request, quota)
    with db.transaction():
        record = _close_in(db, scope, name, terms, quota, clock, TRUSTED)
    return record


# ---- ledger bodies: run inside a caller's transaction, never open or end one --------------------------


def _create_in(db: DB, scope: Scope, name: str, terms: Terms, quota: int, clock: Callable[[DB], int],
               actor: tuple[str, str | None]) -> Execution:
    """create's work, in the caller's transaction (checked arguments). Raises to make the caller roll back."""
    job_id = new_id("j")
    if not _claim_key(db, scope, name, terms, "pending", "create", job_id):
        existing = _locked(db, scope, name)
        _same_terms(existing, terms)
        if existing.state == "closed":
            raise NameClosed(existing)
        return existing
    _reserve_name(db, scope, quota)
    _hold_artifacts(db, scope, terms.artifacts)
    t = _read_clock(db, clock)
    if t >= terms.create_by_us:
        raise DeadlineReached("create_by has passed")
    _insert_job(db, scope, job_id, terms, t)
    _insert_pins(db, scope, name, terms)
    db.run("update executions set accepted_at=? where pool=? and submitter=? and name=?", t, scope.pool, scope.submitter, name)
    _transition(db, scope, name, "accepted", actor, t)
    return replace(_locked(db, scope, name), new=True)


def _close_in(db: DB, scope: Scope, name: str, terms: Terms, quota: int, clock: Callable[[DB], int],
              actor: tuple[str, str | None]) -> Execution:
    """close's work, in the caller's transaction (checked arguments)."""
    if _claim_key(db, scope, name, terms, "closed", "absent", None):
        _reserve_name(db, scope, quota)
        t = _read_clock(db, clock)
        _close_row(db, scope, name, t, actor, tombstone=True)
        return replace(_locked(db, scope, name), new=True)
    existing = _locked(db, scope, name)  # verifies its job is still the held job, and any ticket against its record
    _same_terms(existing, terms)
    if existing.state == "closed":
        return existing
    if existing.state == "dispatched":  # never closed, never never_dispatched: only a stop request, once
        if existing.stop_requested:
            return existing
        t = _read_time(db, clock)  # bounded new ticket metadata; clock health is still unmeasured
        _transition(db, scope, name, "stop_requested", actor, t)
        return replace(_locked(db, scope, name), new=True)
    t = _read_clock(db, clock)  # recorded as read: an unmeasured clock is not corrected here
    _close_row(db, scope, name, t, actor, tombstone=False)
    return replace(_locked(db, scope, name), new=True)


def _close_row(db: DB, scope: Scope, name: str, t: int, actor: tuple[str, str | None], *, tombstone: bool) -> None:
    """Close the locked key at `t`: a just-inserted tombstone, or a pending record. One closed transition."""
    if tombstone:
        changed = db.run("update executions set closed_at=?, closed_reason=? where pool=? and submitter=? and name=? "
                         "and state='closed' and closed_at is null", t, CLOSED_REASON, scope.pool, scope.submitter, name)
    else:
        changed = db.run("update executions set state='closed', closed_at=?, closed_reason=? "
                         "where pool=? and submitter=? and name=? and state='pending'",
                         t, CLOSED_REASON, scope.pool, scope.submitter, name)
    if changed != 1:
        raise CorruptLedger("the locked execution record changed under its key lock")
    _transition(db, scope, name, "closed", actor, t)


# ---- transitions: who accepted and who closed each name ------------------------------------------------

TRANSITIONS = ("accepted", "closed", "dispatched", "stop_requested")
ACTOR_KINDS = ("owner", "recovery", "pool_admin", "trusted_internal", "pre_audit")  # pre_audit: migration 5's backfill
CLOSERS = ("recovery", "pool_admin")  # server-admin and pool-admin authority: they only ever close (or ask a stop)
CLOSING = ("closed", "stop_requested")  # what a close writes: a closure, or (dispatched) a stop request
TRUSTED = ("trusted_internal", None)  # this module's own helpers: the trusted caller is not identified


def _check_actor(actor) -> tuple[str, str | None]:
    """owner, recovery and pool_admin name a member id; trusted_internal names nobody. pre_audit is never
    written by code (only migration 5's backfill of records that existed before transitions were kept)."""
    ok = (type(actor) is tuple and len(actor) == 2
          and ((actor[0] in ("owner", *CLOSERS) and _is(ID, actor[1])) or actor == TRUSTED))
    if not ok:
        raise InvalidRequest("the transition actor is not a known kind")
    return actor


def _transition(db: DB, scope: Scope, name: str, transition: str, actor, at_us: int) -> None:
    kind, who = _check_actor(actor)
    if (kind == "owner" and who != scope.submitter) or (kind in CLOSERS and transition not in CLOSING):
        raise InvalidRequest("an owner acts only on its own names, and recovery and pool admins only close")
    if transition == "dispatched" and actor != TRUSTED:
        raise InvalidRequest("only the trusted internal dispatcher grants a ticket")
    db.run("insert into execution_transitions (pool, submitter, name, transition, actor_kind, actor, at_us) "
           "values (?, ?, ?, ?, ?, ?, ?)", scope.pool, scope.submitter, name, transition, kind, who, at_us)


def _check_transitions(row: dict, rows: list[dict], ticket: Ticket | None = None) -> dict | None:
    """A record has exactly the transitions its state says: accepted iff it was created (at accepted_at),
    closed iff it is closed (at closed_at), dispatched iff it has a ticket (at granted_at, by
    trusted_internal only), and at most one stop_requested, only on a dispatched record (at the time read
    when asked; never pre_audit). Each with an actor allowed for it. An owner is always the record's own
    submitter. Acceptance is never by recovery or a pool admin (neither can submit); a closure or stop
    request may be by either, naming any member id (the submitter too: the actor kind records the
    authority chosen). Checked only against the record itself, never against today's members or
    roles, so history stays valid after a member or role is removed. Returns the stop request row or None."""
    expected = {}
    if row["origin"] == "create":
        expected["accepted"] = row["accepted_at"]
    if row["state"] == "closed":
        expected["closed"] = row["closed_at"]
    if ticket is not None:
        expected["dispatched"] = ticket.granted_at_us
    found = {r["transition"]: r for r in rows}
    optional = {"stop_requested"} if ticket is not None else set()
    if len(found) != len(rows) or not set(expected) <= set(found) <= set(expected) | optional:
        raise CorruptLedger("an execution record's transitions are missing or do not match its state")
    for transition, r in found.items():
        kind, who = r["actor_kind"], r["actor"]
        if transition == "dispatched":
            actor_ok = kind == "trusted_internal" and who is None
        elif transition == "stop_requested":
            actor_ok = ((kind == "owner" and type(who) is str and who == row["submitter"])
                        or (kind in CLOSERS and _is(ID, who)) or (kind == "trusted_internal" and who is None))
        else:
            actor_ok = ((kind == "owner" and type(who) is str and who == row["submitter"])
                        or (kind in CLOSERS and transition == "closed" and _is(ID, who))
                        or (kind in ("trusted_internal", "pre_audit") and who is None))
        at_ok = type(r["at_us"]) is int and (
            MIN_US <= r["at_us"] <= MAX_US if transition == "stop_requested" else r["at_us"] == expected[transition])
        if not (actor_ok and at_ok):
            raise CorruptLedger("an execution record's transitions are missing or do not match its state")
    return found.get("stop_requested")


def get(db: DB, scope: Scope, name: str) -> Execution | None:
    """The record under a name, or None. A plain read: not a complete or as-of inventory answer."""
    if not isinstance(scope, Scope):
        raise InvalidRequest("scope must be a Scope")
    Scope(scope.pool, scope.submitter)
    _check_name(name)
    return _fetch(db, scope, name)


# ---- single-name ledger inventory -----------------------------------------------------------------------

EVIDENCE = "ledger_only_unqualified"  # describes this database's record of one name, nothing physical
CLOCK = "unmeasured"  # the provider clock was read, but nothing measures its skew
DEFAULT_LOCK_TIMEOUT_MS = 5_000
MAX_INVENTORY_LOCK_TIMEOUT_MS = 60_000
INCOMPLETE_REASONS = ("before_create_by", "clock_regressed", "dispatched_stop_unknown")
STOP_FIELDS = ("stop_requested", "stop_requested_at_us", "stop_requested_by")  # shown only for dispatched names


class LockTimeout(LedgerError):
    """A database lock was not granted within the lock timeout; the transaction rolled back and
    nothing is asserted."""


class AmbientTransaction(LedgerError):
    """inventory was called while this thread's connection is already in a transaction. It answers
    only after its own top-level commit, so it refuses before reading or writing anything."""


@dataclass(frozen=True)
class Inventory:
    """One name's ledger state. `complete` means only: at `as_of_us` on the (unmeasured) provider clock,
    at or after create_by, under the name's key, this ledger held exactly this one record and it can
    never be dispatched. It says nothing about provider resources, physical termination or billing.
    A dispatched name is never complete (dispatched_stop_unknown), however late: its stop is unknown."""

    pool: str
    submitter: str
    name: str
    complete: bool
    reason: str | None  # why incomplete: before_create_by | clock_regressed | dispatched_stop_unknown
    request_digest: str | None  # None: no record (an absent name before create_by)
    spec_digest: str | None
    state: str | None
    origin: str | None
    accepted_at_us: int | None
    closed_at_us: int | None
    as_of_us: int | None  # only when complete
    evidence: str = EVIDENCE
    clock: str = CLOCK
    stop_requested: bool = False  # dispatched names only: a stop was asked for (never that anything stopped)
    stop_requested_at_us: int | None = None
    stop_requested_by: str | None = None  # actor kind

    def as_dict(self) -> dict:
        return _bounded_dict(self)


def _bounded_dict(view) -> dict:
    """A view's fields; the stop request fields only for a dispatched name (other shapes are unchanged)."""
    return {key: getattr(view, key) for key in view.__dataclass_fields__
            if key not in STOP_FIELDS or view.state == "dispatched"}


class _Incomplete(Exception):
    """Raised inside the transaction to roll back its provisional writes. Carries what the answer is
    built from after the rollback: the record as it was before this call (None: absent) and the reason."""

    def __init__(self, before: "Execution | None", reason: str):
        super().__init__("incomplete")
        self.before, self.reason = before, reason


@dataclass(frozen=True)
class _Draft:
    """A complete inventory's facts, read inside the transaction; turned into an Inventory only after
    the top-level commit."""

    record: Execution
    as_of: int


def _view(scope: Scope, name: str, record: Execution | None, complete: bool, reason: str | None,
          as_of: int | None) -> Inventory:
    if record is None:
        return Inventory(scope.pool, scope.submitter, name, complete, reason, None, None, None, None, None, None, as_of)
    return Inventory(scope.pool, scope.submitter, name, complete, reason, record.request_digest, record.terms.spec_digest,
                     record.state, record.origin, record.accepted_at_us, record.closed_at_us, as_of,
                     stop_requested=record.stop_requested, stop_requested_at_us=record.stop_requested_at_us,
                     stop_requested_by=record.stop_requested_by)


def _lock_wait_failed(exc: BaseException) -> bool:
    """A refused lock wait: Postgres lock_not_available, or SQLite's busy timeout running out."""
    if getattr(exc, "sqlstate", None) == "55P03":
        return True
    import sqlite3

    return isinstance(exc, sqlite3.OperationalError) and str(exc) in ("database is locked", "database table is locked")


def inventory(db: DB, scope: Scope, name: str, expected, *, quota: int, clock: Callable[[DB], int] = provider_time,
              lock_timeout_ms: int = DEFAULT_LOCK_TIMEOUT_MS) -> Inventory:
    """The ledger state of one name, complete only at or after its create_by, for the caller's exact
    expected terms. Unqualified, ledger-only and on an unmeasured clock: see Inventory.

    One transaction, the same lock order as create: take the key (insert a closed tombstone, or lock
    the existing record and check it and its held job), reserve quota for a new tombstone, then read
    the provider clock. Before create_by: roll everything back and answer incomplete, without as_of.
    At or after it: close a pending (never-dispatched) record, then read the clock again as `as_of`;
    if that reading is before create_by or before any time the record holds, roll back and answer
    incomplete (clock_regressed). A complete answer is returned only after the commit succeeds; the
    transaction is top-level only (a timed DB.transaction), so this is a commit, not a savepoint release:
    called inside
    another transaction (an enclosing DB.transaction or a raw BEGIN on this thread's connection) it
    raises AmbientTransaction before reading or writing anything.
    Refuses (raises): InvalidRequest, Conflict (other terms under the name), QuotaExceeded (a new
    tombstone at quota), CorruptLedger (an inconsistent record or job, or an unknown state) and
    LockTimeout (a lock wait over `lock_timeout_ms`, each wait bounded separately; the process lock,
    connecting and the statements themselves are not bounded by it). Pins are never released and a
    name is never reused."""
    terms = _check_call(scope, name, expected, quota)
    _check_lock_timeout(lock_timeout_ms)
    try:
        with _top_level(db, lock_timeout_ms):
            draft = _inventory_in(db, scope, name, terms, quota, clock, TRUSTED)
    except _Incomplete as incomplete:  # rolled back
        return _view(scope, name, incomplete.before, False, incomplete.reason, None)
    return _view(scope, name, draft.record, True, None, draft.as_of)  # only after the commit


def _check_lock_timeout(lock_timeout_ms) -> int:
    if type(lock_timeout_ms) is not int or not 1 <= lock_timeout_ms <= MAX_INVENTORY_LOCK_TIMEOUT_MS:
        raise InvalidRequest(f"lock_timeout_ms must be an integer from 1 to {MAX_INVENTORY_LOCK_TIMEOUT_MS}")
    return lock_timeout_ms


@contextmanager
def _top_level(db: DB, lock_timeout_ms: int):
    """A timed, top-level-only transaction (its exit is the real commit), with the database's refusals
    translated: already in a transaction -> AmbientTransaction (nothing read or written); a lock wait
    over the timeout -> LockTimeout (rolled back). Everything else, _Incomplete included, propagates
    after the rollback."""
    try:
        with db.transaction(lock_timeout_ms=lock_timeout_ms):
            yield
    except TransactionActive:
        raise AmbientTransaction("the ledger call must run in its own top-level transaction; nothing was read or "
                                 "written") from None
    except LedgerError:
        raise
    except Exception as exc:
        if _lock_wait_failed(exc):  # DB.transaction rolled back before re-raising
            raise LockTimeout("a ledger lock was not granted in time; nothing was written or asserted") from None
        raise


def _inventory_in(db: DB, scope: Scope, name: str, terms: Terms, quota: int, clock: Callable[[DB], int],
                  actor: tuple[str, str | None]) -> _Draft:
    """inventory's work, in the caller's transaction. Raises _Incomplete (the caller must roll its writes
    back: they are provisional) or a LedgerError; returns a draft to turn into an answer after commit."""
    existing = None  # the record as it was before this call: what a rollback leaves
    if _claim_key(db, scope, name, terms, "closed", "absent", None):
        _reserve_name(db, scope, quota)
        decided = _read_clock(db, clock)
        if decided < terms.create_by_us:
            raise _Incomplete(None, "before_create_by")
        _close_row(db, scope, name, decided, actor, tombstone=True)
    else:
        existing = _locked(db, scope, name)  # its job must still be the held job, and any ticket consistent
        _same_terms(existing, terms)
        if existing.state == "dispatched":  # stop unknown, whatever the time: never complete, nothing written
            raise _Incomplete(existing, "dispatched_stop_unknown")
        decided = _read_clock(db, clock)
        if decided < terms.create_by_us:
            raise _Incomplete(existing, "before_create_by")
        if existing.state == "pending":
            _close_row(db, scope, name, decided, actor, tombstone=False)
    record = _locked(db, scope, name)
    as_of = _read_clock(db, clock)  # after the final key lock and the closure
    held = [t for t in (record.accepted_at_us, record.closed_at_us) if t is not None]
    if as_of < terms.create_by_us or any(as_of < t for t in held):
        raise _Incomplete(existing, "clock_regressed")
    return _Draft(record, as_of)


# ---- single-dispatch tickets (migration 6) ------------------------------------------------------------------


def _check_scope(scope) -> Scope:
    if not isinstance(scope, Scope):
        raise InvalidRequest("scope must be a Scope")
    return Scope(scope.pool, scope.submitter)  # a Scope built around __post_init__ is checked again


def _check_machine_id(machine) -> str:
    if not _is(ID, machine):
        raise InvalidRequest("machine must be a machine id")
    return machine


def _read_time(db: DB, clock: Callable[[DB], int]) -> int:
    """The provider clock as integer microseconds within the ledger's bounds (2020 to 2100), or CorruptLedger."""
    value = _read_clock(db, clock)
    if not MIN_US <= value <= MAX_US:
        raise CorruptLedger("the clock returned a time outside 2020 to 2100")
    return value


def _share(db: DB) -> str:
    return " for share" if db.dialect == "postgres" else ""  # SQLite: begin immediate holds the database


def _machine(db: DB, machine: str, lock: str = " for share") -> dict | None:
    return db.one("select id, pool, owner, token_hash, created_at, drain from machines where id=?"
                  + (lock if db.dialect == "postgres" else ""), machine)


def machine_identity(row: dict) -> str:
    """A digest of a machine row's identity: id, pool, owner, token hash and created_at (a finite number,
    stored as a float: hashed as the exact hex of its float value, -0 as 0). Raises NotDispatchable for a
    row with no token or a created_at that is not a finite number. No credential material leaves here."""
    created = row.get("created_at")
    finite = (type(created) is float and math.isfinite(created)) or (type(created) is int and abs(created) <= MAX_INT)
    if not (finite and _is(ID, row.get("id")) and _is(ID, row.get("pool")) and type(row.get("owner")) is str
            and type(row.get("token_hash")) is str and row["token_hash"]):
        raise NotDispatchable("the machine has no usable identity")
    return sha256(canonical({"machine": row["id"], "pool": row["pool"], "owner": row["owner"],
                             "token_hash": row["token_hash"], "created_at": (float(created) + 0.0).hex()}))


def _executor(db: DB, machine: str) -> Executor | None:
    """The machine's registration (locked for share on Postgres), checked against its digest."""
    row = db.one("select * from execution_executors where machine=?" + _share(db), machine)
    if row is None:
        return None
    try:
        ok = (row["machine"] == machine and _is(ID, row["pool"]) and _is(OPAQUE, row["deployment"])
              and _is(OPAQUE, row["destination"]) and _is(DIGEST, row["identity"]) and _is(DIGEST, row["digest"])
              and type(row["registered_at_us"]) is int and MIN_US <= row["registered_at_us"] <= MAX_US
              and row["digest"] == _executor_digest(machine, row["pool"], row["deployment"], row["destination"],
                                                    row["identity"], row["registered_at_us"]))
    except (TypeError, KeyError, ValueError):
        ok = False
    if not ok:
        raise CorruptLedger("an executor registration is inconsistent")
    return Executor(machine, row["pool"], row["deployment"], row["destination"], row["identity"],
                    row["registered_at_us"], row["digest"])


def register_executor(db: DB, *, pool: str, machine: str, deployment: str, destination: str,
                      clock: Callable[[DB], int] = provider_time,
                      lock_timeout_ms: int = DEFAULT_LOCK_TIMEOUT_MS) -> Executor:
    """Record, for the operator's trusted internal code, that `machine` may be granted tickets of this
    (pool, deployment, destination), bound to the machine's current identity. Unqualified bookkeeping:
    nothing here measures, attests or authenticates the executor, and there is no route to it.

    One timed top-level transaction: lock the machine row (for update: registrations of one machine
    serialize, and a grant waits for this one's commit; in `pool`, with a usable identity, else
    NotDispatchable), read or insert the registration, read the clock only for a new one. The same
    values again return the existing registration (`new` False); different values, or a machine whose
    identity has changed since, raise Conflict. There is no deregistration here: machine removal deletes
    a ticketless machine's registration (pool.server)."""
    if not _is(ID, pool):
        raise InvalidRequest("pool must be an id")
    _check_machine_id(machine)
    if not (_is(OPAQUE, deployment) and _is(OPAQUE, destination)):
        raise InvalidRequest("deployment and destination must be opaque identities")
    _check_lock_timeout(lock_timeout_ms)
    with _top_level(db, lock_timeout_ms):
        current = _machine(db, machine, " for update")  # one registration of a machine at a time; grants wait
        if current is None or current["pool"] != pool:
            raise NotDispatchable("the machine is not in this pool")
        identity = machine_identity(current)
        existing = _executor(db, machine)
        if existing is None:
            t = _read_time(db, clock)
            digest = _executor_digest(machine, pool, deployment, destination, identity, t)
            if db.run("insert into execution_executors (machine, pool, deployment, destination, identity, registered_at_us, "
                      "digest) values (?, ?, ?, ?, ?, ?, ?) on conflict (machine) do nothing",
                      machine, pool, deployment, destination, identity, t, digest):
                return replace(_executor(db, machine), new=True)
            existing = _executor(db, machine)  # a concurrent registration committed first
            if existing is None:
                raise CorruptLedger("the executor registration conflicted but none is visible")
        if (existing.pool, existing.deployment, existing.destination, existing.identity) != (pool, deployment, destination,
                                                                                             identity):
            raise Conflict("the machine is registered with other terms or another identity")
        return existing


def _answer(record: Execution, new: bool) -> Dispatched:
    return Dispatched(record.ticket, record, new, record.stop_requested, record.stop_requested_at_us,
                      record.stop_requested_by)


def dispatch(db: DB, scope: Scope, name: str, expected, *, machine: str, clock: Callable[[DB], int] = provider_time,
             lock_timeout_ms: int = DEFAULT_LOCK_TIMEOUT_MS) -> Dispatched:
    """Grant the single ticket of an accepted, pending name to `machine`, or read back the one it has.

    One timed top-level transaction (LockTimeout; AmbientTransaction inside another transaction):
      1. lock the key. No record: NotDispatchable. Other terms: Conflict. Closed: NameClosed.
      2. dispatched already: the same machine gets the existing ticket back (`new` False, the record's
         current stop request), at any time and whatever has happened to the machine or registration
         since; no machine, registration or clock is read. Another machine: Conflict, never reassigned.
      3. lock the machine row (for share): it must exist in the scope's pool, not be drained, and have a
         usable identity; then the registration (for share): same pool, the terms' deployment and
         destination, and the machine's current identity. Otherwise NotDispatchable, nothing written.
      4. read the provider clock. Before max(accepted_at, registered_at): ClockRegressed, nothing
         written. At or after create_by: close the name never_dispatched (trusted_internal), commit,
         then raise DeadlineReached carrying the closed record.
      5. insert the ticket (random 128-bit id) and its registration snapshot, set the state to
         dispatched, write one `dispatched` transition (trusted_internal); answer after the commit.
    Does not re-check the submitter's membership: cancellation (close) is the barrier. A ticket is not
    authority to run, a receipt, or evidence of anything physical."""
    scope = _check_scope(scope)
    _check_name(name)
    terms = Terms.parse(expected)
    _check_machine_id(machine)
    _check_lock_timeout(lock_timeout_ms)
    with _top_level(db, lock_timeout_ms):
        answer, late = _dispatch_in(db, scope, name, terms, machine, clock)
    if late is not None:  # committed
        raise DeadlineReached("create_by has passed: the name was closed as never dispatched", late)
    return answer


def _dispatch_in(db: DB, scope: Scope, name: str, terms: Terms, machine: str,
                 clock: Callable[[DB], int]) -> tuple[Dispatched | None, Execution | None]:
    if db.dialect == "postgres":  # SQLite: begin immediate holds the database
        db.one("select name from executions where pool=? and submitter=? and name=? for update", scope.pool, scope.submitter, name)
    record = _fetch(db, scope, name)
    if record is None:
        raise NotDispatchable("no execution is accepted under this name")
    _same_terms(record, terms)
    if record.state == "closed":
        raise NameClosed(record)
    if record.state == "dispatched":
        if record.ticket.machine != machine:
            raise Conflict("this execution's ticket is bound to another machine")
        return _answer(record, False), None
    current = _machine(db, machine)
    if current is None or current["pool"] != scope.pool or current["drain"] != 0:
        raise NotDispatchable("the machine is missing, in another pool or drained")
    identity = machine_identity(current)
    executor = _executor(db, machine)
    if (executor is None or executor.pool != scope.pool or executor.deployment != terms.deployment
            or executor.destination != terms.destination or executor.identity != identity):
        raise NotDispatchable("the machine has no registration for these terms and its current identity")
    t = _read_time(db, clock)
    if t < max(record.accepted_at_us, executor.registered_at_us):
        raise ClockRegressed("the provider clock read before the name's acceptance or the executor's registration; "
                             "nothing was written")
    if t >= terms.create_by_us:
        _close_row(db, scope, name, t, TRUSTED, tombstone=False)
        return None, _locked(db, scope, name)
    ticket = Ticket("t" + secrets.token_hex(16), scope.pool, scope.submitter, name, record.request_digest, record.job,
                    machine, terms.deployment, terms.destination, executor.identity, executor.registered_at_us,
                    executor.digest, terms.create_by_us, terms.expires_at_us, t, "")
    ticket = replace(ticket, digest=sha256(canonical(ticket.body())))
    db.run("insert into execution_tickets (pool, submitter, name, ticket, request_digest, job, machine, deployment, "
           "destination, executor_identity, executor_registered_at_us, executor_digest, create_by_us, expires_at_us, "
           "granted_at_us, digest) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
           ticket.pool, ticket.submitter, ticket.name, ticket.ticket, ticket.request_digest, ticket.job, ticket.machine,
           ticket.deployment, ticket.destination, ticket.executor_identity, ticket.executor_registered_at_us,
           ticket.executor_digest, ticket.create_by_us, ticket.expires_at_us, ticket.granted_at_us, ticket.digest)
    if db.run("update executions set state='dispatched' where pool=? and submitter=? and name=? and state='pending'",
              scope.pool, scope.submitter, name) != 1:
        raise CorruptLedger("the locked execution record changed under its key lock")
    _transition(db, scope, name, "dispatched", TRUSTED, t)
    granted = _fetch(db, scope, name)
    if granted is None or granted.ticket != ticket:
        raise CorruptLedger("the granted ticket does not read back")
    return _answer(granted, True), None


def ticket(db: DB, scope: Scope, name: str) -> Ticket | None:
    """The name's ticket, or None (no record, or never dispatched). A plain checked read, like get."""
    record = get(db, scope, name)
    return None if record is None else record.ticket


def refuse_ticketed_machine(db: DB, machine: str) -> None:
    """Machine removal's guard, inside the caller's transaction (NoTransaction otherwise): lock the
    machine row (Postgres: for update; SQLite: begin immediate holds the database), then, in a new
    statement, refuse (MachineHasTicket) if any ticket names it. Any row counts, even one that would not
    parse or has no record: conservative. In this slice nothing ever lifts it (no receipt exists)."""
    if type(machine) is not str:
        raise InvalidRequest("machine must be a string")
    if not db._savepoint_ready(db.conn()):
        raise NoTransaction("refuse_ticketed_machine must run inside the caller's removal transaction")
    if db.dialect == "postgres":
        db.one("select id from machines where id=? for update", machine)
    if db.one("select 1 as x from execution_tickets where machine=? limit 1", machine):
        raise MachineHasTicket("the machine has an execution ticket whose stop is unconfirmed")


def unless_pinned(db: DB, artifact: str, action: Callable[[], int]) -> int:
    """Run one of garbage collection's deletions for `artifact` (ownership expiry, or removing the
    artifact's rows) unless an accepted execution pins it. In one transaction: lock the artifact's row
    first (creates hold it `for share` while they pin), then read the pins in a new statement, so a
    pin committed before the lock is seen and a create waiting on the lock sees the deletion and
    refuses. Chunk files are never deleted here. Returns what `action` returns, or 0 when pinned."""
    with db.transaction():
        if db.dialect == "postgres":
            db.one("select id from artifacts where id=? for update", artifact)
        if db.one("select 1 as x from execution_pins where artifact=? limit 1", artifact):
            return 0
        return action()
