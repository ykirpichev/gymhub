"""Plausible wrong answers to the USAAIO Round 2 labs must fail, each for its own reason."""

import pytest

from gymhub import courses, packages
from gymkit import gym as gyms
from tests.test_usaaio_labs import editorial, grade

np = pytest.importorskip("numpy")


@pytest.fixture(scope="module")
def labs(tmp_path_factory):
    [course] = courses.courses(only=["usaaio-round-2"])
    root = tmp_path_factory.mktemp("round") / "gym"
    packages.unpack(courses._pack(course), root)
    return gyms.load_gym(root)


# (lab, [(text in the course solution, what a learner might write instead)], text the failure must show)
EDITS = [
    ("honest_cv", [("np.isin(groups, held_out)", "np.arange(len(y)) % len(folds) == folds.index(held_out)")], "leak-free"),
    ("honest_cv", [("X[train].mean(axis=0), X[train].std(axis=0)", "X.mean(axis=0), X.std(axis=0)")], "leak-free"),
    ("loo_kernel", [("(C @ y) / np.diag(C)", "lam * (C @ y)")], "FAIL"),  # the error on the training points
    ("tangled_curves", [("range(3000)", "range(1)")], "need at most"),
    ("tangled_curves", [("np.linspace(0.8, 4.2, 341)", "[2.0]")], "your wave is off"),
    ("my_batchnorm", [("var(dim=0, unbiased=False)", "var(dim=0)")], "FAIL"),
    ("my_batchnorm", [("momentum * x.var(dim=0, unbiased=True)", "momentum * x.var(dim=0, unbiased=False)")], "FAIL"),
    ("my_batchnorm", [("    return [outputs", "    torch.nn.BatchNorm1d(1)\n    return [outputs")], "write the layer yourself"),
    ("adam_by_hand", [(" * len(part) / len(X)", " / len(chunks)")], "unequal chunks"),
    ("adam_by_hand", [(" / (1 - betas[0] ** step)", "")], "FAIL"),
    ("adam_by_hand", [("            w *= 1 - lr * decay\n", ""), ("g = w.grad *", "g = (w.grad + decay * w) *")], "weight decay"),
    ("adam_by_hand", [("import torch\n", "import torch\nfrom torch.optim import AdamW\n")], "write the update yourself"),
    ("attention_backward", [("[(dS @ K / scale)", "[(dS @ K)")], "dQ is wrong"),
    ("attention_backward", [("(A * dA).sum", "dA.sum")], "dQ is wrong"),
    ("attention_backward", [(" - S.max(axis=1, keepdims=True)", "")], "nan or inf"),
    ("fast_linear_attention", [("np.cumsum(k, axis=0) ", "k.sum(axis=0, keepdims=True) ")], "FAIL"),
    ("order_matters", [(" + self.place", "")], "accuracy"),
    ("beam_search", [("h[1] / (len(h[0]) - 1))", "h[1])")], "FAIL"),
    ("beam_search", [("live = [h for h in grown if h[0][-1] != end]", "live = grown")], "FAIL"),
    ("lora_fit", [("np.linalg.svd(X @ D,", "np.linalg.svd(D,")], "can reach"),
    ("central_field", [("    source = np.linalg.solve(N.T @ N, N.T @ (N * P).sum(axis=1))\n",
                        "    source = P[(F**2).sum(axis=1).argmax()] + 1e-9\n")], "your source"),
    ("central_field", [("strength = (F * away).sum(axis=1) / r", "strength = np.sqrt((F**2).sum(axis=1))")], "your strengths"),
    ("few_labels", [("for p in (2, 3, 4)]", "for p in ()]")], "macro F1"),
    ("optimal_denoiser", [(" - logits.max()", "")], "FAIL"),
    ("optimal_denoiser", [("clean = w @ data / w.sum()", "clean = data[w.argmax()]")], "FAIL"),  # the nearest point
    ("tiny_diffusion", [("torch.cat([x, level], dim=1)", "torch.cat([x, 0 * level], dim=1)"), ("range(4000)", "range(800)")], "land on an island"),
    # Contest-speed tasks: the usual mistake must hit a test.
    ("paired_bootstrap", [("<= 0", "< 0")], "FAIL"),
    ("hessian_vector", [("grad @ v, w", "grad.sum(), w")], "FAIL"),
    ("hessian_vector", [(".mean()", ".sum()")], "FAIL"),
    ("nucleus_filter", [("before < p", "before + q[order] <= p")], "FAIL"),
    ("nucleus_filter", [("out[kept] = q[kept]", "out[:len(kept)] = q[kept]")], "FAIL"),
    ("mixture_density", [("torch.logsumexp(-squared / (2 * var), 1)", "(-squared / (2 * var)).exp().sum(1).log()")], "FAIL"),
    ("mixture_density", [(" - math.log(len(c))", "")], "FAIL"),
]


SLOW = {"order_matters", "tiny_diffusion", "loo_kernel"}  # these train a model or wait for a time limit


def _params(rows):
    return [pytest.param(*r, id=f"{r[0]}-{i}", marks=[pytest.mark.slow] if r[0] in SLOW else []) for i, r in enumerate(rows)]


@pytest.mark.parametrize("slug, edits, reason", _params(EDITS))
def test_wrong_solutions_fail(labs, tmp_path, capsys, slug, edits, reason):
    source = editorial(labs, slug)
    if "torch" in source:
        pytest.importorskip("torch")
    for old, new in edits:
        assert old in source, old
        source = source.replace(old, new)
    ok, out = grade(labs, slug, source, tmp_path, capsys)
    assert not ok and reason in out, out


# Starters that already work on small inputs or simple tables, and what the grader must say about them.
STARTERS = [
    ("recover_hidden", "can be recovered"),
    ("honest_cv", "accuracy 96% against"),
    ("loo_kernel", "use one inverse"),
    ("fast_linear_attention", "one entry per pair"),
    ("order_matters", "accuracy"),
    ("beam_search", "trap"),
    ("lora_fit", "can reach"),
    ("tiny_diffusion", "land on an island"),
]


@pytest.mark.parametrize("slug, reason", _params(STARTERS))
def test_starters_fail_with_a_reason(labs, tmp_path, capsys, monkeypatch, slug, reason):
    starter = next((labs.root / "problems" / slug / "starter").glob("*.py")).read_text()
    if "torch" in starter:
        pytest.importorskip("torch")
    problem = labs.load(slug)
    if slug == "loo_kernel":
        monkeypatch.setattr(problem.call.__globals__["_limited"], "__defaults__", (2,))  # 10 s for learners
    # The runner skips an unchanged starter, so add a comment.
    ok, out = grade(labs, slug, starter + "\n# my first try\n", tmp_path, capsys, problem)
    assert not ok and reason in out, out


ALTERNATING = """
import numpy as np

def solve(X, Y, W, rank):
    # Alternate two least squares problems until both factors settle.
    X, Y, W = (np.asarray(a, dtype=float) for a in (X, Y, W))
    R = Y - X @ W
    B = np.random.default_rng(0).normal(size=(rank, Y.shape[1]))
    for _ in range(500):
        A = np.linalg.lstsq(X, R @ np.linalg.pinv(B), rcond=None)[0]
        B = np.linalg.lstsq(X @ A, R, rcond=None)[0]
    return [A.tolist(), B.tolist()]
"""


def test_an_iterative_adapter_also_passes(labs, tmp_path, capsys):
    """The boss accepts any method that reaches the best loss, not only the closed form."""
    ok, out = grade(labs, "lora_fit", ALTERNATING, tmp_path, capsys)
    assert ok, out
