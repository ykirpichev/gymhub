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


@pytest.mark.parametrize("run, code, facts", [
    (fake_harbor(returncode=1), "harbor_exit", {"exit_code": 1}),
    (fake_harbor(trials=[]), "result_count", {"trials": 0}),
    (fake_harbor(trials=[{"verifier_result": {"rewards": {"reward": 1}}}] * 2), "result_count", {"trials": 2}),
    (fake_harbor(trials=[{"verifier_result": None}]), "reward_invalid", {}),
    (fake_harbor(trials=[{"verifier_result": "x"}]), "result_schema", {}),
    (fake_harbor(trials=[{"verifier_result": {"rewards": [1]}}]), "result_schema", {}),
    (fake_harbor(trials=[{"verifier_result": {"rewards": {"reward": True}}}]), "reward_invalid", {}),
    (fake_harbor(trials=[{"verifier_result": {"rewards": {"reward": float("nan")}}}]), "reward_invalid", {}),
    (fake_harbor(trials=[{"verifier_result": {"rewards": {"reward": float("inf")}}}]), "reward_invalid", {}),
    (fake_harbor(trials=[{"verifier_result": {"rewards": {"reward": float("-inf")}}}]), "reward_invalid", {}),
    (fake_harbor(trials=[{"verifier_result": {"rewards": {"reward": 1}},
                          "exception_info": {"exception_type": "AgentTimeoutError", "exception_message": "secret"}}]),
     "trial_exception", {"exception_type": "AgentTimeoutError"}),
    (fake_harbor(trials=[{"verifier_result": {"rewards": {"reward": 1}}, "exception_info": {"exception_type": "Leak: secret"}}]),
     "trial_exception", {"exception_type": "other"}),
    (fake_harbor(trials=[{"verifier_result": {"rewards": {"reward": 1}}, "exception_info": "secret"}]),
     "trial_exception", {"exception_type": "other"}),
    (fake_harbor(extra=lambda jobs: (jobs / "run" / "trial-0" / "result.json").write_text("{")), "result_unreadable", {}),
])
def test_anything_else_is_a_harness_error_not_a_verdict(tmp_path, run, code, facts):
    with pytest.raises(hp.HarnessError) as caught:
        hp.harbor_verdict(tmp_path, "nop", tmp_path, "t", run=run)
    assert caught.value.public() == {"code": code, "phase": "harbor", "case": None, "completed": [], **facts}
    assert "secret" not in json.dumps(caught.value.public())


def test_harbor_output_and_exception_info_stay_private(tmp_path):
    with pytest.raises(hp.HarnessError) as caught:
        hp.harbor_verdict(tmp_path, "nop", tmp_path, "t", run=fake_harbor(returncode=3))
    assert caught.value.private["stderr"] == "boom" and "boom" not in json.dumps(caught.value.public())
    info = {"exception_type": "VerifierTimeoutError", "exception_message": "hidden test name"}
    with pytest.raises(hp.HarnessError) as caught:
        hp.harbor_verdict(tmp_path, "nop", tmp_path, "t",
                          run=fake_harbor(trials=[{"verifier_result": None, "exception_info": info}]))
    assert caught.value.private == {"exception_info": info}
    assert "hidden" not in json.dumps(caught.value.public())


def test_timeout_is_a_harness_error(tmp_path):
    def run(cmd, **kw):
        raise subprocess.TimeoutExpired(cmd, 1)
    with pytest.raises(hp.HarnessError) as caught:
        hp.harbor_verdict(tmp_path, "nop", tmp_path, "t", run=run)
    assert caught.value.code == "harbor_timeout"


@pytest.mark.parametrize("code, facts", [
    ("no_such_code", {}),
    ("harbor_exit", {"exit_code": True}),
    ("harbor_exit", {"exit_code": 1.5}),
    ("harbor_exit", {"exit_code": {"x": 1}}),
    ("trial_exception", {"exception_type": "free text from a log"}),
])
def test_harness_errors_only_carry_known_codes_and_plain_facts(code, facts):
    with pytest.raises(ValueError):
        hp.HarnessError(code, **facts)


def test_harness_errors_only_name_known_phases():
    with pytest.raises(ValueError):
        hp.HarnessError("harbor_exit", phase="somewhere")
    assert hp.HarnessError("trial_exception", exception_type="other").public()["exception_type"] == "other"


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
    code, report, diag = _run(checkout, tmp_path, _verdicts({"nop": "failed", "oracle": "passed", "empty": hp.HarnessError(
        "harbor_exit", "harbor exited 1", exit_code=1, private={"stderr": "secret stderr"})}), _check(AGREE))
    assert code == 1 and report["harness_errors"] == ["good-task"]
    assert report["tasks"][0]["error"] == {"code": "harbor_exit", "phase": "harbor", "case": "wrong/empty.sh",
                                           "completed": ["harbor:starter", "harbor:reference"], "exit_code": 1}
    assert "secret" not in json.dumps(report)
    private = diag["good-task"]
    assert private["stderr"] == "secret stderr" and "harbor exited 1" in private["error"]
    assert "HarnessError" in private["traceback"]


def _raises(exc):
    def fail(*args, **kwargs):
        raise exc
    return fail


@pytest.mark.parametrize("where, exc, expected", [
    ("import", tb.TerminalBenchError("secret import detail"), {"code": "gymhub_import", "phase": "gymhub_import", "case": None}),
    ("check", None, {"code": "gymhub_docker", "phase": "gymhub_check", "case": None}),
    ("check-status", None, {"code": "gymhub_status", "phase": "gymhub_check", "case": "reference",
                            "status": "verifier_error"}),
    ("check-missing", None, {"code": "gymhub_status", "phase": "gymhub_check", "case": "wrong/empty.sh",
                             "status": "missing"}),
    ("check-odd", None, {"code": "gymhub_status", "phase": "gymhub_check", "case": "reference", "status": "other"}),
    ("local", OSError("secret path"), {"code": "io_error", "phase": "local", "case": None}),
])
def test_gymhub_side_failures_get_structured_codes(checkout, tmp_path, monkeypatch, wrong, where, exc, expected):  # noqa: F811
    from gymhub.envtasks import docker
    _subset(tmp_path, monkeypatch, ["good-task"])
    check = _check(AGREE)
    if where == "import":
        monkeypatch.setattr(tb, "import_task", _raises(exc))
    elif where == "check":
        check = _raises(docker.DockerError("docker run: secret stderr"))
    elif where == "check-status":
        check = _check({**AGREE, "reference": "verifier_error"})
    elif where == "check-missing":
        check = _check({k: v for k, v in AGREE.items() if k != "wrong/empty.sh"})
    elif where == "check-odd":
        check = _check({**AGREE, "reference": "secret status"})
    else:
        monkeypatch.setattr(hp, "with_solution", _raises(exc))
    code, report, diag = _run(checkout, tmp_path, _verdicts({"nop": "failed", "oracle": "passed", "empty": "failed"}), check)
    error = report["tasks"][0]["error"]
    assert code == 1 and {k: v for k, v in error.items() if k != "completed"} == expected
    assert "secret" not in json.dumps(report) and diag["good-task"]["traceback"]
    if where == "check-status":
        assert error["completed"] == ["harbor:starter", "harbor:reference", "harbor:wrong/empty.sh", "gymhub:starter"]


def test_an_unexpected_exception_fails_the_run_and_stays_private(checkout, tmp_path, monkeypatch, wrong, capsys):  # noqa: F811
    _subset(tmp_path, monkeypatch, ["good-task"])
    sentinel = "sentinel-7c1e: hidden path /secret/tests/test_outputs.py"
    code, report, diag = _run(checkout, tmp_path, _verdicts({"nop": "failed", "oracle": "passed", "empty": "failed"}),
                              _raises(KeyError(sentinel)))
    out = capsys.readouterr()
    assert code == 1 and report["subset"] == [] and report["harness_errors"] == ["good-task"]
    assert report["tasks"][0]["error"]["code"] == "internal_error"
    assert "sentinel-7c1e" not in json.dumps(report) + out.out + out.err
    assert "sentinel-7c1e" in diag["good-task"]["error"] and "KeyError" in diag["good-task"]["traceback"]


def test_raw_process_and_timeout_details_never_reach_the_report_or_console(checkout, tmp_path, monkeypatch, wrong, capsys):  # noqa: F811
    _subset(tmp_path, monkeypatch, ["good-task"])

    def verdict(task_dir, agent, work, label):
        return hp.harbor_verdict(task_dir, agent, work, label, run=fake_harbor(returncode=7))

    code, report, diag = _run(checkout, tmp_path, verdict, _check(AGREE))
    out = capsys.readouterr()
    assert code == 1 and report["tasks"][0]["error"]["exit_code"] == 7
    assert "boom" not in json.dumps(report) + out.out + out.err and diag["good-task"]["stderr"] == "boom"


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
