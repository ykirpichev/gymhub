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
# A starter fixes either a total contract or a practice function. Practice
# functions still go through theorem and verdict, with behavior checked by cases.
_HEADER = re.compile(
    r"\s*(?:(?P<total>#\[total\])|#\[unconfined\]|#!\[dialect\(Rust\)\])?\s*"
    r"pub\s+fn\s+solve\s*\((?P<args>[^(){}]*)\)\s*->\s*(?P<result>u8|Vec<u8>)\s*"
    r"(?(total)(?:requires\s*\{[^{}]+\}\s*)?ensures\s*\{[^{}]+\}\s*)\{"
)
MAX_SLICE = 256

# The client half-closes after a single request. The solution owns the
# accepted socket, so returning from it normally ends the response.
_TCP_DRIVER = """#[unconfined]
fn exchange(request: &[u8]) {
    let listener = std::net::TcpListener::bind((std::net::Ipv4Addr::LOCALHOST, 0u16)).unwrap();
    let mut client = std::net::TcpStream::connect(listener.local_addr().unwrap()).unwrap();
    let (server, _) = listener.accept().unwrap();
    std::io::Write::write_all(&mut client, request).unwrap();
    client.shutdown(std::net::Shutdown::Write).unwrap();
    let status = solve(server);
    let mut reply = Vec::new();
    std::io::Read::read_to_end(&mut client, &mut reply).unwrap();
    println!("[{}, {:?}]", status, reply);
}"""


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
        raise CompileError("solution.rt: keep the starter’s attributes, signature and contract. Edit only the body of solve.")
    return match


def _byte(n) -> bool:
    return type(n) is int and 0 <= n <= 255


def _argument(value, kind: str, case: int) -> str:
    if kind == "&[u8]":
        if not isinstance(value, list) or len(value) > MAX_SLICE or not all(map(_byte, value)):
            raise CompileError(f"case {case}: expected a list of at most {MAX_SLICE} unsigned bytes (0 through 255)")
        return "&[" + ", ".join(map(str, value)) + "]"
    if kind not in ("u8", "&mut u8") or not _byte(value):
        raise CompileError(f"case {case}: expected unsigned bytes (0 through 255)")
    return str(value)


def _interface(header: re.Match) -> tuple[list[str], str]:
    """Only the fixed starter selects the driver. Case data never supplies paths or addresses."""
    kinds = [param.partition(":")[2].strip() for param in header["args"].split(",")]
    if kinds == ["std::net::TcpStream"]:
        return ["&[u8]"], "tcp"
    if kinds == ["&str", "&str"]:
        return ["&str"], "file_output"  # the driver supplies the destination
    if kinds[0] == "&mut u8":
        return kinds, "mutable"
    return kinds, header["result"]


def _program(source: str, starter: str, inputs: list[list]) -> str:
    header, fixed = _header(source), _header(starter)
    if re.findall(r"\w+|\S", header[0]) != re.findall(r"\w+|\S", fixed[0]):
        raise CompileError("solution.rt: restore the starter’s signature and contract.")
    # Local helpers in practice labs stay inside solve. No extra top-level
    # item can redefine a name in a contract or replace the test driver.
    body = re.sub(r"//[^\n]*", "", source[header.end():])
    depth = 1
    for token in re.findall(r"\w+|\S", body):
        if (not depth or token in ('"', "'", "#", "mod", "extern", "use", "unsafe", "macro_rules")
                or (token == "fn" and fixed["total"])):
            raise CompileError("solution.rt: submit only the body of the supplied function, using // comments.")
        depth += (token == "{") - (token == "}")
    if depth or "/*" in body:
        raise CompileError("solution.rt: check the braces of solve and use // comments.")
    kinds, mode = _interface(fixed)
    lines = [source]
    if mode == "tcp":
        lines.append(_TCP_DRIVER)
    lines.extend(["#[unconfined]", "fn main() {"])
    for i, row in enumerate(inputs):
        if len(row) != len(kinds):
            raise CompileError(f"case {i + 1}: expected {len(kinds)} arguments")
        args = []
        for n, kind in zip(row, kinds):
            if kind != "&str":
                args.append(_argument(n, kind, i + 1))
                continue
            path = f'"input-{i}.bin"'
            if n is not None:  # null simulates a missing input file
                data = _argument(n, "&[u8]", i + 1)
                lines.append(f"    let data{i}: &[u8] = {data};")
                lines.append(f"    std::fs::write({path}, data{i}).unwrap();")
            args.append(path)
        if mode == "tcp":
            lines.append(f"    exchange({args[0]});")
            continue
        if mode == "mutable":
            lines.append(f"    let mut stock{i}: u8 = {args[0]};")
            args[0] = f"&mut stock{i}"
        elif mode == "file_output":
            args.append(f'"output-{i}.bin"')
        lines.append(f"    let value{i} = solve({', '.join(args)});")
        if mode == "file_output":
            lines.append(f'    println!("[{{}}, {{:?}}]", value{i}, std::fs::read({args[-1]}).unwrap());')
        elif mode == "mutable":
            lines.append(f'    println!("{{}} {{}}", value{i}, stock{i});')
        elif mode == "Vec<u8>":
            lines.append(f'    println!("{{:?}}", value{i});')
        else:
            lines.append(f'    println!("{{}}", value{i});')
    return "\n".join([*lines, "}", ""])


def _result(row: str, mode: str):
    def vector(v):
        return isinstance(v, list) and all(map(_byte, v))

    if mode == "mutable" and re.fullmatch(r"[0-9]{1,3} [0-9]{1,3}", row):
        pair = list(map(int, row.split()))
        if vector(pair):
            return pair
    try:
        value = json.loads(row)
    except (ValueError, RecursionError):
        value = None
    if (mode == "u8" and _byte(value)) or (mode == "Vec<u8>" and vector(value)):
        return value
    if (mode in ("file_output", "tcp") and isinstance(value, list) and len(value) == 2
            and _byte(value[0]) and vector(value[1])):
        return value
    raise CompileError("Malformed output from the Rattle test driver")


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
    if len(rows) != len(inputs):
        raise CompileError("Malformed output from the Rattle test driver")
    _, mode = _interface(_header(starter))
    return [{"result": _result(row, mode)} for row in rows]
