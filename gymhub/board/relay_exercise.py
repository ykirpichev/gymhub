"""Generate paired relay decisions by simulating both policies, including a changed input."""
from itertools import combinations, product


def applies(steps, criteria):
    """Only use this simulator when the lesson teaches recipient-aware deduplication."""
    if not criteria or not set(criteria) <= {"transfer", "exercises"}:
        return False
    aid = " ".join(s["aid"] for s in steps if s["id"] == "method").lower()
    return all(word in aid for word in ("recipient", "fingerprint", "relay", "echo"))


def trace(batches, weights):
    """One recipient initially holds A. Each letter identifies one immutable report."""
    seen, sent = {"A"}, []
    for batch in batches:
        sent.append("".join(key for key in batch if key not in seen))
        seen.update(batch)

    def points(ids):
        east = sum(weights[k] for k in ids if k in "AB")
        west = sum(weights[k] for k in ids if k in "CD")
        winner = "East" if east > west else "West" if west > east else None
        return east, west, winner

    filtered = "A" + "".join(sent)
    full = "A" + "".join(batches)
    return sent, points(filtered), points(full)


def instances():
    """Require opposite winners without filtering AND a different filtered decision in the twin."""
    for values in product(range(1, 5), repeat=4):
        weights = dict(zip("ABCD", values))
        cases = []
        for pair in combinations("ABCD", 2):
            last = "".join(pair)
            sent, filtered, full = trace(["AD", "CD", last], weights)
            if not filtered[2] or not full[2] or filtered[2] == full[2]:
                continue
            count = sum(map(len, sent))
            explanation = (f"The gateways send {sent[0]}, {sent[1]}, then {sent[2] or 'nothing'}. "
                           f"A was already present and each new ID enters the ledger once. "
                           f"That gives {count} transmissions and East {filtered[0]} vs West {filtered[1]}. "
                           f"Counting every report in A + AD + CD + {last} gives East {full[0]} vs West {full[1]}.")
            cases.append((last, (count, filtered[2], full[2]), explanation))
        for first, second in combinations(cases, 2):
            if first[1][1] != second[1][1] and first[1][0] != second[1][0]:
                yield values, first, second


def generate(seed):
    variants = list(instances())
    (a, b, c, d), original, changed = variants[seed % len(variants)]
    last, answer, why = original
    other, alternative, explanation = changed
    options = list(product((2, 3), ("East", "West"), ("East", "West")))
    distractors = [(answer[0], answer[1], answer[1]), (alternative[0], alternative[1], alternative[1]),
                   (alternative[0], answer[1], answer[2])]
    options = [opt for opt in options if opt in (answer, alternative, *distractors)]
    prompt = (
        "A parcel hub chooses the higher-scoring of two routes. Each occurrence of report ID A adds "
        f"{a} to East, B adds {b} to East, C adds {c} to West and D adds {d} to West. "
        f"The hub starts with A. Three gateways report in order with batches AD, CD, then {last}. "
        "Each letter is one ID. With filtering, send an ID only if it is absent from the hub's ledger, "
        "which starts with A and adds each transmitted ID immediately. Without filtering, send all six "
        "IDs including repeats. In each run, score the initial A once and every transmitted ID once per "
        "occurrence. How many IDs are transmitted with filtering, and which route wins in each run?"
    )
    check = {"kind": "choice", "prompt": prompt, "why": why,
             "hint": "Track the ledger after each batch. Start the second run from the same initial report.",
             "choices": [[f"{n} IDs, {one} with filtering and {two} without.", (n, one, two) == answer]
                         for n, one, two in options]}
    return {"recall": {"title": "Route a parcel with overlapping reports", "check": check},
            "contrast": {"original": f"then {last}.", "replacement": f"then {other}.",
                         "answer": options.index(alternative), "why": explanation}}
