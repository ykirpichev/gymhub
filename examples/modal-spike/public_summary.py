"""Bounded public evidence for scripted staging checks; raw diagnostics stay on the runner.

This reports platform smoke checks, not agent ability, provider cleanup proof or actual billing.
The runner exit code is an independent gate; a partial/malformed report never converts it to success.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

MAX_REPORT_BYTES = 1024 * 1024
MAX_ROWS = 1000
TIMINGS = ("session_ready_s", "agent-a_workspace_ready_s", "agent-b_workspace_ready_s",
           "to_main_s", "submit_to_verdict_s", "sandboxes_closed_s")
CHECKS = ("agents_worked", "main_passed", "trusted_tier", "agent_landed", "asked_a_person", "fast_lane_used",
          "agent_approved", "cards_done", "sandboxes_closed")  # team_e2e.py; names only, never the details
STATUSES = {"passed", "failed", "infra_error", "verifier_error", "error", "timeout"}
TIERS = {"trusted_worker", "self_reported", "local"}


def number(value, maximum):
    if value is None:
        return None
    if type(value) not in (int, float) or not math.isfinite(value) or not 0 <= value <= maximum:
        raise ValueError("invalid numeric field")
    return value


def verdict(value):
    if value is None:
        value = {}
    if type(value) is not dict:
        raise ValueError("invalid result")
    status, tier = value.get("status"), value.get("tier")
    if status is not None and (type(status) is not str or status not in STATUSES):
        raise ValueError("invalid status")
    if tier is not None and (type(tier) is not str or tier not in TIERS):
        raise ValueError("invalid tier")
    return {"status": status, "reward": number(value.get("reward"), 1), "tier": tier}


def rows(value):
    if value is None:
        return None
    if type(value) is not list or len(value) > MAX_ROWS or any(type(row) is not dict for row in value):
        raise ValueError("invalid rows")
    return len(value)


def summary(raw, scenario, exit_code):
    if scenario not in ("agent", "team") or type(exit_code) is not int or not 0 <= exit_code <= 255:
        raise ValueError("invalid trusted invocation")
    base = {"schema": 1, "kind": "modal_e2e_summary", "scenario": scenario,
            "runner_exit_code": exit_code, "checks_passed": False, "code": "invalid_report",
            "provider_cleanup": "not_verified", "cost": {"source": "board_estimate",
                "estimated_usd": None, "actual_provider_usd": None}}
    try:
        if type(raw) is not dict:
            raise ValueError("invalid report")
        failures = raw.get("failures")
        if type(failures) is not list or len(failures) > MAX_ROWS or any(type(item) is not str for item in failures):
            raise ValueError("invalid failures")
        spend = raw.get("modal_spend")
        spend = {} if spend is None else spend
        if type(spend) is not dict:
            raise ValueError("invalid estimate")
        cost = {**base["cost"], "estimated_usd": number(spend.get("usd"), 1000000)}
        public = {**base, "failure_count": len(failures), "cost": cost}
        if scenario == "agent":
            attempts = {}
            for key in ("solved", "untouched"):
                attempt = raw.get(key)
                attempt = {} if attempt is None else attempt
                if type(attempt) is not dict:
                    raise ValueError("invalid attempt")
                attempts[key] = {"result": verdict(attempt.get("result")),
                    "ready_s": number(attempt.get("ready_s"), 86400),
                    "submit_to_verdict_s": number(attempt.get("submit_to_verdict_s"), 86400)}
            public["attempts"] = attempts
            expected = all(attempts[key]["result"] == {"status": status, "reward": reward, "tier": "trusted_worker"}
                           for key, status, reward in (("solved", "passed", 1), ("untouched", "failed", 0)))
        else:
            public["result"] = verdict(raw.get("result"))
            timings = raw.get("timings")
            timings = {} if timings is None else timings
            if type(timings) is not dict:
                raise ValueError("invalid timings")
            public["timings"] = {key: number(timings.get(key), 86400) for key in TIMINGS}
            public["counts"] = {key: rows(raw.get(key)) for key in ("cards", "merges", "record", "person_inbox")}
            failed = raw.get("failed_checks")
            public["failed_checks"] = [name for name in CHECKS if type(failed) is list and name in failed]
            expected = public["result"] == {"status": "passed", "reward": 1, "tier": "trusted_worker"}
        public["checks_passed"] = exit_code == 0 and not failures and expected
        public["code"] = "runner_failed" if exit_code else "passed" if public["checks_passed"] else "checks_failed"
        return public
    except (ValueError, TypeError, OverflowError):
        return base  # Fixed output only; never serialize the exception or the raw input.


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate key")
        result[key] = value
    return result


def _constant(value):
    raise ValueError("non-finite JSON number")


def load(path):
    with Path(path).open("rb") as source:
        data = source.read(MAX_REPORT_BYTES + 1)
    if len(data) > MAX_REPORT_BYTES:
        raise ValueError("oversized report")
    return json.loads(data, object_pairs_hook=_object, parse_constant=_constant)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--scenario", choices=("agent", "team"), required=True)
    parser.add_argument("--exit-code", type=int, choices=range(256), required=True, metavar="0..255")
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        raw = load(args.report)
    except (OSError, ValueError, UnicodeError, RecursionError):
        raw = None
    public = summary(raw, args.scenario, args.exit_code)
    text = json.dumps(public, indent=2, allow_nan=False) + "\n"
    print(text, end="")
    try:
        args.out.write_text(text)
    except OSError:
        print("summary_write_failed")
        return 1
    return 0 if public["checks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
