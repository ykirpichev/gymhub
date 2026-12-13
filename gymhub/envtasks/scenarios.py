"""Practice scenarios for leading and reviewing agent work (#289).

A scenario puts one consequential decision in front of a learner before they do the work: which mitigation
ships first, whether an eval can be trusted, who owns which part, what to check in an agent's patch, which
agent strategy fits a budget. The decision is checked here, on the board, from fixed evidence, so it is
reproducible and costs nothing. Most scenarios then continue in an existing repository task (the catalog's
own hidden tests grade it); the cost challenge is a simulation with no model and no workspace at all.

Rules:
  - the evidence and options are public; the answer, the per-option explanations and the debrief are sent
    only once the learner has decided (`decide`), so the page cannot be read for the answer;
  - the first decision is kept as the learner's result; later tries are allowed and shown, never scored;
  - nothing here starts a workspace, calls a model or spends money; `simulated` marks scenarios that are
    simulations end to end, and `live` says what a follow-up attempt with your own agent would involve;
  - no scenario duplicates a catalog task: each links to the task it continues in, by gym and slug.

Routes (mounted with the other environment-task routes):
    GET  /api/env/scenarios                 every scenario, public fields, with your progress
    GET  /api/env/scenarios/{id}            one scenario; the debrief too once you have decided
    POST /api/env/scenarios/{id}/decision   {"option": "<id>"}: checked, recorded, explained
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request

from gymhub.envtasks.teams import Principal, principal
from gymhub.store import now

router = APIRouter()

COLLECTION = "scenario_progress"  # one doc per person: {"decisions": {scenario_id: {...}}}
CATEGORIES = ("Production incident", "ML pipeline", "Startup CTO", "Code review", "Cost challenge")

# The cost challenge's prices and token counts are illustrative, not any provider's. The worst-case cost of
# each strategy is computed from them (`strategy_cost`), so the answer is the same on every run.
COST_MODELS = {
    "small": {"label": "Small model", "usd_per_m_in": 0.20, "usd_per_m_out": 0.80},
    "frontier": {"label": "Frontier model", "usd_per_m_in": 3.00, "usd_per_m_out": 15.00},
}
COST_CALLS = {  # tokens per call: in, out
    "attempt": (60_000, 6_000),  # read the repository and failing tests, write a patch
    "plan": (30_000, 4_000),  # read the repository, write a plan
    "review": (20_000, 2_000),  # read one diff and the test output, comment
}
COST_BUDGET_USD = 1.00
COST_STRATEGIES = [
    {"id": "frontier_solo", "label": "Frontier model does everything, up to 4 attempts",
     "calls": [("frontier", "attempt", 4)], "pass_rate": 0.90},
    {"id": "small_solo", "label": "Small model does everything, up to 8 attempts",
     "calls": [("small", "attempt", 8)], "pass_rate": 0.48},
    {"id": "small_then_review", "label": "Small model drafts (up to 6 attempts); frontier model reviews the final diff (up to 2 reviews) and makes one fix",
     "calls": [("small", "attempt", 6), ("frontier", "review", 2), ("frontier", "attempt", 1)], "pass_rate": 0.86},
    {"id": "plan_then_small", "label": "Frontier model writes a plan; small model implements it (up to 6 attempts), no review",
     "calls": [("frontier", "plan", 1), ("small", "attempt", 6)], "pass_rate": 0.61},
]


def call_cost(model: str, kind: str) -> float:
    tokens_in, tokens_out = COST_CALLS[kind]
    price = COST_MODELS[model]
    return tokens_in / 1e6 * price["usd_per_m_in"] + tokens_out / 1e6 * price["usd_per_m_out"]


def strategy_cost(strategy: dict) -> float:
    """The most the strategy can spend: every call it may make, at full length."""
    return round(sum(call_cost(model, kind) * count for model, kind, count in strategy["calls"]), 4)


def best_strategy() -> str:
    """The highest simulated pass rate among strategies whose worst case fits the budget."""
    fits = [s for s in COST_STRATEGIES if strategy_cost(s) <= COST_BUDGET_USD]
    return max(fits, key=lambda s: s["pass_rate"])["id"]


def _cost_evidence() -> str:
    prices = "\n".join(f"| {m['label']} | ${m['usd_per_m_in']:.2f} | ${m['usd_per_m_out']:.2f} |" for m in COST_MODELS.values())
    calls = "\n".join(f"| {kind} | {tin:,} | {tout:,} |" for kind, (tin, tout) in COST_CALLS.items())
    rows = "\n".join(f"| {s['label']} | {round(s['pass_rate'] * 100)}% |" for s in COST_STRATEGIES)
    return f"""**This is a simulation.** No model is called and the prices are illustrative, not any provider's.

The task: four failing tests in a small repository; one of them is a boundary case. Your hard cap is
**${COST_BUDGET_USD:.2f}** for the whole attempt. A run that hits the cap is stopped and scores nothing.

| Model | $ per 1M input tokens | $ per 1M output tokens |
| --- | --- | --- |
{prices}

| Call | Input tokens | Output tokens |
| --- | --- | --- |
{calls}

Pass rates measured over 200 simulated runs of each strategy:

| Strategy | Passed |
| --- | --- |
{rows}

Work out what each strategy can spend in the worst case before you choose."""


def _cost_options() -> list[dict]:
    best = best_strategy()
    out = []
    for s in COST_STRATEGIES:
        cost = strategy_cost(s)
        fits = cost <= COST_BUDGET_USD
        if s["id"] == best:
            why = (f"Worst case ${cost:.2f}, inside the cap, with the best pass rate that fits ({round(s['pass_rate'] * 100)}%). "
                   "Cheap drafts do the bulk of the reading; the expensive model only sees the final diff.")
        elif not fits:
            why = (f"The best pass rate, but its worst case is ${cost:.2f}: over the ${COST_BUDGET_USD:.2f} cap. "
                   "The runs that need a fourth attempt are the ones that get stopped and score nothing.")
        else:
            why = (f"Fits (worst case ${cost:.2f}) but passes only {round(s['pass_rate'] * 100)}% of the time; "
                   "it leaves most of the budget unspent where a review would have caught the boundary case.")
        out.append({"id": s["id"], "label": s["label"], "correct": s["id"] == best, "why": why, "cost_usd": cost})
    return out


SCENARIOS: list[dict] = [
    {
        "id": "incident-retry-storm",
        "title": "The gateway won't come back",
        "category": "Production incident",
        "difficulty": "medium",
        "minutes": 35,
        "pilot": True,
        "simulated": False,
        "brief": "One gateway replica restarted at 14:02 and the inference gateway has returned 503 for most "
                 "requests ever since. You are on call with a coding agent. Read the traces, choose the mitigation "
                 "you ship first, then have the agent implement it and review what it wrote.",
        "starter": "Traces and a minute-by-minute summary from the incident, then the client repository in a workspace.",
        "evidence": """Minute-by-minute at the gateway (all replicas):

| Minute | Client requests/s | Attempts/s | Attempts per request | 503s | p99 latency |
| --- | --- | --- | --- | --- | --- |
| 14:00 | 2,000 | 2,040 | 1.02 | 0.1% | 380 ms |
| 14:02 | 2,010 | 6,900 | 3.4 | 41% | 2.9 s |
| 14:05 | 1,990 | 11,800 | 5.9 | 78% | 10.4 s |
| 14:20 | 2,020 | 12,100 | 6.0 | 80% | 10.6 s |

The replica that restarted reported healthy at 14:02:40. The deploy at 14:00 changed only log formatting.

Three client traces from 14:05 (each line is one attempt):

```
trace 7f3a  POST /v1/completions  no Idempotency-Key
  +0 ms     503 Retry-After: 2
  +100 ms   503 Retry-After: 2
  +200 ms   503 Retry-After: 2
  ...       (attempts every 100 ms)
  +11.3 s   200   <- after the 10 s deadline; billed twice (an earlier attempt also completed)
trace 91c0  GET /v1/models
  +0 ms 503, +100 ms 503, +200 ms 503, +300 ms 200
trace 2bd4  POST /v1/completions  Idempotency-Key: 6c1e...
  +0 ms 500 (model raised), +100 ms 500, +200 ms 500, +300 ms 500, +400 ms 500, +500 ms 500
```""",
        "decision": {
            "prompt": "Which mitigation do you ship first?",
            "options": [
                {"id": "scale_out", "label": "Add two more gateway replicas to absorb the load",
                 "why": "Plausible, and it is what most people try. Attempts per request went from 1.0 to 6.0 while "
                        "client demand stayed flat: the load is the clients' own retries. New replicas start, get the "
                        "same synchronized retries and answer 503 too."},
                {"id": "rollback", "label": "Roll back the 14:00 deploy",
                 "why": "The deploy only changed log formatting and the restarted replica was healthy by 14:02:40. "
                        "The outage outlived the restart by 20 minutes because of the retries, not the release."},
                {"id": "fix_retries", "label": "Ship a client fix: honor Retry-After, full-jitter backoff, a deadline and a shared retry budget; never retry a 500 or a POST without an Idempotency-Key",
                 "correct": True,
                 "why": "The traces show every failure mode of the client: retries every 100 ms ignoring Retry-After, "
                        "retries past the deadline, a non-idempotent POST retried (double billing) and a 500 retried six "
                        "times. Bounding retries removes the amplification that keeps the gateway down."},
                {"id": "longer_timeout", "label": "Raise the client timeout from 10 s to 30 s so fewer requests fail",
                 "why": "Requests already run past the deadline; a longer one keeps more attempts in flight at once "
                        "and makes users wait longer for the same 503."},
            ],
        },
        "task": {"gym": "terminal", "slug": "retry_storm"},
        "agent_role": "Delegate the retry contract to your agent. Before you submit, check its patch against each "
                      "trace above: does it honor Retry-After, stop at the deadline, spend the shared budget and refuse "
                      "to retry the POST without a key?",
        "checks": "Your decision is checked here. The task's hidden tests replay hundreds of calls against a "
                  "scripted gateway and compare every send, wait and result with the contract.",
        "debrief": """**Why this one first.** Client demand never changed; attempts per request went from 1.0 to 6.0.
A retry storm is load you create yourself, so capacity and rollbacks don't end it: bounded retries do.

**What agents tend to miss.** Agents usually add exponential backoff and stop there. Watch for these four: a
`Retry-After` that is longer than the policy allows (give up rather than wait), the deadline measured from the
*first* attempt, one `try_spend()` per retry from a budget that is shared across calls, and a POST that is only
retryable with an `Idempotency-Key`.

**Plausible failure.** "Add replicas" looks like it works for a minute while the new capacity is idle, then the
synchronized retries reach it too.""",
    },
    {
        "id": "code-review-boundary",
        "title": "The agent says the tests pass",
        "category": "Code review",
        "difficulty": "medium",
        "minutes": 35,
        "pilot": True,
        "simulated": False,
        "brief": "An agent opened a PR that sorts requests by length so batches carry less padding. Its description "
                 "says \"tests pass\", and they do. You are the reviewer. Decide what you check before you approve, "
                 "then do the review in the repository.",
        "starter": "The PR description and its test file, then the batcher repository with the PR applied.",
        "evidence": """PR description, written by the agent:

> Sort requests by length before batching to reduce padding. Greedy packing. All tests pass
> (`python3 -m unittest -q`: 4 tests OK). Padding on the benchmark mix dropped from 38% to 9%.

The tests in the PR:

```python
def test_sorted_batches(self):      # 6 requests already sorted, lengths 3..8, max_batch_size=2, max_batch_tokens=100
def test_results_shape(self):       # every result is as long as its request
def test_single_request(self):      # one request, one batch
def test_padding_improves(self):    # padded tokens drop on the benchmark mix
```

The contract (README): at most `max_batch_size` rows; padded size `rows x width` at most
`max_batch_tokens`; a request longer than `max_batch_tokens` raises before any model call; results come back
in the order of `requests`, with padding removed.""",
        "decision": {
            "prompt": "What do you do before approving?",
            "options": [
                {"id": "approve", "label": "Approve: the tests pass and the padding numbers are better",
                 "why": "The tests only exercise one generous token limit and never compare result order with the input "
                        "order. Passing them says nothing about the two limits or the ordering the contract requires."},
                {"id": "more_same_tests", "label": "Ask the agent for more tests like the existing ones, then approve",
                 "why": "More tests of the same shape share the same blind spots: a generous token limit and no ordering "
                        "check. The agent will write tests its own code passes."},
                {"id": "check_boundaries", "label": "Check each contract clause at its boundary: unsorted input and result order, a tight token limit with padding, and a request count that doesn't fill the last batch",
                 "correct": True,
                 "why": "The PR's tests use input that is already sorted, a generous token limit and counts that divide "
                        "evenly, so they never reach a boundary. A sorting change is exactly the kind that silently returns "
                        "results in the wrong order, forgets that padding counts towards the token limit or drops the last "
                        "partial batch."},
                {"id": "benchmark", "label": "Re-run the padding benchmark on a bigger mix to confirm the gain",
                 "why": "The gain is real and is not the risk. A faster batcher that breaks the contract is still broken."},
            ],
        },
        "task": {"gym": "terminal", "slug": "review_batching_pr"},
        "agent_role": "Ask your agent to write the boundary tests first, from the README alone, without looking at the "
                      "code. Run them against the PR before anyone touches the implementation.",
        "checks": "Your decision is checked here. Hidden tests call `run_batched` on many request mixes with a model "
                  "that checks every batch, the results, both limits and the number of model calls.",
        "debrief": """**Why boundaries.** Agent-written tests share the agent's assumptions. Review against the written
contract, one clause at a time, and test each clause where it is tight: the token limit with padding counted, the
row limit, the request that is too long, and the order of results.

**What agents tend to miss.** Sorting changes order; the fix is to remember each request's original index. A
padded batch is `rows x width`, not the sum of lengths. And the batch still open when the loop ends has to run
too: tests whose counts divide evenly never notice it is dropped.

**Plausible failure.** "Ask for more tests" feels diligent, but the agent will write more tests its code passes.
Write or dictate the boundary cases yourself.""",
    },
    {
        "id": "ml-eval-regression",
        "title": "The eval says +13 points, users say worse",
        "category": "ML pipeline",
        "difficulty": "medium",
        "minutes": 30,
        "pilot": False,
        "simulated": False,
        "brief": "After a fine-tune, the QA eval jumped from 71% to 84%, but support tickets about wrong answers "
                 "doubled. Decide what to do before anyone ships the model, then make the eval follow its written rule "
                 "and verify the number on held-out examples.",
        "starter": "Eval output from both runs and a few lines of the data, then the eval repository in a workspace.",
        "evidence": """Eval output, old model and new fine-tune (same `eval.py`, same test file):

```
                     old       new
scored               500       461
correct              355       388
accuracy             0.7100    0.8416
```

Notes from the run:

- The new predictions file has 612 lines for 500 test ids: the model server timed out and was retried.
- 52 test prompts also appear, after lowercasing and whitespace cleanup, in this fine-tune's training data.
- `eval.py` skips rows with an `error` field instead of counting them.

`EVAL.md` (the rule the team agreed on): only the first prediction per id counts; errors and missing
predictions are wrong; a test item whose normalized prompt matches a training prompt is excluded.""",
        "decision": {
            "prompt": "What do you do first?",
            "options": [
                {"id": "ship", "label": "Ship: 84% is a clear win and the tickets may be noise",
                 "why": "The 13 points come from the eval, and the notes list three ways it inflates the number. "
                        "Ship decisions need a score you trust first."},
                {"id": "more_samples", "label": "Re-run the eval on a larger sample to reduce noise",
                 "why": "More samples through the same eval reproduce the same biases with a tighter error bar. The "
                        "problem is not variance."},
                {"id": "fix_eval", "label": "Make eval.py follow EVAL.md: first prediction only, errors count as wrong, exclude contaminated items; then re-score both models",
                 "correct": True,
                 "why": "Retries let the eval keep the best of several answers, skipped errors shrink the denominator "
                        "(461 scored, not 500) and contaminated items reward memorization. Fix the eval, then compare "
                        "both models on the honest held-out set."},
                {"id": "compare_old", "label": "Compare against last week's model on the same eval output and ship if it is still ahead",
                 "why": "A comparison through a broken eval is still broken: the new model gains the most from "
                        "contamination because it trained on those prompts."},
            ],
        },
        "task": {"gym": "terminal", "slug": "honest_eval"},
        "agent_role": "Let the agent implement EVAL.md. Then ask it for three tiny input files that each isolate one "
                      "rule (a retried id, an error row, a contaminated prompt) and check its output by hand.",
        "checks": "Your decision is checked here. Hidden tests run `eval.py` on fresh train, test and prediction files "
                  "and compare its four output lines exactly.",
        "debrief": """**Why fix the eval first.** A quality regression hidden by an eval is still a regression. The
denominator dropped (461 of 500 scored), retries let the eval pick a lucky answer and 52 test prompts were in
training. Each of those inflates the new model more than the old one.

**What agents tend to miss.** "First prediction counts" means the first row for an id *whatever it is*, an error
included. Contamination compares *normalized* prompts, so the normalization has to be exactly the written one.

**Plausible failure.** Re-running on more data feels rigorous but measures the same bias more precisely.""",
    },
    {
        "id": "startup-cto-split",
        "title": "Three specialists, one release",
        "category": "Startup CTO",
        "difficulty": "hard",
        "minutes": 45,
        "pilot": False,
        "simulated": False,
        "brief": "The shop's checkout double-charges, misprices and its ledger drifts. You lead two agents and "
                 "yourself. Decide how to split the four parts and how you'll handle the shared file both agents want to "
                 "edit, then run the team task.",
        "starter": "The team brief and a status board, then the shop repository as a team task.",
        "evidence": """Parts (each module's docstring is its contract):

| Part | Module | Kind |
| --- | --- | --- |
| Money handling loses cents | `shop/money.py` | mechanical |
| Prices disagree with finance's policy | `shop/pricing.py` + `POLICY.md` | judgment |
| Gateway timeouts double-charge customers | `shop/payments.py` | judgment |
| Refunds make the ledger drift | `shop/ledger.py` | mechanical |

Shared, not where the bugs are: `shop/checkout.py`, `shop/gateway.py`.

Your team: **you** (you know finance's intent and what a double charge costs the business), **Agent A**
(fast, good at mechanical fixes with tests), **Agent B** (careful, slower).

Ten minutes in, both agents propose a change to `shop/checkout.py`: A to round money there, B to add a
retry around the gateway call there.""",
        "decision": {
            "prompt": "How do you split the work and handle the checkout.py conflict?",
            "options": [
                {"id": "agents_all", "label": "Give two parts to each agent and review at the end; accept whichever checkout.py change lands first",
                 "why": "The judgment parts need someone who knows the policy and the cost of a double charge, and a "
                        "first-come merge of a shared file is how integration bugs ship. Reviewing everything at the end "
                        "also makes the review the bottleneck."},
                {"id": "split_by_kind", "label": "Agents take money and ledger; you own pricing and payments; reject both checkout.py changes and ask each agent to fix the bug in its own module; review every merge",
                 "correct": True,
                 "why": "Mechanical parts with clear contracts suit agents; the policy and failure semantics need your "
                        "judgment. The shared file is not where the bugs are: rounding belongs in money.py and retries "
                        "in payments.py, so both conflicts disappear when each fix goes where its contract is."},
                {"id": "human_mechanical", "label": "You take money and ledger to keep them safe; agents take pricing and payments",
                 "why": "Backwards: you spend your time on the parts an agent can verify with tests and hand the policy "
                        "reading and failure reasoning to the agents."},
                {"id": "merge_both", "label": "Split by part, then merge both checkout.py changes so neither agent is blocked",
                 "why": "Two changes to a shared file in the same place: rounding twice and retrying a charge without an "
                        "idempotency key. Both compile, the books still don't balance."},
            ],
        },
        "task": {"gym": "teams", "slug": "checkout_ledger"},
        "agent_role": "Create one card per part, assign the mechanical ones to agents, keep the judgment ones, and require "
                      "a reviewer on every merge. When an agent proposes touching a shared file, send it back with the "
                      "module where the fix belongs.",
        "checks": "Your decision is checked here. Hidden checks score each part on its own and replay other days "
                  "through the verifier's own checkout and a differently flaky gateway.",
        "debrief": """**Why split by kind.** A lead's leverage is routing: mechanical work with a crisp contract to the
agents, policy and failure semantics to the person who knows what they cost. Review every merge so the parts meet.

**The integration conflict.** Two agents editing the same shared file is a signal that a fix is in the wrong
place. The contracts put rounding in `money.py` and retry semantics in `payments.py`; asking each agent to move its
change there removes the conflict instead of resolving it.

**Plausible failure.** Merging both changes looks unblocking and passes the quick check, but money is rounded twice
and a timed-out charge is retried without its idempotency key.""",
    },
    {
        "id": "cost-one-dollar",
        "title": "One dollar to fix it",
        "category": "Cost challenge",
        "difficulty": "easy",
        "minutes": 10,
        "pilot": False,
        "simulated": True,
        "brief": "You have a hard $1 cap to get four failing tests passing with agents. Pick the strategy with the best "
                 "chance of passing that can never exceed the cap. A simulation: no model is called.",
        "starter": "Illustrative prices, token counts per call and simulated pass rates for four strategies.",
        "evidence": None,  # built from the tables above
        "decision": None,  # built from the tables above
        "task": None,
        "agent_role": "None: this is a simulation. The cap works the same way for a real attempt: set a budget on the "
                      "attempt and the board stops new calls once it would be exceeded.",
        "checks": "Your decision is checked here. The worst case of each strategy is computed from the tables, so the "
                  "answer is the same every time.",
        "debrief": """**Why the worst case.** A hard cap stops the run when it would be exceeded, and a stopped run scores
nothing. So compare strategies by what they *can* spend, not what they usually spend.

**Why drafts plus review.** Cheap models handle most of the reading and writing; the expensive model is worth it at
the one point where judgment pays off: reviewing the final diff and fixing the boundary case.

**Plausible failure.** The frontier-only strategy has the best pass rate and usually costs less than $1, but its
worst case is over the cap, and the runs that hit it are exactly the hard ones.""",
    },
]


def _materialize(scenario: dict) -> dict:
    if scenario["id"] == "cost-one-dollar":
        return {**scenario, "evidence": _cost_evidence(),
                "decision": {"prompt": "Which strategy do you run?", "options": _cost_options()}}
    return scenario


def all_scenarios() -> list[dict]:
    return [_materialize(s) for s in SCENARIOS]


def get(scenario_id: str) -> dict | None:
    return next((s for s in all_scenarios() if s["id"] == scenario_id), None)


def correct_option(scenario: dict) -> str:
    return next(o["id"] for o in scenario["decision"]["options"] if o.get("correct"))


PUBLIC = ("id", "title", "category", "difficulty", "minutes", "pilot", "simulated", "brief", "starter", "evidence",
          "task", "agent_role", "checks")


def public(scenario: dict) -> dict:
    """What anyone may see before deciding: no answer, no explanations, no debrief."""
    out = {key: scenario[key] for key in PUBLIC}
    out["decision"] = {"prompt": scenario["decision"]["prompt"],
                       "options": [{"id": o["id"], "label": o["label"]} for o in scenario["decision"]["options"]]}
    return out


def revealed(scenario: dict) -> dict:
    out = public(scenario)
    out["decision"]["options"] = [{"id": o["id"], "label": o["label"], "correct": bool(o.get("correct")), "why": o["why"]}
                                  for o in scenario["decision"]["options"]]
    out["debrief"] = scenario["debrief"]
    return out


def status(decision: dict | None, task: dict | None, passed: bool) -> str:
    """not_started -> decided -> complete (decided, and the linked task passed or there is none)."""
    if not decision:
        return "not_started"
    return "complete" if task is None or passed else "decided"


def record(store, uid: str, scenario: dict, option: str) -> dict:
    """Keep the first decision as the result; count later tries. One write."""
    options = {o["id"] for o in scenario["decision"]["options"]}
    if option not in options:
        raise HTTPException(400, "Choose one of the scenario's options")
    correct = option == correct_option(scenario)
    at = now()

    def update(doc):
        doc = dict(doc or {})
        decisions = dict(doc.get("decisions") or {})
        mine = dict(decisions.get(scenario["id"]) or {})
        if not mine:
            mine = {"first": option, "first_correct": correct, "at": at, "tries": 0}
        mine["tries"] = int(mine.get("tries") or 0) + 1
        mine["last"] = option
        mine["last_at"] = at
        decisions[scenario["id"]] = mine
        doc["decisions"] = decisions
        return doc

    return store.transact(COLLECTION, uid, update)["decisions"][scenario["id"]]


def _store():
    from gymhub.board import app

    return app.store


def _person(who: Principal = Depends(principal)) -> Principal:
    if who.agent:
        raise HTTPException(403, "Scenarios are for people: the decision is yours")
    return who


def _passes(store, uid: str, scenarios: list[dict]) -> dict[str, bool]:
    """Which linked tasks this person has passed in practice, by "gym/slug". Reads one pointer per task and one
    session query, only when a scenario links a task."""
    from gymhub.envtasks.routes import _practice_passes

    versions = {}
    for s in scenarios:
        if s["task"]:
            key = f"{s['task']['gym']}/{s['task']['slug']}"
            pointer = store.get("env_tasks", f"{s['task']['gym']}__{s['task']['slug']}")
            if pointer and pointer.get("version"):
                versions[key] = pointer["version"]
    passed = _practice_passes(store, uid, set(versions.values())) if versions else set()
    return {key: version in passed for key, version in versions.items()}


def _progress_row(scenario: dict, decision: dict | None, passes: dict[str, bool]) -> dict:
    key = f"{scenario['task']['gym']}/{scenario['task']['slug']}" if scenario["task"] else None
    return {"status": status(decision, scenario["task"], passes.get(key, False) if key else False),
            "task_available": key in passes if key else None,
            "task_passed": passes.get(key) if key else None,
            "first_correct": decision.get("first_correct") if decision else None,
            "tries": decision.get("tries", 0) if decision else 0}


@router.get("/api/env/scenarios")
def list_scenarios(who: Principal = Depends(_person)):
    store = _store()
    scenarios = all_scenarios()
    decisions = (store.get(COLLECTION, who.user.uid) or {}).get("decisions") or {}
    passes = _passes(store, who.user.uid, scenarios)
    rows = [{**public(s), "progress": _progress_row(s, decisions.get(s["id"]), passes)} for s in scenarios]
    return {"scenarios": rows, "categories": list(CATEGORIES)}


@router.get("/api/env/scenarios/{scenario_id}")
def one_scenario(scenario_id: str, who: Principal = Depends(_person)):
    store = _store()
    scenario = get(scenario_id)
    if not scenario:
        raise HTTPException(404, "No such scenario")
    decision = ((store.get(COLLECTION, who.user.uid) or {}).get("decisions") or {}).get(scenario_id)
    passes = _passes(store, who.user.uid, [scenario])
    out = revealed(scenario) if decision else public(scenario)
    out["progress"] = _progress_row(scenario, decision, passes)
    if decision:
        out["progress"]["first"] = decision.get("first")
        out["progress"]["last"] = decision.get("last")
    return out


@router.post("/api/env/scenarios/{scenario_id}/decision")
async def decide(scenario_id: str, request: Request, who: Principal = Depends(_person)):
    scenario = get(scenario_id)
    if not scenario:
        raise HTTPException(404, "No such scenario")
    try:
        body = await request.json()
    except ValueError:
        body = None
    option = body.get("option") if isinstance(body, dict) else None
    if not isinstance(option, str):
        raise HTTPException(400, "Send {\"option\": \"<id>\"}")
    mine = record(_store(), who.user.uid, scenario, option)
    chosen = next(o for o in scenario["decision"]["options"] if o["id"] == option)
    return {"correct": bool(chosen.get("correct")), "why": chosen["why"], "first_correct": mine["first_correct"],
            "tries": mine["tries"], "scenario": revealed(scenario)}
