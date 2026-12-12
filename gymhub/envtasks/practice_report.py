"""Read-only report for an explicitly enrolled practice pilot. See docs/practice-pilot.md."""

import argparse
import json
import os
from collections import Counter
from datetime import datetime
from pathlib import Path

from gymhub.store import Store, now, open_store

DAY = 86400


def _time(value: str) -> float:
    stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if stamp.tzinfo is None:
        raise ValueError("Include the UTC offset in pilot dates")
    return stamp.timestamp()


def _ids(values: list[str]) -> set[str]:
    if not isinstance(values, list) or not values or any(not isinstance(v, str) or not v.strip() for v in values):
        raise ValueError("Provide a nonempty list of IDs")
    if len(set(values)) != len(values):
        raise ValueError("Duplicate ID in pilot definition")
    return set(values)


def report(store: Store, definition: dict, cutoff: float) -> dict:
    """Count starts, even abandoned ones. A roster alone cannot establish agent activity."""
    start = _time(definition["start"])
    versions = _ids(definition["versions"])
    uids = _ids(definition["uids"])
    modes = {"human": Counter(), "human+agent": Counter()}
    started = paired = mature = returned = reflections = 0
    intent = Counter()
    for uid in uids:
        person = {"kind": "human", "id": uid}
        sessions = [
            (sid, row) for sid, row in store.where("sessions", "uid", uid)
            if row.get("started_by") == person and row.get("where") == "remote"
            and row.get("mode") == "practice" and not row.get("competition_id")
            and (row.get("entrant") or {}).get("view") in modes
            and start <= row.get("created_at", 0) < min(cutoff, start + 21 * DAY)
        ]
        initial = sorted((row["created_at"], sid, row) for sid, row in sessions
                         if row["task_version_id"] in versions and row["created_at"] < start + 7 * DAY)
        if not initial:
            continue
        started += 1
        first = initial[0][0]
        if first + 14 * DAY <= cutoff:
            mature += 1
            returned += any(first + 7 * DAY <= row["created_at"] < first + 14 * DAY for _, row in sessions)

        # Keep the first start per roster type, including failed provisioning. Never select the best score.
        seen = {}
        responses = []
        for _, sid, row in initial:
            mode = row["entrant"]["view"]
            if mode in seen:
                continue
            seen[mode] = row["task_version_id"]
            counts = modes[mode]
            counts["starts"] += 1
            if mode == "human+agent" and row.get("agents_heard"):
                counts["agent_contact_recorded"] += 1
            sub_id = row.get("submission_id")
            if not sub_id:
                continue
            sub = store.get("submissions", sub_id) or {}
            if sub.get("session_id") != sid or sub.get("submitted_by") != person or not 0 < sub.get("submitted_at", 0) < cutoff:
                continue
            counts["submitted_by_starter"] += 1
            result = store.get("results", sub_id) or {}
            if (result.get("session_id") == sid and result.get("tier") == "trusted_worker"
                    and result.get("status") == "passed" and 0 < result.get("finished_at", 0) < cutoff):
                counts["trusted_passes"] += 1
            response = store.get("task_feedback", sid) or {}
            if response.get("uid") == uid and 0 < response.get("at", 0) < cutoff:
                responses.append(response)
        paired += len(set(seen.values())) == 2
        reflections += any(r.get("learned") for r in responses)
        for response in sorted(responses, key=lambda r: r["at"], reverse=True):
            if response.get("would_pay") in ("yes", "maybe", "no"):
                intent[response["would_pay"]] += 1
                break
    fields = ("starts", "submitted_by_starter", "trusted_passes")
    return {
        "enrolled": len(uids), "started": started, "both_rosters_on_distinct_versions": paired,
        "first_attempts": {mode: {key: counts[key] for key in fields} for mode, counts in modes.items()},
        "agent_contact_recorded": modes["human+agent"]["agent_contact_recorded"],
        "return_window_complete": mature, "returned_days_7_to_14": returned, "awaiting_followup": started - mature,
        "wrote_reflection": reflections, "would_pay": {answer: intent[answer] for answer in ("yes", "maybe", "no")},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("definition", type=Path, help="Private JSON file with start, versions and uids")
    args = parser.parse_args()
    if not os.environ.get("GYMHUB_STORE"):
        parser.error("Set GYMHUB_STORE explicitly to select the pilot board")
    definition = json.loads(args.definition.read_text())
    print(json.dumps(report(open_store(), definition, now()), indent=2))


if __name__ == "__main__":
    main()
