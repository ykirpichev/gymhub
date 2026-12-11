"""Typed wire codec, version 1, between the trusted verifier and one candidate invocation.

One message per direction: a UTF-8 JSON object, optionally followed by a single newline, then EOF.

    request   {"schema": REQUEST_SCHEMA,  "case_id": <32 hex>, "args": [node, ...]}
    response  {"schema": RESPONSE_SCHEMA, "case_id": <32 hex>, "value": node}

Every value is an explicit typed tree; each node has exactly the fields of its tag:

    {"t": "null"}                       None
    {"t": "bool", "v": true|false}      bool
    {"t": "int", "v": "<decimal>"}      signed 64-bit integer, canonical decimal (no "+", "-0" or leading 0)
    {"t": "float", "v": "<16 hex>"}     finite IEEE-754 binary64 bits, big-endian, lowercase (-0.0 kept)
    {"t": "str", "v": "..."}            at most MAX_STRING_BYTES of UTF-8
    {"t": "list"|"tuple", "v": [node, ...]}
    {"t": "dict", "v": [["key", node], ...]}   ordered pairs; string keys; a repeated key is an error

No JSON number appears anywhere, so no decimal float round trip or integer coercion decides equality.
Duplicate object keys, unknown or missing fields, a wrong schema or case id, trailing bytes, malformed
UTF-8 and every bound below are errors (WireError). Decoding builds only exact built-in types; there
are no constructors, import names, pickles or hooks. Encoding accepts only exact built-in types unless
the caller passes `convert` (the untrusted bridge does, to normalize NumPy values and subclasses).

Standard library only, and no gymhub import: this file is copied into the candidate image.
"""

from __future__ import annotations

import json
import math
import re
import struct

REQUEST_SCHEMA = "gymhub-native-request@1"
RESPONSE_SCHEMA = "gymhub-native-response@1"
MAX_MESSAGE_BYTES = 1 << 20  # one request or one response, trailing newline included
MAX_DEPTH = 32
MAX_NODES = 100_000  # per message
MAX_ITEMS = 10_000  # per list, tuple, dictionary or argument list
MAX_STRING_BYTES = 64 * 1024
INT_MIN, INT_MAX = -(2**63), 2**63 - 1
CASE_ID = re.compile(r"[0-9a-f]{32}\Z")
_INT = re.compile(r"(?:0|-?[1-9][0-9]{0,18})\Z")
_FLOAT = re.compile(r"[0-9a-f]{16}\Z")


class WireError(ValueError):
    """A message or value outside the protocol: malformed, unsupported or over a bound."""


class _Nodes:
    __slots__ = ("count",)

    def __init__(self):
        self.count = 0

    def take(self):
        self.count += 1
        if self.count > MAX_NODES:
            raise WireError("message has too many nodes")


def _string(value):
    try:
        size = len(value.encode("utf-8"))
    except UnicodeEncodeError:
        raise WireError("string is not valid Unicode") from None
    if size > MAX_STRING_BYTES:
        raise WireError("string is too long")
    return value


def _items(value):
    if len(value) > MAX_ITEMS:
        raise WireError("container has too many elements")


def _encode(value, depth, nodes, convert):
    if depth > MAX_DEPTH:
        raise WireError("value is nested too deeply")
    nodes.take()
    if convert is not None:
        value = convert(value)
    kind = type(value)
    if value is None:
        return {"t": "null"}
    if kind is bool:
        return {"t": "bool", "v": value}
    if kind is int:
        if not INT_MIN <= value <= INT_MAX:
            raise WireError("integer is outside signed 64 bits")
        return {"t": "int", "v": str(value)}
    if kind is float:
        if not math.isfinite(value):
            raise WireError("float is not finite")
        return {"t": "float", "v": struct.pack(">d", value).hex()}
    if kind is str:
        return {"t": "str", "v": _string(value)}
    if kind is list or kind is tuple:
        _items(value)
        return {"t": "list" if kind is list else "tuple",
                "v": [_encode(item, depth + 1, nodes, convert) for item in value]}
    if kind is dict:
        _items(value)
        pairs = []
        for key, item in value.items():
            if type(key) is not str:
                raise WireError("dictionary keys must be strings")
            pairs.append([_string(key), _encode(item, depth + 1, nodes, convert)])
        return {"t": "dict", "v": pairs}
    raise WireError("unsupported value type")


def _exact(node, keys):
    if set(node) != set(keys):
        raise WireError("unexpected or missing fields")


def _decode(node, depth, nodes):
    if depth > MAX_DEPTH:
        raise WireError("value is nested too deeply")
    nodes.take()
    if type(node) is not dict:
        raise WireError("a node must be an object")
    tag = node.get("t")
    if tag == "null":
        _exact(node, ("t",))
        return None
    _exact(node, ("t", "v"))
    value = node["v"]
    if tag == "bool":
        if type(value) is not bool:
            raise WireError("bad bool")
        return value
    if tag == "int":
        if type(value) is not str or not _INT.match(value):
            raise WireError("bad int")
        number = int(value)
        if not INT_MIN <= number <= INT_MAX:
            raise WireError("integer is outside signed 64 bits")
        return number
    if tag == "float":
        if type(value) is not str or not _FLOAT.match(value):
            raise WireError("bad float")
        number = struct.unpack(">d", bytes.fromhex(value))[0]
        if not math.isfinite(number):
            raise WireError("float is not finite")
        return number
    if tag == "str":
        if type(value) is not str:
            raise WireError("bad str")
        return _string(value)
    if tag == "list" or tag == "tuple":
        if type(value) is not list:
            raise WireError("bad sequence")
        _items(value)
        items = [_decode(item, depth + 1, nodes) for item in value]
        return items if tag == "list" else tuple(items)
    if tag == "dict":
        if type(value) is not list:
            raise WireError("bad dict")
        _items(value)
        out = {}
        for pair in value:
            if type(pair) is not list or len(pair) != 2 or type(pair[0]) is not str:
                raise WireError("bad dict pair")
            key = _string(pair[0])
            if key in out:
                raise WireError("repeated dictionary key")
            out[key] = _decode(pair[1], depth + 1, nodes)
        return out
    raise WireError("unknown node type")


def encode_value(value, convert=None) -> dict:
    """One value as a typed tree (per-message bounds apply to this value alone)."""
    return _encode(value, 1, _Nodes(), convert)


def decode_value(node) -> object:
    """A typed tree as a new value built only from exact built-in types."""
    return _decode(node, 1, _Nodes())


def _case_id(case_id):
    if type(case_id) is not str or not CASE_ID.match(case_id):
        raise WireError("bad case id")


def _dump(message) -> bytes:
    data = json.dumps(message, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8") + b"\n"
    if len(data) > MAX_MESSAGE_BYTES:
        raise WireError("message is too large")
    return data


def encode_request(case_id, args, convert=None) -> bytes:
    _case_id(case_id)
    if type(args) is not list:
        raise WireError("args must be a list")
    _items(args)
    nodes = _Nodes()
    return _dump({"schema": REQUEST_SCHEMA, "case_id": case_id,
                  "args": [_encode(arg, 1, nodes, convert) for arg in args]})


def encode_response(case_id, value, convert=None) -> bytes:
    _case_id(case_id)
    return _dump({"schema": RESPONSE_SCHEMA, "case_id": case_id, "value": _encode(value, 1, _Nodes(), convert)})


def _no_number(text):
    raise WireError("JSON numbers and constants are not part of the protocol")


def _pairs(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise WireError("duplicate JSON key")
        out[key] = value
    return out


def _load(data, schema, keys) -> dict:
    if type(data) is not bytes:
        raise TypeError("a message is bytes")
    if len(data) > MAX_MESSAGE_BYTES:
        raise WireError("message is too large")
    if data.endswith(b"\n"):
        data = data[:-1]
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise WireError("message is not UTF-8") from None
    if not text or text.strip(" \t\r\n") != text:
        raise WireError("empty message or whitespace around it")
    try:
        message = json.loads(text, object_pairs_hook=_pairs, parse_int=_no_number,
                             parse_float=_no_number, parse_constant=_no_number)
    except WireError:
        raise
    except (ValueError, RecursionError):
        raise WireError("malformed JSON or more than one message") from None
    if type(message) is not dict:
        raise WireError("a message must be an object")
    _exact(message, keys)
    if message["schema"] != schema:
        raise WireError("wrong schema")
    _case_id(message["case_id"])
    return message


def parse_request(data: bytes) -> tuple[str, list]:
    message = _load(data, REQUEST_SCHEMA, ("schema", "case_id", "args"))
    args = message["args"]
    if type(args) is not list:
        raise WireError("args must be a list")
    _items(args)
    nodes = _Nodes()
    return message["case_id"], [_decode(arg, 1, nodes) for arg in args]


def parse_response(data: bytes, case_id: str) -> object:
    """The response's value for the outstanding `case_id`; WireError for anything else."""
    _case_id(case_id)
    message = _load(data, RESPONSE_SCHEMA, ("schema", "case_id", "value"))
    if message["case_id"] != case_id:
        raise WireError("response is for another case")
    return _decode(message["value"], 1, _Nodes())
