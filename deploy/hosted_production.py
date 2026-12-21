"""Check the serving production planner and preserve the hosted pilot through Cloud Run rebuilds."""

import json
import re
import subprocess
import sys


def settings(revision, origin):
    env = {item["name"]: item for item in revision["spec"]["containers"][0].get("env", [])}
    if env.get("GYMHUB_HOSTED_AGENTS", {}).get("value") != "pilot":
        return "", ""
    fields = {}
    for key in ("GYMHUB_HOSTED_AGENTS", "GYMHUB_HOSTED_BOARD_URL", "GYMHUB_HOSTED_SPONSORS",
                "GYMHUB_OPENCODE_IMAGE", "GYMHUB_HOSTED_MODEL_ENDPOINTS", "GYMHUB_HOSTED_VALIDATED"):
        value = env.get(key, {}).get("value", "")
        if not value or any(c in value for c in "|\r\n"):
            raise ValueError(f"Invalid hosted pilot field {key}")
        fields[key] = value
    if (env.get("GYMHUB_AUTH", {}).get("value") != "app" or not origin.startswith("https://")
            or fields["GYMHUB_HOSTED_BOARD_URL"] != origin or "GYMHUB_STORE_PREFIX" in env
            or not all(re.fullmatch(r"g_[a-zA-Z0-9_-]+", uid) for uid in fields["GYMHUB_HOSTED_SPONSORS"].split(","))):
        raise ValueError("Expected an in-app production pilot on this board with explicit Google account IDs")
    refs = []
    for key in ("GYMHUB_HOSTED_DISPATCH_KEY", "GYMHUB_MODAL_PROXY_TOKEN"):
        ref = env.get(key, {}).get("valueFrom", {}).get("secretKeyRef", {})
        if not re.fullmatch(r"[\w-]+", ref.get("name", "")) or not re.fullmatch(r"[1-9][0-9]*", ref.get("key", "")):
            raise ValueError(f"Expected a versioned Secret Manager reference for {key}")
        refs.append(f"{key}={ref['name']}:{ref['key']}")
    return "".join(f"|{key}={value}" for key, value in fields.items()), ",".join(refs)


def main(project, region, mode=None):
    def get(*args):
        return json.loads(subprocess.check_output([
            "gcloud", "run", *args, "--project", project, "--region", region, "--format=json",
        ]))

    services = get("services", "list", "--filter=metadata.name=gymhub-board")
    boards = [s for s in services if s["metadata"]["name"] == "gymhub-board"]
    if not boards:  # First deploy.
        return
    status = boards[0]["status"]
    serving = [t.get("revisionName") or (status["latestReadyRevisionName"] if t.get("latestRevision") else None)
               for t in status["traffic"] if t.get("percent") == 100]
    if len(serving) != 1 or not serving[0]:
        raise ValueError("Cannot infer production settings from split traffic")
    revision = get("revisions", "describe", serving[0])
    if mode == "--daily-reads":
        env = revision["spec"]["containers"][0].get("env", [])
        for item in env:
            if item["name"] == "GYMHUB_DAILY_READS":
                print(item.get("value", "invalid"))
        return
    if mode == "--check-planner":
        env = revision["spec"]["containers"][0].get("env", [])
        if any(e["name"] == "GYMHUB_PLANNER_ENDPOINT" for e in env):
            sys.exit("Not deploying: production uses the study planner. Set PRODUCTION_PLANNER_ENDPOINT and "
                     "PRODUCTION_PLANNER_SECRET in deploy/gcp.env or Actions secrets, or set PRODUCTION_PLANNER=off.")
        return
    fields, refs = settings(revision, status["url"])
    if fields:
        print(fields)
        print(refs)


if __name__ == "__main__":
    main(*sys.argv[1:])
