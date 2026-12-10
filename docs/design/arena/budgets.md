# Compute budgets and teardown — C2 first slice

Issue: [gymhub#131](https://github.com/ykirpichev/gymhub/issues/131). Code: `gymhub/envtasks/benchmarks/budgets.py`.
It follows [admission](admission.md): pure single-document transactions, and no routes, provider calls,
workers or schedules. Schema-2 ledgers (verification reserve, receipt window, fence) are a separate
module, `budgets_v2.py`, described in [verification window](verification-window.md#budget-ledger-schema-2-implementation-step-2).
The functions here stay schema 1 only and refuse schema-2 sessions.

## What it adds

Each bound session intent gets one ledger, `benchmark_budgets/{session_id}`. Every operation, `read`
included, first re-derives the attempt's context and fails closed:

1. the intent's admission ledger holds this session as a **bound** reservation;
2. that ledger's context equals what the frozen edition and immutable task give now (`admission._context`);
3. the stored intent equals, canonically, what `admission.materialize` would write for it;
4. the budget ledger's caps, admission time and deadline equal that context.

A changed cap, deadline, entrant or reservation anywhere in that chain is refused, never repaired.

**Trust boundary.** This is reservation accounting, not a runtime cost limiter by itself. Callers
authenticate the entrant or worker, pass trusted board time, size each hold at the resource's worst case,
refuse to start a resource whose hold was refused, and confirm a resource has stopped before settling it.

| Call | When | Effect |
|---|---|---|
| `hold(session, key, resource, micro_usd, at, lease_sec)` | before anything GymHub pays for starts (a sandbox, a verification) | Reserves the resource's worst-case cost. Refused if open holds + charges + this hold would pass `compute_micro_usd`, or if the attempt's deadline has passed. A replayed key returns the same hold and cannot change its resource or amount. The lease (≤ 1 h) is clamped to the deadline. |
| `settle(session, hold_id, measured, at)` | after the resource stopped | The charge becomes the measured micro-USD. `None` (no measurement) charges the whole hold. A measurement above the hold is recorded as an overrun, not capped away. Repeating the same settlement is a no-op; a different cost conflicts. |
| any transaction | — | A hold past its lease becomes `expired` and is charged in full: the worker died or never reported, and the resource may still run. A later settlement with a real measurement replaces that worst case. |
| `teardown(session, at)` | when an executor acts | Lists the resources to stop now: expired holds, plus every open hold once the deadline has passed. The executor stops them, then settles each. |
| `declare_model(session, member, micro_usd, at)` | when an entrant reports its own model spend | Cumulative per member (the highest value counts, so retries never add). Compared with `model_micro_usd`. |
| `usage(doc)` / `read(store, session)` | for the result | `compute_micro_usd` (charged), `held_micro_usd` (still open), `model_micro_usd` (**null when nobody declared: unknown, never 0**), `unmeasured_holds`, `caps`, `over`. |

```text
held ──settle(measured | None)──> settled
  │                                   ▲
  └──lease passes──> expired ──settle─┘   (charged in full until measured)
```

GymHub's compute cap and the entrant's model spend are separate. Model spend never consumes the compute
cap, and GymHub never meters or pays for a bring-your-own model.

## Failure cases covered by tests

`tests/test_benchmark_budgets.py` (65 tests, SQLite):

- 16 concurrent holds of 300 against a cap of 1000: exactly 3 succeed.
- replayed hold keys, replayed and conflicting settlements;
- worker death: the lease expires, the hold is charged in full, `teardown` names it, and a late measurement replaces the charge;
- deadline: no new holds, and open holds are torn down at the deadline;
- overrun: recorded, marked `over`, and further holds are refused;
- model cost: null until declared, cumulative max per member, and over its own cap;
- every operation refuses a tampered intent (cap, deadline, admission time, entrant, reservation, extra or missing
  fields), an admission ledger that no longer matches the frozen edition, and a budget ledger with other caps;
- bad timestamps: settled before held, held after the deadline, a zero-length lease, an expired hold with a
  settlement time, and board time before the hold or the admission;
- a corrupt ledger or a raised cap is refused, never repaired;
- every callback is pure when Firestore retries it.

`tests/test_benchmark_firestore.py` runs the same ledger on SQLite and on a real local Firestore emulator
(CI job "Arena Firestore integration", loopback demo project, no credentials):

- 6 concurrent holds of 300 against a cap of 1000: exactly 3 commit, and the ledger holds only those 3;
- 4 concurrent replays of one hold key hold once and return the same hold;
- a lost reply after `hold` or `settle` commits: the retry with the exact hold key returns the committed
  hold and writes nothing new, and a retried settlement with another cost is refused;
- lease expiry under concurrent `teardown`: charged in full and still counted against the cap; of 3 racing
  late settlements with different costs exactly one wins;
- a tampered intent, admission ledger or budget cap makes every operation fail and writes nothing.

Only an explicit Firestore ABORTED is retried by the test, with the same key; any other exception fails it.

## Not done here (next C2 slices and gates)

- **Wiring.** `remote.py` and the Modal task host don't call `hold`, `settle` or `teardown` yet, and the
  host's usage report (`spend.price`) isn't converted to micro-USD settlements. Legacy sessions keep
  `budget.py` and `spend.py` unchanged.
- **Who calls teardown.** Nothing discovers ledgers or sweeps them. Per Yury's rule there are no scheduled
  Modal functions, so the board calls `teardown` when it handles the attempt (open, submit, finish), not on a timer.
- **Hold amounts.** A sandbox's worst case is its lease × price at its resources (`spend.price`), and a
  verification's is `verify_sec` × price. Those numbers are chosen by the caller and not fixed here.
- Account export/deletion and retention for the new collection (ledgers
  name no person; session IDs link to entrant IDs through intents).
