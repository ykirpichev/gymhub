"""Guest access is a subset of already public repository content."""

import os


def limited(gym: str) -> bool:
    # Self-hosted boards keep their existing behavior unless they opt in.
    setting = os.getenv("GYMHUB_OPEN_COURSES")
    return setting is not None and gym not in setting.split()


def section(gym, step):
    # Algo gym publishes both syllabi in one package. All ten deep dives share one preview.
    if gym == "algo":
        return "Advanced Algorithms" if (step.get("track") or "").startswith("Deep dive:") else "Algorithms"
    return ""


def samples(gym, steps):
    """Choose from the full syllabus, never a filtered search or practice index."""
    if not limited(gym):
        return {step["slug"] for step in steps}
    remaining = {}
    result = set()
    for step in steps:
        budget = remaining.setdefault(section(gym, step), {"lesson": 1, "exercise": 2})
        kind = "lesson" if step["kind"] == "lesson" else "exercise"
        if budget[kind]:
            result.add(step["slug"])
            budget[kind] -= 1
    return result
