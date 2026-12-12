"""Private, read-only comparisons of two scored practice submissions.

Only known solution files are eligible. Never extract, execute or return a workspace.
"""
from __future__ import annotations

import difflib
import io
import re
import tarfile

from gymhub.envtasks import contracts, service, snapshot

# Public deliverables named in the repository exercises. Never accept paths from the browser.
FILES = {
    "batch_scheduler": ("serving/scheduler.py",),
    "bisect_regression": ("textkit/dedupe.py",),
    "fix_rate_limiter": ("ratelimit/limiter.py",),
    "fleet_latency_p99": ("metrics/fleet.py",),
    "honest_eval": ("eval.py",),
    "kv_cache_planner": ("planner/capacity.py",),
    "log_report": ("report.sh",),
    "resume_training": ("trainer/core.py", "train.py"),
    "retry_storm": ("inference_client/retry.py",),
    "review_batching_pr": ("batcher/batching.py",),
    "single_flight_cache": ("weights/cache.py",),
    "sse_stream_parser": ("llmclient/sse.py",),
}
MAX_FILE = 32 * 1024
MAX_LINES = 800
MAX_DIFF = 96 * 1024


def paths(version):
    if version.get("gym_id") == "terminal":
        return FILES.get(version.get("task_id"), ())
    if version.get("gym_id") == "teams":
        return sorted({path for part in (version.get("team") or {}).get("parts", [])
                       for path in part.get("paths", []) if re.fullmatch(r"(?:[\w-]+/)*[\w-]+\.py", path)})[:12]
    return ()


def eligible(session, version, uid):
    """A team owner with another human on the frozen roster cannot export their teammate's code."""
    entrant = session.get("entrant") or {}
    members = entrant.get("members") or []
    sponsors = session.get("sponsors") or {}
    return bool(uid and session.get("uid") == uid and set(session.get("member_uids") or []) == {uid}
                and members and all((m.get("kind") == "agent" and sponsors.get(m.get("id")) == uid)
                                    or (m.get("kind") == "human" and m.get("id") == uid) for m in members)
                and all(sponsor == uid for sponsor in sponsors.values())
                and session.get("mode") == "practice" and not session.get("competition_id")
                and session.get("state") == "completed" and session.get("submission_id")
                and session.get("task_version_id") == version.get("id")
                and session.get("gym") == version.get("gym_id") and session.get("slug") == version.get("task_id")
                and paths(version))


def receipt(store, session, uid):
    """Check the binding from the completed attempt through the grade to the immutable blob."""
    sid, sub = session["session_id"], session["submission_id"]
    record = store.get("submissions", sub) or {}
    result = store.get("results", sub) or {}
    digest = record.get("snapshot") or ""
    if (any(doc.get("session_id") != sid or doc.get("submission_id") != sub or doc.get("uid") != uid
            or doc.get("gym") != session.get("gym") or doc.get("slug") != session.get("slug")
            for doc in (record, result))
            or record.get("entrant_id") != session.get("entrant_id")
            or result.get("status") not in ("passed", "failed") or not contracts.valid_reward(result.get("reward"))
            or result.get("tier") not in ("trusted_worker", "self_reported")
            or not isinstance(digest, str) or not re.fullmatch(r"sha256:[a-f0-9]{64}", digest)
            or record.get("snapshot_ref") != service.snapshot_key(digest)):
        return None
    return digest, result["tier"]


def _sources(blobs, digest, allowed):
    data = blobs.get(service.snapshot_key(digest))
    if snapshot.digest(data) != digest:
        raise snapshot.BadSnapshot("Submission content changed")
    files = {}
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:") as archive:
        for member in snapshot.safe_members(data):
            if member.name not in allowed:
                continue
            files[member.name] = None
            if not member.isfile() or member.size > MAX_FILE:
                continue
            raw = archive.extractfile(member).read()
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError:
                continue
            if b"\0" not in raw and len(text.splitlines()) <= MAX_LINES:
                files[member.name] = text
    return files


def compare(blobs, before, after, allowed):
    left, right = (_sources(blobs, digest, allowed) for digest in (before, after))
    files, remaining = [], MAX_DIFF
    for path in allowed:
        if path not in left and path not in right:
            continue
        old, new = left.get(path, ""), right.get(path, "")
        if old is None or new is None:
            files.append({"path": path, "note": "Only small, plain-text solution files can be shown."})
            continue
        status = "added" if path not in left else "removed" if path not in right else "changed" if old != new else "unchanged"
        lines = difflib.unified_diff(old.splitlines(keepends=True), new.splitlines(keepends=True),
                                     fromfile="A/" + path, tofile="B/" + path)
        diff = "".join(line if line.endswith("\n") else line + "\n\\ No newline at end of file\n" for line in lines)
        if len(diff) > remaining:
            files.append({"path": path, "note": "Change too long to display."})
            continue
        files.append({"path": path, "status": status, "diff": diff})
        remaining -= len(diff)
    return files
