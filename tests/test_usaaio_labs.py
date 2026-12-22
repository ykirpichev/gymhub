"""Plausible wrong answers to the USAAIO Round 1 challenge labs must fail, each for its own reason."""

import pytest

from gymhub import courses, packages
from gymkit import gym as gyms
from gymkit.runner import run_functional

np = pytest.importorskip("numpy")


@pytest.fixture(scope="module")
def labs(tmp_path_factory):
    [course] = courses.courses(only=["usaaio-round-1"])
    root = tmp_path_factory.mktemp("round") / "gym"
    packages.unpack(courses._pack(course), root)
    return gyms.load_gym(root)


def grade(labs, slug, source, tmp_path, capsys, problem=None):
    path = tmp_path / "solution.py"
    path.write_text(source)
    ok = run_functional(labs, problem or labs.load(slug), "python", record=False, path=path)
    return ok, capsys.readouterr().out


def editorial(labs, slug):
    return next((labs.root / "problems" / slug / "solution").glob("*.py")).read_text()


# (lab, [(text in the course solution, what a learner might write instead)], text the failure must show)
EDITS = [
    ("rank_budget", [("(s**2)[::-1]", "s[::-1]"), ("(s**2).sum()", "s.sum()"), ("np.sqrt(lost / total)", "lost / total")], "FAIL"),
    ("rank_budget", [("np.sqrt(lost / total)", "lost / total")], "FAIL"),
    ("nudge_classifier", [("sum(abs(p) for p in w)", "sum(p * p for p in w) ** 0.5")], "FAIL"),
    ("word_analogy", [("    scores[[i, j, k]] = -np.inf\n", "")], "FAIL"),
    ("word_analogy", [("    V = V / np.sqrt((V**2).sum(axis=1, keepdims=True))\n", "")], "FAIL"),
    ("no_loop_gradient", [("P[np.arange(len(P)), labels] -= 1", "for i, c in enumerate(labels):\n        P[i, c] -= 1")], "loops"),
    ("no_loop_gradient", [("import numpy as np\n", "import numpy as np\nimport torch\n")], "import only NumPy"),
    ("no_loop_gradient", [(" - Z.max(axis=1, keepdims=True)", "")], "huge scores"),
    ("no_loop_gradient", [("X.T @ P / len(P)", "X.T @ P")], "FAIL"),
    ("break_kmeans", [("100", "9")], "need 50"),
    ("knn_contest", [("gap**2", "1")], "macro F1"),
    ("knn_contest", [("(X - mu) / sd, (T - mu) / sd", "X, T")], "macro F1"),
    ("fix_training_loop", [("[w, b]", "[w]")], "FAIL"),
    ("fix_training_loop", [("range(epochs)", "range(1, epochs)")], "FAIL"),
    ("fix_training_loop", [(".squeeze(1)", "")], "FAIL"),
    ("fix_training_loop", [("        optimizer.zero_grad()\n", "")], "FAIL"),
    ("tiny_autograd", [("g[i] += up * right\n            g[j] += up * left", "g[i] = up * right\n            g[j] = up * left")], "FAIL"),
    ("tiny_autograd", [("(v[i] > 0)", "(v[i] >= 0)")], "gate at zero"),
    ("tiny_autograd", [("import math\n", "import math\nimport torch\n")], "no autograd library"),
    ("ring_network", [("[10] * 4 + [-1] * 4", "[1] * 4 + [-1] * 4")], "should output"),
    ("moons_from_scratch", [("3000", "3")], "accuracy"),
    ("moons_from_scratch", [("n, m = len(X), 16", "n, m = len(X), 32")], "1 to 16"),
    ("moons_from_scratch", [("np.maximum(z, 0)", "z"), (" * (z > 0)", "")], "accuracy"),
    ("symbol_filter", [("else -1", "else 0")], "should stay silent"),
    ("shifted_shapes", [("torch.nn.Conv2d(1, 8, 3)", "torch.nn.Conv2d(1, 8, (10, 16))")], "accuracy"),
    # Contest-speed tasks: the usual mistake must hit a test.
    ("remove_direction", [("(a @ a)", "np.sqrt(a @ a)")], "FAIL"),
    ("update_beliefs", [("math.exp(v - top)", "math.exp(v)")], "division by zero"),
    ("correlation_matrix", [("np.divide(Z, length, out=np.zeros_like(Z), where=length > 0)", "Z / length")], "FAIL"),
    ("rolling_zscore", [("max(w) == min(w)", "var == 0")], "FAIL"),
    ("rolling_zscore", [("len(xs) + 1", "len(xs)")], "FAIL"),
    ("average_ranks", [("(start + 1 + end) / 2", "start + 1")], "FAIL"),
    ("latest_reading", [("key=lambda r: r[0]", "key=lambda r: tuple(r)")], "FAIL"),
    ("latest_reading", [("bisect_right", "bisect_left")], "FAIL"),
    ("hinge_step", [(" < 1:", " <= 1:")], "FAIL"),
    ("hinge_step", [(" < 1:", " < 0:")], "FAIL"),
    ("kmeans_round", [("if mine else c)", "if mine else [0] * len(c))")], "FAIL"),
    ("auc_ties", [("neg / 2", "0")], "FAIL"),
    ("bilinear_scores", [("((x @ W) * y).sum(1)", "(x @ W @ y.T).sum(1)")], "FAIL"),
    ("segment_softmax", [("(s - top[g])", "(s - s.max())")], "FAIL"),
    ("masked_prefix_mean", [("m.cumsum(1)", "torch.ones_like(m).cumsum(1)")], "FAIL"),
    ("swish_backward", [(" + v * s * (1 - s)", "")], "FAIL"),
    ("swish_backward", [("if v >= 0:", "if True:")], "FAIL"),
    ("residual_backward", [("                v += w * v\n", "")], "FAIL"),
    ("stable_cross_entropy", [("top = max(row)", "top = 0")], "FAIL"),
    ("edge_strength", [("(image[r + 1][c] - image[r - 1][c]) ** 2", "0")], "FAIL"),
    ("max_unpool", [("[(r, c), (r, c + 1), (r + 1, c), (r + 1, c + 1)]", "[(r + 1, c + 1), (r + 1, c), (r, c + 1), (r, c)]")], "FAIL"),
    ("channel_conv", [("[b + sum(w * row", "[sum(b + w * row")], "FAIL"),
    ("pool_statistics", [("(v + (m - mean) ** 2)", "v")], "FAIL"),
    ("pool_statistics", [("(n * m).sum(axis=0) / n.sum()", "m.mean(axis=0)")], "FAIL"),
    ("masked_blocks", [("(h // size, size, w // size, size)", "(h // size, w // size, size, size)"), ("(1, 3)", "(2, 3)")], "FAIL"),
    ("masked_blocks", [("np.maximum(count, 1)", "size ** 2")], "FAIL"),
    ("pick_temperature", [("F.cross_entropy(z / t, y)", "-(z / t).softmax(1)[range(len(y)), y].log().mean()")], "FAIL"),
    ("pick_temperature", [("range(len(losses))", "reversed(range(len(losses)))")], "FAIL"),
]


@pytest.mark.parametrize("slug, edits, reason", EDITS, ids=[f"{e[0]}-{i}" for i, e in enumerate(EDITS)])
def test_wrong_solutions_fail(labs, tmp_path, capsys, slug, edits, reason):
    source = editorial(labs, slug)
    if "torch" in source:
        pytest.importorskip("torch")
    for old, new in edits:
        assert old in source, old
        source = source.replace(old, new)
    ok, out = grade(labs, slug, source, tmp_path, capsys)
    assert not ok and reason in out, out


FORWARD_PATHS = """
import math
def solve(values, ops):
    n = len(values)
    v = list(values)
    for op, *at in ops:
        a = [v[i] for i in at]
        v.append(sum(a) if op == "add" else a[0] * a[1] if op == "mul" else max(0, a[0]) if op == "relu" else math.tanh(a[0]))
    g = [0.0] * len(v)
    def walk(k, up):
        g[k] += up
        if k < n:
            return
        op, *at = ops[k - n]
        if op == "add":
            walk(at[0], up); walk(at[1], up)
        elif op == "mul":
            walk(at[0], up * v[at[1]]); walk(at[1], up * v[at[0]])
        else:
            walk(at[0], up * ((v[at[0]] > 0) if op == "relu" else 1 - v[k] ** 2))
    walk(len(v) - 1, 1.0)
    return [v[-1], g[:n]]
"""


def test_autograd_must_visit_each_node_once(labs, tmp_path, capsys, monkeypatch):
    problem = labs.load("tiny_autograd")
    monkeypatch.setattr(problem.call.__globals__["_limited"], "__defaults__", (1,))  # 10 s for learners
    ok, out = grade(labs, "tiny_autograd", FORWARD_PATHS, tmp_path, capsys, problem)
    assert not ok and "a trillion paths" in out and "visit each node once" in out


def test_two_layer_ring_with_eleven_units_also_passes(labs, tmp_path, capsys):
    """The hints lead to this network first: a detector for each square, then "outer and not inner"."""
    source = """
def solve(cx, cy, inner, outer):
    W, b = [], []
    for half in (outer, inner):
        W += [[1, 0], [-1, 0], [0, 1], [0, -1]]
        b += [half - cx, half + cx, half - cy, half + cy]
    squares = [[[1] * 4 + [0] * 4, [0] * 4 + [1] * 4], [-3.5, -3.5]]
    return [[W, b], squares, [[[1, -1]], [-0.5]]]
"""
    ok, out = grade(labs, "ring_network", source, tmp_path, capsys)
    assert ok, out
