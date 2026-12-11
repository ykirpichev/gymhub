"""Invocation bridge: runs inside the candidate sandbox, one case per process. UNTRUSTED.

    python3 -I -B bridge.py [/submission/solution.py [/request/request.json]]

1. Reserve the response channel: duplicate fd 1 (the sandbox's stdout) to a separate descriptor, then
   point fd 1 at fd 2, so the candidate's ordinary prints, OS-level writes to fd 1 and the output of
   programs it executes land in the diagnostics stream (stderr) and not in the response. The duplicate
   is close-on-exec, which keeps it from executed programs but not from forked children; the candidate
   (or a fork of it) can still find and write to it. That is fine: it is the same untrusted sandbox,
   and the channel is transport, not a verdict boundary.
2. Read one request (bounded) from the request file, or from stdin when no file is given, then
   replace stdin with /dev/null.
3. Import the submitted file, call solve(*args), normalize the value (NumPy scalars and arrays, built-in
   subclasses) and write one response to the reserved channel.

The candidate runs in this process and can replace any of it, including the response: the verifier
trusts none of this file's behaviour, exit code or output, only its own parse and comparison of the
bytes it receives. Standard library only (NumPy when the candidate imported it); no gymhub import.
"""

from __future__ import annotations

import importlib.util
import os
import sys

if __package__:
    from . import wire
else:  # copied into the image next to wire.py and run as a script under -I (no script dir on sys.path)
    _HERE = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, _HERE)
    import wire
    sys.path.remove(_HERE)

SOLUTION = "/submission/solution.py"
_EXACT = (type(None), bool, int, float, str, list, tuple, dict)


def normalize(value):
    """One node's conversion to an exact built-in type (wire.encode_value applies it at every node).
    Anything still unsupported afterwards is refused by the encoder."""
    numpy = sys.modules.get("numpy")
    if numpy is not None:
        if isinstance(value, numpy.ndarray):
            return value.tolist()
        if isinstance(value, numpy.generic):
            return value.item()
    if isinstance(value, dict):  # exact or subclass: keys are normalized here, values at their own nodes
        return _normal_keys(value, numpy)
    if type(value) in _EXACT:
        return value
    if isinstance(value, int):  # bool cannot be subclassed; int subclasses (IntEnum, ...) become int
        return int.__int__(value)
    if isinstance(value, float):
        return float.__float__(value)
    if isinstance(value, str):
        return str.__str__(value)
    if isinstance(value, list):
        return list(list.__iter__(value))
    if isinstance(value, tuple):
        return tuple(tuple.__iter__(value))
    return value


def _normal_keys(value, numpy):
    """A dict with every str-like key (str subclasses, NumPy strings) as an exact str. Other keys stay
    as they are and the encoder refuses them. Keys that become equal are an error, not a merge."""
    if type(value) is dict and all(type(key) is str for key in value):
        return value
    out = {}
    for key, item in dict.items(value):
        if numpy is not None and isinstance(key, numpy.generic):
            key = key.item()
        if isinstance(key, str):
            key = str.__str__(key)
        out[key] = item
    if len(out) != dict.__len__(value):
        raise wire.WireError("dictionary keys collide after normalization")
    return out


def _diagnostic(text: str) -> None:
    try:
        os.write(2, text.encode("utf-8", "replace") + b"\n")
    except OSError:
        pass


def _flush() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.flush()
        except Exception:
            pass


def _reserve_response_channel() -> int:
    channel = os.dup(1)  # close-on-exec only: forked children still hold it (see the module docstring)
    os.dup2(2, 1)
    return channel


def _read_request(path: str | None) -> bytes:
    fd = os.open(path, os.O_RDONLY) if path else 0
    chunks, total = [], 0
    try:
        while True:
            chunk = os.read(fd, 65536)
            if not chunk:
                break
            total += len(chunk)
            if total > wire.MAX_MESSAGE_BYTES:
                raise wire.WireError("request is too large")
            chunks.append(chunk)
    finally:
        if fd:
            os.close(fd)
    null = os.open(os.devnull, os.O_RDONLY)
    os.dup2(null, 0)
    os.close(null)
    return b"".join(chunks)


def _load(path: str):
    spec = importlib.util.spec_from_file_location("solution", path)
    if spec is None or spec.loader is None:
        raise ImportError("cannot load the solution")
    module = importlib.util.module_from_spec(spec)
    sys.modules["solution"] = module
    spec.loader.exec_module(module)
    return module


def main(argv: list[str]) -> None:
    channel = _reserve_response_channel()
    try:
        case_id, args = wire.parse_request(_read_request(argv[2] if len(argv) > 2 else None))
    except Exception:
        _diagnostic("bridge: unreadable request")
        _flush()
        os._exit(2)
    try:
        module = _load(argv[1] if len(argv) > 1 else SOLUTION)
        value = module.solve(*args)
        data = wire.encode_response(case_id, value, convert=normalize)
    except BaseException as exc:  # SystemExit and KeyboardInterrupt from the candidate too
        _diagnostic(f"bridge: no response ({type(exc).__name__})")
        _flush()
        os._exit(1)
    _flush()
    view = memoryview(data)
    while view:
        view = view[os.write(channel, view):]
    os.close(channel)
    os._exit(0)


if __name__ == "__main__":
    main(sys.argv)
