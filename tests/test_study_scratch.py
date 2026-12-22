"""Exercise the same interactive Python helper that Pyodide runs, without a CDN."""

import runpy
from pathlib import Path

import pytest


@pytest.fixture
def session():
    pytest.importorskip("numpy")
    return runpy.run_path(str(Path(__file__).parents[1] / "gymhub/board/static/scratch.py"))


def test_interactive_expressions(session):
    run = session["run"]
    assert run("""a = np.arange(12, dtype=np.float32).reshape(3, 4)
a.strides          # (16, 4)
a.T.strides        # axes swapped
a[:, 1].strides    # a column
a[::2].strides     # every other row
""") == (False, "(16, 4)\n(4, 16)\n(16,)\n(32, 4)\n")
    assert run("print(a.shape)\na.T.shape") == (False, "(3, 4)\n(4, 3)\n")
    assert run("def double(x):\n    return x * 2\ndouble(6)") == (False, "12\n")


def test_errors_and_output_limit(session):
    run = session["run"]
    failed, output = run("x = 2\nx\n1 / 0")
    assert failed and output.startswith("2\n") and "ZeroDivisionError" in output and "line 3" in output
    assert run("x")[1] == "2\n"
    assert "SyntaxError" in run("if True")[1]
    assert run("raise SystemExit()")[0]
    assert len(run("print('a' * 100000)")[1]) < 33000
    assert run("x + 1") == (False, "3\n")


def test_a_program_shows_only_what_it_prints(session):
    run = session["run"]
    program = "import io\nf = io.StringIO()\nf.write('tea')\n"
    assert run(program + "print(f.getvalue())") == (False, "tea\n")
    assert run(program) == (False, "3\n")                       # without print, every value is shown
    assert run("a = [1]\nlen(a)\nprint(a)") == (False, "1\n[1]\n")


def test_a_missing_thread_is_explained(session):
    failed, output = session["run"]("raise RuntimeError(\"can't start new thread\")")
    assert failed and "run it on your computer" in output


def test_torch_is_loaded_only_for_code(session):
    needs = session["needs_torch"]
    assert all(needs(code) for code in ["torch.arange(3)", "import torch as t", "from torch.nn import Linear"])
    assert not any(needs(code) for code in ["# import torch", "'torch.ones(5)'", "if True"])


def test_array_preview(session):
    import json

    failed, _ = session["run"]("a = np.arange(12, dtype=np.float32).reshape(3, 4)\nb = a.T\nc = a[::-1, 1]\nd = np.zeros((2,9,12))")
    assert not failed
    preview = json.loads(session["inspect_arrays"]())
    arrays = {a["name"]: a for a in preview["arrays"]}
    assert arrays["a"]["strides"] == [16, 4] and arrays["a"]["size"] == 4
    assert arrays["b"]["strides"] == [4, 16] and arrays["b"]["values"][2][1] == "6.0"
    assert arrays["c"]["strides"] == [-16] and arrays["c"]["values"] == [["9.0", "5.0", "1.0"]]
    assert arrays["d"]["shape"] == [2, 9, 12]
    assert len(arrays["d"]["values"]) == len(arrays["d"]["values"][0]) == 8


def test_inspector_tracks_sharing_and_last_expression(session):
    import json

    def inspect(code):
        failed, _ = session["run"](code)
        preview = json.loads(session["inspect_arrays"]())
        return failed, preview["last"], {a["name"]: a for a in preview["arrays"]}

    failed, last, arrays = inspect("""
a = np.arange(12, dtype=np.float32).reshape(3,4)
b = a.T
c = a.copy()
even = a[:, ::2]
odd = a[:, 1::2]
b
""")
    assert not failed and last == "b" and "_" not in arrays
    assert arrays["b"]["fortran"] and not arrays["b"]["contiguous"]
    assert "a" in arrays["b"]["shared"] and "b" in arrays["a"]["shared"]
    assert not arrays["c"]["shared"]
    assert "even" not in arrays["odd"]["shared"]
    failed, last, arrays = inspect("del b\na[::-1]")
    assert last == "_" and "b" not in arrays and arrays["_"]["strides"] == [-16, 4]
    assert "a" in arrays["_"]["shared"]
    failed, last, arrays = inspect("a = np.empty((0, 2))\nd = np.array(7)\n1/0")
    assert failed and last is None and "_" not in arrays
    assert arrays["d"]["shape"] == [] and arrays["a"]["shape"] == [0, 2]


def test_inspector_bounds(session):
    import json

    session["run"]("for i in range(140): globals()['arr'+str(i)] = np.arange(5)")
    data = json.loads(session["inspect_arrays"]())
    assert data["truncated"] and len(data["arrays"]) == 128


def test_tensor_inspector(session):
    import json

    pytest.importorskip("torch")
    session["run"]("""import torch
w = torch.tensor([[1., 2.], [3., 4.]], requires_grad=True)
t = w.T
(w * w).sum().backward()""")
    tensors = {t["name"]: t for t in json.loads(session["inspect_arrays"]())["tensors"]}
    assert tensors["w"]["requiresGrad"] and tensors["w"]["shared"] == ["t"]
    assert tensors["w"]["grad"] == "[[2.0, 4.0], [6.0, 8.0]]"
    assert not tensors["t"]["contiguous"] and tensors["t"]["strides"] == [1, 2]


def test_debug_steps_capture_locals_and_changed_views(session):
    import json
    import sys

    previous = sys.gettrace()
    frames = []
    code = """a = np.arange(6, dtype=np.float32).reshape(2, 3)
b = a.T
def change(x):
    x[1, 0] = 8
    return x.shape
change(b)
for j in range(2):
    print(j)"""
    assert session["run"](code, lambda data: frames.append(json.loads(data))) == (False, "(3, 2)\n0\n1\n")
    assert sys.gettrace() is previous
    assert [f["line"] for f in frames] == [1, 2, 3, 6, 4, 5, 7, 8, 7, 8, 7]
    assert [f["scalars"]["j"] for f in frames if f["line"] == 8] == ["0", "1"]
    assert frames[4]["function"] == "change"
    before, after = [{a["name"]: a for a in f["preview"]["arrays"]} for f in frames[4:6]]
    assert "a" in before["x"]["shared"]
    assert before["a"]["values"][0][1] == "1.0" and after["a"]["values"][0][1] == "8.0"


def test_debug_limit_continue_and_error(session):
    import sys

    previous = sys.gettrace()
    frames = []
    failed, out = session["run"]("for i in range(500):\n    a = i\na", frames.append)
    assert not failed and out == "499\n" and len(frames) == 160
    frames.clear()
    failed, out = session["run"]("x = 12\n1/0", lambda s: frames.append(s) or "continue")
    assert failed and len(frames) == 1 and "ZeroDivisionError" in out
    assert sys.gettrace() is previous
    assert session["run"]("x") == (False, "12\n")


def test_explorer_reads_docstrings_without_running_user_input(session):
    lookup = session["api_help"]
    assert "norm(" in lookup("np.linalg.norm")
    assert "join(" in lookup("str.join")
    assert "public function" in lookup("np.__dict__")
    assert "public function" in lookup("np.zeros(1)")
    assert "No entry" in lookup("np.unknown_api_for_testing")


def test_completion_snapshot_is_static_and_session_local(session):
    import json

    assert session["run"]("""
from collections import Counter
import pathlib as paths
class Base:
    def inherited(self): pass
class Score(Base):
    def __init__(self):
        self.total = 'private value'
        self._hidden = 7
    @property
    def mean(self):
        events.append('read')
    def __dir__(self):
        events.append('dir')
        return []
events = []
scores = [Score()][0]
freq = Counter()
arr = np.ones(2)
""") == (False, "")
    result = json.loads(session["completion_snapshot"]())
    assert result["scores"] == ["Score", "inherited mean total"]
    assert "most_common" in result["freq"][1].split()
    assert "Path" in result["paths"][1].split()
    assert "reshape" in result["arr"][1].split()
    assert session["namespace"]["events"] == []
    assert "private value" not in str(result)
    session["run"]("del scores")
    assert "scores" not in json.loads(session["completion_snapshot"]())


def test_browser_tape_keeps_shared_inputs_and_accumulation(session, monkeypatch):
    import json
    import sys
    from types import SimpleNamespace

    class Tensor:
        _node = grad = None
        shape = (1,)
        dtype = "float32"
        requires_grad = True

        def __init__(self, value):
            self.value = value

        def tolist(self):
            return [self.value]

        def backward(self):
            x = self._node.parents[0]
            x.grad = Tensor((x.grad.value if x.grad else 0) + 2 * x.value)
            self._node = None

    original = Tensor.backward
    monkeypatch.setitem(sys.modules, "torch", SimpleNamespace(Tensor=Tensor))
    x, y = Tensor(3), Tensor(9)
    op = SimpleNamespace(parents=[x, x], grad_fn=lambda g: g)
    session["namespace"].update(x=x, y=y, op=op)
    assert session["run"]("for i in range(6):\n    y._node = op\n    y.backward()") == (False, "")
    assert Tensor.backward is original and y._node is None
    preview = json.loads(session["inspect_arrays"]({}))
    assert preview["passes"] == 6 and len(preview["graphs"]) == 4
    source, result = preview["graphs"][1]["nodes"]
    assert source["name"] == "x" and source["before"] == "[6]" and source["after"] == "[12]"
    assert result["parents"] == [0, 0]
    session["run"]("invalid syntax")
    assert json.loads(session["inspect_arrays"]({}))["graphs"] == []


def test_generated_answers_match_python(session, tmp_path):
    """Validate trusted built-in templates using native NumPy and torch."""
    import json
    import shutil
    import subprocess

    if not shutil.which("node"):
        pytest.skip("Node is needed to generate browser practice problems")
    pytest.importorskip("torch")
    static = Path(__file__).parents[1] / "gymhub/board/static"
    # Import the ES modules even on Node versions where .js defaults to CommonJS.
    (tmp_path / "package.json").write_text('{"type":"module"}')
    for file in static.glob("*.js"):
        shutil.copyfile(file, tmp_path / file.name)
    script = """
import {generate,check} from "./study-practice.js";
const items = [];
for (let i=0; i<10; i++) {
  const applied = generate("broadcast",1,i*234567,"weights");
  if (!check(String(applied.answer), applied.answer, false)) throw Error("weighted loss");
  items.push(applied);
  items.push(generate("autograd",1,i*234567,"detach"));
}
for (const topic of ["shapes","strides","indexing","broadcast","einsum","attention","autograd","accumulation","batching"]) {
  for (const level of [1,2,3]) for (let i=0; i<10; i++) {
    const drill = generate(topic,level,i*234567);
    if (!check(String(drill.answer), drill.answer, topic==="broadcast")) throw Error(topic);
    items.push(drill);
  }
}
console.log(JSON.stringify(items));
"""
    data = subprocess.check_output(["node", "--input-type=module", "-e", script], cwd=tmp_path, text=True)
    for drill in json.loads(data):
        failed, output = session["run"](drill["code"])
        answer = drill["answer"]
        if answer == "incompatible":
            assert failed and "broadcast" in output, drill
        else:
            assert not failed, (drill, output)
            if isinstance(answer, list):
                assert output.strip() == str(tuple(answer)), drill
            else:
                assert session["run"].__globals__["_last_value"] == answer, drill
