"""Host-side correctness check for one add_rms_norm functional case.

Only the trusted harness supplies the case and the pinned native problem. The sole
candidate input is a bounded bytes frame. No executor, timing, or ranking authority.
"""

from __future__ import annotations

import struct
import sys

from .contracts import ContractError

# Fixed profile. No strides, offsets, device handles, or serialization format choices.
SHAPES = ((1, 4), (1, 1), (3, 17), (5, 1000), (64, 1024), (7, 4099), (16, 8192))
HEADER = struct.Struct("<4sII")
MAGIC = b"RMS1"


def frame_size(rows: int, cols: int) -> int:
    """Upper bound for the caller to enforce while reading this particular case."""
    if type(rows) is not int or type(cols) is not int or (rows, cols) not in SHAPES:
        raise ContractError("unsupported add_rms_norm dimensions")
    return HEADER.size + 8 * rows * cols


def matches(problem, case: dict, frame: bytes) -> bool:
    """Use the native reference on CPU. Never include tensor values in a verdict."""
    rows, cols = case["rows"], case["cols"]
    size = frame_size(rows, cols)
    if sys.byteorder != "little":
        raise ContractError("requires a little-endian verifier")
    if type(frame) is not bytes or len(frame) != size or HEADER.unpack_from(frame) != (MAGIC, rows, cols):
        return False
    if (problem.slug != "add_rms_norm" or problem.atol != 1e-4 or problem.rtol != 1e-4
            or [p.name for p in problem.params if p.output] != ["H", "Y"] or case["eps"] != 1e-6):
        raise ContractError("unexpected add_rms_norm profile")

    import torch
    from gpu_gym.runner import _matches

    # Build both expected outputs in trusted memory, separately from candidate bytes.
    dims = (rows, cols)
    for name in ("X", "R", "weight"):
        value = case[name]
        if (not isinstance(value, torch.Tensor) or value.device.type != "cpu" or value.dtype != torch.float32
                or tuple(value.shape) != ((cols,) if name == "weight" else dims) or not value.is_contiguous()):
            raise ContractError("invalid reference tensor")
    with torch.no_grad():
        outputs = torch.frombuffer(bytearray(frame), dtype=torch.float32, offset=HEADER.size).view(2, rows, cols)
        if not torch.isfinite(outputs).all():
            return False
        h, y = (torch.full(dims, float("nan"), dtype=torch.float32, device="cpu") for _ in range(2))
        problem.reference(case["X"], case["R"], case["weight"], h, y, rows, cols, case["eps"])
        if not torch.isfinite(h).all() or not torch.isfinite(y).all():
            raise ContractError("invalid reference output")
        return all(_matches(got, want, problem.atol, problem.rtol) for got, want in zip(outputs, (h, y)))


def matches_suite(problem, cases, stream) -> bool:
    """Check a completed binary capture in pinned case order, one frame at a time.

    The caller owns the trusted cases and a blocking reader for a finite capture.
    Transport failures propagate separately from a candidate's incorrect output.
    """
    if len(cases) != len(SHAPES):
        raise ContractError("incomplete add_rms_norm suite")
    # Validate the whole trusted profile before reading any candidate bytes.
    sizes = []
    for case, shape in zip(cases, SHAPES):
        dims = case["rows"], case["cols"]
        sizes.append(frame_size(*dims))
        if dims != shape:
            raise ContractError("unexpected add_rms_norm case order")

    def read(limit):
        chunk = stream.read(limit)
        if type(chunk) is not bytes or len(chunk) > limit:
            raise OSError("invalid capture reader response")
        return chunk

    for case, size in zip(cases, sizes):
        frame = bytearray()
        while len(frame) < size:
            chunk = read(min(65536, size - len(frame)))
            if not chunk:
                return False
            frame.extend(chunk)
        if not matches(problem, case, bytes(frame)):
            return False
    # Probe once. Never drain an oversized capture or interpret trailing bytes.
    return read(1) == b""
