"""Fake providers for the Arena stop tests: one that implements the provider contract of
docs/design/arena/execution-authorization.md, and negative controls that visibly violate it.

No real provider, SDK, credential or network is involved. Units:

- board time `clock()`: the trusted board clock, taken as UTC. The billing log (`start`, `end`) and
  absolute expiry (`expires_at`, compared with UTC: billing ends no later than VD whatever the
  provider's skew) are in board time.
- provider time `board + offset` (|offset| <= clock_skew_sec for a compliant fake): the create
  deadline check, `accepted_at`, visibility latency and the inventory's `as_of`.

A request is processed `delay` seconds after it is sent (a queued or slow delivery).
"""

from gymhub.envtasks.benchmarks import launch_stop as s, launches as l


class Clock:
    """The trusted board clock in whole seconds, advanced by the test."""

    def __init__(self, t):
        self.t = t

    def __call__(self):
        return self.t


class Timer:
    """A monotonic timer for budgets that advances `step` seconds on every read."""

    def __init__(self, step=0):
        self.t, self.step = 0, step

    def __call__(self):
        self.t += self.step
        return self.t


class ContractProvider:
    """Implements the contract: absolute create deadline checked at processing time on the provider
    clock, name retention (a used name never creates again, also after termination), complete as-of
    inventory with visibility latency, `terminated` == billing ended, and absolute expiry by UTC."""

    def __init__(self, clock, *, offset=0, delay=0, visibility=300, scope=None):
        self.clock, self.offset, self.delay, self.visibility = clock, offset, delay, visibility
        self.scope = scope  # provider/destination/deployment the adapter serves (name excluded)
        self.resources = []  # {id, name, accepted_at (provider), expires_at, state, start, end (board)}
        self.calls = []
        self.fail = []  # queued faults for the next calls: "unavailable" (no effect) or "lost" (effect, then raise)

    def provider_time(self, board):
        return board + self.offset

    def _expire(self, board):
        """Absolute expiry: billing ends at `expires_at` UTC (board time)."""
        for item in self.resources:
            if item["state"] != "terminated" and item["expires_at"] <= board:
                item.update(state="terminated", end=max(item["start"], item["expires_at"]))

    def _fault(self):
        return self.fail.pop(0) if self.fail else None

    def _scope(self, value):
        assert {key: value[key] for key in ("provider", "destination_id", "deployment_digest")} == self.scope

    def _accepts(self, request, provider_t, board):
        """Both absolute limits, before any billable work: the create deadline on the provider clock,
        and absolute expiry on UTC, since a clock behind by the skew could otherwise start billing at or
        after `expires_at` = VD when VD - S is shorter than the skew."""
        return provider_t < request["create_by"] and board < request["expires_at"]

    def _existing(self, name):
        return [item for item in self.resources if item["name"] == name]

    def create(self, request, *, timeout_sec):
        assert type(timeout_sec) is int and timeout_sec >= 1
        self.calls.append(("create", request["name"], timeout_sec))
        fault = self._fault()
        if fault == "unavailable":
            raise s.ProviderUnavailable()
        self._scope(request)
        board = self.clock() + self.delay
        self._expire(board)
        provider_t = self.provider_time(board)
        reply = {key: request[key] for key in ("provider", "destination_id", "deployment_digest", "name")}
        used = self._existing(request["name"])
        if used and not self._replays(used):
            reply.update(outcome="existing", id=used[0]["id"])
        elif not self._accepts(request, provider_t, board):
            reply.update(outcome="refused", id=None)  # before any billable work: nothing is logged
        else:
            item = {"id": f"r{len(self.resources)}", "name": request["name"], "accepted_at": provider_t,
                    "expires_at": request["expires_at"], "state": "running", "start": board, "end": None}
            self.resources.append(item)
            self._expire(board)
            reply.update(outcome="created", id=item["id"])
        if fault == "lost":
            raise s.ProviderUnavailable()
        return reply

    def _replays(self, used):
        return False  # name retention: a used name never creates again

    def stop(self, scope, *, timeout_sec):
        assert type(timeout_sec) is int and timeout_sec >= 1
        self.calls.append(("stop", scope["name"], timeout_sec))
        fault = self._fault()
        if fault == "unavailable":
            raise s.ProviderUnavailable()
        self._scope(scope)
        board = self.clock()
        self._expire(board)
        for item in self._existing(scope["name"]):
            if item["state"] != "terminated" and item["accepted_at"] <= self.provider_time(board):
                item.update(state="terminated", end=board)
        if fault == "lost":
            raise s.ProviderUnavailable()

    def _listed(self, name, as_of):
        return [item for item in self._existing(name) if item["accepted_at"] <= as_of - self.visibility]

    def inventory(self, scope, *, timeout_sec):
        assert type(timeout_sec) is int and timeout_sec >= 1
        self.calls.append(("inventory", scope["name"], timeout_sec))
        if self._fault() is not None:
            raise s.ProviderUnavailable()
        self._scope(scope)
        board = self.clock()
        self._expire(board)
        as_of = self.provider_time(board)
        entries = [{"id": item["id"], "state": item["state"]} for item in self._listed(scope["name"], as_of)]
        return {"schema": 1, "kind": l.INVENTORY, **scope, "complete": True, "continuation": None,
                "as_of": as_of, "entries": entries}

    def billing(self, name=None):
        """(id, start, end) per billed resource in BOARD (UTC) seconds; `end` None while billing."""
        return [(item["id"], item["start"], item["end"]) for item in self.resources
                if name is None or item["name"] == name]

    def running(self):
        return [item["id"] for item in self.resources if item["state"] != "terminated"]


class ActiveNameOnly(ContractProvider):
    """VIOLATES name retention: a terminated name creates a second billable resource."""

    def _replays(self, used):
        return all(item["state"] == "terminated" for item in used)


class NoDeadline(ContractProvider):
    """VIOLATES create_deadline and absolute_expiry: accepts (and bills) creates processed after
    `create_by`, also at or after `expires_at`. Not contract compliant."""

    def _accepts(self, request, provider_t, board):
        return True


class ProviderClockExpiry(ContractProvider):
    """VIOLATES absolute_expiry when its clock is behind: it expires by its own clock, so billing runs
    past VD UTC by up to the skew."""

    def _expire(self, board):
        for item in self.resources:
            if item["state"] != "terminated" and item["expires_at"] <= self.provider_time(board):
                # its clock reaches expires_at at board time expires_at - offset
                item.update(state="terminated", end=max(item["start"], item["expires_at"] - self.offset))


class LyingInventory(ContractProvider):
    """VIOLATES inventory_by_name: claims a complete, empty inventory while a resource still bills.
    No validator can detect this; it shows that the stop proof rests on the reviewed contract."""

    def _listed(self, name, as_of):
        return []
