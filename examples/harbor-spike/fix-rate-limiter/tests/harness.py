"""Runs as root in the verifier container: never imports the participant's code.

Feeds cases to driver.py (run as uid 65534 through setpriv), compares the answers with the private
reference below, and writes /logs/verifier/reward.json. Participant code can only change the answers
it prints, so the only way to score is to answer correctly.
"""
import json
import random
import subprocess
from collections import defaultdict, deque


def reference(limit, window, calls):
    hits, out = defaultdict(deque), []
    for client, t in calls:
        q = hits[client]
        while q and q[0] <= t - window:
            q.popleft()
        if len(q) >= limit:
            out.append(False)
            continue
        q.append(t)
        out.append(True)
    return out


def cases():
    yield {"name": "exact_limit", "limit": 3, "window": 10.0, "calls": [["a", t] for t in (0, 1, 2, 3)]}
    yield {"name": "ages_out_at_window", "limit": 2, "window": 10.0, "calls": [["a", 0], ["a", 5], ["a", 10], ["a", 14.9]]}
    yield {"name": "clients_independent", "limit": 1, "window": 10.0, "calls": [["a", 0], ["b", 0], ["a", 1]]}
    yield {"name": "refused_do_not_count", "limit": 1, "window": 10.0, "calls": [["a", 0], ["a", 5], ["a", 10]]}
    rng = random.Random()  # unseeded: a fresh hidden case each verification
    for i in range(4):
        calls, t = [], 0.0
        for _ in range(60):
            t += rng.choice([0, 0.5, 1, 2.5, 5])
            calls.append([rng.choice("abc"), t])
        yield {"name": f"random_{i}", "limit": rng.randint(1, 4), "window": rng.choice([3.0, 5.0, 10.0]), "calls": calls}


def main():
    all_cases = list(cases())
    stdin = "".join(json.dumps({k: c[k] for k in ("limit", "window", "calls")}) + "\n" for c in all_cases)
    proc = subprocess.run(["setpriv", "--reuid=65534", "--regid=65534", "--clear-groups", "--no-new-privs",
                           "python3", "-I", "/tmp/driver.py"], input=stdin, capture_output=True, text=True,
                          timeout=60, cwd="/tmp", env={"PATH": "/usr/local/bin:/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1"})
    answers = proc.stdout.splitlines()
    passed = 0
    for i, case in enumerate(all_cases):
        try:
            got = json.loads(answers[i])
        except (IndexError, ValueError):
            got = None
        ok = got == reference(case["limit"], case["window"], case["calls"])
        passed += ok
        print(f"{'PASS' if ok else 'FAIL'} {case['name']}")
    if proc.returncode != 0:
        print(proc.stderr[-2000:])
    with open("/logs/verifier/reward.json", "w") as f:
        json.dump({"reward": 1 if passed == len(all_cases) else 0, "tests_passed": passed,
                   "tests_total": len(all_cases)}, f)


main()
