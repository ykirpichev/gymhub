"""The staging board's task host on Modal (M2 step 1, docs/design/stateful-tasks/m2-modal.md).

Every minute one small function (0.25 core, at most one at a time) leases the board's verify_env jobs
over the worker API and verifies each snapshot in a fresh, network-less Modal sandbox
(gymhub/envtasks/modalhost.py), then exits once nothing has come for 45 s. Idle cost: about two
seconds of a quarter core a minute.

It is an ordinary worker of the board: registered once with a one-time code from the staging board's
Compute page ("Add a worker"), its token kept in a Modal Dict. Remove the worker on the board to cut it
off. The image carries the platform and the environment-task gyms' tests, never reference solutions
or known-wrong answers.

    modal secret create gymhub-staging-taskhost GYMHUB_API=<worker API URL> GYMHUB_CODE=<code>
    modal deploy deploy/modal/taskhost.py          (the "Modal task host" workflow does both)
"""

import os
import sys
from pathlib import Path

import modal

REPO = Path(__file__).resolve().parents[2]
NAME = os.environ.get("GYMHUB_MODAL_APP", "gymhub-taskhost-staging")
SKIP = ["**/__pycache__/**", "**/solution/**", "**/wrong/**", "**/solutions/**", "**/progress.json"]


def env_gyms() -> list[Path]:
    import json

    out = []
    for manifest in sorted((REPO / "gyms").glob("*/gym.json")):
        if json.loads(manifest.read_text()).get("runtime") == "harbor":
            out.append(manifest.parent)
    return out


image = modal.Image.debian_slim(python_version="3.12").pip_install("modal==1.7.0")
image = image.add_local_dir(REPO / "gymhub", "/repo/gymhub", ignore=SKIP)
for gym in env_gyms():
    image = image.add_local_dir(gym, f"/repo/gyms/{gym.name}", ignore=SKIP)

app = modal.App(NAME, image=image)
state = modal.Dict.from_name(f"{NAME}-state", create_if_missing=True)


@app.function(secrets=[modal.Secret.from_name("gymhub-staging-taskhost")], schedule=modal.Period(minutes=1),
              timeout=900, cpu=0.25, memory=512, max_containers=1)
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
    try:
        count = modalhost.serve(ApiBackend(api, token), Path("/repo/gyms"), name=NAME, idle_s=45)
        print(f"verified {count} submission(s)")
        return count
    except TokenRevoked:  # removed on the board: forget the token, so a new code can register again
        state.pop("token", None)
        raise
