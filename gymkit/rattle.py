"""Run the pinned Rattle theorem and verdict actions, then execute their binary.

The worker image contains the compiler, checked logic and standard library.
Every submission gets a private workspace, including fresh AnTT caches.
"""

import json
import os
import platform
import re
import subprocess
import tempfile
from pathlib import Path

from gymkit.cpp import CompileError

ROOT = Path("/opt/gym/rattle")
# The dock exercises expose one total function and an optional precondition.
_HEADER = re.compile(
    r"\s*#\[total\]\s*pub\s+fn\s+solve\s*\((?P<args>[^(){}]*)\)\s*->\s*u8"
    r"\s*(?:requires\s*\{[^{}]+\}\s*)?ensures\s*\{[^{}]+\}\s*\{"
)


def available() -> bool:
    if platform.system() != "Linux" or platform.machine().lower() not in ("x86_64", "amd64"):
        return False
    try:
        return (os.access(ROOT / "rattle", os.X_OK) and (ROOT / "actions.json").is_file()
                and "avx2" in Path("/proc/cpuinfo").read_text().split())
    except OSError:
        return False


def _header(source: str) -> re.Match:
    match = _HEADER.match(re.sub(r"//[^\n]*", lambda m: " " * len(m[0]), source))
    if not match:
        raise CompileError("solution.rt: keep the starter’s #[total], signature and contract. Edit the body below ensures.")
    return match


def _program(source: str, starter: str, inputs: list[list]) -> str:
    header, fixed = _header(source), _header(starter)
    if re.findall(r"\w+|\S", header[0]) != re.findall(r"\w+|\S", fixed[0]):
        raise CompileError("solution.rt: restore the starter’s signature and contract.")
    # Restrict these byte exercises to a single body. In particular an extra
    # item must not redefine a name in the contract or replace the test driver.
    body = re.sub(r"//[^\n]*", "", source[header.end():])
    depth = 1
    for token in re.findall(r"\w+|\S", body):
        if not depth or token in ('"', "'", "#", "mod", "fn", "extern", "use", "unsafe", "macro_rules"):
            raise CompileError("solution.rt: submit only the body of the supplied function, using // comments.")
        depth += (token == "{") - (token == "}")
    if depth or "/*" in body:
        raise CompileError("solution.rt: check the braces of solve and use // comments.")
    mutable = "&mut" in fixed["args"]
    arity = len(fixed["args"].split(","))
    lines = [source, "#[unconfined]", "fn main() {"]
    for i, row in enumerate(inputs):
        if len(row) != arity or not all(type(n) is int and 0 <= n <= 255 for n in row):
            raise CompileError(f"case {i + 1}: expected {arity} unsigned bytes (0 through 255)")
        args = [str(n) for n in row]
        if mutable:
            lines.append(f"    let mut stock{i}: u8 = {args[0]};")
            args[0] = f"&mut stock{i}"
        lines.append(f"    let value{i} = solve({', '.join(args)});")
        lines.append(f'    println!("{{}} {{}}", value{i}, stock{i});' if mutable
                     else f'    println!("{{}}", value{i});')
    return "\n".join([*lines, "}", ""])


def _invoke(command: list[str], work: Path, timeout: int) -> str:
    try:
        done = subprocess.run(command, cwd=work, capture_output=True, text=True,
                              errors="replace", timeout=timeout, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise CompileError(f"Rattle worker failed: {exc}") from exc
    if done.returncode:
        phase = command[1] if len(command) > 1 else "execution"
        detail = (done.stdout + done.stderr).replace("lab/src/main.rt", "solution.rt")
        raise CompileError(f"Rattle {phase} failed ({done.returncode})\n{detail[-12000:]}")
    return done.stdout


def _verify(program: str, work: Path) -> Path:
    # Replay the two exact compiler steps of a proved baseline rattle_binary.
    # Only immutable inputs come from the image, never the lab theorem or verdict.
    for entry in (ROOT / "inputs").iterdir():
        (work / entry.name).symlink_to(entry)
    (work / "lab/src").mkdir(parents=True)
    (work / "lab/proofs").symlink_to(ROOT / "proofs")
    (work / "lab/src/main.rt").write_text(program)
    actions = json.loads((ROOT / "actions.json").read_text())
    for step in ("theorem", "verdict"):
        args = actions[step]
        if args[0] != step or "--unproved" in args or "--checked-logic" not in args:
            raise CompileError("Invalid Rattle proof actions in worker image")
        print(f"Rattle · checking {step}", flush=True)
        _invoke([str(ROOT / "rattle"), *args], work, 110)
        if not (work / f"dock.{step}").is_file():
            raise CompileError(f"Rattle did not produce the {step}")
    return work / "dock.verdict"


def grade(problem, solution: Path, inputs: list[list]) -> list[dict]:
    if not available():
        raise CompileError("Needs the native Rattle grader on x86-64 Linux with AVX2.")
    starter = (problem.directory / "starter" / "solution.rt").read_text()
    program = _program(solution.read_text(), starter, inputs)
    # Invalid custom inputs must never turn into unsatisfied caller obligations.
    for i, row in enumerate(inputs):
        try:
            problem.reference(*row)
        except ValueError as exc:
            raise CompileError(f"case {i + 1}: invalid input: {exc}") from exc
    with tempfile.TemporaryDirectory(prefix="rattle-") as folder:
        binary = _verify(program, Path(folder))
        print("Rattle · proof checked, running the verified executable", flush=True)
        rows = _invoke([str(binary)], Path(folder), 30).splitlines()
    fields = 2 if "&mut" in _header(starter)["args"] else 1
    if len(rows) != len(inputs) or any(not re.fullmatch(r"[0-9]{1,3}( [0-9]{1,3})?", row)
                                       or len(row.split()) != fields for row in rows):
        raise CompileError("Malformed output from the Rattle test driver")
    return [{"result": int(row) if fields == 1 else list(map(int, row.split()))} for row in rows]
