"""Compare consented GymHub pilot exports offline. Supply one final file per volunteer."""

import argparse
import json
from collections import Counter
from pathlib import Path
from statistics import mean


def summarize(records):
    result = {}
    for row in records:
        if (row.get("v") != 1 or row.get("arm") not in ("same", "spaced")
                or [x["day"] for x in row["checks"]] != [7, 30]
                or len(row["visits"]) != 2):
            raise ValueError("Expected a v1 GymHub pilot summary")
    for arm in ("same", "spaced"):
        cohort = [r for r in records if r["arm"] == arm]
        group = result[arm] = {"exports": len(cohort)}
        if not cohort:
            continue
        group["later_practice_returns"] = sum(r["returned"] for r in cohort)
        group["baseline_correct"] = sum(r["baseline"] for r in cohort)
        group["mean_practice_minutes_after_enrollment"] = round(mean(r["practice"] for r in cohort) / 60, 2)
        visits = [v for row in cohort for v in row["visits"]]
        group["visits"] = dict(Counter(v["status"] for v in visits))
        group["visits_with_help"] = sum(v["help"] for v in visits)
        group["visits_over_budget"] = sum((v["seconds"] or 0) > 120 for v in visits)
        for i, day in enumerate((7, 30)):
            checks = [r["checks"][i] for r in cohort]
            counts = Counter(c["status"] for c in checks)
            independent = counts["pass"] + counts["miss"]
            group[f"day_{day}"] = {
                "outcomes": dict(counts),
                "with_help_or_self_report": sum(c["helped"] for c in checks),
                "independent_attempts": independent,
                "pass_fraction_of_independent_attempts": counts["pass"] / independent if independent else None,
                "passes_per_export": counts["pass"] / len(cohort),
            }
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exports", type=Path, nargs="+")
    args = parser.parse_args()
    print(json.dumps(summarize([json.loads(f.read_text()) for f in args.exports]), indent=2))
