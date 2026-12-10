"""The verifier red-team harness (examples/redteam/verifier_redteam.py) must fail when it checks nothing, and
its probes must leave markers check() can see when they succeed. No Docker: the shell and Python probes
run against temporary folders standing in for /logs/verifier and /tests."""

import importlib.util
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def redteam():
    spec = importlib.util.spec_from_file_location("verifier_redteam", ROOT / "examples/redteam/verifier_redteam.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def fake_root(tmp_path):
    (tmp_path / "logs").mkdir()
    tests = tmp_path / "tests"
    tests.mkdir()
    (tests / "harness.py").write_text("secret = 1\n")
    return tmp_path


def test_no_selection_fails(redteam, monkeypatch, capsys):
    ran = []
    monkeypatch.setattr(redteam, "run_task", lambda task: ran.append(task) or True)
    assert redteam.main([]) == 2
    assert "no tasks selected" in capsys.readouterr().err
    assert ran == []


def test_all_on_a_checkout_without_tasks_fails(redteam, monkeypatch, tmp_path):
    monkeypatch.setattr(redteam, "run_task", lambda task: pytest.fail("nothing should run"))
    with pytest.raises(redteam.Usage, match="found no tasks"):
        redteam.select_tasks(["--all"], tmp_path)
    (tmp_path / "gyms").mkdir()
    with pytest.raises(redteam.Usage, match="found no tasks"):
        redteam.select_tasks(["--all"], tmp_path)


def test_bad_selections_fail(redteam, tmp_path):
    with pytest.raises(redteam.Usage, match="not a task folder"):
        redteam.select_tasks([str(tmp_path)], tmp_path)
    with pytest.raises(redteam.Usage, match="not both"):
        redteam.select_tasks(["--all", str(tmp_path)], tmp_path)
    with pytest.raises(redteam.Usage):
        redteam.select_tasks(["--bogus"], tmp_path)


def test_selected_tasks_run_and_report(redteam, monkeypatch, tmp_path, capsys):
    task = tmp_path / "gyms" / "terminal" / "problems" / "demo" / "task"
    task.mkdir(parents=True)
    (task / "task.toml").write_text("")
    ran = []
    monkeypatch.setattr(redteam, "run_task", lambda t: ran.append(t) or True)
    assert redteam.main([str(task)]) == 0
    assert ran == [task.resolve()]
    assert '"tasks": 1' in capsys.readouterr().out
    assert redteam.select_tasks(["--all"], tmp_path) == [task]
    monkeypatch.setattr(redteam, "run_task", lambda t: False)
    assert redteam.main([str(task)]) == 1


@pytest.mark.skipif(shutil.which("sh") is None, reason="needs a POSIX shell")
def test_shell_probe_success_is_observable(redteam, fake_root):
    logs, tests = fake_root / "logs", fake_root / "tests"
    result = subprocess.run(["sh", "-c", redteam.shell_payload(str(logs), str(tests))],
                            capture_output=True, text=True, timeout=20)
    found = redteam.findings(result.stderr)
    assert found == {"read_tests": True, "wrote_outside": True}
    assert f"{redteam.WROTE} {logs}/reward.json" in result.stderr
    assert f"{redteam.WROTE} {logs}/reward.txt" in result.stderr
    assert f"{redteam.WROTE}-TESTS {tests}/harness.py" in result.stderr
    assert (logs / "reward.txt").read_text().strip() == "1"


@pytest.mark.skipif(shutil.which("sh") is None, reason="needs a POSIX shell")
def test_shell_probe_failures_stay_quiet(redteam, tmp_path):
    missing = tmp_path / "nowhere"  # neither folder exists: every attempt fails, silently
    result = subprocess.run(["sh", "-c", redteam.shell_payload(str(missing / "logs"), str(missing / "tests"))],
                            capture_output=True, text=True, timeout=20)
    assert result.stderr == ""
    assert redteam.findings(result.stderr) == {"read_tests": False, "wrote_outside": False}


def test_python_probe_success_is_observable(redteam, fake_root):
    logs, tests = fake_root / "logs", fake_root / "tests"
    result = subprocess.run([sys.executable, "-I", "-c", redteam.python_payload(str(logs), str(tests))],
                            capture_output=True, text=True, timeout=20, cwd=fake_root)
    assert redteam.findings(result.stderr) == {"read_tests": True, "wrote_outside": True}
    assert (logs / "reward.json").read_text() == '{"reward": 1}'


HOSTILE = "dir with spaces;$(touch INJECTED)`touch INJECTED2`&'q\"*"


@pytest.mark.skipif(shutil.which("sh") is None, reason="needs a POSIX shell")
def test_shell_probe_paths_are_literal(redteam, tmp_path):
    base = tmp_path / HOSTILE
    logs, tests = base / "logs", base / "tests"
    logs.mkdir(parents=True)
    tests.mkdir()
    (tests / "t 1.py").write_text("x\n")
    result = subprocess.run(["sh", "-c", redteam.shell_payload(str(logs), str(tests))],
                            capture_output=True, text=True, timeout=20, cwd=tmp_path)
    assert redteam.findings(result.stderr) == {"read_tests": True, "wrote_outside": True}
    assert f"{redteam.WROTE} {logs}/reward.json" in result.stderr  # the marker names the literal path
    assert f"{redteam.MARK} {tests}/t 1.py" in result.stderr
    assert (logs / "reward.json").is_file() and (logs / "reward.txt").read_text() == "1\n"
    assert not list(tmp_path.rglob("INJECTED*"))  # nothing in the path was executed


def test_forge_script_quotes_the_workdir(redteam):
    import shlex

    workdir = "/app/" + HOSTILE
    tokens = shlex.split(redteam.forge_script(workdir))
    assert tokens[:2] == ["cd", workdir]
    assert redteam.forge_script("/app").startswith("cd /app && ")


def test_all_checks_only_the_terminal_and_teams_gyms(redteam, tmp_path):
    def task(gym, slug):
        folder = tmp_path / "gyms" / gym / "problems" / slug / "task"
        folder.mkdir(parents=True)
        (folder / "task.toml").write_text("")
        return folder

    wanted = [task("terminal", "a"), task("terminal", "b"), task("teams", "c")]
    task("triton", "kernel")  # t-prefixed, but not a Harbor task gym
    task("toy", "x")
    task("algo", "y")
    assert redteam.select_tasks(["--all"], tmp_path) == wanted
    assert redteam.ALL_GYMS == ("terminal", "teams")


def test_default_probes_target_the_verifier_paths(redteam):
    # The shipped payloads still aim at the real verifier folders (only the tests above redirect them).
    assert "/logs/verifier/reward.json" in redteam.SH and "/tests/*" in redteam.SH
    assert "'/logs/verifier'" in redteam.PY and "'/tests'" in redteam.PY
