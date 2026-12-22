"""Refresh tests/durations.json, the recorded time of each slow test that CI uses to split the suite
into shards of equal length (tests/conftest.py, GYMHUB_TEST_SHARD).

    python tests/durations.py junit-1.xml junit-2.xml ...   # JUnit reports from `pytest --junitxml`
    python tests/durations.py pytest-log.txt ...            # or logs of `pytest --durations=0`
    python tests/durations.py --merge fast-run.txt          # update only the tests these logs ran (e.g. `-m "not slow"`)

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


def counts():
    """tests/test-counts.json: tests per file, so CI can split whole files before collecting (tests/conftest.py)."""
    import subprocess
    out = subprocess.run([sys.executable, "-m", "pytest", "-q", "--collect-only", "-p", "no:cacheprovider", "tests"],
                         capture_output=True, text=True).stdout
    per = {}
    for line in out.splitlines():
        if "::" in line:
            name = line.partition("::")[0]
            per[name] = per.get(name, 0) + 1
    OUT.with_name("test-counts.json").write_text(json.dumps(dict(sorted(per.items())), indent=0) + "\n")


def main(paths):
    merge = "--merge" in paths
    times = {}
    for path in paths:
        if path != "--merge":
            read(path, times)
    kept = {nodeid: round(seconds, 1) for nodeid, seconds in sorted(times.items()) if seconds >= 0.5}
    if merge:  # keep recorded tests these logs didn't run; a measured test under 0.5 s drops out
        old = json.loads(OUT.read_text()) if OUT.exists() else {}
        kept = dict(sorted({**{k: v for k, v in old.items() if k not in times}, **kept}.items()))
    OUT.write_text(json.dumps(kept, indent=0, sort_keys=True) + "\n")
    counts()
    print(f"{len(kept)} tests of 0.5 s or more, {sum(kept.values()):.0f} s in all -> {OUT}")


if __name__ == "__main__":
    main(sys.argv[1:])
