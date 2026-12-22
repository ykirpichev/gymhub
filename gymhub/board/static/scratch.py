"""Interactive Python for one study step. Loaded by scratch-worker.js in Pyodide."""

import ast
import contextlib
import io
import itertools
import json
import math
import sys
import traceback
import types

import numpy as np

namespace = {"__name__": "__main__", "np": np}


class Output(io.StringIO):
    """Bound even an accidental print inside a long loop."""

    limit = 32_768

    def write(self, text):
        remaining = self.limit - self.tell()
        if remaining > 0:
            super().write(text[:remaining])
        if remaining >= 0 and len(text) > remaining:
            super().write("\n… output truncated …\n")
        return len(text)


def needs_torch(source):
    try:
        nodes = ast.walk(ast.parse(source))
    except SyntaxError:
        return False
    for node in nodes:
        if isinstance(node, ast.Import) and any(alias.name.split(".")[0] == "torch" for alias in node.names):
            return True
        if isinstance(node, ast.ImportFrom) and (node.module or "").split(".")[0] == "torch":
            return True
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == "torch":
            return True
    return False


def is_program(tree):
    """Defines or imports something and prints: a whole program, not lines typed to see their values."""
    setup = (ast.Import, ast.ImportFrom, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
    if not any(isinstance(node, setup) for node in tree.body):
        return False
    # A bare value as the last line asks to be shown.
    if isinstance(tree.body[-1], ast.Expr) and not isinstance(tree.body[-1].value, ast.Call):
        return False
    return any(isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "print"
               for node in ast.walk(tree))


_last_value = None


def run(source, debug=None):
    global _last_value
    global _pass_count
    _last_value = None
    _passes.clear()
    _pass_count = 0
    display = sys.displayhook
    previous_trace = sys.gettrace()

    def remember(value):
        global _last_value
        if value is not None:
            _last_value = value
        display(value)

    output = Output()
    failed = False
    with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
        try:
            # Interactive mode uses Python's displayhook for *each* expression.
            # Parse as a module first so a whole pasted snippet is valid input.
            tree = ast.parse(source, "<scratchpad>")
            code = compile(ast.Interactive(tree.body), "<scratchpad>", "single")
            # As in a file, a program shows only what it prints, not what f.write() returned.
            sys.displayhook = (lambda value: None) if not debug and is_program(tree) else remember
            if debug:
                sys.settrace(_tracer(debug, output))
            with _capture_backward():
                exec(code, namespace)
        except BaseException as error:
            failed = True
            tb = None if isinstance(error, SyntaxError) else error.__traceback__.tb_next
            traceback.print_exception(error.with_traceback(tb))
            if isinstance(error, RuntimeError) and "can't start new thread" in str(error):
                print("\nPython in the browser has no threads. Save this program in a file and run it on your computer.")
        finally:
            if debug:
                sys.settrace(previous_trace)
            sys.displayhook = display
    return failed, output.getvalue()


def completion_snapshot():
    """Bounded public names only. Avoid dir(), properties and user attribute hooks."""
    def public(name):
        return type(name) is str and len(name) <= 100 and not name.startswith("_") and name.isidentifier()

    result = {}
    remaining = 96_000
    for name, obj in itertools.islice(reversed(namespace.items()), 128):
        if not public(name):
            continue
        cls = type(obj)
        # Read built-in descriptors directly so a custom __getattribute__, __dir__
        # or a property masquerading as __dict__ cannot run during completion.
        mro = type.__dict__["__mro__"].__get__(cls)
        is_class = any(base is type for base in mro)
        if is_class:
            cls = obj
            mro = type.__dict__["__mro__"].__get__(cls)
        seen = set()
        fields = []
        for base in mro[:32]:
            attrs = type.__dict__["__dict__"].__get__(base)
            descriptor = attrs.get("__dict__")
            if not is_class and type(descriptor) in (types.GetSetDescriptorType, types.MemberDescriptorType):
                values = descriptor.__get__(obj, cls)
                if type(values) is dict:
                    fields.append(values)
            fields.append(attrs)
        for mapping in fields:
            for key in itertools.islice(mapping, 2048):
                if public(key):
                    seen.add(key)
        label = type.__dict__["__name__"].__get__(cls)[:100]
        members = " ".join(sorted(seen)[:1536])
        remaining -= len(name) + len(members) + len(label)
        if remaining < 0:
            break
        result[name] = [label, members]
    return json.dumps(result)


def _array_info(name, value):
    item = dict(name=name, shape=value.shape, dtype=str(value.dtype)[:80], size=value.itemsize,
                strides=value.strides, contiguous=bool(value.flags.c_contiguous),
                fortran=bool(value.flags.f_contiguous), shared=[], possible=[])
    if value.ndim and value.size and value.dtype.kind in "biufc":
        plane = value[(0,) * max(0, value.ndim - 2)]
        if plane.ndim == 1:
            plane = plane[None, :]
        item["values"] = [[str(x)[:16] for x in row] for row in plane[:8, :8]]
    return item


def _tensor_info(name, value):
    shape = list(value.shape)
    # torch-pyodide 0.0.84 stores flat, packed WebGPU buffers, including
    # materialized transposes. Do not assume native PyTorch view semantics.
    preview = not hasattr(value, "stride")
    if preview:
        strides = [math.prod(max(1, n) for n in shape[i+1:]) for i in range(len(shape))]
        storage = value._id
    else:
        strides = list(value.stride())
        storage = value.untyped_storage().data_ptr() if value.numel() else None
    item = dict(name=name, shape=shape, dtype=str(value.dtype), strides=strides,
                contiguous=preview or value.is_contiguous(), preview=preview, shared=[],
                requiresGrad=bool(value.requires_grad), grad=None)
    grad = value.grad if value.is_leaf or getattr(value, "retains_grad", False) or getattr(value, "_retains_grad", False) else None
    if grad is not None:
        item["grad"] = "shape " + str(tuple(grad.shape))
        if math.prod(grad.shape) <= 64:
            try:
                item["grad"] = str(grad.tolist())[:600]
            except Exception:
                pass
    return item, storage


# The pinned torch-pyodide runtime stores its tape on Tensor._node and frees
# the root after backward. Copy just the display data, never retain its tensors.
_passes = []
_pass_count = 0


def _sample(tensor):
    if tensor is None:
        return None
    if math.prod(tensor.shape) > 16 or len(tensor.shape) > 4:
        return "shape " + str(tuple(tensor.shape))
    try:
        return json.dumps(tensor.tolist(), allow_nan=False)
    except Exception:
        return "unavailable"


def _tape(root, scope):
    names = {id(t): key for key, t in scope.items() if isinstance(key, str) and len(key) <= 80}
    nodes, tensors, seen = [], [], {}
    clipped = False

    def visit(t):
        nonlocal clipped
        if id(t) in seen:
            return seen[id(t)]
        if len(seen) >= 24:
            clipped = True
            return None
        seen[id(t)] = None
        op = getattr(t, "_node", None)
        label = "Input" if t.requires_grad else "Constant"
        parents = []
        if op is not None:
            code = op.grad_fn.__code__
            label = next((s[6:] for s in code.co_names + code.co_freevars if s.startswith("_grad_")), "operation")
            if len(op.parents) > 24:
                clipped = True
            for parent in op.parents[:24]:
                if hasattr(parent, "_node"):
                    index = visit(parent)
                    if index is not None:
                        parents.append(index)
        index = seen[id(t)] = len(nodes)
        tensors.append(t)
        nodes.append(dict(name=names.get(id(t), ""), op=label, parents=parents, shape=list(t.shape),
                          dtype=str(t.dtype), value=_sample(t), before=_sample(t.grad), tracked=t.requires_grad))
        return index

    visit(root)
    return dict(nodes=nodes, clipped=clipped), tensors


@contextlib.contextmanager
def _capture_backward():
    tensor = getattr(sys.modules.get("torch"), "Tensor", None)
    if not hasattr(tensor, "_node") or not hasattr(tensor, "backward"):
        yield
        return
    original = tensor.backward

    def backward(root, *args, **kwargs):
        global _pass_count
        capture = None
        try:
            if _pass_count < 4:
                capture = _tape(root, {**namespace, **sys._getframe(1).f_locals})
        except Exception:
            pass
        result = original(root, *args, **kwargs)
        _pass_count += 1
        if capture:
            try:
                graph, tensors = capture
                for item, t in zip(graph["nodes"], tensors):
                    item["after"] = _sample(t.grad)
                graph["pass"] = _pass_count
                _passes.append(graph)
            except Exception:
                pass  # Inspection cannot turn a successful backward into a failure.
        return result

    tensor.backward = backward
    try:
        yield
    finally:
        tensor.backward = original


def _graphs(scope, tensor):
    if _passes:
        return _passes
    if tensor and hasattr(tensor, "_node"):
        # Show the last result, or the most recently assigned tracked output.
        candidates = [v for v in itertools.chain([_last_value], reversed(scope.values()))
                      if isinstance(v, tensor) and v.requires_grad]
        if candidates:
            root = next((v for v in candidates if v._node is not None), candidates[0])
            graph, _ = _tape(root, scope)
            return [graph]
    return []


def inspect_arrays(scope=None, limit=128):
    """Return bounded, JSON-only snapshots. Storage handles stay in Python."""
    arrays, tensors, seen = [], [], []
    handles = {}
    tensor = getattr(sys.modules.get("torch"), "Tensor", None)
    truncated = False
    last = None
    result = [("_", _last_value)] if scope is None and "_" not in namespace else []
    scope = namespace if scope is None else scope
    for name, value in itertools.chain(reversed(scope.items()), result):
        if name == "_" and last is not None and result:
            continue
        if not isinstance(name, str) or not (isinstance(value, np.ndarray) or (tensor and isinstance(value, tensor))):
            continue
        if len(arrays) + len(tensors) >= limit or len(name) > 128:
            truncated = True
            continue
        if value is _last_value and last is None:
            last = name
        if isinstance(value, np.ndarray):
            item = _array_info(name, value)
            for other, old in zip(arrays, seen):
                try:
                    if not np.shares_memory(value, old, max_work=128):
                        continue
                    key = "shared"
                except Exception:
                    key = "possible"
                item[key].append(other["name"])
                other[key].append(name)
            arrays.append(item)
            seen.append(value)
        else:
            item, handle = _tensor_info(name, value)
            if handle is not None:
                group = handles.setdefault(handle, [])
                for other in group:
                    other["shared"].append(name)
                    item["shared"].append(other["name"])
                group.append(item)
            tensors.append(item)
    try:
        graphs = _graphs(scope, tensor)
    except Exception:
        graphs = []
    return json.dumps(dict(arrays=arrays, tensors=tensors, last=last, truncated=truncated,
                           graphs=graphs, passes=_pass_count))


def _summary(value):
    # Don't execute arbitrary __repr__ methods to draw the debugger.
    if type(value) in (bool, float, complex, type(None)):
        return repr(value)
    if type(value) is int:
        return str(value) if value.bit_length() < 256 else "int"
    if type(value) is str:
        return repr(value[:100]) + ("…" if len(value) > 100 else "")
    if type(value) in (list, tuple, set, dict):
        if type(value) in (list, tuple) and len(value) <= 10 and all(type(x) in (bool, int, float, str) for x in value):
            body = ", ".join(_summary(x) for x in value)
            if len(body) > 140:
                body = body[:140] + "…"
            if type(value) is list:
                return "[" + body + "]"
            return "(" + body + (",)" if len(value) == 1 else ")")
        return f"{type(value).__name__} · {len(value)} items"
    if isinstance(value, np.generic):
        return str(value)[:140]
    return None


def _scalars(scope):
    scalars = {}
    for name, value in reversed(scope.items()):
        if len(scalars) == 24:
            break
        if isinstance(name, str) and not name.startswith("__") and len(name) <= 128:
            summary = _summary(value)
            if summary is not None:
                scalars[name] = summary
    return scalars


def _tracer(pause, output):
    """Stop before each executed scratchpad line, never inside library code."""
    steps = 0

    def trace(frame, event, arg):
        nonlocal steps
        if frame.f_code.co_filename != "<scratchpad>":
            return None
        if event != "line":
            return trace
        steps += 1
        if steps > 160:
            sys.settrace(None)
            return None
        try:
            scope = {**frame.f_globals, **frame.f_locals}
            scalars = _scalars(scope)
            state = dict(line=frame.f_lineno, function=frame.f_code.co_name, scalars=scalars,
                         output=output.getvalue()[-1200:], preview=json.loads(inspect_arrays(scope, 12)))
            if pause(json.dumps(state)) == "continue":
                sys.settrace(None)
                return None
        except Exception:
            # A display failure must not interrupt the learner's program.
            sys.settrace(None)
            return None
        return trace

    return trace


def run_debug(source):
    from js import globalThis
    from pyodide.ffi import can_run_sync, run_sync

    live = can_run_sync()

    def pause(state):
        action = globalThis.studyPause(state, live)
        return run_sync(action) if live else None

    return run(source, pause)


def api_help(name):
    """Read public runtime docs without executing a search expression."""
    import builtins
    import inspect

    fields = name.split(".")
    if len(fields) > 4 or not all(f.isidentifier() and not f.startswith("_") for f in fields):
        return "Enter a public function name."
    roots = {"np": np, "torch": sys.modules.get("torch"), "builtins": builtins}
    if fields[:2] == ["np", "random"]:
        import numpy.random  # Load NumPy's lazy submodule before static inspection.
    obj = roots[fields.pop(0)] if fields[0] in roots else builtins
    for part in fields:
        if not (inspect.ismodule(obj) or inspect.isclass(obj)):
            return "Enter a module or type followed by a public function."
        obj = inspect.getattr_static(obj, part, None)
        if obj is None:
            return "No entry for this name in the browser runtime."
    try:
        signature = str(inspect.signature(obj))
    except (ValueError, TypeError):
        signature = ""
    return name + signature + "\n\n" + (inspect.getdoc(obj) or "No docstring in this runtime.")[:5000]
