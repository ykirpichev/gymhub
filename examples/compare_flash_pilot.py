"""Summarize consented FlashAttention pilot snapshots, including enrollment-only exports."""

import argparse
import json
from math import isfinite
from pathlib import Path
from statistics import median

ARMS = ("guided", "reading")
ITEMS = ("diagnostic", "retry", "apply", "transfer", "recall")


def number(value):
    return type(value) in (int, float) and isfinite(value) and value >= 0


def validate(row):
    if (not isinstance(row, dict) or row.get("schema") != "flash-1" or row.get("arm") not in ARMS
            or not isinstance(row.get("id"), str) or not row["id"]):
        raise ValueError("Expected a flash-1 pilot export")
    results = row.get("results")
    if not isinstance(results, dict):
        raise ValueError("Missing pilot results")
    if set(results).difference(ITEMS) or (row["arm"] == "reading" and "retry" in results):
        raise ValueError("Unknown item or wrong comparison arm")
    if "studySeconds" in row and not (number(row["studySeconds"]) and row["studySeconds"] <= 180):
        raise ValueError("Invalid study time")
    if "studySeconds" in row and "diagnostic" not in results:
        raise ValueError("Study time before diagnostic")
    if "apply" in results and "studySeconds" not in row:
        raise ValueError("Missing study time")
    last = 0
    required = {"diagnostic": "diagnostic", "retry": "diagnostic", "apply": "diagnostic",
                "transfer": "apply", "recall": "transfer"}
    for item in ITEMS:
        if item not in results:
            continue
        result = results[item]
        if (required[item] not in results or not isinstance(result, dict)
                or any(type(result.get(k)) is not bool for k in ("correct", "help", "external"))):
            raise ValueError("Missing or invalid attempt")
        if not number(result.get("seconds")) or result["seconds"] < last:
            raise ValueError("Invalid elapsed time")
        if item == "recall" and not number(result.get("delayHours")):
            raise ValueError("Invalid recall delay")
        last = result["seconds"]


def independent(result):
    return not (result["help"] or result["external"])


def outcome(cohort, item):
    attempts = [r["results"][item] for r in cohort if item in r["results"]]
    eligible = [a for a in attempts if item != "recall" or 168 <= a["delayHours"] < 192]
    solo = [a for a in eligible if independent(a)]
    passes = sum(a["correct"] for a in solo)
    return {
        "correct_without_help": passes, "without_help": len(solo),
        "accuracy_without_help": passes / len(solo) if solo else None,
        "assisted": len(eligible) - len(solo),
        "correct_assisted": sum(a["correct"] for a in eligible if not independent(a)),
        "outside_window": len(attempts) - len(eligible), "missing": len(cohort) - len(attempts),
    }


def timing(values, total):
    return {"median_seconds": median(values) if values else None, "observed": len(values),
            "unobserved": total - len(values)}


def history(row):
    # Ending study freezes both the elapsed time and whether the optional retry was taken.
    results = row["results"]
    steps = [(key, results[key]) for key in ("diagnostic", "retry") if key in results]
    if "studySeconds" in row:
        steps.append(("studySeconds", row["studySeconds"]))
    steps.extend((key, results[key]) for key in ("apply", "transfer", "recall") if key in results)
    return steps


def summarize(records):
    # Keep the most complete snapshot per random enrollment, irrespective of file order.
    roster = {}
    for row in records:
        validate(row)
        previous = roster.get(row["id"])
        if previous:
            old, new = history(previous), history(row)
            shared = min(len(old), len(new))
            if row["arm"] != previous["arm"] or old[:shared] != new[:shared]:
                raise ValueError("Conflicting snapshots for one enrollment")
            if len(old) >= len(new):
                continue
        roster[row["id"]] = row

    report = {}
    for arm in ARMS:
        cohort = [r for r in roster.values() if r["arm"] == arm]
        first = []
        for row in cohort:
            for item in ("apply", "transfer"):
                check = row["results"].get(item)
                if check and independent(check) and check["correct"]:
                    first.append(check["seconds"])
                    break
        group = report[arm] = {
            "enrollments_exported": len(cohort),
            "study": timing([r["studySeconds"] for r in cohort if "studySeconds" in r], len(cohort)),
            "first_independent_pass": timing(first, len(cohort)),
            "diagnostic": outcome(cohort, "diagnostic"), "application": outcome(cohort, "apply"),
            "transfer": outcome(cohort, "transfer"), "seven_day_recall": outcome(cohort, "recall"),
        }
        # Only completing transfer schedules a delayed check. Exports cannot establish
        # whether a scheduled learner has reached the window or returned without exporting.
        group["seven_day_recall"]["missing_before_scheduling"] = group["transfer"]["missing"]
        group["seven_day_recall"]["missing_after_scheduling"] = (
            group["seven_day_recall"]["missing"] - group["transfer"]["missing"]
        )
        if arm == "guided":
            group["practice_retries"] = sum("retry" in r["results"] for r in cohort)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exports", type=Path, nargs="+")
    args = parser.parse_args()
    print(json.dumps(summarize([json.loads(p.read_text()) for p in args.exports]), indent=2))
