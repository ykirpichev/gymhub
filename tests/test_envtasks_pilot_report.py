"""Operational pilot counts and costs are scoped to the same recent sessions."""

import json
import os
import subprocess
from pathlib import Path

import pytest

from gymhub.envtasks import spend
from gymhub.store import SqliteStore


@pytest.fixture
def store(tmp_path):
    return SqliteStore(tmp_path / "report.sqlite")


def _session(store, n, kinds=("human",), *, submitted=True, **extra):
    members = [{"kind": kind, "id": f"seat_{i}"} for i, kind in enumerate(kinds)]
    sid = f"ses_{n}"
    store.set("sessions", sid, {"session_id": sid, "created_at": n, "gym": "example", "slug": "task",
                                "uid": "accountable_user", "entrant": {"members": members},
                                "submission_id": f"sub_{n}" if submitted else "", **extra})


def _result(store, n, **extra):
    store.set("results", f"sub_{n}", {"session_id": f"ses_{n}", "submission_id": f"sub_{n}",
                                      "status": "passed", "tier": "trusted_worker", "reward": 1, **extra})


def test_pending_and_failed_submissions_have_one_start_and_at_most_one_failure(store):
    _session(store, 1, state="verifying")
    _session(store, 2, state="failed", fault="infra")
    _result(store, 2, status="infra_error", reward=None)
    _session(store, 3, submitted=False, state="failed", fault="infra")
    _session(store, 4)
    _result(store, 4, status="verifier_error", reward=1)
    _session(store, 5)
    _result(store, 5, status="failed", reward=0)
    row, = spend.report(store)["tasks"]
    assert (row["starts"], row["submitted"], row["infra_failures"]) == (5, 4, 3)
    assert (row["passed"], row["best_reward"]) == (0, 0)


def test_timing_medians_include_zero_start_wait_and_average_middle_pair(store):
    for n, wait in enumerate([0, 8, 6, 2]):
        _session(store, n, where="remote", started_at=n + wait)
        _result(store, n, verify_ms=(n + 1) * 100)
    row, = spend.report(store)["tasks"]
    assert row["start_wait_s_median"] == 4 and row["start_wait_s_max"] == 8
    assert row["verify_ms_median"] == 250


def test_coverage_is_by_frozen_roster_and_uses_only_in_window_result_components(store):
    assert spend.report(store)["session_costs"] == []
    _session(store, 1)
    _result(store, 1, usage={"usd_sandbox": 80, "usd_declared": 10})
    store.set("modal_spend", spend.day(), {"by_task": {"example/task": 90}})
    _session(store, 2, ("agent",))
    _result(store, 2, usage={"usd_sandbox": 0.004, "usd_declared": 0})
    _session(store, 3, ("agent",), submitted=False, state="cancelled")
    _session(store, 4, ("human", "agent"))
    _result(store, 4, usage={"usd_sandbox": 0, "usd_declared": None})
    _session(store, 5, ("human", "agent"))
    _result(store, 5, status="failed", reward=0, usage={"usd_sandbox": 0.01, "usd_declared": 0.5})
    _session(store, 6, entrant={"members": [{"kind": "human"}, None]})
    _session(store, 7)
    _result(store, 7, usage={"usd_sandbox": 0.000001})
    data = spend.report(store, sessions_limit=6)
    assert data["tasks"][0]["modal_usd_14d"] == 90
    assert data["tasks"][0]["passed"] == 3
    rows = {r["roster"]: r for r in data["session_costs"]}
    assert set(rows) == {"agent", "human", "mixed", "unknown"}
    assert sum(row["starts"] for row in rows.values()) == 6
    assert rows["agent"]["starts"] == 2
    assert rows["agent"]["sandbox"] == {"recorded": 1, "subtotal_usd": 0.004, "mean_usd": None}
    assert rows["agent"]["declared"] == {"recorded": 1, "subtotal_usd": 0, "mean_usd": None}
    assert rows["mixed"]["sandbox"] == {"recorded": 2, "subtotal_usd": 0.01, "mean_usd": 0.005}
    assert rows["mixed"]["declared"]["mean_usd"] is None
    assert rows["human"]["sandbox"]["mean_usd"] == 0.000001
    assert rows["unknown"]["sandbox"] == {"recorded": 0, "subtotal_usd": None, "mean_usd": None}
    assert "accountable_user" not in json.dumps(data) and "seat_" not in json.dumps(data)


@pytest.mark.parametrize("bad", [{"session_id": "wrong"}, {"submission_id": "wrong"}, {"tier": "self_reported"},
                                {"reward": True}, {"reward": 2}])
def test_only_bound_trusted_scores_contribute_to_pass_and_best(store, bad):
    _session(store, 1)
    _result(store, 1, usage={"usd_sandbox": 1}, **bad)
    data = spend.report(store)
    row, = data["tasks"]
    assert row["submitted"] == 1 and row["passed"] == 0 and row["best_reward"] is None
    if "session_id" in bad or "submission_id" in bad:
        assert data["session_costs"][0]["sandbox"]["recorded"] == 0


@pytest.mark.parametrize("bad", [True, -0.001, "zero", None])
def test_invalid_costs_preserve_missing_coverage(store, bad):
    _session(store, 1)
    _result(store, 1, usage={"usd_sandbox": bad, "usd_declared": bad})
    row, = spend.report(store)["session_costs"]
    assert row["sandbox"] == row["declared"] == {"recorded": 0, "subtotal_usd": None, "mean_usd": None}


def test_admin_browser_displays_partial_costs_without_inventing_a_mean(store):
    from tests.test_ui import _playwright_ready

    reason = _playwright_ready()
    if reason:
        if os.environ.get("GYMHUB_UI_CHECKS") == "required":
            pytest.fail(reason)
        pytest.skip(reason)
    _session(store, 1, ("agent",))
    _result(store, 1, usage={"usd_sandbox": 0.000001, "usd_declared": 0, "usd_hosted": 0.02,
                             "usd_worker": 0.003, "usd_controller": 0.0004, "cost_usd": 0.023401})
    _session(store, 2, ("agent",), submitted=False)
    _session(store, 3)
    _result(store, 3, usage={"usd_sandbox": 0.25, "usd_declared": None})
    root = Path(__file__).resolve().parents[1]
    browser = subprocess.run(["node", "tests/ui/check_pilot_costs.cjs"], cwd=root,
                             input=json.dumps(spend.report(store)), text=True, capture_output=True, timeout=60)
    assert browser.returncode == 0, browser.stderr
    assert json.loads(browser.stdout) == [1000, 390]
