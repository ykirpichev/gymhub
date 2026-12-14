"""Last 100 Seats. Shared deterministic practice, agent benchmark and weekly simulation."""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import re
import sys
from pathlib import Path

VERSION = "box-office-1"
LIMIT = 15
ROLES = ("queue", "holds", "checkout")
MODES = {"solo": ("You", "You", "You"), "pair": ("You", "You", "Theo"), "team": ("Iris", "Maya", "Theo")}
OPTIONS = {
    "queue": ("12 fans/s", "18 fans/s", "25 fans/s"),
    "holds": ("2 seconds", "4 seconds", "6 seconds"),
    "checkout": ("Direct · 24/s", "2s cache · 18/s", "Order ledger · 14/s"),
}
BRIEFS = {
    "queue": "Admit waiting fans for eight seconds. Fans blocked by sold-out holds leave the queue.",
    "holds": "Hold one seat per fan. Abandoned holds tie up inventory. A payment at expiry is too late.",
    "checkout": "Process ready payments in order. Direct charges every retry. The cache ignores retries within two seconds. The ledger ignores all retries.",
}
RULES = ("Two drops of 100 seats, 15 decisions total. Settings cost 1, 2 or 3 units from left to right. "
         "Stay within the shared cap. Each drop earns 0.35 points per sale, 10 for clean billing "
         "and 5 for a replay of the current settings after all three traces. Each duplicate costs 2 more points. "
         "Shipping locks that drop. Unshipped drops earn zero.")


def _bytes(*parts):
    return hashlib.sha256(":".join(map(str, (VERSION, *parts))).encode()).digest()


def commitment(edition, seed):
    return _bytes(edition, seed).hex()


def conditions(seed, wave):
    b = _bytes(seed, wave)
    # The encore changes both the load profile and which service is under pressure.
    number = int(seed, 16) if isinstance(seed, str) else seed
    kind = (number + (1 + b[0] % 2) * wave) % 3
    return dict(name=("Opening rush", "Slow wallets", "Retry storm")[kind],
                cap=(7, 8, 7)[kind] - b[1] % 2, delay=(1, 3, 1)[kind] + b[2] % 2,
                abandon=(27, 8, 13)[kind] + b[3] % 6, retry=(0, 12, 30)[kind],
                lag=(1, 2, 4)[kind], arrivals=[(42, 31, 24)[kind] + b[i] % 13 for i in range(4)])


def simulate(seed, wave, settings):
    """Eight one-second ticks. Releases precede admissions, then FIFO settlement."""
    c = conditions(seed, wave)
    rate, ttl, capacity = (12, 18, 25)[settings["queue"]], (2, 4, 6)[settings["holds"]], (24, 18, 14)[settings["checkout"]]
    window = (0, 2, 99)[settings["checkout"]]
    waiting = sold = duplicates = expired = blocked = admitted = 0
    holds, ticks = [], []
    for tick in range(8):
        expired += sum(end == tick and ready is not None for end, ready, _ in holds)
        holds = [h for h in holds if h[0] > tick]
        if tick < 4:
            waiting += c["arrivals"][tick]
        for _ in range(min(rate, waiting)):
            fan = admitted
            admitted += 1
            waiting -= 1
            if sold + len(holds) >= 100:
                blocked += 1
                continue
            b = _bytes(seed, wave, fan)
            ready = None if int.from_bytes(b[:4], "big") % 100 < c["abandon"] else tick + c["delay"] + b[4] % 2
            holds.append((tick + ttl, ready, int.from_bytes(b[5:9], "big") % 100 < c["retry"]))
        pending = []
        left = capacity
        for end, ready, retry in holds:
            if left and ready is not None and ready <= tick:
                sold += 1
                duplicates += int(retry and c["lag"] > window)
                left -= 1
            else:
                pending.append((end, ready, retry))
        holds = pending
        ticks.append(sold)
    return dict(sold=sold, duplicates=duplicates, expired=expired, blocked=blocked,
                waiting=waiting, held=len(holds), ticks=ticks)


def grade(metrics, verified):
    # Integer hundredths avoid unstable ties in standings.
    dupes = metrics["duplicates"]
    return max(0, 35 * metrics["sold"] + (1000 if not dupes else -200 * dupes) + 500 * verified)


def trace(c, role):
    if role == "queue":
        return f"Arrivals in seconds 1–4 were {', '.join(map(str, c['arrivals']))}. The line closes after second 8."
    if role == "holds":
        return f"Wallets take {c['delay']}–{c['delay']+1}s. About {c['abandon']}% of fans abandon their holds."
    if not c["retry"]:
        return "No payment retries in this drop."
    return f"About {c['retry']}% of paid orders retry after {c['lag']}s. A retry can bill the same fan twice."


def recommendation(c, role):
    if role == "queue":
        return 2, "I want to clear the line early. Check how many holds this consumes."
    if role == "holds":
        return 2, "Give slow wallets the largest buffer. Abandoned holds will also last longer."
    if c["retry"]:
        return 2, "Avoid duplicate charges, even if we have to slow the line."
    return 0, "No retries here. Maximize throughput."


def handoff(c, settings, role):
    """Cross-service review from current traces only. No access to simulated outcomes."""
    rate = (12, 18, 25)[settings["queue"]]
    ttl = (2, 4, 6)[settings["holds"]]
    capacity = (24, 18, 14)[settings["checkout"]]
    if role == "queue":
        if rate > capacity:
            return f"We admit {rate}/s but checkout can settle only {capacity}/s. A payment backlog can outlive a hold."
        return f"Checkout can handle the line. Only fans admitted in the first {8-c['delay']} seconds can pay in time."
    if role == "holds":
        if ttl <= c["delay"] + 1:
            return f"Some wallets need {c['delay']+1}s. A {ttl}s hold expires before they settle. Leave another second."
        if ttl == 6 and c["delay"] < 3:
            return "Four seconds covers the observed wallet times before queuing. Shorter holds release abandoned seats sooner."
        return "Wallets fit before queuing. Check the replay for expirations if the payment line backs up."
    window = (0, 2, 99)[settings["checkout"]]
    if c["retry"] and window < c["lag"]:
        return f"A retry arrives after {c['lag']}s. The current policy will bill that order twice."
    if not c["retry"] and window:
        return "No retries in this trace. Direct checkout processes 24 orders a second and uses one capacity unit."
    if c["lag"] <= 2 and window > 2:
        return "Our two-second cache covers these retries and processes four more orders each second than the ledger."
    return f"Retry protection fits this trace. The limit is {capacity} payments a second."


class Sale:
    def __init__(self, seed, mode):
        public = type(seed) is int and 1 <= seed <= 999999
        weekly = isinstance(seed, str) and re.fullmatch(r"[a-f0-9]{32}", seed)
        if not (public or weekly) or mode not in MODES:
            raise ValueError("Invalid case or mode")
        self.seed, self.mode = seed, mode
        self.owners = dict(zip(ROLES, MODES[mode]))
        self.settings = dict(queue=0, holds=0, checkout=0)
        self.history, self.drops = [], []
        self.traced, self.preview = set(), None

    @property
    def done(self):
        return len(self.drops) == 2 or len(self.history) == LIMIT

    @property
    def cost(self):
        return 3 + sum(self.settings.values())

    def actions(self):
        if self.done:
            return []
        actions = []
        for role in ROLES:
            if role not in self.traced:
                actions.append("trace " + role)
            if self.owners[role] != "You":
                choice, _ = recommendation(conditions(self.seed, len(self.drops)), role)
                if role not in self.traced or choice != self.settings[role]:
                    actions.append("delegate " + role)
            actions.extend(f"set {role} {i}" for i in range(3) if i != self.settings[role])
        if self.cost <= conditions(self.seed, len(self.drops))["cap"]:
            if self.preview is None:
                actions.append("replay")
            actions.append("ship")
        return actions

    def step(self, command):
        if command not in self.actions():
            raise ValueError("Unavailable decision")
        wave = len(self.drops)
        c = conditions(self.seed, wave)
        verb, *args = command.split()
        role = args[0] if args else "release"
        actor = self.owners.get(role, "Box office")
        if verb == "trace":
            self.traced.add(role)
            self.preview = None
            note = trace(c, role)
            if actor != "You":
                choice, why = recommendation(c, role)
                note += f" I suggest {OPTIONS[role][choice]}. {why}"
            else:
                actor = "Telemetry"
        elif verb in ("set", "delegate"):
            value = int(args[1]) if verb == "set" else recommendation(c, role)[0]
            self.settings[role] = value
            self.preview = None
            if verb == "set":
                actor = "You"
            note = f"{role.title()} set to {OPTIONS[role][value]}. Using {self.cost} of {c['cap']} units."
            if verb == "delegate":
                self.traced.add(role)
                note = trace(c, role) + " " + note
        else:
            metrics = simulate(self.seed, wave, self.settings)
            note = (f"{metrics['sold']} sold · {metrics['duplicates']} duplicate charges · "
                    f"{metrics['expired']} wallets timed out · {metrics['blocked']} blocked by full inventory.")
            if verb == "replay":
                self.preview = metrics
            else:
                verified = self.preview is not None and len(self.traced) == len(ROLES)
                points = grade(metrics, verified)
                self.drops.append(dict(metrics=metrics, points=points, verified=verified, settings=self.settings.copy(),
                                       name=c["name"], cap=c["cap"], traces=sorted(self.traced)))
                note = f"Drop {wave+1} locked at {points/100:g}/50. " + note
                self.traced.clear()
                self.preview = None
                if not self.done:
                    note += " The encore is live. Settings carried over. Traffic, capacity and evidence have changed."
        self.history.append(dict(command=command, role=role, actor=actor, note=note, wave=wave))

    def snapshot(self):
        c = conditions(self.seed, min(len(self.drops), 1))
        return dict(version=VERSION, seed=self.seed, mode=self.mode, limit=LIMIT, rules=RULES, options=OPTIONS,
                    briefs=BRIEFS, owners=self.owners, cap=c["cap"], cost=self.cost, settings=self.settings.copy(),
                    name=c["name"], actions=self.actions(), history=list(self.history), drops=list(self.drops),
                    traced=sorted(self.traced), preview=self.preview, done=self.done,
                    points=sum(d["points"] for d in self.drops),
                    suggestions={r: recommendation(c, r)[0] for r in self.traced if self.owners[r] != "You"},
                    reviews={r: handoff(c, self.settings, r) for r in ROLES}
                    if self.mode == "team" and len(self.traced) == 3 and not self.done else {})


def replay(seed, mode, commands):
    sale = Sale(seed, mode)
    for command in commands:
        sale.step(command)
    return sale


def control(seed):
    """Scripted team lead. Follow local recommendations, trimming the queue first to fit."""
    sale = Sale(seed, "team")
    while not sale.done:
        state = sale.snapshot()
        if "ship" in state["actions"] and len(sale.history) == LIMIT-1:
            sale.step("ship")
            break
        if len(state["traced"]) < 3:
            sale.step(next(a for a in state["actions"] if a.startswith("trace ")))
            continue
        desired = state["suggestions"]
        while sum(desired.values()) + 3 > state["cap"]:
            for role in ROLES:
                if desired[role]:
                    desired[role] -= 1
                    break
        change = next((r for r in ROLES if desired[r] != state["settings"][r]), None)
        if change:
            sale.step(f"set {change} {desired[change]}")
        else:
            sale.step("ship" if sale.preview else "replay")
    return sale


def practice(seed, mode, commands):
    if mode == "agent":
        if commands:
            raise ValueError("The scripted control takes no input")
        sale = control(seed)
    else:
        sale = replay(seed, mode, commands)
    state = sale.snapshot()
    if sale.done:
        state["alternatives"] = [best_settings(seed, i) for i in range(2)]
    if sale.done and mode != "agent":
        state["control"] = control(seed).snapshot()
    return state


def best_settings(seed, wave):
    """Hindsight for one drop in isolation, ignoring the cost of changing settings."""
    cap = conditions(seed, wave)["cap"]
    options = (dict(zip(ROLES, values)) for values in itertools.product(range(3), repeat=3)
               if sum(values) + 3 <= cap)
    candidates = ((setting, simulate(seed, wave, setting)) for setting in options)
    settings, metrics = max(candidates, key=lambda pair: grade(pair[1], True))
    return dict(settings=settings, metrics=metrics, points=grade(metrics, True))


def regrade(record):
    if record["version"] != VERSION or not isinstance(record["commands"], list):
        raise ValueError("Wrong benchmark version or invalid command list")
    if isinstance(record["seed"], str) and commitment(record["source"], record["seed"]) != record.get("commitment"):
        raise ValueError("Weekly case does not match its commitment")
    sale = replay(record["seed"], record["mode"], record["commands"])
    if not sale.done:
        raise ValueError("Unfinished run")
    return sale


def compare(records):
    """One independent practice export per case and mode. Regenerate the baseline."""
    cases = {}
    for record in records:
        sale = regrade(record)
        if record.get("source") != "practice" or type(sale.seed) is not int:
            raise ValueError("Compare practice runs only")
        case = cases.setdefault(sale.seed, {})
        if sale.mode in case:
            raise ValueError("Duplicate case and mode")
        case[sale.mode] = sale
    if len({frozenset(case) for case in cases.values()}) != 1:
        raise ValueError("Use the same modes on every case")
    for seed, case in cases.items():
        case["agent"] = control(seed)
    summary = {}
    for mode in next(iter(cases.values())):
        runs = [row[mode] for row in cases.values()]
        drops = [d for run in runs for d in run.drops]
        summary[mode] = dict(mean_points=round(sum(d["points"] for d in drops)/(100*len(runs)), 2),
                             mean_turns=round(sum(len(run.history) for run in runs)/len(runs), 2),
                             sold=sum(d["metrics"]["sold"] for d in drops),
                             duplicates=sum(d["metrics"]["duplicates"] for d in drops),
                             missed_drops=2*len(runs)-len(drops))
    return {"version": VERSION, "cases": sorted(cases), "summary": summary}


collaboration = practice  # The guest Python worker uses this entry point for mode-based games.


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--mode", choices=MODES, default="team")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--stdio", action="store_true", help="Read one legal command per line and emit a JSON view each turn")
    action.add_argument("--replay", type=Path, help="Regrade an exported run")
    action.add_argument("--compare", nargs="+", type=Path, help="Compare matched practice exports")
    args = parser.parse_args()
    if not 1 <= args.seed <= 999999:
        parser.error("Choose a seed from 1 to 999999")
    if args.replay or args.compare:
        try:
            if args.compare:
                print(json.dumps(compare(json.loads(path.read_text()) for path in args.compare), indent=2))
                return
            sale = regrade(json.loads(args.replay.read_text()))
        except (ValueError, TypeError, OSError, KeyError) as exc:
            parser.error(str(exc))
    elif args.stdio:
        sale = Sale(args.seed, args.mode)
        while not sale.done:
            print(json.dumps(sale.snapshot()), flush=True)
            line = sys.stdin.readline()
            if not line:
                break
            try:
                sale.step(line.strip())
            except ValueError:
                break
        if not sale.done:
            print(json.dumps({**sale.snapshot(), "done": True, "forfeit": True, "points": 0, "actions": []}))
            return
    else:
        sale = control(args.seed)
    print(json.dumps(sale.snapshot()))


if __name__ == "__main__":
    main()
