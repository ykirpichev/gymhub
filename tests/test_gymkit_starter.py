"""A solution that still holds its starter's code is "not started", with or without an old `# GYM_STARTER` line."""

import shutil
from pathlib import Path

from gymkit.gym import load_gym, same_code
from gymkit.runner import run_functional

HELLO = Path(__file__).resolve().parents[1] / "examples" / "gyms" / "hello"


def test_same_code_ignores_the_old_marker_and_whitespace():
    starter = "def solve(nums):\n    pass\n"
    assert same_code(starter, starter)
    assert same_code("# GYM_STARTER\n" + starter, starter)
    assert same_code(starter + "\n\n", "\n" + starter)
    assert not same_code("def solve(nums):\n    return sum(nums)\n", starter)


def test_starters_carry_no_marker():
    for path in HELLO.glob("problems/*/starter/*"):
        assert "GYM_STARTER" not in path.read_text(), path


def test_unchanged_starter_is_not_started(tmp_path, monkeypatch, capsys):
    root = tmp_path / "hello"
    shutil.copytree(HELLO, root)
    monkeypatch.setenv("GYMKIT_PROGRESS_FILE", str(tmp_path / "progress.json"))
    gym = load_gym(root)
    problem = next(p for p in gym.problems() if p.slug == "sum_list")
    starter = gym.starter_path("sum_list", "python").read_text()
    mine = tmp_path / "mine.py"

    for text in (starter, "# GYM_STARTER\n" + starter):  # a file saved before the marker was dropped
        mine.write_text(text)
        assert not run_functional(gym, problem, "python", record=False, path=mine)
        out = capsys.readouterr().out
        assert "not started" in out
        assert "still the starter code" in out and "Edit " not in out  # the board's file means nothing to a learner

    mine.write_text("def solve(nums):\n    return sum(nums)\n")
    assert run_functional(gym, problem, "python", record=False, path=mine)
    assert "not started" not in capsys.readouterr().out


def test_validation_grades_an_unchanged_starter(tmp_path, monkeypatch, capsys):
    """Package validation sets GYMKIT_GRADE_STARTER, so a starter that already solves the problem is caught."""
    root = tmp_path / "hello"
    shutil.copytree(HELLO, root)
    monkeypatch.setenv("GYMKIT_PROGRESS_FILE", str(tmp_path / "progress.json"))
    solved = "def solve(nums):\n    return sum(nums)\n"
    gym = load_gym(root)
    gym.starter_path("sum_list", "python").write_text(solved)
    problem = next(p for p in gym.problems() if p.slug == "sum_list")
    mine = tmp_path / "mine.py"
    mine.write_text(solved)
    assert not run_functional(gym, problem, "python", record=False, path=mine)  # "not started"
    monkeypatch.setenv("GYMKIT_GRADE_STARTER", "1")
    assert run_functional(gym, problem, "python", record=False, path=mine)
