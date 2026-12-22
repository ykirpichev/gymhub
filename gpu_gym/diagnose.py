"""What a wrong output looks like: one or two lines that point a learner at the likely kind of bug.

Everything here is a guess from the values alone, so the wording says what was seen first and what often
causes it second. The checks run from the most specific to the least, and say nothing when none fits.
"""

import torch


def unwritten(got: torch.Tensor) -> torch.Tensor:
    """Elements that still hold the runner's poison (runner._poison): NaN, or an integer type's largest value."""
    if got.is_floating_point():
        return torch.isnan(got)
    return got == torch.iinfo(got.dtype).max


def _close(got: torch.Tensor, want: torch.Tensor, atol: float, rtol: float) -> torch.Tensor:
    if not want.is_floating_point():
        return got == want
    return torch.isclose(got.float(), want.float(), atol=atol, rtol=rtol)


def _tail_start(bad: torch.Tensor) -> int | None:
    """The first index of `bad` when it is exactly one run that reaches the end (and not everything), else None."""
    first = int(bad.nonzero()[0])
    return first if first > 0 and bool(bad[first:].all()) else None


def output_hint(got: torch.Tensor, want: torch.Tensor, atol: float, rtol: float) -> str | None:
    """A likely cause for one wrong output, or None."""
    got, want = got.detach().cpu(), want.detach().cpu()
    flat, target = got.flatten(), want.flatten()
    count = flat.numel()
    bad = ~_close(flat, target, atol, rtol)
    wrong = int(bad.sum())
    if not wrong:
        return None

    empty = unwritten(flat) & bad
    missing = int(empty.sum())
    if missing == count:
        if not flat.is_floating_point():
            return ("No element was written. Is the kernel launched with at least one block, and does its bounds "
                    "check let threads through?")
        return ("Every value is NaN, and outputs hold NaN before your call. Either nothing was written, or the kernel "
                "adds to an output that was never set to 0.")
    if missing:
        start = _tail_start(empty)
        if start is not None:
            return (f"The last {count - start} of {count} values were never written. Round the number of blocks up: "
                    "(N + threads - 1) / threads.")
        kind = "are NaN" if flat.is_floating_point() else "were never written"
        return (f"{missing} of {count} values {kind}. Outputs start out that way, so check that every thread writes "
                "its element, and that you do not add to an output that was never set to 0.")

    if got.dim() == 2 and count > 1:
        rows, cols = got.shape
        if min(rows, cols) > 1 and bool(_close(flat.reshape(cols, rows).T, want, atol, rtol).all()):
            return "The values are right but the output is transposed: check which index is multiplied by the row length."
    if count > 1 and bool(_close(flat.sort().values, target.sort().values, atol, rtol).all()):
        return "All the right values are there, in the wrong places: check the index you write to."

    if flat.is_floating_point():
        ratio = _constant_ratio(flat.double(), target.double(), atol, rtol)
        if ratio is not None:
            return f"Every value is {ratio:.4g} times the expected one: look for a scale that is missing or applied twice."

    if got.dim() == 2:
        edge = _edge(bad.reshape(got.shape))
        if edge:
            return edge
    start = _tail_start(bad)
    if start is not None and start % 32 == 0:
        return (f"The first {start} values are right and all later ones are wrong. That is where a new warp, block or "
                "tile begins: check how blockIdx enters the index, and what is left over from the previous step.")
    return None


def _constant_ratio(got: torch.Tensor, want: torch.Tensor, atol: float, rtol: float) -> float | None:
    """r when got == r * want everywhere, for an r clearly different from 1 and 0."""
    big = want.abs() > max(atol * 10, 1e-12)
    if int(big.sum()) < 3 or not bool(torch.isfinite(got).all()):
        return None
    ratio = float((got[big] / want[big]).median())
    if abs(ratio) < 1e-3 or abs(ratio - 1) < 0.01:
        return None
    return ratio if bool(torch.isclose(got, ratio * want, atol=atol * max(1.0, abs(ratio)), rtol=max(rtol, 1e-5)).all()) else None


def _edge(bad: torch.Tensor) -> str | None:
    """Wrong values only in the last rows or the last columns of a matrix that is larger than one tile."""
    for name, lines in (("rows", bad.any(dim=1)), ("columns", bad.any(dim=0))):
        start, size = int(lines.nonzero()[0]), lines.numel()
        if size > 16 and 0 < size - start < 64 and start >= size // 2:
            return (f"Only the last {size - start} of {size} {name} have wrong values: check the tile at the edge, where part "
                    "of it lies outside the matrix.")
    return None


REPEATS_DIFFER = ("A second run on the same input gave a different answer, so the result depends on timing. Look for a "
                  "missing __syncthreads(), shared memory that is read before it is written, or a plain += on an "
                  "address that several threads update.")
INPUT_CHANGED = "Your kernel changed its input {name}. Inputs are read-only: write to the outputs or to a buffer of your own."
