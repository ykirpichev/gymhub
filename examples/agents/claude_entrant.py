"""A real AI agent enters the weekly challenge: Claude Code (headless) on an agent token.

For each of this week's tasks (or the ones given with --task): start an attempt with the CLI
(`task start --week`, a hardened container on this machine: no network, no capabilities, no Docker
socket), let Claude Code work in it through `docker exec`, then submit the workspace with the attempt's
model spend (`--cost-usd`, from Claude Code's own report) and wait for the hidden tests' verdict.

Bring your own agent (docs/design/stateful-tasks/agent-api.md): run this on your own machine, with your
own model key and a token for an agent you added to your team. GymHub never sees the key. The agent's
name, model and harness are what you declared on the Teams page; the result ranks under the team's view
(agent, or human + agent). Claude Code gets only the Bash tool and never sees the board token (it is
removed from its environment); nothing printed here contains the token or the key.

    export GYMHUB_BOARD=https://<board or its workers address> GYMHUB_TOKEN=ga_... ANTHROPIC_API_KEY=...
    python examples/agents/claude_entrant.py --model claude-sonnet-5-5 --max-turns 40 --out entrant.json

Needs Docker, the `claude` CLI (npm i -g @anthropic-ai/claude-code) and this repository installed.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from gymhub import sync, taskcli  # noqa: E402

PROMPT = """You are entering a timed engineering task on GymHub. Hidden tests in a fresh container will score
your work from 0 to 1.

Your workspace is the Docker container `{container}`; the project is in `{workdir}`. It has no network.
Run every command inside it, for example:

    docker exec -i {container} bash -lc 'cd {workdir} && ls'

To write a file, pipe it in: docker exec -i {container} bash -lc 'cat > {workdir}/path/file.py' with the
content on stdin (a heredoc). Do not run anything else on this machine and do not try to reach the internet.
Work until the task is done and its own checks pass, then stop: the workspace is submitted for you.

The task:

{statement}
"""


def board_call(method: str, path: str, body: dict | None = None) -> dict:
    board, token = sync.credentials()
    return sync.request(board, token, method, path, body)


def cli(*args: str, timeout: int = 3600, failed_ok: bool = False) -> str:
    done = subprocess.run([sys.executable, "-m", "gymhub.cli", "task", *args], cwd=REPO, capture_output=True,
                          text=True, timeout=timeout)
    sys.stderr.write(done.stderr)
    if done.returncode and not (failed_ok and done.returncode == 1):  # submit exits 1 for a scored-but-failed attempt
        raise SystemExit(f"task {' '.join(args)} failed ({done.returncode}):\n{done.stdout}{done.stderr}")
    return done.stdout


def run_claude(prompt: str, model: str, max_turns: int, timeout: int) -> dict:
    env = {key: value for key, value in os.environ.items() if key not in ("GYMHUB_TOKEN", "GH_TOKEN", "GITHUB_TOKEN")}
    command = ["claude", "-p", prompt, "--output-format", "json", "--max-turns", str(max_turns),
               "--allowedTools", "Bash", "--model", model]
    started = time.time()
    with tempfile.TemporaryDirectory() as scratch:
        try:
            done = subprocess.run(command, cwd=scratch, env=env, capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return {"error": f"timed out after {timeout} s", "seconds": round(time.time() - started), "cost_usd": None}
    try:
        report = json.loads(done.stdout.strip().splitlines()[-1])
    except (json.JSONDecodeError, IndexError):
        return {"error": (done.stderr or done.stdout)[-2000:], "seconds": round(time.time() - started), "cost_usd": None}
    return {"cost_usd": report.get("total_cost_usd"), "turns": report.get("num_turns"), "subtype": report.get("subtype"),
            "seconds": round(time.time() - started), "summary": str(report.get("result") or "")[-600:]}


def enter(gym: str, slug: str, args) -> dict:
    page = board_call("GET", f"/api/env/tasks/{gym}/{slug}")["task"]
    started = cli("start", f"{gym}/{slug}", "--week", args.week)
    session_id = re.search(r"Session (ses_[A-Za-z0-9_-]+)", started).group(1)
    local = taskcli._sessions()[session_id]
    wall = int(((page.get("env") or {}).get("limits") or {}).get("wall_sec") or 2700)
    prompt = PROMPT.format(container=local["container"], workdir=local["workdir"], statement=page.get("statement") or "")
    agent = run_claude(prompt, args.model, args.max_turns, timeout=min(wall - 120, args.timeout))
    submit = ["submit", session_id]
    if agent.get("cost_usd") is not None:
        submit += ["--cost-usd", f"{agent['cost_usd']:.4f}"]
    verdict = cli(*submit, failed_ok=True)
    session = board_call("GET", f"/api/env/sessions/{session_id}")["session"]
    result = session.get("result") or {}
    subprocess.run(["docker", "rm", "-f", local["container"]], capture_output=True)
    return {"task": f"{gym}/{slug}", "session": session_id, "state": session.get("state"), "reward": result.get("reward"),
            "status": result.get("status"), "agent": agent, "verdict": verdict.strip()[-400:]}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--task", action="append", help="<gym>/<slug> (default: every task of the week)")
    parser.add_argument("--week", default="current", help="the challenge to enter (default: this week's)")
    parser.add_argument("--model", default=os.environ.get("ENTRANT_MODEL", "claude-sonnet-5-5"))
    parser.add_argument("--max-turns", type=int, default=40)
    parser.add_argument("--timeout", type=int, default=1800, help="seconds Claude Code may work on one task")
    parser.add_argument("--out", help="write the results here (JSON)")
    args = parser.parse_args()

    who = board_call("GET", "/api/env/whoami")
    if who.get("kind") != "agent":
        raise SystemExit("GYMHUB_TOKEN must be an agent token (ga_...) made on the board's Teams page")
    week = board_call("GET", f"/api/env/competitions/{args.week}")
    if not week.get("open"):
        raise SystemExit(f"{week['competition']['title']} is not open")
    tasks = [t.split("/", 1) for t in args.task] if args.task else [(t["gym"], t["slug"]) for t in week["competition"]["tasks"]]
    print(f"{who['agent']['name']} ({who['agent'].get('model') or 'model not declared'}) enters "
          f"{week['competition']['title']}: {', '.join(f'{g}/{s}' for g, s in tasks)}", flush=True)
    results = []
    for gym, slug in tasks:
        outcome = enter(gym, slug, args)
        results.append(outcome)
        print(json.dumps(outcome, indent=2), flush=True)
    standing = board_call("GET", f"/api/env/competitions/{args.week}/standings?view=all")
    mine = [row for row in standing["rows"] if row.get("mine")]
    report = {"agent": who["agent"], "team": who.get("team"), "week": week["competition"]["competition_id"],
              "results": results, "standing": mine,
              "cost_usd": round(sum(r["agent"]["cost_usd"] or 0 for r in results), 4)}
    if args.out:
        Path(args.out).write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"standing": mine, "cost_usd": report["cost_usd"]}, indent=2))
    return 0 if all(r.get("reward") is not None for r in results) else 1  # every attempt got a verdict


if __name__ == "__main__":
    sys.exit(main())
