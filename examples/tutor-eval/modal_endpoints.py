"""Modal-hosted models for the tutor eval, as GYMHUB_LLM_PROVIDERS entries (printed as JSON).

Modal serves open models behind OpenAI-compatible Endpoints (modal.com/library). The board's study planner
already calls one (DeepSeek) through https://inference.us-west.modal.direct/v1 with the endpoint's host as
the model and a Modal proxy token ("id.secret") as the bearer key. This does the same for:

  * every "name=host" pair in MODAL_DIRECT_ENDPOINTS, and
  * Qwen4-35B-A3B: an existing endpoint serving Qwen/Qwen4-35B-A3B, found with `modal endpoint list --json`,
    or with --create a Shared Endpoint (`modal endpoint create --shared`: Modal-managed capacity billed per
    token, nothing to keep warm or stop).

The key is never printed: entries name GYMHUB_MODAL_DIRECT_TOKEN, which the workflow sets from a secret.
"""

import argparse
import json
import os
import re
import subprocess
import sys

GATEWAY = "https://inference.us-west.modal.direct/v1"
HOST = re.compile(r"[a-z0-9-]+\.[a-z0-9-]+\.modal\.direct")
QWEN4 = "Qwen/Qwen4-35B-A3B"
# Model APIs list prices per million tokens (modal.com/library, December 2026).
PRICES = {"qwen4": {"input": 0.06, "output": 0.36, "cache_read": 0.003},
          "deepseek": {"input": 0.30, "output": 1.0}, "kimi": {"input": 2.0, "output": 10.0}}


def _hosts_for(model: str, listing) -> list[str]:
    """Hosts of endpoints in `modal endpoint list --json` output that serve `model`, whatever the JSON's shape."""
    found = []

    def both(node) -> bool:  # names the model and a host
        text = json.dumps(node)
        return model.lower() in text.lower() and bool(HOST.search(text))

    def walk(node):
        children = list(node.values()) if isinstance(node, dict) else node if isinstance(node, list) else []
        inner = [child for child in children if isinstance(child, (dict, list)) and both(child)]
        if isinstance(node, dict) and both(node) and not inner:  # the smallest record with both: one endpoint
            found.extend(HOST.findall(json.dumps(node)))
        for child in inner:
            walk(child)
    walk(listing)
    return list(dict.fromkeys(found))


def _modal(*args) -> str:
    return subprocess.run(["modal", "endpoint", *args], check=True, capture_output=True, text=True, timeout=600).stdout


def qwen4_host(create: bool) -> str | None:
    hosts = _hosts_for(QWEN4, json.loads(_modal("list", "--json") or "[]"))
    if hosts or not create:
        return hosts[0] if hosts else None
    _modal("create", "--shared", "--model", QWEN4, "--name", "gymhub-qwen4")
    hosts = HOST.findall(_modal("info", "gymhub-qwen4", "--json"))
    return hosts[0] if hosts else None


def entries(pairs: str, qwen_host: str | None) -> list[dict]:
    named = dict(pair.strip().split("=", 1) for pair in pairs.split(",") if "=" in pair)
    if qwen_host and "qwen4" not in named:
        named["qwen4"] = qwen_host
    out = []
    for name, host in named.items():
        if not HOST.fullmatch(host):
            raise SystemExit(f"{name}: {host!r} is not a *.modal.direct host")
        out.append({"id": name, "label": f"{name} (Modal)", "base_url": GATEWAY, "model": host,
                    "key_env": "GYMHUB_MODAL_DIRECT_TOKEN", "price": PRICES.get(name)})
        if name == "qwen4":  # the same model with thinking off, for speed
            out.append({**out[-1], "id": "qwen4-fast", "label": "qwen4 (Modal, thinking off)",
                        "params": {"reasoning_effort": "none"}})  # Qwen4 template: "none" turns thinking off
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--create", action="store_true", help="create a Shared Qwen4 endpoint if none exists")
    args = ap.parse_args()
    host = None
    if os.environ.get("MODAL_TOKEN_ID"):
        try:
            host = qwen4_host(args.create)
        except (subprocess.SubprocessError, ValueError, OSError) as exc:
            print(f"Qwen4 endpoint lookup failed: {exc} {getattr(exc, 'stderr', '') or ''}", file=sys.stderr)
    print(f"Qwen4 endpoint: {host or 'none'}", file=sys.stderr)
    print(json.dumps(entries(os.environ.get("MODAL_DIRECT_ENDPOINTS", ""), host)))


if __name__ == "__main__":
    main()
