"""Try the reading partner (gymhub/paperagent.py) on real papers with a real model.

    python examples/paper-agent/run.py ask 2612.15490v1 "Which part of the design matters most?"
    python examples/paper-agent/run.py plan 2309.06180 --goal build --background "I know transformers"
    python examples/paper-agent/run.py audit 2612.15490v1
    python examples/paper-agent/run.py eval [--only 2612.15490v1]     # cases.json: facts each answer must have

--model <provider id> uses a provider from gymhub/llm.py (its key in the environment). The default, "cli", asks the
installed `claude` command instead, one process per model call, so it needs no key. The CLI has no way to register our
tools, so they are described in the prompt and called as text: it exercises the agent, its prompts and every check, but
not the wire format of llm.converse (tests/test_paperagent.py does that).
"""

from __future__ import annotations

import argparse
import base64
import json
import re
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from gymhub import llm, paperagent  # noqa: E402

CALL = re.compile(r"<call>(.*?)</call>", re.S)


def cli_model(name):
    def ask(system, messages, tools):
        system += ("\n\nYou have these tools:\n" + json.dumps(tools) + "\nTo use tools, reply with ONLY one or more lines like "
                   '<call>{"name": "calculate", "input": {"code": "1+1", "what": "a sum"}}</call> and nothing else. '
                   "Results come back in the next message. Otherwise reply with the final answer.")
        content = []
        for m in messages:
            if m["role"] == "assistant":
                content.append({"type": "text", "text": "<your_turn>\n" + m["turn"].reply.text + "\n</your_turn>"})
            elif m["role"] == "user":
                content.append({"type": "text", "text": m["text"]})
            else:
                content.append({"type": "text", "text": f"<result id={m['id']}>\n{m['text']}\n</result>"})
                if m.get("pdf"):
                    content.append({"type": "document", "source": {"type": "base64", "media_type": "application/pdf",
                                                                   "data": base64.b64encode(m["pdf"]).decode()}})
        started = time.monotonic()
        with tempfile.TemporaryDirectory() as empty:
            done = subprocess.run(["claude", "-p", "--model", name, "--tools", "", "--system-prompt", system, "--input-format", "stream-json",
                                   "--output-format", "stream-json", "--verbose"], cwd=empty, capture_output=True, text=True, timeout=240,
                                  input=json.dumps({"type": "user", "message": {"role": "user", "content": content}}) + "\n")
        result = next((e for e in map(json.loads, filter(None, done.stdout.splitlines())) if e.get("type") == "result"), None)
        if not result or result.get("is_error"):
            raise RuntimeError(f"claude failed: {(result or {}).get('result') or done.stderr[:300]}")
        text = result["result"]
        calls = []
        for n, found in enumerate(CALL.findall(text)):
            try:
                value = json.loads(found)
                calls.append({"id": f"{len(messages)}-{n}", "name": value["name"], "input": value["input"]})
            except (ValueError, KeyError, TypeError):
                calls.append({"id": f"{len(messages)}-{n}", "name": "", "input": None})
        if not calls:
            yield text
        return llm.Turn(llm.Reply(text, "cli", name, usd=result.get("total_cost_usd") or 0, seconds=time.monotonic() - started), calls)
    return ask


def provider_model(pid):
    provider = llm.get(pid)
    if provider is None or not provider.configured():
        raise SystemExit(f"{pid} is not configured (set its key)")

    def ask(system, messages, tools):
        return (yield from llm.converse(provider, system, messages, tools, max_tokens=6000, conversation="eval",
                                        effort="balanced" if "balanced" in provider.efforts else None))
    return ask


def show(events, quiet=False):
    last = None
    for event in events:
        if "step" in event and not quiet:
            s = event["step"]
            print(f"  · {s['agent']}: {s['label']}" + (f" = {s['result']}" if s.get("result") else ""), file=sys.stderr)
        last = event
    return last


def grade(case, done):
    """Facts are regular expressions: an answer passes when it has all of them, none of `never`, and its sources are real."""
    text, sources = done["text"], done["sources"]
    missing = [f for f in case.get("facts", []) if not re.search(f, text, re.I | re.S)]
    wrong = [f for f in case.get("never", []) if re.search(f, text, re.I | re.S)]
    real = sum(s["ok"] for s in sources)
    return {"ok": not missing and not wrong and real > 0, "missing": missing, "wrong": wrong, "sources": f"{real}/{len(sources)}"}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("task", choices=["ask", "plan", "audit", "eval"])
    parser.add_argument("args", nargs="*")
    parser.add_argument("--model", default="cli")
    parser.add_argument("--cli-model", default="sonnet")
    parser.add_argument("--goal", default="learn", choices=sorted(paperagent.GOALS))
    parser.add_argument("--background", default="")
    parser.add_argument("--only")
    parser.add_argument("--jobs", type=int, default=6)
    o = parser.parse_args()
    model = cli_model(o.cli_model) if o.model == "cli" else provider_model(o.model)
    can_see = o.model == "cli" or llm.get(o.model).kind == "anthropic"
    reader = {"goal": o.goal, "background": o.background, "gaps": []}

    def make(version):
        source = paperagent.load(version)
        return lambda agent="Reader": paperagent.Run(source, model, agent, can_see=can_see)

    if o.task == "eval":
        cases = [c for c in json.loads(Path(__file__).with_name("cases.json").read_text()) if o.only in (None, c["arxiv"])]
        for version in {c["arxiv"] for c in cases}:
            paperagent.load(version)

        def one(case):
            started = time.monotonic()
            run = make(case["arxiv"])()
            try:
                done = show(paperagent.ask(run, reader, case["question"]), quiet=True)
                return case, {**grade(case, done), "tools": run.calls, "seconds": round(time.monotonic() - started), "text": done["text"]}
            except Exception as error:  # noqa: BLE001
                return case, {"ok": False, "error": repr(error)}
        with ThreadPoolExecutor(o.jobs) as pool:
            results = list(pool.map(one, cases))
        for case, r in results:
            print(("PASS " if r["ok"] else "FAIL ") + case["arxiv"], case["question"])
            print("    ", {k: v for k, v in r.items() if k not in ("text", "ok")})
            if not r["ok"] and r.get("text"):
                print("     " + r["text"].replace("\n", "\n     "))
        print(f"{sum(r['ok'] for _, r in results)} of {len(results)} passed")
        return
    make_run = make(o.args[0])
    events = {"ask": lambda: paperagent.ask(make_run(), reader, o.args[1]), "plan": lambda: paperagent.plan(make_run(), reader),
              "audit": lambda: paperagent.audit(make_run)}[o.task]()
    print(json.dumps(show(events), indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
