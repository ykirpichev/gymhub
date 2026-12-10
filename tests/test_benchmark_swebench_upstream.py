"""Actual pinned SWE-bench grader on invented logs; no corpus, patch execution or provider.

Set GYMHUB_SWEBENCH_CHECKOUT to an installed upstream source checkout. The targeted CI
job sets GYMHUB_SWEBENCH_TESTS=required so a missing checkout cannot silently skip it.
"""

import importlib
import json
import os
from pathlib import Path
import subprocess

import pytest

from gymhub.envtasks.benchmarks import swebench as adapter

INSTANCE = "synthetic__grading-1"
F2P = "test_synthetic.py::test_repaired"
P2P = "test_synthetic.py::test_preserved"
PATCH = "--- a/example.py\n+++ b/example.py\n@@ -1 +1 @@\n-value = 1\n+value = 2\n"


@pytest.fixture(scope="module")
def upstream():
    configured = os.environ.get("GYMHUB_SWEBENCH_CHECKOUT")
    if not configured:
        if os.environ.get("GYMHUB_SWEBENCH_TESTS") == "required":
            pytest.fail("the required pinned SWE-bench checkout is missing")
        pytest.skip("pinned SWE-bench checkout is exercised by the dedicated CI job")
    root = Path(configured).resolve(strict=True)
    revision = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
    assert revision == adapter.HARNESS_REVISION, "the grader must use the adapter's exact harness pin"
    status = subprocess.check_output(["git", "-C", str(root), "status", "--porcelain"], text=True)
    assert not status, "the upstream checkout must be pristine"
    grading = importlib.import_module("swebench.harness.grading")
    constants = importlib.import_module("swebench.harness.constants")
    types = importlib.import_module("swebench.types")
    # An unrelated installed package with the same version must not satisfy the check.
    for module in (grading, constants, types):
        assert Path(module.__file__).resolve().is_relative_to(root / "swebench")
    return grading, constants, types


def official_report(upstream, tmp_path, *, f2p="PASSED", p2p="PASSED", exit_code=0,
                    markers=True, prefix="", output=None, patch=PATCH, include_tests=True, failure_marker=None):
    grading, constants, types = upstream
    spec = types.TestSpec(instance_id=INSTANCE, image="unused", eval_script_list=[],
                          repo="synthetic/grading", version="synthetic", FAIL_TO_PASS=[F2P],
                          PASS_TO_PASS=[P2P], log_parser="parse_log_pytest", eval_type="pass_and_fail")
    body = output if output is not None else f"{f2p} {F2P}\n{p2p} {P2P}\n"
    if markers:
        body = f"{constants.START_TEST_OUTPUT}\n{body}{constants.END_TEST_OUTPUT}\n"
    log = tmp_path / "synthetic-test-output.txt"
    if failure_marker is not None:
        prefix = getattr(constants, failure_marker) + "\n" + prefix
    exit_line = "" if exit_code is None else f"{constants.TEST_EXIT_CODE}: {exit_code}\n"
    log.write_text(f"{prefix}{body}{exit_line}")
    prediction = {"instance_id": INSTANCE, "model_name_or_path": "gymhub", "model_patch": patch}
    return grading.get_eval_report(spec, prediction, str(log), include_tests_status=include_tests)


# options, resolved, infrastructure hint, patch applied, advisory reason
CASES = [
    pytest.param({}, True, False, True, None, id="resolved"),
    pytest.param({"f2p": "FAILED", "exit_code": 1}, False, False, True, None, id="unresolved"),
    pytest.param({"p2p": "FAILED", "exit_code": 1}, False, False, True, None, id="regression"),
    pytest.param({"f2p": "ERROR", "exit_code": 1}, False, False, True, None, id="test-error"),
    pytest.param({"f2p": "SKIPPED"}, False, False, True, None, id="skipped-fix-is-not-resolved"),
    pytest.param({"p2p": "SKIPPED"}, True, False, True, None, id="skipped-existing-test-is-maintained"),
    pytest.param({"f2p": "XFAIL"}, True, False, True, None, id="upstream-xfail-semantics"),
    pytest.param({"exit_code": None}, True, False, True, None, id="legacy-log-without-exit-code"),
    pytest.param({"exit_code": 1}, False, False, False, None, id="nonzero-exit-with-passing-log"),
    pytest.param({"markers": False}, False, False, False, None, id="missing-output-boundary"),
    pytest.param({"output": "collected 0 items\nno tests ran\n"},
                 False, False, False, "no_tests_collected", id="no-tests-ran"),
    pytest.param({"output": "FAILED unrelated.py::test_other\n", "exit_code": 1},
                 False, False, True, None, id="expected-tests-missing"),
    # Keep valid markers, passing test output and exit zero: only this failure marker refuses it.
    pytest.param({"failure_marker": "APPLY_PATCH_FAIL"},
                 False, False, False, None, id="patch-apply-failure"),
    pytest.param({"failure_marker": "RESET_FAILED"},
                 False, False, False, None, id="reset-failure"),
    pytest.param({"failure_marker": "TESTS_ERROR"},
                 False, False, False, None, id="test-runner-failure"),
    pytest.param({"failure_marker": "TESTS_TIMEOUT", "prefix": "Timeout error: 30 seconds exceeded\n"},
                 False, False, False, "tests_timed_out", id="timeout-is-not-excluded"),
    pytest.param({"markers": False, "prefix": "Cannot connect to the Docker daemon\n"},
                 False, True, False, "container_unavailable", id="environment-hint-is-still-a-failed-attempt"),
    pytest.param({"markers": False, "prefix": "ModuleNotFoundError: synthetic_dependency\n"},
                 False, False, False, "missing_module", id="ambiguous-error-is-not-excluded"),
]


@pytest.mark.parametrize("include_tests", [False, True], ids=["summary", "test-details"])
@pytest.mark.parametrize("options,resolved,infra_hint,applied,reason", CASES)
def test_actual_upstream_grading_maps_to_binary_outcome(upstream, tmp_path, options, resolved,
                                                       infra_hint, applied, reason, include_tests):
    report = official_report(upstream, tmp_path, include_tests=include_tests, **options)
    # Assert upstream semantics independently: agreement alone could pass with two wrong results.
    assert report[INSTANCE]["resolved"] is resolved
    assert report[INSTANCE]["infra_failure"] is infra_hint
    assert report[INSTANCE]["patch_is_None"] is False
    assert report[INSTANCE]["patch_exists"] is True
    assert report[INSTANCE]["patch_successfully_applied"] is applied
    assert report[INSTANCE].get("infra_failure_reason") == reason
    assert ("tests_status" in report[INSTANCE]) is (include_tests and applied)
    if include_tests and applied:
        assert F2P in json.dumps(report[INSTANCE]["tests_status"])
        assert P2P in json.dumps(report[INSTANCE]["tests_status"])
    mapped = adapter.parse_report(json.dumps(report).encode(), INSTANCE)
    assert mapped == {"outcome": {"status": "passed" if resolved else "failed",
                                  "reward": {"numerator": int(resolved), "denominator": 1}},
                      "infrastructure_hint": infra_hint}
    assert F2P not in json.dumps(mapped) and P2P not in json.dumps(mapped)


def test_actual_upstream_null_patch_report_is_refused(upstream, tmp_path):
    report = official_report(upstream, tmp_path, patch=None)
    assert report[INSTANCE]["patch_is_None"] is True
    with pytest.raises(adapter.InvalidReport, match="null-patch"):
        adapter.parse_report(json.dumps(report).encode(), INSTANCE)


def test_actual_upstream_report_cannot_be_used_for_another_instance(upstream, tmp_path):
    report = official_report(upstream, tmp_path)
    with pytest.raises(adapter.InvalidReport, match="expected instance"):
        adapter.parse_report(json.dumps(report).encode(), "synthetic__other-2")
