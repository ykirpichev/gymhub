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


def multicast(north, south, batches):
    """Trace two recipients independently. Everyone receives each broadcast in full."""
    ledgers = (set(north), set(south))
    shared = ledgers[0] & ledgers[1]
    relayed = set()
    trace = []
    for batch in batches:
        packet = set(batch) - shared - relayed
        echoes = [packet & ledger for ledger in ledgers]
        trace.append(tuple("".join(sorted(ids)) for ids in (packet, *echoes)))
        for ledger in ledgers:
            ledger.update(packet)
        relayed.update(packet)
    return trace


def recipient_task(seed):
    """Cross two inventories with two histories. Global ID sets and counts cannot tell them apart."""
    # Randomize the identifiers without changing the causal structure.
    import random

    letters = list("ABCDEFGH")
    random.Random(seed).shuffle(letters)
    a, b, c, d, e, f, g, h = letters
    north = "".join(sorted((a, b, c, d)))
    final = "".join(sorted(letters))
    middle = f + g
    variants = {}
    for common, early in product((a, b), (c, d)):
        south, first = "".join(sorted((common, e))), early + f
        trace = multicast(north, south, [first, middle, final])
        packet, duplicates, other = trace[-1]
        if (len(packet) != 4 or len(duplicates) != 2 or other != e
                or any(key in packet for key in common + early + f + g)):
            raise ValueError("Relay history does not distinguish the two recipients")
        why = (f"Both stores start with {common}, so it stays out. Gateway 1 sends {trace[0][0]}. "
               f"Gateway 2 skips {f}, already broadcast, and sends {trace[1][0]}. "
               f"Gateway 3 therefore sends {packet}. North already has {duplicates}, "
               f"which South needs. Only South already has {e}, and neither store has {h}.")
        variants[south, first] = (duplicates, why)
    keys = list(variants)
    answers = sorted(answer for answer, _ in variants.values())
    if len(set(answers)) != 4:
        raise ValueError("A shortcut survives the inventory or history change")
    south, first = keys[0]
    answer, why = variants[south, first]
    prompt = (
        f"Two stores sync parcel scans. Each letter is one scan ID. North starts with {north} "
        f"and South starts with {south}. Three gateways take turns with batches {first}, {middle}, "
        f"then {final}. A gateway broadcasts an ID to BOTH stores exactly when at least one store "
        "initially lacked it and no earlier gateway broadcast it. Deliveries arrive before the next turn. "
        "North must ignore any incoming scan it already has. Which IDs in the third broadcast "
        "must North ignore?"
    )
    check = {"kind": "choice", "prompt": prompt, "why": why,
             "hint": "Keep the two starting inventories separate. Cross out earlier broadcasts before checking North.",
             "choices": [[f"{pair[0]} and {pair[1]}", pair == answer] for pair in answers]}

    def change(key, old, new):
        alternative, explanation = variants[key]
        return {"original": old, "replacement": new, "answer": answers.index(alternative), "why": explanation}

    return {"recall": {"title": "Prevent duplicate parcel scans", "check": check},
            "contrast": change(keys[2], "South starts with " + south, "South starts with " + keys[2][0]),
            "history": change(keys[1], "batches " + first, "batches " + keys[1][1])}
