"""The native verifier's typed wire codec (gymhub/envtasks/benchmarks/native_sandbox/wire.py): exact types,
bounds and strict framing. Pure data; nothing here executes a candidate."""

import json
import math
import struct

import pytest

from gymhub.envtasks.benchmarks.native_sandbox import wire

CID = "0123456789abcdef0123456789abcdef"


def response(value_node, case_id=CID, schema=wire.RESPONSE_SCHEMA, **extra) -> bytes:
    message = {"schema": schema, "case_id": case_id, "value": value_node, **extra}
    return json.dumps(message, separators=(",", ":")).encode()


@pytest.mark.parametrize("value", [
    None, True, False, 0, -1, 2**53 + 1, wire.INT_MAX, wire.INT_MIN, 0.1, -0.0, 1e308, 5e-324, "", "é☃",
    [1, [2, (3, None)]], (), ("a",), {"b": 1, "a": [2.5]}, {}, [], {"k": {"k": ()}},
])
def test_round_trip_keeps_exact_types_and_bits(value):
    data = wire.encode_response(CID, value)
    got = wire.parse_response(data, CID)
    assert got == value and repr(got) == repr(value)

    def shape(v):
        if isinstance(v, (list, tuple)):
            return (type(v), [shape(x) for x in v])
        if isinstance(v, dict):
            return (dict, [(k, shape(x)) for k, x in v.items()])
        return (type(v), struct.pack(">d", v) if type(v) is float else v)

    assert shape(got) == shape(value)  # tuple stays tuple, -0.0 keeps its sign, bool is not int


def test_request_round_trip_and_independent_copies():
    args = [3, [[0, 1, 2.0]], 0]
    case_id, got = wire.parse_request(wire.encode_request(CID, args))
    assert case_id == CID and got == args
    got[1][0].append("mutated")
    assert args == [3, [[0, 1, 2.0]], 0]


def test_ints_and_floats_have_one_canonical_form():
    assert wire.encode_value(2**63 - 1) == {"t": "int", "v": "9223372036854775807"}
    assert wire.encode_value(-0.0) == {"t": "float", "v": "8000000000000000"}
    assert wire.encode_value(1.0) == {"t": "float", "v": "3ff0000000000000"}
    for bad in ("-0", "+1", "01", "1.0", " 1", "1e3", "9223372036854775808", "-9223372036854775809", "", "0x1"):
        with pytest.raises(wire.WireError):
            wire.decode_value({"t": "int", "v": bad})
    for bad in ("3FF0000000000000", "3ff000000000000", "3ff00000000000000", "7ff0000000000000",
                "fff0000000000000", "7ff8000000000000", 1.0):
        with pytest.raises(wire.WireError):
            wire.decode_value({"t": "float", "v": bad})


@pytest.mark.parametrize("value", [
    2**63, -(2**63) - 1, math.nan, math.inf, -math.inf, {1: 2}, {(1,): 2}, {1, 2}, frozenset(), b"x", bytearray(b"x"),
    1j, object(), type, len, "\ud800", True.__class__.__mro__,
])
def test_values_outside_the_profile_are_refused(value):
    with pytest.raises(wire.WireError):
        wire.encode_value(value)


def test_subclasses_are_refused_without_a_converter():
    class L(list):
        pass

    class I(int):
        pass

    for value in (L([1]), I(1), [I(2)], {"k": L()}):
        with pytest.raises(wire.WireError):
            wire.encode_value(value)


def test_structure_bounds():
    deep = None
    for _ in range(wire.MAX_DEPTH - 1):
        deep = [deep]
    wire.encode_value(deep)  # exactly MAX_DEPTH levels
    with pytest.raises(wire.WireError):
        wire.encode_value([deep])
    node = {"t": "null"}
    for _ in range(wire.MAX_DEPTH):
        node = {"t": "list", "v": [node]}
    with pytest.raises(wire.WireError):
        wire.decode_value(node)
    wire.encode_value([0] * wire.MAX_ITEMS)
    for big in ([0] * (wire.MAX_ITEMS + 1), tuple(range(wire.MAX_ITEMS + 1)), {str(i): 0 for i in range(wire.MAX_ITEMS + 1)}):
        with pytest.raises(wire.WireError):
            wire.encode_value(big)
    with pytest.raises(wire.WireError):  # nodes are counted across the whole message
        wire.encode_value([[0] * 9_000 for _ in range(12)])
    wire.encode_value("x" * wire.MAX_STRING_BYTES)
    for big in ("x" * (wire.MAX_STRING_BYTES + 1), "é" * (wire.MAX_STRING_BYTES // 2 + 1), {"k" * (wire.MAX_STRING_BYTES + 1): 1}):
        with pytest.raises(wire.WireError):
            wire.encode_value(big)
    with pytest.raises(wire.WireError):  # within each bound, but the message is over 1 MiB
        wire.encode_response(CID, ["x" * 60_000 for _ in range(20)])
    nodes = [{"t": "null"}] * 9_000
    with pytest.raises(wire.WireError):
        wire.decode_value({"t": "list", "v": [{"t": "list", "v": nodes} for _ in range(12)]})


@pytest.mark.parametrize("data", [
    b"",
    b"\n",
    b"{}",
    b"[]",
    b"null",
    b"\xff\xfe",
    response({"t": "null"}) + b"\n\n",
    b" " + response({"t": "null"}),
    response({"t": "null"}) + b" ",
    response({"t": "null"}) + response({"t": "null"}),
    response({"t": "null"})[:-1],
    response({"t": "null"}, case_id="f" * 32),
    response({"t": "null"}, case_id=CID.upper()),
    response({"t": "null"}, schema="gymhub-native-response@2"),
    response({"t": "null"}, schema=wire.REQUEST_SCHEMA),
    response({"t": "null"}, extra=1),
    b'{"schema":"gymhub-native-response@1","case_id":"' + CID.encode() + b'","value":{"t":"null"},"value":{"t":"null"}}',
    b'{"schema":"gymhub-native-response@1","case_id":"' + CID.encode() + b'","value":{"t":"null","t":"null"}}',
    response({"t": "null", "v": None}),
    response({"t": "bool"}),
    response({"t": "bool", "v": 1}),
    response({"t": "int", "v": 1}),
    response({"t": "float", "v": 1.5}),
    response({"t": "str", "v": 5}),
    response({"t": "list", "v": {}}),
    response({"t": "set", "v": []}),
    response({"t": "dict", "v": [["a", {"t": "null"}], ["a", {"t": "null"}]]}),
    response({"t": "dict", "v": [["a"]]}),
    response({"t": "dict", "v": [[1, {"t": "null"}]]}),
    response({"t": "dict", "v": {"a": {"t": "null"}}}),
    response([{"t": "null"}]),
    b'{"schema":"gymhub-native-response@1","case_id":"' + CID.encode() + b'","value":{"t":"int","v":"1"},"n":1}',
    b'{"schema":"gymhub-native-response@1","case_id":"' + CID.encode() + b'","value":NaN}',
    b'{"schema":"gymhub-native-response@1","case_id":"' + CID.encode() + b'","value":{"t":"str","v":"\\ud800"}}',
    b'{"schema":"gymhub-native-response@1","case_id":"' + CID.encode() + b'","value":' + b"[" * 50_000 + b"]" * 50_000 + b"}",
    b"x" * (wire.MAX_MESSAGE_BYTES + 1),
])
def test_malformed_responses_are_wire_errors(data):
    with pytest.raises(wire.WireError):
        wire.parse_response(data, CID)


def test_one_trailing_newline_is_allowed_and_size_counts_it():
    assert wire.parse_response(response({"t": "null"}), CID) is None
    assert wire.parse_response(response({"t": "null"}) + b"\n", CID) is None
    padded = response({"t": "str", "v": "x" * 60_000})
    assert len(padded) < wire.MAX_MESSAGE_BYTES


def test_requests_are_strict_too():
    good = wire.encode_request(CID, [1])
    assert wire.parse_request(good) == (CID, [1])
    for bad in (good.replace(b"request@1", b"request@2"), good + b"{}", good.replace(b'"args":[', b'"args":{"x":[').replace(b"]}", b"]}}"),
                json.dumps({"schema": wire.REQUEST_SCHEMA, "case_id": CID, "args": {}}).encode()):
        with pytest.raises(wire.WireError):
            wire.parse_request(bad)
    with pytest.raises(wire.WireError):
        wire.encode_request("not-hex", [])
    with pytest.raises(wire.WireError):
        wire.encode_request(CID, (1,))
