"""Course checks that run at once must not fight over the CPU (gymhub/runner/validate.py)."""

import json
import subprocess

import pytest

from gymhub.runner import validate

NAMES = ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS")


@pytest.fixture
def grader_env(monkeypatch, tmp_path):
    """The environment a grader gets, without running one."""
    for name in NAMES:
        monkeypatch.delenv(name, raising=False)
    seen = {}

    def run(command, **options):
        seen.update(options["env"])
        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr(validate.subprocess, "run", run)

    def grade(**options):
        seen.clear()
        validate._test(tmp_path, "add", "python", tmp_path / "solution.py", tmp_path, **options)
        return {name: seen.get(name) for name in NAMES}

    return grade


def test_graders_that_run_at_once_get_one_thread_each(grader_env):
    assert set(grader_env(parallel=4).values()) == {"1"}


def test_a_grader_that_runs_alone_keeps_every_core(grader_env):
    assert set(grader_env(parallel=1).values()) == {None}


def test_a_thread_count_set_on_the_machine_wins(grader_env, monkeypatch):
    monkeypatch.setenv("OMP_NUM_THREADS", "2")
    assert grader_env(parallel=4)["OMP_NUM_THREADS"] == "2"


@pytest.mark.parametrize("jobs", [1, 3])
def test_validate_tells_each_grader_how_many_run_at_once(jobs, monkeypatch, tmp_path):
    meta = {"schema": 1, "id": "tiny", "title": "Tiny", "runtime": "gymkit", "description": "One exercise.",
            "langs": [{"id": "python", "label": "Python", "file": "solution.py", "editor": "python"}],
            "tracks": [{"name": "All", "exercises": ["add"]}]}
    folder = tmp_path / "problems" / "add"
    for name in ("starter", "solution"):
        (folder / name).mkdir(parents=True)
    (tmp_path / "gym.json").write_text(json.dumps(meta))
    (folder / "problem.json").write_text(json.dumps({"slug": "add", "title": "Add", "difficulty": "easy", "summary": "Add."}))
    (folder / "PROBLEM.md").write_text("Add two numbers.\n")
    (folder / "starter" / "solution.py").write_text("def solve(a, b):\n    raise NotImplementedError\n")
    (folder / "solution" / "solution.py").write_text("def solve(a, b):\n    return a + b\n")
    (folder / "problem.py").write_text(
        "from gymkit.spec import Problem\n\n\ndef build():\n"
        "    return Problem(slug='add', title='Add', difficulty='easy', summary='Add.', params=['a', 'b'],\n"
        "                   reference=lambda a, b: a + b, functional_cases=lambda: [{'a': 1, 'b': 2}])\n")
    seen = []

    def grade(root, slug, lang, file, scratch, runtime, parallel):
        seen.append(parallel)
        return file.parent.name == "solution", ""

    monkeypatch.setenv("GYMHUB_VALIDATE_JOBS", str(jobs))
    monkeypatch.setattr(validate, "_test", grade)
    result = validate.validate(tmp_path)
    assert result["ok"], result["checks"]
    assert seen == [jobs, jobs]
