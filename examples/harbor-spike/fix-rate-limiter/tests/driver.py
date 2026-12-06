"""Runs as an unprivileged user: the only process that imports the participant's code.

Reads {"limit", "window", "calls": [[client, t], ...]} lines on stdin and prints, per line, the
list of allow() answers as JSON. It cannot read /tests or write /logs/verifier.
"""
import json
import sys

sys.path.insert(0, "/app")
from ratelimit import SlidingWindowLimiter  # noqa: E402

for line in sys.stdin:
    case = json.loads(line)
    limiter = SlidingWindowLimiter(case["limit"], case["window"])
    print(json.dumps([limiter.allow(client, t) for client, t in case["calls"]]), flush=True)
