"""Verifier worker, profile `native-cpu-functional@2`: one operation per short-lived verifier container. TRUSTED.

    python3 -I -B worker.py qualify
    python3 -I -B worker.py compare <index> <root>

Fixed read-only mounts, chosen by the supervisor's role configuration, never by task data:
    /grader                    the private grader slice: role.json, case_set.key, gym.json,
                               problems/<slug>/problem.py (+ reviewed dependency files)
    /control/control.json      the operation's control frame
    /request/request.json      compare: the exact candidate request bytes
    /response/response.bin     compare: the raw candidate response bytes (never seen parsed by the host)

Before any task code is imported, the worker reserves the container's stdout as its frame channel (a
duplicate descriptor) and points fd 1 at fd 2, so prints and OS-level writes from the grader land in the
diagnostics stream, which the supervisor drains and discards. It also replaces the SIGINT and SIGTERM
handlers with an immediate exit and no frame. KeyboardInterrupt therefore never comes from a signal here:
one raised by the comparator is an ordinary comparator exception (a failed case), one raised by the case
generator or the reference is `reference_fault`.

The `index` and `root` arguments are supervisor-controlled and bind the operation independently of the
control file. The worker writes exactly one canonical frame (frames.py) and exits 0; on an internal error
it exits without a frame and the supervisor records `verifier_unavailable`. Expected values, leaves and
the key never leave this process except as HMAC leaves in the qualify frame.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import signal
import sys
from pathlib import Path

if __package__:
    from . import frames, wire
else:  # copied into the verifier image next to wire.py and frames.py, run under -I
    _HERE = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, _HERE)
    import frames
    import wire
    sys.path.remove(_HERE)

GRADER = Path("/grader")
CONTROL = Path("/control/control.json")
REQUEST = Path("/request/request.json")
RESPONSE = Path("/response/response.bin")
EXIT_NO_FRAME = 3
EXIT_SIGNAL = 70
MAX_GYM_JSON = 1 << 20
# gym.json keys that could select a location; the worker reads only `runtime` and refuses these.
PATH_KEYS = frozenset({"root", "path", "paths", "problems", "problems_dir", "module", "modules", "entry",
                       "entrypoint", "grader", "graders", "pythonpath", "python_path", "sys_path", "include"})
TOO_LARGE = "message is too large"  # wire.WireError text for a message over 1 MiB


class Refusal(Exception):
    """qualify: the case set cannot be graded under this profile (a REFUSED reason)."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


class Stop(Exception):
    """compare: the case ends with (status, reason) before a comparison verdict."""

    def __init__(self, status: str, reason: str):
        super().__init__(reason)
        self.status, self.reason = status, reason


def _read(path: Path, cap: int) -> bytes:
    """At most `cap` bytes of one regular file opened without following a final symlink; FrameError
    when it is larger."""
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    try:
        chunks, total = [], 0
        while chunk := os.read(fd, 65536):
            total += len(chunk)
            if total > cap:
                raise frames.FrameError("input over its cap")
            chunks.append(chunk)
        return b"".join(chunks)
    finally:
        os.close(fd)


class Task:
    """The grader slice, loaded once: role, key, gym.json policy and the exercise's Problem."""

    def __init__(self, grader: Path):
        self.slug, self.params = frames.load_role(_read(grader / "role.json", frames.ROLE_CAP))
        self.key = _read(grader / "case_set.key", frames.KEY_BYTES)
        if len(self.key) != frames.KEY_BYTES:
            raise frames.FrameError("bad case-set key")
        gym = json.loads(_read(grader / "gym.json", MAX_GYM_JSON), object_pairs_hook=frames._pairs)
        if type(gym) is not dict or gym.get("runtime", "gymkit") != "gymkit" or PATH_KEYS & set(gym):
            raise frames.FrameError("gym.json is not a plain gymkit manifest")
        self.directory = grader / "problems" / self.slug
        self.problem = None

    def load(self):
        """Import problem.py from its fixed path and build the Problem (trusted task code)."""
        sys.path.insert(0, str(self.directory))  # reviewed dependency files only (the slice is checked)
        spec = importlib.util.spec_from_file_location("gymhub_native_task", self.directory / "problem.py")
        module = importlib.util.module_from_spec(spec)
        sys.modules["gymhub_native_task"] = module
        spec.loader.exec_module(module)
        self.problem = module.build()
        return self.problem

    def compare_function(self):
        problem = self.problem
        if problem.compare is not None:
            return problem.compare
        from gymkit.compare import default_compare
        atol, rtol = problem.atol, problem.rtol
        return lambda got, want, case: default_compare(got, want, atol, rtol)


def _check_problem(task: Task, mismatch: Exception, hook: Exception) -> None:
    """The built Problem must be the role's exercise with the role's (caller-frozen) parameters and no
    custom call hook."""
    problem = task.problem
    try:
        same = problem.slug == task.slug and list(problem.params) == list(task.params)
        has_hook = problem.call is not None
    except BaseException:
        raise mismatch from None
    if not same:
        raise mismatch
    if has_hook:
        raise hook


def _cases(task: Task, fault: Exception, shape: Exception, count: Exception) -> list:
    try:
        cases = task.problem.functional_cases()
    except BaseException:  # KeyboardInterrupt too: signals never raise it here
        raise fault from None
    if type(cases) is not list or not 1 <= len(cases) <= frames.MAX_CASES:
        raise count
    for case in cases:
        if type(case) is not dict or any(name not in case for name in task.params):
            raise shape
    return cases


def _reference(task: Task, case_tree: dict, fault: Exception):
    copy = wire.decode_value(case_tree)  # an independent copy for the reference
    try:
        return task.problem.reference(*[copy[name] for name in task.params])
    except BaseException:
        raise fault from None


# --- qualify ---------------------------------------------------------------------------------------

def _case_set(task: Task) -> list[dict]:
    cases = _cases(task, Refusal("generator_fault"), Refusal("case_shape"), Refusal("case_count"))
    compare = task.compare_function()
    records, used = [], 0
    for index, case in enumerate(cases):
        try:
            case_tree = wire.encode_value(case)
            args = [wire.encode_value(case[name]) for name in task.params]
        except wire.WireError:
            raise Refusal("unsupported_value") from None
        try:
            request = len(wire.encode_request("0" * 32, [case[name] for name in task.params]))
        except wire.WireError as exc:
            raise Refusal("traffic_limit" if str(exc) == TOO_LARGE else "unsupported_value") from None
        expected = _reference(task, case_tree, Refusal("reference_fault"))
        try:
            expected_tree = wire.encode_value(expected)
        except wire.WireError:
            raise Refusal("unsupported_value") from None
        try:
            response = len(wire.encode_response("0" * 32, expected))
        except wire.WireError as exc:
            raise Refusal("traffic_limit" if str(exc) == TOO_LARGE else "unsupported_value") from None
        try:  # the codec must carry the reference's own answer without changing the comparison
            compare(wire.decode_value(expected_tree), expected, wire.decode_value(case_tree))
        except BaseException:
            raise Refusal("self_check_failed") from None
        # Dispatch reservation along the correct path: every request plus a full 1 MiB response must fit.
        if used + request + wire.MAX_MESSAGE_BYTES > frames.MAX_ATTEMPT_BYTES:
            raise Refusal("traffic_limit")
        used += request + response
        input_hex = frames.input_digest(case_tree)
        records.append({"args": args, "input": input_hex, "case": case_tree, "expected": expected_tree,
                        "leaf": frames.leaf(task.key, index, input_hex, expected_tree)})
    return records


def qualify(grader: Path, control: bytes) -> dict:
    frames.qualify_control(frames.load(control, frames.QUALIFY_CONTROL_CAP))
    task = Task(grader)
    try:
        task.load()
    except BaseException:
        return {"schema": frames.QUALIFY_RESULT, "status": "refused", "reason": "generator_fault"}
    try:
        _check_problem(task, Refusal("case_shape"), Refusal("call_hook"))
        first = _case_set(task)
        if frames.canonical(first) != frames.canonical(_case_set(task)):
            raise Refusal("nondeterministic")
    except Refusal as refusal:
        return {"schema": frames.QUALIFY_RESULT, "status": "refused", "reason": refusal.reason}
    entries = [{"args": r["args"], "input": r["input"], "leaf": r["leaf"]} for r in first]
    result = {"schema": frames.QUALIFY_RESULT, "status": "qualified", "count": str(len(first)),
              "params": list(task.params), "root": frames.root(task.params, entries), "cases": entries}
    if len(frames.canonical(result)) > frames.QUALIFY_RESULT_CAP:
        return {"schema": frames.QUALIFY_RESULT, "status": "refused", "reason": "traffic_limit"}
    return result


# --- compare ---------------------------------------------------------------------------------------

def _compare(grader: Path, index: int, frozen_root: str, control_bytes: bytes, request: bytes,
             response: bytes) -> tuple[str, str]:
    protocol, drift = Stop("infra_error", "verifier_protocol"), Stop("infra_error", "case_set_drift")
    fault = Stop("infra_error", "reference_fault")
    task = Task(grader)  # the slice's role, key and gym.json; a bad slice ends without a frame
    # 1. The control alone: its shape, the separately bound root and index, and its own root (no task code yet).
    try:
        control = frames.compare_control(frames.load(control_bytes, frames.COMPARE_CONTROL_CAP))
    except frames.FrameError:
        raise protocol from None
    if (control["root"] != frozen_root or int(control["index"]) != index
            or frames.root(task.params, control["cases"]) != control["root"]):
        raise protocol
    try:
        task.load()
    except BaseException:
        raise fault from None
    _check_problem(task, drift, drift)
    # Fresh inputs for every case, against the control's frozen inputs.
    cases = _cases(task, fault, drift, drift)
    if len(cases) != len(control["cases"]):
        raise drift
    trees = []
    for j, case in enumerate(cases):
        try:
            tree = wire.encode_value(case)
        except wire.WireError:
            raise drift from None
        if frames.input_digest(tree) != control["cases"][j]["input"]:
            raise drift
        trees.append(tree)
    case_tree = trees[index]
    # 2. The request: exactly the bytes wire.encode_request makes from this case for this case id.
    try:
        expected_request = wire.encode_request(control["case_id"], [cases[index][n] for n in task.params])
    except wire.WireError:
        raise drift from None
    if hashlib.sha256(request).hexdigest() != control["request_sha256"] or request != expected_request:
        raise protocol
    # 3. This case's expected value and leaf, and the root from fresh inputs, this fresh leaf and the
    # frozen leaves of the other cases (not re-executed here).
    expected = _reference(task, case_tree, fault)
    try:
        expected_tree = wire.encode_value(expected)
    except wire.WireError:
        raise drift from None
    fresh = [{"input": frames.input_digest(t), "leaf": control["cases"][j]["leaf"]} for j, t in enumerate(trees)]
    fresh[index]["leaf"] = frames.leaf(task.key, index, fresh[index]["input"], expected_tree)
    if frames.root(task.params, fresh) != control["root"]:
        raise drift
    # 4. The candidate's raw bytes: hash, @1 parse, then the trusted comparator on independent copies.
    if hashlib.sha256(response).hexdigest() != control["response_sha256"]:
        raise protocol
    if not response:
        return "failed", "no_response"
    try:
        got = wire.parse_response(response, control["case_id"])
    except wire.WireError:
        return "failed", "malformed_response"
    except BaseException:
        return "infra_error", "parser_fault"
    compare = task.compare_function()
    try:
        compare(got, wire.decode_value(expected_tree), wire.decode_value(case_tree))
    except AssertionError:
        return "failed", "mismatch"
    except BaseException:  # KeyboardInterrupt included: a code-raised exception, never a signal here
        return "failed", "comparator_exception"
    return "passed", "none"


def compare(grader: Path, index: int, frozen_root: str, control: bytes, request: bytes, response: bytes) -> dict:
    try:
        status, reason = _compare(grader, index, frozen_root, control, request, response)
    except Stop as stop:
        status, reason = stop.status, stop.reason
    return {"schema": frames.COMPARE_RESULT, "index": str(index),
            "control_sha256": hashlib.sha256(control).hexdigest(), "status": status, "reason": reason}


# --- the container entry point ---------------------------------------------------------------------

def _exit_on_signal(signum, frame):
    os._exit(EXIT_SIGNAL)


def _reserve_frame_channel() -> int:
    channel = os.dup(1)  # non-inheritable: programs the grader executes do not get it
    os.dup2(2, 1)
    return channel


def main(argv: list[str]) -> None:
    channel = _reserve_frame_channel()
    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, _exit_on_signal)
    try:
        op = argv[1] if len(argv) > 1 else ""
        if op == "qualify" and len(argv) == 2:
            result = qualify(GRADER, _read(CONTROL, frames.QUALIFY_CONTROL_CAP))
        elif (op == "compare" and len(argv) == 4 and frames.DEC.match(argv[2])
              and int(argv[2]) < frames.MAX_CASES and frames.HEX64.match(argv[3])):
            try:
                control = _read(CONTROL, frames.COMPARE_CONTROL_CAP)
                request = _read(REQUEST, wire.MAX_MESSAGE_BYTES)
                response = _read(RESPONSE, wire.MAX_MESSAGE_BYTES)
            except frames.FrameError:
                result = {"schema": frames.COMPARE_RESULT, "index": argv[2], "control_sha256": "0" * 64,
                          "status": "infra_error", "reason": "verifier_protocol"}
            else:
                result = compare(GRADER, int(argv[2]), argv[3], control, request, response)
        else:
            os._exit(EXIT_NO_FRAME)
        data = frames.canonical(result)
    except BaseException:
        os._exit(EXIT_NO_FRAME)
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.flush()
        except Exception:
            pass
    view = memoryview(data)
    while view:
        view = view[os.write(channel, view):]
    os.close(channel)
    os._exit(0)


if __name__ == "__main__":
    main(sys.argv)
