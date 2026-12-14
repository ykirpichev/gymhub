"""How fast do Modal's hosted open models answer the board's tutor prompts, and which request settings help?

For DeepSeek (the study planner's model) and Qwen4-35B-A3B, on Modal Model APIs (per-token, nothing kept
warm), this sends a few of the tutor eval's real prompts with each request variant and reports, per variant:
whether Modal accepted it, seconds to the first token of any kind, seconds to the first visible token (what
the learner waits for), seconds to the end, reasoning and output tokens, and cached prompt tokens.

Variants: the default (model thinks first), reasoning_effort low / none, chat_template_kwargs thinking off,
a reused keep-alive connection, and a routing affinity key (Modal-Routing-Affinity-Key: the same key keeps a
conversation on one replica so its prompt prefix is cached).

Auth, in order: GYMHUB_MODAL_DIRECT_TOKEN (a Modal proxy token "id.secret", what the board uses, through
the inference gateway), else MODAL_TOKEN_ID/SECRET (a short-lived per-endpoint token, the one `modal curl`
gets, sent to the endpoint's own host). Endpoint hosts come from `modal endpoint list --json` or
MODAL_DIRECT_ENDPOINTS ("deepseek=<host>,qwen4=<host>"); hosts and tokens are never printed.

    python examples/tutor-eval/speed.py --gyms gyms --out speed-out [--reps 3] [--create-qwen4]
"""

import argparse
import json
import os
import re
import subprocess
import statistics
import sys
import time
import uuid
from pathlib import Path

import httpx

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1]))

import modal_endpoints  # noqa: E402
from run import load_cases  # noqa: E402

GATEWAY = modal_endpoints.GATEWAY
MODELS = {"deepseek": ["deepseek-ai/DeepSeek-V4.1-Flash", "DeepSeek-V4", "deepseek"], "qwen4": [modal_endpoints.QWEN4],
          "kimi": ["moonshotai/Kimi-K3.1-Pro"]}
VARIANTS = {
    "default": {},
    "effort-low": {"reasoning_effort": "low"},
    "effort-none": {"reasoning_effort": "none"},
    "thinking-off": {"chat_template_kwargs": {"thinking": False, "enable_thinking": False}},
}
HOSTISH = re.compile(r"modal\.direct|modal\.run|https?://")
CASES = ["chat-shuffle-selection", "inversions-hint", "reduction-sync-explain"]


def hosts(create_qwen4: bool) -> dict:
    named = dict(p.strip().split("=", 1) for p in os.environ.get("MODAL_DIRECT_ENDPOINTS", "").split(",") if "=" in p)
    qwen_env = None
    if os.environ.get("MODAL_TOKEN_ID"):
        listing = json.loads(modal_endpoints._modal("list", "--json") or "[]")
        try:  # endpoints can live in any Modal environment of the workspace
            envs = json.loads(subprocess.run(["modal", "environment", "list", "--json"], check=True, capture_output=True,
                                             text=True, timeout=120).stdout or "[]")
            names = [e.get("name") for e in envs if isinstance(e, dict) and e.get("name")]
            print("Modal environments:", len(names), file=sys.stderr)
            for env in names:
                more = json.loads(modal_endpoints._modal("list", "-e", env, "--json") or "[]")
                print(f"  environment {env}: {len(more) if isinstance(more, list) else '?'} endpoint records", file=sys.stderr)
                for rec in more if isinstance(more, list) else []:
                    if isinstance(rec, dict):
                        shown = {k: (v if isinstance(v, (str, int, bool)) and not HOSTISH.search(str(v)) else type(v).__name__ if not HOSTISH.search(json.dumps(v)) else "<host>")
                                 for k, v in rec.items()}
                        print("    ", shown, file=sys.stderr)
                        name = rec.get("name") or rec.get("Name")
                        if name:
                            try:
                                info = modal_endpoints._modal("info", str(name), "-e", env, "--json")
                                rec["_info"] = json.loads(info)
                                inf = rec["_info"] if isinstance(rec["_info"], dict) else {}
                                print("     info:", {k: inf.get(k) for k in ("model_name", "repo_id", "serving_mode", "requires_proxy_auth", "status", "lifecycle", "environment_name")}, file=sys.stderr)
                            except Exception as exc:  # noqa: BLE001
                                print("     info failed:", (getattr(exc, "stderr", "") or str(exc))[-200:], file=sys.stderr)
                listing = [listing, more]
                if more and create_qwen4 and not modal_endpoints._hosts_for(modal_endpoints.QWEN4, more):
                    qwen_env = qwen_env or env
        except Exception as exc:  # noqa: BLE001
            print("environment listing failed:", exc, (getattr(exc, "stderr", "") or "")[-300:], file=sys.stderr)
        print("Endpoint models:", sorted(set(re.findall(r"[\w.-]+/[\w.-]+", json.dumps(listing)))), file=sys.stderr)
        try:
            library = modal_endpoints._modal("library")
            print("Library (qwen/deepseek):", [l.strip() for l in library.splitlines() if re.search("qwen4|deepseek", l, re.I)][:30], file=sys.stderr)
        except Exception as exc:  # noqa: BLE001
            print("library failed:", exc, getattr(exc, "stderr", ""), file=sys.stderr)
        for name, models in MODELS.items():
            for model in models:
                found = modal_endpoints._hosts_for(model, listing)
                if found and name not in named:
                    named[name] = found[0]
        if create_qwen4 and "qwen4" not in named:
            try:
                if qwen_env:  # an environment that already serves endpoints has a proxy token
                    modal_endpoints._modal("create", "--shared", "--model", modal_endpoints.QWEN4, "--name", "gymhub-qwen4", "-e", qwen_env)
                    named["qwen4"] = (modal_endpoints.HOST.findall(modal_endpoints._modal("info", "gymhub-qwen4", "-e", qwen_env, "--json")) or [None])[0]
                    print("Created a Shared Qwen4 endpoint in", qwen_env, file=sys.stderr)
                else:
                    named["qwen4"] = modal_endpoints.qwen4_host(True)
            except Exception as exc:  # noqa: BLE001
                print("Qwen4 create failed:", exc, (getattr(exc, "stderr", "") or "")[-800:], file=sys.stderr)
        print("Endpoints listed:", ", ".join(sorted(named)) or "none", file=sys.stderr)
    return {k: v for k, v in named.items() if v}


def auth(host: str) -> tuple[str, dict, str]:
    """(url, headers, model) for one endpoint."""
    token = os.environ.get("GYMHUB_MODAL_DIRECT_TOKEN", "").strip()
    if token:
        return GATEWAY + "/chat/completions", {"Authorization": "Bearer " + token}, host
    import modal
    from modal.client import _Client
    from modal._utils.async_utils import synchronizer
    from modal_proto import api_pb2

    @synchronizer.create_blocking
    async def fetch(url):
        client = await _Client.from_env()
        return (await client._stub.CurlGetAuthToken(api_pb2.CurlAuthTokenRequest(url=url))).token

    del modal
    url = f"https://{host}"
    jwt = fetch(url)
    if os.environ.get("GITHUB_ACTIONS"):
        print(f"::add-mask::{jwt}")
    return url + "/v1/chat/completions", {"Modal-Authorization": "Bearer " + jwt}, host


def once(http, url, headers, model, case, extra, affinity=None, max_tokens=2000):
    payload = {**extra, "model": model, "stream": True, "stream_options": {"include_usage": True}, "max_tokens": max_tokens,
               "messages": [{"role": "system", "content": case["system"]}, {"role": "user", "content": case["prompt"]}]}
    h = dict(headers)
    if affinity:
        h["Modal-Routing-Affinity-Key"] = affinity
    started = time.monotonic()
    first_any = first_text = None
    usage, reasoning_chars, text = {}, 0, []
    with http.stream("POST", url, json=payload, headers=h) as reply:
        if reply.status_code != 200:
            reply.read()
            return {"status": reply.status_code, "error": reply.text[:200]}
        for line in reply.iter_lines():
            if not line.startswith("data:") or line[5:].strip() == "[DONE]":
                continue
            event = json.loads(line[5:])
            usage = event.get("usage") or usage
            for choice in event.get("choices") or []:
                delta = choice.get("delta") or {}
                thought = delta.get("reasoning_content") or delta.get("reasoning") or ""
                content = delta.get("content") or ""
                if (thought or content) and first_any is None:
                    first_any = time.monotonic() - started
                if content and first_text is None:
                    first_text = time.monotonic() - started
                reasoning_chars += len(thought)
                text.append(content)
    details = usage.get("completion_tokens_details") or {}
    return {"status": 200, "first_any": first_any, "first_text": first_text, "seconds": time.monotonic() - started,
            "output_tokens": usage.get("completion_tokens"), "reasoning_tokens": details.get("reasoning_tokens"),
            "reasoning_chars": reasoning_chars, "text_chars": len("".join(text)),
            "cached": (usage.get("prompt_tokens_details") or {}).get("cached_tokens"), "prompt_tokens": usage.get("prompt_tokens")}


def med(rows, key):
    vals = [r[key] for r in rows if r.get(key) is not None]
    return round(statistics.median(vals), 2) if vals else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gyms", type=Path, default=Path("gyms"))
    ap.add_argument("--out", type=Path, default=Path("speed-out"))
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--create-qwen4", action="store_true")
    args = ap.parse_args()
    cases = load_cases(HERE / "cases.json", args.gyms)
    cases = [c for c in cases if c["id"] in CASES] or cases[:3]
    found = hosts(args.create_qwen4)
    run_id = uuid.uuid4().hex[:8]
    results, lines = [], ["| model | variant | ok | first token s | first visible s | total s | out tok | reasoning tok | cached |",
                          "|---|---|---|---|---|---|---|---|---|"]
    for name, host in found.items():
        if os.environ.get("SPEED_PROBE_ONLY"):
            break
        url, headers, model = auth(host)
        plans = [(v, extra, False, None) for v, extra in VARIANTS.items()]
        plans.append(("fastest+keepalive", None, True, None))
        plans.append(("fastest+keepalive+affinity", None, True, "aff"))
        best = None
        for variant, extra, keep, aff in plans:
            if extra is None:
                if best is None:
                    continue
                extra = VARIANTS[best]
            rows = []
            shared = httpx.Client(timeout=httpx.Timeout(120, connect=15), trust_env=False) if keep else None
            for rep in range(args.reps):
                for case in cases:
                    http = shared or httpx.Client(timeout=httpx.Timeout(120, connect=15), trust_env=False)
                    try:
                        row = once(http, url, headers, model, case, extra, affinity=f"{case['id']}-{run_id}" if aff else None)
                    except Exception as exc:  # noqa: BLE001
                        row = {"status": "exc", "error": f"{type(exc).__name__}: {str(exc)[:150]}"}
                    finally:
                        if shared is None:
                            http.close()
                    rows.append({"model": name, "variant": variant, "case": case["id"], "rep": rep, **row})
                    print(name, variant, case["id"], rep, {k: row.get(k) for k in ("status", "first_any", "first_text", "seconds", "error")}, flush=True)
                if rows and rows[-1].get("status") != 200 and rep == 0:
                    break  # rejected variant: no need to repeat
            if shared:
                shared.close()
            ok = [r for r in rows if r.get("status") == 200 and r.get("first_text") is not None]
            results += rows
            if ok and variant in VARIANTS:
                if best is None or med(ok, "first_text") < best_ttft:
                    best, best_ttft = variant, med(ok, "first_text")
            errors = {str(r.get("status")) + " " + (r.get("error") or "")[:80] for r in rows if r.get("status") != 200}
            lines.append(f"| {name} | {variant}{' ('+best+')' if extra is VARIANTS.get(best) and variant not in VARIANTS else ''} | "
                         f"{len(ok)}/{len(rows)}{' ' + '; '.join(errors) if errors else ''} | {med(ok, 'first_any')} | {med(ok, 'first_text')} | "
                         f"{med(ok, 'seconds')} | {med(ok, 'output_tokens')} | {med(ok, 'reasoning_tokens')} | {med(ok, 'cached')} |")
    # Modal's Model APIs without an endpoint of our own: the gateway with a model name.
    probes = ["Qwen/Qwen4-35B-A3B", "qwen4-35b-a3b", "deepseek-ai/DeepSeek-V4.1-Flash"] + [h for h in found.values()][:1]
    lines += ["", "| gateway model | status | first visible s | total s | note |", "|---|---|---|---|---|"]
    for model in probes:
        shown = model if "modal.direct" not in model else "<deepseek endpoint host>"
        try:
            if os.environ.get("GYMHUB_MODAL_DIRECT_TOKEN"):
                url, headers = GATEWAY + "/chat/completions", {"Authorization": "Bearer " + os.environ["GYMHUB_MODAL_DIRECT_TOKEN"]}
            else:
                gw = auth("inference.us-west.modal.direct")
                url, headers = gw[0], gw[1]
            with httpx.Client(timeout=httpx.Timeout(120, connect=15), trust_env=False) as http:
                row = once(http, url, headers, model, cases[0], VARIANTS["thinking-off"])
        except Exception as exc:  # noqa: BLE001
            row = {"status": "exc", "error": f"{type(exc).__name__}: {str(exc)[:150]}"}
        print("gateway", shown, row, flush=True)
        lines.append(f"| {shown} | {row.get('status')} | {row.get('first_text')} | {row.get('seconds')} | {(row.get('error') or '')[:120]} |")
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "speed.json").write_text(json.dumps(results, indent=1))
    report = (f"## Modal open-model speed ({args.reps} reps x {len(cases)} tutor prompts, medians)\n\n"
              + ("\n".join(lines) if found else "No Modal endpoint found.") + "\n")
    (args.out / "speed.md").write_text(report)
    print(report)


if __name__ == "__main__":
    main()
