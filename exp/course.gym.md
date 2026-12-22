---
id: rattle
title: Rattle
publish: upload
langs: rattle
gpu: false
---

Trial.

# 1 · Trial

## Prove that decoding undoes encoding
id: round_trip
minutes: 16
summary: Prove for every message that a decoder gets back what an encoder was given.
concepts: codec, round trip, induction, loop invariant

This chapter builds three small components of real systems, each with the promise that matters most for it. The first is a **codec**, a pair of an encoder and a decoder. Storage formats, network protocols and compression all contain one. Its promise is the **round trip**: decode what you encoded, and you get the original.

A test can try a thousand messages. The number of messages is unlimited, so this is a job for a proof. The encoder here writes each byte as two half bytes, the digits of its hexadecimal form.

```rattle
#[total]
fn split(data: &[u8]) -> Vec<u8>
    ensures { specs.join result ≡ data.now }
{
    let mut out = Vec::new();
    for &x in data {
        out.push(x / 16);
        out.push(x % 16);
    }
    out
}

#[unconfined]
fn main() {
    println!("{:?}", split(&[7, 200, 16]));
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌*◌, ◌/◌, ◌%◌
from std.List use List, [], ◌∷◌

abbrev pub join : List ℕ → List ℕ
join [] = []
join (_ ∷ []) = []
join (high ∷ low ∷ rest) = (high * 16 + low) ∷ join rest

abbrev pub parts : List ℕ → List ℕ
parts [] = []
parts (x ∷ rest) = (x / 16) ∷ (x % 16) ∷ parts rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use split-given
from Rattle.dock.specs use parts
from std.List use ◌++◌
from std.Path use ◌≡◌

abbrev pub split {𝓁} : split-given {𝓁, _}
split = record {
  loop-x = λ now. now.out ++ parts now.x-iterator ≡ parts now.data.now;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌*◌, ◌/◌, ◌%◌, ◌≡◌
from Rattle.dock.specs use join, parts
from std.List use List, [], ◌∷◌, append-nil, append_assoc
from std.Path use refl
from Rattle.core.specs.Lemmas.Auto use auto

pub round_trip : (xs : List ℕ) → join (parts xs) ≡ xs
round_trip [] = refl
round_trip (x ∷ rest) =
    let one : (x / 16) * 16 + x % 16 ≡ x = omega in
    let others = round_trip rest in
    grind_qf

pub ruleset default_tactic = (auto, append-nil, append_assoc, round_trip)
```

**Expected output**

```text
[0, 7, 12, 8, 1, 0]
```

**Step by step**

1. `join` is the decoder, written as a definition in AnTT. It reads two numbers at a time and puts them together. The contract of `split` says: decode the result, and you have `data` again.
2. `parts` describes what the encoder writes. The invariant is the pattern you know from the filter: written so far, joined with the parts of the rest, is everything.
3. After the loop, `out` is `parts data.now`. What is still missing is a fact about the two definitions alone: `join (parts xs) ≡ xs`.
4. `round_trip` proves it by induction. For one byte, `omega` shows that quotient and remainder give back `x`. For the rest, the lemma calls itself.

**Two jobs, two proofs.** The invariant connects the loop with `parts`. The lemma connects `parts` with `join`. No proof has to deal with a loop and a decoder at the same time. If you make the loop faster later, the lemma stays as it is.

**What the promise leaves open.** It doesn’t say that each number is a half byte: `[0, 23]` decodes to 23, just as `[1, 7]` does. It also allows one extra number at the end, which `join` drops without an error. If damaged input can reach your decoder, promise something about that too.

**Predict** · The encoder writes the low half first by mistake. Which part of the proof fails?

<details><summary>Show the reasoning</summary>

The invariant, since `out` no longer matches `parts`. If you swap the halves in `parts` as well, the invariant holds again and the lemma fails: `(x % 16) * 16 + x / 16` isn’t `x` for most bytes, such as 7. The proof works again only when encoder and decoder agree on the order: repair the encoder, or change `join` as well.

</details>

## Keep a marker out of a message
id: byte_stuffing
difficulty: hard
minutes: 30
summary: Write an encoder, its invariant and the lemma that nothing is lost.
concepts: codec, byte stuffing, induction, loop invariant

A serial line uses the byte 255 to mark the end of a message. So 255 must not appear inside one. The encoder replaces two bytes:

| Byte | Written as |
|---|---|
| 0 to 253 | itself |
| 254 | 254, 0 |
| 255 | 254, 1 |

For `[7, 254, 255, 0]` the result is `[7, 254, 0, 254, 1, 0]`.

`specs/Lib.antt` has the decoder `unstuff` and the description `stuffed`. The first argument of `unstuff` says whether the last byte was a 254. The contract promises that decoding gives the original message.

Complete three parts: the loop body, the invariant and the second case of the lemma `round_trip`.

### Hints
- Above 253, push two bytes. The second one is `x - 254`.
- For the invariant, take the one from the lesson and use `stuffed`.
- The lemma needs the same fact about `rest`. Name it with `let ... in`, and let `grind_qf` finish.

### Starter
```rattle
#[total]
pub fn solve(data: &[u8]) -> Vec<u8>
    ensures { specs.unstuff false result ≡ data.now }
{
    let mut out = Vec::new();
    for &x in data {
        out.push(x);
    }
    out
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌-◌
from native.Bool use leb
from std.Bool use Bool, cond, false, true
from std.List use List, [], ◌∷◌

abbrev pub unstuff : Bool → List ℕ → List ℕ
unstuff _ [] = []
unstuff true (x ∷ rest) = (254 + x) ∷ unstuff false rest
unstuff false (x ∷ rest) = cond (leb 254 x) (unstuff true rest) (x ∷ unstuff false rest)

abbrev pub stuffed : List ℕ → List ℕ
stuffed [] = []
stuffed (x ∷ rest) = cond (leb 254 x) (254 ∷ (x - 254) ∷ stuffed rest) (x ∷ stuffed rest)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use stuffed
from std.List use ◌++◌
from std.Path use ◌≡◌

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. now.out ≡ now.out;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌≡◌
from Rattle.dock.specs use stuffed, unstuff
from std.Bool use false
from std.List use List, [], ◌∷◌, append-nil, append_assoc
from std.Path use refl
from Rattle.core.specs.Lemmas.Auto use auto

pub round_trip : (xs : List ℕ) → unstuff false (stuffed xs) ≡ xs
round_trip [] = refl
round_trip (x ∷ rest) = ?

pub ruleset default_tactic = (auto, append-nil, append_assoc, round_trip)
```

### Solution
```rattle
#[total]
pub fn solve(data: &[u8]) -> Vec<u8>
    ensures { specs.unstuff false result ≡ data.now }
{
    let mut out = Vec::new();
    for &x in data {
        if x < 254 {
            out.push(x);
        } else {
            out.push(254);
            out.push(x - 254);
        }
    }
    out
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌-◌
from native.Bool use leb
from std.Bool use Bool, cond, false, true
from std.List use List, [], ◌∷◌

abbrev pub unstuff : Bool → List ℕ → List ℕ
unstuff _ [] = []
unstuff true (x ∷ rest) = (254 + x) ∷ unstuff false rest
unstuff false (x ∷ rest) = cond (leb 254 x) (unstuff true rest) (x ∷ unstuff false rest)

abbrev pub stuffed : List ℕ → List ℕ
stuffed [] = []
stuffed (x ∷ rest) = cond (leb 254 x) (254 ∷ (x - 254) ∷ stuffed rest) (x ∷ stuffed rest)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use stuffed
from std.List use ◌++◌
from std.Path use ◌≡◌

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. now.out ++ stuffed now.x-iterator ≡ stuffed now.data.now;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌≡◌
from Rattle.dock.specs use stuffed, unstuff
from std.Bool use false
from std.List use List, [], ◌∷◌, append-nil, append_assoc
from std.Path use refl
from Rattle.core.specs.Lemmas.Auto use auto

pub round_trip : (xs : List ℕ) → unstuff false (stuffed xs) ≡ xs
round_trip [] = refl
round_trip (x ∷ rest) =
    let others = round_trip rest in
    grind_qf

pub ruleset default_tactic = (auto, append-nil, append_assoc, round_trip)
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(data):
    out = []
    for x in data:
        out += [x] if x < 254 else [254, x - 254]
    return out

def cases():
    return [dict(zip(['data'], values)) for values in [
        ([7, 254, 255, 0],),
        ([],),
        ([253],),
        ([254],),
        ([255, 255],),
        ([1, 254, 0, 254, 1],),
        ([0, 1, 2],),
    ]]

def build():
    return Problem(slug="byte_stuffing", title='Keep a marker out of a message', difficulty="hard",
                   summary='Write an encoder, its invariant and the lemma that nothing is lost.',
                   params=['data'], reference=reference, functional_cases=cases)
```

### Editorial
`round_trip` splits on whether `x` is at least 254. Below that, both definitions keep `x`. Otherwise `stuffed` writes 254 and `x - 254`, `unstuff` remembers the 254 and adds it back.

The contract has a gap, and it’s worth finding: it doesn’t promise that 255 never appears in the result. An encoder that writes 255 as the pair 255, 1 would also satisfy it, because `unstuff` treats every byte from 254 up as the start of a pair. Only the tests check that rule here. In a real protocol it belongs in the contract, as a second clause.

```rattle
#[total]
pub fn solve(data: &[u8]) -> Vec<u8>
    ensures { specs.unstuff false result ≡ data.now }
{
    let mut out = Vec::new();
    for &x in data {
        if x < 254 {
            out.push(x);
        } else {
            out.push(254);
            out.push(x - 254);
        }
    }
    out
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌-◌
from native.Bool use leb
from std.Bool use Bool, cond, false, true
from std.List use List, [], ◌∷◌

abbrev pub unstuff : Bool → List ℕ → List ℕ
unstuff _ [] = []
unstuff true (x ∷ rest) = (254 + x) ∷ unstuff false rest
unstuff false (x ∷ rest) = cond (leb 254 x) (unstuff true rest) (x ∷ unstuff false rest)

abbrev pub stuffed : List ℕ → List ℕ
stuffed [] = []
stuffed (x ∷ rest) = cond (leb 254 x) (254 ∷ (x - 254) ∷ stuffed rest) (x ∷ stuffed rest)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use stuffed
from std.List use ◌++◌
from std.Path use ◌≡◌

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. now.out ++ stuffed now.x-iterator ≡ stuffed now.data.now;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌≡◌
from Rattle.dock.specs use stuffed, unstuff
from std.Bool use false
from std.List use List, [], ◌∷◌, append-nil, append_assoc
from std.Path use refl
from Rattle.core.specs.Lemmas.Auto use auto

pub round_trip : (xs : List ℕ) → unstuff false (stuffed xs) ≡ xs
round_trip [] = refl
round_trip (x ∷ rest) =
    let others = round_trip rest in
    grind_qf

pub ruleset default_tactic = (auto, append-nil, append_assoc, round_trip)
```

## State a cache as a list
id: cache_model
minutes: 16
summary: Describe a cache by a simple list, and prove that fast code behaves the same.
concepts: cache, model, refinement, loop invariant

A **cache** keeps the results that were used last, so that the next request for them is fast. Mistakes in a cache are hard to see. If it drops the wrong key, the answers stay right and only the speed suffers. If it reports a hit by mistake, the caller gets a wrong value.

The second component of this chapter shows a method for such code. Write down the behavior in the simplest way, even if that would be slow. This is the **model**. Then write the fast code and prove that nobody can tell the two apart.

The smallest cache holds one key. The function reports 1 for each key that is in the cache and 0 for each key that isn’t.

```rattle
#[total]
fn repeats(keys: &[u8]) -> Vec<u8>
    ensures { result ≡ specs.report [] keys.now }
{
    let mut out = Vec::new();
    let mut last = 0;
    let mut full = false;
    for &key in keys {
        if full && key == last {
            out.push(1);
        } else {
            out.push(0);
            last = key;
            full = true;
        }
    }
    out
}

#[unconfined]
fn main() {
    println!("{:?}", repeats(&[4, 4, 9, 9, 4]));
}

//@ specs/Lib.antt
from Prim.Native.Nat use ℕ, suc, zero
from native.Bool use eqb
from std.Bool use Bool, cond, false, true
from std.List use List, [], ◌∷◌

abbrev pub holds : ℕ → List ℕ → ℕ
holds _ [] = 0
holds key (x ∷ rest) = cond (eqb key x) 1 (holds key rest)

abbrev pub report : List ℕ → List ℕ → List ℕ
report _ [] = []
report cache (key ∷ rest) = holds key cache ∷ report (key ∷ []) rest

abbrev pub cache : Bool → ℕ → List ℕ
cache false _ = []
cache true x = x ∷ []

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use repeats-given
from Rattle.dock.specs use cache, report
from std.List use [], ◌++◌
from std.Path use ◌≡◌

abbrev pub repeats {𝓁} : repeats-given {𝓁, _}
repeats = record {
  loop-key = λ now. now.out ++ report (cache now.full now.last) now.key-iterator ≡ report [] now.keys.now;
}

//@ proofs/Lib.antt
pub from Rattle.core.specs.Lemmas.Auto use auto
from std.List use append-nil, append_assoc

pub ruleset default_tactic = (auto, append-nil, append_assoc)
```

**Expected output**

```text
[0, 1, 0, 1, 0]
```

**Step by step**

1. In the model, the cache is a list. `report` goes through the keys. For each it writes whether the list holds the key, and goes on with a list that has only this key.
2. The code has no list. It has two variables, `last` and `full`.
3. `cache now.full now.last` says which list the two variables stand for. This function is the bridge between code and model.
4. The invariant uses the bridge: the output so far, joined with what the model would report from here on, is the full report.

**Why `full`?** Before the first key, `last` is 0, and that is only a placeholder. Without `full`, the code would report a hit if the first key is 0. A test with the keys 4 and 9 wouldn’t notice. The proof does: the model starts with the empty list, and without `full` the variables can only stand for a list with one key. So the invariant would fail before the loop.

**What do you gain?** A reviewer reads the few lines of the model and doesn’t have to follow the variables. The next lab has a cache with two entries and a rule about which one has to go. Its model is still short.

**Predict** · You leave out `last = key;`. Does the invariant fail before the loop, during a pass or after the loop?

<details><summary>Show the reasoning</summary>

During a pass. After a miss, the model goes on with a list that holds the new key, while the bridge still gives the old one. Before the loop the statement is true for any code in the body.

</details>

## Prove a cache with two entries
id: two_entry_cache
difficulty: hard
minutes: 35
summary: Repair a cache that drops the wrong key and prove it against its model.
concepts: LRU cache, model, invariant, refinement

A cache holds two keys. When a third one comes in, the key that wasn’t used for the longest time has to go. This rule is called **LRU**, for “least recently used”. A hit counts as a use.

Report 1 for each key that is in the cache and 0 for each other key. For `[1, 2, 1, 3, 1, 2]` the result is `[0, 0, 1, 0, 1, 0]`: when 3 comes in, 2 has to go, because 1 was used after it.

`specs/Lib.antt` has the model. `report` keeps a list with the newest key first. `cache` says which list the variables `used`, `newest` and `older` stand for.

The code makes a mistake when it finds the older key. Repair it, and write the invariant. Keep the fact `now.used ≤ 2`, and join yours to it with `×`.

### Hints
- Follow `[1, 2, 1, 3, 1]` by hand. Which key is `newest` after the second 1?
- After a hit on the older key, the two keys change places.
- For the invariant, take the one from the lesson. The bridge is now `cache now.used now.newest now.older`.

### Starter
```rattle
#[total]
pub fn solve(keys: &[u8]) -> Vec<u8>
    ensures { result ≡ specs.report [] keys.now }
{
    let mut out = Vec::new();
    let mut newest = 0;
    let mut older = 0;
    let mut used = 0u8;
    for &key in keys {
        if used > 0 && key == newest {
            out.push(1);
        } else if used > 1 && key == older {
            out.push(1);
        } else {
            out.push(0);
            older = newest;
            newest = key;
            if used < 2 {
                used += 1;
            }
        }
    }
    out
}

//@ specs/Lib.antt
from Prim.Native.Nat use ℕ, suc, zero
from native.Bool use eqb
from std.Bool use cond
from std.List use List, [], ◌∷◌

-- 1 if the cache holds the key, otherwise 0
abbrev pub holds : ℕ → List ℕ → ℕ
holds _ [] = 0
holds key (x ∷ rest) = cond (eqb key x) 1 (holds key rest)

abbrev pub without : ℕ → List ℕ → List ℕ
without _ [] = []
without key (x ∷ rest) = cond (eqb key x) rest (x ∷ without key rest)

abbrev pub first_two : List ℕ → List ℕ
first_two [] = []
first_two (x ∷ []) = x ∷ []
first_two (x ∷ y ∷ _) = x ∷ y ∷ []

-- The newest key comes first. A key that is used moves to the front.
abbrev pub report : List ℕ → List ℕ → List ℕ
report _ [] = []
report cache (key ∷ rest) = holds key cache ∷ report (first_two (key ∷ without key cache)) rest

-- The list that the three variables stand for
abbrev pub cache : ℕ → ℕ → ℕ → List ℕ
cache zero _ _ = []
cache (suc zero) newest _ = newest ∷ []
cache (suc (suc _)) newest older = newest ∷ older ∷ []

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≤◌, ◌≡◌
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use cache, report
from std.List use [], ◌++◌

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-key = λ now. now.used ≤ 2;
}

//@ proofs/Lib.antt
pub from Rattle.core.specs.Lemmas.Auto use auto
from std.List use append-nil, append_assoc

pub ruleset default_tactic = (auto, append-nil, append_assoc)
```

### Solution
```rattle
#[total]
pub fn solve(keys: &[u8]) -> Vec<u8>
    ensures { result ≡ specs.report [] keys.now }
{
    let mut out = Vec::new();
    let mut newest = 0;
    let mut older = 0;
    let mut used = 0u8;
    for &key in keys {
        if used > 0 && key == newest {
            out.push(1);
        } else if used > 1 && key == older {
            out.push(1);
            older = newest;
            newest = key;
        } else {
            out.push(0);
            older = newest;
            newest = key;
            if used < 2 {
                used += 1;
            }
        }
    }
    out
}

//@ specs/Lib.antt
from Prim.Native.Nat use ℕ, suc, zero
from native.Bool use eqb
from std.Bool use cond
from std.List use List, [], ◌∷◌

-- 1 if the cache holds the key, otherwise 0
abbrev pub holds : ℕ → List ℕ → ℕ
holds _ [] = 0
holds key (x ∷ rest) = cond (eqb key x) 1 (holds key rest)

abbrev pub without : ℕ → List ℕ → List ℕ
without _ [] = []
without key (x ∷ rest) = cond (eqb key x) rest (x ∷ without key rest)

abbrev pub first_two : List ℕ → List ℕ
first_two [] = []
first_two (x ∷ []) = x ∷ []
first_two (x ∷ y ∷ _) = x ∷ y ∷ []

-- The newest key comes first. A key that is used moves to the front.
abbrev pub report : List ℕ → List ℕ → List ℕ
report _ [] = []
report cache (key ∷ rest) = holds key cache ∷ report (first_two (key ∷ without key cache)) rest

-- The list that the three variables stand for
abbrev pub cache : ℕ → ℕ → ℕ → List ℕ
cache zero _ _ = []
cache (suc zero) newest _ = newest ∷ []
cache (suc (suc _)) newest older = newest ∷ older ∷ []

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≤◌, ◌≡◌
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use cache, report
from std.List use [], ◌++◌

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-key = λ now. (now.used ≤ 2)
      × (now.out ++ report (cache now.used now.newest now.older) now.key-iterator
          ≡ report [] now.keys.now);
}

//@ proofs/Lib.antt
pub from Rattle.core.specs.Lemmas.Auto use auto
from std.List use append-nil, append_assoc

pub ruleset default_tactic = (auto, append-nil, append_assoc)
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(keys):
    cache, out = [], []
    for key in keys:
        out.append(int(key in cache))
        cache = [key, *(k for k in cache if k != key)][:2]
    return out

def cases():
    return [dict(zip(['keys'], values)) for values in [
        ([1, 2, 1, 3, 1, 2],),
        ([],),
        ([0],),
        ([0, 0, 0],),
        ([1, 2, 2, 1, 3, 1],),
        ([5, 6, 7, 5, 6, 7],),
        ([1, 2, 1, 2, 3, 2, 1],),
    ]]

def build():
    return Problem(slug="two_entry_cache", title='Prove a cache with two entries', difficulty="hard",
                   summary='Repair a cache that drops the wrong key and prove it against its model.',
                   params=['keys'], reference=reference, functional_cases=cases)
```

### Editorial
The first version is a cache that drops the key that came in first. On many inputs both rules give the same report, so a short test passes. The invariant fails at the hit on the older key, because the model moves the key to the front there.

`now.used ≤ 2` is a fact about the code alone. `cache` treats every number above 1 as two entries, so the model doesn’t need it. `used += 1` can’t overflow anyway, because of the test `used < 2` just before it. The fact documents what the variable means.

For a cache with many entries you would use a hash map and a linked list, and the bridge would be longer. The model would change in one place: `first_two` becomes “the first n”. The contract stays as easy to read as it is here.

```rattle
#[total]
pub fn solve(keys: &[u8]) -> Vec<u8>
    ensures { result ≡ specs.report [] keys.now }
{
    let mut out = Vec::new();
    let mut newest = 0;
    let mut older = 0;
    let mut used = 0u8;
    for &key in keys {
        if used > 0 && key == newest {
            out.push(1);
        } else if used > 1 && key == older {
            out.push(1);
            older = newest;
            newest = key;
        } else {
            out.push(0);
            older = newest;
            newest = key;
            if used < 2 {
                used += 1;
            }
        }
    }
    out
}

//@ specs/Lib.antt
from Prim.Native.Nat use ℕ, suc, zero
from native.Bool use eqb
from std.Bool use cond
from std.List use List, [], ◌∷◌

-- 1 if the cache holds the key, otherwise 0
abbrev pub holds : ℕ → List ℕ → ℕ
holds _ [] = 0
holds key (x ∷ rest) = cond (eqb key x) 1 (holds key rest)

abbrev pub without : ℕ → List ℕ → List ℕ
without _ [] = []
without key (x ∷ rest) = cond (eqb key x) rest (x ∷ without key rest)

abbrev pub first_two : List ℕ → List ℕ
first_two [] = []
first_two (x ∷ []) = x ∷ []
first_two (x ∷ y ∷ _) = x ∷ y ∷ []

-- The newest key comes first. A key that is used moves to the front.
abbrev pub report : List ℕ → List ℕ → List ℕ
report _ [] = []
report cache (key ∷ rest) = holds key cache ∷ report (first_two (key ∷ without key cache)) rest

-- The list that the three variables stand for
abbrev pub cache : ℕ → ℕ → ℕ → List ℕ
cache zero _ _ = []
cache (suc zero) newest _ = newest ∷ []
cache (suc (suc _)) newest older = newest ∷ older ∷ []

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≤◌, ◌≡◌
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use cache, report
from std.List use [], ◌++◌

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-key = λ now. (now.used ≤ 2)
      × (now.out ++ report (cache now.used now.newest now.older) now.key-iterator
          ≡ report [] now.keys.now);
}

//@ proofs/Lib.antt
pub from Rattle.core.specs.Lemmas.Auto use auto
from std.List use append-nil, append_assoc

pub ruleset default_tactic = (auto, append-nil, append_assoc)
```

## A pool that always finishes
id: finite_workers
minutes: 16
summary: Let two workers share a list of jobs, and prove that the pool always finishes.
concepts: worker pool, Leveled, total_if, job queue

The third component is a **worker pool**: several threads take jobs from one list until it is empty. Chapter 23 built one with channels, and tests checked it. This one uses locks with levels, and the checker proves that the whole pool ends: no worker waits forever for a lock, and nobody waits forever for a worker.

```rattle
use std::sync::{Leveled, Mutex};

fn work(data: &[u8], next: &Mutex<usize, Leveled>, total: &Mutex<u8, Leveled>)
    requires { specs.InOrder next.now total.now }
    total_if { specs.MayLock next.now this-call.lock_limit }
    panics_only_if { ⊥ }
{
    for _ in 0..data.len() {
        let mut place = next.lock();
        let mine = *place;
        *place = mine.saturating_add(1);
        place.unlock();
        let Some(&job) = data.get(mine) else { return; };
        let mut sum = total.lock();
        *sum = sum.saturating_add(job % 10);
        sum.unlock();
    }
}

fn run(data: &[u8]) -> u8
    total_if { 3 < this-call.lock_limit }
    panics_only_if { ⊥ }
{
    let next = Mutex::with_level(0);
    let total = Mutex::with_level(0);
    std::thread::join(
        ||
            requires { specs.InOrder next.now total.now }
            total_if { specs.MayLock next.now this-call.lock_limit }
            panics_only_if { ⊥ }
        {
            work(data, &next, &total)
        },
        ||
            requires { specs.InOrder next.now total.now }
            total_if { specs.MayLock next.now this-call.lock_limit }
            panics_only_if { ⊥ }
        {
            work(data, &next, &total)
        },
    );
    let sum = total.lock();
    let answer = *sum;
    sum.unlock();
    answer
}

#[unconfined]
fn main() {
    println!("{}", run(&[12, 9, 30, 255, 1]));
}

//@ specs/Lib.antt
mod specs where
from Prim.Native.Nat use ℕ
from std.Option use Option, some
from std.Path use ◌≡◌
pub from Rattle.std.specs use MayLock

abbrev pub InOrder : Option ℕ → Option ℕ → Type 0
InOrder next total = (next ≡ some 1) × (total ≡ some 0)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use run-given
from std.Option use some

abbrev pub run {𝓁} : run-given {𝓁}
run = record {
  with_level-next-ghosts = record { level = some 1 };
  with_level-total-ghosts = record { level = some 0 };
}
```

**Expected output**

```text
17
```

**Step by step**

1. `next` holds the number of the next free job. A worker reads it and raises it by one **while it holds the lock**. So no two workers get the same job.
2. The worker gives the lock back before it works on the job. The other worker can take the next job meanwhile.
3. `total` collects the results. Here a job costs its last digit: 2 + 9 + 0 + 5 + 1 = 17. Either worker may do any job, and the sum is the same.
4. `work` ends if its caller may take the lock `next`. The two locks are never held together here. The levels in `InOrder` keep it safe if somebody nests them later.
5. `run` starts both workers with `std::thread::join`, which runs two closures at the same time and waits for both. It ends if both closures end. So each closure states its own clauses, and the checker compares them with those of `work`.
6. `3 < this-call.lock_limit` asks the caller of `run` to hold no lock that the pool could need. Waiting for a thread counts as taking a lock, so the bound is a little higher than the levels alone.

**Why `for` and not `loop`?** A `loop` that stops when no job is left would do the same work. But why does it end? Because `next` grows, and other threads change `next` too. The contract of a lock says nothing about the value inside, so the checker couldn’t use that reason. `for _ in 0..data.len()` ends whatever is in the lock. No worker needs more passes than there are jobs.

**What the proof covers.** `run` ends, if the system lets every thread run now and then. The handles of `std::thread::scope` have no such promise: their `join` may wait forever, as far as the contract says. That the sum is 17 isn’t proved. This needs a proof about data that threads share, which takes far more work. So tests check the result, and the proof covers what tests can hardly find, a pool that hangs.

**Predict** · A worker reads `next`, unlocks, locks again and then writes the raised number. What can go wrong, and does the checker notice?

<details><summary>Show the reasoning</summary>

Both workers can read the same number and do the same job, so a cost is counted twice. A late write can even set `next` back. Then the workers repeat jobs, and they can use up their passes before the last job is done. The checker accepts it: each lock is released, the order is right and the worker ends. The contract doesn’t promise that each job is done once. Know what your contract leaves out, and test that part.

</details>

**Chapter check** · You proved a codec, a cache and a pool. Each contract leaves something out. Name one gap for each before you go on: the range of the half bytes, the speed of the cache, the sum of the costs.

## Run a pool with three locks
id: locked_pool
difficulty: hard
minutes: 25
summary: Repair a worker that can deadlock and skips a job.
concepts: worker pool, lock levels, total_if, threads

Two workers share a list of jobs. The cost of a job is its last digit. Return two numbers: the sum of all costs, at most 255, and the highest cost. For `[12, 9, 30, 255, 1]` the costs are 2, 9, 0, 5 and 1, so the result is `[17, 9]`. Without jobs it is `[0, 0]`.

The pool has three locks: `next` for the next free job, `total` for the sum and `peak` for the highest cost. A worker updates `total` and `peak` together, so that nobody sees one without the other.

The checker refuses the worker, because it could deadlock. A second mistake shows up only when there is a single job. Repair both, and keep the contracts of `work` and `run`.

### Hints
- A thread takes locks from the highest level to the lowest. Look at `InOrder`: which of `total` and `peak` has the higher level?
- With one job, how many passes does the loop make?
- Keep both guards until both values are updated.

### Starter
```rattle
pub fn solve(jobs: &[u8]) -> Vec<u8> {
    use std::sync::{Leveled, Mutex};

    fn work(
        jobs: &[u8],
        next: &Mutex<usize, Leveled>,
        total: &Mutex<u8, Leveled>,
        peak: &Mutex<u8, Leveled>,
    )
        requires { specs.InOrder next.now total.now peak.now }
        total_if { specs.MayLock next.now this-call.lock_limit }
        panics_only_if { ⊥ }
    {
        for _ in 1..jobs.len() {
            let mut place = next.lock();
            let mine = *place;
            *place = mine.saturating_add(1);
            place.unlock();

            let Some(&job) = jobs.get(mine) else {
                return;
            };
            let cost = job % 10;

            let mut top = peak.lock();
            let mut sum = total.lock();
            *sum = sum.saturating_add(cost);
            *top = (*top).max(cost);
            sum.unlock();
            top.unlock();
        }
    }

    fn run(jobs: &[u8]) -> (u8, u8)
        total_if { 4 < this-call.lock_limit }
        panics_only_if { ⊥ }
    {
        let next = Mutex::with_level(0);
        let total = Mutex::with_level(0);
        let peak = Mutex::with_level(0);
        std::thread::join(
            ||
                requires { specs.InOrder next.now total.now peak.now }
                total_if { specs.MayLock next.now this-call.lock_limit }
                panics_only_if { ⊥ }
            {
                work(jobs, &next, &total, &peak)
            },
            ||
                requires { specs.InOrder next.now total.now peak.now }
                total_if { specs.MayLock next.now this-call.lock_limit }
                panics_only_if { ⊥ }
            {
                work(jobs, &next, &total, &peak)
            },
        );
        let sum = total.lock();
        let top = peak.lock();
        let answer = (*sum, *top);
        top.unlock();
        sum.unlock();
        answer
    }

    let (sum, highest) = run(jobs);
    let mut out = Vec::new();
    out.push(sum);
    out.push(highest);
    out
}

//@ specs/Lib.antt
mod specs where
from Prim.Native.Nat use ℕ
from std.Option use Option, some
from std.Path use ◌≡◌
pub from Rattle.std.specs use MayLock

abbrev pub InOrder : Option ℕ → Option ℕ → Option ℕ → Type 0
InOrder next total peak = (next ≡ some 2) × (total ≡ some 1) × (peak ≡ some 0)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use solve-block-1-run-given
from std.Option use some

abbrev pub solve-block-1-run {𝓁} : solve-block-1-run-given {𝓁}
solve-block-1-run = record {
  with_level-next-ghosts = record { level = some 2 };
  with_level-total-ghosts = record { level = some 1 };
  with_level-peak-ghosts = record { level = some 0 };
}
```

### Solution
```rattle
pub fn solve(jobs: &[u8]) -> Vec<u8> {
    use std::sync::{Leveled, Mutex};

    fn work(
        jobs: &[u8],
        next: &Mutex<usize, Leveled>,
        total: &Mutex<u8, Leveled>,
        peak: &Mutex<u8, Leveled>,
    )
        requires { specs.InOrder next.now total.now peak.now }
        total_if { specs.MayLock next.now this-call.lock_limit }
        panics_only_if { ⊥ }
    {
        for _ in 0..jobs.len() {
            let mut place = next.lock();
            let mine = *place;
            *place = mine.saturating_add(1);
            place.unlock();

            let Some(&job) = jobs.get(mine) else {
                return;
            };
            let cost = job % 10;

            let mut sum = total.lock();
            let mut top = peak.lock();
            *sum = sum.saturating_add(cost);
            *top = (*top).max(cost);
            top.unlock();
            sum.unlock();
        }
    }

    fn run(jobs: &[u8]) -> (u8, u8)
        total_if { 4 < this-call.lock_limit }
        panics_only_if { ⊥ }
    {
        let next = Mutex::with_level(0);
        let total = Mutex::with_level(0);
        let peak = Mutex::with_level(0);
        std::thread::join(
            ||
                requires { specs.InOrder next.now total.now peak.now }
                total_if { specs.MayLock next.now this-call.lock_limit }
                panics_only_if { ⊥ }
            {
                work(jobs, &next, &total, &peak)
            },
            ||
                requires { specs.InOrder next.now total.now peak.now }
                total_if { specs.MayLock next.now this-call.lock_limit }
                panics_only_if { ⊥ }
            {
                work(jobs, &next, &total, &peak)
            },
        );
        let sum = total.lock();
        let top = peak.lock();
        let answer = (*sum, *top);
        top.unlock();
        sum.unlock();
        answer
    }

    let (sum, highest) = run(jobs);
    let mut out = Vec::new();
    out.push(sum);
    out.push(highest);
    out
}

//@ specs/Lib.antt
mod specs where
from Prim.Native.Nat use ℕ
from std.Option use Option, some
from std.Path use ◌≡◌
pub from Rattle.std.specs use MayLock

abbrev pub InOrder : Option ℕ → Option ℕ → Option ℕ → Type 0
InOrder next total peak = (next ≡ some 2) × (total ≡ some 1) × (peak ≡ some 0)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use solve-block-1-run-given
from std.Option use some

abbrev pub solve-block-1-run {𝓁} : solve-block-1-run-given {𝓁}
solve-block-1-run = record {
  with_level-next-ghosts = record { level = some 2 };
  with_level-total-ghosts = record { level = some 1 };
  with_level-peak-ghosts = record { level = some 0 };
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(jobs):
    costs = [job % 10 for job in jobs]
    return [min(255, sum(costs)), max(costs, default=0)]

def cases():
    return [dict(zip(['jobs'], values)) for values in [
        ([12, 9, 30, 255, 1],),
        ([],),
        ([7],),
        ([10, 20],),
        ([9] * 40,),
        (list(range(256)),),
    ]]

def build():
    return Problem(slug="locked_pool", title='Run a pool with three locks', difficulty="hard",
                   summary='Repair a worker that can deadlock and skips a job.',
                   params=['jobs'], reference=reference, functional_cases=cases)
```

### Editorial
The worker took `peak` at level 0 and then asked for `total` at level 1. If another function took them in the opposite order, both could wait forever. Here every worker used the same wrong order, so this program would never have hung. The checker refuses it anyway, because the order has to be right for all code that uses the locks.

The loop started at 1, so each worker made one pass too few. With two workers and at least two jobs, there are still enough passes for every job, so the result is right. With one job, neither worker makes a pass.

The sum doesn’t depend on which worker does which job, and neither does the maximum. That is why the result is the same in each run. If the order mattered, you would store each result under the number of its job.

```rattle
pub fn solve(jobs: &[u8]) -> Vec<u8> {
    use std::sync::{Leveled, Mutex};

    fn work(
        jobs: &[u8],
        next: &Mutex<usize, Leveled>,
        total: &Mutex<u8, Leveled>,
        peak: &Mutex<u8, Leveled>,
    )
        requires { specs.InOrder next.now total.now peak.now }
        total_if { specs.MayLock next.now this-call.lock_limit }
        panics_only_if { ⊥ }
    {
        for _ in 0..jobs.len() {
            let mut place = next.lock();
            let mine = *place;
            *place = mine.saturating_add(1);
            place.unlock();

            let Some(&job) = jobs.get(mine) else {
                return;
            };
            let cost = job % 10;

            let mut sum = total.lock();
            let mut top = peak.lock();
            *sum = sum.saturating_add(cost);
            *top = (*top).max(cost);
            top.unlock();
            sum.unlock();
        }
    }

    fn run(jobs: &[u8]) -> (u8, u8)
        total_if { 4 < this-call.lock_limit }
        panics_only_if { ⊥ }
    {
        let next = Mutex::with_level(0);
        let total = Mutex::with_level(0);
        let peak = Mutex::with_level(0);
        std::thread::join(
            ||
                requires { specs.InOrder next.now total.now peak.now }
                total_if { specs.MayLock next.now this-call.lock_limit }
                panics_only_if { ⊥ }
            {
                work(jobs, &next, &total, &peak)
            },
            ||
                requires { specs.InOrder next.now total.now peak.now }
                total_if { specs.MayLock next.now this-call.lock_limit }
                panics_only_if { ⊥ }
            {
                work(jobs, &next, &total, &peak)
            },
        );
        let sum = total.lock();
        let top = peak.lock();
        let answer = (*sum, *top);
        top.unlock();
        sum.unlock();
        answer
    }

    let (sum, highest) = run(jobs);
    let mut out = Vec::new();
    out.push(sum);
    out.push(highest);
    out
}

//@ specs/Lib.antt
mod specs where
from Prim.Native.Nat use ℕ
from std.Option use Option, some
from std.Path use ◌≡◌
pub from Rattle.std.specs use MayLock

abbrev pub InOrder : Option ℕ → Option ℕ → Option ℕ → Type 0
InOrder next total peak = (next ≡ some 2) × (total ≡ some 1) × (peak ≡ some 0)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use solve-block-1-run-given
from std.Option use some

abbrev pub solve-block-1-run {𝓁} : solve-block-1-run-given {𝓁}
solve-block-1-run = record {
  with_level-next-ghosts = record { level = some 2 };
  with_level-total-ghosts = record { level = some 1 };
  with_level-peak-ghosts = record { level = some 0 };
}
```
