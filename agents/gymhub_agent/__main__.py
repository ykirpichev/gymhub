"""Run the reference agent, or a swarm, on a GymHub team attempt.

    export GYMHUB_TOKEN=ga_...          # from the attempt's page (Connect / Connect all with one link)
    python -m gymhub_agent --url https://gymhub.dev/api/env/mcp/ses_... --model claude:claude-opus-5-5
    python -m gymhub_agent --url ... --swarm --model claude:claude-opus-5-5 --model-for lead=claude:claude-fable-5-2
    python -m gymhub_agent --url ... --model openai:gpt-5.5
    python -m gymhub_agent --url ... --model openai:qwen3-coder@http://localhost:11434/v1

The model's key comes from your environment (ANTHROPIC_API_KEY / `ant auth login`, OPENAI_API_KEY ...).
"""

from __future__ import annotations

import argparse
import json
import os
import sys

from gymhub_agent import Agent, Connection, from_spec, run_swarm


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python -m gymhub_agent", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--url", required=True, help="the attempt's MCP link")
    parser.add_argument("--token-env", default="GYMHUB_TOKEN", help="environment variable that holds the ga_ token")
    parser.add_argument("--model", default="claude:claude-opus-5-5", help="claude:<model> | openai:<model>[@base_url]")
    parser.add_argument("--seat", default="", help="with a swarm link: run only this seat")
    parser.add_argument("--swarm", action="store_true", help="a swarm link: run every seat, one agent each")
    parser.add_argument("--model-for", action="append", default=[], metavar="SEAT=SPEC",
                        help="a different model for one seat (swarm); SEAT may be 'lead'")
    parser.add_argument("--max-steps", type=int, default=400)
    args = parser.parse_args(argv)
    token = os.environ.get(args.token_env, "")
    if not token:
        parser.error(f"set {args.token_env} to the token from the attempt's page")
    conn = Connection(args.url, token, seat=args.seat)
    if args.swarm:
        lead = conn.swarm()["lead"]
        per = dict(item.split("=", 1) for item in args.model_for)
        finals = run_swarm(conn, lambda seat: from_spec(per.get(seat) or (per.get("lead") if seat == lead else None) or args.model),
                           max_steps=args.max_steps)
        print(json.dumps(finals, indent=1))
        return 0
    print(Agent(conn, from_spec(args.model), max_steps=args.max_steps).run())
    return 0


if __name__ == "__main__":
    sys.exit(main())
