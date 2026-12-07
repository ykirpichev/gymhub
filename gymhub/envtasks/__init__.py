"""Stateful environment tasks (RFC 001, docs/design/stateful-tasks/): contracts only, behind a flag.

Nothing here is wired into the board, the runner or the store yet. `GYMHUB_ENV_TASKS=1` will turn the
new routes and runtime on in M1; unset (the default) leaves every existing gym, job and route as it is.

    contracts.py   TaskVersion, Entrant, Session, Submission, Result, Competition (schema version 1)
    states.py      the session state machine
    adapter.py     the runtime adapter interface and capabilities; the native gyms' descriptor
    snapshot.py    deterministic, bounded workspace snapshots (tar) and their hash
    harbor.py      read a Harbor task directory (pinned version) and normalize its reward files
"""

import os


def mode() -> str:
    """GYMHUB_ENV_TASKS: "1" for every member, "pilot" for admins and pilot members only, "" (off) otherwise."""
    value = os.environ.get("GYMHUB_ENV_TASKS", "").strip().lower()
    return value if value in ("1", "pilot") else ""


def enabled() -> bool:
    """Environment tasks are mounted (GYMHUB_ENV_TASKS=1 or pilot); who may use them is `allowed`."""
    return mode() != ""


def allowed(user, doc: dict | None = None) -> bool:
    """May this person use environment tasks? In pilot mode only admins and users marked `pilot: true`
    (by a pilot invite or an admin, docs/design/stateful-tasks/pilot.md)."""
    current = mode()
    if current == "1":
        return True
    if current != "pilot" or user is None:
        return False
    if getattr(user, "is_admin", False):
        return True
    if doc is None:
        from gymhub.board.auth import load_user

        doc = load_user(user.uid) or {}
    return bool(doc.get("pilot"))


PILOT_ONLY = "Environment tasks are in a closed pilot. Ask the board's admin for a pilot invite."
