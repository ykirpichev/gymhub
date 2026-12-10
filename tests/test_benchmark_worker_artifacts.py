"""Existing benchmark records cannot use legacy job-scoped artifact APIs."""

import pytest
from starlette.requests import Request

from tests.test_board_auth import H, board, client, sign_in  # noqa: F401


@pytest.mark.parametrize("endpoint, action", [("bundle", "test"), ("snapshot", "verify_env"),
                                             ("workspace", "session_snapshot")])
@pytest.mark.parametrize("requirement", ["benchmark/git_patch@1", None])
def test_benchmark_artifacts_refused_before_reads_uploads_or_side_effects(board, monkeypatch, endpoint, action, requirement):
    owner = client(board)
    sign_in(owner, "owner")
    token = owner.post("/api/workers", json={"name": "artifact-guard"}, headers=H).json()["token"]
    worker = client(board)
    worker.headers.update({"Authorization": f"Bearer {token}"})
    before = {"status": "running", "runner": token.split("_")[1], "lease_id": "lease", "action": action,
              "requires": {"benchmark": requirement}, "session_id": "session", "snapshot_key": "private-artifact"}
    board.store.set("jobs", "blocked-artifact", before)

    def forbidden(*args, **kwargs):
        pytest.fail("benchmark artifact reached a legacy storage or submission path")

    async def no_body(*args, **kwargs):
        pytest.fail("benchmark upload body was read before rejection")

    monkeypatch.setattr("gymhub.gymversions.bundle_for_job", forbidden)
    monkeypatch.setattr("gymhub.blobs.open_blobs", forbidden)
    monkeypatch.setattr("gymhub.envtasks.service.submit", forbidden)
    monkeypatch.setattr("gymhub.envtasks.teamwork.saved", forbidden)
    monkeypatch.setattr(Request, "body", no_body)
    response = worker.post(f"/v1/worker/jobs/blocked-artifact/{endpoint}", content=b"must not be processed")
    assert response.status_code == 409
    assert board.store.get("jobs", "blocked-artifact") == before
