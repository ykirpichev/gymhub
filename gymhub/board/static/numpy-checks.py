"""Public practice checks. Executed only inside the scratchpad's sandboxed Python worker."""

import ast
import contextlib
import json
import statistics
import time

import numpy as np


def _dist(x, y):
    return np.array([[sum((a - b) ** 2 for a, b in zip(u, v)) for v in y] for u in x])


def _center(x):
    return np.array([row - row.mean() for row in x])


def _softmax(z):
    exp = np.exp(z - z.max(axis=-1, keepdims=True))
    return exp / exp.sum(axis=-1, keepdims=True)


def _cases(task):
    rng = np.random.default_rng(47)
    rand = rng.standard_normal
    for n, m, d in [(3, 4, 2), (1, 2, 1), (5, 1, 3), (4, 4, 6)]:
        x, y = rand((n, d)), rand((m, d))
        if task == "loss":
            a, b = x[:, :1], x[:, 0] + np.arange(n)
            yield (a, b), (a[:, 0] - b) ** 2
        elif task in ("center", "speed-center"):
            yield (x,), _center(x)
        elif task == "gather":
            labels = rng.integers(d, size=n)
            yield (x, labels), np.array([row[j] for row, j in zip(x, labels)])
        elif task in ("distance", "speed-distance"):
            yield (x, y), _dist(x, y)
        elif task == "image":
            img = rng.integers(0, 256, (n + 2, m + 2), dtype=np.uint8)
            yield (img,), np.array([[img[i:i+3, j:j+3].mean() for j in range(m)] for i in range(n)])
        elif task == "recommend":
            # Include a tie, negative features and a high-scoring item already seen.
            prefs, items = x[0], np.vstack([y, x[0] * 100, y[0]])
            seen = np.zeros(len(items), dtype=bool)
            seen[-2] = True
            if m > 1:
                seen[1] = True
            ids = np.flatnonzero(~seen)
            yield (prefs, items, seen), np.array(sorted(ids, key=lambda i: -items[i].dot(prefs))[:3])
        elif task == "network":
            w, bias = y.T, rand(m) + 1000
            yield (x, w, bias), _softmax(x @ w + bias)
        elif task == "interview":
            if n == m:
                y[:] = y[0]
            yield (x, y), _dist(x, y).argmin(axis=1)
        elif task == "attention":
            # The diagonal is always visible, even for single-token inputs.
            q, k, v = rand((3, n, d))
            z = (q @ k.T) / np.sqrt(d)
            weights = np.array([np.pad(_softmax(row[:i+1]), (0, n-i-1)) for i, row in enumerate(z)])
            yield (q, k, v), weights @ v
        else:
            raise ValueError("Unknown activity")


def _race(task, solve):
    rng = np.random.default_rng(42)
    if task == "speed-distance":
        args = (rng.normal(size=(64, 8)), rng.normal(size=(48, 8)))
        baseline = _dist
    else:
        args = (rng.normal(size=(1024, 32)),)
        baseline = _center
    expected = baseline(*args)
    for array in args:
        array.setflags(write=False)
    trial = np.asarray(solve(*args))
    if trial.shape != expected.shape or not np.allclose(trial, expected):
        raise ValueError("The larger benchmark input gave a different result.")
    # Time batches to span multiple clock ticks on browsers with rounded timers.
    def measure(fn):
        begin = time.perf_counter()
        for i in range(1, 129):
            fn(*args)
            elapsed = time.perf_counter() - begin
            if elapsed >= 0.008:
                break
        return 1000 * elapsed / i

    pairs = [(measure(baseline), measure(solve)) for _ in range(5)]
    base, candidate = [statistics.median(group) for group in zip(*pairs)]
    if min(base, candidate) <= 0:
        raise ValueError("Timer resolution too low. Run again.")
    return dict(base=base, candidate=candidate, speed=base / candidate)


def _check(task, source):
    env = {"np": np}
    tree = ast.parse(source, "<solution>")
    if task.startswith("speed-") and any(isinstance(node, (ast.For, ast.While, ast.comprehension)) for node in ast.walk(tree)):
        return dict(ok=False, message="Replace the Python loop or comprehension with array operations before racing.")
    exec(compile(tree, "<solution>", "exec"), env)
    if not callable(env.get("solve")):
        return dict(ok=False, message="Define the function solve using the starter signature.")
    solve = env["solve"]
    for i, (args, expected) in enumerate(_cases(task), 1):
        sizes = ", ".join(str(a.shape) for a in args)
        actual = np.asarray(solve(*(a.copy() for a in args)))
        prefix = f"Check {i} · input shapes {sizes}. "
        if actual.shape != expected.shape:
            return dict(ok=False, message=prefix + f"Expected shape {expected.shape}, got {actual.shape}.")
        if task in ("recommend", "interview") and actual.dtype.kind not in "iu":
            return dict(ok=False, message=prefix + "Return integer indices.")
        diff = ~np.isclose(actual, expected, atol=1e-7, rtol=1e-5)
        if diff.any():
            index = tuple(map(int, np.argwhere(diff)[0]))
            return dict(ok=False, message=prefix + f"At {index} expected {expected[index]:.5g}, got {actual[index]:.5g}.")
        if i == 1:
            sample = actual.round(4).tolist()
    result = dict(ok=True, message="All four checks passed.", sample=sample)
    if task == "image":
        pixels = np.zeros((13, 13), dtype=np.uint8)
        pixels[2:11, 2:11] = 210
        pixels[4:6, [4, 8]] = 0
        pixels[8, 4:9] = pixels[7, [3, 9]] = 0
        blurred = np.asarray(solve(pixels.copy()))
        expected = np.lib.stride_tricks.sliding_window_view(pixels, (3, 3)).mean((2, 3))
        if blurred.shape != expected.shape or not np.allclose(blurred, expected):
            raise ValueError("Check the window alignment on a larger image.")
        result.update(before=pixels.tolist(), after=blurred.round().tolist())
    if task.startswith("speed-"):
        result.update(_race(task, solve))
    return result


def lab_check(task, source):
    try:
        # Keep learner prints separate from the structured result.
        with contextlib.redirect_stdout(None), contextlib.redirect_stderr(None), np.errstate(all="ignore"):
            result = _check(task, source)
        return json.dumps(result, allow_nan=False)
    except BaseException as error:
        return json.dumps(dict(ok=False, message=f"{type(error).__name__}: {str(error)[:500]}"))
