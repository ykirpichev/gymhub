"""Lease ownership must still match when a queue write commits, not only at its first read."""

import pytest

from gymhub import jobqueue
from gymhub.store import SqliteStore


def test_progress_uses_one_read_and_never_creates_a_missing_job(tmp_path):
    from gymhub import guard

    raw = SqliteStore(tmp_path / "jobs.db")
    meter = guard.Fuse(lambda: raw)
    store = guard.Metered(raw, meter)
    raw.set("jobs", "job", {"runner": "worker", "lease_id": "lease", "status": "running", "code": "keep"})
    assert not jobqueue.update(store, "job", "worker", "progress", "lease")
    assert meter.pending["reads"] == meter.pending["writes"] == 1
    assert raw.get("jobs", "job")["code"] == "keep"
    assert jobqueue.update(store, "missing", "worker", "progress", "lease")
    assert raw.get("jobs", "missing") is None


@pytest.mark.parametrize("operation", ["update", "complete"])
@pytest.mark.parametrize("replacement", ["same-worker", "other-worker", "queued", "cancelled"])
def test_reassignment_between_read_and_write_preserves_new_owner(tmp_path, monkeypatch, operation, replacement):
    path = tmp_path / "jobs.db"
    stale, fresh = SqliteStore(path), SqliteStore(path)
    monkeypatch.setattr(jobqueue, "now", lambda: 100)
    stale.set("jobs", "job", {"gym": "algo", "slug": "p", "action": "run", "status": "queued",
                               "created_at": 90, "output": "", "code": "pass"})
    first = jobqueue.lease(stale, ["algo"], "worker")
    assert first
    original_get = stale.get
    replacement_doc = None

    def interleaved_get(collection, identity):
        nonlocal replacement_doc
        snapshot = original_get(collection, identity)
        if collection == "jobs" and identity == "job" and replacement_doc is None:
            # A different board connection sweeps and possibly leases the job while the
            # old request holds its earlier snapshot. No sleeps or timing-dependent threads.
            fresh.set("jobs", "job", {"lease_expires_at": 99}, merge=True)
            jobqueue.sweep(fresh)
            if replacement in ("same-worker", "other-worker"):
                next_worker = "worker" if replacement == "same-worker" else "other"
                second = jobqueue.lease(fresh, ["algo"], next_worker, name="new-host")
                assert second and second["lease_id"] != first["lease_id"]
                fresh.set("jobs", "job", {"output": "new output", "lease_expires_at": 999}, merge=True)
            elif replacement == "cancelled":
                fresh.set("jobs", "job", {"status": "cancelled", "finished_at": 100}, merge=True)
            replacement_doc = fresh.get("jobs", "job")
        return snapshot

    monkeypatch.setattr(stale, "get", interleaved_get)
    if operation == "update":
        # Emulate Firestore retrying the transaction after the first snapshot
        # lost a race. Only the result on the second snapshot can commit.
        transact = stale.transact

        def retry(collection, identity, renew):
            renew(interleaved_get(collection, identity))
            return transact(collection, identity, renew)

        monkeypatch.setattr(stale, "transact", retry)
        assert jobqueue.update(stale, "job", "worker", "stale output", first["lease_id"], host="stale-host") is True
    else:
        assert jobqueue.complete(stale, "job", "worker", {"status": "done", "ok": True, "output": "stale output"},
                                 lease_id=first["lease_id"]) is False
    assert fresh.get("jobs", "job") == replacement_doc
    # Fencing the old lease does not prevent the new owner from progressing or completing.
    if replacement in ("same-worker", "other-worker"):
        current = replacement_doc
        assert jobqueue.update(fresh, "job", current["runner"], "fresh output", current["lease_id"]) is False
        assert jobqueue.complete(fresh, "job", current["runner"], {"status": "done", "ok": True},
                                 lease_id=current["lease_id"]) is True
        assert fresh.get("jobs", "job")["status"] == "done"
