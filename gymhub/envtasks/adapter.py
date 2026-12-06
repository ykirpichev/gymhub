"""The runtime adapter interface (RFC 001 §3), language-neutral in spirit, Python here.

A runtime says what it can do (`capabilities`) instead of being forced into the session lifecycle.
Native gyms (gymkit, gpu_gym) are batch only: they keep today's jobs/ path through
gymhub/runner/adapters.py and are described here, not re-implemented. The harbor runtime adds the
session operations in M1 (a worker-side session service; docs/design/stateful-tasks/adr.md).

    validate(task)                    errors in a task directory (importer, CI)
    requirements(task)                {"cpus", "memory_mb", "storage_mb", "gpus", "arch"} for routing
    start(session, allocation)        create the workspace (container) and return its ref
    connect(session, principal)       a scoped, short-lived terminal channel (M2: remote sessions)
    snapshot(session)                 freeze the workspace and return (sha256, tar bytes)
    verify(snapshot, task_version)    a fresh container + private tests -> normalized Result fields
    cancel(session), cleanup(session) stop and remove everything the session created; idempotent
"""

from __future__ import annotations

from typing import Protocol

BATCH = frozenset({"validate", "requirements", "verify"})
SESSION = frozenset({"start", "connect", "snapshot", "cancel", "cleanup"})


class Unsupported(RuntimeError):
    """The runtime cannot do this operation: the API answers 'unsupported capability', not a crash."""


class NoCapacity(RuntimeError):
    """No worker can take the session now: the API answers 'no capacity', the session stays queued."""


class TaskAdapter(Protocol):
    runtime: str
    capabilities: frozenset

    def validate(self, task) -> list[str]: ...
    def requirements(self, task) -> dict: ...
    def start(self, session: dict, allocation: dict) -> str: ...
    def connect(self, session: dict, principal: dict) -> dict: ...
    def snapshot(self, session: dict) -> tuple[str, bytes]: ...
    def verify(self, snapshot: bytes, task_version: dict) -> dict: ...
    def cancel(self, session: dict) -> None: ...
    def cleanup(self, session: dict) -> None: ...


CAPABILITIES = {
    "gymkit": BATCH,  # today's run/test/bench jobs, unchanged
    "gpu_gym": BATCH,
    "harbor": BATCH | SESSION,
}


def capabilities(runtime: str) -> frozenset:
    return CAPABILITIES.get(runtime, frozenset())


def require(runtime: str, operation: str) -> None:
    if operation not in capabilities(runtime):
        raise Unsupported(f"runtime {runtime!r} does not support {operation}")
