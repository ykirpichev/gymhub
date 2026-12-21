"""Refresh tests/durations.json, the recorded time of each slow test that CI uses to split the suite
into shards of equal length (tests/conftest.py, GYMHUB_TEST_SHARD).

    python tests/durations.py junit-1.xml junit-2.xml ...   # JUnit reports from `pytest --junitxml`
    python tests/durations.py pytest-log.txt ...            # or logs of `pytest --durations=0`

The Firestore emulator job keeps its own file, tests/durations-firestore.json (GYMHUB_TEST_DURATIONS).

Only tests of half a second or more are kept; the rest count as a tenth of a second.
"""

import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

OUT = Path(__file__).with_name("durations.json")
LINE = re.compile(r"([\d.]+)s (?:call|setup|teardown)\s+(\S.*)$")


def read(path, times):
    text = Path(path).read_text(errors="replace")
    if text.lstrip().startswith("<"):
        for case in ET.fromstring(text).iter("testcase"):
            module = case.get("classname", "").replace(".", "/")
            nodeid = f"{module}.py::{case.get('name')}"
            times[nodeid] = times.get(nodeid, 0) + float(case.get("time") or 0)
        return
    for line in text.splitlines():
        match = LINE.search(line)
        if match:
            nodeid = match.group(2).strip()
            times[nodeid] = times.get(nodeid, 0) + float(match.group(1))


def main(paths):
    times = {}
    for path in paths:
        read(path, times)
    kept = {nodeid: round(seconds, 1) for nodeid, seconds in sorted(times.items()) if seconds >= 0.5}
    OUT.write_text(json.dumps(kept, indent=0, sort_keys=True) + "\n")
    print(f"{len(kept)} tests of 0.5 s or more, {sum(kept.values()):.0f} s in all -> {OUT}")


if __name__ == "__main__":
    main(sys.argv[1:])
