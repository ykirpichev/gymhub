"""Run the pinned Rattle theorem and verdict actions, then execute their binary.

The worker image contains the compiler, checked logic and standard library.
Every submission gets a private workspace, including fresh AnTT caches.
"""

import json
import os
import platform
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from gymkit.cpp import CompileError

ROOT = Path("/opt/gym/rattle")
# A starter fixes either a contract or a practice function. Practice functions
# still go through theorem and verdict, with behavior checked by cases. A contract
# is `#[total]`, or for a function that joins threads, which can't be total, the
# clauses spelled out: it ends while its caller may still take a lock. Without
# `total_if` the postcondition only holds if the function returns. A crate of
# several files names its modules first.
_HEADER = re.compile(
    r"\s*(?P<crate>(?:mod\s+[a-z]\w*\s*;\s*)+(?:use\s+[\w:]+(?:\{[\w\s,]*\})?\s*;\s*)*)?"
    r"(?:(?P<total>#\[total\])|#\[unconfined\]|#!\[dialect\(Rust\)\])?\s*"
    r"pub\s+fn\s+solve\s*\((?P<args>[^(){}]*)\)\s*->\s*(?P<result>u8|Vec<u8>)\s*"
    r"(?(total)(?P<contract>(?:requires\s*\{[^{}]+\}\s*)?ensures\s*\{[^{}]+\}\s*)"
    r"|(?P<joins>(?:requires\s*\{[^{}]+\}\s*)?(?:total_if\s*\{[^{}]+\}\s*"
    r"panics_only_if\s*\{\s*⊥\s*\}\s*)?ensures\s*\{[^{}]+\}\s*)?)\{"
)
# A starter that promises only this leaves the contract to the learner. A caller
# for each case then has to prove the expected answer from that contract alone.
_OPEN = re.compile(r"ensures\s*\{\s*⊤\s*\}\s*")
MAX_SLICE = 256
# A solution can carry the crate's other files after its root, src/main.rt, each
# below a line such as `//@ src/queue.rt` or `//@ proofs/Invariants.antt`.
_SECTION = re.compile(r"^//@[ \t]*(.*?)[ \t]*\r?$", re.M)
ANTT_FILES = ("specs/Lib.antt", "specs/Allows.antt", "proofs/Invariants.antt", "proofs/Lib.antt")
_MODULE = re.compile(r"src/(?!main\.|lib\.)[a-z][a-z0-9_]*\.rt")
# A starter's source file that begins with this belongs to somebody else. The learner
# works against it, so it has to come back unchanged.
_GIVEN = "// Given"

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


def _split(source: str) -> tuple[str, dict[str, str]]:
    """The root of the crate and the files that follow it, by path."""
    code, *rest = _SECTION.split(source)
    files = dict(zip(rest[::2], rest[1::2]))
    if len(files) != len(rest) // 2 or not all(name in ANTT_FILES or _MODULE.fullmatch(name) for name in files):
        raise CompileError("solution.rt: write each of these lines at most once, followed by that file: "
                           + ", ".join(f"//@ {name}" for name in ("src/NAME.rt", *ANTT_FILES)))
    return code, files


def _plain(source: str, name: str = "solution.rt") -> str:
    """The program with its comments blanked, refusing what Rattle and AnTT read differently.

    A clause is AnTT inside Rattle, and each has its own comments and quotes. The checks on a
    submission are only sound if the compiler finds the same braces as they do, so this is also
    the text that gets compiled.
    """
    source = re.sub(r"//[^\n]*", lambda m: " " * len(m[0]), source)
    if re.search(r"""--|\{-|-\}|/\*|[«»"]|'\\?[{}]'""", source):
        raise CompileError(f"{name}: write comments with //, put a space between a minus sign and a brace or "
                           "another minus sign, and leave out strings and quoted braces.")
    return source


def _header(source: str) -> re.Match:
    match = _HEADER.match(source)
    if not match:
        raise CompileError("solution.rt: keep the starter’s attributes, signature and contract. Edit only the body of solve.")
    return match


def _contract(fixed: re.Match) -> bool:
    return bool(fixed["total"] or fixed["joins"])


def _open(fixed: re.Match) -> bool:
    return bool(fixed["total"] and _OPEN.fullmatch(fixed["contract"]))


def _tokens(text: str) -> list[str]:
    return re.findall(r"\w+|\S", text)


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


def _caller(i: int, mode: str, args: list[str], expected) -> str:
    """A function that can prove the expected answer only if solve's contract gives it away."""
    name, call = f"contract_case_{i + 1}", ", ".join(args)
    if mode == "u8":
        return f"#[total]\nfn {name}() -> u8\n    ensures {{ result ≡ {int(expected)} }}\n{{ solve({call}) }}"
    if mode == "Vec<u8>":
        items = "".join(f"{int(item)} ∷ " for item in expected) + "[]"
        return f"#[total]\nfn {name}() -> Vec<u8>\n    ensures {{ result ≡ {items} }}\n{{ solve({call}) }}"
    if mode == "mutable":
        result, new = map(int, expected)
        call = ", ".join(["stock", *args[1:]])
        return (f"#[total]\nfn {name}(stock: &mut u8) -> u8\n    requires {{ stock.old ≡ {args[0]} }}\n"
                f"    ensures {{ (result ≡ {result}) × (stock.new ≡ {new}) }}\n{{ solve({call}) }}")
    raise CompileError("A lab with an open contract has to return u8 or Vec<u8>.")


def _contract_hint(detail: str, inputs: list[list]) -> str:
    """Say in words which case the learner's contract doesn't settle."""
    failed = re.search(r"^error: .*", detail, re.M)  # an error in solve itself comes first
    failed = failed and re.compile(r"error: `contract_case_(\d+)` has goals").match(detail, failed.start())
    if not failed or not 1 <= int(failed[1]) <= len(inputs):
        return detail
    i = int(failed[1])
    given = ", ".join(map(str, inputs[i - 1]))
    error = detail[failed.start():].partition("\nerror: ")[0]  # the other cases would only repeat it
    if "goal solve-requires" in error:
        reason = "Your `requires` refuses these inputs, and callers may pass them."
    else:
        reason = "From your `ensures` alone, a caller can’t tell the right answer. Look for a value of `solve.result` below that it still allows."
    return f"The contract doesn’t settle case {i}: solve({given}). {reason}\n\n{error}"


def _lines(text: str) -> list[str]:
    return [line.rstrip() for line in text.strip().split("\n")]  # where the compiler ends a line


def _scan(body: str, name: str, contract: bool, total: bool) -> None:
    """Refuse a body that ends early, or a module that reaches outside its file."""
    module = name != "solution.rt"
    depth = 0 if module else 1
    body = re.sub(r"#\[derive(?:_where)?\([\w, ]+\)\]", "", body)
    if contract:  # a helper here can have a contract of its own
        body = body.replace("#[total]", "")
    elif module:  # a module of a practice lab may do IO
        body = re.sub(r"#\[(?:total|unconfined)\]", "", body)
    if total:  # each unsafe use is proved
        body = re.sub(r"\bunsafe\b", "", body)
    if module:  # a type's invariant can cite a bound's ghost members
        body = re.sub(r"#\[(?:keyed_by\([\w, ]+\)|never_panics)\]", "", body)
    # Imports and modules with a body stay local, and so do lifetimes and loop labels.
    # `mod name;` would read another file. A quote that is left over is refused.
    body = re.sub(r"""(?:\bb)?'(?:\\(?:x[0-9a-fA-F]{2}|[nrt0'"\\])|[^'\\\n])'""", " 0 ", body)
    body = re.sub(r"'[A-Za-z_]\w*", " ", body)
    body = re.sub(r"\bmod\s+\w+\s*(?=\{)", " ", body)
    for token in _tokens(body):
        if depth < 0:
            break
        if (not depth and not module) or token in ('"', "'", "#", "mod", "extern", "unsafe", "macro_rules"):
            raise CompileError(f"{name}: a module can have functions, types, traits and imports. Leave out other modules, macros, "
                               "extern, unsafe and other attributes, and use // comments." if module
                               else "solution.rt: submit only the body of the supplied function, using // comments.")
        depth += (token == "{") - (token == "}")
    if depth:
        raise CompileError(f"{name}: check the braces of this module." if module
                           else "solution.rt: check the braces of solve and use // comments.")


def _program(source: str, starter: str, inputs: list[list], expected=None) -> str:
    source, files = _split(source)
    starter, given = _split(starter)
    fixed_files = [name for name, text in given.items() if name.startswith("src/") and text.lstrip().startswith(_GIVEN)]
    if starter.lstrip().startswith(_GIVEN) and _lines(source) != _lines(starter):
        raise CompileError("solution.rt: restore the first file, src/main.rt. It is given, so work in the files below it.")
    source, starter = _plain(source), _plain(starter)
    # The contract is stated with the definitions in specs, so only proofs may change. In a lab
    # with an open contract, the definitions are the learner's too, and the callers test both.
    if files.keys() != given.keys():
        raise CompileError("solution.rt: keep the starter’s //@ lines.")
    for name in ("specs/Lib.antt", "specs/Allows.antt", *fixed_files):
        if _lines(files.get(name, "")) != _lines(given.get(name, "")) and (
                name != "specs/Lib.antt" or not _open(_header(starter))):
            raise CompileError(f"solution.rt: restore the starter’s {name}. " + (
                "It is given, so work in the other files." if name in fixed_files else "Edit the function and the proofs."))
    header, fixed = _header(source), _header(starter)
    end = "contract" if _open(fixed) else 0  # an open contract is the learner's to write
    kept = [_tokens(h.string[h.start():h.start(end) if end else h.end()]) for h in (header, fixed)]
    if kept[0] != kept[1]:
        if header["crate"] != fixed["crate"] and _tokens(header["crate"] or "") != _tokens(fixed["crate"] or ""):
            raise CompileError("solution.rt: keep the starter’s mod and use lines above solve. Write your own use lines inside solve.")
        raise CompileError("solution.rt: restore the starter’s signature and contract.")
    # Local helpers in practice labs stay inside solve. No extra top-level
    # item can redefine a name in a contract or replace the test driver.
    _scan(source[header.end():], "solution.rt", _contract(fixed), bool(fixed["total"]))
    for name in files:
        if name.startswith("src/"):
            files[name] = _plain(files[name], name)
            _scan(files[name], name, _contract(fixed), bool(fixed["total"]))
    kinds, mode = _interface(fixed)
    lines = [source]
    if mode == "tcp":
        lines.append(_TCP_DRIVER)
    callers = len(lines)  # above main, so that the compiler reports a contract that says too little first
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
        if _open(fixed) and expected:
            lines.insert(callers + i, _caller(i, mode, args, expected(i)))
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
    return "\n".join([*lines, "}", "", *(f"//@ {name}{text}" for name, text in files.items())])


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
        detail = re.sub(r"\blab/(?=proofs/|specs/|src/)", "", (done.stdout + done.stderr).replace("lab/src/main.rt", "solution.rt"))
        # The compiler puts the first mistake first. A program that fails says why at the end.
        detail = detail[:12000] if phase in ("theorem", "verdict") else detail[-12000:]
        raise CompileError(f"Rattle {phase} failed ({done.returncode})\n{detail}")
    return done.stdout


def _locate(detail: str, source: str) -> str:
    """Add the line in the submitted source after each place in one of the files that follow the root."""
    first = {}
    for part in _SECTION.finditer(source):
        text = source[part.end():]
        blank = text[:len(text) - len(text.lstrip("\r\n"))].count("\n")
        first[part[1]] = source.count("\n", 0, part.end()) + blank
    return re.sub(r"\b((?:specs|proofs)/\w+\.antt|src/\w+\.rt):(\d+):(\d+)", lambda m: (
        f"{m[0]} (solution.rt:{first[m[1]] + int(m[2])}:{m[3]})" if m[1] in first else m[0]), detail)


def _verify(program: str, work: Path, source: str | None = None) -> Path:
    # Replay the two exact compiler steps of a proved baseline rattle_binary.
    # Only immutable inputs come from the image, never the lab theorem or verdict.
    for entry in (ROOT / "inputs").iterdir():
        (work / entry.name).symlink_to(entry)
    source = source or program
    program, files = _split(program)
    (work / "lab/src").mkdir(parents=True)
    (work / "lab/src/main.rt").write_text(program)
    for name in [name for name in files if name.startswith("src/")]:
        # The same number of lines as in the editor, so that a place can be found again.
        (work / "lab" / name).write_text(files.pop(name).lstrip("\r\n"))
    options = []
    if files:
        shutil.copytree(ROOT / "proofs", work / "lab/proofs")
        (work / "lab/specs").mkdir()
        for name, text in files.items():
            (work / "lab" / name).write_text(text.lstrip("\r\n"))
            folder, _, file = name.partition("/")
            if name != "proofs/Lib.antt":  # the image's own actions already name it
                options += ["--spec" if folder == "specs" else "--antt", f"{file}=lab/{name}"]
    else:
        (work / "lab/proofs").symlink_to(ROOT / "proofs")
    actions = json.loads((ROOT / "actions.json").read_text())
    for step in ("theorem", "verdict"):
        args = actions[step]
        if args[0] != step or "--unproved" in args or "--checked-logic" not in args:
            raise CompileError("Invalid Rattle proof actions in worker image")
        print(f"Rattle · checking {step}", flush=True)
        try:
            _invoke([str(ROOT / "rattle"), step, *(options if step == "theorem" else []), *args[1:]], work, 110)
        except CompileError as exc:
            raise CompileError(_locate(str(exc), source)) from None
        if not (work / f"dock.{step}").is_file():
            raise CompileError(f"Rattle did not produce the {step}")
    return work / "dock.verdict"


def grade(problem, solution: Path, inputs: list[list]) -> list[dict]:
    if not available():
        raise CompileError("Needs the native Rattle grader on x86-64 Linux with AVX2.")
    starter = (problem.directory / "starter" / "solution.rt").read_text()
    source = solution.read_text()
    fixed = _header(_plain(_split(starter)[0]))

    def expected(i: int):
        try:
            return problem.reference(*inputs[i])
        except ValueError as exc:
            raise CompileError(f"case {i + 1}: invalid input: {exc}") from exc

    program = _program(source, starter, inputs, expected)
    # Invalid custom inputs must never turn into unsatisfied caller obligations.
    for i in range(len(inputs)):
        expected(i)
    with tempfile.TemporaryDirectory(prefix="rattle-") as folder:
        try:
            binary = _verify(program, Path(folder), source)
        except CompileError as exc:
            raise CompileError(_contract_hint(str(exc), inputs) if _open(fixed) else str(exc)) from None
        print("Rattle · proof checked, running the verified executable", flush=True)
        rows = _invoke([str(binary)], Path(folder), 30).splitlines()
    if len(rows) != len(inputs):
        raise CompileError("Malformed output from the Rattle test driver")
    _, mode = _interface(fixed)
    return [{"result": _result(row, mode)} for row in rows]
