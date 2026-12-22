"""Name a known mistake when a failed solution gives exactly the answers that this mistake gives.

`mistakes.json` beside an exercise's grader maps a fingerprint of all answers to a short description:

    {"3f9a0c51d2e87b64": "an even division leaves an empty last page"}

It is private, like the grader. A fingerprint covers every case, so a different bug practically never matches.
A lab's wrong solutions make good entries: tests/cpp_mistakes.py writes them for the C++ course.
"""

import hashlib
import json
from pathlib import Path

FILE = "mistakes.json"


def _rounded(value):
    # Two compilers may differ in the last digits of a floating-point answer.
    if isinstance(value, float):
        return float(f"{value:.6g}")
    if isinstance(value, dict):
        return {key: _rounded(item) for key, item in value.items()}
    return [_rounded(item) for item in value] if isinstance(value, list) else value


def fingerprint(results: list[dict]) -> str:
    """`results` holds one {"result": ...} or {"error": ...} for each case. Printed text and times don't count."""
    answers = [["error", r["error"]] if "error" in r else ["result", _rounded(r["result"])] for r in results]
    return hashlib.sha256(json.dumps(answers, sort_keys=True).encode()).hexdigest()[:16]


def find(directory: Path, results: list[dict]) -> str | None:
    try:
        known = json.loads((directory / FILE).read_text())
    except (OSError, ValueError):
        return None
    return known.get(fingerprint(results)) if isinstance(known, dict) else None
