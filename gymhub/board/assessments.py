"""Check a round against its compiled course before enabling assessments."""

import math
import re

from gymhub.board import diagnostics, mocks


def validate(package):
    """Raise on missing configuration, broken topic links or incompatible mock tasks."""
    gym = package.id
    if gym not in diagnostics.FORMS:
        raise ValueError(f"{gym} has no diagnostic")
    version, topics = diagnostics.FORMS[gym]
    tracks = package.manifest["tracks"]
    if version < 1 or not topics or len(topics) != len(tracks):
        raise ValueError("Provide one diagnostic topic per course track and a positive version")
    seen = set()
    for topic, track in zip(topics, tracks):
        if not topic.questions:
            raise ValueError("Each topic needs a question for the weekly check")
        links = [topic.lesson, topic.drill, topic.challenge] + [q.review for q in topic.questions if q.review]
        if not set(links).issubset(track["exercises"]) or package.meta(topic.lesson)["kind"] != "lesson":
            raise ValueError(f"Check topic links in {topic.title}")
        for q in topic.questions:
            if q.id in seen or not re.fullmatch(r"[a-z0-9_-]+", q.id):
                raise ValueError("Diagnostic IDs must be unique and URL-safe")
            seen.add(q.id)
            if q.options:
                if not 2 <= len(q.options) <= 5 or len(q.answer) != 1 or q.answer not in "ABCDE"[:len(q.options)]:
                    raise ValueError("Choose one of two to five options")
            elif not re.fullmatch(r"[0-9]{3}", q.answer):
                raise ValueError("Use three digits for numeric keys")
    if len(seen) > 64:
        raise ValueError("Diagnostic exceeds the submission limit")
    used, versions = set(), set()
    for mock in mocks.papers(gym).values():
        if mock.version in versions or used.intersection(mock.questions + mock.coding):
            raise ValueError("Mock papers need independent versions and tasks")
        versions.add(mock.version)
        used.update(mock.questions + mock.coding)
        _validate_mock(package, mock)


def _validate_mock(package, mock):
    if (mock.version < 1 or len(mock.minutes) != 2 or min(mock.minutes) <= 0
            or not 0 <= mock.blank < mock.correct or not math.isfinite(mock.correct)):
        raise ValueError("Check mock version, durations and points")
    if mock.gpu != package.manifest["requires"]["gpu"]:
        raise ValueError("Grading hardware differs from the course")
    slugs = mock.questions + mock.coding
    if (not mock.questions or len(mock.questions) > 64 or not mock.coding
            or len(set(slugs)) != len(slugs) or not set(slugs).issubset(package.slugs())):
        raise ValueError("Choose distinct mock activities from this course for both sections")
    for slug in slugs:
        meta = package.meta(slug)
        kind = meta["kind"]
        if slug in mock.coding:
            valid = kind == "code" and package.starters(slug).get("python")
        elif kind == "answer":
            answers = package.answer_key(slug)["answers"]
            valid = answers and all(re.fullmatch("[0-9]{3}", value) for value in answers)
        else:
            valid = kind == "choice" and not meta.get("multiple")
        if not valid:
            raise ValueError(f"Unsupported mock task {slug}")
