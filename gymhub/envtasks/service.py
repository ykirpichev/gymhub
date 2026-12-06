"""The board's side of verification: queue a snapshot for a task host, and record what it said.

A verification is an ordinary job (jobs/), action `verify_env`, leased only by a task host
(capabilities `task_host`, gymhub/routing.py) that its submitter owns or an admin owns
(gymhub/board/workers.py). The worker fetches the snapshot from /v1/worker/jobs/{id}/snapshot, runs
it with gymhub/envtasks/docker.py and completes the job with `final["result"]`; `finish` (called by
jobqueue.complete) turns that into results/{submission_id}, once.

    results/{submission_id}   contracts.Result: status, reward (null for errors), components, tier
                              (trusted_worker on an admin's or the gym owner's host, else self_reported)
"""

from __future__ import annotations

from gymhub.envtasks import contracts
from gymhub.store import Store, new_id, now

ACTION = "verify_env"
SNAPSHOT_PREFIX = "snapshots/"


def snapshot_key(digest: str) -> str:
    return SNAPSHOT_PREFIX + digest.split(":", 1)[-1] + ".tar"


def queue_verification(store: Store, *, uid: str, gym: str, slug: str, session_id: str, submission: dict,
                       created_by: str = "") -> str:
    """One verify_env job for a submission; asking again for the same submission returns the same job."""
    sub = contracts.Submission.from_dict(submission)
    job_id = "ver_" + sub.submission_id.removeprefix("sub_")
    if store.get("jobs", job_id) is None:
        store.set("jobs", job_id, {
            "action": ACTION, "gym": gym, "slug": slug, "lang": "", "uid": uid, "created_by": created_by,
            "status": "queued", "created_at": now(), "env": True,
            "requires": {"gpu": False, "tools": [], "task_host": True},
            "session_id": session_id, "submission_id": sub.submission_id, "snapshot": sub.snapshot,
            "snapshot_key": sub.snapshot_ref,
        })
    return job_id


def finish(store: Store, job: dict, final: dict) -> dict | None:
    """Record the verifier's result for the job's submission. The first finished result stands: a
    repeat (a retried complete, a re-verification after a lost lease) never replaces a stored score."""
    from gymhub import leaderboard

    submission_id = job.get("submission_id")
    if not submission_id:
        return None
    result = final.get("result") if isinstance(final.get("result"), dict) else {}
    status = result.get("status") if final.get("status") == "done" else "infra_error"
    if status not in contracts.RESULT_STATUSES:
        status = "infra_error"
    reward = result.get("reward") if status in ("passed", "failed") else None
    if status in ("passed", "failed") and not isinstance(reward, (int, float)):
        status, reward = "verifier_error", None
    trusted = leaderboard.trusted(store, job.get("runner"), store.get("gyms", job.get("gym", "")))
    doc = contracts.Result(
        submission_id=submission_id, status=status, reward=reward,
        components={k: v for k, v in (result.get("components") or {}).items() if isinstance(v, (int, float))},
        verify_ms=int(result.get("verify_ms") or 0), hardware=str(job.get("hardware") or ""),
        tier="trusted_worker" if trusted else "self_reported", worker_id=str(job.get("runner") or ""),
        verifier_version=str(result.get("task_digest") or ""),
        provenance={"image": str(result.get("image") or ""), "snapshot": str(job.get("snapshot") or ""),
                    "job": str(job.get("id") or ""), "error": str(result.get("error") or "")[:500]},
    ).to_dict()
    doc.update(uid=job.get("uid"), gym=job.get("gym"), slug=job.get("slug"), session_id=job.get("session_id"),
               finished_at=now())

    def keep_first(current: dict | None) -> dict:
        if current and current.get("status") in ("passed", "failed"):
            return current
        return doc

    return store.transact("results", submission_id, keep_first)


def new_session_id() -> str:
    return "ses_" + new_id()
