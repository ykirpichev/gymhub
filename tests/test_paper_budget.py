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
