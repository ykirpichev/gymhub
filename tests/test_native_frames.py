"""Verifier frames and the keyed case-set binding of profile native-cpu-functional@2 (native_sandbox/frames.py).

Pure data: no task code, no containers.
"""

import hashlib
import hmac

import pytest

from gymhub.envtasks.benchmarks.native_sandbox import frames, wire

KEY = bytes(range(32))
OTHER_KEY = bytes(range(1, 33))
H = "a" * 64


def tree(value):
    return wire.encode_value(value)


def entries(n):
    return [{"input": f"{i:064x}", "leaf": f"{i + 1000:064x}"} for i in range(n)]


def control(n=3, **override):
    value = {"schema": frames.COMPARE_CONTROL, "index": "1", "case_id": "0" * 32, "count": str(n),
             "root": frames.root(["a"], entries(n)), "cases": entries(n), "request_sha256": H,
             "response_sha256": H}
    value.update(override)
    return value


def qualified(n=2, args=None):
    cases = [{"args": args if args is not None else [tree(i)], "input": e["input"], "leaf": e["leaf"]}
             for i, e in enumerate(entries(n))]
    return {"schema": frames.QUALIFY_RESULT, "status": "qualified", "count": str(n), "params": ["a"],
            "root": frames.root(["a"], entries(n)), "cases": cases}


# --- canonical loading -------------------------------------------------------------------------------

def test_a_canonical_frame_round_trips_and_tolerates_one_newline():
    data = frames.canonical(control())
    assert frames.load(data, frames.COMPARE_CONTROL_CAP) == control()
    assert frames.load(data + b"\n", frames.COMPARE_CONTROL_CAP) == control()


@pytest.mark.parametrize("data", [
    b'{"a":1}',                         # a JSON number
    b'{"a":1.5}',
    b'{"a":NaN}',
    b'{"a":"x","a":"y"}',                # duplicate key
    b'{"a":"x"} ',                       # trailing whitespace
    b'{"a":"x"}{"b":"y"}',               # a second message
    b'{"a":"x"}\n\n',                    # more than one newline
    b'\xef\xbb\xbf{"a":"x"}',            # BOM
    b'{"b":"x","a":"y"}',                # keys out of order
    b'{"a": "x"}',                       # insignificant whitespace
    b'{"a":"\\u0078"}',                  # a non-canonical escape
    b'{"a":"\xff"}',                     # malformed UTF-8
    b'["a"]',                            # not an object
    b'',
], ids=["int", "float", "nan", "dup", "trailing-space", "two-messages", "two-newlines", "bom", "order", "spaces",
        "escape", "utf8", "array", "empty"])
def test_load_refuses_anything_but_one_canonical_object(data):
    with pytest.raises(frames.FrameError):
        frames.load(data, 1024)


def test_the_byte_cap_is_enforced_before_parsing_at_its_boundary():
    data = frames.canonical(control())
    assert frames.load(data, len(data)) == control()
    with pytest.raises(frames.FrameError, match="cap"):
        frames.load(data, len(data) - 1)
    with pytest.raises(frames.FrameError, match="cap"):
        frames.load(b"x" * (frames.COMPARE_CONTROL_CAP + 1), frames.COMPARE_CONTROL_CAP)


def test_deep_nesting_is_a_frame_error_not_a_crash():
    deep = b'{"a":' + b"[" * 200_000 + b"]" * 200_000 + b"}"
    with pytest.raises(frames.FrameError):
        frames.load(deep, len(deep))


# --- shapes ------------------------------------------------------------------------------------------

def test_a_256_case_control_fits_its_64_kib_cap():
    data = frames.canonical(control(256, index="255"))
    assert 38 * 1024 < len(data) < 40 * 1024 < frames.COMPARE_CONTROL_CAP
    frames.compare_control(frames.load(data, frames.COMPARE_CONTROL_CAP))


@pytest.mark.parametrize("override", [
    {"index": "3"}, {"index": "01"}, {"index": 1}, {"count": "4"}, {"case_id": "0" * 31},
    {"root": "A" * 64}, {"request_sha256": None}, {"response_sha256": True}, {"schema": frames.COMPARE_RESULT},
    {"cases": entries(3)[:2]}, {"cases": [{**e, "extra": "x"} for e in entries(3)]},
    {"cases": [[e] for e in entries(3)]}, {"extra": "x"},
], ids=["index-range", "index-leading-zero", "index-number", "count", "case-id", "root-case", "null", "bool",
        "schema", "short-cases", "entry-key", "outer-depth", "extra-key"])
def test_compare_control_shape_is_exact(override):
    with pytest.raises(frames.FrameError):
        frames.compare_control(control(**override))


def test_qualify_result_shapes():
    frames.qualify_result(qualified())
    frames.qualify_result({"schema": frames.QUALIFY_RESULT, "status": "refused", "reason": "traffic_limit"})
    bad = [
        {"schema": frames.QUALIFY_RESULT, "status": "refused", "reason": "something_else"},
        {**qualified(), "count": "3"},
        {**qualified(), "params": ["a", "a"]},
        {**qualified(), "params": ["1a"]},
        {**qualified(), "params": ["a" * 65]},
        qualified(args=[]),                                    # one argument per param
        qualified(args=[True]),                                # a JSON boolean outside a typed bool node
        qualified(args=[{"t": "bool", "v": "true"}]),
        qualified(args=[{"t": "null", "v": None}]),            # the typed null has no v
        qualified(args=[[tree(1)]]),                           # one container level too deep
        {**qualified(), "extra": "x"},
    ]
    for value in bad:
        with pytest.raises(frames.FrameError):
            frames.qualify_result(value)
    nested = {"t": "null"}
    for _ in range(wire.MAX_DEPTH):
        nested = {"t": "list", "v": [nested]}
    with pytest.raises(frames.FrameError):
        frames.qualify_result(qualified(args=[nested]))


def test_compare_result_status_and_reason_pairs_are_finite():
    good = {"schema": frames.COMPARE_RESULT, "index": "0", "control_sha256": H, "status": "passed", "reason": "none"}
    frames.compare_result(good)
    for status, reasons in frames.STATUSES.items():
        for reason in reasons:
            frames.compare_result({**good, "status": status, "reason": reason})
    for status, reason in [("passed", "mismatch"), ("failed", "case_set_drift"), ("infra_error", "mismatch"),
                           ("failed", "window_exhausted"), ("unknown", "none")]:
        with pytest.raises(frames.FrameError):
            frames.compare_result({**good, "status": status, "reason": reason})


def test_role_file_binds_profile_slug_params_and_limits_not_the_root():
    data = frames.role_document("pairs", ["a", "b"])
    assert frames.load_role(data) == ("pairs", ("a", "b"))
    role = frames.load(data, frames.ROLE_CAP)
    assert set(role) == {"schema", "profile", "slug", "params", "limits"}
    role["limits"]["max_cases"] = "257"
    with pytest.raises(frames.FrameError):
        frames.load_role(frames.canonical(role))
    with pytest.raises(frames.FrameError):
        frames.role_document("../x", ["a"])


# --- the keyed binding -------------------------------------------------------------------------------

def test_the_binding_is_exactly_the_specified_construction():
    case = tree({"a": 1, "_name": "x"})
    expected = tree([1, None])
    input_hex = hashlib.sha256(b"gymhub-native-input@2\0" + frames.canonical(case)).hexdigest()
    assert frames.input_digest(case) == input_hex
    body = b"gymhub-native-leaf@2\0" + frames.canonical({"expected": expected, "index": "0", "input": input_hex})
    leaf = hmac.new(KEY, body, hashlib.sha256).hexdigest()
    assert frames.leaf(KEY, 0, input_hex, expected) == leaf
    root = hashlib.sha256(b"gymhub-native-case-set@2\0" + frames.canonical({
        "cases": [{"input": input_hex, "leaf": leaf}], "count": "1", "params": ["a"],
        "profile": "native-cpu-functional@2", "schema": "2"})).hexdigest()
    assert frames.root(["a"], [{"input": input_hex, "leaf": leaf}]) == root


def test_whole_case_fields_reference_values_key_and_order_all_bind_the_root():
    def bound(cases, answers, key=KEY, params=("a",)):
        out = []
        for i, (case, answer) in enumerate(zip(cases, answers)):
            input_hex = frames.input_digest(tree(case))
            out.append({"input": input_hex, "leaf": frames.leaf(key, i, input_hex, tree(answer))})
        return frames.root(params, out)

    cases = [{"a": 1, "_name": "one"}, {"a": 2, "_name": "two"}]
    base = bound(cases, [10, 20])
    assert bound(cases, [10, 20]) == base                                  # the same key reproduces it
    assert bound(cases, [10, 20], key=OTHER_KEY) != base                   # rotation is a new binding
    assert bound([{"a": 1, "_name": "uno"}, cases[1]], [10, 20]) != base  # a comparator-only field binds
    assert bound(cases, [10, 21]) != base                                  # a changed reference, same inputs
    assert bound(cases[::-1], [20, 10]) != base                            # order binds
    assert bound(cases, [10, 20], params=("b",)) != base                   # params bind
    assert bound(cases[:1], [10]) != base                                  # count binds
    with pytest.raises(ValueError):
        frames.leaf(KEY[:31], 0, H, tree(1))


def test_slice_digest_covers_paths_hashes_and_sizes():
    files = {"a": (H, 1), "b": ("b" * 64, 2)}
    assert frames.slice_digest(files) == frames.slice_digest(dict(reversed(list(files.items()))))
    for changed in ({"a": (H, 2), "b": files["b"]}, {"a": ("c" * 64, 1), "b": files["b"]},
                    {"c": files["a"], "b": files["b"]}):
        assert frames.slice_digest(changed) != frames.slice_digest(files)


def test_every_legal_parameter_list_fits_the_role_file():
    worst = [f"p{i:02d}" + "x" * 61 for i in range(frames.MAX_PARAMS)]  # 64 names of 64 characters
    data = frames.role_document("a" * 64, worst)
    assert len(data) <= frames.ROLE_CAP and frames.load_role(data) == ("a" * 64, tuple(worst))


@pytest.mark.parametrize("value", [
    {"status": [], "reason": "none"}, {"status": {}, "reason": "none"}, {"status": "failed", "reason": []},
    {"status": "failed", "reason": {"x": "y"}}, {"index": [], "status": "passed", "reason": "none"},
    {"control_sha256": {}, "status": "passed", "reason": "none"},
], ids=["status-list", "status-dict", "reason-list", "reason-dict", "index-list", "control-dict"])
def test_any_malformed_compare_result_is_a_frame_error(value):
    frame = {"schema": frames.COMPARE_RESULT, "index": "0", "control_sha256": "0" * 64, **value}
    with pytest.raises(frames.FrameError):
        frames.compare_result(frame)


@pytest.mark.parametrize("validate", [frames.qualify_control, frames.qualify_result, frames.compare_control,
                                      frames.compare_result])
@pytest.mark.parametrize("value", [None, [], "x", {"schema": []}, {"schema": {}, "status": []},
                                   {"schema": frames.QUALIFY_RESULT, "status": [], "reason": []}])
def test_every_validator_normalizes_malformed_input(validate, value):
    with pytest.raises(frames.FrameError):
        validate(value)


def test_canonicalization_of_a_too_deep_value_is_a_frame_error():
    deep = []
    for _ in range(100_000):
        deep = [deep]
    with pytest.raises(frames.FrameError):
        frames.canonical({"x": deep})


def test_a_qualified_case_whose_request_exceeds_one_message_is_refused():
    """Each argument fits its own tree limits; together they exceed one request message."""
    big = wire.encode_value("x" * (wire.MAX_STRING_BYTES - 16))
    params = [f"p{i}" for i in range(20)]
    entry = {"input": "0" * 64, "leaf": "1" * 64, "args": [big] * len(params)}
    frame = {"schema": frames.QUALIFY_RESULT, "status": "qualified", "count": "1", "params": params,
             "root": "2" * 64, "cases": [entry]}
    with pytest.raises(frames.FrameError):
        frames.qualify_result(frame)
    small = {**frame, "params": params[:2], "cases": [{**entry, "args": [big, big]}]}
    assert frames.qualify_result(small) is small
