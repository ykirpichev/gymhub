"""Native CPU functional verifier, profile `native-cpu-functional@1` (docs/design/arena/native-verifier-isolation.md).

The trusted side of a native Python exercise graded as an Arena task. It never imports or executes the
submitted file: every case runs in a fresh sandbox through an `invoke(request) -> Invocation` callable
(native_docker.DockerSandbox), and this module decides the verdict from its own parse and comparison.

    qualify_gym(gym_dir, slug, lang)    load a pinned gymkit exercise and qualify it (trusted task code)
    qualify(problem, starter=...)       qualify a loaded Problem: the whole case set, or QualificationError
    verify(qualified, solution, invoke, budget=...)   -> Verdict (public evidence + private diagnostics)

Qualification refuses, before any attempt exists, what the profile does not support: a custom call hook,
values outside the typed wire codec, more than MAX_CASES cases, a nondeterministic case set or reference,
a reference or comparator failure, or a reference value the codec cannot carry without changing the
comparison. It binds the ordered case set and expected values into `case_set_digest` and keeps them
private (in memory); nothing here publishes a hidden input, expected value, exception text or raw output.

Per case: a new request is built from an independent decoded copy of the case, the candidate answers in
its sandbox, the response is parsed into exact built-in types, and the trusted comparator compares it
with an independent copy of the expected value and of the case. Any exception the comparator raises is
a failed case, with one exception: KeyboardInterrupt. In-process, a comparator raising it cannot be told
apart from an operator or signal interrupting the verifier, so it propagates and the attempt gets no
outcome at all (neither failed nor infra_error); qualification treats it the same way. The first failure
stops the attempt; coverage counts are exact.

`Budget` is an accounting guard on a local monotonic clock, not a qualified deadline or stop evidence:
each case needs its full allowance plus the reserve before it starts, and the clock is checked again after
the invocation and after the comparison. Past the deadline the attempt ends as infra_error
(window_exhausted), never passed. The trusted parser and comparator run in this process with no resource
or time limit of their own; a comparator that never returns is not stopped here.

Not here: an aggregate crash-surviving budget, authenticated stop receipts, a qualified clock, an evidence
writer, confirmation runs, timing and GPU work. Nothing calls this from a route or dispatcher.
"""

from __future__ import annotations

import hashlib
import json
import secrets
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from gymkit.compare import default_compare

from .native_sandbox import wire

PROFILE = "native-cpu-functional@1"
ISOLATION_PROFILE = "linux-container-cpu@1"
MODE = "functional"
DENOMINATOR_RULE = "all-starts@1"
MAX_CASES = 256
MAX_SOLUTION_BYTES = 200_000
MAX_ATTEMPT_BYTES = 16 << 20  # requests plus responses of one attempt
MAX_CASE_DIAGNOSTICS = 64 * 1024
MAX_ATTEMPT_DIAGNOSTICS = 1 << 20
MAX_CASE_WALL_SEC = 30
LIMITS = {
    "max_message_bytes": wire.MAX_MESSAGE_BYTES, "max_attempt_bytes": MAX_ATTEMPT_BYTES,
    "max_depth": wire.MAX_DEPTH, "max_nodes": wire.MAX_NODES, "max_items": wire.MAX_ITEMS,
    "max_string_bytes": wire.MAX_STRING_BYTES, "max_cases": MAX_CASES,
    "max_case_diagnostics": MAX_CASE_DIAGNOSTICS, "max_attempt_diagnostics": MAX_ATTEMPT_DIAGNOSTICS,
}

# Reasons a case stops an attempt. Categories only; never case data or exception text.
FAILED_REASONS = ("unchanged_starter", "time_limit", "memory_limit", "response_limit", "attempt_limit",
                  "no_response", "malformed_response", "mismatch", "comparator_exception")
INFRA_REASONS = ("runtime_unavailable", "parser_fault", "window_exhausted")


class QualificationError(Exception):
    """The task cannot be graded under this profile. Before admission: no attempt and no outcome."""


@dataclass(frozen=True)
class Invocation:
    """What the trusted adapter observed for one case. `started` comes from the runtime (docker inspect),
    never from the candidate; None means the runtime could not say. `response` holds the bytes from the
    response channel, or None when there were none or they overflowed MAX_MESSAGE_BYTES."""
    started: bool | None
    response: bytes | None
    timed_out: bool = False
    response_overflow: bool = False
    oom_killed: bool = False
    diagnostics: bytes = b""
    diagnostics_truncated: bool = False


@dataclass(frozen=True)
class Budget:
    """Per-case wall allowance (the adapter enforces it) and a trusted-overhead reserve inside the
    task's verify_sec. Every case gets the full allowance or the attempt stops (window_exhausted)."""
    verify_sec: float
    case_wall_sec: float
    overhead_sec: float

    def __post_init__(self):
        for name in ("verify_sec", "case_wall_sec", "overhead_sec"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 < value < float("inf"):
                raise ValueError(f"{name} must be a positive number")
        if self.case_wall_sec > MAX_CASE_WALL_SEC:
            raise ValueError(f"case_wall_sec is at most {MAX_CASE_WALL_SEC}")

    def fits(self, cases: int) -> bool:
        return cases * self.case_wall_sec + self.overhead_sec <= self.verify_sec


@dataclass(frozen=True)
class Qualified:
    slug: str
    params: tuple[str, ...]
    cases: tuple[dict, ...] = field(repr=False)  # typed trees of each whole case (private)
    expected: tuple[dict, ...] = field(repr=False)  # typed trees of each reference value (private)
    compare: Callable[[Any, Any, dict], None] = field(repr=False)
    starter: str = field(repr=False)
    case_set_digest: str = ""

    @property
    def count(self) -> int:
        return len(self.cases)


@dataclass(frozen=True)
class Verdict:
    evidence: dict  # bounded, public-safe: status, reward, coverage, stop reason category
    diagnostics: tuple[bytes, ...] = field(default=(), repr=False)  # private, retained per case
    diagnostics_truncated: bool = False


def _refuse(message: str) -> QualificationError:
    return QualificationError(message)


def _comparator(problem) -> Callable[[Any, Any, dict], None]:
    if problem.compare is not None:
        compare = problem.compare
        return lambda got, want, case: compare(got, want, case)
    atol, rtol = problem.atol, problem.rtol
    return lambda got, want, case: default_compare(got, want, atol, rtol)


def _trusted(call, message):
    """Run trusted task code (case generator, reference, comparator) during qualification."""
    try:
        return call()
    except KeyboardInterrupt:
        raise
    except BaseException:
        raise _refuse(message) from None


def _canonical(value) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _case_set(problem, params, compare):
    cases = _trusted(problem.functional_cases, "the case generator failed")
    if type(cases) is not list or not 1 <= len(cases) <= MAX_CASES:
        raise _refuse(f"the profile needs a list of 1..{MAX_CASES} functional cases")
    records, traffic = [], 0
    for case in cases:
        if type(case) is not dict or any(name not in case for name in params):
            raise _refuse("a case is not a dict holding every parameter")
        try:
            case_tree = wire.encode_value(case)
            args = [case[name] for name in params]
            traffic += len(wire.encode_request("0" * 32, args))
        except wire.WireError:
            raise _refuse("a case is outside the typed wire codec") from None
        copy = wire.decode_value(case_tree)  # a separate copy for the reference
        expected = _trusted(lambda: problem.reference(*[copy[name] for name in params]), "the reference failed")
        try:
            expected_tree = wire.encode_value(expected)
            traffic += len(wire.encode_response("0" * 32, expected))
        except wire.WireError:
            raise _refuse("a reference value is outside the typed wire codec") from None
        # The codec must carry the reference's own answer without changing the comparison.
        _trusted(lambda: compare(wire.decode_value(expected_tree), expected, wire.decode_value(case_tree)),
                 "the reference's own value does not pass the comparator after the wire round trip")
        records.append({"case": case_tree, "expected": expected_tree})
    if traffic > MAX_ATTEMPT_BYTES:
        raise _refuse("the reference's requests and responses exceed the attempt bound")
    return records


def qualify(problem, *, starter: str) -> Qualified:
    """Qualify a loaded gymkit Problem (trusted, pinned task code) and its starter text."""
    if getattr(problem, "call", None) is not None:
        raise _refuse("custom call hooks are not supported by this profile")
    params = tuple(problem.params)
    if not params or any(type(name) is not str for name in params):
        raise _refuse("the profile needs named parameters")
    if type(starter) is not str:
        raise _refuse("the starter must be text")
    compare = _comparator(problem)
    first = _case_set(problem, params, compare)
    if _canonical(first) != _canonical(_case_set(problem, params, compare)):
        raise _refuse("the case set or reference is not deterministic")
    digest = "sha256:" + hashlib.sha256(_canonical(
        {"schema": 1, "profile": PROFILE, "params": list(params), "cases": first})).hexdigest()
    return Qualified(slug=problem.slug, params=params, cases=tuple(r["case"] for r in first),
                     expected=tuple(r["expected"] for r in first), compare=compare, starter=starter,
                     case_set_digest=digest)


def qualify_gym(gym_dir: Path | str, slug: str, lang: str) -> Qualified:
    """Load one exercise of a pinned gymkit package (gyms/ at gyms.lock) and qualify it."""
    from gymkit.gym import load_gym

    def load():
        gym = load_gym(Path(gym_dir).resolve())
        if gym.lang(lang).kind != "python":
            raise _refuse("only Python solutions are supported by this profile")
        return gym.load(slug), gym.starter_path(slug, lang).read_text(encoding="utf-8")

    try:
        problem, starter = load()
    except QualificationError:
        raise
    except KeyboardInterrupt:
        raise
    except BaseException:  # gymkit reports an unknown gym or exercise with SystemExit
        raise _refuse("the pinned exercise or its starter cannot be loaded") from None
    return qualify(problem, starter=starter)


def is_starter(solution: bytes, starter: str) -> bool:
    from gymkit.gym import same_code

    try:
        text = solution.decode("utf-8")
    except UnicodeDecodeError:
        return False
    return same_code(text, starter)


def _evidence(qualified: Qualified, status: str, *, attempted: int, passed: int, stop: dict | None) -> dict:
    reward = None if status == "infra_error" else {"numerator": int(status == "passed"), "denominator": 1}
    return {"schema": 1, "kind": "native_functional_verdict", "profile": PROFILE, "mode": MODE,
            "case_set_digest": qualified.case_set_digest, "status": status, "reward": reward,
            "coverage": {"planned": qualified.count, "attempted": attempted, "passed": passed,
                         "unexecuted": qualified.count - attempted},
            "stop": stop}


def verify(qualified: Qualified, solution: bytes, invoke: Callable[[bytes], Invocation], *, budget: Budget,
           clock: Callable[[], float] = time.monotonic) -> Verdict:
    """Grade one accepted solution. `invoke` runs one request in a fresh sandbox holding exactly these
    solution bytes. Exceptions from `invoke` propagate: native_docker.CleanupUncertain means no outcome
    may be recorded; any other is the caller's infrastructure failure."""
    if type(solution) is not bytes or len(solution) > MAX_SOLUTION_BYTES:
        raise ValueError("not an accepted native solution artifact")
    if not budget.fits(qualified.count):
        raise QualificationError("the case allowances and overhead reserve do not fit verify_sec")
    deadline = clock() + budget.verify_sec
    diagnostics: list[bytes] = []
    retained, truncated = 0, False

    def done(status, attempted, passed, index=None, reason=None):
        stop = None if status == "passed" else {"index": index, "reason": reason}
        return Verdict(_evidence(qualified, status, attempted=attempted, passed=passed, stop=stop),
                       tuple(diagnostics), truncated)

    if is_starter(solution, qualified.starter):
        return done("failed", 0, 0, None, "unchanged_starter")
    traffic = 0
    for index, (case_tree, expected_tree) in enumerate(zip(qualified.cases, qualified.expected)):
        if clock() + budget.case_wall_sec + budget.overhead_sec > deadline:
            return done("infra_error", index, index, index, "window_exhausted")
        case = wire.decode_value(case_tree)
        case_id = secrets.token_hex(16)
        request = wire.encode_request(case_id, [case[name] for name in qualified.params])
        traffic += len(request)
        if traffic > MAX_ATTEMPT_BYTES:
            return done("failed", index, index, index, "attempt_limit")
        result = invoke(request)
        keep = result.diagnostics[:min(MAX_CASE_DIAGNOSTICS, MAX_ATTEMPT_DIAGNOSTICS - retained)]
        diagnostics.append(keep)
        retained += len(keep)
        truncated = truncated or result.diagnostics_truncated or len(keep) < len(result.diagnostics)
        attempted = index + 1
        if result.started is not True:
            return done("infra_error", attempted, index, index, "runtime_unavailable")
        if clock() > deadline:
            # The case started with its full allowance and the reserve inside the window, so crossing
            # the deadline here means the adapter or engine overran it: trusted overhead, not a verdict.
            return done("infra_error", attempted, index, index, "window_exhausted")
        if result.timed_out:
            return done("failed", attempted, index, index, "time_limit")
        if result.oom_killed:  # an observed memory-limit violation fails even with a complete answer
            return done("failed", attempted, index, index, "memory_limit")
        if result.response_overflow:
            return done("failed", attempted, index, index, "response_limit")
        if not result.response:
            return done("failed", attempted, index, index, "no_response")
        traffic += len(result.response)
        if traffic > MAX_ATTEMPT_BYTES:
            return done("failed", attempted, index, index, "attempt_limit")
        try:
            got = wire.parse_response(result.response, case_id)
        except wire.WireError:
            return done("failed", attempted, index, index, "malformed_response")
        except Exception:
            return done("infra_error", attempted, index, index, "parser_fault")
        try:
            qualified.compare(got, wire.decode_value(expected_tree), wire.decode_value(case_tree))
        except KeyboardInterrupt:
            raise  # an interruption of the verifier, not a comparison result: no outcome (see module doc)
        except AssertionError:
            failure = "mismatch"
        except BaseException:
            failure = "comparator_exception"
        else:
            failure = None
        if clock() > deadline:  # the trusted comparator overran the window: no verdict from this case
            return done("infra_error", attempted, index, index, "window_exhausted")
        if failure is not None:
            return done("failed", attempted, index, index, failure)
    return done("passed", qualified.count, qualified.count)
