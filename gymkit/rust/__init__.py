"""Compile and run Rust solutions through a per-exercise harness (problems/<slug>/rust/harness.rs).

The harness declares `mod gym_io;` and `include!("solution.rs")`, converts JSON arguments to Rust
types, and times only the user's call. It speaks the same protocol as the C++ harness, so running it
is gymkit.cpp.run. Only `rustc` and the standard library: no cargo, no crates, no network.
Builds are cached by content hash under .cache/gymkit/rust/.

Tests build with debug assertions and overflow checks (an overflowing `i32` panics with a readable
message, as the C++ tests catch undefined behaviour); benchmarks build with -O.
"""

import hashlib
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from gymkit import cpp
from gymkit.cpp import CompileError, RunError  # noqa: F401  (one error type for every compiled language)

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
CACHE = (Path(os.environ["GYMKIT_CACHE"]).parent / "rust") if os.environ.get("GYMKIT_CACHE") else REPO / ".cache" / "gymkit" / "rust"
RUSTC = os.environ.get("GYMKIT_RUSTC", "rustc")

COMMON = ["--edition", "2021", "--crate-type", "bin", "-A", "warnings", "--color", "never"]
TEST_FLAGS = [*COMMON, "-C", "opt-level=1", "-C", "debug-assertions=on", "-C", "overflow-checks=on", "-g"]
BENCH_FLAGS = [*COMMON, "-C", "opt-level=3", "-C", "debug-assertions=off", "-C", "overflow-checks=off"]

SOLUTION = "solution.rs"


def harness_path(problem_dir: Path) -> Path:
    return problem_dir / "rust" / "harness.rs"


def reference_path(problem_dir: Path) -> Path:
    return problem_dir / "rust" / "reference.rs"


def build(problem_dir: Path, solution: Path, mode: str) -> Path:
    """Compile harness + solution. Return the executable."""
    harness = harness_path(problem_dir)
    if not harness.is_file():
        raise CompileError(f"{problem_dir.name} has no Rust harness")
    flags = TEST_FLAGS if mode == "test" else BENCH_FLAGS
    digest = hashlib.sha256()
    for part in (harness.read_bytes(), solution.read_bytes(), (HERE / "gym_io.rs").read_bytes(), " ".join([RUSTC, *flags]).encode()):
        digest.update(part)
        digest.update(b"\0")
    out_dir = CACHE / digest.hexdigest()[:20]
    exe = out_dir / "main"
    if exe.is_file():
        return exe
    out_dir.mkdir(parents=True, exist_ok=True)
    # Compile in a private folder that holds exactly harness.rs, gym_io.rs and this solution.rs,
    # so rustc's messages name the files the learner knows.
    with tempfile.TemporaryDirectory(dir=out_dir) as work:
        shutil.copy2(harness, Path(work) / "harness.rs")
        shutil.copy2(HERE / "gym_io.rs", Path(work) / "gym_io.rs")
        shutil.copy2(solution, Path(work) / SOLUTION)
        command = [RUSTC, *flags, "-o", str(exe) + ".tmp", "harness.rs"]
        try:
            result = subprocess.run(command, capture_output=True, text=True, timeout=300, cwd=work)
        except FileNotFoundError as exc:
            raise CompileError("rustc was not found: this machine cannot build Rust solutions") from exc
        if result.returncode != 0:
            raise CompileError(_trim_compile_errors(result.stderr))
    os.replace(str(exe) + ".tmp", exe)
    return exe


def _trim_compile_errors(text: str, limit: int = 60) -> str:
    """rustc's messages, the ones about solution.rs first (an error block runs to the next blank line)."""
    blocks = [block.strip("\n") for block in re.split(r"\n(?=error|warning)", text) if block.strip()]
    blocks = [block for block in blocks if not block.startswith("warning")]
    mine = [block for block in blocks if SOLUTION in block]
    chosen = mine or blocks
    lines = "\n".join(chosen).splitlines()
    out = lines[:limit]
    if len(lines) > limit:
        out.append(f"... {len(lines) - limit} more lines")
    return "\n".join(out)


def run(exe: Path, cases: list[list], timeout: float, capture_dir: Path | None = None) -> list[dict]:
    """Same protocol as the C++ harness (gymkit.cpp.run)."""
    return cpp.run(exe, cases, timeout, capture_dir)
