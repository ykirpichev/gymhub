"""RFC 002: a browser workspace of one's own for each member of a remote team session
(gymhub/envtasks/remote.py member jobs, teamwork.start_workspace / save_workspace, modalhost live keys)."""

import sys

import pytest

from gymhub import packages
from gymhub.envtasks import catalog, modalhost, remote, teamwork
from tests.test_board_auth import H, board, client, sign_in  # noqa: F401  (fixture)
from tests.test_envtasks_remote import (IMAGE, _Backend, _Box, _complete, _env, _gyms, _lease, _modal_host,  # noqa: F401
                                        _started, fake_modal)
from tests.test_envtasks_rosters import _join, _team
from tests.test_envtasks_teamwork import _env_tasks_on, _files, _gym, _tar  # noqa: F401

pytestmark = [pytest.mark.workers_only, pytest.mark.skipif(sys.version_info < (3, 11), reason="tomllib is Python 3.11+")]


def _remote_team(board, tmp_path):
    from gymhub.blobs import open_blobs

    package = packages.load(_gym(tmp_path))
    assert catalog.publish(board.store, package) and teamwork.publish_bases(open_blobs(), package)
    pointer = board.store.get("env_tasks", "systems__pair")
    board.store.set("task_versions", pointer["version"], {"image": IMAGE}, merge=True)
    owner, ann, eve, outsider = client(board), client(board), client(board), client(board)
    sign_in(owner, "owner")
    owner.put("/api/admin/settings", json={"allowed_domains": ["example.com"], "members_can_run": True}, headers=H)
    for person, name in ((ann, "ann"), (eve, "eve"), (outsider, "late")):
        sign_in(person, name)
    host = _modal_host(board, owner)
    team = _team(ann, "Pair")
    _join(ann, eve, team["entrant_id"])
    sid = ann.post("/api/env/sessions", json={"gym": "systems", "slug": "pair", "entrant_id": team["entrant_id"], "where": "remote"},
                   headers=H).json()["session"]["session_id"]
    _started(host, _lease(host), "sb-main")
    return sid, owner, ann, eve, outsider, host


def test_each_member_gets_a_workspace_from_main_that_feeds_the_merge_queue(board, tmp_path):
    sid, owner, ann, eve, outsider, host = _remote_team(board, tmp_path)
    url = f"/api/env/sessions/{sid}/team"
    started = eve.post(f"{url}/workspace", headers=H)
    assert started.status_code == 200, started.text
    assert eve.post(f"{url}/workspace", headers=H).json()["workspace"]["state"] == "queued"  # pressed twice: one start
    assert outsider.post(f"{url}/workspace", headers=H).status_code == 404
    job = _lease(host)
    assert job["action"] == "session_start" and job["member_id"] and job["id"].startswith("sst_") and "__" in job["id"]
    assert _lease(host) is None
    eve_id = job["member_id"]
    # main is still rev 0: the start begins from the image, nothing to fetch
    assert job["snapshot_key"] == ""
    _started(host, job, "sb-eve")
    mine = eve.get(url, headers=H).json()["me"]["workspace"]
    assert mine["state"] == "ready" and mine["terminal_url"] == "https://t.modal.host/sb-eve-secret/"
    team = ann.get(url, headers=H).json()
    assert team["me"]["workspace"] is None and "terminal_url" not in team["team"]["workspaces"][eve_id]  # only Eve's link

    # Eve saves: the host uploads her workspace, which becomes a merge request; the workspace keeps running.
    assert eve.post(f"{url}/workspace/save", json={"part": "limiter"}, headers=H).status_code == 200
    save = _lease(host)
    assert save["action"] == "session_snapshot" and save["member_id"] == eve_id and save["sandbox_id"] == "sb-eve"
    base = _files(ann.get(f"{url}/base", headers=H).content)
    up = host.post(f"/v1/worker/jobs/{save['id']}/workspace", content=_tar({**base, "ratelimit/limiter.py": b"# eve\n"}))
    assert up.status_code == 200, up.text
    _complete(host, save, {"status": "done", "ok": True, "output": "saved"})
    merges = ann.get(url, headers=H).json()["team"]["merges"]
    assert [(m["author"], m["part"]) for m in merges] == [(eve_id, "limiter")]
    assert eve.get(url, headers=H).json()["me"]["workspace"]["state"] == "ready"
    check = _lease(host)
    assert check["action"] == "verify_env" and check.get("merge_id")
    final = {"status": "done", "ok": True, "output": "", "result": {"status": "failed", "reward": 0.4,
                                                                    "components": {"part_limiter": 1, "part_smoke": 0, "system": 0}}}
    _complete(host, check, final)
    assert ann.get(url, headers=H).json()["team"]["main"]["rev"] == 1

    # Ann's own workspace now starts from main rev 1: the host fetches it like a snapshot.
    ann.post(f"{url}/workspace", headers=H)
    job = _lease(host)
    assert job["snapshot_key"] and job["member_id"] != eve_id
    files = _files(host.post(f"/v1/worker/jobs/{job['id']}/snapshot").content)
    assert files["ratelimit/limiter.py"] == b"# eve\n"
    _started(host, job, "sb-ann")

    # The lead submits main: the session's workspace and every member's are stopped, each by its own job.
    assert ann.post(f"{url}/submit", headers={**H, "Idempotency-Key": "s"}).status_code == 200
    stops = []
    while (job := _lease(host)) is not None:
        if job["action"] == "session_stop":
            stops.append((job.get("member_id", ""), job["sandbox_id"]))
        _complete(host, job, {"status": "done", "ok": True, "output": ""})
    assert sorted(s[1] for s in stops) == ["sb-ann", "sb-eve", "sb-main"]
    spaces = ann.get(url, headers=H).json()["team"]["workspaces"]
    assert {w["state"] for w in spaces.values()} == {"ended"}


def test_member_workspaces_count_against_the_day_and_end_when_idle(board, tmp_path, monkeypatch):
    sid, owner, ann, eve, outsider, host = _remote_team(board, tmp_path)
    url = f"/api/env/sessions/{sid}/team"
    monkeypatch.setattr(remote, "per_person_per_day", lambda: 1)
    ann_uid = board.store.get("sessions", sid)["uid"]
    assert board.store.get("remote_session_days", remote._day())["by_uid"][ann_uid] == 1  # Ann used hers on the session itself...
    assert eve.post(f"{url}/workspace", headers=H).status_code == 200
    job = _lease(host)
    _started(host, job, "sb-eve")
    ended = host.post(f"/v1/worker/sessions/{sid}/ended", json={"reason": "idle", "member_id": job["member_id"],
                                                                "usage": {"kind": "session", "seconds": 60, "cpu": 1, "memory_mb": 1024}})
    assert ended.status_code == 200
    mine = eve.get(url, headers=H).json()["me"]["workspace"]
    assert mine["state"] == "ended" and "minutes" in mine["error"]
    assert ann.get(f"/api/env/sessions/{sid}", headers=H).json()["session"]["state"] == "ready"  # the session lives on
    # ... and her own workspace in that attempt is part of it, not another of today's slots.
    assert ann.post(f"{url}/workspace", headers=H).status_code == 200
    assert board.store.get("remote_session_days", remote._day())["by_uid"][ann_uid] == 1


def test_the_host_keys_member_sandboxes_apart_and_reports_each_once(fake_modal, tmp_path):
    class Backend(_Backend):
        def fetch_snapshot(self, job):
            return _tar({"a.py": b"main"})

        def session_ended(self, session_id, reason, usage=None, member_id=""):
            self.ended.append((session_id, member_id, reason, bool(usage)))

    gyms, live, backend = _gyms(tmp_path), {}, Backend()
    base = {"gym": "terminal", "slug": "t", "session_id": "ses_1"}
    main = modalhost.session_job({**base, "id": "sst_1", "action": "session_start"}, backend, gyms, live)
    eve = modalhost.session_job({**base, "id": "sst_1__eve", "action": "session_start", "member_id": "eve", "snapshot_key": "k"},
                                backend, gyms, live)
    assert set(live) == {"ses_1", "ses_1::eve"}
    box = _Box.by_id[eve["session"]["sandbox_id"]]
    assert box.files["/opt/gymhub/main.tar"] and any("main.tar" in " ".join(e) for e in box.execs)
    saved = modalhost.session_job({**base, "id": "snp_1__eve_1", "action": "session_snapshot", "member_id": "eve",
                                   "sandbox_id": box.object_id}, backend, gyms, live)
    assert saved["status"] == "done" and "usage" not in saved and not box.terminated  # keeps running
    assert backend.uploads["snp_1__eve_1"]
    box.exit = 0  # Eve's workspace ends by itself: reported with her member id, once
    modalhost.watch(backend, live, log=lambda *_: None)
    assert backend.ended == [("ses_1", "eve", "idle", True)] and set(live) == {"ses_1"}
    stop = {**base, "id": "stp_1", "action": "session_stop", "sandbox_id": main["session"]["sandbox_id"]}
    assert "usage" in modalhost.session_job(stop, backend, gyms, live)
    modalhost._acknowledge(live, "ses_1", stop["sandbox_id"])
    assert live == {}


def test_a_member_brings_the_teams_new_main_into_a_running_workspace(board, tmp_path):
    sid, owner, ann, eve, outsider, host = _remote_team(board, tmp_path)
    url = f"/api/env/sessions/{sid}/team"
    eve.post(f"{url}/workspace", headers=H)
    _started(host, _lease(host), "sb-eve")
    assert eve.post(f"{url}/workspace/sync", headers=H).status_code == 409  # nothing new on main yet
    assert ann.post(f"{url}/workspace/sync", headers=H).status_code == 409  # Ann has no workspace

    # Ann lands a change (uploaded from her own Docker): main moves to rev 1.
    base = _files(ann.get(f"{url}/base", headers=H).content)
    merged = ann.post(f"{url}/merges", content=_tar({**base, "ratelimit/limiter.py": b"# ann\n"}),
                      headers={**H, "Idempotency-Key": "a1", "X-Part": "limiter", "X-From-Rev": "0", "Content-Type": "application/x-tar"})
    assert merged.status_code == 200, merged.text
    final = {"status": "done", "ok": True, "output": "", "result": {"status": "failed", "reward": 0.4,
                                                                    "components": {"part_limiter": 1, "part_smoke": 0, "system": 0}}}
    _complete(host, _lease(host), final)
    assert ann.get(url, headers=H).json()["team"]["main"]["rev"] == 1

    asked = eve.post(f"{url}/workspace/sync", headers=H)
    assert asked.status_code == 200 and asked.json()["workspace"]["syncing"] is True
    assert eve.post(f"{url}/workspace/sync", headers=H).json()["workspace"]["syncs"] == 1  # pressed twice: one job
    assert eve.post(f"{url}/workspace/save", json={}, headers=H).status_code == 409  # not while main comes in
    job = _lease(host)
    assert (job["action"], job["sandbox_id"], job["from_rev"], job["to_rev"]) == ("session_sync", "sb-eve", 0, 1) and _lease(host) is None
    # The host reads both revisions, and only with this job in hand.
    assert _files(host.post(f"/v1/worker/jobs/{job['id']}/snapshot?which=base").content)["ratelimit/limiter.py"] == base["ratelimit/limiter.py"]
    assert _files(host.post(f"/v1/worker/jobs/{job['id']}/snapshot?which=main").content)["ratelimit/limiter.py"] == b"# ann\n"
    assert host.post(f"/v1/worker/jobs/{job['id']}/snapshot").status_code == 400
    _complete(host, job, {"status": "done", "ok": True, "output": "", "sync": {"conflicts": ["test_smoke.py"]}})
    mine = eve.get(url, headers=H).json()["me"]["workspace"]
    assert mine["rev"] == 1 and not mine["syncing"] and "test_smoke.py" in mine["sync_note"] and mine["state"] == "ready"
    assert host.post(f"/v1/worker/jobs/{job['id']}/snapshot?which=main").status_code == 409  # the job is over

    # Her next request to merge starts from rev 1, so Ann's change is not undone or reported as a conflict.
    eve.post(f"{url}/workspace/save", json={"part": "smoke"}, headers=H)
    assert _lease(host)["from_rev"] == 1


def test_the_host_merges_main_into_the_sandbox_and_keeps_the_members_changes(fake_modal, tmp_path):
    class Backend(_Backend):
        def fetch_snapshot(self, job, which=""):
            return {"": _tar({"a.py": b"main"}), "base": _tar({"a.py": b"old", "b.py": b"1", "gone.py": b"1", "c.py": b"1"}),
                    "main": _tar({"a.py": b"theirs", "b.py": b"2", "c.py": b"1", "new.py": b"n"})}[which]

    gyms, live, backend = _gyms(tmp_path), {}, Backend()
    base = {"gym": "terminal", "slug": "t", "session_id": "ses_1"}
    eve = modalhost.session_job({**base, "id": "sst_1__eve", "action": "session_start", "member_id": "eve", "snapshot_key": "k"},
                                backend, gyms, live)
    box = _Box.by_id[eve["session"]["sandbox_id"]]
    # In the sandbox: Eve changed a.py (so did main) and c.py; b.py and gone.py are as they were.
    # (named "./path", as the sandbox's own `tar -C workdir .` names them)
    local = _tar({"./a.py": b"mine", "./b.py": b"1", "./gone.py": b"1", "./c.py": b"eve", "./__pycache__/a.pyc": b"x"})
    real_exec = box.exec

    def run(*args, **kwargs):
        done = real_exec(*args, **kwargs)
        if args[:2] == ("sh", "-c") and "wc -c" in args[2]:
            box.files["/tmp/.gymhub-workspace.tar"] = local
        return done

    box.exec = run
    synced = modalhost.session_job({**base, "id": "syn_1__eve_1", "action": "session_sync", "member_id": "eve", "from_rev": 0, "to_rev": 1,
                                    "sandbox_id": box.object_id}, backend, gyms, live)
    assert synced["status"] == "done" and synced["sync"] == {"conflicts": ["a.py"]} and not box.terminated
    written = _files(box.files["/opt/gymhub/sync.tar"])
    assert written == {"a.py.main": b"theirs", "b.py": b"2", "new.py": b"n"}  # a.py and c.py stay Eve's
    assert box.files["/opt/gymhub/sync.gone"] == b"gone.py\0"
    assert any("xargs -0" in " ".join(map(str, e)) for e in box.execs)


@pytest.mark.parametrize("verify_first", [True, False])
def test_final_cost_counts_both_sandboxes_and_verifiers_once(board, tmp_path, verify_first):
    from gymhub.envtasks import spend

    sid, owner, ann, eve, outsider, host = _remote_team(board, tmp_path)
    url = f"/api/env/sessions/{sid}/team"
    assert eve.post(f"{url}/workspace", headers=H).status_code == 200
    start = _lease(host)
    _started(host, start, "sb-eve")
    stale = host.post(f"/v1/worker/sessions/{sid}/ended", json={
        "member_id": start["member_id"], "usage": {"kind": "session", "seconds": 60, "sandbox_id": "sb-old"}})
    assert stale.json()["state"] is None
    assert board.store.get("attempt_spend", sid)["receipts"] == {}
    # A merge check is charged separately from final verification.
    verify = {"kind": "verify", "terminated": True, "seconds": 3, "cpu": 1, "memory_mb": 1024}
    workspace = {"kind": "session", "seconds": 180, "cpu": 2, "memory_mb": 4096}
    assert eve.post(f"{url}/workspace/save", json={"part": "limiter"}, headers=H).status_code == 200
    save = _lease(host)
    base = _files(ann.get(f"{url}/base", headers=H).content)
    upload = host.post(f"/v1/worker/jobs/{save['id']}/workspace",
                       content=_tar({**base, "ratelimit/limiter.py": b"# fixed"}))
    assert upload.status_code == 200
    _complete(host, save, {"status": "done", "ok": True})
    check = _lease(host)
    assert check["merge_id"]
    _complete(host, check, {"status": "done", "ok": True, "usage": verify,
                            "result": {"status": "failed", "reward": 0.4, "components": {"part_limiter": 1}}})
    session = board.store.get("sessions", sid)
    assert session["team"]["main"]["rev"] == 1
    submitted = ann.post(f"{url}/submit", headers={**H, "Idempotency-Key": "meter"})
    assert submitted.status_code == 200, submitted.text
    sub = board.store.get("sessions", sid)["submission_id"]
    jobs = [_lease(host) for _ in range(3)]
    verifier, = [j for j in jobs if j["action"] == "verify_env"]
    stops = [j for j in jobs if j["action"] == "session_stop"]
    assert len(stops) == 2
    # Simulate a lower scoring threshold after dispatch. A low admission
    # threshold would now prevent the verifier from starting in the first place.
    session = board.store.get("sessions", sid)
    session["attempt_budget"]["usd"] = 0.03
    board.store.set("sessions", sid, session)

    def grade():
        assert _complete(host, verifier, {"status": "done", "ok": True, "usage": verify,
                                         "result": {"status": "passed", "reward": 1}}).status_code == 200

    if verify_first:
        grade()
        pending = board.store.get("results", sub)["usage"]
        assert pending["sandbox_pending"] and pending["cost_usd"] is None
    for job in stops:
        assert _complete(host, job, {"status": "done", "ok": True, "usage": workspace}).status_code == 200
    if not verify_first:
        grade()
    # Both an idle callback and a job retry may follow a successful stop.
    for _ in range(2):
        assert host.post(f"/v1/worker/sessions/{sid}/ended", json={"usage": workspace}).status_code == 200
    assert _complete(host, stops[0], {"status": "done", "usage": workspace}).status_code == 409
    result = board.store.get("results", sub)
    assert result["reward"] == 1
    usage = result["usage"]
    assert usage["sandbox_metered"] and not usage["sandbox_pending"]
    assert board.store.get("attempt_spend", sid)["holds"] == {}
    assert usage["sandbox_min"] == 6 and usage["over"] == ["usd"]
    expected = round(2 * spend.price(workspace) + 2 * spend.price(verify), 6)
    assert usage["cost_usd"] == usage["usd_sandbox"] == expected
    today = board.store.get("modal_spend", spend.day())
    assert today["by_kind"]["session"]["count"] == today["by_kind"]["verify"]["count"] == 2
    assert today["usd"] == pytest.approx(expected, abs=0.000002)
