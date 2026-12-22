---
id: rattle
title: Rattle
publish: upload
langs: rattle
gpu: false
---

Trial.

# 1 · Trial

## Two answers from one pass
id: loop_fusion
minutes: 12
summary: Merge two loops into one and keep a separate contract for each answer.
concepts: loop fusion, optimization, contracts, loop invariant

A monitor asks two questions about the same readings: was any of them above the limit, and what was the highest? The clear program has two functions, each with its own loop. For a long list, reading the data twice costs time, so you merge the loops. This is called **loop fusion**. The body gets faster and harder to read. The contract doesn’t have to change at all.

```rattle
#[total]
fn above_peak(data: &[u8], limit: u8) -> (bool, u8)
    ensures busy { result.0 ≡ specs.any_above limit data.now }
    ensures top { result.1 ≡ specs.peak data.now }
{
    let mut busy = false;
    let mut top = 0;
    for &x in data {
        if x > limit {
            busy = true;
        }
        if x > top {
            top = x;
        }
    }
    (busy, top)
}

#[unconfined]
fn main() {
    println!("{:?}", above_peak(&[30, 90, 40], 80));
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, max
from native.Bool use ltb
from std.Bool use Bool, cond, false, true
from std.List use List, [], ◌∷◌

abbrev pub any_above : ℕ → List ℕ → Bool
any_above _ [] = false
any_above limit (x ∷ rest) = cond (ltb limit x) true (any_above limit rest)

abbrev pub peak : List ℕ → ℕ
peak [] = 0
peak (x ∷ rest) = max x (peak rest)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌, max
from std.Bool use cond, true
from Rattle.dock.crate.given use above_peak-given
from Rattle.dock.specs use any_above, peak

abbrev pub above_peak {𝓁} : above_peak-given {𝓁, _}
above_peak = record {
  loop-x = λ now.
      (cond now.busy true (any_above now.limit now.x-iterator) ≡ any_above now.limit now.data.now)
      × (max now.top (peak now.x-iterator) ≡ peak now.data.now);
}
```

**Expected output**

```text
(true, 90)
```

**Step by step**

1. `any_above` and `peak` are defined separately. Each is the obvious description of one answer.
2. The function returns a pair, and each clause speaks about one part of it: `result.0` and `result.1`.
3. The invariant is the “and” of the two invariants that the separate loops would have. Neither half mentions the other’s variable.
4. `cond now.busy true (...)` reads: if `busy` is already set, the answer is true, and otherwise it depends on the rest.

**When fusion goes wrong.** The two loops didn’t interact, and the merged one must not either. These are the usual mistakes:

| Mistake | What happens |
|---|---|
| An early `return` or `break` for one answer | The other answer misses the remaining items |
| `else if` between two tests that aren’t exclusive | One item can’t count for both |
| One answer used before the pass has ended | It is computed from only a part of the data |

A review often misses them, because each half looks right on its own. In the proof, the half of the invariant that is affected fails.

**Predict** · Suppose the loop body ended with `if busy { return (busy, top); }`. Which clause fails?

<details><summary>Show the reasoning</summary>

`top`. For `[90, 95]` and a limit of 80, the function would return 90 as the highest reading. The clause `busy` still holds.

</details>

## Find the range in one pass
id: range_one_pass
difficulty: medium
minutes: 18
summary: Repair a merged loop that forgets one of its two answers and write its invariant.
concepts: loop fusion, minimum, maximum, loop invariant

The **range** of some readings is the highest minus the lowest. For `[30, 90, 40]` it is 60. An empty list has range 0.

Somebody merged the loops for the highest and the lowest reading into one. For `[30, 90, 40]` it returns 50, and for `[1, 2, 3]` it returns 0.

The contract uses two separate definitions, `peak` and `low`. Repair the body and complete the invariant, which so far covers only the highest reading.

### Hints
- Follow `[30, 90, 40]` through the loop. Which variable never sees the 30?
- One reading can be both the highest and the lowest so far. Can both tests succeed for it?
- The second half of the invariant looks like the first, with `min`, `now.low` and `low`. Join the halves with `×` and put each in parentheses.

### Starter
```rattle
#[total]
pub fn solve(data: &[u8]) -> u8
    ensures { result ≡ specs.peak data.now - specs.low data.now }
{
    let mut high = 0;
    let mut low = 255;
    for &x in data {
        if x > high {
            high = x;
        } else if x < low {
            low = x;
        }
    }
    if high < low { 0 } else { high - low }
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, max, min
from std.List use List, [], ◌∷◌

abbrev pub peak : List ℕ → ℕ
peak [] = 0
peak (x ∷ rest) = max x (peak rest)

abbrev pub low : List ℕ → ℕ
low [] = 255
low (x ∷ rest) = min x (low rest)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌, max, min
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use low, peak

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. max now.high (peak now.x-iterator) ≡ peak now.data.now;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌≤◌
from std.List use List, [], ◌∷◌
from Rattle.dock.specs use low
from Rattle.core.specs.Lemmas.Auto use auto

-- The loop starts with 255, which is never too small
pub low-fits : (xs : List ℕ) → low xs ≤ 255
low-fits [] = grind
low-fits (x ∷ rest) = grind (low-fits rest)

pub ruleset default_tactic = (auto, low-fits)
```

### Solution
```rattle
#[total]
pub fn solve(data: &[u8]) -> u8
    ensures { result ≡ specs.peak data.now - specs.low data.now }
{
    let mut high = 0;
    let mut low = 255;
    for &x in data {
        if x > high {
            high = x;
        }
        if x < low {
            low = x;
        }
    }
    if high < low { 0 } else { high - low }
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, max, min
from std.List use List, [], ◌∷◌

abbrev pub peak : List ℕ → ℕ
peak [] = 0
peak (x ∷ rest) = max x (peak rest)

abbrev pub low : List ℕ → ℕ
low [] = 255
low (x ∷ rest) = min x (low rest)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌, max, min
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use low, peak

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. (max now.high (peak now.x-iterator) ≡ peak now.data.now)
      × (min now.low (low now.x-iterator) ≡ low now.data.now);
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌≤◌
from std.List use List, [], ◌∷◌
from Rattle.dock.specs use low
from Rattle.core.specs.Lemmas.Auto use auto

-- The loop starts with 255, which is never too small
pub low-fits : (xs : List ℕ) → low xs ≤ 255
low-fits [] = grind
low-fits (x ∷ rest) = grind (low-fits rest)

pub ruleset default_tactic = (auto, low-fits)
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(data):
    return max(data) - min(data) if data else 0

def cases():
    return [dict(zip(['data'], values)) for values in [
        ([30, 90, 40],),
        ([],),
        ([5],),
        ([1, 2, 3],),
        ([3, 2, 1],),
        ([0, 255],),
        ([255, 255],),
        ([0],),
    ]]

def build():
    return Problem(slug="range_one_pass", title='Find the range in one pass', difficulty="medium",
                   summary='Repair a merged loop that forgets one of its two answers and write its invariant.',
                   params=['data'], reference=reference, functional_cases=cases)
```

### Editorial
With `else if`, a reading that raises `high` is never compared with `low`. If the readings only rise, `low` stays at 255. The merged loop lets one answer disturb the other, and the proof finds it in the half of the invariant for `low`.

For an empty list, `peak` is 0 and `low` is 255. In the contract, `0 - 255` is 0. In the body the subtraction would go below zero, so the last line tests first.

```rattle
#[total]
pub fn solve(data: &[u8]) -> u8
    ensures { result ≡ specs.peak data.now - specs.low data.now }
{
    let mut high = 0;
    let mut low = 255;
    for &x in data {
        if x > high {
            high = x;
        }
        if x < low {
            low = x;
        }
    }
    if high < low { 0 } else { high - low }
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, max, min
from std.List use List, [], ◌∷◌

abbrev pub peak : List ℕ → ℕ
peak [] = 0
peak (x ∷ rest) = max x (peak rest)

abbrev pub low : List ℕ → ℕ
low [] = 255
low (x ∷ rest) = min x (low rest)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌, max, min
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use low, peak

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. (max now.high (peak now.x-iterator) ≡ peak now.data.now)
      × (min now.low (low now.x-iterator) ≡ low now.data.now);
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌≤◌
from std.List use List, [], ◌∷◌
from Rattle.dock.specs use low
from Rattle.core.specs.Lemmas.Auto use auto

-- The loop starts with 255, which is never too small
pub low-fits : (xs : List ℕ) → low xs ≤ 255
low-fits [] = grind
low-fits (x ∷ rest) = grind (low-fits rest)

pub ruleset default_tactic = (auto, low-fits)
```

## A program that follows a table
id: state_machine
minutes: 14
summary: Describe a device by its states and prove that a program follows the description.
concepts: state machine, specification, loop invariant, match

Doors, network connections and orders in a shop have something in common: they are in one of a few **states**, and an event may move them to another one. Such a **state machine** is easy to draw and easy to get wrong in code, since each pair of a state and an event needs an answer.

This elevator door is closed (0), open (1) or closed while the cabin moves (2). The events are: close (0), open (1), start (2) and arrive (3).

| State | Close | Open | Start | Arrive |
|---|---|---|---|---|
| 0, closed | stays | 1 | 2 | stays |
| 1, open | 0 | stays | stays | stays |
| 2, moving | stays | stays | stays | 0 |

```rattle
#[total]
fn ends(events: &[u8]) -> u8
    ensures { result ≡ specs.run 0 events.now }
{
    const CLOSED: u8 = 0;
    const OPEN: u8 = 1;
    const MOVING: u8 = 2;
    let mut state = CLOSED;
    for &event in events {
        state = match (state, event) {
            (CLOSED, 1) => OPEN,
            (OPEN, 0) => CLOSED,
            (CLOSED, 2) => MOVING,
            (MOVING, 3) => CLOSED,
            _ => state,
        };
    }
    state
}

#[unconfined]
fn main() {
    println!("{} {}", ends(&[2, 1, 3, 1]), ends(&[1, 2]));
}

//@ specs/Lib.antt
from Prim.Native.Nat use ℕ
from native.Bool use eqb
from std.Bool use cond
from std.List use List, [], ◌∷◌

abbrev pub from_closed : ℕ → ℕ
from_closed event = cond (eqb event 1) 1 (cond (eqb event 2) 2 0)

abbrev pub from_open : ℕ → ℕ
from_open event = cond (eqb event 0) 0 1

abbrev pub from_moving : ℕ → ℕ
from_moving event = cond (eqb event 3) 0 2

abbrev pub step : ℕ → ℕ → ℕ
step state event =
  cond (eqb state 0) (from_closed event)
    (cond (eqb state 1) (from_open event)
      (cond (eqb state 2) (from_moving event) state))

abbrev pub run : ℕ → List ℕ → ℕ
run state [] = state
run state (event ∷ rest) = run (step state event) rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌
from Rattle.dock.crate.given use ends-given
from Rattle.dock.specs use run

abbrev pub ends {𝓁} : ends-given {𝓁, _}
ends = record {
  loop-event = λ now. run now.state now.event-iterator ≡ run 0 now.events.now;
}
```

**Expected output**

```text
1 1
```

**Step by step**

1. `step` is the table, with one definition for each row. `from_open event` says where an open door goes: to 0 for the event 0, and otherwise it stays at 1. `run` applies `step` to all events, one after the other.
2. The program uses named constants and a `match`. In a `match`, a constant’s name stands for its value.
3. The invariant is short: continuing from the current state with the events left ends where the whole run ends. You can reuse it for any state machine.
4. In the first call the door gets the event “open” while the cabin moves. The table ignores it. It opens after the cabin has arrived.

**Read the table for safety.** The important rule is that the door never opens during a ride. You can check that by looking at one row: `from_moving` gives 0 or 2, and never 1. Because the program is proved to follow the table, the rule holds for the program too. Checking the program directly would mean looking at every path through the loop.

Two states that must not mix are best made impossible to mix. A design with two flags, `open` and `moving`, has a fourth combination that nobody wants. One variable with three values has no way to say it.

**Predict** · Somebody changes `from_open` so that an open door goes to state 2 for the event 2. The program stays the same. Does the proof still pass?

<details><summary>Show the reasoning</summary>

No. For the events 1, 2, the table now says 2, and the program stays at 1. The proof can’t tell which of the two is right. It reports that they differ.

</details>

## Lock after three wrong codes
id: code_lock
difficulty: medium
minutes: 20
summary: Repair a lock that opens again and prove that it follows its table.
concepts: state machine, loop invariant, safety

A door lock counts wrong codes in a row. The events are 0 for a wrong code and any other number for a right one.

- A right code sets the count back to 0.
- After three wrong codes in a row the lock is blocked, which is state 3. From then on nothing changes it.

`solve` returns the state after all events. For `[0, 0, 1, 0]` it is 1, and for `[0, 0, 0, 1]` it is 3.

The definitions `step` and `run` in `specs/Lib.antt` are right. The program lets a right code reopen a blocked lock. Repair it, and write the invariant.

### Hints
- What should the loop do with an event when `state` is already 3?
- The invariant is the one from the lesson: continuing from the current state with the events left ends where the whole run ends.

### Starter
```rattle
#[total]
pub fn solve(events: &[u8]) -> u8
    ensures { result ≡ specs.run 0 events.now }
{
    let mut state = 0;
    for &event in events {
        if event != 0 {
            state = 0;
        } else if state < 3 {
            state += 1;
        }
    }
    state
}

//@ specs/Lib.antt
from Prim.Native.Nat use ℕ
from RattleGenerated.Prelude use ◌+◌
from native.Bool use eqb, ltb
from std.Bool use cond
from std.List use List, [], ◌∷◌

-- 0, 1 or 2 wrong codes in a row, or 3 for locked
abbrev pub step : ℕ → ℕ → ℕ
step state event = cond (ltb state 3) (cond (eqb event 0) (state + 1) 0) state

abbrev pub run : ℕ → List ℕ → ℕ
run state [] = state
run state (event ∷ rest) = run (step state event) rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use run

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-event = λ now. now.state ≡ now.state;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌≡◌
from std.List use List, [], ◌∷◌, ◌++◌
from std.Path use refl
from Rattle.dock.specs use run
from Rattle.core.specs.Lemmas.Auto use auto

-- Once locked, always locked
pub stays-locked : (events : List ℕ) → run 3 events ≡ 3
stays-locked [] = refl
stays-locked (event ∷ rest) = stays-locked rest

pub ruleset default_tactic = (auto, stays-locked)
```

### Solution
```rattle
#[total]
pub fn solve(events: &[u8]) -> u8
    ensures { result ≡ specs.run 0 events.now }
{
    let mut state = 0;
    for &event in events {
        if state < 3 {
            if event == 0 {
                state += 1;
            } else {
                state = 0;
            }
        }
    }
    state
}

//@ specs/Lib.antt
from Prim.Native.Nat use ℕ
from RattleGenerated.Prelude use ◌+◌
from native.Bool use eqb, ltb
from std.Bool use cond
from std.List use List, [], ◌∷◌

-- 0, 1 or 2 wrong codes in a row, or 3 for locked
abbrev pub step : ℕ → ℕ → ℕ
step state event = cond (ltb state 3) (cond (eqb event 0) (state + 1) 0) state

abbrev pub run : ℕ → List ℕ → ℕ
run state [] = state
run state (event ∷ rest) = run (step state event) rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use run

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-event = λ now. run now.state now.event-iterator ≡ run 0 now.events.now;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌≡◌
from std.List use List, [], ◌∷◌, ◌++◌
from std.Path use refl
from Rattle.dock.specs use run
from Rattle.core.specs.Lemmas.Auto use auto

-- Once locked, always locked
pub stays-locked : (events : List ℕ) → run 3 events ≡ 3
stays-locked [] = refl
stays-locked (event ∷ rest) = stays-locked rest

pub ruleset default_tactic = (auto, stays-locked)
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(events):
    state = 0
    for event in events:
        if state < 3:
            state = 0 if event else state + 1
    return state

def cases():
    return [dict(zip(['events'], values)) for values in [
        ([0, 0, 1, 0],),
        ([0, 0, 0, 1],),
        ([],),
        ([0, 0, 0],),
        ([0, 0, 0, 0, 0],),
        ([1, 1, 1],),
        ([0, 1, 0, 1, 0, 0],),
        ([0, 0, 7, 0, 0, 0, 9, 0],),
    ]]

def build():
    return Problem(slug="code_lock", title='Lock after three wrong codes', difficulty="medium",
                   summary='Repair a lock that opens again and prove that it follows its table.',
                   params=['events'], reference=reference, functional_cases=cases)
```

### Editorial
The starter treats a right code the same way in every state. In `step`, state 3 has no way out.

`proofs/Lib.antt` already contains a fact about the table alone: `stays-locked` says that a run from state 3 ends in state 3, for any events. That is the safety rule that the owner of the door cares about, and it is proved without looking at the program. The program inherits it, because it follows the table.

The rule set also hands this fact to the tactic, so you could use it for a shortcut: return as soon as the state is 3. The proof needs exactly `stays-locked` for that early exit.

```rattle
#[total]
pub fn solve(events: &[u8]) -> u8
    ensures { result ≡ specs.run 0 events.now }
{
    let mut state = 0;
    for &event in events {
        if state < 3 {
            if event == 0 {
                state += 1;
            } else {
                state = 0;
            }
        }
    }
    state
}

//@ specs/Lib.antt
from Prim.Native.Nat use ℕ
from RattleGenerated.Prelude use ◌+◌
from native.Bool use eqb, ltb
from std.Bool use cond
from std.List use List, [], ◌∷◌

-- 0, 1 or 2 wrong codes in a row, or 3 for locked
abbrev pub step : ℕ → ℕ → ℕ
step state event = cond (ltb state 3) (cond (eqb event 0) (state + 1) 0) state

abbrev pub run : ℕ → List ℕ → ℕ
run state [] = state
run state (event ∷ rest) = run (step state event) rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use run

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-event = λ now. run now.state now.event-iterator ≡ run 0 now.events.now;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌≡◌
from std.List use List, [], ◌∷◌, ◌++◌
from std.Path use refl
from Rattle.dock.specs use run
from Rattle.core.specs.Lemmas.Auto use auto

-- Once locked, always locked
pub stays-locked : (events : List ℕ) → run 3 events ≡ 3
stays-locked [] = refl
stays-locked (event ∷ rest) = stays-locked rest

pub ruleset default_tactic = (auto, stays-locked)
```
