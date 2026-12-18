"""Guest access is a subset of already public repository content."""

import os


def limited(gym: str) -> bool:
    # Self-hosted boards keep their existing behavior unless they opt in.
    setting = os.getenv("GYMHUB_OPEN_COURSES")
    return setting is not None and gym not in setting.split()


def samples(gym, steps):
    """Choose from the full syllabus, never a filtered search or practice index."""
    if not limited(gym):
        return {step["slug"] for step in steps}
    remaining = {True: 1, False: 2}
    result = set()
    for step in steps:
        lesson = step["kind"] == "lesson"
        if remaining[lesson]:
            result.add(step["slug"])
            remaining[lesson] -= 1
    return result
