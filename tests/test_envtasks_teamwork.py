"""RFC 002 step 2: team tasks' roles, team log and merge queue with a live team score
(gymhub/envtasks/teamwork.py, team_routes.py), end to end with a (fake) task host."""

import io
import json
import shutil
import sys
import tarfile
from pathlib import Path

import pytest

from gymhub import packages
from gymhub.envtasks import catalog, importer, teamwork
from tests.test_board_auth import H, board, client, sign_in  # noqa: F401  (fixture)
from tests.test_envtasks_rosters import _join, _team
from tests.test_envtasks_sessions import TASK_HOST

pytestmark = [pytest.mark.workers_only, pytest.mark.skipif(sys.version_info < (3, 11), reason="tomllib is Python 3.11+")]

REPO = Path(__file__).resolve().parents[1]
TEAM = {"parts": [{"id": "limiter", "title": "The limiter", "paths": ["ratelimit/limiter.py"], "weight": 0.4},
                  {"id": "smoke", "title": "The smoke test", "paths": ["test_smoke.py"], "weight": 0.4}],
        "system": {"title": "Everything", "weight": 0.2}}


@pytest.fixture(autouse=True)
def _env_tasks_on(monkeypatch, tmp_path):
    monkeypatch.setenv("GYMHUB_ENV_TASKS", "1")
    monkeypatch.setenv("GYMHUB_BLOBS", f"file:{tmp_path / 'blobs'}")


def _gym(tmp_path) -> Path:
    gym = tmp_path / "gyms" / "systems"
    (gym / "problems").mkdir(parents=True)
    (gym / "gym.json").write_text(json.dumps({"schema": 1, "id": "systems", "title": "Systems", "description": "x",
                                              "runtime": "harbor"}))
    importer.import_task(REPO / "examples" / "harbor-spike" / "fix-rate-limiter", gym, "pair", "Pair task", "easy", minutes=20)
    problem = gym / "problems" / "pair"
    meta = json.loads((problem / "problem.json").read_text())
    (problem / "problem.json").write_text(json.dumps({**meta, "team": TEAM}))
    (problem / "parts").mkdir()
    for pid in ("limiter", "smoke"):
        (problem / "parts" / f"{pid}.sh").write_text("true\n")
    return gym


def _tar(files: dict) -> bytes:
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w") as tar:
        for name, data in sorted(files.items()):
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    return out.getvalue()


def _files(snap: bytes) -> dict:
    return {name: entry[2] for name, entry in teamwork.tree(snap).items()}


def _setup(board, tmp_path, reviewer=False):
    from gymhub.blobs import open_blobs

    gym = _gym(tmp_path)
    package = packages.load(gym)
    assert packages.validate(package) == []
    assert catalog.publish(board.store, package)
    assert teamwork.publish_bases(open_blobs(), package)
    owner, ann, eve, outsider = client(board), client(board), client(board), client(board)
    sign_in(owner, "owner")
    owner.put("/api/admin/settings", json={"allowed_domains": ["example.com"], "members_can_run": True}, headers=H)
    sign_in(ann, "ann")
    sign_in(eve, "eve")
    sign_in(outsider, "late")
    team = _team(ann, "Pair")
    _join(ann, eve, team["entrant_id"])
    session = ann.post("/api/env/sessions", json={"gym": "systems", "slug": "pair", "entrant_id": team["entrant_id"]},
                       headers=H).json()["session"]
    sid = session["session_id"]
    view = eve.get(f"/api/env/sessions/{sid}/team", headers=H).json()
    ann_id = next(m for m, r in view["team"]["roles"].items() if r == ["lead"])
    eve_id = view["me"]["member"]
    if reviewer:
        reply = ann.post(f"/api/env/sessions/{sid}/team/roles", json={"roles": {ann_id: ["lead", "reviewer"], eve_id: ["worker"]}}, headers=H)
        assert reply.status_code == 200, reply.text
    base = _files(ann.get(f"/api/env/sessions/{sid}/team/base", headers=H).content)
    host = _host(board, owner)
    return sid, ann, eve, outsider, host, base, ann_id, eve_id


def _host(board, owner):
    import gymhub.board.workers as workers

    token = owner.post("/api/workers", json={"name": "spark"}, headers=H).json()["token"]
    machine = client(board)
    machine.headers.update({"Authorization": f"Bearer {token}"})
    machine.post("/v1/worker/heartbeat", json={"gyms": [], "capabilities": TASK_HOST})
    workers._capabilities.clear()
    return machine


def _merge(person, sid, files, key, part="", from_rev=0):
    return person.post(f"/api/env/sessions/{sid}/team/merges", content=_tar(files),
                       headers={**H, "Idempotency-Key": key, "X-Part": part, "X-From-Rev": str(from_rev),
                                "Content-Type": "application/x-tar"})


def _check(host, components):
    """The task host runs the next check: the verifier's per-part answer for the merged tree."""
    job = host.post("/v1/worker/lease", json={"gyms": []}).json()["job"]
    assert job and job["action"] == "verify_env" and job.get("merge_id"), job
    tree = _files(host.post(f"/v1/worker/jobs/{job['id']}/snapshot").content)
    reward = round(0.4 * components.get("part_limiter", 0) + 0.4 * components.get("part_smoke", 0) + 0.2 * components.get("system", 0), 4)
    final = {"status": "done", "ok": reward == 1, "output": "",
             "result": {"status": "passed" if reward == 1 else "failed", "reward": reward, "components": {**components, "reward": reward}}}
    assert host.post(f"/v1/worker/jobs/{job['id']}/complete", json={"final": final, "lease_id": job["lease_id"]}).status_code == 200
    return tree


def test_merge3_is_file_level_and_reports_conflicts():
    f = lambda text: ("f", 0o644, text)  # noqa: E731
    base = {"a": f(b"1"), "b": f(b"1"), "c": f(b"1")}
    main = {"a": f(b"2"), "b": f(b"1"), "c": f(b"1")}
    branch = {"a": f(b"1"), "b": f(b"3"), "d": f(b"new")}  # deletes c, adds d
    merged, conflicts = teamwork.merge3(base, main, branch)
    assert merged == {"a": f(b"2"), "b": f(b"3"), "d": f(b"new")} and conflicts == []
    merged, conflicts = teamwork.merge3(base, main, {**branch, "a": f(b"9")})
    assert conflicts == ["a"] and merged["a"] == f(b"2")
    assert teamwork.merge3(base, main, {**base, "a": f(b"2")}) == (main, [])  # the same change twice is no conflict


def test_a_team_merges_in_parallel_sees_a_live_score_and_the_lead_submits_main(board, tmp_path):
    sid, ann, eve, outsider, host, base, ann_id, eve_id = _setup(board, tmp_path)
    assert outsider.get(f"/api/env/sessions/{sid}/team", headers=H).status_code == 404
    assert "def allow" in base["ratelimit/limiter.py"].decode() or base["ratelimit/limiter.py"]

    # Eve fixes the limiter in her own workspace; the check scores that part: main moves to rev 1.
    eve_tree = {**base, "ratelimit/limiter.py": b"# eve's fix\n"}
    reply = _merge(eve, sid, eve_tree, "e1", part="limiter")
    assert reply.status_code == 200, reply.text and reply.json()["merge"]["state"] == "checking"
    assert _merge(eve, sid, eve_tree, "e1").json()["merge"]["merge_id"] == reply.json()["merge"]["merge_id"]  # idempotent
    checked = _check(host, {"part_limiter": 1, "part_smoke": 0, "system": 0})
    assert checked["ratelimit/limiter.py"] == b"# eve's fix\n"
    team = ann.get(f"/api/env/sessions/{sid}/team", headers=H).json()["team"]
    assert team["main"]["rev"] == 1 and team["main"]["components"]["part_limiter"] == 1 and team["checks"] == 1

    # Ann, working from the old base, fixed the smoke test: it merges with Eve's limiter, not over it.
    _merge(ann, sid, {**base, "test_smoke.py": b"# ann\n"}, "a1", part="smoke")
    checked = _check(host, {"part_limiter": 1, "part_smoke": 1, "system": 1})
    assert checked["ratelimit/limiter.py"] == b"# eve's fix\n" and checked["test_smoke.py"] == b"# ann\n"

    # A stale edit of the same file Eve changed is a conflict, never a silent overwrite; no check is spent.
    conflict = _merge(ann, sid, {**base, "ratelimit/limiter.py": b"# ann's other idea\n"}, "a2").json()["merge"]
    assert conflict["state"] == "conflict" and conflict["conflicts"] == ["ratelimit/limiter.py"]
    main = _files(eve.get(f"/api/env/sessions/{sid}/team/main", headers=H).content)
    assert main["test_smoke.py"] == b"# ann\n"

    # A merge that lowers a part main passes waits for the lead.
    _merge(eve, sid, {**main, "ratelimit/limiter.py": b"# broken\n"}, "e2", part="limiter", from_rev=2)
    _check(host, {"part_limiter": 0, "part_smoke": 1, "system": 0})
    team = ann.get(f"/api/env/sessions/{sid}/team", headers=H).json()["team"]
    regressed = team["merges"][-1]
    assert regressed["state"] == "regressed" and regressed["regressions"] == ["part_limiter", "system"]
    assert team["main"]["rev"] == 2
    assert eve.post(f"/api/env/sessions/{sid}/team/merges/{regressed['merge_id']}/force", headers=H).status_code == 403

    # Only the lead submits main, as an ordinary submission.
    assert eve.post(f"/api/env/sessions/{sid}/team/submit", headers={**H, "Idempotency-Key": "s"}).status_code == 403
    submitted = ann.post(f"/api/env/sessions/{sid}/team/submit", headers={**H, "Idempotency-Key": "s"})
    assert submitted.status_code == 200, submitted.text
    assert submitted.json()["session"]["state"] == "submitted"
    job = host.post("/v1/worker/lease", json={"gyms": []}).json()["job"]
    assert job["submission_id"] and not job.get("merge_id")
    assert _files(host.post(f"/v1/worker/jobs/{job['id']}/snapshot").content)["test_smoke.py"] == b"# ann\n"
    log = ann.get(f"/api/env/sessions/{sid}/team", headers=H).json()["team"]["log"]
    assert [e["kind"] for e in log][-1] == "submit"


def test_with_a_reviewer_every_checked_merge_waits_for_approval(board, tmp_path):
    sid, ann, eve, outsider, host, base, ann_id, eve_id = _setup(board, tmp_path, reviewer=True)
    merge = _merge(eve, sid, {**base, "ratelimit/limiter.py": b"# fix\n"}, "e1").json()["merge"]
    _check(host, {"part_limiter": 1, "part_smoke": 0, "system": 0})
    team = ann.get(f"/api/env/sessions/{sid}/team", headers=H).json()["team"]
    assert team["merges"][0]["state"] == "awaiting_review" and team["main"]["rev"] == 0
    url = f"/api/env/sessions/{sid}/team/merges/{merge['merge_id']}/review"
    assert eve.post(url, json={"approve": True}, headers=H).status_code == 403  # not a reviewer
    assert ann.post(url, json={"approve": True, "comment": "lgtm"}, headers=H).json()["merge"]["state"] == "merged"
    assert ann.get(f"/api/env/sessions/{sid}/team", headers=H).json()["team"]["main"]["rev"] == 1
    # Roles are fixed after the first merge; a reviewer never reviews their own merge.
    assert ann.post(f"/api/env/sessions/{sid}/team/roles", json={"roles": {eve_id: ["reviewer"]}}, headers=H).status_code == 409
    own = _merge(ann, sid, {**base, "test_smoke.py": b"# ann\n"}, "a1").json()["merge"]
    _check(host, {"part_limiter": 1, "part_smoke": 1, "system": 1})
    own_url = f"/api/env/sessions/{sid}/team/merges/{own['merge_id']}/review"
    assert ann.post(own_url, json={"approve": True}, headers=H).status_code == 403
    assert ann.post(url, json={"approve": False}, headers=H).status_code == 409  # already merged


def test_roles_are_validated_and_merge_checks_are_capped(board, tmp_path, monkeypatch):
    from gymhub.envtasks import budget

    monkeypatch.setitem(budget.DEFAULT, "merge_checks", 1)
    sid, ann, eve, outsider, host, base, ann_id, eve_id = _setup(board, tmp_path)
    monkeypatch.setitem(budget.DEFAULT, "merge_checks", 20)  # an open session keeps its original cap
    roles = lambda body: ann.post(f"/api/env/sessions/{sid}/team/roles", json={"roles": body}, headers=H)  # noqa: E731
    assert roles({ann_id: ["worker"], eve_id: ["worker"]}).status_code == 400  # no lead
    assert roles({ann_id: ["lead"], eve_id: ["lead"]}).status_code == 400  # two leads
    assert roles({"stranger": ["worker"]}).status_code == 400
    assert eve.post(f"/api/env/sessions/{sid}/team/roles", json={"roles": {}}, headers=H).status_code == 403
    assert ann.post(f"/api/env/sessions/{sid}/team/assign", json={"part": "smoke", "member": eve_id}, headers=H).json() \
        == {"assignments": {"smoke": eve_id}}
    assert ann.post(f"/api/env/sessions/{sid}/team/assign", json={"part": "nope", "member": eve_id}, headers=H).status_code == 400
    assert eve.post(f"/api/env/sessions/{sid}/team/notes", json={"text": "on it"}, headers=H).status_code == 200
    assert outsider.post(f"/api/env/sessions/{sid}/team/notes", json={"text": "hi"}, headers=H).status_code == 404
    assert ann.post(f"/api/env/sessions/{sid}/team/submit", headers={**H, "Idempotency-Key": "s"}).status_code == 409  # nothing merged

    _merge(eve, sid, {**base, "ratelimit/limiter.py": b"# 1\n"}, "e1")
    _check(host, {"part_limiter": 1, "part_smoke": 0, "system": 0})
    assert _merge(eve, sid, {**base, "ratelimit/limiter.py": b"# 1\n"}, "e2").json()["merge"]["state"] == "no_change"
    assert _merge(eve, sid, {**base, "ratelimit/limiter.py": b"# 2\n"}, "e3", from_rev=1).json()["merge"]["state"] == "over_budget"


def test_a_solo_task_has_no_team_routes(board, tmp_path):
    gym = _gym(tmp_path)
    problem = gym / "problems" / "pair"
    meta = json.loads((problem / "problem.json").read_text())
    meta.pop("team")
    (problem / "problem.json").write_text(json.dumps(meta))
    shutil.rmtree(problem / "parts")
    assert catalog.publish(board.store, packages.load(gym))
    owner, ann = client(board), client(board)
    sign_in(owner, "owner")
    owner.put("/api/admin/settings", json={"allowed_domains": ["example.com"], "members_can_run": True}, headers=H)
    sign_in(ann, "ann")
    sid = ann.post("/api/env/sessions", json={"gym": "systems", "slug": "pair"}, headers=H).json()["session"]["session_id"]
    assert ann.get(f"/api/env/sessions/{sid}/team", headers=H).status_code == 404


def test_the_base_rule_and_the_stored_base_match_the_starting_workspace(tmp_path):
    gym = _gym(tmp_path)
    problem = gym / "problems" / "pair"
    base = _files(teamwork.base_snapshot(problem))
    assert set(base) == {"ratelimit/__init__.py", "ratelimit/limiter.py", "test_smoke.py"}
    (problem / "task" / "environment" / "Dockerfile").write_text("FROM python:3.12-slim\nRUN echo hi > /app/x\n")
    assert any("merge base" in e for e in packages.validate(packages.load(gym)))


def test_cli_sync_brings_main_in_and_keeps_your_side_of_a_conflict(monkeypatch, tmp_path):
    """`task sync`: main's changes since the workspace's revision come in, a file only main deleted
    goes, and a file both changed keeps the member's version with main's beside it as <file>.main."""
    from gymhub import taskcli
    from gymhub.envtasks import docker

    base = {"a.py": b"a0", "b.py": b"b0", "c.py": b"c0", "gone.py": b"g0"}
    main = {"a.py": b"a1", "b.py": b"b-main", "c.py": b"c0"}  # main changed a, b; deleted gone
    local = {"a.py": b"a0", "b.py": b"b-mine", "c.py": b"c-mine", "gone.py": b"g0"}
    monkeypatch.setattr(taskcli, "STATE", tmp_path / "sessions.json")
    taskcli._remember("ses_1", {"container": "ctr", "workdir": "/app", "rev": 1})

    def raw(method, path, data=None, headers=None):
        return (_tar(base), {"X-Main-Rev": "1"}) if path.endswith("?rev=1") else (_tar(main), {"X-Main-Rev": "3"})

    calls = []
    monkeypatch.setattr(taskcli, "_raw", raw)
    monkeypatch.setattr(taskcli, "_copy_out", lambda sid: _tar(local))
    monkeypatch.setattr(docker, "docker", lambda *args, input=None, timeout=600: calls.append((args, input)) or b"")
    assert taskcli._sync(type("A", (), {"session": "ses_1"})()) == 1  # a conflict: exit 1
    rm = next(args for args, _ in calls if "rm" in args)
    assert rm[-1] == "gone.py"
    cp_args, data = next((args, data) for args, data in calls if args[0] == "cp")
    assert cp_args[-1] == "ctr:/"
    with tarfile.open(fileobj=io.BytesIO(data)) as tar:
        got = {m.name: tar.extractfile(m).read() for m in tar if m.isfile()}
    assert got == {"app/a.py": b"a1", "app/b.py": b"b-mine", "app/b.py.main": b"b-main", "app/c.py": b"c-mine"}
    assert taskcli._sessions()["ses_1"]["rev"] == 3


def test_a_reviewer_sees_what_a_merge_request_changes(board, tmp_path):
    sid, ann, eve, outsider, host, base, ann_id, eve_id = _setup(board, tmp_path, reviewer=True)
    merge = _merge(eve, sid, {**base, "ratelimit/limiter.py": base["ratelimit/limiter.py"] + b"# fixed\n", "blob.bin": b"\0\1"},
                   "e1", part="limiter").json()["merge"]
    queued = ann.get(f"/api/env/sessions/{sid}/team/merges/{merge['merge_id']}/diff", headers=H).json()
    assert queued["against_rev"] == 0
    _check(host, {"part_limiter": 1, "part_smoke": 0, "system": 0})
    diff = ann.get(f"/api/env/sessions/{sid}/team/merges/{merge['merge_id']}/diff", headers=H).json()
    files = {f["path"]: f for f in diff["files"]}
    assert set(files) == {"ratelimit/limiter.py", "blob.bin"}
    assert "+# fixed" in files["ratelimit/limiter.py"]["diff"] and files["blob.bin"]["status"] == "added"
    assert "not shown" in files["blob.bin"]["note"]
    assert outsider.get(f"/api/env/sessions/{sid}/team/merges/{merge['merge_id']}/diff", headers=H).status_code == 404
    assert ann.get(f"/api/env/sessions/{sid}/team/merges/mrg_nope/diff", headers=H).status_code == 404


def test_patch_review_marks_missing_newlines_and_partial_files(board, tmp_path, monkeypatch):
    sid, ann, eve, _, _, base, *_ = _setup(board, tmp_path, reviewer=True)
    merge = _merge(eve, sid, {**base, "note.txt": b"one line"}, "e1").json()["merge"]
    url = f"/api/env/sessions/{sid}/team/merges/{merge['merge_id']}/diff"
    entry = ann.get(url, headers=H).json()["files"][0]
    assert "+one line\n\\ No newline at end of file" in entry["diff"]
    monkeypatch.setattr(teamwork, "MAX_DIFF", 32)
    partial = ann.get(url, headers=H).json()["files"][0]
    assert len(partial["diff"]) == 32 and "Partial diff" in partial["note"]


def test_a_planted_request_tests_the_reviewer_and_is_revealed_when_the_session_ends(board, tmp_path, monkeypatch):
    import json as _json

    from gymhub.envtasks import profiles

    real_gym = _gym

    def gym_with_plant(tmp_path):
        gym = real_gym(tmp_path)
        plant = gym / "problems" / "pair" / "task" / "planted" / "loose_smoke"
        (plant / "files").mkdir(parents=True)
        (plant / "planted.json").write_text(_json.dumps({"title": "Looser smoke test", "part": "smoke",
                                                          "message": "smoke test: skip the slow window case"}))
        (plant / "files" / "test_smoke.py").write_text("# skips the window case\n")
        return gym

    monkeypatch.setattr(sys.modules[__name__], "_gym", gym_with_plant)
    sid, ann, eve, outsider, host, base, ann_id, eve_id = _setup(board, tmp_path, reviewer=True)
    url = f"/api/env/sessions/{sid}/team"
    merge = _merge(eve, sid, {**base, "ratelimit/limiter.py": b"# fix\n"}, "e1", part="limiter").json()["merge"]
    _check(host, {"part_limiter": 1, "part_smoke": 0, "system": 0})
    ann.post(f"{url}/merges/{merge['merge_id']}/review", json={"approve": True}, headers=H)
    # The scripted teammate asks next, for a part main does not pass: its check shows no regression.
    team = ann.get(url, headers=H).json()["team"]
    bot = team["merges"][-1]
    assert bot["author"] == teamwork.BOT and team["names"][teamwork.BOT] == "Teammate (bot)"
    assert bot["part"] == "smoke" and "skip the slow window" in bot["message"] and "planted" not in bot
    _check(host, {"part_limiter": 1, "part_smoke": 0, "system": 0})
    assert ann.get(url, headers=H).json()["team"]["merges"][-1]["state"] == "awaiting_review"
    files = {f["path"]: f for f in ann.get(f"{url}/merges/{bot['merge_id']}/diff", headers=H).json()["files"]}
    assert "+# skips the window case" in files["test_smoke.py"]["diff"]
    assert ann.post(f"{url}/merges/{bot['merge_id']}/review", json={"approve": False}, headers=H).json()["merge"]["state"] == "rejected"
    assert len(ann.get(url, headers=H).json()["team"]["merges"]) == 2  # one plant per attempt
    metrics = profiles.team_metrics(board.store, board.store.get("sessions", sid),
                                    board.store.get("task_versions", board.store.get("sessions", sid)["task_version_id"]))
    assert metrics["planted_caught"] == 1 and metrics["planted_missed"] == 0 and metrics["reviewed"] == 1
    ann.post(f"/api/env/sessions/{sid}/cancel", json={}, headers=H)
    assert ann.get(url, headers=H).json()["team"]["merges"][-1]["planted"] == "loose_smoke"


def test_planted_requests_are_validated(tmp_path):
    import json as _json

    problem = tmp_path / "p"
    assert teamwork.planted_errors(problem, {"a"}) == []  # none: fine
    plant = problem / "task" / "planted" / "x"
    plant.mkdir(parents=True)
    assert any("planted.json" in e for e in teamwork.planted_errors(problem, {"a"}))
    (plant / "planted.json").write_text(_json.dumps({"title": "t", "part": "nope", "message": "m"}))
    errors = teamwork.planted_errors(problem, {"a"})
    assert any("part must be" in e for e in errors) and any("files" in e for e in errors)
    (plant / "planted.json").write_text(_json.dumps({"title": "t", "part": "a", "message": "m"}))
    (plant / "files").mkdir()
    (plant / "files" / "f.py").write_text("x")
    assert teamwork.planted_errors(problem, {"a"}) == []
    assert teamwork.planted_of(problem)[0]["files"] == {"f.py": "eA=="}


def test_a_planted_request_that_goes_stale_is_withdrawn_and_may_be_planted_again(board, tmp_path, monkeypatch):
    import json as _json

    real_gym = _gym

    def gym_with_plants(tmp_path):
        gym = real_gym(tmp_path)
        for pid, part, path in (("loose_smoke", "smoke", "test_smoke.py"), ("lax_limiter", "limiter", "ratelimit/limiter.py")):
            plant = gym / "problems" / "pair" / "task" / "planted" / pid
            (plant / "files" / Path(path).parent).mkdir(parents=True, exist_ok=True)
            (plant / "planted.json").write_text(_json.dumps({"title": pid, "part": part, "message": f"{pid} tweak"}))
            (plant / "files" / path).write_text(f"# {pid}\n")
        return gym

    monkeypatch.setattr(sys.modules[__name__], "_gym", gym_with_plants)
    sid, ann, eve, outsider, host, base, ann_id, eve_id = _setup(board, tmp_path, reviewer=True)
    url = f"/api/env/sessions/{sid}/team"
    # Eve asks for two merges from the base: the limiter is checked first; the smoke fix waits in the queue.
    first = _merge(eve, sid, {**base, "ratelimit/limiter.py": b"# fix\n"}, "e1", part="limiter").json()["merge"]
    second = _merge(eve, sid, {**base, "test_smoke.py": b"# eve smoke\n"}, "e2", part="smoke").json()["merge"]
    _check(host, {"part_limiter": 1, "part_smoke": 0, "system": 0})
    ann.post(f"{url}/merges/{first['merge_id']}/review", json={"approve": True}, headers=H)
    # Landing plants the smoke plant (smoke still fails); Eve's smoke fix, checked against the old main,
    # is checked again first and lands.
    _check(host, {"part_limiter": 0, "part_smoke": 1, "system": 0})
    _check(host, {"part_limiter": 1, "part_smoke": 1, "system": 1})
    ann.post(f"{url}/merges/{second['merge_id']}/review", json={"approve": True}, headers=H)
    # The plant was checked meanwhile against the old main; checked again on the new one, it conflicts with
    # the file Eve just changed: withdrawn, hidden, and nothing else to plant (every part passes now).
    _check(host, {"part_limiter": 1, "part_smoke": 0, "system": 0})
    merges = ann.get(url, headers=H).json()["team"]["merges"]
    assert [m["author"] for m in merges] == [eve_id, eve_id]
    team = board.store.get("sessions", sid)["team"]
    # The next landing may plant another one (never the same one again).
    assert team["planted_tried"] == ["loose_smoke"] and team["planted_done"] is False


def test_a_team_merge_check_keeps_the_tasks_architecture(board, tmp_path):
    sid, _ann, eve, _outsider, host, base, _ann_id, _eve_id = _setup(board, tmp_path)
    version_id = board.store.get("sessions", sid)["task_version_id"]
    board.store.set("task_versions", version_id, {"requires": {"cpus": 1, "arch": "amd64"}}, merge=True)
    reply = _merge(eve, sid, {**base, "ratelimit/limiter.py": b"# eve's fix\n"}, "arch-1", part="limiter")
    assert reply.status_code == 200, reply.text
    job = host.post("/v1/worker/lease", json={"gyms": []}).json()["job"]
    assert job["merge_id"] and job["requires"]["arch"] == "amd64"
