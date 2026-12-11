"""A scripted stand-in for a model: plays a team attempt by the rules of the GymHub tools, with each
card's fix given in advance. It checks the plumbing (connect, take a card, work in the workspace, ask
to merge, review, submit) without a model or a key, and costs nothing. It is not a solver.

    policy = Policy(fixes={"scheduler": "bash fix_scheduler.sh"})
    agent = Agent(conn, ScriptedModel(policy))

`next(history)` sees only the tool calls made so far ([{"name", "args", "text", "error"}]), so the same
policy also drives other harnesses through a stub model server (examples/agent-clients/stub_model.py).
"""

from __future__ import annotations

import time

from gymhub_agent.mcp import data

BUSY = ("queued", "checking", "awaiting_review")


def _call(name, **args):
    return ("call", name, args)


def _done(text):
    return ("text", text, {})


class Policy:
    def __init__(self, fixes: dict[str, str], stay: bool = False, poll_s: float = 3, wait_s: float = 4, max_idle_polls: int = 2,
                 sleep=time.sleep):
        self.fixes, self.stay, self.poll_s, self.wait_s, self.max_idle = fixes, stay, poll_s, wait_s, max_idle_polls
        self.sleep = sleep

    def next(self, history: list[dict]):
        if not history:
            return _call("team")
        last = history[-1]
        if "The attempt is over" in last["text"] or "attempt is over" in last["text"]:
            return _done("The attempt is over.")
        if not last["error"] and "Call this again in" in last["text"]:  # the workspace is starting
            self.sleep(self.wait_s)
            return _call(last["name"], **last["args"])
        team = next((data(h["text"]) for h in history if h["name"] == "team" and not h["error"]), None) or {}
        lead = "lead" in (team.get("your_roles") or [])
        at, inbox = next(((i, data(h["text"])) for i, h in reversed(list(enumerate(history))) if h["name"] == "inbox" and not h["error"]),
                         (-1, None))
        todo = (inbox or {}).get("todo") or []

        # messages first (each is shown once): answer an instruction from its sender so they see it was read.
        for item in todo:
            if item.get("kind") == "message" and item.get("instruction") and item.get("by"):
                if not any(h["name"] == "message" and item.get("message", "") in str(h["args"].get("text")) for h in history):
                    return _call("message", to=item["by"], text=f"Got it ({item.get('message', '')}): {str(item.get('text') or '')[:120]}")

        # reviews first: they unblock teammates. Approve only what its merge check says works for its card.
        for item in todo:
            if item.get("kind") == "review" and item.get("may_approve"):
                n = item.get("n")
                if any(h["name"] == "review" and h["args"].get("request") == n for h in history):
                    continue
                if not any(h["name"] == "diff" and h["args"].get("request") == n for h in history):
                    return _call("diff", request=n)
                if last["name"] != "team":
                    return _call("team")
                request = next((r for r in (data(last["text"]) or {}).get("requests") or [] if r.get("n") == n), {})
                checks = request.get("check") or {}
                part = f"part_{request.get('card') or item.get('card')}"
                good = checks.get(part, 1) == 1 if part in checks else not any(v == 0 for v in checks.values())
                return _call("review", request=n, approve=good,
                             comment="Scripted reviewer: " + ("its check passes for the card." if good else f"its check fails {part}."))

        card, taken = self._card(history)
        if card:
            since = max([taken] + [i for i in range(taken, len(history)) if history[i]["name"] == "sync_main" and not history[i]["error"]])
            ran = next((i for i in range(since, len(history)) if history[i]["name"] == "run" and history[i]["text"].startswith("exit 0")), None)
            asked = next((i for i in range(since, len(history)) if history[i]["name"] == "request_merge" and not history[i]["error"]), None)
            if ran is None:
                if card not in self.fixes:
                    return _call("give_back", card=card, note="The scripted agent has no fix for this card.")
                return _call("run", command=self.fixes[card], timeout=180)
            if asked is None:
                return _call("request_merge", card=card, changed=f"the fix for {card}", checked="ran the card's fix script; exit 0",
                             left="nothing")
            state = self._request_state(history, card, asked)
            if state == "conflict" and sum(h["name"] == "sync_main" for h in history[taken:]) < 3:
                return _call("sync_main")  # main moved under us: bring it in, redo the fix, ask again
            if state in ("rejected", "conflict", "regressed", "error", "over_budget", "no_change"):
                return _call("give_back", card=card, note=f"My request came back ({state}); a person should look.")
            if last["name"] == "inbox":  # the inbox does not list a card under review: see the request itself
                return _call("team")
            self.sleep(self.poll_s)
            return _call("inbox", after=0)
        if at < 0 or history[-1]["name"] not in ("inbox", "team"):
            return _call("inbox")
        pick = next((item for item in todo if item.get("kind") in ("card", "open_card")), None)
        if pick:
            return _call("take_card", card=pick["card"])
        if lead:
            if last["name"] != "team":
                return _call("team")
            now = data(last["text"]) or {}
            cards, requests = now.get("cards") or [], now.get("requests") or []
            if cards and all(c.get("state") == "done" for c in cards) and not any(r.get("state") in BUSY for r in requests):
                return _call("submit_main")
        idle = 0
        for h in reversed(history):
            if h["name"] in ("inbox", "team"):
                idle += h["name"] == "inbox"
                continue
            break
        reviewer = "reviewer" in (team.get("your_roles") or [])
        if not self.stay and not lead and not reviewer and idle >= self.max_idle:
            return _done("No card is left for me. Done.")
        self.sleep(self.poll_s)
        return _call("inbox")

    @staticmethod
    def _request_state(history, card: str, asked: int) -> str:
        """The state of the newest request for `card`, as the latest `team` after the request shows it."""
        for h in reversed(history[asked + 1:]):
            if h["name"] == "team" and not h["error"]:
                now = data(h["text"]) or {}
                mine = [r for r in now.get("requests") or [] if r.get("card") == card and r.get("by") in (now.get("you"), None)]
                return str(mine[-1].get("state") or "") if mine else ""
        return ""

    def _card(self, history):
        """The card this agent works now (taken, not yet landed or given back) and where it was taken."""
        for i in range(len(history) - 1, -1, -1):
            h = history[i]
            if h["name"] == "give_back":
                return None, -1
            if h["name"] == "take_card" and not h["error"]:
                card = str(h["args"].get("card"))
                asked = next((j for j in range(i, len(history)) if history[j]["name"] == "request_merge" and not history[j]["error"]), None)
                if asked is not None and self._request_state(history, card, asked) == "merged":
                    return None, -1
                return card, i
        return None, -1


class SoloPolicy:
    """The same for a single task (gymhub/envtasks/solo_mcp.py): read the task, run its fix, submit."""

    def __init__(self, fix: str, wait_s: float = 4, sleep=time.sleep):
        self.fix, self.wait_s, self.sleep = fix, wait_s, sleep

    def next(self, history: list[dict]):
        if not history:
            return _call("task")
        last = history[-1]
        if "attempt is over" in last["text"]:
            return _done("Submitted. The attempt is over.")
        if not last["error"] and "Call this again in" in last["text"]:
            self.sleep(self.wait_s)
            return _call(last["name"], **last["args"])
        if not any(h["name"] == "run" and h["text"].startswith("exit 0") for h in history):
            if sum(h["name"] == "run" for h in history) >= 3:
                return _done("The fix does not run here; giving up.")
            return _call("run", command=self.fix, timeout=300)
        return _call("submit")
