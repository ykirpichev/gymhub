"""Shared monthly policy for the publisher, Cloud Run infrastructure and Modal polling."""
from math import ceil

POLICY_ID = "background-budget"
POLICY = {
    "monthly_micro_usd": 15_000_000,
    "cloud_micro_usd": 5_000_000,
    "polling_micro_usd": 5_000_000,
    "paper_micro_usd": 5_000_000,
}
POLL_INTERVAL = {"gymhub-hosted-agents-prod": 120, "gymhub-hosted-agents-staging": 300}
POLL_RESOURCES = dict(cpu=0.125, memory=256, timeout=55, scaledown_window=2, max_containers=1)


def polling_estimate():
    """Microdollars for a 31-day month at full timeout plus idle and 10s startup per poll."""
    r = POLL_RESOURCES
    # Modal list prices per second in microdollars (same rates as hosted_runs).
    rate = 13.1 * r["cpu"] + 2.22 * r["memory"] / 1024
    seconds = r["timeout"] + r["scaledown_window"] + 10
    calls = sum(ceil(31 * 86400 / interval) for interval in POLL_INTERVAL.values())
    return ceil(rate * seconds * calls * r["max_containers"])


def paper_limit(policy):
    """Keep the infrastructure reserves unavailable to all paper calls, including repairs."""
    if not isinstance(policy, dict) or any(type(policy.get(k)) is not int for k in POLICY):
        return 0
    if any(policy[k] < POLICY[k] for k in ("cloud_micro_usd", "polling_micro_usd")):
        return 0
    total = min(policy["monthly_micro_usd"], POLICY["monthly_micro_usd"])
    remaining = total - policy["cloud_micro_usd"] - policy["polling_micro_usd"]
    return max(0, min(remaining, policy["paper_micro_usd"], POLICY["paper_micro_usd"]))


def check():
    if (POLICY["monthly_micro_usd"] != 15_000_000 or paper_limit(POLICY) != 5_000_000
            or polling_estimate() > POLICY["polling_micro_usd"]):
        raise RuntimeError("Background services exceed the $15 monthly budget")
