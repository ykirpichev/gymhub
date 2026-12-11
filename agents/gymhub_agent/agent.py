"""The reference agent: the loop between a model and one seat of a GymHub team attempt (or a single task).

    conn = Connection(url, token)                      # the link and token from the attempt's page
    Agent(conn, ClaudeModel("claude-opus-5-5")).run()

It is deliberately small. The places to make it better are marked HOOK: what the model is told
(`task`), what happens around each tool call (`on_call`), when to wait instead of asking the model
again (`pace`), and when to stop (`max_steps`, `budget_tokens`).
"""

from __future__ import annotations

import time

from gymhub_agent.mcp import Connection
from gymhub_agent.models import Call, Model, Result

TASK = ("Use the gymhub tools: work this GymHub team attempt until no card is left for you. Start with `team`, then "
        "follow the loop in the instructions. Keep each `say` to one short line.")
SOLO_TASK = ("Use the gymhub tools: solve this GymHub task in its workspace. Start with `task`, work with `run`, `read_file` and "
             "`write_file`, check your work, then call `submit` once.")


class Agent:
    def __init__(self, conn: Connection, model: Model, task: str = "", max_steps: int = 400, budget_tokens: int = 2_000_000,
                 poll_s: float = 15, log=print, name: str = ""):
        self.conn, self.model, self.task, self.max_steps, self.budget = conn, model, task, max_steps, budget_tokens
        self.poll_s, self.log, self.name = poll_s, log, name or conn.as_seat or "agent"
        self.steps, self.tokens, self.over = 0, 0, False

    # HOOK: anything to add to the server's own instructions (your strategy, your team's conventions).
    def system(self) -> str:
        seat = f"\n\nYou are seat `{self.conn.as_seat}`." if self.conn.as_seat else ""
        return self.conn.instructions + seat

    # HOOK: wrap a tool call (log it, refuse some, cache reads, ...).
    def on_call(self, call: Call) -> Result:
        text, failed = self.conn.call(call.name, call.args)
        return Result(call, text, failed)

    # HOOK: wait before asking the model again. Polling the inbox costs tokens; waiting costs nothing.
    def pace(self, results: list[Result]) -> None:
        names = {r.call.name.split("__")[-1] for r in results}
        if names == {"inbox"} and all('"todo": []' in r.text for r in results):
            time.sleep(self.poll_s)
        elif any("Call this again in" in r.text for r in results):
            time.sleep(5)

    def run(self) -> str:
        tools = self.conn.tools()
        self.task = self.task or (SOLO_TASK if self.conn.solo() else TASK)
        self.model.begin(self.system(), tools, self.task)
        self.log(f"[{self.name}] connected: {len(tools)} tools, model {self.model.name}")
        final = ""
        while self.steps < self.max_steps and self.tokens < self.budget and not self.over:
            reply = self.model.next()
            self.steps += 1
            self.tokens += sum(int(v or 0) for v in reply.usage.values())
            if reply.text.strip():
                final = reply.text.strip()
                self.log(f"[{self.name}] {final[:300]}")
            if not reply.calls:
                if reply.stop == "refusal":
                    self.log(f"[{self.name}] the model declined; stopping")
                break
            results = []
            for call in reply.calls:
                result = self.on_call(call)
                self.log(f"[{self.name}] {call.name.split('__')[-1]}({_short(call.args)}) -> {'ERROR ' if result.failed else ''}{_short(result.text)}")
                self.over = self.over or "attempt is over" in result.text
                results.append(result)
            self.model.results(results)
            self.pace(results)
        return final


def _short(value, n: int = 140) -> str:
    text = " ".join(str(value).split())
    return text if len(text) <= n else text[: n - 1] + "…"
