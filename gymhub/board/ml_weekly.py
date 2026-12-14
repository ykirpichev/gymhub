"""ML 100 weekly challenges. The board's existing graded submissions are the scorecard."""

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone

from gymhub import catalog, gymaccess
from gymhub.store import problem_id


@dataclass(frozen=True)
class Challenge:
    title: str
    brief: str
    checks: tuple[str, str]
    code: str
    debrief: str


# Keep this rotation stable for dated links. Each case has two checks and one CPU exercise.
FIRST = date(2026, 12, 7)
WEEK = timedelta(days=7)
ROTATION = (
    Challenge(
        "Recover the missing events",
        "A feature pipeline undercounts events when several rows belong to one customer. "
        "Trace how NumPy writes to arrays, then build a reducer that keeps every event.",
        ("pytorch-numpy/view_or_copy", "pytorch-numpy/repeated_index_add"),
        "pytorch-numpy/segment_sum",
        "Try a batch with repeated customer IDs and one absent ID. The group counts should add up "
        "to the batch size, and the group sums should reproduce the original column totals.",
    ),
    Challenge(
        "Audit a suspiciously good classifier",
        "Offline scores jumped after a data refresh, but reviewers see more false alarms. "
        "Look for leakage, check the confusion matrix and implement a metrics report.",
        ("ml-fundamentals/spot_leakage", "ml-fundamentals/precision_recall_calc"),
        "ml-coding/binary_metrics_roc_auc",
        "Compare precision at the deployed threshold with ROC-AUC. A model can rank examples well "
        "and still send too many false positives to reviewers.",
    ),
    Challenge(
        "Stabilize a churn model",
        "A churn model reports infinite loss on confident predictions. Trace a logit through "
        "the sigmoid and loss, then fit a numerically stable logistic regression.",
        ("ml-fundamentals/sigmoid_calc", "ml-fundamentals/bce_calc"),
        "ml-coding/logistic_regression_gd",
        "Test logits near both −1000 and 1000 with both labels. Even confidently wrong predictions "
        "should produce finite loss and gradients.",
    ),
    Challenge(
        "Find the missing gradient",
        "A shared bias learns too slowly. Check how gradients combine across passes and branches, "
        "then reduce a broadcast gradient back to the parameter shape.",
        ("pytorch-numpy/grad_accumulation", "pytorch-numpy/used_twice_grad"),
        "ml-coding/unbroadcast_grad",
        "Duplicate a batch under a summed loss. A shared bias should receive twice the gradient "
        "with exactly the same parameter shape.",
    ),
    Challenge(
        "Stop the training loss from overflowing",
        "A mixed-precision training run starts returning NaNs. Identify the limits of FP16, "
        "decide when scaling helps and implement stable cross-entropy.",
        ("pytorch-numpy/fp16_max", "pytorch-numpy/needs_scaler"),
        "ml-coding/softmax_cross_entropy",
        "Add the same large constant to every logit in a row. The probabilities and loss should "
        "stay the same within floating-point tolerance.",
    ),
    Challenge(
        "Set a fraud alert threshold",
        "A fraud detector has high accuracy but misses costly cases. Work out the error tradeoff "
        "and measure how closely confidence tracks observed outcomes.",
        ("ml-fundamentals/imbalance_metrics", "ml-fundamentals/cost_threshold"),
        "ml-fundamentals/ece_score",
        "Inspect calibration near the decision threshold. A low average calibration error can hide "
        "a poorly calibrated group right where decisions change.",
    ),
    Challenge(
        "Fit long sequences into memory",
        "Training stalls on batches of long examples. Check the distributed step count and global "
        "batch size, then pack sequences into batches with a fixed token budget.",
        ("pytorch-numpy/steps_per_epoch", "pytorch-numpy/effective_batch"),
        "pytorch-numpy/token_budget_batches",
        "Check that every index appears once and compare padding against fixed-size batching. "
        "Include a sequence exactly at the budget.",
    ),
    Challenge(
        "Keep future tokens out of attention",
        "A decoder scores well in training and fails during generation. Verify attention scaling "
        "and head dimensions, then implement masked attention.",
        ("llm-fundamentals/why_scale_sqrt_dk", "ml-coding/mha_shapes"),
        "ml-coding/scaled_dot_product_attention",
        "Change a future token’s value while keeping a causal mask. Earlier outputs must stay "
        "unchanged, even when the masked value is very large.",
    ),
    Challenge(
        "Combine two search engines",
        "Keyword search and vector search disagree on the best documents. Measure retrieval "
        "quality and implement rank fusion without assuming comparable scores.",
        ("llm-fundamentals/recall_at_five", "llm-fundamentals/mrr_first_hit"),
        "ml-coding/rank_fusion",
        "Evaluate both inputs and the fused list on the same queries. Check first-hit rank as well "
        "as recall to see whether broader coverage pushed a strong result down.",
    ),
    Challenge(
        "Speed up token generation",
        "Long conversations slow down after the first token. Identify the affected serving metric, "
        "separate prefill from decode and implement a key–value cache.",
        ("llm-fundamentals/serving_metrics", "llm-fundamentals/prefill_vs_decode"),
        "ml-coding/kv_cache",
        "Compare each cached decode step with attention over the full prefix. Verify the final slot "
        "works and that exceeding capacity fails explicitly.",
    ),
)


def edition(at: float, week: str | None = None) -> tuple[date, Challenge, bool]:
    today = datetime.fromtimestamp(at, timezone.utc).date()
    current = today - timedelta(days=today.weekday())
    start = date.fromisoformat(week) if week is not None else current
    if not FIRST <= start <= current or start.weekday() or (week is not None and start.isoformat() != week):
        raise ValueError("Expected an elapsed or current Monday in YYYY-MM-DD format")
    return start, ROTATION[((start - FIRST) // WEEK) % len(ROTATION)], start == current


def _status(store, uid, key, action, start):
    # Scope even admin queries to the learner. Run, save and benchmark jobs never count.
    filters = {"uid": uid, "problem": problem_id(*key.split("/")), "action": action}
    pending = attempted = False
    for _, job in store.where_all("jobs", filters):
        if not start <= (job.get("created_at") or 0) < start + WEEK.total_seconds():
            continue
        if job.get("status") in ("queued", "running"):
            pending = True
        elif job.get("status") == "done":
            if job.get("ok") is True:
                return "passed"
            attempted = True
    return "pending" if pending else "retry" if attempted else "open"


def scorecard(store, user, at: float, week: str | None = None) -> dict:
    start, case, active = edition(at, week)
    timestamp = datetime.combine(start, time.min, timezone.utc).timestamp()
    steps = []
    for key in (*case.checks, case.code):
        gym = catalog.gym(store, key.split("/")[0])
        if not gym or not gymaccess.listed(user.uid, user.is_admin, gym):
            steps.append({"status": "unavailable"})
            continue
        action = "test" if key == case.code else "answer"
        steps.append({"key": key, "status": _status(store, user.uid, key, action, timestamp)})
    return {
        "week": start.isoformat(), "active": active, "ends": (start + WEEK).isoformat(),
        "previous": (start - WEEK).isoformat() if start > FIRST else None,
        "title": case.title, "brief": case.brief, "debrief": case.debrief, "steps": steps,
    }
