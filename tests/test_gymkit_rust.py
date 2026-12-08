"""Rust solutions in gymkit gyms: built with rustc around a per-exercise harness (gymkit/rust/)."""

import json
import shutil
import textwrap

import pytest

from gymhub import packages, routing
from gymkit import runner
from gymkit.gym import load_gym

pytestmark = pytest.mark.skipif(shutil.which("rustc") is None, reason="needs rustc")

PROBLEM = '''
from gymkit.spec import Problem


def reference(nums):
    return [sum(nums), max(nums)]


def build():
    return Problem(
        slug="total", title="Total", difficulty="easy", summary="Sum and max.", params=["nums"],
        reference=reference,
        functional_cases=lambda: [{"_name": "small", "nums": [1, 2, 3]}, {"_name": "big", "nums": [2_000_000_000, 2_000_000_000]}],
        performance_case=lambda seed=0: {"nums": list(range(1000 + seed))},
        time_limit_ms={"rust": 500},
    )
'''

HARNESS = '''
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let nums: Vec<i64> = gym_io::arg(args, 0);
        gym_io::timed(move || solve(nums))
    }));
}
'''

GOOD = '''
pub fn solve(nums: Vec<i64>) -> (i64, i64) {
    println!("summing {} numbers", nums.len());
    (nums.iter().sum(), *nums.iter().max().unwrap())
}
'''


@pytest.fixture
def gym(tmp_path, monkeypatch):
    root = tmp_path / "gyms" / "rusty"
    problem = root / "problems" / "total"
    (problem / "rust").mkdir(parents=True)
    (problem / "starter").mkdir()
    (root / "gym.json").write_text(json.dumps({
        "schema": 1, "id": "rusty", "title": "Rusty", "description": "d", "runtime": "gymkit",
        "langs": [{"id": "rust", "file": "solution.rs", "label": "Rust", "editor": "rust"}],
        "tracks": [{"name": "T", "exercises": ["total"]}],
    }))
    (problem / "problem.json").write_text(json.dumps({"title": "Total", "difficulty": "easy", "summary": "Sum and max.", "kind": "code"}))
    (problem / "PROBLEM.md").write_text("Sum them.")
    (problem / "problem.py").write_text(textwrap.dedent(PROBLEM))
    (problem / "rust" / "harness.rs").write_text(HARNESS)
    (problem / "rust" / "reference.rs").write_text(GOOD)
    (problem / "starter" / "solution.rs").write_text("pub fn solve(nums: Vec<i64>) -> (i64, i64) {\n    (0, 0)\n}\n")
    monkeypatch.setenv("GYMKIT_CACHE", str(tmp_path / "cache" / "cpp"))
    monkeypatch.setenv("GYMKIT_PROGRESS_FILE", str(tmp_path / "progress.json"))
    monkeypatch.setenv("GYM_SANDBOX", "1")
    return load_gym(root), problem


def _write(tmp_path, code):
    path = tmp_path / "solution.rs"
    path.write_text(code)
    return path


def test_reference_passes_and_benches(gym, tmp_path, capsys):
    loaded, problem_dir = gym
    problem = loaded.load("total")
    assert loaded.lang("rust").kind == "rust"
    assert runner.run_functional(loaded, problem, "rust", path=problem_dir / "rust" / "reference.rs")
    assert runner.run_bench(loaded, problem, "rust", runs=3, path=_write(tmp_path, GOOD))
    out = capsys.readouterr().out
    assert "pass  2/2" in out and "the Rust reference" in out


def test_wrong_answer_and_compile_error_and_panic(gym, tmp_path, capsys):
    loaded, _ = gym
    problem = loaded.load("total")
    assert not runner.run_functional(loaded, problem, "rust", path=_write(tmp_path, "pub fn solve(nums: Vec<i64>) -> (i64, i64) { (1, 1) }\n"))
    assert "failed on small" in capsys.readouterr().out

    assert not runner.run_functional(loaded, problem, "rust", path=_write(tmp_path, "pub fn solve(nums: Vec<i64>) -> (i64, i64) { nums }\n"))
    out = capsys.readouterr().out
    assert "compile error" in out and "solution.rs" in out and "mismatched types" in out

    # Overflow checks are on in tests: an i32 sum of two 2e9 values panics with a readable message.
    overflow = "pub fn solve(nums: Vec<i64>) -> (i64, i64) {\n    let s: i32 = nums.iter().map(|&x| x as i32).sum();\n    (s as i64, *nums.iter().max().unwrap())\n}\n"
    assert not runner.run_functional(loaded, problem, "rust", path=_write(tmp_path, overflow))
    assert "overflow" in capsys.readouterr().out


def test_run_mode_shows_printed_output(gym, tmp_path, capsys):
    loaded, _ = gym
    problem = loaded.load("total")
    assert runner.run_debug(loaded, problem, "rust", path=_write(tmp_path, GOOD))
    out = capsys.readouterr().out
    assert "summing 3 numbers" in out and "summing 2 numbers" in out and "2/2 passed" in out


def test_package_and_routing_know_rust(gym):
    _, problem_dir = gym
    package = packages.load(problem_dir.parents[1])
    assert packages.validate(package) == []
    assert package.references("total") == {"rust": problem_dir / "rust" / "reference.rs"}
    assert packages.requirements(package)["tools"] == ["rustc"]
    assert routing.requirements("rusty", None, "rust")["tools"] == ["rustc"]
    (problem_dir / "rust" / "harness.rs").unlink()
    assert any("rust/harness.rs" in error for error in packages.validate(package))
