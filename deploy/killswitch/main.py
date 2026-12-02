"""The board's kill switch: a Cloud Run function that stops the board taking requests from the internet.

It listens on a Pub/Sub topic (deploy/gcp.sh guard sets it all up) that gets two kinds of messages:

- the project's budget notifications (several a day): when the month's cost reaches the budget
  (GUARD_AT, 1.0 = 100%), every service in GUARD_SERVICES is closed;
- a board's own request ({"close": [...]}, gymhub/guard.py) when it answered more requests in a day
  than GYMHUB_DAILY_REQUESTS: only the services it names, and only those in GUARD_SERVICES.

Closing sets a service's ingress to "internal": Google's front end turns visitors away and they never
reach the board, so they cost nothing. Data, settings and the services stay; `deploy/gcp.sh reopen`
sets ingress back to "all". Nothing here deletes anything or turns billing off.
"""

import base64
import json
import logging
import os

RUN_API = "https://run.googleapis.com/v2/projects/{project}/locations/{region}/services/{service}"
CLOSED = "INGRESS_TRAFFIC_INTERNAL_ONLY"


def decide(payload: dict, env: dict) -> list[str]:
    """Which services to close for this message (none when it is not a reason to)."""
    allowed = [name.strip() for name in env.get("GUARD_SERVICES", "").split(",") if name.strip()]
    if isinstance(payload.get("close"), list):
        return [name for name in payload["close"] if name in allowed]
    cost, budget = payload.get("costAmount"), payload.get("budgetAmount")
    try:
        if cost is not None and budget and float(cost) >= float(budget) * float(env.get("GUARD_AT", "1")):
            return allowed
    except (TypeError, ValueError):
        pass
    return []


def close(session, project: str, region: str, service: str) -> str:
    """Set one Cloud Run service's ingress to internal. Returns what happened, in words."""
    url = RUN_API.format(project=project, region=region, service=service)
    current = session.get(url, timeout=30)
    if current.status_code == 404:
        return f"{service}: no such service"
    current.raise_for_status()
    body = current.json()
    if body.get("ingress") == CLOSED:
        return f"{service}: already closed"
    # The whole service as read, with only its ingress changed (the mask says so too), so nothing else moves.
    reply = session.patch(url, params={"updateMask": "ingress"}, json={**body, "ingress": CLOSED}, timeout=60)
    reply.raise_for_status()
    return f"{service}: closed"


def handle(message: dict, env: dict, session) -> list[str]:
    data = message.get("data") or ""
    try:
        payload = json.loads(base64.b64decode(data) or b"{}")
    except ValueError:
        payload = {}
    targets = decide(payload, env)
    if targets:
        logging.warning("closing %s: %s", ", ".join(targets), payload.get("reason") or
                        f"cost {payload.get('costAmount')} of budget {payload.get('budgetAmount')}")
    return [close(session, env["GUARD_PROJECT"], env["GUARD_REGION"], service) for service in targets]


try:
    import functions_framework
except ImportError:  # tests import decide/handle without the framework
    functions_framework = None

if functions_framework is not None:
    @functions_framework.cloud_event
    def guard(event):
        import google.auth
        from google.auth.transport.requests import AuthorizedSession

        credentials, _project = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
        for line in handle(event.data.get("message") or {}, dict(os.environ), AuthorizedSession(credentials)):
            logging.warning(line)
