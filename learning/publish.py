"""Launch the provisioned job. Only public IDs and related practice examples cross the boundary."""
import base64
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import uuid
from urllib.request import urlopen


def batch(folder):
    ids = (folder / "QUEUE").read_text().split()
    if len(ids) > 4 or any(not re.fullmatch(r"\d{4}\.\d{4,5}", pid) for pid in ids):
        raise ValueError("Unexpected selection")
    exercises = json.loads((folder / "exercises.json").read_text())
    by_paper = {e["relatedPaper"]: e["check"] for e in exercises if e.get("relatedPaper")}
    return [{"id": pid, "exercise": by_paper.get(pid)} for pid in dict.fromkeys(ids)]


def public(pid):
    doc_id = "arxiv-" + pid.replace(".", "-")
    with urlopen("https://gymhub.dev/api/guest/papers/" + doc_id, timeout=15) as response:
        path = json.load(response)
    return (path.get("arxiv") == pid and path.get("id") == doc_id and len(path["steps"]) == 5
            and all(s["check"]["hint"] for s in path["steps"]) and path["steps"][2]["prediction"]
            and path["steps"][-1]["recall"])


def publish(items, keys):
    payload = base64.b64encode(json.dumps({"papers": items, "exercises": keys}).encode()).decode()
    if len(payload) > 16000:
        raise ValueError("Oversize selection")
    receipt = uuid.uuid4().hex
    result = subprocess.run(["gcloud", "run", "jobs", "execute", "gymhub-paper-publish",
                             "--region=us-central1", "--wait",
                             "--update-env-vars=GYMHUB_RECEIPT=" + receipt + ",GYMHUB_PAPER_BATCH=" + payload])
    query = ('resource.type="cloud_run_job" AND resource.labels.job_name="gymhub-paper-publish" '
             f'AND jsonPayload.receipt="{receipt}" AND jsonPayload.outcome="complete"')
    ids = {item["id"] for item in items}
    for _ in range(12):
        logs = json.loads(subprocess.check_output(["gcloud", "logging", "read", query, "--limit=1",
                                                  "--format=json(jsonPayload)"]))
        if logs:
            live = logs[0]["jsonPayload"].get("exercises", [])
            outcomes = {e["id"]: e["status"] for e in logs[0]["jsonPayload"].get("results", [])}
            break
        time.sleep(5)
    else:
        raise RuntimeError("Missing job receipt")
    released = {pid for pid in ids if outcomes.get(pid) == "published"}
    pending = {pid for pid in ids if outcomes.get(pid) == "draft"}
    failures = {pid for pid in ids if outcomes.get(pid) == "failed"}
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as summary:
        print("## Publication\n", file=summary)
        print(f"[{len(live)} practice exercises](https://gymhub.dev/guest#/papers)\n", file=summary)
        print(f"{len(released)} published · {len(pending)} awaiting review", file=summary)
        if failures:
            print("Processing failed for " + ", ".join(sorted(failures)), file=summary)
        if pending:
            print("\n[Review uncertain drafts in Papers](https://gymhub.dev/#/papers)", file=summary)
        for pid in sorted(released):
            print(f"- [{pid}](https://gymhub.dev/guest#/papers/arxiv-{pid.replace('.', '-')})", file=summary)
    # Different board instances may cache the old catalog for five minutes.
    deadline = time.monotonic() + 390
    if len(live) != 3:
        raise RuntimeError("Missing practice receipt")
    check_practice = True
    while released or check_practice:
        if check_practice:
            try:
                with urlopen("https://gymhub.dev/api/guest/paper-practice", timeout=15) as response:
                    check_practice = [e["key"] for e in json.load(response)["exercises"]] != live
            except OSError:
                pass
        for pid in list(released):
            try:
                if public(pid):
                    released.remove(pid)
            except OSError:
                pass
        if released or check_practice:
            if time.monotonic() > deadline:
                raise RuntimeError("Published paths missing from the guest reader")
            time.sleep(15)
    if result.returncode or failures:
        raise RuntimeError("Publication job reported a processing failure")


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    keys = [e["key"] for e in json.loads((folder / "exercises.json").read_text())]
    publish(batch(folder), keys)
