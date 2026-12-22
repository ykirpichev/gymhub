"""Rerun three FlashAttention claims on a CPU with NumPy.

    python flash_claim.py --claim output
    python flash_claim.py --claim output --merge average
    python flash_claim.py --claim memory
    python flash_claim.py --claim speed

Paper: Dao et al., FlashAttention, https://arxiv.org/abs/2205.14135
Every number printed here is measured by this program. It never estimates GPU results.
"""

import argparse
import hashlib
import math
import os
import platform
import statistics
import sys
import time
import tracemalloc

import numpy as np

HEAD_DIM = 64
TILE = 128
TOLERANCE = 1e-5
MARGIN = 1.1  # a smaller difference between two timings counts as noise
CLAIMS = ("output", "memory", "speed")
MERGES = {
    "correct": "Algorithm 1",
    "average": "average the tile outputs",
    "no_rescale": "forget to rescale when the maximum changes",
    "skip_last": "leave out the last tile",
}
SCORES = {"random": "random scores", "equal": "every score equal"}


def dense(q, k, v):
    """Standard attention for one head. It stores the full table of scores."""
    scores = q @ k.T
    scores /= math.sqrt(q.shape[1])
    scores -= scores.max(axis=1, keepdims=True)
    weights = np.exp(scores)
    weights /= weights.sum(axis=1, keepdims=True)
    return weights @ v


def tiled(q, k, v, merge="correct", tile=TILE):
    """Algorithm 1: key tiles outside, query tiles inside, three running results per query."""
    n = len(q)
    scale = math.sqrt(q.shape[1])
    out = np.zeros((n, v.shape[1]), q.dtype)
    m = np.full((n, 1), -np.inf, q.dtype)  # largest score so far
    l = np.zeros((n, 1), q.dtype)          # sum of exp(score - m) so far
    starts = range(0, len(k), tile)
    if merge == "skip_last":
        starts = starts[:-1]
    for count, j in enumerate(starts):
        for i in range(0, n, tile):
            rows = slice(i, i + tile)
            scores = q[rows] @ k[j:j + tile].T / scale
            tile_m = scores.max(axis=1, keepdims=True)
            weights = np.exp(scores - tile_m)
            tile_l = weights.sum(axis=1, keepdims=True)
            new_m = np.maximum(m[rows], tile_m)
            old = l[rows] * np.exp(m[rows] - new_m)
            new = np.exp(tile_m - new_m)  # multiplies the tile's weights
            if merge == "no_rescale":
                old, new = l[rows], np.ones_like(new)
            new_l = old + new * tile_l
            if merge == "average":
                out[rows] = (out[rows] * count + weights @ v[j:j + tile] / tile_l) / (count + 1)
            else:
                out[rows] = (old * out[rows] + new * (weights @ v[j:j + tile])) / new_l
            m[rows], l[rows] = new_m, new_l
    return out


def inputs(n, scores="random", seed=0, dtype=np.float32):
    rng = np.random.default_rng(seed)
    q, k, v = (rng.standard_normal((n, HEAD_DIM)).astype(dtype) for _ in range(3))
    if scores == "equal":
        q[:] = 0
    return q, k, v


def check_output(n, merge, scores, seed):
    q, k, v = inputs(n, scores, seed)
    reference = dense(*(x.astype(np.float64) for x in (q, k, v)))

    def error(result):
        return float(np.abs(result - reference).max())

    def show(x):
        return f"{x:.2f}" if x >= 0.01 else f"{x:.1e}"

    rounding = error(dense(q, k, v))
    errors = {name: error(tiled(q, k, v, name)) for name in MERGES}
    faults = [name for name in MERGES if name != "correct"]
    missed = [name for name in faults if errors[name] <= TOLERANCE]
    match = errors[merge] <= TOLERANCE
    rows = [
        ["Largest error, tiled float32", show(errors[merge])],
        ["Largest error, dense float32", show(rounding)],
        ["Allowed error", f"{TOLERANCE:.0e}"],
        ["Faulty merges this input exposes", f"{len(faults) - len(missed)} of {len(faults)}"],
    ]
    if scores == "equal" and merge == "average" and n % TILE:
        explanation = (f"The last tile has only {n % TILE} tokens. With equal scores, each token should have the same "
                       f"weight. Averaging tile outputs gives that short tile as much influence as a full tile of {TILE}. ")
    else:
        explanation = "This merge doesn’t compute attention. "
    if not match:
        verdict = ["caught" if merge != "correct" else "differs", "The outputs differ",
                   explanation + ("The mistake is in the code we changed, so it says nothing against the paper."
                    if merge != "correct" else "Algorithm 1 should pass, so check the code and the inputs before blaming the paper.")]
    elif missed:
        hint = "Try random scores."
        if merge == "average" and scores == "equal" and n % TILE == 0:
            hint = "Equal scores and equal tile sizes give every tile the same mass. Try 300 tokens to shorten the final tile."
        verdict = ["inconclusive", "The outputs match, but this input is too easy",
                   "Wrong merges pass here too: " + "; ".join(MERGES[name] for name in missed)
                   + ". A match on this input can’t show that the merge is right. " + hint]
    else:
        verdict = ["agrees", "The outputs match, up to rounding",
                   "The same input exposes every faulty merge we tried. This checks the arithmetic on one input. "
                   "The proof of Theorem 1 covers all inputs."]
    return rows, verdict


def peak_bytes(function, q, k, v):
    """Largest amount of memory in use during the call, without inputs and output."""
    tracemalloc.start()
    try:
        out = function(q, k, v)
        return tracemalloc.get_traced_memory()[1] - out.nbytes
    finally:
        tracemalloc.stop()


def check_memory(n, seed):
    sizes = [n // 2, n, 2 * n]
    peaks = []
    for size in sizes:
        q, k, v = inputs(size, seed=seed)
        peaks.append((peak_bytes(dense, q, k, v), peak_bytes(tiled, q, k, v)))
    rows = [[f"{size:,} tokens", f"dense {a / 2**20:.2f} MiB · tiled {b / 2**20:.2f} MiB"]
            for size, (a, b) in zip(sizes, peaks)]
    dense_growth, tiled_growth = (peaks[2][i] / peaks[1][i] for i in (0, 1))
    rows.append(["Last doubling", f"dense ×{dense_growth:.1f} · tiled ×{tiled_growth:.1f}"])
    if dense_growth < 3:
        verdict = ["inconclusive", "This run can’t separate the two",
                   "The dense version should need about four times the memory after a doubling, and here it didn’t. Use more tokens."]
    elif tiled_growth <= 2.2:
        verdict = ["agrees", "Extra memory stays at or below linear growth",
                   "Doubling the tokens multiplies the dense table by about four. The tiled version keeps two numbers per query "
                   "and one tile of scores. This counts NumPy arrays, not GPU memory."]
    else:
        verdict = ["differs", "The tiled version grew faster than expected",
                   "Theorem 1 allows it to double at most. Check for an array that grows with every pair of tokens."]
    return rows, verdict


def clock_step():
    start = now = time.perf_counter()
    while now == start:
        now = time.perf_counter()
    return now - start


def check_speed(n, seed, warmup=2, repeats=9):
    q, k, v = inputs(n, seed=seed)
    # A fast implementation computing a different answer is not a speedup.
    reference = dense(q, k, v)
    candidate = tiled(q, k, v)
    error = float(np.abs(reference - candidate).max()) if reference.shape == candidate.shape else math.inf
    if not math.isfinite(error) or error > TOLERANCE:
        return ([["Largest absolute difference", f"{error:.2g}"], ["Allowed error", f"{TOLERANCE:.0e}"]],
                ["inconclusive", "Timing skipped because the outputs differ",
                 "Check the dense and tiled outputs on this input before comparing their speed."], {})
    del reference, candidate
    times = {dense: [], tiled: []}
    for turn in range(warmup + repeats):
        for function, taken in times.items():
            start = time.perf_counter()
            function(q, k, v)
            if turn >= warmup:
                taken.append((time.perf_counter() - start) * 1000)
    (a1, a, a3), (b1, b, b3) = (statistics.quantiles(taken, n=4) for taken in times.values())
    rows = [
        ["Dense, median", f"{a:.1f} ms (middle half {a1:.1f}–{a3:.1f})"],
        ["Tiled, median", f"{b:.1f} ms (middle half {b1:.1f}–{b3:.1f})"],
        ["Dense time ÷ tiled time", f"{a / b:.2f}" if b else "too fast to time"],
        ["Repeats", f"{repeats} each, after {warmup} warm-up runs"],
        ["Output check", f"Maximum difference {error:.2g} ≤ {TOLERANCE:.0e}"],
    ]
    limit = "The result can flip on another computer or a busy one. The paper’s 5.7× is for an A100, and this run can’t confirm or refute it."
    if min(a, b) < 20 * clock_step() * 1000:
        verdict = ["inconclusive", "Too fast for this clock", "Use more tokens. " + limit]
    elif b3 < a1 and a > MARGIN * b:
        verdict = ["agrees", "Tiling is faster here too",
                   "Small tiles can stay in the CPU’s cache, which is the same idea on other hardware. " + limit]
    elif a3 < b1 and b > MARGIN * a:
        verdict = ["differs", "Tiling is slower here",
                   "That doesn’t contradict the paper. Tiling adds arithmetic and, in this program, a Python loop. It pays off when reading "
                   "the full table from main memory costs more than that. " + limit]
    else:
        verdict = ["inconclusive", "The timings are too close to call",
                   "The two sets of runs overlap or differ by less than 10%, which could be noise. " + limit]
    return rows, verdict, {"Dense": times[dense], "Tiled": times[tiled]}


def hardware():
    if sys.platform == "emscripten":
        return "CPU, through WebAssembly in a browser (the model is hidden)"
    name = platform.processor() or platform.machine()
    try:
        with open("/proc/cpuinfo", encoding="utf-8") as info:
            name = next((line.split(":", 1)[1].strip() for line in info if line.startswith("model name")), name)
    except OSError:
        pass
    return f"CPU, {name}, {os.cpu_count()} logical cores"


# claim: (kind, what the paper says, source, page, differences from the paper's setup)
PAPER = {
    "output": ("Algorithm check", "Algorithm 1 returns softmax(QKᵀ)V, the same result as standard attention.", "Theorem 1", 5, [
        ["Attention", "Multi-head, on a GPU", "One head, forward pass only"],
        ["Tile size", "Set by the GPU’s on-chip memory", f"{TILE} × {TILE} tokens"],
    ]),
    "memory": ("Algorithm check", "Algorithm 1 needs O(N) memory beyond its inputs and output.", "Theorem 1", 5, [
        ["Memory", "Counted in the proof", "Peak size of NumPy arrays"],
        ["Tile size", "Set by the GPU’s on-chip memory", f"{TILE} × {TILE} tokens, for every length"],
    ]),
    "speed": ("Adapted experiment", "Attention on GPT-2 medium takes 7.3 ms instead of 41.7 ms.", "Figure 2", 6, [
        ["Hardware", "One A100 GPU", None],
        ["Work", "Forward and backward pass", "Forward pass only"],
        ["Size", "1,024 tokens, 16 heads, batch of 64", None],
        ["Baseline", "Standard attention on the GPU", "Standard attention in NumPy"],
        ["Number type", "Not stated for this figure", "float32"],
    ]),
}


def run(claim="output", merge="correct", scores="random", n=1024, seed=0, revision=""):
    """Run one experiment and return a report that a page or a terminal can show."""
    if claim not in CLAIMS or merge not in MERGES or scores not in SCORES:
        raise ValueError("unknown claim, merge or scores")
    if not 256 <= n <= 4096:
        raise ValueError("n must be between 256 and 4096")
    kind, statement, source, page, setup = PAPER[claim]
    command = f"python flash_claim.py --claim {claim}"
    trials_ms = {}
    if claim == "output":
        rows, verdict = check_output(n, merge, scores, seed)
        command += f" --merge {merge} --scores {scores}"
    elif claim == "memory":
        rows, verdict = check_memory(n, seed)
    else:
        rows, verdict, trials_ms = check_speed(n, seed)
    here = {"Hardware": hardware(), "Size": f"{n:,} tokens, 1 head, batch of 1"}
    return {
        "claim": claim, "kind": kind, "statement": statement, "source": source, "page": page,
        "rows": rows, "verdict": verdict, "trials_ms": trials_ms,
        "differences": [[what, paper, mine or here[what]] for what, paper, mine in setup],
        "environment": [
            ["Program", "flash_claim.py " + revision],
            ["Hardware", here["Hardware"]],
            ["Software", f"Python {platform.python_version()}, NumPy {np.__version__}"],
            ["Input", f"{f'{n // 2:,} to {2 * n:,}' if claim == 'memory' else f'{n:,}'} tokens, head size {HEAD_DIM}, float32, "
                      + (f"{SCORES[scores]}, " if claim == "output" else "") + f"seed {seed}"],
            ["Tile", f"{TILE} × {TILE} tokens"],
            ["Merge", MERGES[merge if claim == "output" else "correct"]],
            ["Baseline", "Dense NumPy attention in float64" if claim == "output" else "Dense NumPy attention in float32"],
            ["GPU", "Not measured"],
        ],
        "command": command + f" --n {n} --seed {seed}",
    }


def revision(program):
    """Identify the exact program that produced a report."""
    return hashlib.sha256(program.encode()).hexdigest()[:12]


def as_text(report):
    """The recipe to share. It has no names, paths or host names."""
    _, title, why = report["verdict"]
    lines = [f"FlashAttention (arXiv 2205.14135), {report['source']}, p. {report['page']}",
             f"Claim: {report['statement']}", f"Test: {report['kind']}", "", f"Result: {title}", why, ""]
    lines += [f"- {label}: {value}" for label, value in report["rows"]]
    if report["trials_ms"]:
        lines += ["", "Individual CPU timings in milliseconds, excluding warm-up runs"]
        lines += [f"- {name}: " + ", ".join(f"{t:.6g}" for t in times)
                  for name, times in report["trials_ms"].items()]
    lines += ["", "Setup"] + [f"- {label}: {value}" for label, value in report["environment"]]
    lines += ["", "Differences from the paper"] + [
        f"- {what}: {paper} → {mine}" for what, paper, mine in report["differences"]]
    return "\n".join(lines + ["", "Rerun: " + report["command"]])


def main():
    parser = argparse.ArgumentParser(description="Rerun a FlashAttention claim on a CPU.")
    parser.add_argument("--claim", choices=CLAIMS, default="output")
    parser.add_argument("--merge", choices=MERGES, default="correct", help="output claim only: pick a faulty merge")
    parser.add_argument("--scores", choices=SCORES, default="random", help="output claim only")
    parser.add_argument("--n", type=int, default=1024, help="tokens, 256 to 4096")
    parser.add_argument("--seed", type=int, default=0)
    options = vars(parser.parse_args())
    with open(__file__, encoding="utf-8") as source:
        print(as_text(run(**options, revision=revision(source.read()))))


if __name__ == "__main__":
    main()
