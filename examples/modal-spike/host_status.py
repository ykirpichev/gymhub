"""Is the staging Modal task host registered and draining? Prints facts only, never the token.

    python examples/modal-spike/host_status.py [app name]
"""

import json
import sys
import time

import modal

name = sys.argv[1] if len(sys.argv) > 1 else "gymhub-taskhost-staging"
state = modal.Dict.from_name(f"{name}-state", create_if_missing=True)
live = modal.Dict.from_name(f"{name}-live", create_if_missing=True)
alive = float(state.get("alive_at") or 0)
try:  # the shape of the wake link the host gives the board (never the link's key)
    from urllib.parse import urlsplit

    link = urlsplit(modal.Function.from_name(name, "wake").get_web_url())
    wake = {"host_ends_with_modal_run": (link.hostname or "").endswith(".modal.run"), "has_a_path": bool(link.path)}
except Exception as exc:  # noqa: BLE001
    wake = {"error": type(exc).__name__}
print(json.dumps({
    "registered": bool(state.get("token")),
    "wake_key_set": bool(state.get("wake_key")),
    "last_drain_seconds_ago": round(time.time() - alive, 1) if alive else None,
    "live_sessions": len(list(live.keys())),
    "wake_link": wake,
}, indent=2))
