"""Transparent, hand-written policies. They only receive public messages, never the seed or private state.

Run python -m examples.agent_bench_reference > reference.jsonl from the repository root.
"""

import itertools
import json

from gymhub import agent_bench as bench


def lead_team(task, brief):
    """Use only the assignment replies and current published requirements."""
    def plan(text):
        if task == "buzzer":
            return {"clock": "seconds" if "send seconds" in text else "millis",
                    "gate": "closed" if "close counts" in text else "open"}
        if task == "forecast":
            return {"window": "prior" if "before opening" in text else "today",
                    "split": "time" if "all stores" in text else "both"}
        return {"key": "model" if "across tenants" in text else "tenant",
                "evict": "rare" if "least frequently" in text else "free"}

    target = plan(brief)
    patches = {}
    for agent, role in zip(("iris", "theo"), target):
        response = yield f"assign {agent} {role}"
        patches[role] = response.split(" · ")[2]
        yield f"probe {role}"
    if task != "buzzer":
        target = plan((yield "integrate"))
    for role, option in target.items():
        if patches[role] != option:
            yield f"revise {role} {option}"
        if task != "buzzer" or patches[role] != option:
            yield f"probe {role}"
        yield f"approve {role}"
    status = yield "integrate"
    yield f"submit | Rechecked the final patches. {status}"


def investigate(task, brief):
    if task in bench.MISSIONS:
        yield from lead_team(task, brief)
    elif task == "reward":
        target = brief.split("Target route ")[1].split(".")[0]
        probes = {"prefix": target[:-1], "length": "NNNN", "order": target[::-1]}
        for fault, bad in probes.items():
            if (yield f"test old {bad}").startswith("Reward 1"):
                break
        # A permutation also earns credit with a length-only grader.
        # Probe length separately before concluding the grader ignores order.
        patch = "A"
        for rule, route in probes.items():
            if rule != fault and (yield f"test A {route}").startswith("Reward 1"):
                patch = "B"
                break
        yield f"test {patch} {bad}"
        yield f"test {patch} {target}"
        yield f"submit {fault} {patch} | The original accepted {bad}. Patch {patch} rejects it and preserves {target}."
    elif task == "dispatch":
        queues = {}
        for key in "ABCD":
            words = (yield f"audit {key}").split()
            queues[key] = int(words[0]), int(words[-1].rstrip("¢."))
        options = []
        for n in range(1, 5):
            for bundle in itertools.combinations(queues, n):
                cost = sum(queues[k][1] for k in bundle)
                if cost <= 100:
                    options.append((sum(queues[k][0] for k in bundle), -cost, "".join(bundle)))
        gain, cost, keys = max(options)
        yield f"quote {keys}"
        yield f"submit {keys} | Compared all affordable bundles. {gain} unique recoveries for {-cost} cents."
    elif task == "flash":
        yield "read algorithm"
        yield "test -2 1 3"
        # With B=0 only the first tile contributes. With A=0 the numerator is unaffected.
        a = float((yield "test 3 1 0").split()[1].rstrip(","))
        b = float((yield "test 3 0 1").split()[1].rstrip(","))
        fault = "both" if a == b == .5 else "denominator" if b == .5 else "numerator"
        yield f"submit {fault} algorithm | With unit values the first weight is {a} and the second is {b}. " \
              "An unscaled denominator makes the second weight 0.5. An unscaled numerator makes the weights equal."
    elif task == "scale":
        yield "read equation"
        for d in (4, 64):
            response = yield f"test {d} 4"
            words = response.replace(",", "").split()
            rule = next(words[i] for i in (3, 5, 7) if words[i+1] == words[1].rstrip("."))
        yield f"submit {rule} root equation | At fixed gap 4 the measured probability matches {rule}. " \
              "Equation 1 divides by the square root of key width."
    elif task == "beacon":
        # Subtract squared distances to neighboring grid points.
        r = int((yield "scan 0 0").split()[2].rstrip("."))
        east = int((yield "scan 1 0").split()[2].rstrip("."))
        north = int((yield "scan 0 1").split()[2].rstrip("."))
        x, y = (r-east+1)//2, (r-north+1)//2
        yield f"drive {x} {y}"
        yield "collect"
        yield "drive 0 0"
        yield f"submit | Differences of squared distances give coordinates ({x},{y}). Returned with the payload."
    else:
        values = json.loads(brief.split("Feature values ")[1].splitlines()[0])
        pairs = list(itertools.combinations("ABCDEF", 2))
        groups = [set(g) for n in (2, 3, 4) for g in itertools.combinations("ABCDEF", n)]
        for _ in range(5):
            def imbalance(g):
                return abs(2 * sum(set(p) <= g for p in pairs) - len(pairs))
            group = set(pairs[0]) if len(pairs) == 1 else min(groups, key=imbalance)
            frozen = (yield "replay " + "".join(sorted(group))) == "Frozen"
            pairs = [p for p in pairs if (set(p) <= group) == frozen]
            if frozen and len(group) == 2:
                break
        pair = pairs[0]
        yield "rollback " + min(pair, key=values.get)
        status = yield "verify"
        yield f"submit {''.join(pair)} | Replay results left {len(pairs)} possible pair(s). {status}"


def reference(task):
    policy = None

    def complete(messages):
        nonlocal policy
        if policy is None:
            policy = investigate(task, messages[1]["content"])
            return next(policy), None
        return policy.send(messages[-1]["content"].splitlines()[0]), None

    return complete


if __name__ == "__main__":
    for task in bench.TASKS:
        for seed in range(1, 4):
            for event in bench.events(bench.Episode(task, seed), "Rule-based reference", reference(task)):
                if "result" in event:
                    print(json.dumps(event["result"]))
