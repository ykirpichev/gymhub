"""Run the public lab checks with the same interactive helper used by the browser."""
import json
import runpy
from pathlib import Path

import pytest


STATIC = Path(__file__).resolve().parents[1] / "gymhub/board/static"
SOLUTIONS = {
    "loss": "pred, labels: (pred[:,0]-labels)**2",
    "distance": "x,y: ((x[:,None,:]-y)**2).sum(-1)",
    "speed-distance": "x,y: ((x[:,None,:]-y)**2).sum(-1)",
    "center": "x: x-x.mean(1,keepdims=True)",
    "speed-center": "x: x-x.mean(1,keepdims=True)",
    "gather": "x,y: x[np.arange(len(y)),y]",
    "recommend": "p,x,seen: np.flatnonzero(~seen)[np.argsort(-(x[~seen]@p),kind='stable')[:3]]",
    "image": "x: np.lib.stride_tricks.sliding_window_view(x,(3,3)).mean((2,3))",
    "network": "x,w,b: softmax(x@w+b)",
    "interview": "x,y: ((x[:,None,:]-y)**2).sum(-1).argmin(1)",
    "attention": "q,k,v: softmax(np.where(np.tri(len(q)),q@k.T / np.sqrt(q.shape[1]),-np.inf))@v",
}
SOFTMAX = """def softmax(x):
    y = np.exp(x-x.max(axis=1, keepdims=True))
    return y/y.sum(axis=1, keepdims=True)
"""


@pytest.fixture(scope="module")
def run():
    pytest.importorskip("numpy")
    scratch = runpy.run_path(str(STATIC / "scratch.py"))["run"]
    helper = (STATIC / "numpy-checks.py").read_text()

    def execute(task, code):
        failed, output = scratch(f"exec({helper!r})\nprint(lab_check({task!r}, {code!r}))")
        assert not failed, output
        return json.loads(output)
    return execute


@pytest.mark.parametrize("task", SOLUTIONS)
def test_numpy_check(run, task):
    result = run(task, SOFTMAX + "solve = lambda " + SOLUTIONS[task])
    assert result["ok"], result
    if task.startswith("speed-"):
        assert result["speed"] == pytest.approx(result["base"] / result["candidate"])
    assert not run(task, "def solve(*args): return 0")["ok"]


def test_feedback_and_independent_runs(run):
    assert "shape" in run("loss", "def solve(pred, labels): return (pred-labels)**2")["message"]
    assert "Define" in run("loss", "print('hello')")["message"]
    assert "SyntaxError" in run("center", "def solve(x)")["message"]
    assert "loop" in run("speed-center", "solve = lambda x: [r-r.mean() for r in x]")["message"]
    assert not run("network", "solve = lambda x,w,b: np.exp(x@w+b)")["ok"]
    assert not run("distance", "solve = lambda x,y: np.zeros((len(x),len(y)))")["ok"]
