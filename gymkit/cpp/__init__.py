"""Compile and run C++ solutions through a per-exercise harness (problems/<slug>/cpp/harness.cpp).

The harness `#include "solution.cpp"`, converts JSON arguments to C++ types, and times only the
user's call. Builds are cached by content hash under .cache/gymkit/cpp/.

Tests run under AddressSanitizer and UBSan. A harness with the line `// gymkit: sanitize=thread` (labs
about threads) runs under ThreadSanitizer instead, so a data race fails the test; the two cannot be combined.
A harness with the line `// gymkit: check=leaks` also fails when memory is still allocated, and unreachable, at exit.
"""

import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
CACHE = Path(os.environ["GYMKIT_CACHE"]) if os.environ.get("GYMKIT_CACHE") else REPO / ".cache" / "gymkit" / "cpp"
CXX = os.environ.get("GYMKIT_CXX", "g++")

# Tests: catch out-of-bounds access and undefined behaviour with readable messages.
TEST_FLAGS = ["-std=c++20", "-O1", "-g", "-fsanitize=address,undefined", "-fno-omit-frame-pointer", "-D_GLIBCXX_ASSERTIONS"]
THREAD_FLAGS = ["-std=c++20", "-O1", "-g", "-fsanitize=thread", "-fno-omit-frame-pointer", "-D_GLIBCXX_ASSERTIONS",
                "-include", "thread_checks.hpp"]
THREAD_MARK = re.compile(r"^// gymkit: sanitize=thread$", re.MULTILINE)
LEAK_MARK = re.compile(r"^// gymkit: check=leaks$", re.MULTILINE)
# LeakSanitizer stops the program with ptrace to look for pointers. Where that is not allowed it gives up at exit,
# after every case has printed its result.
LEAK_NO_CHECK = "LeakSanitizer has encountered a fatal error"
# ThreadSanitizer reserves fixed address ranges. Under strong address randomization (vm.mmap_rnd_bits above 28)
# it sometimes aborts at start, before main; another start gets other addresses.
THREAD_NO_START = "FATAL: ThreadSanitizer:"
THREAD_STARTS = 30
BENCH_FLAGS = ["-std=c++20", "-O2", "-DNDEBUG"]


class CompileError(Exception):
    pass


class RunError(Exception):
    pass


def harness_path(problem_dir: Path) -> Path:
    return problem_dir / "cpp" / "harness.cpp"


def reference_path(problem_dir: Path) -> Path:
    return problem_dir / "cpp" / "reference.cpp"


def build(problem_dir: Path, solution: Path, mode: str) -> Path:
    """Compile harness + solution. Return the executable."""
    harness = harness_path(problem_dir)
    if not harness.is_file():
        raise CompileError(f"{problem_dir.name} has no C++ harness")
    if mode != "test":
        return _build(harness, solution, BENCH_FLAGS)
    if not THREAD_MARK.search(harness.read_text()):
        return _build(harness, solution, TEST_FLAGS)
    try:
        exe = _build(harness, solution, THREAD_FLAGS)
        run(exe, [], timeout=60)
        return exe
    except RunError:
        pass
    except CompileError as exc:
        if not re.search(r"cannot find \S*tsan", str(exc)):
            raise
    print("  note: ThreadSanitizer does not run on this machine, so data races were not checked")
    return _build(harness, solution, TEST_FLAGS)


def _build(harness: Path, solution: Path, flags: list[str]) -> Path:
    digest = hashlib.sha256()
    for part in (harness.read_bytes(), solution.read_bytes(), (HERE / "gym_io.hpp").read_bytes(), (HERE / "thread_checks.hpp").read_bytes(), " ".join([CXX, *flags]).encode()):
        digest.update(part)
        digest.update(b"\0")
    out_dir = CACHE / digest.hexdigest()[:20]
    exe = out_dir / "main"
    if exe.is_file():
        return exe
    out_dir.mkdir(parents=True, exist_ok=True)
    # Compile from a private copy so the harness's `#include "solution.cpp"` finds exactly this file.
    with tempfile.TemporaryDirectory(dir=out_dir) as work:
        shutil.copy2(solution, Path(work) / "solution.cpp")
        command = [CXX, *flags, "-fdiagnostics-color=never", "-I", str(HERE), "-iquote", work, "-o", str(exe) + ".tmp", str(harness)]
        result = subprocess.run(command, capture_output=True, text=True, timeout=300)
        if result.returncode != 0:
            text = result.stderr.replace(str(Path(work) / "solution.cpp"), solution.name)
            raise CompileError(_trim_compile_errors(text))
    os.replace(str(exe) + ".tmp", exe)
    return exe


def _trim_compile_errors(text: str, limit: int = 40) -> str:
    lines = [line for line in text.splitlines() if line.strip()]
    # Errors in the user's file first; template noise from headers is rarely useful.
    mine = [line for line in lines if line.startswith("solution.cpp")]
    chosen = mine if mine else lines
    out = chosen[:limit]
    if len(chosen) > limit:
        out.append(f"... {len(chosen) - limit} more lines")
    return "\n".join(out)


def checks_leaks(problem_dir: Path) -> bool:
    return bool(LEAK_MARK.search(harness_path(problem_dir).read_text()))


def run(exe: Path, cases: list[list], timeout: float, capture_dir: Path | None = None, leaks: bool = False) -> list[dict]:
    """Run the harness on argument lists. Raises RunError on crash or timeout, with the results so far.

    With `capture_dir`, case i's printed output is also kept in <capture_dir>/case-<i>.txt, so it
    can be shown even when that case crashes the program. With `leaks`, memory that was never freed is an error
    too; its `results` hold every case, because leaks are only looked for once the program ends.
    """
    payload = json.dumps({"cases": cases})
    deadline = time.monotonic() + timeout
    for attempt in range(1, THREAD_STARTS + 1):
        try:
            return _run_once(exe, payload, max(0.1, deadline - time.monotonic()), timeout, capture_dir, leaks)
        except RunError as exc:
            if attempt == THREAD_STARTS or not getattr(exc, "no_start", False):
                raise
    raise AssertionError("unreachable")


def _run_once(exe: Path, payload: str, timeout: float, total: float, capture_dir: Path | None, leaks: bool = False) -> list[dict]:
    env = {**os.environ, "ASAN_OPTIONS": f"detect_leaks={int(leaks)}:abort_on_error=0:handle_abort=1:symbolize=1", "UBSAN_OPTIONS": "print_stacktrace=1:halt_on_error=1",
           "TSAN_OPTIONS": "halt_on_error=1:exitcode=66"}
    if capture_dir is not None:
        env["GYMKIT_CAPTURE_DIR"] = str(capture_dir)
    process = subprocess.Popen(
        [str(exe)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, errors="replace", env=env,
        start_new_session=True,
    )
    try:
        stdout, stderr = process.communicate(payload, timeout=timeout)
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL)
        stdout, stderr = process.communicate()
        error = RunError(f"did not finish within {total:g} s (all cases together); this case was still running")
        error.results = _parse(stdout)
        error.timed_out = True
        raise error
    results = _parse(stdout)
    if process.returncode != 0 and leaks and LEAK_NO_CHECK in stderr:
        print("  note: LeakSanitizer does not run on this machine, so memory leaks were not checked")
        return results
    if process.returncode != 0:
        code = process.returncode
        found = re.search(r"WARNING: ThreadSanitizer: ([^(\n]+)", stderr)
        if found and "data race" in found.group(1):
            error = RunError("data race: two threads used the same memory without synchronization, and at least one wrote it\n"
                             + _trim_race(stderr))
        elif "ERROR: LeakSanitizer: detected memory leaks" in stderr:
            error = RunError("memory leak: the program ended without freeing memory it allocated\n" + _trim_leaks(stderr))
        elif found:
            error = RunError(f"ThreadSanitizer: {found.group(1).strip()}\n" + _trim_race(stderr))
        else:
            reason = f"killed by {signal.Signals(-code).name}" if code < 0 else f"exited with code {code}"
            error = RunError(f"the program crashed ({reason})\n" + _trim_runtime_errors(stderr))
        error.results = results
        error.timed_out = False
        error.no_start = not results and THREAD_NO_START in stderr
        raise error
    return results


def _parse(stdout: str) -> list[dict]:
    results = []
    for line in stdout.splitlines():
        line = line.strip()
        if line.startswith("{"):
            try:
                results.append(json.loads(line))
            except json.JSONDecodeError:
                break
    return results


def _trim_race(stderr: str, limit: int = 25) -> str:
    """The first report: who accessed the memory or took the locks, and where in the learner's file."""
    keep = []
    for line in stderr.split("SUMMARY: ThreadSanitizer", 1)[0].splitlines():
        line = re.sub(r"\S*/solution\.cpp", "solution.cpp", line)
        line = re.sub(r" \(\S+\+0x[0-9a-f]+\)( \(BuildId: \w+\))?$", "", line)
        if "solution.cpp" in line or re.match(r"  \S.*\b(by (main )?thread|created by|acquired)\b", line):
            keep.append(line)
    return "\n".join(keep[:limit])


def _trim_leaks(stderr: str, limit: int = 3) -> str:
    """The total, then for the first few leaks their size and the learner's lines that allocated them."""
    keep, leaks = [], 0
    for line in stderr.splitlines():
        if re.match(r"(Direct|Indirect) leak of", line):
            leaks += 1
            if leaks <= limit:
                keep.append("  " + line.split(" allocated from:")[0] + ", allocated at:")
        elif "/solution.cpp" in line and 0 < leaks <= limit:
            keep.append("  " + re.sub(r"\S*/solution\.cpp", "solution.cpp", line))
    total = re.search(r"SUMMARY: \w+: (.*)", stderr)
    return "\n".join(([f"  {total[1]}"] if total else []) + keep[:25])


def _trim_runtime_errors(stderr: str, limit: int = 25) -> str:
    # Builds compile a private copy of the solution; show it as plain solution.cpp.
    stderr = re.sub(r"\S*/solution\.cpp", "solution.cpp", stderr)
    lines = [line for line in stderr.splitlines() if line.strip()]
    keep = []
    for line in lines:
        if "solution.cpp" in line or "ERROR" in line or "runtime error" in line or "SUMMARY" in line or "Assertion" in line or "Error" in line:
            keep.append(line.strip())
    keep = keep or lines
    return "\n".join(f"  {line}" for line in keep[:limit])
