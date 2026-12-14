"""CPU parity with the pinned native Triton problem. No candidate code or GPU access."""

import struct
from pathlib import Path

import pytest

from gymhub import gymsfetch
from gymhub.envtasks.benchmarks import contracts, native_tensors as tensors

GYMS = Path(__file__).resolve().parents[1] / "gyms"


@pytest.mark.parametrize("shape", [(True, 1), (1.0, 4), (0, 1), (-1, 4), (2, 2), (2**32, 1)])
def test_dimensions_are_fixed_before_reading(shape):
    with pytest.raises(contracts.ContractError):
        tensors.frame_size(*shape)


def test_reject_malformed_bytes_before_importing_tensor_runtime():
    assert max(tensors.frame_size(*shape) for shape in tensors.SHAPES) == 12 + 1024 * 1024
    case = {"rows": 1, "cols": 4}
    valid = struct.pack("<4sII8f", b"RMS1", 1, 4, *range(8))
    for bad in (None, bytearray(valid), b"", valid[:-1], valid + b"x", valid * 2,
                b"RMS2" + valid[4:], struct.pack("<4sII", b"RMS1", 4, 1) + valid[12:]):
        assert tensors.matches(None, case, bad) is False


@pytest.fixture
def problem(monkeypatch):
    pytest.importorskip("torch")
    if gymsfetch.state(GYMS) != gymsfetch.pinned()["ref"]:
        pytest.skip("requires pinned native gyms")
    from gpu_gym import inputs
    from gpu_gym.catalog import load_problem

    monkeypatch.setattr(inputs, "DEVICE", "cpu")
    return load_problem(GYMS / "triton" / "problems" / "add_rms_norm")


def _encode(case):
    return (struct.pack("<4sII", b"RMS1", case["rows"], case["cols"])
            + case["H"].numpy().tobytes() + case["Y"].numpy().tobytes())


def test_all_native_cases_both_outputs_and_no_trust_in_case_output_buffers(problem):
    cases = problem.functional_cases()
    assert tuple((case["rows"], case["cols"]) for case in cases) == tensors.SHAPES
    for case in cases:
        problem.reference(*(case[p.name] for p in problem.params))
        good = _encode(case)
        assert len(good) == tensors.frame_size(case["rows"], case["cols"])
        for name in ("H", "Y"):
            tensor = case[name].view(-1)
            original = tensor[-1].item()
            tensor[-1] = original + 1
            assert not tensors.matches(problem, case, _encode(case))
            tensor[-1] = original
        case["H"].fill_(float("nan"))
        case["Y"].zero_()
        assert tensors.matches(problem, case, good)


def test_finite_and_tolerance_rules_and_bad_reference_shape(problem):
    case = problem.functional_cases()[0]
    problem.reference(*(case[p.name] for p in problem.params))
    case["H"][0, 0] += 1e-5
    assert tensors.matches(problem, case, _encode(case))
    for value in (float("nan"), float("inf"), -float("inf")):
        case["Y"][0, 0] = value
        assert not tensors.matches(problem, case, _encode(case))
    with pytest.raises(contracts.ContractError):
        tensors.matches(problem, {**case, "weight": case["weight"].double()}, _encode(case))


class Capture:
    def __init__(self, data, chunk_size=65536):
        self.data = data
        self.pos = 0
        self.chunk_size = chunk_size

    def read(self, limit):
        assert 0 < limit <= 65536
        chunk = self.data[self.pos:self.pos + min(limit, self.chunk_size)]
        self.pos += len(chunk)
        return chunk


def test_suite_reads_one_bounded_frame_at_a_time(problem):
    cases = problem.functional_cases()
    for case in cases:
        problem.reference(*(case[p.name] for p in problem.params))
    frames = [_encode(case) for case in cases]
    valid = b"".join(frames)
    fragmented = Capture(valid, chunk_size=997)
    assert tensors.matches_suite(problem, cases, fragmented)
    assert fragmented.pos == len(valid)
    for invalid in (b"", valid[:-1], valid[:-len(frames[-1])], frames[1] + valid,
                    frames[0] + valid, valid + b"x"):
        assert not tensors.matches_suite(problem, cases, Capture(invalid))
    extra = Capture(valid + valid)
    assert not tensors.matches_suite(problem, cases, extra)
    assert extra.pos == len(valid) + 1
    # Alter a single tensor in the final case while retaining its valid header.
    cases[-1]["Y"][-1, -1] += 1
    wrong = b"".join(frames[:-1]) + _encode(cases[-1])
    assert not tensors.matches_suite(problem, cases, Capture(wrong))


def test_invalid_trusted_suite_never_reads_capture():
    cases = [{"rows": m, "cols": n} for m, n in tensors.SHAPES]
    for bad in ([], cases[:-1], list(reversed(cases)), cases[:-1] + cases[:1],
                [{"rows": True, "cols": 4}] + cases[1:]):
        with pytest.raises(contracts.ContractError):
            tensors.matches_suite(None, bad, None)


@pytest.mark.parametrize("bad", [None, "text", bytearray(), b"x" * 45])
def test_invalid_capture_reader_is_an_operational_error(bad):
    class Broken:
        def read(self, limit):
            return bad

    cases = [{"rows": m, "cols": n} for m, n in tensors.SHAPES]
    with pytest.raises(OSError):
        tensors.matches_suite(None, cases, Broken())
