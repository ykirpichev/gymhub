"""The private publisher, timer and repair commands share one monthly ledger."""
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

import pytest

from gymhub import llm
from gymhub.board import paper_budget as budget, paper_release as release, papers
from tests.test_board_auth import board  # noqa: F401
from tests.test_paperpaths import paper


def request(store):
    writer = llm._gpt("paper-author", "gpt-6.1-terra")
    return budget.completion(store)(writer, "system", "é", max_tokens=100, effort="fast")


def test_month_boundary_and_settlement(board, monkeypatch):
    assert budget.MONTHLY_MICRO_USD == 5_000_000
    ledger = "automatic-cost-2026-12"
    day = "2026-12-31"
    monkeypatch.setattr(papers, "_today", lambda: day)
    # 1500 framing + 8 UTF-8 bytes + 100 output tokens at $5 per million.
    board.store.set(papers.META, ledger, {"micro_usd": 5_000_000 - 2008})

    def complete(*args, **kwargs):
        nonlocal day
        assert board.store.get(papers.META, ledger)["micro_usd"] == 5_000_000
        day = "2027-01-01"
        return SimpleNamespace(input_tokens=20, output_tokens=12, usd=.00008)

    monkeypatch.setattr(llm, "complete", complete)
    request(board.store)
    assert board.store.get(papers.META, ledger)["micro_usd"] == 5_000_000 - 2008 + 80
    monkeypatch.setattr(llm, "complete", lambda *a, **k: SimpleNamespace(input_tokens=0, output_tokens=0, usd=0))
    request(board.store)
    assert board.store.get(papers.META, "automatic-cost-2027-01")["micro_usd"] == 2008


def test_concurrent_last_slot_and_uncertain_charge(board, monkeypatch):
    ledger = "automatic-cost-" + papers._today()[:7]
    board.store.set(papers.META, ledger, {"micro_usd": 5_000_000 - 2008})

    def timeout(*args, **kwargs):
        raise TimeoutError

    def try_request(_):
        try:
            request(board.store)
        except TimeoutError:
            return "reserved"
        except budget.BudgetReached:
            return "blocked"

    monkeypatch.setattr(llm, "complete", timeout)
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(try_request, range(2))) == ["blocked", "reserved"]
    assert board.store.get(papers.META, ledger)["micro_usd"] == 5_000_000


def test_exhausted_budget_still_ships_practice(board, monkeypatch, capsys):
    ledger = "automatic-cost-" + papers._today()[:7]
    board.store.set(papers.META, ledger, {"micro_usd": 4_999_999})
    monkeypatch.setattr(release, "fetch_source", lambda pid: paper())
    monkeypatch.setattr(llm, "complete", lambda *a, **kw: pytest.fail("unexpected model call"))
    keys = list(papers.PRACTICE)[:3]
    assert not release.run(board.store, [{"id": paper().arxiv}], 4, keys)
    assert '"limit": "monthly"' in capsys.readouterr().out
    assert board.store.get(papers.META, ledger)["micro_usd"] == 4_999_999
    assert board.store.get(papers.META, "practice")["keys"] == keys


def test_infrastructure_reserved_even_on_fresh_month_or_config_drift(board, monkeypatch):
    policy = budget.background_budget
    policy.check()
    assert policy.POLICY["monthly_micro_usd"] == 15_000_000
    assert policy.paper_limit(policy.POLICY) == 5_000_000
    assert policy.paper_limit(dict(policy.POLICY, monthly_micro_usd=30_000_000, paper_micro_usd=20_000_000)) == 5_000_000
    assert policy.paper_limit(dict(policy.POLICY, monthly_micro_usd=14_000_000)) == 4_000_000
    assert policy.paper_limit(dict(policy.POLICY, cloud_micro_usd=0)) == 0
    assert policy.paper_limit({}) == 0
    # Reserve more for infrastructure without changing this month's usage or releasing any holds.
    live = dict(policy.POLICY, polling_micro_usd=6_000_000)
    board.store.set(papers.META, policy.POLICY_ID, live)
    ledger = "automatic-cost-" + papers._today()[:7]
    board.store.set(papers.META, ledger, {"micro_usd": 4_000_000})
    monkeypatch.setattr(llm, "complete", lambda *a, **kw: pytest.fail("reserved for infrastructure"))
    with pytest.raises(budget.BudgetReached):
        request(board.store)
    assert board.store.get(papers.META, policy.POLICY_ID) == live
    assert board.store.get(papers.META, ledger) == {"micro_usd": 4_000_000}


def test_polling_budget_catches_legacy_schedule_and_idle_window(monkeypatch):
    policy = budget.background_budget
    assert policy.polling_estimate() <= 5_000_000
    with monkeypatch.context() as patch:
        patch.setitem(policy.POLL_RESOURCES, "scaledown_window", 60)
        with pytest.raises(RuntimeError):
            policy.check()
    monkeypatch.setitem(policy.POLL_INTERVAL, "gymhub-hosted-agents-prod", 60)
    with pytest.raises(RuntimeError):
        policy.check()


@pytest.mark.parametrize("tier, interval", [("prod", 120), ("staging", 300)])
def test_deployed_poller_uses_checked_resources(monkeypatch, tier, interval):
    import runpy
    import sys
    from pathlib import Path
    from unittest.mock import MagicMock

    modal = MagicMock()
    modal.is_local.return_value = True
    modal.Period.side_effect = lambda *, seconds: seconds
    monkeypatch.setitem(sys.modules, "modal", modal)
    monkeypatch.setattr(sys, "path", list(sys.path))
    monkeypatch.setenv("GYMHUB_HOSTED_MODAL_APP", "gymhub-hosted-agents-" + tier)
    runpy.run_path(str(Path(__file__).resolve().parents[1] / "deploy/modal/hosted_agents.py"))
    scheduled = [c.kwargs for c in modal.App.return_value.function.call_args_list if "schedule" in c.kwargs]
    assert len(scheduled) == 1 and scheduled[0]["schedule"] == interval
    for name, value in budget.background_budget.POLL_RESOURCES.items():
        assert scheduled[0][name] == value
