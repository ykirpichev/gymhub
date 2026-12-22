"""The delayed FlashAttention task uses the existing CPU grader in an isolated check."""

GYM = "flash-attention"
SLUG = "shard_merge"
WEEK = 7 * 86400


def matches(gym, slug):
    return gym == GYM and slug == SLUG


def status(record, solved_at, now):
    """Use the original solve, even if a scheduled review was done in between."""
    if not solved_at:
        return None
    due = solved_at + WEEK
    return {"due_at": due, "ready": now >= due and not record.get("week_passed_at"),
            "passed_at": record.get("week_passed_at"), "first_ok": record.get("week_first_ok")}


def grade(store, job, ok, at):
    """Keep this result separate from the general spaced review and mastery schedule."""
    key = f"{job['uid']}__{GYM}__{SLUG}"

    def record(doc):
        if not doc or doc.get("week_check") != job["check"] or doc.get("week_passed_at"):
            return doc or {}
        result = {**doc, "week_first_ok": doc.get("week_first_ok", ok)}
        if ok:
            result.update(week_passed_at=at, week_job=job["id"], week_check=None)
        return result

    saved = store.transact("reviews", key, record)
    if saved.get("week_job") == job["id"]:
        return {"week_passed_at": at, "week_first_ok": saved["week_first_ok"]}
    return {}


TITLE = "Merge a stream of attention summaries"
STATEMENT = """A server receives partial attention results one at a time. Each worker now sends
only a pair `(log_z, out)`. Here `log_z` is the natural log of the sum of the exponentials
of the worker's scores, and `out` is its normalized output vector.

Implement `combine(left, right)`. Return the same pair for the union of two nonempty
groups. Either input may already combine several workers. Both vectors have the same width.
Keep the result finite even when log totals are near −1000 or 1000.

For example, combining `(0, [2, 4])` and `(0, [6, 2])` gives `(log(2), [4, 3])`.

The grader converts each nonempty shard to this format, folds your function over the stream
and converts the result back to the original exercise format for comparison. Write only
`combine`. Empty shards are handled for you."""
STARTER = """import math


def combine(left, right):
    log_a, out_a = left
    log_b, out_b = right
    # Return the combined log total and output vector.
    raise NotImplementedError
"""

# Appended only inside jobs with a server-bound week check. Run and Submit
# exercise the same function. The board never executes learner code.
DRIVER = """

def solve(shards):
    import math
    total = None
    peak = None
    for m, mass, out in shards:
        if m is None or not mass:
            continue
        peak = m if peak is None else max(peak, m)
        part = (m + math.log(mass), out)
        total = part if total is None else combine(total, part)
    if total is None:
        return [None, 0, None]
    log_z, out = total
    return [peak, math.exp(log_z - peak), out]
"""
