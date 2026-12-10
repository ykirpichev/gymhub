"""examples/terminal-bench/harbor_parity.py without Docker or Harbor: how Harbor's output is parsed, what
counts as a harness error, the preflight, and the exit status."""

import importlib.util
import json
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from gymhub.envtasks import terminalbench as tb
from tests.test_envtasks_terminalbench import checkout  # noqa: F401,F811  (fixture)

SPEC = importlib.util.spec_from_file_location("harbor_parity", Path(__file__).parents[1] / "examples/terminal-bench/harbor_parity.py")
hp = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(hp)


def fake_harbor(returncode=0, trials=({"verifier_result": {"rewards": {"reward": 1}}},), extra=None):
    """A stand-in for `harbor run` that writes `trials` as trial result.json files under -o."""
    calls = []

    def run(cmd, **kw):
        calls.append(cmd)
        jobs = Path(cmd[cmd.index("-o") + 1])
        for i, trial in enumerate(trials):
            folder = jobs / "run" / f"trial-{i}"
            folder.mkdir(parents=True)
            (folder / "result.json").write_text(json.dumps(trial))
        (jobs / "run" / "result.json").parent.mkdir(parents=True, exist_ok=True)
        (jobs / "run" / "result.json").write_text(json.dumps({"job": "summary"}))  # the job's own result is ignored
        if extra:
            extra(jobs)
        assert kw["env"]["HARBOR_TELEMETRY"] == "0"
        return SimpleNamespace(returncode=returncode, stdout="", stderr="boom")

    run.calls = calls
    return run


def test_one_trial_with_a_reward_is_a_verdict(tmp_path):
    run = fake_harbor(trials=[{"verifier_result": {"rewards": {"reward": 0}}}])
    assert hp.harbor_verdict(tmp_path, "nop", tmp_path, "t", run=run) == {"status": "failed", "reward": 0.0}
    assert hp.harbor_verdict(tmp_path, "oracle", tmp_path, "t", run=fake_harbor()) == {"status": "passed", "reward": 1.0}
    cmd = run.calls[0]
    assert cmd[:3] == ["harbor", "run", "-p"] and cmd[cmd.index("-a") + 1] == "nop" and cmd[cmd.index("-e") + 1] == "docker"


def test_each_run_gets_a_fresh_folder_so_old_results_never_count(tmp_path):
    run = fake_harbor()
    hp.harbor_verdict(tmp_path, "nop", tmp_path, "same", run=run)
    hp.harbor_verdict(tmp_path, "nop", tmp_path, "same", run=run)  # a second run with the same label
    folders = {cmd[cmd.index("-o") + 1] for cmd in run.calls}
    assert len(folders) == 2


@pytest.mark.parametrize("run, error", [
    (fake_harbor(returncode=1), "exited 1"),
    (fake_harbor(trials=[]), "found 0"),
    (fake_harbor(trials=[{"verifier_result": {"rewards": {"reward": 1}}}] * 2), "found 2"),
    (fake_harbor(trials=[{"verifier_result": None}]), "no finite numeric reward"),
    (fake_harbor(trials=[{"verifier_result": {"rewards": {"reward": True}}}]), "no finite numeric reward"),
    (fake_harbor(trials=[{"verifier_result": {"rewards": {"reward": float("nan")}}}]), "no finite numeric reward"),
    (fake_harbor(trials=[{"verifier_result": {"rewards": {"reward": float("inf")}}}]), "no finite numeric reward"),
    (fake_harbor(trials=[{"verifier_result": {"rewards": {"reward": float("-inf")}}}]), "no finite numeric reward"),
    (fake_harbor(trials=[{"verifier_result": {"rewards": {"reward": 1}}, "exception_info": {"exception_type": "X"}}]), "raised X"),
    (fake_harbor(extra=lambda jobs: (jobs / "run" / "trial-0" / "result.json").write_text("{")), "unreadable"),
])
def test_anything_else_is_a_harness_error_not_a_verdict(tmp_path, run, error):
    with pytest.raises(hp.HarnessError, match=error):
        hp.harbor_verdict(tmp_path, "nop", tmp_path, "t", run=run)


def test_timeout_is_a_harness_error(tmp_path):
    def run(cmd, **kw):
        raise subprocess.TimeoutExpired(cmd, 1)
    with pytest.raises(hp.HarnessError, match="timed out"):
        hp.harbor_verdict(tmp_path, "nop", tmp_path, "t", run=run)


@pytest.fixture
def wrong(tmp_path, monkeypatch):
    folder = tmp_path / "wrong"
    (folder / "good-task").mkdir(parents=True)
    (folder / "good-task" / "empty.sh").write_text("#!/bin/bash\ntrue\n")
    monkeypatch.setattr(hp, "WRONG", folder)
    return folder


def _subset(tmp_path, monkeypatch, reviewed):
    path = tmp_path / "subset.json"
    path.write_text(json.dumps({"reviewed": reviewed}))
    monkeypatch.setattr(hp, "SUBSET", path)


def _verdicts(outcomes):
    """A Harbor stand-in by agent/label: outcomes maps 'nop' / 'oracle' / wrong script stem to a verdict."""
    def verdict(task_dir, agent, work, label):
        key = label.split("-wrong-")[1] if "-wrong-" in label else agent
        outcome = outcomes[key]
        if isinstance(outcome, Exception):
            raise outcome
        return {"status": outcome, "reward": 1.0 if outcome == "passed" else 0.0}
    return verdict


def _check(statuses):
    def check(problem):
        assert (problem / "wrong" / "empty.sh").is_file()  # the same wrong answers reach GymHub's check
        return {"checks": [{"check": name, "status": status, "reward": 1.0 if status == "passed" else 0.0, "log": "x"}
                           for name, status in statuses.items()]}
    return check


AGREE = {"starter": "failed", "reference": "passed", "wrong/empty.sh": "failed"}


def _run(checkout, tmp_path, verdict, check, tasks=("good-task",)):  # noqa: F811
    report, diag = tmp_path / "report.json", tmp_path / "diag.json"
    code = hp.main([str(checkout), str(tmp_path / "work"), str(report), str(diag), *tasks], verdict=verdict, check=check)
    return code, (json.loads(report.read_text()) if report.exists() else None), (json.loads(diag.read_text()) if diag.exists() else None)


def test_a_reviewed_task_that_matches_everywhere_passes(checkout, tmp_path, monkeypatch, wrong):  # noqa: F811
    _subset(tmp_path, monkeypatch, ["good-task"])
    code, report, diag = _run(checkout, tmp_path, _verdicts({"nop": "failed", "oracle": "passed", "empty": "failed"}), _check(AGREE))
    assert code == 0 and report["subset"] == ["good-task"] and report["revision"] == tb.PINNED_COMMIT
    assert diag == {}
    assert all("log" not in row for row in report["tasks"][0]["rows"])  # statuses only in the public report


def test_a_mismatch_keeps_the_task_out_and_fails_when_it_was_reviewed(checkout, tmp_path, monkeypatch, wrong):  # noqa: F811
    _subset(tmp_path, monkeypatch, ["good-task"])
    ours = {**AGREE, "reference": "failed"}  # e.g. a snapshot that drops file modes
    code, report, diag = _run(checkout, tmp_path, _verdicts({"nop": "failed", "oracle": "passed", "empty": "failed"}), _check(ours))
    assert code == 1 and report["subset"] == [] and report["reviewed_missing"] == ["good-task"]
    assert diag["good-task"] == {"reference": "x"}  # verifier output goes to diagnostics only


def test_a_wrong_answer_upstream_accepts_is_not_evidence(checkout, tmp_path, monkeypatch, wrong):  # noqa: F811
    _subset(tmp_path, monkeypatch, ["good-task"])
    lenient = {**AGREE, "wrong/empty.sh": "passed"}
    code, report, _ = _run(checkout, tmp_path, _verdicts({"nop": "failed", "oracle": "passed", "empty": "passed"}), _check(lenient))
    assert code == 1 and report["subset"] == []  # both agree, but a wrong answer must fail


def test_harness_errors_fail_even_without_reviewed_tasks_missing(checkout, tmp_path, monkeypatch, wrong):  # noqa: F811
    _subset(tmp_path, monkeypatch, [])
    code, report, diag = _run(checkout, tmp_path, _verdicts({"nop": hp.HarnessError("harbor exited 1"), "oracle": "passed", "empty": "failed"}), _check(AGREE))
    assert code == 1 and report["harness_errors"] == ["good-task"] and diag["good-task"]["error"]


def test_an_empty_reviewed_list_never_passes(checkout, tmp_path, monkeypatch, wrong):  # noqa: F811
    _subset(tmp_path, monkeypatch, [])
    code, report, _ = _run(checkout, tmp_path, _verdicts({"nop": "failed", "oracle": "passed", "empty": "failed"}), _check(AGREE))
    assert code == 1 and report["subset"] == ["good-task"]


@pytest.mark.parametrize("tasks, reviewed", [
    (["Bad_Name"], []),
    (["../good-task"], []),
    (["no-such-task"], []),
    (["good-task", "good-task"], []),
    (["good-task"], ["needs-pip"]),     # reviewed but not requested
    (["needs-pip"], ["needs-pip"]),     # reviewed without wrong answers
])
def test_preflight_refuses_before_any_harbor_run(checkout, tmp_path, monkeypatch, wrong, tasks, reviewed):  # noqa: F811
    _subset(tmp_path, monkeypatch, reviewed)

    def never(*a, **k):
        pytest.fail("Harbor ran before the inputs were checked")

    code, report, _ = _run(checkout, tmp_path, never, never, tasks)
    assert code == 2 and report is None


def test_preflight_refuses_a_dirty_checkout(checkout, tmp_path, monkeypatch, wrong):  # noqa: F811
    _subset(tmp_path, monkeypatch, [])
    (checkout / "good-task" / "instruction.md").write_text("edited\n")
    code, report, _ = _run(checkout, tmp_path, lambda *a: pytest.fail("ran"), lambda *a: pytest.fail("ran"))
    assert code == 2 and report is None


def test_the_shipped_subset_is_consistent():
    subset = json.loads((Path(__file__).parents[1] / "examples/terminal-bench/subset.json").read_text())
    assert subset["revision"] == tb.PINNED_COMMIT
    wrong = Path(__file__).parents[1] / "examples/terminal-bench/wrong"
    for task in subset["reviewed"]:
        assert sorted((wrong / task).glob("*.sh")), task
        assert task not in subset["excluded"]
    for folder in wrong.iterdir():
        assert tb.TASK_NAME.match(folder.name)
