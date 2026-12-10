"""Board-internal provider adapter protocol, bounded create and per-record cleanup (Arena C2).

No SDK, no real adapter, no credential, route, schedule or enablement: `Provider` is a Protocol and
only test fakes implement it. A future adapter is board-side code whose immutable reviewed artifact
the profile's deployment descriptor binds; it MUST map the provider's raw states onto
pending/running/terminated conservatively (anything it cannot classify is an error, never
`terminated`), MUST honor `timeout_sec`, and must be reviewed per provider. Nothing here claims any
real provider meets the contract of docs/design/arena/execution-authorization.md.

    create_resource  permit, then at most `attempts` same-name creates, each after a fresh strict read
                     and a current-clock check (unfenced, now < create_by); never after either
    cleanup          one launch record: expiry fence, provider stop, inventory, confirm_stop or
                     reschedule; the per-item step of `launch_discovery`

Only `ProviderUnavailable` (timeout, transport failure, lost response: outcome unknown) is an expected
provider failure; any other exception from an adapter propagates to the caller (an operator stop).
`timeout_sec` and the `Budget` are cooperative between storage and provider calls, not a hard kill:
an adapter that ignores its timeout can overrun the slice. Provider calls use only `launches.scope`
(or `launches.request`) of the stored record; no task, worker or request input reaches them.
"""

from __future__ import annotations

import time
from typing import Protocol

from . import admission as a, contracts as c, launches as l, pricing as p
from .editions import Conflict

PROVIDER_TIMEOUT_SEC = 30
MAX_CREATE_ATTEMPTS = 3
MAX_CREATE_SECONDS = 60
CREATE_OUTCOMES = ("created", "existing", "refused")
MIN_BACKOFF_SEC = 60


class ProviderUnavailable(Exception):
    """The provider call's outcome is unknown (timeout, transport failure, lost response). Adapters
    raise exactly this for such failures; it carries no provider text into reports."""


class Provider(Protocol):
    """The trusted adapter's interface; every method must return or raise within `timeout_sec`."""

    def create(self, request: dict, *, timeout_sec: int) -> dict:
        """Create from `launches.request(...)` verbatim (name, create_by, expires_at, spec). Returns
        `{outcome: created|existing|refused, provider, destination_id, deployment_digest, name, id}`
        (`id` null only when refused); idempotent by name under the contract."""

    def stop(self, scope: dict, *, timeout_sec: int) -> None:
        """Request termination of every resource named `scope["name"]` in that scope; idempotent."""

    def inventory(self, scope: dict, *, timeout_sec: int) -> dict:
        """The normalized inventory reply for `scope` (see `launches.inventory`)."""


class Budget:
    """A cooperative allowance measured on `timer` (monotonic seconds)."""

    def __init__(self, seconds, timer=time.monotonic):
        self.timer = timer
        self.deadline = timer() + seconds

    def expired(self):
        return self.timer() >= self.deadline

    def timeout(self, limit=PROVIDER_TIMEOUT_SEC):
        """Whole seconds to give the next provider call, or None when less than one remains."""
        remaining = min(self.deadline - self.timer(), limit)
        return None if remaining < 1 else int(remaining)


def _now(clock):
    return l._time(clock(), "board clock")


def _created(reply, request):
    """Validate a create reply: exact keys, known outcome, and bound to the request's scope and name."""
    try:
        reply = p._copy(reply)
    except (TypeError, ValueError) as exc:
        raise c.ContractError("provider create reply is malformed") from exc
    c._keys(reply, "outcome provider destination_id deployment_digest name id", "provider create reply")
    if type(reply["outcome"]) is not str or reply["outcome"] not in CREATE_OUTCOMES:
        raise c.ContractError("provider create reply has an unknown outcome")
    expected = {key: request[key] for key in ("provider", "destination_id", "deployment_digest", "name")}
    if {key: reply[key] for key in expected} != expected:
        raise c.ContractError("provider create reply is for another scope or name")
    if reply["id"] is None:
        if reply["outcome"] != "refused":
            raise c.ContractError("an accepted create reply needs a resource ID")
    else:
        p._opaque(reply["id"], "provider resource ID")
    return reply


def create_resource(store, job_id, provider, *, launcher_id, clock, attempts=MAX_CREATE_ATTEMPTS,
                    max_seconds=PROVIDER_TIMEOUT_SEC, timer=time.monotonic) -> dict:
    """Take (or replay) the permit, then create with the same immutable request.

    Each attempt first re-reads the record strictly and THEN reads `clock()` (trusted board seconds): a
    fence or tombstone ends with `fenced`, `now >= create_by` with `expired`; neither ever calls the
    provider again. The timeout is the smaller of the remaining budget and `create_by - now`. A
    `ProviderUnavailable` is retried (same name; the contract's name retention makes a duplicate
    harmless); other adapter errors and a mismatched reply propagate. Returns `{outcome, attempts,
    provider_id}` with outcome created, existing, refused, fenced, expired or unknown (attempts or
    budget exhausted). Nothing about the create is stored: stop proof never depends on it, and
    `cleanup` reconciles every permitted record after its fence."""
    l._job_id(job_id)
    a._opaque(launcher_id, "launcher ID")
    if type(attempts) is not int or not 1 <= attempts <= MAX_CREATE_ATTEMPTS:
        raise c.ContractError(f"create attempts must be 1..{MAX_CREATE_ATTEMPTS}")
    if type(max_seconds) is not int or not 1 <= max_seconds <= MAX_CREATE_SECONDS:
        raise c.ContractError(f"create time limit must be 1..{MAX_CREATE_SECONDS} seconds")
    budget = Budget(max_seconds, timer)

    def report(outcome, tries, provider_id=None):
        return {"outcome": outcome, "attempts": tries, "provider_id": provider_id}

    try:
        l.permit(store, job_id, launcher_id=launcher_id, at=_now(clock))
    except l.Fenced:
        return report("fenced", 0)
    tries = 0
    while tries < attempts:
        record = l.read(store, job_id)
        now = _now(clock)  # read AFTER the record: a slow read cannot carry an older time past create_by
        if record is None:
            raise Conflict("launch record disappeared")
        if record["kind"] == l.TOMBSTONE or record["fence"] is not None:
            return report("fenced", tries)
        if now >= record["permit"]["create_by"]:
            return report("expired", tries)
        request = l.request(record, launcher_id=launcher_id, now=now)  # refuses a clock before the permit
        timeout = budget.timeout(min(PROVIDER_TIMEOUT_SEC, request["create_by"] - now))
        if timeout is None:
            return report("unknown", tries)
        tries += 1
        try:
            reply = provider.create(request, timeout_sec=timeout)
        except ProviderUnavailable:
            continue
        reply = _created(reply, request)
        return report(reply["outcome"], tries, reply["id"])
    return report("unknown", tries)


def backoff(record, at):
    """Next due time of a fenced, stop-pending record: grows with time since the fence, 60 s..1 h."""
    delay = min(l.MAX_RESCHEDULE_SEC, max(MIN_BACKOFF_SEC, (at - record["fence"]["at"]) // 2))
    return p._bound(at + delay, 0, p.MAX_INT, "next due time")


def _adapter(providers, record):
    if type(providers) is not dict:
        raise c.ContractError("providers must map (provider, destination_id) to an adapter")
    auth = record["authorization"]
    return providers.get((auth["spec"]["provider"], auth["destination_id"]))


def _stop(adapter, target, timeout):
    try:
        adapter.stop(dict(target), timeout_sec=timeout)
    except ProviderUnavailable:
        return False
    return True


def cleanup(store, job_id, providers, *, at, now, budget) -> dict:
    """Advance one launch record toward a confirmed stop at fixed board time `at`.

    Decides on a fresh strict read (a corrupt or vanished record raises): a stop or tombstone is
    `done`; `at < due_at` is `not_due`; an unfenced record due at S (unpermitted) or VD (permitted) is
    fenced `expired` by `launches.expire`, which rechecks the due time in the transaction (a permit
    that committed after the read moves it to VD: `not_due`, no fence, no provider call; a fence
    another path committed is kept and acted on). An unpermitted record is then `never_permitted`.
    `fenced` is true when the record now carries an `expired` fence at `at`. A fenced, permitted,
    stop-pending record with no adapter for its (provider, destination) is rescheduled as `blocked`
    (no provider call). Before H it requests a provider stop and reschedules to min(H, backoff)
    (`pending_horizon`). From H on it reads the inventory (`now()` is read after the reply, as
    `checked_at`): all terminated -> `confirm_stop` (`confirmed`); a pending or running entry -> stop
    and reschedule (`stopping`); an unavailable, refused or not-yet-proving reply -> reschedule
    (`unproven`, with a fixed code). `time_limit`: no budget left for the next provider call; nothing
    else is written for this record.

    This stops compute for every fence reason (finished, cancelled, operator, worker_revoked,
    profile_revoked, expired, account_deleted), but it never touches the job: a lease issued before
    the fence stays valid until it expires or the job is cancelled. Returns `{job_id, outcome, code,
    fenced, stop_requested, fence_at}` (stop_requested: None not attempted, False unknown, True)."""
    l._time(at)
    result ={"job_id": job_id, "outcome": None, "code": None, "fenced": False, "stop_requested": None,
              "fence_at": None}

    def done(outcome, record, code=None):
        fence = None if record["kind"] == l.TOMBSTONE else record["fence"]
        result.update(outcome=outcome, code=code, fence_at=None if fence is None else fence["at"])
        return result

    record = l.read(store, job_id)
    if record is None:
        raise c.ContractError("launch record disappeared")
    if record["kind"] == l.TOMBSTONE or record["stop"] is not None:
        return done("done", record)
    if at < record["due_at"]:
        return done("not_due", record)
    if record["fence"] is None:
        # The snapshot is stale by now: `expire` rechecks fence and due time in the transaction.
        record = l.expire(store, job_id, at=at)
        if record["kind"] == l.TOMBSTONE:
            return done("done", record)
        fence = record["fence"]
        if fence is None:  # a permit committed meanwhile and moved due_at to VD
            return done("not_due", record)
        result["fenced"] = fence["reason"] == "expired" and fence["at"] == at
        if record["stop"] is not None:
            return done("never_permitted" if record["stop"]["evidence"] == "never_permitted" else "done", record)
        if at < record["due_at"]:  # another path fenced it later than `at`
            return done("not_due", record)
    adapter = _adapter(providers, record)
    later = backoff(record, at)

    def wait(outcome, due, code=None):
        current = l.reschedule(store, job_id, due_at=due, at=at)
        if current["kind"] == l.TOMBSTONE or current["stop"] is not None:
            return done("done", current)
        return done(outcome, current, code)

    if adapter is None:
        return wait("blocked", later, "adapter_missing")
    target = l.scope(record)
    edge = l.horizon(record)
    timeout = budget.timeout()
    if timeout is None:
        return done("time_limit", record)
    if at < edge:
        result["stop_requested"] = _stop(adapter, target, timeout)
        return wait("pending_horizon", min(edge, later))
    try:
        reply = adapter.inventory(dict(target), timeout_sec=timeout)
    except ProviderUnavailable:
        return wait("unproven", later, "unavailable")
    checked_at = _now(now)
    if checked_at < at:
        raise Conflict("board clock went backwards")
    try:
        value = l.scoped_inventory(reply, record)
    except l.InventoryRefused as exc:
        return wait("unproven", later, exc.code)
    if any(entry["state"] != "terminated" for entry in value["entries"]):
        timeout = budget.timeout()
        if timeout is not None:
            result["stop_requested"] = _stop(adapter, target, timeout)
        return wait("stopping", later)
    try:
        current = l.confirm_stop(store, job_id, reply, checked_at=checked_at)
    except l.StopUnproven as exc:
        return wait("unproven", later, exc.code)
    if current["kind"] == l.TOMBSTONE or current["stop"] is None:  # stop is None is unreachable
        return done("done", current)
    return done("confirmed" if current["stop"]["evidence"] == "inventory_complete" else "done", current)
