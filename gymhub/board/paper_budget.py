"""Shared model allowance for the private publisher and repairs of its machine drafts."""
import math
import sys
import time

from gymhub import llm
from gymhub.board import background_budget, papers

MONTHLY_MICRO_USD = background_budget.paper_limit(background_budget.POLICY)


class BudgetReached(Exception):
    pass


def completion(store):
    """Reserve before each call. A crash or an uncertain charge keeps the full hold."""
    def ask(provider, system, prompt, *, max_tokens, effort):
        ledger = "automatic-cost-" + papers._today()[:7]
        # The live policy is independent of the Cloud Run revision. A missing document
        # on a new installation uses the same limits. Never widen a stricter live budget.
        policy = store.get(papers.META, background_budget.POLICY_ID)
        limit = MONTHLY_MICRO_USD if policy is None else background_budget.paper_limit(policy)
        price = llm.price_of(provider, provider.model)
        if not price:
            raise BudgetReached("unknown_price")
        # As in paperbatch.freeze, allow one token per UTF-8 byte plus framing.
        inputs = len((system + prompt).encode()) + 1500
        hold = math.ceil(inputs * price["input"] + max_tokens * price["output"])

        def reserve(doc):
            spent = doc["micro_usd"] if doc is not None else 0
            if type(spent) is not int or spent < 0 or spent + hold > limit:
                raise BudgetReached("monthly")
            return {"micro_usd": spent + hold}

        store.transact(papers.META, ledger, reserve)
        reply = llm.complete(provider, system, prompt, max_tokens=max_tokens, effort=effort)
        if reply.input_tokens > 0 and reply.output_tokens > 0 and 0 < reply.usd < math.inf:
            actual = math.ceil(reply.usd * 1_000_000)
            # Settle on the same month even when the reply arrives after midnight.
            store.transact(papers.META, ledger, lambda doc: {"micro_usd": doc["micro_usd"] - hold + actual})
        return reply

    return ask


def publish(store, *, chapters_only=False):
    from gymhub.board import paper_chapters, paper_release
    from gymhub.store import now

    # Leave time for in-flight calls to settle before Cloud Run's 900s task limit.
    deadline = time.monotonic() + 660
    failed = False
    if not chapters_only:
        failed = paper_release.main(store, int(now() // 21600))
    paper_chapters.reconcile(store, deadline)
    return failed


if __name__ == "__main__":
    # Pin the job to this module so an older image without budgeting cannot run it.
    from gymhub.board import paper_chapters, paper_release, paper_repair
    from gymhub.store import open_store

    background_budget.check()
    if (MONTHLY_MICRO_USD != 5_000_000 or paper_release.paper_budget is not paper_repair.paper_budget
            or paper_chapters.paper_budget is not paper_release.paper_budget
            or paper_release.paper_budget.MONTHLY_MICRO_USD != MONTHLY_MICRO_USD):
        raise RuntimeError("Publisher and repairs require the shared $5 monthly limit")
    if sys.argv[1:] == ["--check"]:
        print("Background budget verified ($15/month including $5 for papers)")
    else:
        raise SystemExit(int(publish(open_store(), chapters_only=sys.argv[1:] == ["--chapters-only"])))
