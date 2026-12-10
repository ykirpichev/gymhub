"""Immutable benchmark publication and draft/freeze storage primitives.

No caller in routes, sessions, jobs or workers uses these yet. All writes target
new collections. Transaction functions are pure and replace whole documents;
they do not depend on SQLite/Firestore nested merge differences.
"""

from __future__ import annotations

import re

from .contracts import ContractError, canonical_json, digest, edition_policy, task_id, task_manifest, verification_terms

TASKS = "benchmark_tasks"
EDITIONS = "benchmark_editions"
EDITION_ID = re.compile(r"[a-z0-9][a-z0-9_-]{0,127}\Z")


class Conflict(ContractError):
    pass


def publish_task(store, manifest: dict) -> dict:
    manifest = task_manifest(manifest)
    identity = task_id(manifest)
    doc = {"schema": 1, "kind": "benchmark_task_record", "id": identity, "manifest": manifest}
    canonical_json(doc)

    def publish(current):
        if current is not None:
            if canonical_json(current) != canonical_json(doc):
                raise Conflict("task identity already has different contents")
            return current
        return doc

    return store.transact(TASKS, identity, publish)


def _id(identity):
    if type(identity) is not str or not EDITION_ID.fullmatch(identity):
        raise ContractError("edition ID must be 1..128 lowercase letters, digits, hyphens or underscores")


def _record(doc, identity):
    if (type(doc) is not dict or set(doc) != {"schema", "kind", "id", "state", "policy", "policy_digest"}
            or type(doc["schema"]) is not int or doc["schema"] != 1
            or doc["kind"] != "benchmark_edition" or doc["id"] != identity
            or doc["state"] not in ("draft", "frozen")):
        raise ContractError("invalid edition record")
    policy = edition_policy(doc["policy"])
    if digest(policy) != doc["policy_digest"]:
        raise ContractError("edition policy digest mismatch")
    canonical_json(doc)  # include the wrapper in the storage size bound
    return doc


def _task_record(record, identity, message="missing or inconsistent task version"):
    """Strict read of one published task record; returns its validated manifest copy.

    Checks the stored wrapper shape and that the manifest still hashes to `identity`.
    A malformed manifest raises from task_id as before. Validates contents only, not who wrote them.
    """
    if (type(record) is not dict or set(record) != {"schema", "kind", "id", "manifest"}
            or type(record["schema"]) is not int or record["schema"] != 1
            or record["kind"] != "benchmark_task_record" or record["id"] != identity
            or task_id(record["manifest"]) != identity):
        raise ContractError(message)
    return task_manifest(record["manifest"])


def save_draft(store, identity: str, policy: dict, *, expected_digest: str | None = None) -> dict:
    """Create when expected_digest is None; changed drafts require an optimistic lease.

    Frozen records cannot be edited, including title-only or same-policy writes.
    A caller may retry freeze, but must create a new ID to amend a frozen policy.
    """
    _id(identity)
    policy = edition_policy(policy)
    doc = {"schema": 1, "kind": "benchmark_edition", "id": identity,
           "state": "draft", "policy": policy, "policy_digest": digest(policy)}
    _record(doc, identity)

    def save(current):
        if current is None:
            if expected_digest is not None:
                raise Conflict("edition no longer exists")
        else:
            _record(current, identity)
            if current["state"] != "draft":
                raise Conflict("frozen edition cannot be edited")
            if canonical_json(current) == canonical_json(doc):
                return current  # successful create/edit whose response was lost
            if expected_digest is None or current["policy_digest"] != expected_digest:
                raise Conflict("draft changed; read it before retrying")
        return doc

    return store.transact(EDITIONS, identity, save)


def freeze(store, identity: str, *, expected_digest: str) -> dict:
    """Freeze the reviewed policy, after checking its immutable task references.

    Publishing has no deletion/update API; operational retention of referenced
    records and images remains a prerequisite for enabling real competitions.
    This does not certify licensing, available hosts, or upstream verifier parity.
    """
    _id(identity)
    current = store.get(EDITIONS, identity)
    if current is None:
        raise Conflict("edition does not exist")
    _record(current, identity)
    if current["policy_digest"] != expected_digest:
        raise Conflict("draft changed; read it before retrying")
    for task in current["policy"]["task_versions"]:
        record = store.get(TASKS, task)
        manifest = _task_record(record, task, f"missing or inconsistent task version: {task}")
        if current["policy"]["schema"] == 2:
            verification_terms(current["policy"], manifest)
    if current["policy"]["schema"] == 2:
        # Draft validation is useful before execution support exists. No env flag bypass:
        # v2 budgets, completion and authorization/retention gates must be reviewed first.
        raise Conflict("schema 2 freeze is not enabled")

    def finalize(doc):
        if doc is None:
            raise Conflict("edition no longer exists")
        _record(doc, identity)
        if doc["policy_digest"] != expected_digest:
            raise Conflict("draft changed; read it before retrying")
        return {**doc, "state": "frozen"}

    return store.transact(EDITIONS, identity, finalize)
