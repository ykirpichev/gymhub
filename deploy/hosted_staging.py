"""Translate the opt-in staging pilot settings into a restricted gcloud environment string."""

import json
import os
import re
import sys


def settings(config, worker_url):
    if not re.fullmatch(r"https://gymhub-board-staging-workers-[a-z0-9.-]+\.run\.app", worker_url):
        raise ValueError("Expected the untagged staging worker URL")
    if not isinstance(config, dict) or set(config) != {"sponsors", "image", "endpoints", "validated"}:
        raise ValueError("Invalid hosted staging configuration fields")
    fields = {
        "GYMHUB_HOSTED_AGENTS": "pilot",
        "GYMHUB_HOSTED_BOARD_URL": worker_url,
        "GYMHUB_HOSTED_SPONSORS": config["sponsors"],
        "GYMHUB_OPENCODE_IMAGE": config["image"],
        "GYMHUB_HOSTED_MODEL_ENDPOINTS": json.dumps(config["endpoints"], separators=(",", ":")),
        "GYMHUB_HOSTED_VALIDATED": config["validated"],
    }
    if any(not isinstance(v, str) or not v or any(c in v for c in "|\n\r") for v in fields.values()):
        raise ValueError("Invalid hosted staging setting")
    # Use the gateway's validation without loading the provider or dispatch secrets.
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from gymhub.envtasks import hosted_runs

    os.environ.update(fields, GYMHUB_WORKER_URL=worker_url, GYMHUB_AUTH="iap", GYMHUB_SURFACE="board")
    hosted_runs.settings()
    return "".join(f"|{key}={value}" for key, value in fields.items())


if __name__ == "__main__":
    print(settings(json.loads(os.environ["STAGING_HOSTED_CONFIG"]), sys.argv[1]))
