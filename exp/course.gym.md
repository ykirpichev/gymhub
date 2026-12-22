---
id: rattle
title: Rattle
publish: upload
langs: rattle
gpu: false
---

Trial.

# 1 · Trial

## A binary search with nothing left to find
id: binary_search
minutes: 18
summary: Prove the algorithm that hid an overflow for nine years.
concepts: binary search, sorted input, conditional promise, two-sided invariant

Chapter 1 opened with a bug in a famous binary search. Here is the whole algorithm with a proof. It returns the first position whose value is at least `key`, and it halves the open part of the slice in each pass.

```rattle
#[total]
fn first_at_least(items: &[u8], key: u8) -> usize
    ensures inside { result ≤ length items.now }
    ensures before { specs.Sorted items.now → specs.AllBelow items.now key result }
    ensures after { specs.Sorted items.now → specs.AllFrom items.now key result }
{
    let mut low = 0;
    let mut high = items.len();
    while low < high {
        let middle = low + (high - low) / 2;
        if items[middle] < key {
            low = middle + 1;
        } else {
            high = middle;
        }
    }
    low
}

#[unconfined]
fn main() {
    let bays: &[u8] = &[2, 4, 4, 9];
    println!("{} {} {}", first_at_least(bays, 4), first_at_least(bays, 5), first_at_least(bays, 10));
}

//@ specs/Lib.antt
from Prim.Native.Nat use ℕ, ◌≤◌, ◌<◌
from native.List use get_elem?
from RattleGenerated.Prelude use Some
from std.List use List
from std.Path use ◌≡◌

abbrev pub Sorted : List ℕ → Type 0
Sorted items = (i j x y : ℕ) → i ≤ j → get_elem? items i ≡ Some x → get_elem? items j ≡ Some y → x ≤ y

abbrev pub AllBelow : List ℕ → ℕ → ℕ → Type 0
AllBelow items key end = (i x : ℕ) → i < end → get_elem? items i ≡ Some x → x < key

abbrev pub AllFrom : List ℕ → ℕ → ℕ → Type 0
AllFrom items key start = (i x : ℕ) → start ≤ i → get_elem? items i ≡ Some x → key ≤ x

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use first_at_least-given
from Rattle.dock.specs use Sorted, AllBelow, AllFrom
from Prim.Native.Nat use ◌-◌, ◌≤◌
from native.List use length

abbrev pub first_at_least {𝓁} : first_at_least-given {𝓁, _}
first_at_least = record {
  loop-low = λ now.
      (now.low ≤ now.high × now.high ≤ length now.items.now)
      × (Sorted now.items.now → AllBelow now.items.now now.key now.low)
      × (Sorted now.items.now → AllFrom now.items.now now.key now.high);
  loop-low-measure = λ now. now.high - now.low;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.needs use first_at_least-loop-low-init-goal
from Prim.Native.Nat use zero, suc, ℕ, ◌<◌
from native.List use get_elem?, length
from RattleGenerated.Prelude use Some
from std.List use List, [], ◌∷◌
from std.Path use ◌≡◌
pub from Rattle.core.specs.Lemmas.Auto use auto as default_tactic

in_range : (items : List ℕ) (i x : ℕ) → get_elem? items i ≡ Some x → i < length items
in_range [] i x found = grind_qf
in_range (first ∷ rest) zero x found = omega
in_range (first ∷ rest) (suc i) x found = grind (in_range rest i x)

pub first_at_least-loop-low-init {𝓁} : first_at_least-loop-low-init-goal {𝓁}
first_at_least-loop-low-init known = grind in_range
```

**Expected output**

```text
1 3 4
```

**Step by step**

1. `get_elem? items i ≡ Some x` says that position `i` exists and holds `x`. `Sorted` says that values never fall as the position grows.
2. `before` and `after` split the slice at `result`: everything to the left is below `key`, and everything from `result` on is at least `key`. For a sorted slice only one position does both.
3. The invariant makes the same two claims about `low` and `high`. The part between them is still open. When the loop ends, `low` equals `high`, and the invariant becomes the contract.
4. A small value at `middle` settles every position up to `middle`, because the slice is sorted. A large one settles every position from `middle` on. The tactic finds both arguments.
5. Before the first pass, `after` is a claim about positions past the end, where there is nothing. The lemma `in_range` says that a position that holds a value is inside the list. The proof is by induction on the list.

**A promise with a condition.** Sortedness isn’t in `requires`. It stands inside the promise: **if** the slice is sorted, the answer is right. For an unsorted slice the function still ends, stays in bounds and returns a position in the slice or its length. Rattle’s own `binary_search` is written this way. The caller doesn’t have to prove that the data is sorted, and gets the useful half of the promise only with that proof.

**Break it.** The two classic mistakes give two different messages. With `low = middle` the goal `loop-low-smaller` stays open, because a slice of one element would never shrink. With `<=` in place of `<` the goal `loop-low-preserved` stays open: a value equal to `key` would end up on the left.

**What about speed?** The contract doesn’t mention it. A linear search passes too. The measure proves that the loop ends, not how soon. That the open part halves is something you still argue by hand.

**Predict** · Put the old bug back: `let middle = (low + high) / 2;`. Does the checker refuse the function?

<details><summary>Show the reasoning</summary>

No. A slice in Rattle can’t take up more than half of the address space, and the checker knows that. Both positions are at most the length, so their sum fits in a `usize`. Java stored positions in a signed 32-bit `int`, where the sum of two valid positions doesn’t always fit. The formula isn’t wrong by itself. It’s wrong for some ranges, and a proof tells you which case you are in.

</details>

## Count the readings up to a limit
id: count_up_to
difficulty: hard
minutes: 25
summary: Repair a binary search that can run forever and write the invariant that proves it.
concepts: binary search, upper bound, invariant, measure

The readings arrive in increasing order, perhaps with repeats. Return how many of them are at most `limit`. For `[2, 4, 4, 9]` and limit 4 the answer is 3, and for limit 1 it is 0.

The starter searches by halving, but some inputs would keep it running forever. The invariant is also too weak: it knows that `low` and `high` stay in bounds, and nothing about the readings.

Repair the loop and strengthen the invariant in `proofs/Invariants.antt`. The definitions in `specs/Lib.antt` are fixed, and the proof file is complete. A linear scan could meet the contract as well. The exercise is to keep the halving.

### Hints
- Suppose `low` is 3 and `high` is 4. What is `middle`, and what does the pass change?
- After any pass, what do you know about the readings before `low`? What do you know about those from `high` on? `specs/Lib.antt` has a name for each.
- Both facts hold only for a sorted slice, as in the contract. Write each one as `(Sorted now.readings.now → ...)` and join them with `×`.

### Starter
```rattle
#[total]
pub fn solve(readings: &[u8], limit: u8) -> u8
    requires { length readings.now ≤ 255 }
    ensures inside { result ≤ length readings.now }
    ensures before { specs.Sorted readings.now → specs.AllUpTo readings.now limit result }
    ensures after { specs.Sorted readings.now → specs.AllAbove readings.now limit result }
{
    let mut low = 0;
    let mut high = readings.len();
    while low < high {
        let middle = low + (high - low) / 2;
        if readings[middle] <= limit {
            low = middle;
        } else {
            high = middle;
        }
    }
    low as u8
}

//@ specs/Lib.antt
from Prim.Native.Nat use ℕ, ◌≤◌, ◌<◌
from native.List use get_elem?
from RattleGenerated.Prelude use Some
from std.List use List
from std.Path use ◌≡◌

abbrev pub Sorted : List ℕ → Type 0
Sorted readings = (i j x y : ℕ) → i ≤ j → get_elem? readings i ≡ Some x → get_elem? readings j ≡ Some y → x ≤ y

abbrev pub AllUpTo : List ℕ → ℕ → ℕ → Type 0
AllUpTo readings limit end = (i x : ℕ) → i < end → get_elem? readings i ≡ Some x → x ≤ limit

abbrev pub AllAbove : List ℕ → ℕ → ℕ → Type 0
AllAbove readings limit start = (i x : ℕ) → start ≤ i → get_elem? readings i ≡ Some x → limit < x

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use Sorted, AllUpTo, AllAbove
from Prim.Native.Nat use ◌-◌, ◌≤◌
from native.List use length

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-low = λ now. now.low ≤ now.high × now.high ≤ length now.readings.now;
  loop-low-measure = λ now. now.high - now.low;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.needs use solve-loop-low-init-goal
from Prim.Native.Nat use zero, suc, ℕ, ◌<◌
from native.List use get_elem?, length
from RattleGenerated.Prelude use Some
from std.List use List, [], ◌∷◌
from std.Path use ◌≡◌
pub from Rattle.core.specs.Lemmas.Auto use auto as default_tactic

in_range : (readings : List ℕ) (i x : ℕ) → get_elem? readings i ≡ Some x → i < length readings
in_range [] i x found = grind_qf
in_range (first ∷ rest) zero x found = omega
in_range (first ∷ rest) (suc i) x found = grind (in_range rest i x)

pub solve-loop-low-init {𝓁} : solve-loop-low-init-goal {𝓁}
solve-loop-low-init known = grind in_range
```

### Solution
```rattle
#[total]
pub fn solve(readings: &[u8], limit: u8) -> u8
    requires { length readings.now ≤ 255 }
    ensures inside { result ≤ length readings.now }
    ensures before { specs.Sorted readings.now → specs.AllUpTo readings.now limit result }
    ensures after { specs.Sorted readings.now → specs.AllAbove readings.now limit result }
{
    let mut low = 0;
    let mut high = readings.len();
    while low < high {
        let middle = low + (high - low) / 2;
        if readings[middle] <= limit {
            low = middle + 1;
        } else {
            high = middle;
        }
    }
    low as u8
}

//@ specs/Lib.antt
from Prim.Native.Nat use ℕ, ◌≤◌, ◌<◌
from native.List use get_elem?
from RattleGenerated.Prelude use Some
from std.List use List
from std.Path use ◌≡◌

abbrev pub Sorted : List ℕ → Type 0
Sorted readings = (i j x y : ℕ) → i ≤ j → get_elem? readings i ≡ Some x → get_elem? readings j ≡ Some y → x ≤ y

abbrev pub AllUpTo : List ℕ → ℕ → ℕ → Type 0
AllUpTo readings limit end = (i x : ℕ) → i < end → get_elem? readings i ≡ Some x → x ≤ limit

abbrev pub AllAbove : List ℕ → ℕ → ℕ → Type 0
AllAbove readings limit start = (i x : ℕ) → start ≤ i → get_elem? readings i ≡ Some x → limit < x

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use Sorted, AllUpTo, AllAbove
from Prim.Native.Nat use ◌-◌, ◌≤◌
from native.List use length

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-low = λ now.
      (now.low ≤ now.high × now.high ≤ length now.readings.now)
      × (Sorted now.readings.now → AllUpTo now.readings.now now.limit now.low)
      × (Sorted now.readings.now → AllAbove now.readings.now now.limit now.high);
  loop-low-measure = λ now. now.high - now.low;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.needs use solve-loop-low-init-goal
from Prim.Native.Nat use zero, suc, ℕ, ◌<◌
from native.List use get_elem?, length
from RattleGenerated.Prelude use Some
from std.List use List, [], ◌∷◌
from std.Path use ◌≡◌
pub from Rattle.core.specs.Lemmas.Auto use auto as default_tactic

in_range : (readings : List ℕ) (i x : ℕ) → get_elem? readings i ≡ Some x → i < length readings
in_range [] i x found = grind_qf
in_range (first ∷ rest) zero x found = omega
in_range (first ∷ rest) (suc i) x found = grind (in_range rest i x)

pub solve-loop-low-init {𝓁} : solve-loop-low-init-goal {𝓁}
solve-loop-low-init known = grind in_range
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(readings, limit):
    if len(readings) > 255:
        raise ValueError("requires length readings ≤ 255")
    if list(readings) != sorted(readings):
        raise ValueError("use sorted readings: the contract doesn't fix the answer for others")
    return sum(value <= limit for value in readings)

def cases():
    return [dict(zip(['readings', 'limit'], values)) for values in [
        ([2, 4, 4, 9], 4),
        ([2, 4, 4, 9], 1),
        ([2, 4, 4, 9], 9),
        ([], 7),
        ([5], 5),
        ([5], 4),
        ([0, 0, 0], 0),
        ([0, 255], 255),
        (list(range(0, 200)), 150),
    ]]

def build():
    return Problem(slug="count_up_to", title='Count the readings up to a limit', difficulty="hard",
                   summary='Repair a binary search that can run forever and write the invariant that proves it.',
                   params=['readings', 'limit'], reference=reference, functional_cases=cases)
```

### Editorial
With `low = middle` a pass can leave both ends where they were: between 3 and 4 the middle is 3. The reading at `middle` has been compared, so `middle + 1` is safe, and the open part always shrinks.

The invariant is the contract with two positions in place of one. Everything before `low` is at most the limit, and everything from `high` on is above it. Each pass moves one end, and the sorted order carries the result of one comparison to all the readings on that side. At the end both positions meet.

`before` and `after` leave only one answer for a sorted slice, and that answer is the count. You get a count without counting, and the proof covers slices that no test would try.

```rattle
#[total]
pub fn solve(readings: &[u8], limit: u8) -> u8
    requires { length readings.now ≤ 255 }
    ensures inside { result ≤ length readings.now }
    ensures before { specs.Sorted readings.now → specs.AllUpTo readings.now limit result }
    ensures after { specs.Sorted readings.now → specs.AllAbove readings.now limit result }
{
    let mut low = 0;
    let mut high = readings.len();
    while low < high {
        let middle = low + (high - low) / 2;
        if readings[middle] <= limit {
            low = middle + 1;
        } else {
            high = middle;
        }
    }
    low as u8
}

//@ specs/Lib.antt
from Prim.Native.Nat use ℕ, ◌≤◌, ◌<◌
from native.List use get_elem?
from RattleGenerated.Prelude use Some
from std.List use List
from std.Path use ◌≡◌

abbrev pub Sorted : List ℕ → Type 0
Sorted readings = (i j x y : ℕ) → i ≤ j → get_elem? readings i ≡ Some x → get_elem? readings j ≡ Some y → x ≤ y

abbrev pub AllUpTo : List ℕ → ℕ → ℕ → Type 0
AllUpTo readings limit end = (i x : ℕ) → i < end → get_elem? readings i ≡ Some x → x ≤ limit

abbrev pub AllAbove : List ℕ → ℕ → ℕ → Type 0
AllAbove readings limit start = (i x : ℕ) → start ≤ i → get_elem? readings i ≡ Some x → limit < x

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use Sorted, AllUpTo, AllAbove
from Prim.Native.Nat use ◌-◌, ◌≤◌
from native.List use length

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-low = λ now.
      (now.low ≤ now.high × now.high ≤ length now.readings.now)
      × (Sorted now.readings.now → AllUpTo now.readings.now now.limit now.low)
      × (Sorted now.readings.now → AllAbove now.readings.now now.limit now.high);
  loop-low-measure = λ now. now.high - now.low;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.needs use solve-loop-low-init-goal
from Prim.Native.Nat use zero, suc, ℕ, ◌<◌
from native.List use get_elem?, length
from RattleGenerated.Prelude use Some
from std.List use List, [], ◌∷◌
from std.Path use ◌≡◌
pub from Rattle.core.specs.Lemmas.Auto use auto as default_tactic

in_range : (readings : List ℕ) (i x : ℕ) → get_elem? readings i ≡ Some x → i < length readings
in_range [] i x found = grind_qf
in_range (first ∷ rest) zero x found = omega
in_range (first ∷ rest) (suc i) x found = grind (in_range rest i x)

pub solve-loop-low-init {𝓁} : solve-loop-low-init-goal {𝓁}
solve-loop-low-init known = grind in_range
```
