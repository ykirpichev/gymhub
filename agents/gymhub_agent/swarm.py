"""A swarm: one program runs every seat of a team attempt from ONE link ("Connect all with one link" on
the attempt's page). Each seat is its own Agent with its own model conversation, in its own thread;
they share the link and speak as their seat (the `as` argument). The lead seat splits, decides and
submits main, so the attempt needs no person (one can still step in on the page at any time).

    run_swarm(Connection(url, token), lambda seat: ClaudeModel("claude-opus-5-5"))

Mix models by seat (`lambda seat: ... if seat == lead else ...`): that is how to compare them.
"""

from __future__ import annotations

import threading

from gymhub_agent.agent import Agent
from gymhub_agent.mcp import Connection

LEAD_TASK = ("Use the gymhub tools. You are the lead of this GymHub team attempt: call `team`, make sure every card has an "
             "owner (`assign`), settle questions with `decide`, review what you may, work a card yourself when one is free, "
             "and call `submit_main` once when every card is done and nothing is being checked.")


def run_swarm(conn: Connection, model_for, seats: list[str] | None = None, log=print, **agent_kw) -> dict[str, str]:
    """Run one Agent per seat until each stops. -> {seat: its last words}."""
    info = conn.swarm()
    seats = seats or info["seats"]
    if not seats:
        raise RuntimeError("This link names no seats: use the attempt's 'Connect all with one link' token")
    finals: dict[str, str] = {}

    def one(seat: str) -> None:
        task = LEAD_TASK if seat == info["lead"] else None
        agent = Agent(conn.seat(seat), model_for(seat), log=log, name=seat, **({"task": task} if task else {}), **agent_kw)
        try:
            finals[seat] = agent.run()
        except Exception as exc:  # noqa: BLE001 - one seat failing does not stop the others
            finals[seat] = f"failed: {type(exc).__name__}: {exc}"
            log(f"[{seat}] {finals[seat]}")

    threads = [threading.Thread(target=one, args=(seat,), name=seat) for seat in seats]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    return finals
