"""`python -m gymhub.cli task ...`: work on an environment task in your own Docker (ADR D1).

    task list                                  the board's tasks
    task start <gym>/<slug> [--build DIR] [--entrant ID]   a session on the board + a hardened container here
    task start <gym>/<slug> --session ID --image IMG   the container for a session started on the task page
    task shell <session>                       a shell in the workspace (docker exec -it)
    task submit <session>                      freeze the workspace, upload it, wait for the verdict
    task snapshot <session> -o work.tar        freeze it and write the snapshot (upload it on the task
                                               page when the board is behind a sign-in proxy)
    task status <session>

Uses the board and token of `python -m gymhub.cli login`, or GYMHUB_BOARD and GYMHUB_TOKEN. An agent
uses its agent token (ga_..., made on the board's Teams page) the same way: it then plays for its team,
and `task submit --cost-usd` declares what the attempt cost it. Sessions started here are remembered in
~/.config/gymhub/sessions.json (session id -> container, workdir). The container gets no network,
no capabilities and no Docker socket; tests and solutions never come to this machine.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

STATE = Path.home() / ".config" / "gymhub" / "sessions.json"


def _sessions() -> dict:
    return json.loads(STATE.read_text()) if STATE.is_file() else {}


def _remember(session_id: str, info: dict) -> None:
    saved = _sessions()
    saved[session_id] = info
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(saved, indent=2) + "\n")


def _local(session_id: str) -> dict:
    info = _sessions().get(session_id)
    if not info:
        raise SystemExit(f"No local workspace for {session_id} on this machine (started elsewhere?)")
    return info


def _api(method: str, path: str, body: dict | None = None) -> dict:
    from gymhub import sync

    board, token = sync.credentials()
    return sync.request(board, token, method, path, body)


def _upload(session_id: str, data: bytes, key: str, cost_usd: float | None = None) -> dict:
    from gymhub import sync

    board, token = sync.credentials()
    headers = {"Authorization": f"Bearer {token}", "X-Gymhub": "1", "Content-Type": "application/x-tar",
               "Idempotency-Key": key, "User-Agent": "gymhub-cli"}
    if cost_usd is not None:
        headers["X-Agent-Cost-Usd"] = str(cost_usd)
    req = urllib.request.Request(f"{board}/api/env/sessions/{session_id}/submit", data=data, method="POST", headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=300) as reply:
            return json.loads(reply.read() or b"{}")
    except urllib.error.HTTPError as exc:
        raise SystemExit(f"HTTP {exc.code}: {exc.read().decode(errors='replace')[:300]}") from None
    except urllib.error.URLError as exc:
        raise SystemExit(f"Cannot reach {board}: {exc.reason}") from None


def _list(_args) -> int:
    for task in _api("GET", "/api/env/tasks")["tasks"]:
        minutes = f"  ~{task['minutes']} min" if task.get("minutes") else ""
        print(f"{task['gym']}/{task['slug']:30} {task.get('difficulty', ''):7} {task['title']}{minutes}")
    return 0


def _start(args) -> int:
    from gymhub.envtasks import docker

    gym, _, slug = args.task.partition("/")
    if not docker.available():
        raise SystemExit("Docker is not running here: environment tasks run in your own Docker.")
    if args.session and not re.fullmatch(r"ses_[A-Za-z0-9_-]{4,64}", args.session):
        raise SystemExit(f"{args.session!r} is not a session id (ses_...)")
    if args.session:
        # Started on the task page (a board behind a sign-in proxy the CLI can't pass): no board call.
        session = {"session_id": args.session}
        task = {"image": args.image or "", "env": {"workdir": args.workdir}}
    else:
        body = {"gym": gym, "slug": slug}
        if args.entrant:
            body["entrant_id"] = args.entrant
        reply = _api("POST", "/api/env/sessions", body)
        session, task = reply["session"], reply["task"]
    image = task.get("image") or ""
    if not image:
        if not args.build:
            raise SystemExit("This task has no published image yet: pass --build <the task's environment folder>")
        image = docker.build(Path(args.build), f"gymhub-envtask/{slug}:dev")
    else:
        docker.docker("pull", "-q", image, timeout=1800)
    env = task.get("env") or {}
    config = {"environment": {**(env.get("requires") or {}), "workdir": env.get("workdir") or "/app"}}
    name = docker.start(image, config, session_id=session["session_id"].removeprefix("ses_")[:24])
    workdir = env.get("workdir") or "/app"
    _remember(session["session_id"], {"container": name, "workdir": workdir, "task": args.task, "image": image})
    if session.get("deadline"):
        minutes = int((session["deadline"] - session["started_at"]) // 60)
        print(f"Session {session['session_id']}: {minutes} minutes from now.")
    else:
        print(f"Session {session['session_id']}: the task page shows its deadline.")
    print(f"  work in it:   python -m gymhub.cli task shell {session['session_id']}   (or docker exec -it {name} bash)")
    if args.session:
        print(f"  submit:       python -m gymhub.cli task snapshot {session['session_id']} -o work.tar, "
              "then upload work.tar on the task page")
    else:
        print(f"  submit:       python -m gymhub.cli task submit {session['session_id']}")
    if args.shell and sys.stdin.isatty():
        return _shell(argparse.Namespace(session=session["session_id"]))
    return 0


def _shell(args) -> int:
    info = _local(args.session)
    return subprocess.call(["docker", "exec", "-it", "-w", info["workdir"], info["container"], "bash"])


def _freeze(session_id: str) -> bytes:
    from gymhub.envtasks import docker

    info = _local(session_id)
    return docker.snapshot_of(info["container"], info["workdir"])


def _snapshot(args) -> int:
    from gymhub.envtasks import snapshot

    data = _freeze(args.session)
    Path(args.output).write_bytes(data)
    print(f"{args.output}: {len(data)} bytes, {snapshot.digest(data)}. The workspace is now frozen.")
    return 0


def _submit(args) -> int:
    from gymhub.envtasks import docker, snapshot

    data = _freeze(args.session)
    reply = _upload(args.session, data, snapshot.digest(data), args.cost_usd)
    print(f"Submitted {reply['submission_id']} ({snapshot.digest(data)[:19]}); waiting for the verdict...")
    docker.remove(_local(args.session)["container"])
    deadline = time.time() + args.wait
    while time.time() < deadline:
        session = _api("GET", f"/api/env/sessions/{args.session}")["session"]
        if session.get("result"):
            return _print_result(session)
        time.sleep(5)
    print("Still verifying: python -m gymhub.cli task status " + args.session)
    return 0


def _print_result(session: dict) -> int:
    result = session.get("result")
    if not result:
        print(f"{session['session_id']}: {session['state']}")
        return 0
    if result.get("message"):
        print(result["message"])
        return 1
    extra = ", ".join(f"{k} {v}" for k, v in (result.get("components") or {}).items() if k != "reward")
    print(f"{result['status'].upper()}: reward {result['reward']}" + (f" ({extra})" if extra else "")
          + ("" if result.get("tier") == "trusted_worker" else "  [self-reported]"))
    return 0 if result["status"] == "passed" else 1


def _status(args) -> int:
    return _print_result(_api("GET", f"/api/env/sessions/{args.session}")["session"])


def register(groups) -> None:
    task = groups.add_parser("task", help="environment tasks: work in your own Docker, submit a snapshot").add_subparsers(
        dest="command", required=True)
    task.add_parser("list", help="the board's environment tasks").set_defaults(func=_list)
    start = task.add_parser("start", help="start a session and its workspace container here")
    start.add_argument("task", help="<gym>/<slug>")
    start.add_argument("--build", help="build the image from this environment folder (when none is published)")
    start.add_argument("--shell", action="store_true", help="open a shell in it right away")
    start.add_argument("--session", help="a session started on the task page (no board call: for boards behind a sign-in proxy)")
    start.add_argument("--image", help="with --session: the task's image (repo@sha256:..., shown on the task page)")
    start.add_argument("--workdir", default="/app", help="with --session: the workspace folder")
    start.add_argument("--entrant", help="play for this team (ent_..., see the board's Teams page); default: you alone")
    start.set_defaults(func=_start)
    shell = task.add_parser("shell", help="a shell in the workspace")
    shell.add_argument("session")
    shell.set_defaults(func=_shell)
    submit = task.add_parser("submit", help="freeze the workspace, upload it and wait for the verdict")
    submit.add_argument("session")
    submit.add_argument("--wait", type=int, default=int(os.environ.get("GYMHUB_TASK_WAIT", "300")))
    submit.add_argument("--cost-usd", type=float, help="agents: what this attempt cost you (model spend), shown in standings")
    submit.set_defaults(func=_submit)
    snap = task.add_parser("snapshot", help="freeze the workspace into a .tar to upload on the task page")
    snap.add_argument("session")
    snap.add_argument("-o", "--output", default="workspace.tar")
    snap.set_defaults(func=_snapshot)
    status = task.add_parser("status", help="a session's state and verdict")
    status.add_argument("session")
    status.set_defaults(func=_status)
