"""Verifier frames and the keyed case-set binding of profile `native-cpu-functional@2`.

docs/design/arena/native-verifier-isolation.md, "Amendment: bounded verifier execution". Shared by the host
supervisor (native_bounded.py) and the verifier worker (worker.py, inside the verifier image). Standard
library and wire.py only; no gymhub import: this file is copied into the verifier image.

    C(x)        canonical(x): UTF-8 JSON, keys sorted by code point, no insignificant whitespace
    T(v)        wire.encode_value(v), the @1 typed tree
    input_i   = H("gymhub-native-input@2" 0x00 || C(T(case_i)))
    leaf_i    = HMAC-SHA-256(K, "gymhub-native-leaf@2" 0x00 || C({expected, index, input}))
    root      = H("gymhub-native-case-set@2" 0x00 || C({cases, count, params, profile, schema}))

Every frame is exactly C(x) of one JSON object (one trailing newline tolerated), under its byte cap. `load`
refuses malformed UTF-8, a BOM, duplicate keys, JSON numbers, non-canonical bytes and trailing data; the
shape validators refuse JSON null and booleans anywhere except as the `v` of a typed bool node (the
embedded typed trees are decoded by wire.decode_value, which enforces that and the @1 tree limits).
"""

from __future__ import annotations

import hashlib
import hmac
import json
import re

if __package__:
    from . import wire
else:  # copied into the verifier image next to wire.py and imported by worker.py
    import wire

PROFILE = "native-cpu-functional@2"
QUALIFY_CONTROL = "gymhub-native-qualify-control@2"
QUALIFY_RESULT = "gymhub-native-qualify-result@2"
COMPARE_CONTROL = "gymhub-native-compare-control@2"
COMPARE_RESULT = "gymhub-native-compare-result@2"
ROLE = "gymhub-native-role@2"

KIB, MIB = 1 << 10, 1 << 20
QUALIFY_CONTROL_CAP = 1 * KIB
QUALIFY_RESULT_CAP = 16 * MIB + 128 * KIB
COMPARE_CONTROL_CAP = 64 * KIB
COMPARE_RESULT_CAP = 1 * KIB
ROLE_CAP = 8 * KIB  # the worst legal role file (64 params of 64 characters) is under 5 KiB
MAX_CASES = 256
MAX_PARAMS = 64
MAX_ATTEMPT_BYTES = 16 * MIB  # candidate requests plus responses of one attempt
KEY_BYTES = 32

PARAM = re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,63}\Z")
SLUG = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}\Z")
HEX64 = re.compile(r"[0-9a-f]{64}\Z")
DEC = re.compile(r"(?:0|[1-9][0-9]{0,9})\Z")

REFUSED = ("call_hook", "case_shape", "case_count", "unsupported_value", "nondeterministic", "generator_fault",
           "reference_fault", "self_check_failed", "traffic_limit")
FAILED = ("no_response", "malformed_response", "mismatch", "comparator_exception")
WORKER_INFRA = ("verifier_protocol", "case_set_drift", "reference_fault", "parser_fault")
STATUSES = {"passed": ("none",), "failed": FAILED, "infra_error": WORKER_INFRA}
# Fixed profile data bound into role.json (and so into the slice digest); the worker refuses a mismatch.
ROLE_LIMITS = {
    "max_message_bytes": wire.MAX_MESSAGE_BYTES, "max_depth": wire.MAX_DEPTH, "max_nodes": wire.MAX_NODES,
    "max_items": wire.MAX_ITEMS, "max_string_bytes": wire.MAX_STRING_BYTES, "max_cases": MAX_CASES,
    "max_params": MAX_PARAMS, "max_attempt_bytes": MAX_ATTEMPT_BYTES,
    "qualify_control_cap": QUALIFY_CONTROL_CAP, "qualify_result_cap": QUALIFY_RESULT_CAP,
    "compare_control_cap": COMPARE_CONTROL_CAP, "compare_result_cap": COMPARE_RESULT_CAP,
}


class FrameError(ValueError):
    """A frame outside its exact shape, cap or canonical form."""


def canonical(value) -> bytes:
    """C(x). Raises FrameError for anything JSON or UTF-8 cannot carry exactly."""
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                          allow_nan=False).encode("utf-8")
    except (TypeError, ValueError, UnicodeError, RecursionError):
        raise FrameError("value has no canonical form") from None


def _normalized(validate):
    """Every malformed input to a shape validator ends as FrameError, whatever Python raised on it."""
    def checked(value):
        try:
            return validate(value)
        except FrameError:
            raise
        except (TypeError, ValueError, KeyError, AttributeError, IndexError, RecursionError, wire.WireError):
            raise FrameError("malformed frame") from None
    checked.__name__, checked.__doc__ = validate.__name__, validate.__doc__
    return checked


def _no_number(text):
    raise FrameError("JSON numbers are not part of a frame")


def _pairs(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise FrameError("duplicate JSON key")
        out[key] = value
    return out


def load(data: bytes, cap: int) -> dict:
    """One canonical JSON object of at most `cap` bytes (one trailing newline tolerated)."""
    if type(data) is not bytes:
        raise FrameError("a frame is bytes")
    if len(data) > cap:
        raise FrameError("frame over its cap")
    body = data[:-1] if data.endswith(b"\n") else data
    if body.startswith(b"\xef\xbb\xbf"):
        raise FrameError("byte order mark")
    try:
        text = body.decode("utf-8")
        value = json.loads(text, object_pairs_hook=_pairs, parse_int=_no_number, parse_float=_no_number,
                           parse_constant=_no_number)
    except FrameError:
        raise
    except (UnicodeDecodeError, ValueError, RecursionError):
        raise FrameError("malformed frame") from None
    if type(value) is not dict:
        raise FrameError("a frame is one object")
    if canonical(value) != body:
        raise FrameError("frame is not canonical")
    return value


# --- the case-set binding --------------------------------------------------------------------------

def _h(tag: bytes, value) -> str:
    return hashlib.sha256(tag + b"\0" + canonical(value)).hexdigest()


def input_digest(case_tree: dict) -> str:
    return _h(b"gymhub-native-input@2", case_tree)


def leaf(key: bytes, index: int, input_hex: str, expected_tree: dict) -> str:
    if type(key) is not bytes or len(key) != KEY_BYTES:
        raise ValueError("the case-set key is 32 bytes")
    body = b"gymhub-native-leaf@2\0" + canonical({"expected": expected_tree, "index": str(index), "input": input_hex})
    return hmac.new(key, body, hashlib.sha256).hexdigest()


def root(params, entries) -> str:
    """entries: [{"input": hex, "leaf": hex}, ...] in generator order."""
    return _h(b"gymhub-native-case-set@2", {
        "cases": [{"input": e["input"], "leaf": e["leaf"]} for e in entries], "count": str(len(entries)),
        "params": list(params), "profile": PROFILE, "schema": "2"})


def slice_digest(files: dict) -> str:
    """files: {relative path: (sha256 hex, size)}."""
    return _h(b"gymhub-native-slice@2", {"files": [
        {"path": path, "sha256": files[path][0], "size": str(files[path][1])} for path in sorted(files)]})


def role_document(slug: str, params) -> bytes:
    check_params(params)
    if type(slug) is not str or not SLUG.match(slug):
        raise FrameError("bad exercise slug")
    return canonical({"schema": ROLE, "profile": PROFILE, "slug": slug, "params": list(params),
                      "limits": {k: str(v) for k, v in ROLE_LIMITS.items()}})


@_normalized
def load_role(data: bytes) -> tuple[str, tuple[str, ...]]:
    role = load(data, ROLE_CAP)
    _exact(role, ("schema", "profile", "slug", "params", "limits"))
    if (role["schema"] != ROLE or role["profile"] != PROFILE or type(role["slug"]) is not str
            or not SLUG.match(role["slug"]) or role["limits"] != {k: str(v) for k, v in ROLE_LIMITS.items()}):
        raise FrameError("role file is not this profile's")
    return role["slug"], check_params(role["params"])


# --- shapes ----------------------------------------------------------------------------------------

def _exact(value, keys) -> None:
    if type(value) is not dict or set(value) != set(keys):
        raise FrameError("unexpected or missing fields")


def _dec(value, low: int, high: int) -> int:
    if type(value) is not str or not DEC.match(value) or not low <= int(value) <= high:
        raise FrameError("bad decimal")
    return int(value)


def _hex(value) -> str:
    if type(value) is not str or not HEX64.match(value):
        raise FrameError("bad digest")
    return value


def check_params(params) -> tuple[str, ...]:
    if (type(params) not in (list, tuple) or not 1 <= len(params) <= MAX_PARAMS
            or any(type(p) is not str or not PARAM.match(p) for p in params) or len(set(params)) != len(params)):
        raise FrameError("bad parameter list")
    return tuple(params)


def _entries(cases, count: int, extra=()) -> list:
    if type(cases) is not list or len(cases) != count or count > MAX_CASES:
        raise FrameError("bad case list")
    for entry in cases:
        _exact(entry, ("input", "leaf", *extra))
        _hex(entry["input"])
        _hex(entry["leaf"])
    return cases


@_normalized
def qualify_control(value: dict) -> None:
    _exact(value, ("schema", "profile"))
    if value["schema"] != QUALIFY_CONTROL or value["profile"] != PROFILE:
        raise FrameError("wrong qualify control")


@_normalized
def qualify_result(value: dict) -> dict:
    """The validated result; for `qualified`, every argument tree is decoded (as a check) under @1 limits
    and each case's whole request must fit one wire message (the per-request aggregate bound)."""
    if type(value) is not dict or value.get("schema") != QUALIFY_RESULT:
        raise FrameError("wrong qualify result")
    if value.get("status") == "refused":
        _exact(value, ("schema", "status", "reason"))
        if type(value["reason"]) is not str or value["reason"] not in REFUSED:
            raise FrameError("unknown refusal")
        return value
    _exact(value, ("schema", "status", "count", "params", "root", "cases"))
    if value["status"] != "qualified":
        raise FrameError("unknown qualify status")
    count = _dec(value["count"], 1, MAX_CASES)
    params = check_params(value["params"])
    _hex(value["root"])
    for entry in _entries(value["cases"], count, ("args",)):
        args = entry["args"]
        if type(args) is not list or len(args) != len(params):
            raise FrameError("bad argument list")
        try:
            wire.encode_request("0" * 32, [wire.decode_value(node) for node in args])
        except wire.WireError:
            raise FrameError("bad argument tree or request over one message") from None
    return value


@_normalized
def compare_control(value: dict) -> dict:
    _exact(value, ("schema", "index", "case_id", "count", "root", "cases", "request_sha256", "response_sha256"))
    if value["schema"] != COMPARE_CONTROL:
        raise FrameError("wrong compare control")
    count = _dec(value["count"], 1, MAX_CASES)
    _dec(value["index"], 0, count - 1)
    if type(value["case_id"]) is not str or not wire.CASE_ID.match(value["case_id"]):
        raise FrameError("bad case id")
    _hex(value["root"])
    _hex(value["request_sha256"])
    _hex(value["response_sha256"])
    _entries(value["cases"], count)
    return value


@_normalized
def compare_result(value: dict) -> dict:
    _exact(value, ("schema", "index", "control_sha256", "status", "reason"))
    if value["schema"] != COMPARE_RESULT:
        raise FrameError("wrong compare result")
    _dec(value["index"], 0, MAX_CASES - 1)
    _hex(value["control_sha256"])
    status, reason = value["status"], value["reason"]
    if type(status) is not str or type(reason) is not str or status not in STATUSES or reason not in STATUSES[status]:
        raise FrameError("unknown compare status or reason")
    return value
