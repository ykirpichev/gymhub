"""The staging board's task host on Modal (M2 step 1, docs/design/stateful-tasks/m2-modal.md).

When the board pings `wake` (and only then: nothing here runs on a schedule) one small function (1/8 core, at most
one at a time) leases the board's verify_env and session_* jobs over the worker API, and with
GYMHUB_GPU_FALLBACK_IMAGE also members' GPU runs when they have no worker online (gymhub/gpufallback.py,
one T4 sandbox per run, gymhub/envtasks/modalgpu.py): it verifies each snapshot
in a fresh, network-less Modal sandbox and runs browser workspaces (VS Code and a terminal: ttyd, gymhub/envtasks/ide.py) for
gymhub/envtasks/remote.py (gymhub/envtasks/modalhost.py). It stays while a workspace is open (to tell
the board when one ends) and exits 20 s after the last job. Nothing runs while nobody uses tasks.

It is an ordinary worker of the board: registered once with a one-time code from the staging board's
Compute page ("Add a worker"), its token kept in a Modal Dict. Remove the worker on the board to cut it
off. The image carries the platform and the environment-task gyms' tests, never reference solutions
or known-wrong answers.

    modal secret create gymhub-staging-taskhost GYMHUB_API=<worker API URL> GYMHUB_CODE=<code>
    modal deploy deploy/modal/taskhost.py          (the "Modal task host" workflow does both)
"""

import os
import sys
import threading
import time
from pathlib import Path

import modal

# Inside the Modal container this file is /root/taskhost.py and the repository is at /repo (added below).
REPO = Path(__file__).resolve().parents[2] if modal.is_local() else Path("/repo")
# staging (default) or production: `GYMHUB_MODAL_APP=gymhub-taskhost-prod modal deploy ...` (the "Modal task
# host" workflow, target production). The name is baked into the images below, so the container that runs
# knows which app, Dicts and secret it belongs to (its own environment has no GYMHUB_MODAL_APP).
NAME = os.environ.get("GYMHUB_MODAL_APP", "gymhub-taskhost-staging")
SECRET = os.environ.get("GYMHUB_MODAL_SECRET") or ("gymhub-staging-taskhost" if NAME == "gymhub-taskhost-staging" else NAME)
# The cloud GPU fallback (gymhub/envtasks/modalgpu.py): the grader image, pinned by digest by the "Modal task
# host" workflow, which also builds it on Modal before the first run needs it. Unset: no GPU grading here.
GPU_IMAGE = os.environ.get("GYMHUB_GPU_FALLBACK_IMAGE", "")
BAKED = {"GYMHUB_MODAL_APP": NAME, "GYMHUB_MODAL_SECRET": SECRET, **({"GYMHUB_GPU_FALLBACK_IMAGE": GPU_IMAGE} if GPU_IMAGE else {})}
# Resolve the shared toolchain on the deploy machine, where the recipe is
# present. A deployed host only needs its ID and the current GymKit package.
# Rattle runs on CPU, even when no CUDA grader is configured.
if modal.is_local() and NAME in ("gymhub-taskhost-staging", "gymhub-taskhost-prod"):
    sys.path.insert(0, str(REPO))
    from gymhub.runner import modal_rattle

    prepared = modal_rattle._prepared_image(modal, modal_rattle._app(modal))
    BAKED.update(GYMHUB_RATTLE_MODAL_IMAGE="prebuilt", GYMHUB_RATTLE_PREBUILT_ID=prepared.object_id)

SKIP = ["**/__pycache__/**", "**/solution/**", "**/wrong/**", "**/solutions/**", "**/progress.json"]


def env_gyms() -> list[Path]:
    import json

    out = []
    if not modal.is_local():  # the image is built from the deploying checkout only
        return out
    for manifest in sorted((REPO / "gyms").glob("*/gym.json")):
        if json.loads(manifest.read_text()).get("runtime") == "harbor":
            out.append(manifest.parent)
    return out


# ttyd (MIT), the terminal of browser workspaces (gymhub/envtasks/remote.py): the static release binary,
# checked against the release's own SHA256SUMS, copied into each workspace sandbox by the host.
TTYD_URL = "https://github.com/tsl0922/ttyd/releases/download/1.7.7/ttyd.x86_64"
TTYD_SHA256 = "8a217c968aba172e0dbf3f34447218dc015bc4d5e59bf51db2f2cd12b7be4f55"

image = (modal.Image.debian_slim(python_version="3.12").apt_install("curl").pip_install("modal==1.7.0")
         .run_commands(f"mkdir -p /opt/gymhub && curl -fsSL -o /opt/gymhub/ttyd {TTYD_URL} "
                       f"&& echo '{TTYD_SHA256}  /opt/gymhub/ttyd' | sha256sum -c - && chmod 755 /opt/gymhub/ttyd"))
image = image.env(BAKED).add_local_dir(REPO / "gymhub", "/repo/gymhub", ignore=SKIP)
for package in ("gymkit", "gpu_gym"):
    image = image.add_local_dir(REPO / package, f"/repo/{package}", ignore=SKIP)
for gym in env_gyms():
    image = image.add_local_dir(gym, f"/repo/gyms/{gym.name}", ignore=SKIP)

app = modal.App(NAME, image=image)
state = modal.Dict.from_name(f"{NAME}-state", create_if_missing=True)  # token, wake key, last drain
live = modal.Dict.from_name(f"{NAME}-live", create_if_missing=True)  # session id -> its running sandbox
wake_image = modal.Image.debian_slim(python_version="3.12").pip_install("fastapi[standard]==0.115.12").env(BAKED)
tool_image = (modal.Image.debian_slim(python_version="3.12").pip_install("fastapi[standard]==0.115.12", "modal==1.7.0").env(BAKED)
              .add_local_dir(REPO / "gymhub", "/repo/gymhub", ignore=SKIP))


@app.function(image=wake_image, cpu=0.125, memory=256, max_containers=2)
@modal.fastapi_endpoint(method="POST")
def wake(k: str = "") -> dict:
    """The board pings this when it queues a session step or a verification, so it starts within
    seconds. Nothing else starts it: there is no schedule. Needs the key the host gave the board; does
    nothing while a drain is already running."""
    import hmac
    import time

    key = state.get("wake_key") or ""
    if not key or not hmac.compare_digest(str(k), key):
        return {"ok": False}
    if time.time() - float(state.get("alive_at") or 0) < 20:
        return {"ok": True, "running": True}
    state["alive_at"] = time.time()  # one spawn per burst of pings
    drain.spawn()
    return {"ok": True}


@app.function(image=tool_image, cpu=0.25, memory=512, max_containers=4, timeout=700, scaledown_window=60)
@modal.fastapi_endpoint(method="POST")
def tool(body: dict, k: str = "") -> dict:
    """One step of an agent in its own workspace: the board relays an MCP tool call here (run a command,
    read or write a file) and this runs it inside that sandbox, which has no network. Only on demand: it
    runs while calls come and stops a minute after the last. Needs the key the host gave the board, and
    the sandbox must be one this host started and still watches."""
    import hmac

    key = state.get("wake_key") or ""
    if not key or not hmac.compare_digest(str(k), key):
        return {"ok": False, "error": "not allowed"}
    sys.path.insert(0, "/repo")
    from gymhub.envtasks import modalhost

    sandbox_id = str(body.get("sandbox_id") or "")
    if not modalhost.owns(live, sandbox_id):
        return {"ok": False, "gone": True, "error": "the workspace ended"}
    return modalhost.tool(sandbox_id, str(body.get("op") or ""), body.get("args") if isinstance(body.get("args"), dict) else {},
                          str(body.get("workdir") or "/app"))


# Only on demand, never on a schedule (Yury, 2026-12-07): the board wakes it (`wake`) when a workspace
# starts, Submit is pressed, a verification or a stop is queued, when someone looks at a session still
# waiting for the host (a wake that got lost), or from the admin's "Wake the task host" button; the
# "Modal task host" workflow starts it once after each deploy, so it registers and gives the board its
# wake link. It runs while there is work or an open workspace, then exits. Idle, it costs nothing.
# Sandboxes end by themselves (their wall clock and idle timeout), so none outlive a missed wake.
@app.function(secrets=[modal.Secret.from_name(SECRET)], timeout=3600, cpu=0.125, memory=512, max_containers=1)
def drain() -> int:
    sys.path.insert(0, "/repo")
    from gymhub.envtasks import modalhost
    from gymhub.runner.backends import ApiBackend, TokenRevoked
    from gymhub.runner.register import register

    api = os.environ["GYMHUB_API"]
    token = state.get("token")
    if not token:
        reply = register(api, os.environ["GYMHUB_CODE"], host=NAME)
        token = reply["token"]
        state["token"] = token
        print(f"registered as worker {reply.get('name')}")
    os.environ["GYMHUB_TASK_HOST"] = "modal"
    os.environ["GYMHUB_MODAL_APP"] = NAME
    key = state.get("wake_key")
    if not key:
        import secrets

        key = secrets.token_urlsafe(24)
        state["wake_key"] = key
    try:
        wake_url = f"{wake.get_web_url()}?k={key}"
    except Exception as exc:  # noqa: BLE001 - without it jobs wait for the next deploy or an admin's wake
        print(f"no wake link: {exc}")
        wake_url = ""
    try:
        tool_url = f"{tool.get_web_url()}?k={key}"
    except Exception as exc:  # noqa: BLE001 - agents then cannot use hosted workspaces; everything else works
        print(f"no tool link: {exc}")
        tool_url = ""
    stop = threading.Event()

    def alive() -> None:  # tells `wake` a drain is running
        while not stop.wait(5):
            state["alive_at"] = time.time()

    heartbeat = threading.Thread(target=alive, daemon=True)
    heartbeat.start()
    try:
        if modalhost.sessions_enabled():  # VS Code for browser workspaces (gymhub/envtasks/ide.py)
            from gymhub.envtasks import ide

            ide.warm(NAME)
        count = modalhost.serve(ApiBackend(api, token), Path("/repo/gyms"), name=NAME, idle_s=20, live=live,
                                wake_url=wake_url, tool_url=tool_url)
        print(f"verified {count} submission(s)")
        return count
    except TokenRevoked:  # removed on the board: forget the token, so a new code can register again
        state.pop("token", None)
        raise
    finally:
        stop.set()
        # Do not let the last heartbeat suppress a wake for 20 s after the
        # final lease poll. Only one drain can run at a time.
        heartbeat.join()
        state["alive_at"] = 0
