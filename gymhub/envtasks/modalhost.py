"""Verify environment-task snapshots in Modal Sandboxes (M2 step 1, docs/design/stateful-tasks/m2-modal.md).

A task host that needs no Docker and no machine of ours: `serve` leases verify_env jobs from the board's
worker API like any task host (lease fencing, "first finished result stands" and results all unchanged),
and `verify` runs each one in a fresh Modal sandbox started from the task's pinned image:

  - no network at all (`block_network=True`), no secrets, no volumes, gVisor (Modal's default runtime)
  - the snapshot and the tests are written in only after the sandbox starts; tests as root's files
  - the main process exits on SIGTERM, so `terminate` frees the sandbox in under a second instead of
    after Modal's 30 s grace period (measured 7 Dec 2026)
  - hard sandbox timeout = the task's verifier timeout + 30 s, so nothing outlives a lost host
  - terminated in `finally`, as soon as the check returns: a failing check costs seconds, not minutes

Same contract as docker.verify: {"status": passed|failed|verifier_error, "reward", "components",
"verify_ms", "log", "error"}; ModalError is an infrastructure failure (never scored).

    GYMHUB_TASK_HOST=modal      taskhost.verify_job verifies here instead of in Docker
    MODAL_TOKEN_ID/SECRET       Modal's own credentials (in the Modal function: the workspace's)
    GYMHUB_MODAL_APP            the Modal app sandboxes belong to (default gymhub-taskhost)

    serve(ApiBackend(api, token), gyms_dir)   lease and verify until idle (deploy/modal/taskhost.py)

Browser workspaces (M2 step 2, gymhub/envtasks/remote.py): with a ttyd binary at GYMHUB_TTYD the host
also says `remote_sessions` and runs session_start / session_snapshot / session_sync / session_stop jobs:

  - a sandbox from the task's pinned image whose main process is ttyd (a terminal over a websocket),
    served through a Modal tunnel (TLS) under a 128-bit secret path: the link is the key
  - no outbound network (an outbound policy that blocks every route: block_network refuses open ports)
  - hard `timeout` = the task's wall clock + GRACE_S, and `idle_timeout` = remote.IDLE_SEC: Modal ends
    it when no terminal has been connected (no TCP connection over the tunnel) for 5 minutes
  - Submit tars the workdir and uploads it (the board verifies it in a fresh sandbox, as above),
    then the host requests a stop, just as it does on Give up. Unconfirmed stops are retried.
  - the host stays up while a workspace it started is open (`live`), and tells the board when one ends

Team tasks (RFC 002): jobs with `member_id` are a team member's own workspace. `live` keys them
"<session id>::<member id>" (live_key); a member's start writes the team's main into the workdir
(fetched like a snapshot) before the terminal opens; a member's save uploads the workspace for the
merge queue and leaves it running; a member's stop ends only that sandbox. Each sandbox's usage goes out
with its sandbox ID after confirmed exit. The board deduplicates stop, save and watcher reports.
"""

from __future__ import annotations

import os
import re
import secrets
import shlex
import threading
import time
from pathlib import Path

from . import staging_limits

from gymhub.envtasks import modalgpu

MAIN = ("sh", "-c", "trap 'exit 0' TERM; while :; do sleep 1; done")  # PID 1 that exits on SIGTERM
GRACE_S = 30
MAX_FILE = 1_000_000
CAPABILITIES = {"gpus": [], "tools": [], "arch": "x86_64", "bundles": False, "sandbox": False, "task_host": True,
                "task_runtime": "modal"}


PORT = 7681  # ttyd
WORKERS = 4  # jobs at once on one host (a verification takes seconds; a start about one)
# Waits for the host to copy ttyd in, then becomes it; exits at once on SIGTERM either way.
SESSION_MAIN = ("sh", "-c", "trap 'exit 0' TERM; while [ ! -f /opt/gymhub/go ]; do sleep 0.1; done; "
                "exec sh /opt/gymhub/run.sh")


def ttyd_path() -> Path:
    return Path(os.environ.get("GYMHUB_TTYD", "/opt/gymhub/ttyd"))


def sessions_enabled() -> bool:
    return ttyd_path().is_file()


class ModalError(RuntimeError):
    """Modal could not run the check (start, write, exec): an infrastructure error."""


def app_name() -> str:
    return os.environ.get("GYMHUB_MODAL_APP", "gymhub-taskhost")


def sandbox_app(modal):
    """An isolated run binds an existing immutable app ID; it must never recreate an app by name."""
    identity = os.environ.get("GYMHUB_MODAL_APP_ID")
    if identity is not None:
        if not re.fullmatch(r"ap-[A-Za-z0-9]{1,100}", identity):
            raise ModalError("invalid isolated Modal app ID")
        staging_limits.context()
        return modal.App.lookup(identity, create_if_missing=False)
    staging_limits.context()
    return modal.App.lookup(app_name(), create_if_missing=True)


def available() -> bool:
    try:
        import modal
    except ImportError:
        return False
    if not getattr(modal, "is_local", lambda: True)():  # inside a Modal function: the workspace's own credentials
        return True
    return bool(os.environ.get("MODAL_TOKEN_ID") or Path.home().joinpath(".modal.toml").is_file())


def _check_bounds(bounds: dict | None, env: dict, seconds: int, *, minimum_memory: int = 0) -> None:
    """A stale host configuration must never launch a larger sandbox than the board priced."""
    if bounds is None:
        return
    if not (0 < float(env.get("cpus") or 1) <= bounds["cpu"]
            and 0 < max(minimum_memory, int(env.get("memory_mb") or 1024)) <= bounds["memory_mb"]
            and 0 < seconds + GRACE_S <= bounds["seconds"]):
        raise ModalError("Sandbox exceeds its reserved attempt budget")


def verify(image: str, tests_dir: Path, snap: bytes, config: dict, *, bounds: dict | None = None) -> dict:
    from gymhub.envtasks import docker, harbor, snapshot

    snapshot.safe_members(snap)
    if "@sha256:" not in image:
        raise ModalError(f"image {image!r} is not pinned by digest")
    env = config.get("environment") or {}
    verifier = config.get("verifier") or {}
    venv = verifier.get("environment") or {}
    workdir = env.get("workdir") or "/app"
    timeout = float(verifier.get("timeout_sec") or 120)
    _check_bounds(bounds, venv, int(timeout))
    tests = docker.tar_folder(Path(tests_dir), "tests")
    script = (f"rm -rf {workdir} && mkdir -p {workdir} /logs/verifier && tar -xf /in/snapshot.tar -C {workdir} "
              f"&& tar -xf /in/tests.tar -C / && rm -rf /in && cd {workdir} "
              f"&& bash /tests/test.sh > /logs/verifier/test-stdout.txt 2>&1")
    started = time.monotonic()
    try:
        import modal

        app = sandbox_app(modal)
        sandbox = staging_limits.create(modal,
            *MAIN, cap_resources=True, app=app, image=modal.Image.from_registry(image), block_network=True,
            cpu=float(venv.get("cpus") or 1), memory=int(venv.get("memory_mb") or 1024),
            timeout=int(timeout) + GRACE_S, tags={"gymhub": "verify"})
    except Exception as exc:  # noqa: BLE001 - every Modal failure here is ours, not the participant's
        raise ModalError(f"could not start a sandbox: {type(exc).__name__}: {exc}") from exc
    files: dict[str, bytes] = {}
    timed_out = False
    try:
        try:
            sandbox.exec("mkdir", "-p", "/in").wait()
            sandbox.filesystem.write_bytes(snap, "/in/snapshot.tar")
            sandbox.filesystem.write_bytes(tests, "/in/tests.tar")
        except Exception as exc:  # noqa: BLE001
            raise ModalError(f"could not copy the snapshot in: {type(exc).__name__}: {exc}") from exc
        check_started = time.monotonic()
        try:
            process = sandbox.exec("bash", "-c", script, timeout=int(timeout))
            process.wait()
        except Exception as exc:  # noqa: BLE001
            raise ModalError(f"could not run the check: {type(exc).__name__}: {exc}") from exc
        timed_out = time.monotonic() - check_started >= timeout - 0.5
        for name in ("reward.json", "reward.txt", "test-stdout.txt"):
            try:
                data = sandbox.filesystem.read_bytes(f"/logs/verifier/{name}")
            except Exception:  # noqa: BLE001 - absent: the reward parser reports it
                continue
            files[name] = data[-MAX_FILE:] if name == "test-stdout.txt" else data[:MAX_FILE]
    finally:
        try:
            sandbox.terminate(wait=True)
            terminated = True
        except Exception:  # noqa: BLE001 - retain the full hold until reconciled
            terminated = False
    verify_ms = int((time.monotonic() - started) * 1000)
    usage = {"kind": "verify", "terminated": terminated, "seconds": round(verify_ms / 1000, 3), "cpu": float(venv.get("cpus") or 1),
             "memory_mb": int(venv.get("memory_mb") or 1024)}
    log = files.get("test-stdout.txt", b"").decode(errors="replace")[-docker.MAX_LOG:]
    if timed_out and "reward.json" not in files and "reward.txt" not in files:
        return {"status": "verifier_error", "reward": None, "components": {}, "verify_ms": verify_ms,
                "log": log, "error": f"verifier timed out after {timeout:.0f} s", "usage": usage}
    try:
        reward, components = harbor.parse_reward(files.get("reward.json"), files.get("reward.txt"))
    except harbor.VerifierError as exc:
        return {"status": "verifier_error", "reward": None, "components": {}, "verify_ms": verify_ms,
                "log": log, "error": str(exc), "usage": usage}
    return {"status": "passed" if reward >= 1.0 else "failed", "reward": reward, "components": components,
            "verify_ms": verify_ms, "log": log, "usage": usage}


def _no_egress(modal) -> dict:
    """No outbound connections at all, with the terminal's port still open (block_network refuses ports)."""
    policy, route = getattr(modal, "OutboundPolicy", None), getattr(modal, "OutboundRoute", None)
    if policy is not None and route is not None:
        return {"outbound_policy": policy(routes=[route.any().block()])}
    return {"outbound_cidr_allowlist": ["127.0.0.1/32"]}  # Modal before 1.7


def _wait_http(url: str, seconds: float = 20) -> None:
    import urllib.request

    deadline = time.monotonic() + seconds
    last: Exception | None = None
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=5) as reply:
                if reply.status == 200:
                    return
        except Exception as exc:  # noqa: BLE001 - not up yet
            last = exc
        time.sleep(0.3)
    raise ModalError(f"the terminal did not answer: {last}")


def live_key(session_id: str, member_id: str = "") -> str:
    return f"{session_id}::{member_id}" if member_id else session_id


def _split(key: str) -> tuple[str, str]:
    session_id, _, member_id = key.partition("::")
    return session_id, member_id


def start_session(image: str, config: dict, wall_sec: int, idle_sec: int, session_id: str = "",
                  files: bytes = b"", with_ide: bool | None = None, *, bounds: dict | None = None) -> dict:
    """A live workspace with a terminal and, with the editor image (gymhub/envtasks/ide.py), VS Code; returns
    {"sandbox_id", "terminal_url", "ide_url"} ("" when the editor did not start: the terminal still works).
    Raises ModalError."""
    from gymhub.envtasks import ide

    if "@sha256:" not in image:
        raise ModalError(f"image {image!r} is not pinned by digest")
    with_ide = ide.enabled() if with_ide is None else with_ide
    env = config.get("environment") or {}
    workdir = env.get("workdir") or "/app"
    secret = secrets.token_urlsafe(16)  # 128 bits: the link is the only key
    ide_secret = secrets.token_urlsafe(16)
    run = ("trap 'kill $T $I 2>/dev/null; exit 0' TERM\n"
           "I=''; [ -f /opt/gymhub/ide.sh ] && { sh /opt/gymhub/ide.sh > /tmp/.gymhub-ide.log 2>&1 & I=$!; }\n"
           f"cd {shlex.quote(workdir)} 2>/dev/null || cd /\n"
           f"/opt/gymhub/ttyd -W -p {PORT} -b /{secret} -w {shlex.quote(workdir)} -m 3 "
           "-t titleFixed=GymHub -t disableLeaveAlert=true -t fontSize=14 bash -l &\n"
           "T=$!\nwait $T\n")
    _check_bounds(bounds, env, int(wall_sec), minimum_memory=ide.MEMORY_MB if with_ide else 0)
    memory = int(env.get("memory_mb") or 1024)
    try:
        import modal

        if with_ide and staging_limits.context() is not None:
            raise ModalError("staging profiles require a terminal-only workspace")
        app = sandbox_app(modal)
        editor = None
        if with_ide:
            try:
                editor = ide.built(modal, app)
            except Exception as exc:  # noqa: BLE001 - a terminal-only workspace is still a workspace
                print(f"the editor image is not available: {type(exc).__name__}: {exc}")
        sandbox = staging_limits.create(modal,
            *SESSION_MAIN, cap_resources=True, app=app, image=modal.Image.from_registry(image),
            encrypted_ports=[PORT] + ([ide.PORT] if editor is not None else []),
            cpu=float(env.get("cpus") or 1), memory=max(memory, ide.MEMORY_MB) if editor is not None else memory,
            timeout=int(wall_sec) + GRACE_S, idle_timeout=int(idle_sec),
            tags={"gymhub": "session", "session": session_id[:60]}, **_no_egress(modal))
    except Exception as exc:  # noqa: BLE001
        raise ModalError(f"could not start a sandbox: {type(exc).__name__}: {exc}") from exc
    try:
        sandbox.exec("mkdir", "-p", "/opt/gymhub").wait()
        sandbox.filesystem.write_bytes(ttyd_path().read_bytes(), "/opt/gymhub/ttyd")
        sandbox.filesystem.write_bytes(run.encode(), "/opt/gymhub/run.sh")
        sandbox.exec("chmod", "755", "/opt/gymhub/ttyd").wait()
        if files:  # a team member starts from the team's main: it replaces the image's workdir
            from gymhub.envtasks import snapshot

            snapshot.safe_members(files)
            sandbox.filesystem.write_bytes(files, "/opt/gymhub/main.tar")
            sandbox.exec("sh", "-c", f"rm -rf {shlex.quote(workdir)} && mkdir -p {shlex.quote(workdir)} && "
                                     f"tar -xf /opt/gymhub/main.tar -C {shlex.quote(workdir)} && rm -f /opt/gymhub/main.tar").wait()
        if editor is not None:
            try:
                sandbox.mount_image(ide.MOUNT, editor)
                sandbox.filesystem.write_bytes(ide.PROXY_JS.encode(), "/opt/gymhub/ide-proxy.js")
                sandbox.filesystem.write_bytes(ide.script(ide_secret, workdir).encode(), "/opt/gymhub/ide.sh")
            except Exception as exc:  # noqa: BLE001 - the terminal alone
                print(f"could not mount the editor: {type(exc).__name__}: {exc}")
                editor = None
        sandbox.filesystem.write_bytes(b"", "/opt/gymhub/go")
        tunnels = sandbox.tunnels(timeout=30)
        url = f"{tunnels[PORT].url.rstrip('/')}/{secret}/"
        _wait_http(url)
    except Exception as exc:  # noqa: BLE001 - never leave a half-started sandbox running
        try:
            sandbox.terminate()
        except Exception:  # noqa: BLE001
            pass
        raise ModalError(f"could not start the terminal: {type(exc).__name__}: {exc}") from exc
    ide_url = ""
    if editor is not None and ide.PORT in tunnels:
        try:
            candidate = ide.url(tunnels[ide.PORT].url, ide_secret, workdir)
            _wait_http(candidate, ide.START_WAIT_S)
            ide_url = candidate
        except Exception as exc:  # noqa: BLE001 - the terminal alone
            print(f"the editor did not answer: {exc}")
    return {"sandbox_id": sandbox.object_id, "terminal_url": url, "ide_url": ide_url,
            "memory_mb": max(memory, ide.MEMORY_MB) if editor is not None else memory}


def save_workspace(sandbox_id: str, config: dict, limit: int) -> bytes:
    """The workdir of a live workspace as a tar. Raises ModalError (gone, or too big: then the message
    says so, and the workspace lives on so the participant can make room and submit again)."""
    workdir = (config.get("environment") or {}).get("workdir") or "/app"
    try:
        import modal

        sandbox = modal.Sandbox.from_id(sandbox_id)
        if sandbox.poll() is not None:
            raise ModalError("the workspace already ended (idle or out of time)")
        # the editor's own history (gymhub/envtasks/ide.py) is a `.git` file pointing outside: left out
        process = sandbox.exec("sh", "-c", f"cd {shlex.quote(workdir)} && X=''; [ -f .git ] && grep -q '^gitdir: /tmp/.gymhub-git' .git && X=--exclude=./.git; "
                                           f"tar -C {shlex.quote(workdir)} --exclude=./.cache/clangd $X -cf /tmp/.gymhub-workspace.tar . "
                                           "&& wc -c < /tmp/.gymhub-workspace.tar", timeout=120)
        size = int((process.stdout.read() or "0").strip() or 0)
        if process.wait() != 0:
            raise ModalError("could not pack the workspace (tar failed)")
        if size > limit:
            raise ModalError(f"the workspace is {size / 2**20:.1f} MiB, over the {limit // 2**20} MiB limit: "
                             "delete what the task does not need and submit again")
        return bytes(sandbox.filesystem.read_bytes("/tmp/.gymhub-workspace.tar"))
    except ModalError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise ModalError(f"could not save the workspace: {type(exc).__name__}: {exc}") from exc


def sync_workspace(sandbox_id: str, config: dict, limit: int, base: bytes, main: bytes) -> list[str]:
    """Bring the team's main into a live workspace: what changed on main since `base` comes in, the
    member's own changes stay, and a file both changed keeps theirs with main's beside it as
    <file>.main. Returns those files. Raises ModalError (the workspace is then as it was)."""
    from gymhub.envtasks import snapshot, teamwork

    workdir = (config.get("environment") or {}).get("workdir") or "/app"
    try:  # the sandbox's own tar names its files "./path": normalized like every snapshot
        local = teamwork.tree(snapshot.normalize(save_workspace(sandbox_id, config, limit)))
    except snapshot.BadSnapshot as exc:
        raise ModalError(f"the workspace cannot be merged with main: {exc}") from exc
    theirs = teamwork.tree(main)
    merged, conflicts = teamwork.merge3(teamwork.tree(base), local, theirs)
    for path in conflicts:
        if path in theirs:
            merged[path + ".main"] = theirs[path]
    changed = {path: entry for path, entry in merged.items() if local.get(path) != entry}
    gone = sorted(set(local) - set(merged))
    if not changed and not gone:
        return list(conflicts)
    data = teamwork.pack(changed)
    snapshot.safe_members(data)
    try:
        import modal

        sandbox = modal.Sandbox.from_id(sandbox_id)
        sandbox.filesystem.write_bytes(data, "/opt/gymhub/sync.tar")
        sandbox.filesystem.write_bytes("".join(f"{path}\0" for path in gone).encode(), "/opt/gymhub/sync.gone")
        process = sandbox.exec("sh", "-c", f"cd {shlex.quote(workdir)} && xargs -0 -r rm -f -- < /opt/gymhub/sync.gone && "
                                           f"tar -xf /opt/gymhub/sync.tar -C {shlex.quote(workdir)}; code=$?; "
                                           "rm -f /opt/gymhub/sync.tar /opt/gymhub/sync.gone; exit $code", timeout=120)
        if process.wait() != 0:
            raise ModalError("could not write main's changes into the workspace")
    except ModalError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise ModalError(f"could not bring main into the workspace: {type(exc).__name__}: {exc}") from exc
    return list(conflicts)


MAX_TOOL_OUT = 60_000  # bytes of a command's output an agent gets back (the end of it)
MAX_TOOL_FILE = 256 * 1024
MAX_TOOL_SEC = 600


def tool(sandbox_id: str, op: str, args: dict, workdir: str = "/app") -> dict:
    """One step of an agent in its own workspace (the MCP tools of gymhub/envtasks/mcp.py): run a command,
    read a file, write a file. The sandbox has no network; nothing here runs outside it.
    -> {"ok", "exit", "output"} | {"ok": False, "gone": True} | {"ok": False, "error"}."""
    import posixpath

    workdir = workdir or "/app"

    def inside(path: str) -> str:
        path = str(path or "").strip()
        if not path or "\0" in path:
            raise ModalError("give a file path")
        return posixpath.normpath(path if path.startswith("/") else posixpath.join(workdir, path))

    try:
        import modal

        sandbox = modal.Sandbox.from_id(sandbox_id)
        if sandbox.poll() is not None:
            return {"ok": False, "gone": True, "error": "the workspace ended (idle or out of time)"}
        if op == "run":
            command = str(args.get("command") or "")
            if not command.strip():
                raise ModalError("give a command")
            seconds = min(max(int(args.get("timeout") or 60), 1), MAX_TOOL_SEC)
            script = (f"cd {shlex.quote(workdir)} 2>/dev/null || cd /\n( {command}\n) 2>&1 | tail -c {MAX_TOOL_OUT}\n"
                      "exit ${PIPESTATUS[0]}\n")
            process = sandbox.exec("bash", "-c", script, timeout=seconds)
            output = process.stdout.read() or ""
            code = process.wait()
            if isinstance(output, bytes):
                output = output.decode("utf-8", "replace")
            return {"ok": True, "exit": int(code if code is not None else -1), "output": output[-MAX_TOOL_OUT:]}
        if op == "read":
            path = inside(args.get("path"))
            process = sandbox.exec("sh", "-c", f"head -c {MAX_TOOL_FILE + 1} -- {shlex.quote(path)}", timeout=30)
            output = process.stdout.read() or ""
            if process.wait() != 0:
                return {"ok": True, "exit": 1, "output": f"cannot read {path}"}
            if isinstance(output, bytes):
                output = output.decode("utf-8", "replace")
            more = len(output.encode()) > MAX_TOOL_FILE
            return {"ok": True, "exit": 0, "output": output[:MAX_TOOL_FILE], "truncated": more}
        if op == "write":
            path = inside(args.get("path"))
            data = str(args.get("content") or "").encode()
            if len(data) > MAX_TOOL_FILE:
                raise ModalError(f"a file written this way is at most {MAX_TOOL_FILE // 1024} KiB")
            sandbox.exec("mkdir", "-p", posixpath.dirname(path) or "/").wait()
            sandbox.filesystem.write_bytes(data, path)
            return {"ok": True, "exit": 0, "output": f"wrote {len(data)} bytes to {path}"}
        raise ModalError(f"unknown step {op!r}")
    except ModalError as exc:
        return {"ok": False, "error": str(exc)}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": f"{type(exc).__name__}: {exc}"[:500]}


# The single task-host drain shares live (a persistent Modal Dict) between its
# watcher and job threads. Keep provider and board calls outside this lock.
_live_lock = threading.Lock()


def owns(live, sandbox_id: str) -> bool:
    """Only a workspace still open for work can accept tool calls."""
    if not sandbox_id:
        return False
    for key in list(live.keys()):
        info = live.get(key) or {}
        if info.get("sandbox_id") == sandbox_id:
            return not info.get("stop_pending") and "ended_at" not in info
    return False


def stop_session(sandbox_id: str) -> None:
    """Request termination. Only a later poll can confirm it."""
    if sandbox_id:
        try:
            import modal

            modal.Sandbox.from_id(sandbox_id).terminate()
        except Exception:  # Even a lost response can mean the stop succeeded.
            pass


def ended(sandbox_id: str) -> bool:
    """Unknown provider state cannot confirm exit."""
    if not sandbox_id:
        return False
    try:
        import modal

        return modal.Sandbox.from_id(sandbox_id).poll() is not None
    except Exception:
        return False


def _observe_end(live, key: str, sandbox_id: str, *, stop: bool = False) -> tuple[bool, dict | None]:
    """Persist stop intent before the RPC and freeze the first observed end until acknowledged."""
    with _live_lock:
        info = live.get(key) or {}
        if info.get("sandbox_id") == sandbox_id:
            if "ended_at" in info:
                return True, info
            if stop and not info.get("stop_pending"):
                live[key] = {**info, "stop_pending": True}
            stop = stop or info.get("stop_pending", False)
        elif not stop:
            return False, None
    # A late stop can still terminate its own sandbox. Never bill or remove its replacement.
    if stop:
        stop_session(sandbox_id)
    if not ended(sandbox_id):
        return False, None
    with _live_lock:
        info = live.get(key) or {}
        if info.get("sandbox_id") != sandbox_id:
            return True, None
        if "ended_at" not in info:
            info = {**info, "ended_at": time.time()}
            live[key] = info
        return True, info


def _acknowledge(live, key: str, sandbox_id: str) -> None:
    with _live_lock:
        current = live.get(key) or {}
        if current.get("sandbox_id") == sandbox_id and "ended_at" in current:
            live.pop(key, None)


def _task(gyms_dir: Path, job: dict) -> tuple[Path, dict, dict]:
    import json

    from gymhub.envtasks import harbor, taskhost

    gym, slug = str(job.get("gym", "")), str(job.get("slug", ""))
    if "/" in gym or "/" in slug or gym.startswith(".") or slug.startswith(".") or not gym or not slug:
        raise ModalError(f"bad task name {gym!r}/{slug!r}")
    problem = Path(gyms_dir) / gym / "problems" / slug
    if not (problem / "task" / "task.toml").is_file():
        raise ModalError(f"this task host has no task {gym}/{slug}")
    meta = json.loads((problem / "problem.json").read_text())
    return problem, meta, harbor.load(problem / "task") | {"_image": taskhost.image_for(problem, meta, "modal")}


def session_job(job: dict, backend, gyms_dir: Path, live) -> dict:
    """A session_* job -> the `final` it completes with. `live`: session id -> {"sandbox_id", ...}
    (a modal.Dict on the deployed host), the sandboxes this host watches."""
    from gymhub.envtasks import remote, service

    action, session_id = job.get("action"), str(job.get("session_id") or "")
    member_id = str(job.get("member_id") or "")
    key = live_key(session_id, member_id)
    try:
        if action == remote.START:
            _problem, _meta, config = _task(gyms_dir, job)
            wall = int(job.get("wall_sec") or (config.get("agent") or {}).get("timeout_sec") or 2700)
            files = backend.fetch_snapshot(job) if member_id and job.get("snapshot_key") else b""
            info = start_session(config["_image"], config, wall, int(job.get("idle_sec") or remote.IDLE_SEC), session_id, files,
                                 bounds=job.get("modal_bounds"))
            env = config.get("environment") or {}
            memory = int(info.pop("memory_mb", 0) or env.get("memory_mb") or 1024)  # with the editor's share
            with _live_lock:
                live[key] = {"sandbox_id": info["sandbox_id"], "started": time.time(), "wall": wall,
                             "cpu": float(env.get("cpus") or 1), "memory_mb": memory}
            return {"status": "done", "ok": True, "output": "workspace ready\n", "session": info}
        if action == remote.SNAPSHOT:
            _problem, _meta, config = _task(gyms_dir, job)
            data = save_workspace(str(job.get("sandbox_id") or ""), config, service.MAX_SNAPSHOT_UPLOAD)
            backend.upload_workspace(job, data)
            if member_id:  # into the team's merge queue: the member keeps working
                return {"status": "done", "ok": True, "output": f"saved {len(data)} bytes for the merge queue\n"}
            return _stop_workspace(live, key, job, saved_bytes=len(data))
        if action == remote.SYNC:
            _problem, _meta, config = _task(gyms_dir, job)
            both = sync_workspace(str(job.get("sandbox_id") or ""), config, service.MAX_SNAPSHOT_UPLOAD,
                                  backend.fetch_snapshot(job, "base"), backend.fetch_snapshot(job, "main"))
            return {"status": "done", "ok": True, "output": f"main rev {job.get('to_rev')} brought in\n", "sync": {"conflicts": both[:20]}}
        if action == remote.STOP:
            return _stop_workspace(live, key, job)
    except (ModalError, ValueError) as exc:
        return {"status": "error", "ok": False, "output": f"{exc}\n"}
    return {"status": "error", "ok": False, "output": f"unknown action {action!r}\n"}


def _stop_workspace(live, key: str, job: dict, *, saved_bytes: int | None = None) -> dict:
    confirmed, info = _observe_end(live, key, str(job.get("sandbox_id") or ""), stop=True)
    if saved_bytes is None:
        if not confirmed:
            return {"status": "error", "ok": False, "output": "Workspace stop unconfirmed.\n"}
        output = "stopped"
    else:
        # The upload has committed. A delayed stop must not invite a second submission.
        output = f"saved {saved_bytes} bytes" + ("" if confirmed else " (workspace stop pending)")
    usage = _usage(info)
    return {"status": "done", "ok": True, "output": output + "\n", **({"usage": usage} if usage else {})}


def _usage(info: dict | None) -> dict | None:
    """Priceable workspace duration through the first confirmed exit observation."""
    if not info or not info.get("started"):
        return None
    seconds = max(0.0, info["ended_at"] - float(info["started"]))
    return {"kind": "session", "sandbox_id": info["sandbox_id"],
            "seconds": round(min(seconds, float(info.get("wall") or seconds) + GRACE_S), 1),
            "cpu": float(info.get("cpu") or 1), "memory_mb": int(info.get("memory_mb") or 1024)}


def watch(backend, live, log=print) -> bool:
    """Retry cleanup. Keep the drain awake only inside the sandbox's maximum lifetime."""
    awake = False
    for key in list(live.keys()):
        record = live.get(key) or {}
        sandbox_id = record.get("sandbox_id", "")
        # A persistent provider outage must not keep the host billing indefinitely.
        # Retain unresolved records for the next wake, without inferring a stop.
        expires = float(record.get("started") or 0) + float(record.get("wall") or 0) + GRACE_S
        _, info = _observe_end(live, key, sandbox_id)
        if not info:
            awake = awake or time.time() < expires
            continue
        reason = "timeout" if info["ended_at"] - float(info.get("started") or 0) >= float(info.get("wall") or 0) else "idle"
        if info.get("stop_pending"):
            reason = "exited"
        session_id, member_id = _split(key)
        try:
            kwargs = {"member_id": member_id} if member_id else {}
            backend.session_ended(session_id, reason, _usage(info), **kwargs)
            _acknowledge(live, key, sandbox_id)
            log(f"session {key}: ended ({reason})")
        except Exception as exc:  # try again on the next pass
            awake = awake or time.time() < expires
            log(f"session {session_id}: could not report the end ({type(exc).__name__})")
    return awake


def rattle_enabled() -> bool:
    return (staging_limits.context() is None and os.environ.get("GYMHUB_RATTLE_MODAL_IMAGE") == "prebuilt"
            and bool(os.environ.get("GYMHUB_RATTLE_PREBUILT_ID")))


def grading_capabilities() -> dict:
    caps = modalgpu.capabilities() if modalgpu.enabled() else {}
    if rattle_enabled():
        caps.update(bundles=True, rattle_modal=True, rattle_fallback=True, rattle_lessons=True)
    return caps


def _run(job: dict, backend, gyms_dir: Path, live, log) -> dict:
    from gymhub import routing
    from gymhub.envtasks import taskhost

    if routing.benchmark_job(job):
        return {"status": "error", "ok": False, "output": routing.BENCHMARK_UNAVAILABLE + "\n"}
    if job.get("action") == "verify_env":
        return taskhost.verify_job(job, backend.fetch_snapshot, gyms_dir, runtime="modal")
    if str(job.get("action", "")).startswith("session_") and sessions_enabled():
        return session_job(job, backend, gyms_dir, live)
    if routing.modal_rattle_job(job) and rattle_enabled():
        # Runner code lives on the task host, never in the board image.
        import importlib

        return importlib.import_module("gymhub.runner.modal_rattle").grade(job, backend)
    if job.get("action") in ("run", "test", "bench") and modalgpu.enabled():  # the cloud GPU fallback
        return modalgpu.grade(job, backend, log)
    # never ours: give it back as an error, not a verdict
    return {"status": "error", "ok": False, "output": "This host only verifies environment tasks, runs their workspaces "
                                                       "and grades GPU runs when no worker is online.\n"}


def _complete(backend, job: dict, final: dict, live) -> None:
    """A lost reply or expired lease leaves the frozen receipt available to watch()."""
    progress = final.pop("user_progress", None)
    if progress is not None:
        backend.complete(job["id"], final, progress)
        return
    accepted = backend.complete(job["id"], final)
    if accepted is not False and (final.get("usage") or {}).get("kind") == "session":
        key = live_key(job["session_id"], job.get("member_id") or "")
        _acknowledge(live, key, job["sandbox_id"])


def _keep_lease(backend, job_id, finished, coalesce):
    delay = 30
    while not finished.wait(delay):
        delay = 30
        if coalesce:
            if backend.stopped:
                return
            renewed = backend.renewed_at
            if renewed is not None:
                remaining = 30 - (time.monotonic() - renewed)
                if remaining > 0:
                    delay = remaining
                    continue
        try:
            if backend.update(job_id, None if coalesce else "working...\n") and coalesce:
                return
        except Exception:  # noqa: BLE001
            pass


def serve(backend, gyms_dir: Path, name: str = "modal-taskhost", idle_s: float = 50, log=print,
          live=None, wake_url: str = "", workers: int = WORKERS, tool_url: str = "") -> int:
    """Lease verify_env (and, with ttyd, session_*) jobs and run them, up to `workers` at once, until
    none has come for `idle_s`, none is running and no workspace it started is open. Returns how many ran."""
    from concurrent.futures import ThreadPoolExecutor

    live = {} if live is None else live
    capabilities = {**CAPABILITIES, **grading_capabilities()}
    if sessions_enabled():
        capabilities["remote_sessions"] = True
        if wake_url:
            capabilities["wake_url"] = wake_url
        if tool_url:  # agents' steps in their workspaces go straight to this web endpoint (deploy/modal/taskhost.py)
            capabilities["tool_url"] = tool_url
    backend.heartbeat({"name": name, "host": name, "gpu": "none", "platform": "Modal", "gyms": [], "busy": None,
                       "repo": str(gyms_dir), "capabilities": capabilities})
    counter = {"done": 0}
    running: set = set()
    lock = threading.Lock()

    def handle(job: dict, handler, coalesce: bool) -> None:
        log(f"job {job['id']}: {job.get('action')} {job.get('gym')}/{job.get('slug')}")
        finished = threading.Event()

        threading.Thread(target=_keep_lease, args=(handler, job["id"], finished, coalesce), daemon=True).start()
        try:
            final = _run(job, handler, gyms_dir, live, log)
        except Exception as exc:  # noqa: BLE001
            final = {"status": "error", "ok": False, "output": f"task host error: {type(exc).__name__}: {exc}\n"}
        finally:
            finished.set()
        try:
            _complete(handler, job, final, live)
        finally:
            log(f"job {job['id']}: {final.get('status')} {(final.get('result') or {}).get('status') or ''}")
            with lock:  # a job given back (not ours) does not count
                running.discard((job["id"], job.get("lease_id")))  # release even if capability validation below fails
                counter["done"] += job.get("action") == "verify_env" or (
                    str(job.get("action", "")).startswith("session_") and sessions_enabled()) or (
                    job.get("action") in ("run", "test", "bench") and modalgpu.enabled()) or (
                    capabilities.get("rattle_modal") is True and job.get("gym") == "rattle")

    idle_since, watched, open_sessions = time.monotonic(), float("-inf"), False
    empty_polls = 0
    with ThreadPoolExecutor(max_workers=workers) as pool:
        while True:
            if time.monotonic() - watched > 20:
                watched = time.monotonic()
                open_sessions = watch(backend, live, log)
            with lock:
                busy = len(running)
            if busy or open_sessions:  # an open workspace: stay, to report when it ends (idle, time up)
                idle_since = time.monotonic()
            elif time.monotonic() - idle_since >= idle_s:
                break
            job = backend.lease([]) if busy < workers else None
            if not job:
                # Keep completions responsive and the short post-deploy drain unchanged.
                # An open workspace alone can otherwise poll for its entire lifetime.
                empty_polls = empty_polls + 1 if open_sessions and not busy else 0
                time.sleep(1 if busy else (6 if empty_polls >= 4 else 3))
                continue
            empty_polls = 0
            with lock:
                running.add((job["id"], job.get("lease_id")))
            coalesce = (os.environ.get("GYMHUB_MODAL_APP") == "gymhub-taskhost-staging"
                        and bool(job.get("lease_id")) and hasattr(backend, "for_lease"))
            pool.submit(handle, job, backend.for_lease(job) if coalesce else backend, coalesce)
            idle_since = time.monotonic()
    watch(backend, live, log)
    return counter["done"]
