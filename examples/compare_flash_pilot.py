"""Summarize consented FlashAttention pilot exports and optional facilitator observations offline."""

import argparse
import csv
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


# Facilitator observations cover the walkthrough, including people who skipped
# the randomized comparison. Never join these rows to browser enrollments.
CATEGORIES = {
    "cpu": ("passed", "attempted", "skipped"),
    "gpu": ("passed", "attempted", "unavailable", "skipped"),
    "voluntary_return": ("yes", "no", "pending"),
    "rerun": ("reproduced", "different", "inconclusive"),
}
COLUMNS = {*CATEGORIES, "participant", "first_activity_seconds", "corrected_reports", "verified_reports"}


def walkthrough(source):
    reader = csv.DictReader(source, strict=True)
    if not reader.fieldnames or len(reader.fieldnames) != len(COLUMNS) or set(reader.fieldnames) != COLUMNS:
        raise ValueError("Expected the columns in examples/flash_walkthrough.csv")
    participants = set()
    times = []
    reports = {"corrected": 0, "verified": 0, "missing_participants": 0}
    counts = {key: dict.fromkeys((*options, "missing"), 0) for key, options in CATEGORIES.items()}
    for row in reader:
        line = reader.line_num
        if None in row or None in row.values():
            raise ValueError(f"Wrong number of fields on line {line}")
        row = {key: value.strip() for key, value in row.items()}
        code = row["participant"]
        if not code or code in participants:
            raise ValueError(f"Missing or repeated participant code on line {line}")
        participants.add(code)
        for key, options in CATEGORIES.items():
            if row[key] and row[key] not in options:
                raise ValueError(f"Invalid {key} on line {line}")
            counts[key][row[key] or "missing"] += 1
        seconds = row["first_activity_seconds"]
        if seconds:
            if not seconds.isdecimal():
                raise ValueError(f"Expected whole seconds on line {line}")
            times.append(int(seconds))
        fixed, verified = row["corrected_reports"], row["verified_reports"]
        if not fixed and not verified:
            reports["missing_participants"] += 1
        elif not fixed.isdecimal() or not verified.isdecimal() or int(verified) > int(fixed):
            raise ValueError(f"Invalid corrected or verified report counts on line {line}")
        else:
            reports["corrected"] += int(fixed)
            reports["verified"] += int(verified)
    total = len(participants)
    return {"participants": total, "first_activity": timing(times, total), "reports": reports, **counts}


def markdown(report):
    def duration(item):
        return f'{item["median_seconds"]} s' if item["observed"] else "—"

    lines = ["# FlashAttention pilot", ""]
    if "walkthrough" in report:
        group = report["walkthrough"]
        first = group["first_activity"]
        fixes = group["reports"]
        corrections = (f'Learners verified {fixes["verified"]} of {fixes["corrected"]} recorded corrections.'
                       if fixes["corrected"] else "No corrections recorded.")
        lines.extend([
            "## Facilitated walkthrough", "",
            f'- **Participants** · {group["participants"]}',
            f'- **Median time to first activity** · {duration(first)} '
            f'({first["observed"]} observed, {first["unobserved"]} missing)',
            f'- **Corrections** · {corrections} Missing report counts for '
            f'{fixes["missing_participants"]} of {group["participants"]}.',
        ])
        for key, label in [("cpu", "CPU"), ("gpu", "GPU"), ("voluntary_return", "Voluntary return"),
                           ("rerun", "Exercise rerun")]:
            lines.append(f'- **{label}** · ' + ", ".join(f"{v} {k}" for k, v in group[key].items()))
        lines.extend(["", "Attempted means the learner tried the exercise without a recorded pass.", ""])
        if "guided" in report:
            lines.extend(["Walkthrough observations and comparison exports have separate denominators.", ""])

    if any(arm in report for arm in ARMS):
        lines.extend(["## Optional comparison", "",
                      "| Group | Enrollments | Median study time (observed) | Median time to first independent pass | Pass observed | Pass unobserved |",
                      "| --- | ---: | ---: | ---: | ---: | ---: |"])
        for arm in ARMS:
            group = report[arm]
            first = group["first_independent_pass"]
            lines.append(f'| {arm.title()} | {group["enrollments_exported"]} | {duration(group["study"])} ({group["study"]["observed"]}) '
                         f'| {duration(first)} | {first["observed"]} | {first["unobserved"]} |')
        lines.extend(["", "Accuracy is shown as correct answers divided by eligible attempts. A dash means no observations.", "",
                      "| Group | Check | Unaided | Assisted | Outside window | Missing |",
                      "| --- | --- | ---: | ---: | ---: | ---: |"])
        for arm in ARMS:
            for key, label in [("diagnostic", "Diagnostic"), ("application", "Application"),
                               ("transfer", "Transfer"), ("seven_day_recall", "Seven-day recall")]:
                item = report[arm][key]
                solo = f'{item["correct_without_help"]}/{item["without_help"]}' if item["without_help"] else "—"
                aided = f'{item["correct_assisted"]}/{item["assisted"]}' if item["assisted"] else "—"
                lines.append(f'| {arm.title()} | {label} | {solo} | {aided} '
                             f'| {item["outside_window"]} | {item["missing"]} |')
        lines.extend(["", f'Guided practice retries completed · {report["guided"]["practice_retries"]}', ""])
        for arm in ARMS:
            recall = report[arm]["seven_day_recall"]
            lines.append(f'- **{arm.title()}** · Missing recall before scheduling {recall["missing_before_scheduling"]}, '
                         f'after scheduling {recall["missing_after_scheduling"]}.')
        lines.extend(["", "Only volunteered exports are counted. A missing answer may still be pending.", ""])
    lines.append("Small, self-selected samples and uneven follow-up limit comparisons. Faster passes alone cannot show better retention.")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exports", type=Path, nargs="*")
    parser.add_argument("--walkthrough", type=Path, help="Private facilitator CSV using examples/flash_walkthrough.csv")
    parser.add_argument("--markdown", action="store_true", help="Print a review report instead of JSON")
    args = parser.parse_args()
    if not args.exports and not args.walkthrough:
        parser.error("Supply pilot exports or --walkthrough")
    try:
        report = summarize(json.loads(p.read_text()) for p in args.exports) if args.exports else {}
        if args.walkthrough:
            with args.walkthrough.open(encoding="utf-8-sig", newline="") as source:
                report["walkthrough"] = walkthrough(source)
    except (OSError, ValueError, csv.Error) as error:
        parser.error(str(error))
    print(markdown(report) if args.markdown else json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
