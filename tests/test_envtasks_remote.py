"""M2 step 2: browser workspaces (gymhub/envtasks/remote.py). The board's side end to end with a fake
Modal task host over the worker API, then the host's side (gymhub/envtasks/modalhost.py) against a fake
`modal` module. The real sandbox, terminal and limits are checked by examples/modal-spike/session_check.py."""

import io
import sys
import tarfile
import types

import pytest

from gymhub.envtasks import modalhost, remote, service
from tests.test_board_auth import H, board, client, sign_in  # noqa: F401  (fixture)
from tests.test_envtasks_sessions import _setup, _workspace

pytestmark = [pytest.mark.workers_only, pytest.mark.skipif(sys.version_info < (3, 11), reason="tomllib is Python 3.11+")]

IMAGE = "ghcr.io/x/task:env-0123456789abcdef@sha256:" + "a" * 64
WAKE = "https://ws--gymhub-taskhost-staging-wake.modal.run?k=secret"  # as Modal gives it: no path before the query
MODAL_HOST = {"gpus": [], "tools": [], "arch": "x86_64", "task_host": True, "remote_sessions": True,
              "task_runtime": "modal", "wake_url": WAKE}
TASK = {"gym": "systems", "slug": "fix_rate_limiter"}


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.setenv("GYMHUB_ENV_TASKS", "1")
    pings = []
    monkeypatch.setattr(remote, "_ping", lambda urls: pings.extend(urls))
    monkeypatch.setattr(remote, "_background", lambda fn, *args: fn(*args))
    # A fake Modal host must never make a later board appear online.
    monkeypatch.setattr(remote, "_hosts", {})
    monkeypatch.setattr(remote, "_nudged", [1e18])  # tests that want nudges reset it
    return pings


def _pin_image(board):
    store = board.store
    pointer = store.get("env_tasks", "systems__fix_rate_limiter")
    store.set("task_versions", pointer["version"], {"image": IMAGE}, merge=True)


def _modal_host(board, owner, capabilities=MODAL_HOST, name="modal"):
    import gymhub.board.workers as workers

    token = owner.post("/api/workers", json={"name": name}, headers=H).json()["token"]
    machine = client(board)
    machine.headers.update({"Authorization": f"Bearer {token}"})
    machine.post("/v1/worker/heartbeat", json={"gyms": [], "capabilities": capabilities})
    workers._capabilities.clear()
    remote._hosts.clear()
    return machine


def _lease(host):
    return host.post("/v1/worker/lease", json={"gyms": []}).json()["job"]


def _complete(host, job, final):
    return host.post(f"/v1/worker/jobs/{job['id']}/complete", json={"final": final, "lease_id": job["lease_id"]})


def _started(host, job, sandbox="sb-1"):
    return _complete(host, job, {"status": "done", "ok": True, "output": "ready",
                                 "session": {"sandbox_id": sandbox, "terminal_url": f"https://t.modal.host/{sandbox}-secret/"}})


def _view(person, session_id):
    return person.get(f"/api/env/sessions/{session_id}", headers=H).json()["session"]


def test_offered_only_when_an_admins_modal_host_is_there(board, tmp_path):
    _gym, owner, ann, _eve = _setup(board, tmp_path)
    _pin_image(board)
    page = ann.get("/api/env/tasks/systems/fix_rate_limiter", headers=H).json()
    assert page["remote"]["available"] is False
    assert ann.post("/api/env/sessions", json={**TASK, "where": "remote"}, headers=H).status_code == 503
    _modal_host(board, owner)
    page = ann.get("/api/env/tasks/systems/fix_rate_limiter", headers=H).json()
    assert page["remote"] == {"available": True, "wall_sec": 2700, "idle_sec": 300}
    assert ann.post("/api/env/sessions", json={**TASK, "where": "moon"}, headers=H).status_code == 400


def test_the_editor_link_comes_with_the_workspace(board, tmp_path, _env):
    """VS Code (gymhub/envtasks/ide.py): its link is shown like the terminal's, only to the team and only while
    the workspace is open; a host whose editor did not start gives none (the terminal alone)."""
    _gym, owner, ann, eve = _setup(board, tmp_path)
    _pin_image(board)
    host = _modal_host(board, owner)
    sid = ann.post("/api/env/sessions", json={**TASK, "where": "remote"}, headers=H).json()["session"]["session_id"]
    assert _view(ann, sid)["ide_url"] is None
    _complete(host, _lease(host), {"status": "done", "ok": True, "output": "ready", "session": {
        "sandbox_id": "sb-9", "terminal_url": "https://t.modal.host/t-secret/",
        "ide_url": "https://i.modal.host/i-secret/?folder=/app"}})
    view = _view(ann, sid)
    assert view["ide_url"] == "https://i.modal.host/i-secret/?folder=/app" and view["terminal_url"]
    assert eve.get(f"/api/env/sessions/{sid}", headers=H).status_code == 404
    ann.post(f"/api/env/sessions/{sid}/cancel", headers=H)
    assert _view(ann, sid)["ide_url"] is None

    sid = ann.post("/api/env/sessions", json={**TASK, "where": "remote"}, headers=H).json()["session"]["session_id"]
    job = next(j for j in iter(lambda: _lease(host), None) if j["action"] == "session_start")
    _complete(host, job, {"status": "done", "ok": True, "output": "ready", "session": {
        "sandbox_id": "sb-10", "terminal_url": "https://t.modal.host/t2-secret/", "ide_url": "javascript:alert(1)"}})
    assert _view(ann, sid)["ide_url"] is None and _view(ann, sid)["terminal_url"]


def test_editor_script_and_link():
    from gymhub.envtasks import ide

    script = ide.script("s3cret", "/app")
    assert "--auth none --bind-addr 127.0.0.1:" in script  # only the proxy reaches code-server
    assert f"ide-proxy.js {ide.PORT} {ide.SERVER_PORT} s3cret" in script
    assert 'ln -s "$D/clangd/bin/clangd" /usr/local/bin/clangd' in script
    assert "--separate-git-dir=/tmp/.gymhub-git /app" in script and "[ ! -e /app/.git ]" in script  # history outside
    assert ide.url("https://x.modal.host/", "s3cret", "/app") == "https://x.modal.host/s3cret/?folder=/app"
    assert all(len(sha) == 64 for *_rest, sha in (ide.CODE_SERVER, ide.CLANGD, ide.GIT, ide.ZLIB, *ide.EXTENSIONS))


def test_editor_help_commands(tmp_path):
    """Exercise the local extension socket and secret event stream with a stand-in VS Code API."""
    import json
    import shutil
    import subprocess
    import time
    import urllib.error
    import urllib.request

    from gymhub.envtasks import ide
    from tests.test_ui import _free_port

    if not shutil.which("node"):
        pytest.skip("node is not installed")
    port = _free_port()
    root = f"http://127.0.0.1:{port}"
    proxy = ide.PROXY_JS.replace("0.0.0.0", "127.0.0.1").replace("/tmp/.gymhub-ide/help.sock", "help.sock")
    (tmp_path / "proxy.js").write_text(proxy)
    (tmp_path / "extension.js").write_text(ide.ASSIST_JS.replace("/tmp/.gymhub-ide/help.sock", "help.sock"))
    shim = tmp_path / "node_modules" / "vscode"
    shim.mkdir(parents=True)
    (shim / "index.js").write_text("""
const selection = {isEmpty:false, start:{line:2}, end:{line:3, isBefore:()=>false}};
const document = {uri:'src/main.py', offsetAt:()=>4, positionAt:()=>({isBefore:()=>false}),
  getText:range => {if (range.start !== selection.start || range.end !== selection.end) throw Error('bad range');
    return 'return 42';}};
exports.Range = class {constructor(start,end){this.start=start;this.end=end;}};
exports.window = {activeTextEditor:{selection,document}, setStatusBarMessage:()=>{},
  showWarningMessage:message=>{throw Error(message);}};
exports.workspace = {getWorkspaceFolder:()=>true, asRelativePath:s=>s,
  findFiles:()=>['src/main.py','.env','src/.local','README.md']};
exports.commands = {registerCommand:(name,fn)=>exports.commands[name]=fn};
""")
    with subprocess.Popen(["node", "proxy.js", str(port), "1", "secret"], cwd=tmp_path) as server:
        try:
            # The Unix socket can appear before the HTTP listener is ready.
            import socket
            deadline = time.monotonic() + 10
            while time.monotonic() < deadline:
                assert server.poll() is None, "editor proxy exited during startup"
                if (tmp_path / "help.sock").exists():
                    try:
                        with socket.create_connection(("127.0.0.1", port), timeout=.5):
                            break
                    except OSError:
                        pass
                time.sleep(.02)
            else:
                pytest.fail("editor proxy did not start both listeners")
            with pytest.raises(urllib.error.HTTPError) as denied:
                urllib.request.urlopen(root + "/wrong/gymhub/help", timeout=3)
            assert denied.value.code == 404
            with urllib.request.urlopen(root + "/secret/gymhub/help", timeout=3) as stream:
                assert stream.headers["Content-Type"] == "text/event-stream"
                assert stream.readline().startswith(b":") and stream.readline() == b"\n"
                for command, kind, text in [
                    ("gymhub.explain", "code", "src/main.py:3\nreturn 42"),
                    ("gymhub.structure", "structure", "Project files\nREADME.md\nsrc/main.py"),
                ]:
                    run = ("require('./extension').activate({subscriptions:[]});"
                           f"require('vscode').commands['{command}']();")
                    subprocess.run(["node", "-e", run], cwd=tmp_path, timeout=5, check=True)
                    assert json.loads(stream.readline().removeprefix(b"data: ")) == {"kind": kind, "text": text}
                    assert stream.readline() == b"\n"
        finally:
            server.terminate()


def test_editor_history_stays_out_of_the_saved_workspace(tmp_path):
    """The workspace's git history (ide.history) is outside the workdir, and save_workspace's tar leaves out
    the `.git` file pointing to it, but not a task's own repository."""
    import shutil
    import subprocess

    from gymhub.envtasks import ide, modalhost

    if not shutil.which("git"):
        pytest.skip("needs git")
    app, gitdir = tmp_path / "app", tmp_path / "gitdir"
    app.mkdir()
    (app / "main.py").write_text("print(1)\n")
    script = ide.history(str(app)).replace(ide.GIT_DIR, str(gitdir))
    subprocess.run(["bash", "-c", script], check=True, env={"HOME": str(tmp_path), "PATH": "/usr/bin:/bin:/usr/local/bin"})
    assert (app / ".git").read_text().startswith(f"gitdir: {gitdir}")
    log = subprocess.run(["git", "-C", str(app), "log", "--format=%s"], capture_output=True, text=True,
                         env={"HOME": str(tmp_path), "PATH": "/usr/bin:/bin:/usr/local/bin"}).stdout
    assert log.strip() == "Task start"
    import inspect

    assert "grep -q '^gitdir: /tmp/.gymhub-git' .git && X=--exclude=./.git" in inspect.getsource(modalhost.save_workspace)


def test_a_browser_workspace_from_start_to_a_verified_submission(board, tmp_path, _env):
    _gym, owner, ann, eve = _setup(board, tmp_path)
    _pin_image(board)
    plain = _modal_host(board, owner, {**MODAL_HOST, "remote_sessions": False, "wake_url": ""}, name="docker-host")
    host = _modal_host(board, owner)
    started = ann.post("/api/env/sessions", json={**TASK, "where": "remote"}, headers=H).json()["session"]
    sid = started["session_id"]
    assert started["state"] == "queued" and started["where"] == "remote" and started["terminal_url"] is None
    assert started["deadline"] == 0  # the clock starts when the workspace is ready
    assert _env == [WAKE]  # the host was woken at once

    assert _lease(plain) is None  # a task host that does not run workspaces never gets one
    job = _lease(host)
    assert job["action"] == "session_start" and job["session_id"] == sid and job["wall_sec"] == 2700
    assert job["idle_sec"] == 300
    _started(host, job)
    view = _view(ann, sid)
    assert view["state"] == "ready" and view["terminal_url"] == "https://t.modal.host/sb-1-secret/"
    assert view["deadline"] - view["started_at"] == 2700
    assert eve.get(f"/api/env/sessions/{sid}", headers=H).status_code == 404  # the link is the team's only

    # Submit: the host saves the workspace; the board stores it and queues the verification.
    reply = ann.post(f"/api/env/sessions/{sid}/submit", headers={**H, "Idempotency-Key": "browser-1"})
    assert reply.status_code == 200, reply.text
    assert reply.json()["session"]["submit_requested_at"] and reply.json()["session"]["state"] == "ready"
    ann.post(f"/api/env/sessions/{sid}/submit", headers={**H, "Idempotency-Key": "browser-1"})  # pressed twice
    save = _lease(host)
    assert save["action"] == "session_snapshot" and save["sandbox_id"] == "sb-1"
    assert _lease(host) is None  # one save, however often Submit was pressed
    assert eve.post(f"/v1/worker/jobs/{save['id']}/workspace", content=b"x").status_code == 401
    upload = host.post(f"/v1/worker/jobs/{save['id']}/workspace", content=_workspace({"ratelimit/limiter.py": b"# fixed\n"}))
    assert upload.status_code == 200, upload.text
    _complete(host, save, {"status": "done", "ok": True, "output": "saved"})
    view = _view(ann, sid)
    assert view["state"] == "submitted" and view["submission_id"] == upload.json()["submission_id"]
    assert view["terminal_url"] is None
    verify = _lease(host)
    assert verify["action"] == "verify_env" and verify["session_id"] == sid
    final = {"status": "done", "ok": True, "output": "", "result": {"status": "passed", "reward": 1, "components": {}}}
    _complete(host, verify, final)
    assert _view(ann, sid)["result"]["status"] == "passed"


def test_a_failed_save_keeps_the_workspace_and_submit_can_be_pressed_again(board, tmp_path):
    _gym, owner, ann, _eve = _setup(board, tmp_path)
    _pin_image(board)
    host = _modal_host(board, owner)
    sid = ann.post("/api/env/sessions", json={**TASK, "where": "remote"}, headers=H).json()["session"]["session_id"]
    _started(host, _lease(host))
    ann.post(f"/api/env/sessions/{sid}/submit", headers={**H, "Idempotency-Key": "k"})
    save = _lease(host)
    _complete(host, save, {"status": "error", "ok": False, "output": "the workspace is 20.0 MiB, over the 16 MiB limit"})
    view = _view(ann, sid)
    assert view["state"] == "ready" and not view["submit_requested_at"] and "16 MiB" in view["submit_error"]
    ann.post(f"/api/env/sessions/{sid}/submit", headers={**H, "Idempotency-Key": "k"})
    again = _lease(host)
    assert again["action"] == "session_snapshot" and again["id"] != save["id"]


def test_give_up_ends_the_sandbox_and_a_start_after_give_up_is_ended_too(board, tmp_path):
    _gym, owner, ann, _eve = _setup(board, tmp_path)
    _pin_image(board)
    host = _modal_host(board, owner)
    # Given up while starting: the host's late report ends the sandbox it made.
    sid = ann.post("/api/env/sessions", json={**TASK, "where": "remote"}, headers=H).json()["session"]["session_id"]
    start = _lease(host)
    assert ann.post(f"/api/env/sessions/{sid}/cancel", headers=H).json()["session"]["state"] == "cancelled"
    _started(host, start, sandbox="sb-late")
    stop = _lease(host)
    assert stop["action"] == "session_stop" and stop["sandbox_id"] == "sb-late"
    _complete(host, stop, {"status": "done", "ok": True})
    # Given up while queued: the start is withdrawn.
    sid = ann.post("/api/env/sessions", json={**TASK, "where": "remote"}, headers=H).json()["session"]["session_id"]
    ann.post(f"/api/env/sessions/{sid}/cancel", headers=H)
    assert _lease(host) is None
    # Given up while working: ended at once.
    sid = ann.post("/api/env/sessions", json={**TASK, "where": "remote"}, headers=H).json()["session"]["session_id"]
    _started(host, _lease(host), sandbox="sb-3")
    ann.post(f"/api/env/sessions/{sid}/cancel", headers=H)
    stop = _lease(host)
    assert stop["action"] == "session_stop" and stop["sandbox_id"] == "sb-3"


def test_idle_wall_clock_and_a_start_nobody_took(board, tmp_path):
    _gym, owner, ann, _eve = _setup(board, tmp_path)
    _pin_image(board)
    host = _modal_host(board, owner)
    store = board.store
    sid = ann.post("/api/env/sessions", json={**TASK, "where": "remote"}, headers=H).json()["session"]["session_id"]
    _started(host, _lease(host))
    # The host saw the sandbox end by itself (nobody connected for 5 minutes).
    other = _modal_host(board, owner, name="other")
    assert other.post(f"/v1/worker/sessions/{sid}/ended", json={"reason": "idle"}).json()["state"] is None  # not its sandbox
    stale = host.post(f"/v1/worker/sessions/{sid}/ended", json={
        "reason": "idle", "usage": {"kind": "session", "seconds": 120, "sandbox_id": "sb-old"}})
    assert stale.json()["state"] is None and store.get("attempt_spend", sid)["receipts"] == {}
    assert host.post(f"/v1/worker/sessions/{sid}/ended", json={"reason": "idle"}).json()["state"] == "expired"
    view = _view(ann, sid)
    assert view["state"] == "expired" and "5 minutes" in view["error"]

    # Past the deadline: expired on the board, and the sandbox is ended.
    sid = ann.post("/api/env/sessions", json={**TASK, "where": "remote"}, headers=H).json()["session"]["session_id"]
    _started(host, _lease(host), sandbox="sb-wall")
    store.set("sessions", sid, {"deadline": 1.0}, merge=True)
    assert _view(ann, sid)["state"] == "expired"
    assert _lease(host)["sandbox_id"] == "sb-wall"

    # Nobody started it in time: failed, not the participant's fault, and the start is withdrawn.
    sid = ann.post("/api/env/sessions", json={**TASK, "where": "remote"}, headers=H).json()["session"]["session_id"]
    store.set("sessions", sid, {"created_at": 1.0}, merge=True)
    view = _view(ann, sid)
    assert view["state"] == "failed" and view["fault"] == "infra"
    assert _lease(host) is None

    # A start the host could not do fails the same way.
    sid = ann.post("/api/env/sessions", json={**TASK, "where": "remote"}, headers=H).json()["session"]["session_id"]
    _complete(host, _lease(host), {"status": "error", "ok": False, "output": "could not start a sandbox"})
    assert _view(ann, sid)["state"] == "failed"


def test_daily_limits(board, tmp_path, monkeypatch):
    _gym, owner, ann, eve = _setup(board, tmp_path)
    _pin_image(board)
    _modal_host(board, owner)
    monkeypatch.setenv("GYMHUB_REMOTE_SESSIONS_PER_DAY", "1")
    monkeypatch.setenv("GYMHUB_REMOTE_SESSIONS_BOARD_PER_DAY", "2")
    sid = ann.post("/api/env/sessions", json={**TASK, "where": "remote"}, headers=H).json()["session"]["session_id"]
    ann.post(f"/api/env/sessions/{sid}/cancel", headers=H)
    second = ann.post("/api/env/sessions", json={**TASK, "where": "remote"}, headers=H)
    assert second.status_code == 429 and "a day" in second.json()["detail"]
    assert ann.post("/api/env/sessions", json=TASK, headers=H).status_code == 200  # your own Docker is not limited
    assert eve.post("/api/env/sessions", json={**TASK, "where": "remote"}, headers=H).status_code == 200
    owner.post("/api/env/sessions", json={**TASK}, headers=H)
    third = owner.post("/api/env/sessions", json={**TASK, "where": "remote"}, headers=H)
    assert third.status_code == 429 and "board" in third.json()["detail"]


def test_a_members_machine_cannot_claim_to_run_workspaces(board, tmp_path):
    import gymhub.board.workers as workers

    _gym, owner, _ann, _eve = _setup(board, tmp_path)
    store = board.store
    _modal_host(board, owner, name="mine")
    (_id, doc), = store.where("runners", "name", "mine")
    assert doc["capabilities"]["wake_url"] == WAKE  # an admin's host keeps both
    member = workers.Worker(id="w_member", name="m", owner_uid="u_ann", owner_email="ann@example.com")
    workers.heartbeat(workers.Heartbeat(capabilities=dict(MODAL_HOST), name="m"), member)
    caps = store.get("runners", "w_member")["capabilities"]
    assert "remote_sessions" not in caps and "wake_url" not in caps and caps["task_host"] is True


# ---- the host side, against a fake modal ---------------------------------------------------------


class _Proc:
    def __init__(self, out="", code=0):
        self.stdout = io.StringIO(out)
        self.code = code

    def wait(self):
        return self.code


class _Box:
    made: list = []
    by_id: dict = {}
    tar_size = 10

    def __init__(self, args, kwargs):
        self.args, self.kwargs, self.files, self.execs, self.terminated, self.exit = args, kwargs, {}, [], False, None
        self.object_id = f"sb-{len(_Box.made) + 1}"
        self.filesystem = types.SimpleNamespace(write_bytes=lambda data, path: self.files.__setitem__(path, bytes(data)),
                                                read_bytes=lambda path: self.files[path])

    @classmethod
    def create(cls, *args, **kwargs):
        box = cls(args, kwargs)
        cls.made.append(box)
        cls.by_id[box.object_id] = box
        return box

    @classmethod
    def from_id(cls, sandbox_id):
        return cls.by_id[sandbox_id]

    def exec(self, *args, **kwargs):
        self.execs.append(args)
        self.last_kwargs = kwargs
        if args[:2] == ("sh", "-c") and "tar" in args[2]:
            self.files["/tmp/.gymhub-workspace.tar"] = _workspace({"a.py": b"x"})
            return _Proc(f"{_Box.tar_size}\n")
        return _Proc()

    def tunnels(self, timeout=None):
        return {modalhost.PORT: types.SimpleNamespace(url="https://abc.modal.host")}

    def poll(self):
        return self.exit

    def terminate(self):
        self.terminated, self.exit = True, 0


class _Route:
    @staticmethod
    def any():
        return types.SimpleNamespace(block=lambda: "block-everything")


@pytest.fixture()
def fake_modal(monkeypatch, tmp_path):
    module = types.SimpleNamespace(
        App=types.SimpleNamespace(lookup=lambda name, create_if_missing=False: ("app", name)),
        Image=types.SimpleNamespace(from_registry=lambda ref: ("image", ref)),
        Sandbox=_Box, OutboundRoute=_Route, OutboundPolicy=lambda routes: ("policy", tuple(routes)),
    )
    monkeypatch.setitem(sys.modules, "modal", module)
    _Box.made, _Box.by_id, _Box.tar_size = [], {}, 10
    ttyd = tmp_path / "ttyd"
    ttyd.write_bytes(b"\x7fELF ttyd")
    monkeypatch.setenv("GYMHUB_TTYD", str(ttyd))
    monkeypatch.setattr(modalhost, "_wait_http", lambda url, seconds=20: None)
    return module


def _gyms(tmp_path):
    import json

    problem = tmp_path / "gyms" / "terminal" / "problems" / "t"
    (problem / "task" / "tests").mkdir(parents=True)
    (problem / "task" / "task.toml").write_text('schema_version = "1.4"\n[environment]\nworkdir = "/app"\ncpus = 2\n'
                                                 'memory_mb = 2048\n[verifier]\ntimeout_sec = 30.0\n')
    (problem / "problem.json").write_text(json.dumps({"kind": "env", "env": {"image": IMAGE}}))
    return tmp_path / "gyms"


class _Backend:
    def __init__(self, jobs=()):
        self.jobs, self.completed, self.beats, self.uploads, self.ended = list(jobs), {}, [], {}, []

    def heartbeat(self, info):
        self.beats.append(info)

    def lease(self, gyms):
        return self.jobs.pop(0) if self.jobs else None

    def update(self, job_id, output):
        return False

    def complete(self, job_id, final):
        self.completed[job_id] = final

    def upload_workspace(self, job, data):
        self.uploads[job["id"]] = data
        return {"submission_id": "sub_1"}

    def session_ended(self, session_id, reason, usage=None):
        self.ended.append((session_id, reason))


def test_a_workspace_sandbox_is_locked_down_and_bounded(fake_modal, tmp_path):
    live = {}
    job = {"id": "sst_1", "action": "session_start", "gym": "terminal", "slug": "t", "session_id": "ses_1",
           "wall_sec": 2700, "idle_sec": 300}
    final = modalhost.session_job(job, _Backend(), _gyms(tmp_path), live)
    assert final["status"] == "done", final
    (box,) = _Box.made
    kwargs = box.kwargs
    assert kwargs["outbound_policy"] == ("policy", ("block-everything",))  # no outbound network at all
    assert "block_network" not in kwargs and kwargs["encrypted_ports"] == [modalhost.PORT]
    assert kwargs["timeout"] == 2700 + modalhost.GRACE_S and kwargs["idle_timeout"] == 300
    assert kwargs["cpu"] == (2.0, 2.0) and kwargs["memory"] == (2048, 2048) and not {"secrets", "volumes", "gpu"} & set(kwargs)
    assert "trap 'exit 0' TERM" in box.args[2]  # terminate frees it at once
    run = box.files["/opt/gymhub/run.sh"].decode()
    url = final["session"]["terminal_url"]
    secret = url.rstrip("/").rsplit("/", 1)[1]
    assert url.startswith("https://abc.modal.host/") and len(secret) >= 22 and f"-b /{secret}" in run
    assert "-W" in run and "-w /app" in run and box.files["/opt/gymhub/ttyd"] == b"\x7fELF ttyd"
    assert live["ses_1"]["sandbox_id"] == box.object_id


@pytest.mark.parametrize("action", [remote.STOP, remote.SNAPSHOT])
@pytest.mark.parametrize("failure", ["unreachable", "still_running"])
def test_unconfirmed_stop_keeps_the_workspace_for_retry(fake_modal, tmp_path, monkeypatch, action, failure):
    gyms, live, backend = _gyms(tmp_path), {}, _Backend()
    job = {"id": "job", "session_id": "ses_1", "gym": "terminal", "slug": "t"}
    modalhost.session_job({**job, "action": remote.START}, backend, gyms, live)
    box, = _Box.made

    def terminate():
        if failure == "unreachable":
            raise TimeoutError("provider details")

    with monkeypatch.context() as patch:
        patch.setattr(box, "terminate", terminate)
        final = modalhost.session_job({**job, "action": action, "sandbox_id": box.object_id}, backend, gyms, live)
        assert "usage" not in final and "provider details" not in final["output"]
        if action == remote.STOP:
            assert final["status"] == "error" and not final["ok"]
        else:
            assert final["ok"] and backend.uploads["job"]  # the submission already succeeded
        assert "ses_1" in live and not modalhost.owns(live, box.object_id)
        modalhost.watch(backend, live)
        assert not backend.ended and not box.terminated

    reports = []
    backend.session_ended = lambda sid, reason, usage: reports.append((sid, reason, usage))
    modalhost.watch(backend, live)
    modalhost.watch(backend, live)
    assert box.terminated and not live
    (sid, reason, usage), = reports
    assert (sid, reason, usage["sandbox_id"]) == ("ses_1", "exited", box.object_id)


def test_provider_poll_failure_cannot_expire_a_workspace(fake_modal, monkeypatch):
    box = _Box.create("sh")
    live = {"ses_1": {"sandbox_id": box.object_id, "started": 10, "wall": 999}}
    backend = _Backend()

    def unavailable():
        raise TimeoutError("provider details")

    monkeypatch.setattr(box, "poll", unavailable)
    modalhost.watch(backend, live)
    assert not backend.ended and "ses_1" in live


def test_late_stop_cannot_charge_or_remove_another_workspace(fake_modal, tmp_path):
    old, new = _Box.create("sh"), _Box.create("sh")
    live = {"ses_1::bot": {"sandbox_id": new.object_id, "started": 1, "wall": 300}}
    job = {"session_id": "ses_1", "member_id": "bot", "action": remote.STOP, "sandbox_id": old.object_id}
    final = modalhost.session_job(job, _Backend(), tmp_path, live)
    assert old.terminated and final["ok"] and "usage" not in final
    assert modalhost.owns(live, new.object_id) and not new.terminated


def test_retry_keeps_first_observed_end_and_preserves_replacement(fake_modal, monkeypatch):
    old = _Box.create("sh")
    old.exit = 0
    new = _Box.create("sh")
    live = {"ses_1": {"sandbox_id": old.object_id, "started": 10, "wall": 100}}
    reports = []

    def report(sid, reason, usage):
        reports.append((reason, usage))
        if len(reports) == 1:
            raise TimeoutError
        live[sid] = {"sandbox_id": new.object_id, "started": 180, "wall": 100}

    backend = types.SimpleNamespace(session_ended=report)
    monkeypatch.setattr(modalhost.time, "time", lambda: 20)
    modalhost.watch(backend, live)
    monkeypatch.setattr(modalhost.time, "time", lambda: 200)
    modalhost.watch(backend, live)
    assert reports[0] == reports[1]
    assert reports[0][1]["seconds"] == 10
    assert live["ses_1"]["sandbox_id"] == new.object_id


@pytest.mark.parametrize("ack", ["accepted", "lost", "lease_expired"])
def test_stop_cost_survives_an_unacknowledged_completion(fake_modal, tmp_path, ack):
    from gymhub.runner.backends import ApiBackend

    box = _Box.create("sh")
    live = {"ses_1": {"sandbox_id": box.object_id, "started": modalhost.time.time(), "wall": 100}}
    backend = _Backend([{"action": remote.STOP, "session_id": "ses_1", "sandbox_id": box.object_id, "id": "stop"}])
    api = ApiBackend("https://board.invalid", "test")
    receipts = []

    def respond(path, body):
        receipts.append(body["final"]["usage"])
        if ack == "lost":
            raise RuntimeError("no reply")
        if ack == "lease_expired":
            raise RuntimeError("HTTP 409")
        return {"ok": True}

    api._call = respond
    backend.complete = api.complete
    backend.session_ended = lambda sid, reason, usage: receipts.append(usage)
    job = backend.jobs[0]
    final = modalhost.session_job(job, backend, tmp_path, live)
    if ack == "lost":
        with pytest.raises(RuntimeError, match="no reply"):
            modalhost._complete(backend, job, final, live)
    else:
        modalhost._complete(backend, job, final, live)
    modalhost.watch(backend, live)
    assert not live and box.terminated
    assert len(receipts) == (1 if ack == "accepted" else 2)
    assert receipts[0] == receipts[-1]


def test_unreachable_overdue_workspace_does_not_keep_drain_alive(fake_modal, monkeypatch, tmp_path):
    backend = _Backend()
    live = {"ses_1": {"sandbox_id": "sb-missing", "started": 1, "wall": 60, "stop_pending": True}}
    ticks = iter(range(50))
    monkeypatch.setattr(modalhost.time, "monotonic", lambda: next(ticks))
    monkeypatch.setattr(modalhost.time, "sleep", lambda s: None)
    modalhost.serve(backend, _gyms(tmp_path), idle_s=5, live=live, log=lambda *_: None)
    assert "ses_1" in live and "ended_at" not in live["ses_1"] and not backend.ended


def test_save_uploads_then_ends_the_sandbox_and_too_big_keeps_it(fake_modal, tmp_path):
    gyms, live, backend = _gyms(tmp_path), {}, _Backend()
    start = {"id": "sst_1", "action": "session_start", "gym": "terminal", "slug": "t", "session_id": "ses_1"}
    sandbox = modalhost.session_job(start, backend, gyms, live)["session"]["sandbox_id"]
    save = {"id": "snp_1", "action": "session_snapshot", "gym": "terminal", "slug": "t", "session_id": "ses_1",
            "sandbox_id": sandbox}
    _Box.tar_size = service.MAX_SNAPSHOT_UPLOAD + 1
    final = modalhost.session_job(save, backend, gyms, live)
    assert final["status"] == "error" and "over the 16 MiB limit" in final["output"]
    assert not _Box.by_id[sandbox].terminated and "snp_1" not in backend.uploads
    _Box.tar_size = 10
    assert modalhost.session_job(save, backend, gyms, live)["status"] == "done"
    assert backend.uploads["snp_1"] and _Box.by_id[sandbox].terminated
    assert not modalhost.owns(live, sandbox)
    modalhost._acknowledge(live, "ses_1", sandbox)
    assert "ses_1" not in live


def test_a_failed_start_never_leaves_a_sandbox_running(fake_modal, tmp_path, monkeypatch):
    def down(url, seconds=20):
        raise modalhost.ModalError("the terminal did not answer")

    monkeypatch.setattr(modalhost, "_wait_http", down)
    job = {"id": "sst_1", "action": "session_start", "gym": "terminal", "slug": "t", "session_id": "ses_1"}
    final = modalhost.session_job(job, _Backend(), _gyms(tmp_path), {})
    assert final["status"] == "error" and _Box.made[0].terminated


def test_serve_reports_workspaces_that_ended_and_runs_jobs_side_by_side(fake_modal, tmp_path, monkeypatch):
    monkeypatch.setattr(modalhost.time, "sleep", lambda s: None)
    gyms = _gyms(tmp_path)
    jobs = [{"id": f"sst_{n}", "action": "session_start", "gym": "terminal", "slug": "t", "session_id": f"ses_{n}",
             "wall_sec": 2700} for n in (1, 2)]
    backend = _Backend(jobs)
    live = {}
    assert modalhost.serve(backend, gyms, idle_s=0.05, log=lambda *_: None, live=live, wake_url=WAKE) == 2
    caps = backend.beats[0]["capabilities"]
    assert caps["remote_sessions"] is True and caps["wake_url"] == WAKE
    assert set(live) == {"ses_1", "ses_2"}
    _Box.by_id[live["ses_1"]["sandbox_id"]].exit = 0  # Modal's idle_timeout ended it
    modalhost.watch(backend, live, log=lambda *_: None)
    assert backend.ended == [("ses_1", "idle")] and set(live) == {"ses_2"}


def test_without_ttyd_the_host_only_verifies(fake_modal, tmp_path, monkeypatch):
    monkeypatch.setenv("GYMHUB_TTYD", str(tmp_path / "missing"))
    backend = _Backend([{"id": "sst_1", "action": "session_start", "gym": "terminal", "slug": "t", "session_id": "s"}])
    modalhost.serve(backend, _gyms(tmp_path), idle_s=0.05, log=lambda *_: None)
    assert "remote_sessions" not in backend.beats[0]["capabilities"]
    assert backend.completed["sst_1"]["status"] == "error" and not _Box.made


def test_the_host_stays_while_a_workspace_is_open_then_exits(fake_modal, tmp_path, monkeypatch):
    monkeypatch.setattr(modalhost.time, "sleep", lambda s: None)
    clock = {"t": 0.0}
    monkeypatch.setattr(modalhost.time, "monotonic", lambda: clock.__setitem__("t", clock["t"] + 1) or clock["t"])
    backend = _Backend()
    box = _Box.create("sh")
    live = {"ses_1": {"sandbox_id": box.object_id, "started": modalhost.time.time(), "wall": 2700}}
    beats = []

    def lease(gyms):
        beats.append(1)
        if len(beats) == 200:  # Modal's idle_timeout ends the workspace after a while
            box.exit = 0
        return None

    backend.lease = lease
    modalhost.serve(backend, _gyms(tmp_path), idle_s=5, log=lambda *_: None, live=live)
    assert len(beats) > 200  # did not leave while the workspace was open
    assert backend.ended == [("ses_1", "idle")] and not live


def test_a_wakeable_host_has_no_schedule_and_stays_available_between_wakes(board, tmp_path):
    # Yury (2026-12-07): the Modal host runs only when woken. Its last heartbeat may be days old.
    from pathlib import Path

    source = (Path(__file__).resolve().parents[1] / "deploy" / "modal" / "taskhost.py").read_text()
    assert "schedule=" not in source and "Period(" not in source and "Cron(" not in source
    _gym, owner, _ann, _eve = _setup(board, tmp_path)
    _modal_host(board, owner)
    store = board.store
    (worker_id, _doc), = store.where("runners", "name", "modal")
    store.set("runners", worker_id, {"heartbeat_at": remote.now() - 5 * 24 * 3600}, merge=True)
    remote._hosts.clear()
    assert remote.available(store)
    store.set("runners", worker_id, {"heartbeat_at": remote.now() - 31 * 24 * 3600}, merge=True)
    remote._hosts.clear()
    assert not remote.available(store)  # a registration nobody has woken for a month


def test_a_session_still_waiting_for_the_host_wakes_it_again_and_admins_can_wake_it(board, tmp_path, _env, monkeypatch):
    _gym, owner, ann, _eve = _setup(board, tmp_path)
    _pin_image(board)
    _modal_host(board, owner)
    remote._nudged[0] = 0.0
    session = ann.post("/api/env/sessions", json={**TASK, "where": "remote"}, headers=H).json()["session"]
    assert _env == [WAKE]  # the start woke it
    _view(ann, session["session_id"])
    assert _env == [WAKE]  # just started: no second ping
    later = remote.now() + 25
    monkeypatch.setattr(service, "now", lambda: later)
    _view(ann, session["session_id"])
    assert _env == [WAKE, WAKE]  # still queued after 20 s: the wake may have been lost
    _view(ann, session["session_id"])
    assert _env == [WAKE, WAKE]  # at most once per NUDGE_SEC per instance
    assert ann.post("/api/env/admin/wake", headers=H).status_code == 403
    assert owner.post("/api/env/admin/wake", headers=H).json() == {"hosts": 1}
    assert _env == [WAKE, WAKE, WAKE]


def test_daily_verification_cap(board, tmp_path, monkeypatch):
    _gym, _owner, ann, _eve = _setup(board, tmp_path)
    monkeypatch.setenv("GYMHUB_VERIFICATIONS_PER_DAY", "1")
    first = ann.post("/api/env/sessions", json=TASK, headers=H).json()["session"]["session_id"]
    ok = ann.post(f"/api/env/sessions/{first}/submit", content=_workspace({"a": b"x"}),
                  headers={**H, "Idempotency-Key": "a", "Content-Type": "application/x-tar"})
    assert ok.status_code == 200
    second = ann.post("/api/env/sessions", json=TASK, headers=H).json()["session"]["session_id"]
    capped = ann.post(f"/api/env/sessions/{second}/submit", content=_workspace({"a": b"y"}),
                      headers={**H, "Idempotency-Key": "b", "Content-Type": "application/x-tar"})
    assert capped.status_code == 429 and "a day" in capped.json()["detail"]
    assert _view(ann, second)["state"] == "ready"  # still open: nothing was taken from the attempt


# ---- the daily Modal estimate and fuse (gymhub/envtasks/spend.py) ---------------------------------


def test_modal_spend_is_estimated_per_day_and_pauses_new_workspaces(board, tmp_path, monkeypatch):
    from gymhub.envtasks import spend

    _gym, owner, ann, _eve = _setup(board, tmp_path)
    _pin_image(board)
    host = _modal_host(board, owner)
    # One hour of a 1-core, 1 GiB sandbox at the sandbox rates: about 17 cents.
    hour = spend.price({"kind": "session", "seconds": 3600, "cpu": 1, "memory_mb": 1024})
    assert 0.16 < hour < 0.17
    for bad in ({"kind": "session"}, {"kind": "x", "seconds": 1}, {"kind": "verify", "seconds": -1},
                {"kind": "verify", "seconds": float("nan")}, {"kind": "verify", "seconds": 1, "cpu": 1000}, "nope"):
        assert spend.charge(board.store, bad) == 0.0

    # A workspace's usage comes with the job that ended it; a verification's with its verdict.
    sid = ann.post("/api/env/sessions", json={**TASK, "where": "remote"}, headers=H).json()["session"]["session_id"]
    _started(host, _lease(host), sandbox="sb-9")
    ann.post(f"/api/env/sessions/{sid}/cancel", headers=H)
    stop = _lease(host)
    _complete(host, stop, {"status": "done", "ok": True, "usage": {"kind": "session", "seconds": 1800, "cpu": 1, "memory_mb": 1024}})
    today = board.store.get("modal_spend", spend.day())
    assert abs(today["usd"] - hour / 2) < 1e-6 and today["by_kind"]["session"]["count"] == 1
    assert today["by_task"] == {"systems/fix_rate_limiter": pytest.approx(hour / 2)}
    # A workspace that ended by itself is charged through its "ended" report.
    sid = ann.post("/api/env/sessions", json={**TASK, "where": "remote"}, headers=H).json()["session"]["session_id"]
    _started(host, _lease(host), sandbox="sb-10")
    host.post(f"/v1/worker/sessions/{sid}/ended", json={"reason": "idle", "usage": {"kind": "session", "seconds": 600}})
    assert board.store.get("modal_spend", spend.day())["by_kind"]["session"]["count"] == 2

    # At the day's limit, new browser workspaces wait for tomorrow; your own Docker does not.
    monkeypatch.setenv("GYMHUB_DAILY_MODAL_USD", "0.05")
    refused = ann.post("/api/env/sessions", json={**TASK, "where": "remote"}, headers=H)
    assert refused.status_code == 429 and "spending limit" in refused.json()["detail"]
    assert ann.post("/api/env/sessions", json=TASK, headers=H).status_code == 200
    monkeypatch.setenv("GYMHUB_DAILY_MODAL_USD", "0")  # no limit
    assert spend.over_limit(board.store) == ""

    # Admins see the pilot report; members don't.
    assert ann.get("/api/env/admin/pilot", headers=H).status_code == 403
    report = owner.get("/api/env/admin/pilot", headers=H).json()
    (row,) = [r for r in report["tasks"] if r["task"] == "systems/fix_rate_limiter"]
    assert row["starts"] == 3 and row["remote"] == 2 and row["people"] == 1 and row["modal_usd_14d"] > 0
    assert row["start_wait_s_median"] is not None
    assert report["spent_today_usd"] > 0 and len(report["spend"]) == 14


def test_the_host_reports_each_sandbox_once(fake_modal, tmp_path):
    gyms, live, backend = _gyms(tmp_path), {}, _Backend()
    start = {"id": "sst_1", "action": "session_start", "gym": "terminal", "slug": "t", "session_id": "ses_1"}
    sandbox = modalhost.session_job(start, backend, gyms, live)["session"]["sandbox_id"]
    stop = {"id": "stp_1", "action": "session_stop", "gym": "terminal", "slug": "t", "session_id": "ses_1", "sandbox_id": sandbox}
    usage = modalhost.session_job(stop, backend, gyms, live)["usage"]
    assert usage["kind"] == "session" and usage["seconds"] >= 0 and usage["cpu"] > 0
    assert modalhost.session_job(stop, backend, gyms, live)["usage"] == usage  # not acknowledged yet
    modalhost._acknowledge(live, "ses_1", sandbox)
    assert "usage" not in modalhost.session_job(stop, backend, gyms, live)


def test_only_https_links_to_modal_are_pinged_whatever_their_path():
    assert remote._modal_link("https://ws--app-wake.modal.run?k=s") and remote._modal_link("https://ws--app-wake.modal.run/?k=s")
    for bad in ("http://ws--app-wake.modal.run?k=s", "https://modal.run.evil.example/?k=s", "https://evil.example/.modal.run/?k=s",
                "https://user@ws--app-wake.modal.run?k=s", "https://169.254.169.254/latest", "file:///etc/passwd", ""):
        assert not remote._modal_link(bad), bad


def test_one_attempt_takes_one_slot_and_admins_have_no_daily_limit(tmp_path, monkeypatch):
    from gymhub.store import SqliteStore

    store = SqliteStore(str(tmp_path / "s.db"))
    store.set("users", "u_admin", {"email": "a@example.com", "role": "admin", "status": "active"})
    store.set("users", "u_ann", {"email": "ann@example.com", "role": "member", "status": "active"})
    monkeypatch.setenv("GYMHUB_REMOTE_SESSIONS_PER_DAY", "2")
    monkeypatch.setenv("GYMHUB_REMOTE_SESSIONS_BOARD_PER_DAY", "100")
    # A team attempt: the session, then each member's and agent's workspace (and restarts) under it.
    for _ in range(5):
        assert remote.take_slot(store, "u_ann", attempt="s_one") == ""
    assert remote.take_slot(store, "u_ann", attempt="s_two") == ""
    assert "a day" in remote.take_slot(store, "u_ann", attempt="s_three")
    for n in range(20):
        assert remote.take_slot(store, "u_admin", attempt=f"s_{n}") == ""
    monkeypatch.setenv("GYMHUB_REMOTE_SESSIONS_BOARD_PER_DAY", "22")
    assert "board" in remote.take_slot(store, "u_admin", attempt="s_more")  # the board's limit holds for admins


def test_the_compute_page_shows_the_modal_host_as_on_demand_without_its_links(board, tmp_path):
    _gym, owner, _ann, _eve = _setup(board, tmp_path)
    _modal_host(board, owner, {**MODAL_HOST, "tool_url": "https://x.modal.run?k=secret"})
    row = next(w for w in owner.get("/api/my/workers", headers=H).json()["workers"] if w["name"] == "modal")
    caps = row["capabilities"]
    assert caps["on_demand"] is True and caps["task_host"] is True  # the page says "on demand", not offline
    assert "wake_url" not in caps and "tool_url" not in caps  # links carry the host's key


def test_remote_host_discovery_never_reuses_another_stores_links(tmp_path, monkeypatch, _env):
    from gymhub.store import SqliteStore

    first = SqliteStore(str(tmp_path / "first.db"))
    second = SqliteStore(str(tmp_path / "second.db"))
    one = {"heartbeat_at": remote.now(), "capabilities": MODAL_HOST}
    first.set("runners", "one", one)
    assert remote.available(first)
    assert not remote.available(second)
    remote.wake_hosts(second)
    assert _env == []
    with pytest.raises(remote.ToolError, match="No task host"):
        remote.tool_call(second, "sandbox", "read", {"path": "/app/file"})

    # Switching stores in either direction invalidates the one-entry cache.
    remote.wake_hosts(first)
    assert _env == [WAKE]
    second.set("runners", "two", {"heartbeat_at": remote.now(), "capabilities": {
        **MODAL_HOST, "wake_url": "https://unit-two.modal.run?k=fake",
        "tool_url": "https://unit-two.modal.run?k=fake"}})
    calls = []
    monkeypatch.setattr(remote, "_post_json", lambda url, body, timeout: calls.append(url) or {"ok": True})
    assert remote.tool_call(second, "sandbox", "read", {"path": "/app/file"}) == {"ok": True}
    assert calls == ["https://unit-two.modal.run?k=fake"]


def test_remote_host_discovery_reuses_same_store_until_ttl(tmp_path, monkeypatch):
    from gymhub.store import SqliteStore

    store = SqliteStore(str(tmp_path / "cache.db"))
    stamp = [100.0]
    monkeypatch.setattr(remote.time, "time", lambda: stamp[0])
    assert remote.hosts(store) == []
    store.set("runners", "one", {"heartbeat_at": 100, "capabilities": MODAL_HOST})
    assert remote.hosts(store) == []
    stamp[0] = 131
    assert len(remote.hosts(store)) == 1


def test_an_amd64_only_task_runs_and_verifies_only_on_an_amd64_host(board, tmp_path, _env):
    """problem.json env.requires.arch reaches every job of the session: the workspace start, the save and
    the verification. An arm64 host is never given any of them."""
    _gym, owner, ann, _eve = _setup(board, tmp_path)
    _pin_image(board)
    pointer = board.store.get("env_tasks", "systems__fix_rate_limiter")
    version = board.store.get("task_versions", pointer["version"])
    board.store.set("task_versions", pointer["version"], {"requires": {**version.get("requires", {}), "arch": "amd64"}}, merge=True)
    arm = _modal_host(board, owner, {**MODAL_HOST, "arch": "aarch64"}, name="arm-host")
    sid = ann.post("/api/env/sessions", json={**TASK, "where": "remote"}, headers=H).json()["session"]["session_id"]
    assert _lease(arm) is None
    host = _modal_host(board, owner)
    start = _lease(host)
    assert start["action"] == "session_start" and start["requires"]["arch"] == "amd64"
    _started(host, start)
    ann.post(f"/api/env/sessions/{sid}/submit", headers={**H, "Idempotency-Key": "arch-1"})
    assert _lease(arm) is None
    save = _lease(host)
    host.post(f"/v1/worker/jobs/{save['id']}/workspace", content=_workspace({"ratelimit/limiter.py": b"# fixed\n"}))
    _complete(host, save, {"status": "done", "ok": True, "output": "saved"})
    assert _lease(arm) is None
    verify = _lease(host)
    assert verify["action"] == "verify_env" and verify["requires"]["arch"] == "amd64"


def test_limits_are_frozen_before_the_first_host_lease(board, tmp_path, monkeypatch):
    from gymhub.envtasks import budget
    from tests.test_envtasks_rosters import _team

    _gym, owner, ann, _eve = _setup(board, tmp_path)
    _pin_image(board)
    host = _modal_host(board, owner)
    entrant = _team(ann, agents=["a", "b", "c", "d", "e", "f", "g"])
    default = dict(budget.DEFAULT)
    terms = {"agent_minutes": 1, "usd": 0.01, "merge_checks": 2}
    monkeypatch.setattr(budget, "DEFAULT", terms)
    response = ann.post("/api/env/sessions", headers=H,
                        json={**TASK, "where": "remote", "entrant_id": entrant["entrant_id"]})
    assert response.is_success, response.text
    sid = response.json()["session"]["session_id"]
    queued = board.store.get("sessions", sid)
    assert queued["attempt_budget"] == terms
    job = _lease(host)
    assert job["wall_sec"] == queued["budget"]["wall_sec"] == 8  # floor(60 / 7)
    monkeypatch.setattr(budget, "DEFAULT", default)
    _started(host, job)
    session = board.store.get("sessions", sid)
    assert session["deadline"] - session["started_at"] == 8
    assert budget.of_session(board.store, session) == terms
    usage = budget.summary(board.store, session, 8000, None)
    assert usage["cost_usd"] is None and usage["over"] == []
    assert budget.summary(board.store, session, 9000, None)["over"] == ["agent_minutes"]
    # Old weekly attempts without a snapshot still read their week's budget.
    board.store.set("competitions", "week-2026-W50", {"budget": {"usd": 3}})
    assert budget.of_session(board.store, {"competition_id": "week-2026-W50"}) == {**default, "usd": 3.0}


def test_old_cancel_and_timeout_snapshots_cannot_lose_a_worker_start(board, tmp_path):
    _gym, owner, ann, _eve = _setup(board, tmp_path)
    _pin_image(board)
    host = _modal_host(board, owner)
    sid = ann.post("/api/env/sessions", json={**TASK, "where": "remote"}, headers=H).json()["session"]["session_id"]
    queued = board.store.get("sessions", sid)
    job = _lease(host)
    _started(host, job, "sb-live")
    remote.job_done(board.store, job, {"status": "done", "session": {"sandbox_id": "sb-live", "terminal_url": "https://test"}})
    assert _lease(host) is None
    assert service.refresh(board.store, {**queued, "created_at": 1})["state"] == "ready"
    for _ in range(2):
        assert service.cancel(board.store, queued)["state"] == "cancelled"
    stop = _lease(host)
    assert stop["action"] == remote.STOP and stop["sandbox_id"] == "sb-live"
    _complete(host, stop, {"status": "done", "ok": True})
    assert _lease(host) is None


def test_cancel_between_start_read_and_commit_wins(board, tmp_path, monkeypatch):
    _gym, owner, ann, _eve = _setup(board, tmp_path)
    _pin_image(board)
    host = _modal_host(board, owner)
    store = board.store
    sid = ann.post("/api/env/sessions", json={**TASK, "where": "remote"}, headers=H).json()["session"]["session_id"]
    job = _lease(host)
    transact = store.transact

    def racing(collection, key, update):
        if collection == "sessions" and key == sid:
            monkeypatch.setattr(store, "transact", transact)
            service.cancel(store, store.get(collection, key))
        return transact(collection, key, update)

    monkeypatch.setattr(store, "transact", racing)
    remote.job_done(store, job, {"status": "done", "session": {"sandbox_id": "sb-late", "terminal_url": "https://test"}})
    assert store.get("sessions", sid)["state"] == "cancelled"
    stop = _lease(host)
    assert stop["action"] == remote.STOP and stop["sandbox_id"] == "sb-late"


def test_late_member_retries_are_fenced_and_cancel_with_their_attempt(board, tmp_path, monkeypatch):
    from gymhub.envtasks import teamwork

    _gym, owner, ann, _eve = _setup(board, tmp_path)
    _pin_image(board)
    host = _modal_host(board, owner)
    store = board.store
    sid = ann.post("/api/env/sessions", json={**TASK, "where": "remote"}, headers=H).json()["session"]["session_id"]
    _started(host, _lease(host), "sb-main")
    store.set("sessions", sid, {"team": {"roles": {"bot": ["worker"]}, "workspaces": {
        "bot": {"state": "ended", "starts": 1}}}}, merge=True)
    session = store.get("sessions", sid)
    monkeypatch.setattr(teamwork, "now", lambda: session["deadline"] - 0.8)
    with pytest.raises(teamwork.TeamError, match="No time"):
        teamwork.start_workspace(store, session, "bot", session["uid"], agent=True)
    monkeypatch.setattr(teamwork, "now", lambda: session["deadline"] - 9.5)
    teamwork.start_workspace(store, session, "bot", session["uid"], agent=True)
    job_id = remote._job_id("sst", sid, "bot") + "_2"
    job = store.get("jobs", job_id)
    assert job["wall_sec"] == 9
    remote.job_done(store, {**job, "start": 1}, {"status": "done", "session": {
        "sandbox_id": "sb-obsolete", "terminal_url": "https://test"}})
    assert store.get("sessions", sid)["team"]["workspaces"]["bot"]["state"] == "queued"
    service.cancel(store, session)
    assert store.get("jobs", job_id)["status"] == "cancelled"
    assert {_lease(host)["sandbox_id"], _lease(host)["sandbox_id"]} == {"sb-main", "sb-obsolete"}


def test_lost_workspace_lease_cannot_reuse_the_same_dollars(board, tmp_path, _env):
    from gymhub import jobqueue
    from gymhub.envtasks import spend

    _, owner, ann, _ = _setup(board, tmp_path)
    _pin_image(board)
    host = _modal_host(board, owner)
    sid = ann.post("/api/env/sessions", json={**TASK, "where": "remote"}, headers=H).json()["session"]["session_id"]
    first = _lease(host)
    meter = board.store.get("attempt_spend", sid)
    held = meter["holds"]["lease_" + first["lease_id"]]
    assert held >= spend.price(first["modal_bounds"]) * spend.NANO - 0.00001
    session = board.store.get("sessions", sid)
    session["attempt_budget"]["usd"] = (held * 2 - 1) / spend.NANO
    board.store.set("sessions", sid, session)
    board.store.set("jobs", first["id"], {"lease_expires_at": 1}, merge=True)
    jobqueue.sweep(board.store)
    assert _lease(host) is None
    job = board.store.get("jobs", first["id"])
    assert job["status"] == "error" and "attempt budget" in job["output"]
    assert board.store.get("attempt_spend", sid) == meter
    assert board.store.get("sessions", sid)["state"] == "failed"
