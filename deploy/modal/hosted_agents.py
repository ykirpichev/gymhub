"""Dedicated hosted-agent supervisor, never the task host or model gateway.

Deployment is opt-in. Secret gymhub-hosted-controller contains GYMHUB_HOSTED_BOARD_URL and
GYMHUB_HOSTED_DISPATCH_KEY only. No provider credential belongs in this service or its sandboxes.
The scheduled poll is a watchdog/outbox drain; it does not itself authorize model spending.
"""

import os
import sys
from pathlib import Path

import modal

REPO = Path(__file__).resolve().parents[2] if modal.is_local() else Path("/repo")
sys.path.insert(0, str(REPO))
from gymhub.board import background_budget

background_budget.check()
APP_NAME = os.environ.get("GYMHUB_HOSTED_MODAL_APP", "gymhub-hosted-agents-staging")
app = modal.App(APP_NAME)
image = (modal.Image.debian_slim(python_version="3.12").pip_install("modal==1.7.0", "httpx==0.29.0")
         .add_local_file(REPO / "gymhub/board/background_budget.py", "/repo/gymhub/board/background_budget.py")
         .add_local_file(REPO / "gymhub/envtasks/hosted_worker.py", "/repo/hosted_worker.py"))
secret = modal.Secret.from_name("gymhub-hosted-controller")


def post(path, body, token):
    import httpx
    with httpx.Client(timeout=20, follow_redirects=False, trust_env=False) as client:
        result = client.post(os.environ["GYMHUB_HOSTED_BOARD_URL"].rstrip("/") + path,
                             json=body, headers={"Authorization": "Bearer " + token, "X-Gymhub": "1"})
    if result.status_code != 200:
        # Do not log body, request headers, or exceptions carrying credentials.
        raise RuntimeError(f"Hosted control request failed ({result.status_code})")
    return result.json()


@app.function(image=image, secrets=[secret], timeout=3700, max_containers=16, cpu=0.125, memory=256)
def supervise(session_id: str, run_id: str):
    # Claim inside the function, before creating any sandbox. Duplicate invocations cannot launch twice.
    claim = post(f"/api/env/hosted-worker/{session_id}/{run_id}/claim", {}, "hd_" + os.environ["GYMHUB_HOSTED_DISPATCH_KEY"])
    if claim["board_url"] != os.environ["GYMHUB_HOSTED_BOARD_URL"].rstrip("/"):
        raise RuntimeError("Run and controller use different worker origins")
    sys.path.insert(0, "/repo")
    from hosted_worker import supervise as run
    try:
        run(modal, app, claim, post)
    except Exception:
        # SDK errors may include request metadata. Do not forward them to cloud transcripts.
        raise RuntimeError("Hosted worker failed; inspect its run state") from None


@app.function(image=image, secrets=[secret], schedule=modal.Period(seconds=background_budget.POLL_INTERVAL.get(APP_NAME, 300)),
              **background_budget.POLL_RESOURCES)
def poll():
    """Process one board snapshot. Failed operations are left for the next scheduled poll.

    A reported batch failure can include successful stops or dispatches. Check
    board state before intervention. Never replay a cached list of runs.
    """
    sys.path.insert(0, "/repo")
    from hosted_worker import stop_confirmed

    token = "hd_" + os.environ["GYMHUB_HOSTED_DISPATCH_KEY"]
    try:
        runs = post("/api/env/hosted-worker/poll", {}, token)["runs"]
        # Attend to outstanding exits first, before any new claim requests.
        ordered = sorted(runs, key=lambda run: run["state"] == "queued")
    except Exception:
        raise RuntimeError("Hosted board poll failed") from None

    failures = 0
    for run in ordered:
        try:
            if run["state"] == "queued":
                supervise.spawn(run["session_id"], run["id"])
            elif run["state"] not in ("starting", "running") and run["sandbox_id"]:
                if stop_confirmed(modal, run["sandbox_id"]):
                    post(f"/api/env/hosted-worker/{run['session_id']}/{run['id']}/cleaned", {}, token)
        except Exception:
            # A reply can be lost after a successful operation. Never repeat
            # from this snapshot or pass exception details to provider logs.
            failures += 1
    if failures:
        raise RuntimeError(f"{failures} hosted operations could not be confirmed")
    # A secret rotation alone may leave an existing container on its previous URL.
    # Deployment checks can verify the live origin without revealing any credentials.
    return os.environ["GYMHUB_HOSTED_BOARD_URL"].rstrip("/")
