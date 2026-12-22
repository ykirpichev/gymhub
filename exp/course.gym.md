---
id: rattle
title: Rattle
publish: upload
langs: rattle
gpu: false
---

Trial.

# 1 · Trial

## Prove that a sort sorts
id: proved_sort
minutes: 20
summary: State what sorting means in two clauses and prove insertion sort against them.
concepts: sorting, permutation, lemmas, contracts

Sorting is the classic test of a contract. “The result is in order” isn’t enough, because an empty list is in order too. You need a second promise: no item is lost, added or changed. This lesson states both and proves a short sort, **insertion sort**, which puts each item into its place in a list that is already in order.

```rattle
#[total]
fn insert(sorted: &[u8], key: u8) -> Vec<u8>
    ensures { result ≡ specs.insert key sorted.now }
{
    let mut out = Vec::new();
    let mut placed = false;
    for &x in sorted {
        if !placed && key <= x {
            out.push(key);
            placed = true;
        }
        out.push(x);
    }
    if !placed {
        out.push(key);
    }
    out
}

#[total]
fn sort(data: &[u8]) -> Vec<u8>
    ensures ordered { specs.Ordered result }
    ensures same { (key : ℕ) → specs.count key result ≡ specs.count key data.now }
{
    let mut out = Vec::new();
    for &x in data {
        out = insert(&out, x);
    }
    out
}

#[unconfined]
fn main() {
    println!("{:?}", sort(&[5, 2, 9, 2]));
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌≤◌, ⊤
from native.Bool use leb, eqb
from std.Bool use cond, Bool, true, false
from std.List use List, [], ◌∷◌

abbrev pub count : ℕ → List ℕ → ℕ
count _ [] = 0
count key (x ∷ rest) = cond (eqb key x) 1 0 + count key rest

-- Every item is at least low, and the items rise from there
abbrev pub From : ℕ → List ℕ → Type 0
From _ [] = ⊤
From low (x ∷ rest) = (low ≤ x) × From x rest

abbrev pub Ordered : List ℕ → Type 0
Ordered xs = From 0 xs

abbrev pub insert : ℕ → List ℕ → List ℕ
insert key [] = key ∷ []
insert key (x ∷ rest) = cond (leb key x) (key ∷ x ∷ rest) (x ∷ insert key rest)

-- What is still to come: the key is written only if it has no place yet
abbrev pub left : Bool → ℕ → List ℕ → List ℕ
left true _ rest = rest
left false key rest = insert key rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌≡◌, false
from Rattle.dock.crate.given use insert-given, sort-given
from Rattle.dock.specs use count, left, Ordered
from std.List use ◌++◌

abbrev pub insert {𝓁} : insert-given {𝓁, _}
insert = record {
  loop-x = λ now. now.out ++ left now.placed now.key now.x-iterator
      ≡ left false now.key now.sorted.now;
}

abbrev pub sort {𝓁} : sort-given {𝓁, _}
sort = record {
  loop-x = λ now. Ordered now.out
      × ((key : ℕ) → count key now.out + count key now.x-iterator ≡ count key now.data.now);
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌≡◌, ◌+◌, ◌≤◌
from Rattle.dock.specs use count, From, insert
from native.Bool use eqb
from std.Bool use cond
from std.List use List, [], ◌∷◌, append-nil, append_assoc
from Rattle.core.specs.Lemmas.Auto use auto

pub insert-from : (low key : ℕ) (xs : List ℕ) → low ≤ key → From low xs → From low (insert key xs)
insert-from low key [] small rising = grind
insert-from low key (x ∷ rest) small rising = grind (insert-from x key rest)

pub insert-count : (key new : ℕ) (xs : List ℕ)
    → count key (insert new xs) ≡ cond (eqb key new) 1 0 + count key xs
insert-count key new [] = grind
insert-count key new (x ∷ rest) = grind (insert-count key new rest)

pub ruleset default_tactic = (auto, append-nil, append_assoc, insert-from, insert-count)
```

**Expected output**

```text
[2, 2, 5, 9]
```

**Step by step**

1. `Ordered` is a **predicate**, a definition that gives a claim (`Type`) and not a number. `From low xs` says that the first item is at least `low`, and that every later item is at least the one before it.
2. `count key xs` tells how often `key` occurs. The clause `same` says that every number occurs as often in the result as in the input. Together, the two clauses leave only one possible result.
3. `insert` promises to equal `specs.insert`, a short definition of the same step. `left` says what is still to be written: the rest with the key put into it, or only the rest once `placed` is true.
4. Two lemmas say what the definition does. `insert-from` keeps a list in order, and `insert-count` adds one to the count of the new item. Each goes through the list by induction.
5. The loop of `sort` needs both facts: `out` is in order, and the counts of `out` and of the items left add up to the counts of the input.

**Split the work.** The loop proof talks about variables such as `placed`, and the lemmas talk about lists. The definition `specs.insert` stands between them. You could try to prove the order directly in the loop, but then each invariant would have to carry all the facts at once. Most larger proofs in Rattle are split this way: the code equals a simple function, and lemmas say what the function does.

| Layer | What it knows |
|---|---|
| Contract | `Ordered` and `count`. Nothing about how the sort works |
| Definition | `insert` on lists. No variables or loops |
| Code | Variables, a vector and a loop |

The contract never names `specs.insert`. So you could replace the body with a faster sort, and no caller would notice.

**Predict** · Somebody replaces the clause `same` with “the result has as many items as the input”. Name a wrong result for `[5, 2]` that the contract would then accept.

<details><summary>Show the reasoning</summary>

`[0, 0]`, for example. It has two items and is in order. The length alone doesn’t say which items they are.

</details>

## Rank the scores and keep the ties
id: ranked_scores
difficulty: hard
minutes: 30
summary: Repair a sort that loses equal scores and prove that nothing is missing.
concepts: sorting, permutation, induction, lemmas

A leaderboard shows all scores of a round, the highest first. For `[5, 2, 9, 2]` it shows `[9, 5, 2, 2]`. Players complain that some of them vanish.

The contract has two parts: the result never rises, and every number occurs as often as in `scores`. The definition `insert` in `specs/Lib.antt` is right. Three things are wrong or missing:

1. The body of `insert` drops a score that is already on the board. Repair it.
2. The loop of `solve` keeps only the order in its invariant. Add the fact about the counts.
3. `proofs/Lib.antt` proves that `insert` keeps the order. Write the lemma that says how `insert` changes a count, and add it to the rule set on the last line.

### Hints
- Two players with the same score need two places. Which line of the body skips the second one?
- For the invariant: for every `key`, its count on the board plus its count in the scores still to come is its count in all scores. Write it as `(key : ℕ) → ...`, joined with `×`.
- The lemma: for every `key`, `score` and `xs`, `count key (insert score xs)` is 1 more than `count key xs` if `key` equals `score`, and the same otherwise. `cond (eqb key score) 1 0` is that 1 or 0.
- Prove it by induction, like the lemma above it. For the empty list, `grind` is enough. For `x ∷ rest`, give `grind` the same lemma for `rest`.

### Starter
```rattle
#[total]
pub fn solve(scores: &[u8]) -> Vec<u8>
    ensures {
        specs.Falling result
        × ((key : ℕ) → specs.count key result ≡ specs.count key scores.now)
    }
{
    #[total]
    fn insert(board: &[u8], score: u8) -> Vec<u8>
        ensures { result ≡ specs.insert score board.now }
    {
        let mut out = Vec::new();
        let mut placed = false;
        for &x in board {
            if !placed && score >= x {
                if score > x {
                    out.push(score);
                }
                placed = true;
            }
            out.push(x);
        }
        if !placed {
            out.push(score);
        }
        out
    }

    let mut board = Vec::new();
    for &x in scores {
        board = insert(&board, x);
    }
    board
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌≤◌, ⊤
from native.Bool use leb, eqb
from std.Bool use cond, Bool, true, false
from std.List use List, [], ◌∷◌

abbrev pub count : ℕ → List ℕ → ℕ
count _ [] = 0
count key (x ∷ rest) = cond (eqb key x) 1 0 + count key rest

abbrev pub Under : ℕ → List ℕ → Type 0
Under _ [] = ⊤
Under high (x ∷ rest) = (x ≤ high) × Under x rest

abbrev pub Falling : List ℕ → Type 0
Falling scores = Under 255 scores

abbrev pub insert : ℕ → List ℕ → List ℕ
insert score [] = score ∷ []
insert score (x ∷ rest) = cond (leb x score) (score ∷ x ∷ rest) (x ∷ insert score rest)

abbrev pub to_come : Bool → ℕ → List ℕ → List ℕ
to_come true _ rest = rest
to_come false score rest = insert score rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌≡◌, false
from Rattle.dock.crate.given use solve-given, solve-block-1-insert-given
from Rattle.dock.specs use count, to_come, Falling
from std.List use ◌++◌

abbrev pub solve-block-1-insert {𝓁} : solve-block-1-insert-given {𝓁, _}
solve-block-1-insert = record {
  loop-x = λ now. now.out ++ to_come now.placed now.score now.x-iterator
      ≡ to_come false now.score now.board.now;
}

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. Falling now.board;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌≡◌, ◌+◌, ◌≤◌
from Rattle.dock.specs use count, Under, insert
from native.Bool use eqb
from std.Bool use cond
from std.List use List, [], ◌∷◌, append-nil, append_assoc
from Rattle.core.specs.Lemmas.Auto use auto

pub insert-under : (high score : ℕ) (xs : List ℕ)
    → score ≤ high → Under high xs → Under high (insert score xs)
insert-under high score [] small falling = grind
insert-under high score (x ∷ rest) small falling = grind (insert-under x score rest)

-- Your lemma about count and insert goes here

pub ruleset default_tactic = (auto, append-nil, append_assoc, insert-under)
```

### Solution
```rattle
#[total]
pub fn solve(scores: &[u8]) -> Vec<u8>
    ensures {
        specs.Falling result
        × ((key : ℕ) → specs.count key result ≡ specs.count key scores.now)
    }
{
    #[total]
    fn insert(board: &[u8], score: u8) -> Vec<u8>
        ensures { result ≡ specs.insert score board.now }
    {
        let mut out = Vec::new();
        let mut placed = false;
        for &x in board {
            if !placed && score >= x {
                out.push(score);
                placed = true;
            }
            out.push(x);
        }
        if !placed {
            out.push(score);
        }
        out
    }

    let mut board = Vec::new();
    for &x in scores {
        board = insert(&board, x);
    }
    board
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌≤◌, ⊤
from native.Bool use leb, eqb
from std.Bool use cond, Bool, true, false
from std.List use List, [], ◌∷◌

abbrev pub count : ℕ → List ℕ → ℕ
count _ [] = 0
count key (x ∷ rest) = cond (eqb key x) 1 0 + count key rest

abbrev pub Under : ℕ → List ℕ → Type 0
Under _ [] = ⊤
Under high (x ∷ rest) = (x ≤ high) × Under x rest

abbrev pub Falling : List ℕ → Type 0
Falling scores = Under 255 scores

abbrev pub insert : ℕ → List ℕ → List ℕ
insert score [] = score ∷ []
insert score (x ∷ rest) = cond (leb x score) (score ∷ x ∷ rest) (x ∷ insert score rest)

abbrev pub to_come : Bool → ℕ → List ℕ → List ℕ
to_come true _ rest = rest
to_come false score rest = insert score rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌≡◌, false
from Rattle.dock.crate.given use solve-given, solve-block-1-insert-given
from Rattle.dock.specs use count, to_come, Falling
from std.List use ◌++◌

abbrev pub solve-block-1-insert {𝓁} : solve-block-1-insert-given {𝓁, _}
solve-block-1-insert = record {
  loop-x = λ now. now.out ++ to_come now.placed now.score now.x-iterator
      ≡ to_come false now.score now.board.now;
}

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. Falling now.board
      × ((key : ℕ) → count key now.board + count key now.x-iterator ≡ count key now.scores.now);
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌≡◌, ◌+◌, ◌≤◌
from Rattle.dock.specs use count, Under, insert
from native.Bool use eqb
from std.Bool use cond
from std.List use List, [], ◌∷◌, append-nil, append_assoc
from Rattle.core.specs.Lemmas.Auto use auto

pub insert-under : (high score : ℕ) (xs : List ℕ)
    → score ≤ high → Under high xs → Under high (insert score xs)
insert-under high score [] small falling = grind
insert-under high score (x ∷ rest) small falling = grind (insert-under x score rest)

pub insert-count : (key score : ℕ) (xs : List ℕ)
    → count key (insert score xs) ≡ cond (eqb key score) 1 0 + count key xs
insert-count key score [] = grind
insert-count key score (x ∷ rest) = grind (insert-count key score rest)

pub ruleset default_tactic = (auto, append-nil, append_assoc, insert-under, insert-count)
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(scores):
    return sorted(scores, reverse=True)

def cases():
    return [dict(zip(['scores'], values)) for values in [
        ([5, 2, 9, 2],),
        ([],),
        ([7],),
        ([3, 3, 3],),
        ([1, 2, 3, 4],),
        ([4, 3, 2, 1],),
        ([255, 0, 255, 0],),
        ([10, 10, 9, 11, 10],),
    ]]

def build():
    return Problem(slug="ranked_scores", title='Rank the scores and keep the ties', difficulty="hard",
                   summary='Repair a sort that loses equal scores and prove that nothing is missing.',
                   params=['scores'], reference=reference, functional_cases=cases)
```

### Editorial
The checker finds the lost tie in the loop of `insert`, because the body no longer matches `specs.insert`. Once the body is right, the order follows from the first lemma, and the counts from yours.

The lemma has to speak about every `key`, and not only about the score that is put in. The contract also promises that all the other scores keep their number, and a lemma about `score` alone says nothing about them.

A sort that keeps the order of equal items is called **stable**. That matters if each score carries a name. Neither the counts nor the order in this contract would say so. It would need a third clause.

```rattle
#[total]
pub fn solve(scores: &[u8]) -> Vec<u8>
    ensures {
        specs.Falling result
        × ((key : ℕ) → specs.count key result ≡ specs.count key scores.now)
    }
{
    #[total]
    fn insert(board: &[u8], score: u8) -> Vec<u8>
        ensures { result ≡ specs.insert score board.now }
    {
        let mut out = Vec::new();
        let mut placed = false;
        for &x in board {
            if !placed && score >= x {
                out.push(score);
                placed = true;
            }
            out.push(x);
        }
        if !placed {
            out.push(score);
        }
        out
    }

    let mut board = Vec::new();
    for &x in scores {
        board = insert(&board, x);
    }
    board
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌≤◌, ⊤
from native.Bool use leb, eqb
from std.Bool use cond, Bool, true, false
from std.List use List, [], ◌∷◌

abbrev pub count : ℕ → List ℕ → ℕ
count _ [] = 0
count key (x ∷ rest) = cond (eqb key x) 1 0 + count key rest

abbrev pub Under : ℕ → List ℕ → Type 0
Under _ [] = ⊤
Under high (x ∷ rest) = (x ≤ high) × Under x rest

abbrev pub Falling : List ℕ → Type 0
Falling scores = Under 255 scores

abbrev pub insert : ℕ → List ℕ → List ℕ
insert score [] = score ∷ []
insert score (x ∷ rest) = cond (leb x score) (score ∷ x ∷ rest) (x ∷ insert score rest)

abbrev pub to_come : Bool → ℕ → List ℕ → List ℕ
to_come true _ rest = rest
to_come false score rest = insert score rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌≡◌, false
from Rattle.dock.crate.given use solve-given, solve-block-1-insert-given
from Rattle.dock.specs use count, to_come, Falling
from std.List use ◌++◌

abbrev pub solve-block-1-insert {𝓁} : solve-block-1-insert-given {𝓁, _}
solve-block-1-insert = record {
  loop-x = λ now. now.out ++ to_come now.placed now.score now.x-iterator
      ≡ to_come false now.score now.board.now;
}

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. Falling now.board
      × ((key : ℕ) → count key now.board + count key now.x-iterator ≡ count key now.scores.now);
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌≡◌, ◌+◌, ◌≤◌
from Rattle.dock.specs use count, Under, insert
from native.Bool use eqb
from std.Bool use cond
from std.List use List, [], ◌∷◌, append-nil, append_assoc
from Rattle.core.specs.Lemmas.Auto use auto

pub insert-under : (high score : ℕ) (xs : List ℕ)
    → score ≤ high → Under high xs → Under high (insert score xs)
insert-under high score [] small falling = grind
insert-under high score (x ∷ rest) small falling = grind (insert-under x score rest)

pub insert-count : (key score : ℕ) (xs : List ℕ)
    → count key (insert score xs) ≡ cond (eqb key score) 1 0 + count key xs
insert-count key score [] = grind
insert-count key score (x ∷ rest) = grind (insert-count key score rest)

pub ruleset default_tactic = (auto, append-nil, append_assoc, insert-under, insert-count)
```

## Two vectors that act as one queue
id: queue_model
minutes: 16
summary: Give a clever data structure the model of a simple one, so that callers see only a list.
concepts: Model, abstraction, queue, Vec

A model can do more than add two numbers. It can hide how a data structure works. A `Vec` is fast at its end and slow at its start, because taking the first item moves all the others. A classic trick makes a queue out of two vectors: new items go to the end of `back`, and items leave from the end of `front`, which holds them in reverse.

| Call | `front` | `back` | The queue it stands for |
|---|---|---|---|
| `push(4)`, `push(7)` | `[]` | `[4, 7]` | 4, 7 |
| `pop()` gives 4 | `[7]` | `[]` | 7 |
| `push(9)` | `[7]` | `[9]` | 7, 9 |

```rattle
use core::marker::Model;

#[derive(Drop)]
struct Queue {
    front: Vec<u8>,
    back: Vec<u8>,
}

impl Model for Queue {
    ghost Value = { List ℕ };
    ghost Queue = { λ front back. specs.backward front ++ back };
    ghost any = { [] };
}

impl Queue {
    #[total]
    fn new() -> Queue
        ensures { result ≡ [] }
    {
        Queue { front: Vec::new(), back: Vec::new() }
    }

    #[total]
    fn push(&mut self, item: u8)
        ensures { self.new ≡ self.old ++ (item ∷ []) }
    {
        self.back.push(item);
    }

    #[total]
    fn pop(&mut self) -> u8
        ensures { (result ≡ specs.first self.old) × (self.new ≡ specs.others self.old) }
    {
        if self.front.is_empty() {
            while let Some(x) = self.back.pop() {
                self.front.push(x);
            }
        }
        match self.front.pop() {
            Some(x) => x,
            None => 0,
        }
    }
}

#[unconfined]
fn main() {
    let mut q = Queue::new();
    q.push(4);
    q.push(7);
    println!("{} {} {}", q.pop(), q.pop(), q.pop());
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ
from std.List use List, [], ◌∷◌, reverse

abbrev pub backward : List ℕ → List ℕ
backward xs = reverse xs

abbrev pub first : List ℕ → ℕ
first [] = 0
first (x ∷ _) = x

abbrev pub others : List ℕ → List ℕ
others [] = []
others (_ ∷ rest) = rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌
from Rattle.dock.crate.given use impl-Queue-pop-given
from native.List use length
from std.List use ◌++◌, reverse

abbrev pub impl-Queue-pop {𝓁} : impl-Queue-pop-given {𝓁, _}
impl-Queue-pop = record {
  loop-self = λ now. now.fields_of-self.back ++ reverse now.fields_of-self.front
      ≡ now.fields_of-self-initial.back;
  loop-self-measure = λ now. length now.fields_of-self.back;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌≡◌, ◌-◌, ◌+◌
from Prim.Native.Nat use zero, suc
from native.List use get_elem?, length, take
from std.List use List, [], ◌∷◌, ◌++◌, append-nil, append_assoc, reverse, reverse-append, reverse-cons
from std.Option use some as Some
from Rattle.core.specs.Lemmas.Auto use auto

-- A list is everything before its last item, and then that item
pub split-at : (xs : List ℕ) (i last : ℕ) → length xs ≡ i + 1 → get_elem? xs i ≡ Some last
    → take i xs ++ (last ∷ []) ≡ xs
split-at [] i last size found = grind
split-at (x ∷ []) zero last size found = grind
split-at (x ∷ y ∷ rest) zero last size found = grind
split-at (x ∷ rest) (suc i) last size found = grind (split-at rest i last)

pub split-last : (xs : List ℕ) (last : ℕ) → get_elem? xs (length xs - 1) ≡ Some last
    → take (length xs - 1) xs ++ (last ∷ []) ≡ xs
split-last [] last found = grind
split-last (x ∷ rest) last found = grind (split-at (x ∷ rest) (length rest) last)

pub reverse-last : (xs : List ℕ) (last : ℕ) → get_elem? xs (length xs - 1) ≡ Some last
    → reverse xs ≡ last ∷ reverse (take (length xs - 1) xs)
reverse-last xs last found =
    grind (split-last xs last found, reverse-append (take (length xs - 1) xs) (last ∷ []))

-- Moving the last item to the other vector, seen from both sides
pub move-last : (xs more : List ℕ) (last : ℕ) → get_elem? xs (length xs - 1) ≡ Some last
    → take (length xs - 1) xs ++ (last ∷ more) ≡ xs ++ more
move-last xs more last found =
    grind (split-last xs last found, append_assoc (take (length xs - 1) xs) (last ∷ []) more)

pub reverse-push : (xs : List ℕ) (last : ℕ) → reverse (xs ++ (last ∷ [])) ≡ last ∷ reverse xs
reverse-push xs last = grind (reverse-append xs (last ∷ []))

pub ruleset default_tactic = (auto, append-nil, append_assoc, reverse-cons, reverse-last, move-last, reverse-push)
```

**Expected output**

```text
4 7 0
```

**Step by step**

1. `Value` is `List ℕ`, so a contract sees a queue as one list. The line `ghost Queue` says which list: `front` read backward, followed by `back`.
2. `push` promises that the item is added at the end of the list. It never mentions a vector.
3. `pop` has more to do when `front` is empty. The loop moves everything from `back` to `front`, which turns the order around. The list that the queue stands for is the same before and after.
4. In the proof of the loop, `now.fields_of-self.back` is the vector itself and not the model, and `-initial` is its value before the loop. The invariant says that the items that have left `back` sit in reverse in `front`. The lemmas say what taking the last item does to a list, and you can read them as given.
5. Callers get two facts from `pop`: the result was the first item, and the others are left. An empty queue gives 0.

**Why this pays off.** Each item moves once from `back` to `front`, so a long run of calls stays fast on average. That argument is about speed, and callers don’t have to know it. You could switch to a `VecDeque` tomorrow. If the new type has the same model and the same clauses, no caller’s proof changes.

**The condition that matters.** The items may move only when `front` is empty. Otherwise the newer items would land on top of the older ones and leave first. A test with a few calls in a row easily misses that, and the proof of `pop` doesn’t.

**Predict** · `front` is `[8, 3]` and `back` is `[5]`. Which list does the queue stand for, and what does `pop` return?

<details><summary>Show the reasoning</summary>

The list is 3, 8, 5: `front` backward, then `back`. `pop` takes 3 from the end of `front`.

</details>

## Serve tickets in order
id: ticket_queue
difficulty: hard
minutes: 30
summary: Find the model and the missing test that make two vectors serve in the right order.
concepts: Model, abstraction, queue, loop invariant

A service desk reads a list of events. An event of 0 means “serve the next person”. Any other number is a ticket that joins the queue. `solve` returns the tickets in the order in which they were served, with 0 when nobody was waiting. For `[4, 7, 0, 9, 0, 0, 0]` it returns `[4, 7, 9, 0]`.

`specs.served` describes this on a plain list. The program uses two vectors, as in the lesson, and has three mistakes or gaps:

1. The line `ghost Queue` says which list the two vectors stand for. It has the wrong order.
2. `pop` serves people in the wrong order when somebody arrives between two calls.
3. The loop of `solve` has no useful invariant.

Keep the contracts of `push` and `pop`.

### Hints
- `push` adds to the end of `back`, and `pop` takes from the end of `front`. So which of the two vectors must be read backward in the model? `specs.backward` does that.
- Look at the table in the lesson. What must be true of `front` before the items of `back` may move?
- The invariant: the tickets served so far, followed by what `served` still produces from the queue and the events to come, is what it produces from an empty queue and all events. In a proof, `now.queue` is the list from the model.

### Starter
```rattle
#[total]
pub fn solve(events: &[u8]) -> Vec<u8>
    ensures { result ≡ specs.served [] events.now }
{
    #[derive(Drop)]
    struct Queue {
        front: Vec<u8>,
        back: Vec<u8>,
    }

    impl core::marker::Model for Queue {
        ghost Value = { List ℕ };
        ghost Queue = { λ front back. front ++ back };
        ghost any = { [] };
    }

    impl Queue {
        #[total]
        fn push(&mut self, ticket: u8)
            ensures { self.new ≡ self.old ++ (ticket ∷ []) }
        {
            self.back.push(ticket);
        }

        #[total]
        fn pop(&mut self) -> u8
            ensures { (result ≡ specs.first self.old) × (self.new ≡ specs.others self.old) }
        {
            while let Some(x) = self.back.pop() {
                self.front.push(x);
            }
            match self.front.pop() {
                Some(x) => x,
                None => 0,
            }
        }
    }

    let mut queue = Queue { front: Vec::new(), back: Vec::new() };
    let mut out = Vec::new();
    for &event in events {
        if event == 0 {
            out.push(queue.pop());
        } else {
            queue.push(event);
        }
    }
    out
}

//@ specs/Lib.antt
from Prim.Native.Nat use ℕ, zero, suc
from std.List use List, [], ◌∷◌, ◌++◌, reverse

abbrev pub backward : List ℕ → List ℕ
backward xs = reverse xs

abbrev pub first : List ℕ → ℕ
first [] = 0
first (x ∷ _) = x

abbrev pub others : List ℕ → List ℕ
others [] = []
others (_ ∷ rest) = rest

abbrev pub served : List ℕ → List ℕ → List ℕ
served _ [] = []
served queue (zero ∷ rest) = first queue ∷ served (others queue) rest
served queue (suc n ∷ rest) = served (queue ++ (suc n ∷ [])) rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌
from Rattle.dock.crate.given use solve-given, solve-block-1-impl-Queue-pop-given
from native.List use length
from Rattle.dock.specs use served
from std.List use [], ◌++◌, reverse

abbrev pub solve-block-1-impl-Queue-pop {𝓁} : solve-block-1-impl-Queue-pop-given {𝓁, _}
solve-block-1-impl-Queue-pop = record {
  loop-self = λ now. now.fields_of-self.back ++ reverse now.fields_of-self.front
      ≡ now.fields_of-self-initial.back;
  loop-self-measure = λ now. length now.fields_of-self.back;
}

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-event = λ now. now.out ≡ now.out;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌≡◌, ◌-◌, ◌+◌
from Prim.Native.Nat use zero, suc
from native.List use get_elem?, length, take
from std.List use List, [], ◌∷◌, ◌++◌, append-nil, append_assoc, reverse, reverse-append, reverse-cons
from std.Option use some as Some
from Rattle.core.specs.Lemmas.Auto use auto

-- A list is everything before its last item, and then that item
pub split-at : (xs : List ℕ) (i last : ℕ) → length xs ≡ i + 1 → get_elem? xs i ≡ Some last
    → take i xs ++ (last ∷ []) ≡ xs
split-at [] i last size found = grind
split-at (x ∷ []) zero last size found = grind
split-at (x ∷ y ∷ rest) zero last size found = grind
split-at (x ∷ rest) (suc i) last size found = grind (split-at rest i last)

pub split-last : (xs : List ℕ) (last : ℕ) → get_elem? xs (length xs - 1) ≡ Some last
    → take (length xs - 1) xs ++ (last ∷ []) ≡ xs
split-last [] last found = grind
split-last (x ∷ rest) last found = grind (split-at (x ∷ rest) (length rest) last)

pub reverse-last : (xs : List ℕ) (last : ℕ) → get_elem? xs (length xs - 1) ≡ Some last
    → reverse xs ≡ last ∷ reverse (take (length xs - 1) xs)
reverse-last xs last found =
    grind (split-last xs last found, reverse-append (take (length xs - 1) xs) (last ∷ []))

-- Moving the last item to the other vector, seen from both sides
pub move-last : (xs more : List ℕ) (last : ℕ) → get_elem? xs (length xs - 1) ≡ Some last
    → take (length xs - 1) xs ++ (last ∷ more) ≡ xs ++ more
move-last xs more last found =
    grind (split-last xs last found, append_assoc (take (length xs - 1) xs) (last ∷ []) more)

pub reverse-push : (xs : List ℕ) (last : ℕ) → reverse (xs ++ (last ∷ [])) ≡ last ∷ reverse xs
reverse-push xs last = grind (reverse-append xs (last ∷ []))

pub ruleset default_tactic = (auto, append-nil, append_assoc, reverse-cons, reverse-last, move-last, reverse-push)
```

### Solution
```rattle
#[total]
pub fn solve(events: &[u8]) -> Vec<u8>
    ensures { result ≡ specs.served [] events.now }
{
    #[derive(Drop)]
    struct Queue {
        front: Vec<u8>,
        back: Vec<u8>,
    }

    impl core::marker::Model for Queue {
        ghost Value = { List ℕ };
        ghost Queue = { λ front back. specs.backward front ++ back };
        ghost any = { [] };
    }

    impl Queue {
        #[total]
        fn push(&mut self, ticket: u8)
            ensures { self.new ≡ self.old ++ (ticket ∷ []) }
        {
            self.back.push(ticket);
        }

        #[total]
        fn pop(&mut self) -> u8
            ensures { (result ≡ specs.first self.old) × (self.new ≡ specs.others self.old) }
        {
            if self.front.is_empty() {
                while let Some(x) = self.back.pop() {
                    self.front.push(x);
                }
            }
            match self.front.pop() {
                Some(x) => x,
                None => 0,
            }
        }
    }

    let mut queue = Queue { front: Vec::new(), back: Vec::new() };
    let mut out = Vec::new();
    for &event in events {
        if event == 0 {
            out.push(queue.pop());
        } else {
            queue.push(event);
        }
    }
    out
}

//@ specs/Lib.antt
from Prim.Native.Nat use ℕ, zero, suc
from std.List use List, [], ◌∷◌, ◌++◌, reverse

abbrev pub backward : List ℕ → List ℕ
backward xs = reverse xs

abbrev pub first : List ℕ → ℕ
first [] = 0
first (x ∷ _) = x

abbrev pub others : List ℕ → List ℕ
others [] = []
others (_ ∷ rest) = rest

abbrev pub served : List ℕ → List ℕ → List ℕ
served _ [] = []
served queue (zero ∷ rest) = first queue ∷ served (others queue) rest
served queue (suc n ∷ rest) = served (queue ++ (suc n ∷ [])) rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌
from Rattle.dock.crate.given use solve-given, solve-block-1-impl-Queue-pop-given
from native.List use length
from Rattle.dock.specs use served
from std.List use [], ◌++◌, reverse

abbrev pub solve-block-1-impl-Queue-pop {𝓁} : solve-block-1-impl-Queue-pop-given {𝓁, _}
solve-block-1-impl-Queue-pop = record {
  loop-self = λ now. now.fields_of-self.back ++ reverse now.fields_of-self.front
      ≡ now.fields_of-self-initial.back;
  loop-self-measure = λ now. length now.fields_of-self.back;
}

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-event = λ now. now.out ++ served now.queue now.event-iterator ≡ served [] now.events.now;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌≡◌, ◌-◌, ◌+◌
from Prim.Native.Nat use zero, suc
from native.List use get_elem?, length, take
from std.List use List, [], ◌∷◌, ◌++◌, append-nil, append_assoc, reverse, reverse-append, reverse-cons
from std.Option use some as Some
from Rattle.core.specs.Lemmas.Auto use auto

-- A list is everything before its last item, and then that item
pub split-at : (xs : List ℕ) (i last : ℕ) → length xs ≡ i + 1 → get_elem? xs i ≡ Some last
    → take i xs ++ (last ∷ []) ≡ xs
split-at [] i last size found = grind
split-at (x ∷ []) zero last size found = grind
split-at (x ∷ y ∷ rest) zero last size found = grind
split-at (x ∷ rest) (suc i) last size found = grind (split-at rest i last)

pub split-last : (xs : List ℕ) (last : ℕ) → get_elem? xs (length xs - 1) ≡ Some last
    → take (length xs - 1) xs ++ (last ∷ []) ≡ xs
split-last [] last found = grind
split-last (x ∷ rest) last found = grind (split-at (x ∷ rest) (length rest) last)

pub reverse-last : (xs : List ℕ) (last : ℕ) → get_elem? xs (length xs - 1) ≡ Some last
    → reverse xs ≡ last ∷ reverse (take (length xs - 1) xs)
reverse-last xs last found =
    grind (split-last xs last found, reverse-append (take (length xs - 1) xs) (last ∷ []))

-- Moving the last item to the other vector, seen from both sides
pub move-last : (xs more : List ℕ) (last : ℕ) → get_elem? xs (length xs - 1) ≡ Some last
    → take (length xs - 1) xs ++ (last ∷ more) ≡ xs ++ more
move-last xs more last found =
    grind (split-last xs last found, append_assoc (take (length xs - 1) xs) (last ∷ []) more)

pub reverse-push : (xs : List ℕ) (last : ℕ) → reverse (xs ++ (last ∷ [])) ≡ last ∷ reverse xs
reverse-push xs last = grind (reverse-append xs (last ∷ []))

pub ruleset default_tactic = (auto, append-nil, append_assoc, reverse-cons, reverse-last, move-last, reverse-push)
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(events):
    queue, out = [], []
    for event in events:
        if event:
            queue.append(event)
        else:
            out.append(queue.pop(0) if queue else 0)
    return out

def cases():
    return [dict(zip(['events'], values)) for values in [
        ([4, 7, 0, 9, 0, 0, 0],),
        ([],),
        ([0],),
        ([1, 2, 3],),
        ([1, 2, 3, 0, 0, 0],),
        ([1, 2, 0, 3, 4, 0, 0, 0],),
        ([255, 0, 0, 1, 0],),
    ]]

def build():
    return Problem(slug="ticket_queue", title='Serve tickets in order', difficulty="hard",
                   summary='Find the model and the missing test that make two vectors serve in the right order.',
                   params=['events'], reference=reference, functional_cases=cases)
```

### Editorial
The model decides everything else. With `reverse front ++ back`, moving the items when `front` is empty doesn’t change the list, and `pop` takes its first item. With any other order, the clauses of `push` or `pop` can’t be proved.

The loop of `solve` never mentions `front` or `back`. Outside its methods the queue is one list, so the invariant is the usual one for a loop that builds a vector.

The starter moved the items on every call. That is right as long as `front` happens to be empty, which it is when all tickets arrive before the first one is served.

```rattle
#[total]
pub fn solve(events: &[u8]) -> Vec<u8>
    ensures { result ≡ specs.served [] events.now }
{
    #[derive(Drop)]
    struct Queue {
        front: Vec<u8>,
        back: Vec<u8>,
    }

    impl core::marker::Model for Queue {
        ghost Value = { List ℕ };
        ghost Queue = { λ front back. specs.backward front ++ back };
        ghost any = { [] };
    }

    impl Queue {
        #[total]
        fn push(&mut self, ticket: u8)
            ensures { self.new ≡ self.old ++ (ticket ∷ []) }
        {
            self.back.push(ticket);
        }

        #[total]
        fn pop(&mut self) -> u8
            ensures { (result ≡ specs.first self.old) × (self.new ≡ specs.others self.old) }
        {
            if self.front.is_empty() {
                while let Some(x) = self.back.pop() {
                    self.front.push(x);
                }
            }
            match self.front.pop() {
                Some(x) => x,
                None => 0,
            }
        }
    }

    let mut queue = Queue { front: Vec::new(), back: Vec::new() };
    let mut out = Vec::new();
    for &event in events {
        if event == 0 {
            out.push(queue.pop());
        } else {
            queue.push(event);
        }
    }
    out
}

//@ specs/Lib.antt
from Prim.Native.Nat use ℕ, zero, suc
from std.List use List, [], ◌∷◌, ◌++◌, reverse

abbrev pub backward : List ℕ → List ℕ
backward xs = reverse xs

abbrev pub first : List ℕ → ℕ
first [] = 0
first (x ∷ _) = x

abbrev pub others : List ℕ → List ℕ
others [] = []
others (_ ∷ rest) = rest

abbrev pub served : List ℕ → List ℕ → List ℕ
served _ [] = []
served queue (zero ∷ rest) = first queue ∷ served (others queue) rest
served queue (suc n ∷ rest) = served (queue ++ (suc n ∷ [])) rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌
from Rattle.dock.crate.given use solve-given, solve-block-1-impl-Queue-pop-given
from native.List use length
from Rattle.dock.specs use served
from std.List use [], ◌++◌, reverse

abbrev pub solve-block-1-impl-Queue-pop {𝓁} : solve-block-1-impl-Queue-pop-given {𝓁, _}
solve-block-1-impl-Queue-pop = record {
  loop-self = λ now. now.fields_of-self.back ++ reverse now.fields_of-self.front
      ≡ now.fields_of-self-initial.back;
  loop-self-measure = λ now. length now.fields_of-self.back;
}

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-event = λ now. now.out ++ served now.queue now.event-iterator ≡ served [] now.events.now;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌≡◌, ◌-◌, ◌+◌
from Prim.Native.Nat use zero, suc
from native.List use get_elem?, length, take
from std.List use List, [], ◌∷◌, ◌++◌, append-nil, append_assoc, reverse, reverse-append, reverse-cons
from std.Option use some as Some
from Rattle.core.specs.Lemmas.Auto use auto

-- A list is everything before its last item, and then that item
pub split-at : (xs : List ℕ) (i last : ℕ) → length xs ≡ i + 1 → get_elem? xs i ≡ Some last
    → take i xs ++ (last ∷ []) ≡ xs
split-at [] i last size found = grind
split-at (x ∷ []) zero last size found = grind
split-at (x ∷ y ∷ rest) zero last size found = grind
split-at (x ∷ rest) (suc i) last size found = grind (split-at rest i last)

pub split-last : (xs : List ℕ) (last : ℕ) → get_elem? xs (length xs - 1) ≡ Some last
    → take (length xs - 1) xs ++ (last ∷ []) ≡ xs
split-last [] last found = grind
split-last (x ∷ rest) last found = grind (split-at (x ∷ rest) (length rest) last)

pub reverse-last : (xs : List ℕ) (last : ℕ) → get_elem? xs (length xs - 1) ≡ Some last
    → reverse xs ≡ last ∷ reverse (take (length xs - 1) xs)
reverse-last xs last found =
    grind (split-last xs last found, reverse-append (take (length xs - 1) xs) (last ∷ []))

-- Moving the last item to the other vector, seen from both sides
pub move-last : (xs more : List ℕ) (last : ℕ) → get_elem? xs (length xs - 1) ≡ Some last
    → take (length xs - 1) xs ++ (last ∷ more) ≡ xs ++ more
move-last xs more last found =
    grind (split-last xs last found, append_assoc (take (length xs - 1) xs) (last ∷ []) more)

pub reverse-push : (xs : List ℕ) (last : ℕ) → reverse (xs ++ (last ∷ [])) ≡ last ∷ reverse xs
reverse-push xs last = grind (reverse-append xs (last ∷ []))

pub ruleset default_tactic = (auto, append-nil, append_assoc, reverse-cons, reverse-last, move-last, reverse-push)
```

## Test a definition before you trust it
id: tested_definition
minutes: 14
summary: Check a definition in a specification on examples and with a small law.
concepts: specification, definitions, refl, lemmas

When a contract calls a function from `specs/Lib.antt`, that definition becomes part of the promise. A mistake in it is a mistake in the contract, and the checker will then help you prove the wrong thing. So test definitions as you test code. In AnTT a test is a small lemma, and it runs when the program is checked.

The function below finds the longest streak of days without an accident. A 0 is a day without one.

```rattle
#[total]
fn best_streak(days: &[u8]) -> u8
    requires { length days.now < 256 }
    ensures { result ≡ specs.longest 0 days.now }
{
    let mut best = 0;
    let mut run = 0;
    for &x in days {
        if x == 0 {
            run += 1;
            if run > best { best = run; }
        } else {
            run = 0;
        }
    }
    best
}

#[unconfined]
fn main() {
    println!("{}", best_streak(&[0, 3, 0, 0, 5]));
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌, max
from native.Bool use eqb
from std.Bool use cond
from std.List use List, [], ◌∷◌

abbrev pub longest : ℕ → List ℕ → ℕ
longest run [] = run
longest run (x ∷ rest) = max run (cond (eqb x 0) (longest (run + 1) rest) (longest 0 rest))

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌+◌, ◌≡◌, ◌≤◌, max
from Rattle.dock.crate.given use best_streak-given
from Rattle.dock.specs use longest
from native.List use length

abbrev pub best_streak {𝓁} : best_streak-given {𝓁, _}
best_streak = record {
  loop-x = λ now. (now.run ≤ now.best) × (now.best + length now.x-iterator ≤ length now.days.now)
      × (max now.best (longest now.run now.x-iterator) ≡ longest 0 now.days.now);
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ℕ, List, [], ◌∷◌, ◌≡◌, ◌≤◌, ◌+◌
from Rattle.dock.specs use longest
from native.List use length
from std.Path use refl
from Rattle.core.specs.Lemmas.Auto use auto

two-of-five : longest 0 (0 ∷ 3 ∷ 0 ∷ 0 ∷ 5 ∷ []) ≡ 2
two-of-five = refl

no-days : longest 0 [] ≡ 0
no-days = refl

pub at-most-all : (run : ℕ) (days : List ℕ) → longest run days ≤ run + length days
at-most-all run [] = grind
at-most-all run (x ∷ rest) = grind (at-most-all (run + 1) rest, at-most-all 0 rest)

pub ruleset default_tactic = (auto, at-most-all)
```

**Expected output**

```text
2
```

**Step by step**

1. `longest run days` carries the streak that is running now. A 0 makes it longer, any other day starts again from 0, and `max` keeps the best value seen.
2. `two-of-five` is a test. Both sides compute to a number, and `refl` proves that they are the same number. A wrong expectation is an error when you check the file.
3. `no-days` tests the boundary, an empty list.
4. `at-most-all` is a **law**, a fact that has to hold for every list if the definition means what you think. A streak can’t be longer than the running one plus all days left. Its proof is an induction, because no list of examples covers every list.

**What to test**

| Test | What it finds |
|---|---|
| The empty list, and one item | A wrong first case |
| An example worked out by hand from the sentence, not from the code | A definition that repeats the mistake in the code |
| A case with a tie, or with the interesting item at the end | A streak that is only counted when it is broken |
| A law for every list | Whatever the examples missed |

The second row matters most. If you copy the loop into a definition, the proof succeeds and tells you only that the two copies agree. A definition should be simpler than the code, or it should at least be tested against numbers that came from somewhere else.

**Predict** · Suppose the first case were `longest _ [] = 0`. Which test would fail?

<details><summary>Show the reasoning</summary>

Neither example. In `two-of-five` the best streak ends before the list does, and `max` has already kept it. A list such as `[1, 0]` ends in its best streak, but `max run` is only taken before each day, so the last day is lost. The two tests here miss it. The third row of the table asks for exactly this case.

</details>

## Specify the largest fall in a price
id: largest_fall
difficulty: hard
minutes: 30
summary: Write a definition, test it and use it as the contract of a finished function.
concepts: specification, definitions, loop invariant, contracts

Investors ask how bad a bad time can get:

> The **largest fall** of a list of prices is the greatest difference between a price and a later one that is lower. If the price never falls, it is 0.

For `[50, 80, 60, 90, 40, 70]` it is 50, from 90 down to 40. The body of `solve` computes it in one pass and is right. Its contract says `ensures { ⊤ }`, which promises nothing.

1. Complete the definition `fall` in `specs/Lib.antt`. `fall high prices` is the largest fall when `high` is the highest price seen so far.
2. Use it in the contract of `solve`.
3. Write the loop invariant that connects the two.

For each test case, a caller has to prove the right answer from your contract alone. So a definition that is wrong can’t pass, even if you prove that the code agrees with it.

### Hints
- With no prices left, the fall is 0. With a price `x`, there are two candidates: the fall from `high` to `x`, and the largest fall in the rest.
- `high - x` stops at 0 when `x` is the higher one. For the rest, the highest price so far is `max high x`.
- Before the loop, no price has been seen, so `high` is 0.
- The invariant has the same shape as for a running maximum: `max` of the worst fall so far and the largest fall still to come is the answer for all prices.

### Starter
```rattle
#[total]
pub fn solve(prices: &[u8]) -> u8
    ensures { ⊤ }
{
    let mut high = 0;
    let mut worst = 0;
    for &x in prices {
        if x > high {
            high = x;
        } else if high - x > worst {
            worst = high - x;
        }
    }
    worst
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌-◌, max
from std.List use List, [], ◌∷◌

abbrev pub fall : ℕ → List ℕ → ℕ
fall _ [] = 0
fall high (x ∷ rest) = 0

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌, max
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use fall

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. now.worst ≡ now.worst;
}
```

### Solution
```rattle
#[total]
pub fn solve(prices: &[u8]) -> u8
    ensures { result ≡ specs.fall 0 prices.now }
{
    let mut high = 0;
    let mut worst = 0;
    for &x in prices {
        if x > high {
            high = x;
        } else if high - x > worst {
            worst = high - x;
        }
    }
    worst
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌-◌, max
from std.List use List, [], ◌∷◌

abbrev pub fall : ℕ → List ℕ → ℕ
fall _ [] = 0
fall high (x ∷ rest) = max (high - x) (fall (max high x) rest)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌, max
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use fall

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. max now.worst (fall now.high now.x-iterator) ≡ fall 0 now.prices.now;
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(prices):
    return max([a - b for i, a in enumerate(prices) for b in prices[i + 1:]] + [0])

def cases():
    return [dict(zip(['prices'], values)) for values in [
        ([50, 80, 60, 90, 40, 70],),
        ([],),
        ([9],),
        ([1, 2, 3],),
        ([3, 2, 1],),
        ([255, 0],),
        ([10, 4, 20, 15, 30, 26],),
        ([7, 7, 7],),
    ]]

def build():
    return Problem(slug="largest_fall", title='Specify the largest fall in a price', difficulty="hard",
                   summary='Write a definition, test it and use it as the contract of a finished function.',
                   params=['prices'], reference=reference, functional_cases=cases)
```

### Editorial
The definition goes through the prices once and carries the highest one, as the loop does. That makes the invariant short. It also means that a mistake in your idea could sit in both places. The callers test the definition against answers that were worked out another way, by comparing every pair of prices.

A definition that is closer to the sentence would say: for each price, take the largest difference to a later one, and then take the maximum of those. It is easier to trust and harder to connect with the loop. In a larger project you would write that one in the contract and prove a lemma that both definitions agree.

```rattle
#[total]
pub fn solve(prices: &[u8]) -> u8
    ensures { result ≡ specs.fall 0 prices.now }
{
    let mut high = 0;
    let mut worst = 0;
    for &x in prices {
        if x > high {
            high = x;
        } else if high - x > worst {
            worst = high - x;
        }
    }
    worst
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌-◌, max
from std.List use List, [], ◌∷◌

abbrev pub fall : ℕ → List ℕ → ℕ
fall _ [] = 0
fall high (x ∷ rest) = max (high - x) (fall (max high x) rest)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌, max
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use fall

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. max now.worst (fall now.high now.x-iterator) ≡ fall 0 now.prices.now;
}
```

## Nothing gained and nothing lost
id: conservation
minutes: 16
summary: Promise that a total stays the same, and prove what one changed item does to it.
concepts: conservation, contracts, list update, lemmas

Some systems have one rule that matters more than all the others. Money moves between accounts, and the bank’s total stays the same. Boxes move between bins, and none disappears. Such a rule is a **conservation law**, and it makes a strong and short contract: it holds after every call, whether the call did anything or refused.

```rattle
#[total]
fn move_stock(bins: &mut [u8], from: usize, to: usize, count: u8)
    requires { (from < length bins.old) × (to < length bins.old) }
    ensures { specs.total bins.new ≡ specs.total bins.old }
{
    if from == to || bins[from] < count || bins[to] > 255 - count {
        return;
    }
    bins[from] -= count;
    bins[to] += count;
}

#[unconfined]
fn main() {
    let mut bins = [9u8, 4, 250];
    move_stock(&mut bins, 0, 1, 5);
    move_stock(&mut bins, 1, 2, 7);
    println!("{:?}", bins);
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, List, [], ◌∷◌, ◌+◌

abbrev pub total : List ℕ → ℕ
total [] = 0
total (x ∷ rest) = x + total rest

//@ proofs/Lib.antt
from Prim.Native.Nat use zero, suc
from RattleGenerated.Prelude use ℕ, List, [], ◌∷◌, ◌+◌, ◌≡◌, ◌≢◌
from native.List use set, get_elem?
from std.Option use some as Some
from Rattle.dock.specs use total
from Rattle.core.specs.Lemmas.Auto use auto

pub total-set : (xs : List ℕ) (i old new : ℕ) → get_elem? xs i ≡ Some old
    → total (set xs i new) + old ≡ total xs + new
total-set [] i old new found = grind
total-set (x ∷ rest) zero old new found = grind
total-set (x ∷ rest) (suc i) old new found = grind (total-set rest i old new found)

-- A write leaves every other position as it was
pub read-other : (xs : List ℕ) (i j new value : ℕ) → i ≢ j → get_elem? (set xs i new) j ≡ Some value
    → get_elem? xs j ≡ Some value
read-other [] i j new value differ found = grind
read-other (x ∷ rest) zero zero new value differ found = grind
read-other (x ∷ rest) zero (suc j) new value differ found = grind
read-other (x ∷ rest) (suc i) zero new value differ found = grind
read-other (x ∷ rest) (suc i) (suc j) new value differ found = grind (read-other rest i j new value)

pub ruleset default_tactic = (auto, total-set, read-other)
```

**Expected output**

```text
[4, 9, 250]
```

**Step by step**

1. The contract compares one number before and after the call: the total of all bins. The two positions must exist, and nothing else is asked of the caller.
2. The body checks everything before the first write. If the first bin has too few boxes or the second has no room, nothing changes. The second call in `main` is refused for that reason, since 250 + 7 is more than 255.
3. `total-set` says what one changed item does to the total: the new total plus the old item equals the old total plus the new item. It avoids subtraction, which would stop at 0.
4. `read-other` says that a write leaves the other positions alone. The tactic needs it to know that the second bin still has room after the first write.
5. The tactic uses `total-set` twice, once for each changed bin. The `count` taken from one bin is the `count` added to the other, so the two changes cancel out.

**What the law doesn’t say.** A conservation law is strong and still incomplete. Here are bodies that keep it:

| Body | Total | What is wrong |
|---|---|---|
| Do nothing | Same | Every move is refused |
| Move the boxes to the wrong bin | Same | The caller’s bins have the wrong counts |
| Move one box fewer | Same | The caller asked for `count` |

So use it as one clause among others. The other clauses may be long and may change with every version of the program. This one stays, and it is the one to show to an auditor.

**The same bin twice.** Why does the body ask `from == to`? Without that test, the body would still be right: one bin gives `count` away and gets it back. But the room was checked before the first write, so the proof would need one more fact, about reading an item that was just written. Leaving the case out keeps the proof short. A version that reads both bins first and then writes both sums would be worse: with one bin in both roles it creates boxes from nothing. This pair of equal arguments is a famous source of bugs in payment code.

**Predict** · Suppose the last line were `bins[to] = bins[to].saturating_add(count)`, and the check for room were gone. Would the contract still be proved?

<details><summary>Show the reasoning</summary>

No. If the second bin holds 250 and gets 7, `saturating_add` stops at 255. Five boxes arrive and seven left. The checker reports such an input.

</details>

## Transfer coins without losing any
id: transfer_total
difficulty: hard
minutes: 25
summary: Repair a transfer that destroys coins and write the lemma that proves the total stays the same.
concepts: conservation, list update, induction, overflow

A game keeps the coins of each player in a byte. `solve` moves `amount` coins from account `sender` to account `receiver` and returns all accounts.

- If a position doesn’t exist, the sender has too few coins or the receiver has no room, nothing changes.
- The total of all accounts is the same before and after. The contract says so.

For `[9, 4, 250]`, from 0 to 1, with 5 coins, the result is `[4, 9, 250]`. From 0 to 2 with 6 coins, nothing changes, because 250 + 6 is more than 255.

The starter uses `saturating_add`, so coins vanish when the receiver is nearly full. Repair the body. Then complete the lemma `total-set` in `proofs/Lib.antt`, which says what one changed item does to a total.

### Hints
- Before anybody pays, ask whether the coins fit: `book[to] > 255 - amount`. Then an ordinary addition is safe. If sender and receiver are the same, return at once. That case would need a proof of its own.
- `get_elem? xs i ≡ Some old` says that the item at position `i` is `old`. The lemma has the same shape as in the lesson: the new total plus the old item equals the old total plus the new item.
- For the empty list, `grind` finishes. For `x ∷ rest`, split on the position. For position 0, the changed item is the first one, and `grind` can finish. For `suc i`, give `grind` the lemma for `rest` and `i`.

### Starter
```rattle
#[total]
pub fn solve(accounts: &[u8], sender: u8, receiver: u8, amount: u8) -> Vec<u8>
    ensures { specs.total result ≡ specs.total accounts.now }
{
    let mut book = accounts.to_vec();
    let from = sender as usize;
    let to = receiver as usize;
    if from >= book.len() || to >= book.len() {
        return book;
    }
    if book[from] < amount {
        return book;
    }
    book[from] -= amount;
    book[to] = book[to].saturating_add(amount);
    book
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, List, [], ◌∷◌, ◌+◌

abbrev pub total : List ℕ → ℕ
total [] = 0
total (x ∷ rest) = x + total rest

//@ proofs/Lib.antt
from Prim.Native.Nat use zero, suc
from RattleGenerated.Prelude use ℕ, List, [], ◌∷◌, ◌+◌, ◌≡◌, ◌≢◌
from native.List use set, get_elem?
from std.Option use some as Some
from Rattle.dock.specs use total
from Rattle.core.specs.Lemmas.Auto use auto

pub total-set : (xs : List ℕ) (i old new : ℕ) → get_elem? xs i ≡ Some old
    → total (set xs i new) + old ≡ total xs + new
total-set xs i old new found = ?

-- A write leaves every other position as it was
pub read-other : (xs : List ℕ) (i j new value : ℕ) → i ≢ j → get_elem? (set xs i new) j ≡ Some value
    → get_elem? xs j ≡ Some value
read-other [] i j new value differ found = grind
read-other (x ∷ rest) zero zero new value differ found = grind
read-other (x ∷ rest) zero (suc j) new value differ found = grind
read-other (x ∷ rest) (suc i) zero new value differ found = grind
read-other (x ∷ rest) (suc i) (suc j) new value differ found = grind (read-other rest i j new value)

pub ruleset default_tactic = (auto, total-set, read-other)
```

### Solution
```rattle
#[total]
pub fn solve(accounts: &[u8], sender: u8, receiver: u8, amount: u8) -> Vec<u8>
    ensures { specs.total result ≡ specs.total accounts.now }
{
    let mut book = accounts.to_vec();
    let from = sender as usize;
    let to = receiver as usize;
    if from >= book.len() || to >= book.len() {
        return book;
    }
    if from == to || book[from] < amount || book[to] > 255 - amount {
        return book;
    }
    book[from] -= amount;
    book[to] += amount;
    book
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, List, [], ◌∷◌, ◌+◌

abbrev pub total : List ℕ → ℕ
total [] = 0
total (x ∷ rest) = x + total rest

//@ proofs/Lib.antt
from Prim.Native.Nat use zero, suc
from RattleGenerated.Prelude use ℕ, List, [], ◌∷◌, ◌+◌, ◌≡◌, ◌≢◌
from native.List use set, get_elem?
from std.Option use some as Some
from Rattle.dock.specs use total
from Rattle.core.specs.Lemmas.Auto use auto

pub total-set : (xs : List ℕ) (i old new : ℕ) → get_elem? xs i ≡ Some old
    → total (set xs i new) + old ≡ total xs + new
total-set [] i old new found = grind
total-set (x ∷ rest) zero old new found = grind
total-set (x ∷ rest) (suc i) old new found = grind (total-set rest i old new found)

-- A write leaves every other position as it was
pub read-other : (xs : List ℕ) (i j new value : ℕ) → i ≢ j → get_elem? (set xs i new) j ≡ Some value
    → get_elem? xs j ≡ Some value
read-other [] i j new value differ found = grind
read-other (x ∷ rest) zero zero new value differ found = grind
read-other (x ∷ rest) zero (suc j) new value differ found = grind
read-other (x ∷ rest) (suc i) zero new value differ found = grind
read-other (x ∷ rest) (suc i) (suc j) new value differ found = grind (read-other rest i j new value)

pub ruleset default_tactic = (auto, total-set, read-other)
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(accounts, sender, receiver, amount):
    book = list(accounts)
    if max(sender, receiver) < len(book) and book[sender] >= amount:
        book[sender] -= amount
        book[receiver] += amount
        if book[receiver] > 255:
            return accounts
    return book

def cases():
    return [dict(zip(['accounts', 'sender', 'receiver', 'amount'], values)) for values in [
        ([9, 4, 250], 0, 1, 5),
        ([9, 4, 250], 1, 2, 7),
        ([9, 4, 250], 0, 2, 5),
        ([9, 4, 250], 0, 2, 6),
        ([9, 4, 250], 0, 1, 10),
        ([9, 4, 250], 3, 0, 1),
        ([9, 4, 250], 0, 3, 1),
        ([200], 0, 0, 100),
        ([], 0, 0, 0),
        ([0, 0], 0, 1, 0),
    ]]

def build():
    return Problem(slug="transfer_total", title='Transfer coins without losing any', difficulty="hard",
                   summary='Repair a transfer that destroys coins and write the lemma that proves the total stays the same.',
                   params=['accounts', 'sender', 'receiver', 'amount'], reference=reference, functional_cases=cases)
```

### Editorial
The proof goes through the body path by path. When a transfer is refused, the list is the old one. When it goes through, `total-set` applies once for each write.

The test `from == to` is there for the proof. The body would be right without it: the account pays and gets the same coins back. But the check for room looked at the account before it paid, so the proof would need one more fact about reading an item that was just written. A transfer to yourself changes nothing, so returning at once gives the right accounts.

The contract still accepts a body that never moves anything, and only the test cases rule that out. If you want more practice, add a second clause that says what the receiver holds after a successful transfer.

```rattle
#[total]
pub fn solve(accounts: &[u8], sender: u8, receiver: u8, amount: u8) -> Vec<u8>
    ensures { specs.total result ≡ specs.total accounts.now }
{
    let mut book = accounts.to_vec();
    let from = sender as usize;
    let to = receiver as usize;
    if from >= book.len() || to >= book.len() {
        return book;
    }
    if from == to || book[from] < amount || book[to] > 255 - amount {
        return book;
    }
    book[from] -= amount;
    book[to] += amount;
    book
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, List, [], ◌∷◌, ◌+◌

abbrev pub total : List ℕ → ℕ
total [] = 0
total (x ∷ rest) = x + total rest

//@ proofs/Lib.antt
from Prim.Native.Nat use zero, suc
from RattleGenerated.Prelude use ℕ, List, [], ◌∷◌, ◌+◌, ◌≡◌, ◌≢◌
from native.List use set, get_elem?
from std.Option use some as Some
from Rattle.dock.specs use total
from Rattle.core.specs.Lemmas.Auto use auto

pub total-set : (xs : List ℕ) (i old new : ℕ) → get_elem? xs i ≡ Some old
    → total (set xs i new) + old ≡ total xs + new
total-set [] i old new found = grind
total-set (x ∷ rest) zero old new found = grind
total-set (x ∷ rest) (suc i) old new found = grind (total-set rest i old new found)

-- A write leaves every other position as it was
pub read-other : (xs : List ℕ) (i j new value : ℕ) → i ≢ j → get_elem? (set xs i new) j ≡ Some value
    → get_elem? xs j ≡ Some value
read-other [] i j new value differ found = grind
read-other (x ∷ rest) zero zero new value differ found = grind
read-other (x ∷ rest) zero (suc j) new value differ found = grind
read-other (x ∷ rest) (suc i) zero new value differ found = grind
read-other (x ∷ rest) (suc i) (suc j) new value differ found = grind (read-other rest i j new value)

pub ruleset default_tactic = (auto, total-set, read-other)
```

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
pub low-fits : (data : List ℕ) → low data ≤ 255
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
pub low-fits : (data : List ℕ) → low data ≤ 255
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
pub low-fits : (data : List ℕ) → low data ≤ 255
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
from std.List use List, [], ◌∷◌

abbrev pub step : ℕ → ℕ → ℕ
step 0 1 = 1
step 1 0 = 0
step 0 2 = 2
step 2 3 = 0
step state _ = state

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

1. `step` is the table. Each line is one arrow, and the last line says that everything else leaves the state as it is. `run` applies `step` to all events, one after the other.
2. The program uses named constants and a `match`. In a `match`, a constant’s name stands for its value.
3. The invariant is short: continuing from the current state with the events left ends where the whole run ends. You can reuse it for any state machine.
4. In the first call the door gets the event “open” while the cabin moves. The table ignores it. It opens after the cabin has arrived.

**Read the table for safety.** The important rule is that the door never opens during a ride. In the table you can check that by looking at one row: from state 2, no event leads to state 1. Because the program is proved to follow the table, the rule holds for the program too. Checking the program directly would take a look at every path through the loop.

Two states that must not mix are best made impossible to mix. A design with two flags, `open` and `moving`, has a fourth combination that nobody wants. One variable with three values has no way to say it.

**Predict** · Somebody adds the arrow `step 1 2 = 2`, so that an open door may start. The program stays the same. Does the proof still pass?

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

## Describe a list by how it is built
id: list_contracts
minutes: 14
summary: Write a definition for a result with many items, and test it with callers.
concepts: specification, recursion, lists, test callers

“The result is the smaller of two numbers” is easy to write as a clause. A list has many items, their order and a length, and a contract has to settle all of them. The shortest way is often a recursive definition that builds the list you expect: what comes first, and what follows for the rest of the input.

This function turns a list of readings into the list of the highest readings so far, as a max-hold display shows it.

```rattle
#[total]
fn running_peaks(data: &[u8]) -> Vec<u8>
    ensures { result ≡ specs.peaks 0 data.now }
{
    let mut out = Vec::new();
    let mut high = 0;
    for &x in data {
        if x > high {
            high = x;
        }
        out.push(high);
    }
    out
}

#[total]
fn small_case() -> Vec<u8>
    ensures { result ≡ 3 ∷ 3 ∷ 7 ∷ [] }
{
    running_peaks(&[3, 1, 7])
}

#[unconfined]
fn main() {
    println!("{:?}", small_case());
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, max
from std.List use List, [], ◌∷◌

abbrev pub peaks : ℕ → List ℕ → List ℕ
peaks _ [] = []
peaks high (x ∷ rest) = max high x ∷ peaks (max high x) rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌
from Rattle.dock.crate.given use running_peaks-given
from Rattle.dock.specs use peaks
from std.List use ◌++◌

abbrev pub running_peaks {𝓁} : running_peaks-given {𝓁, _}
running_peaks = record {
  loop-x = λ now. now.out ++ peaks now.high now.x-iterator ≡ peaks 0 now.data.now;
}

//@ proofs/Lib.antt
pub from Rattle.core.specs.Lemmas.Auto use auto
from std.List use append-nil, append_assoc

pub ruleset default_tactic = (auto, append-nil, append_assoc)
```

**Expected output**

```text
[3, 3, 7]
```

**Step by step**

1. `peaks high data` is the display for the rest of the data when `high` was the highest reading so far. With no data left, nothing is shown. For a reading `x`, the display shows the larger of the two, and that number is carried on.
2. `small_case` is a caller that tests the contract. It must prove the whole list `3 ∷ 3 ∷ 7 ∷ []` and sees only the clause of `running_peaks`.
3. The invariant is the usual one for a loop that builds a vector: what is written so far, followed by what the definition still produces, is the full result.

**How to find the definition**

1. Write one example by hand: `[3, 1, 7]` gives `[3, 3, 7]`.
2. What does the result look like for an empty list?
3. Remove the first item of the input. What part of the result does it decide?
4. Does the rest of the result depend on anything that came before? If so, give the definition one more argument that carries it. Here that is `high`.

| The result has | Shape of the case for `x ∷ rest` |
|---|---|
| One item for each input item | `f x ∷ all rest` |
| Only some of the items | `cond (test x) (x ∷ some rest) (some rest)` |
| Items that depend on earlier ones | `g carry x ∷ f (new carry) rest` |

**Predict** · Suppose the clause said only that the result is as long as the input and never falls. Would `small_case` still be proved?

<details><summary>Show the reasoning</summary>

No. `[0, 0, 0]` has three items and never falls, so the caller can’t rule it out.

</details>

## Specify a log of changes
id: changes_contract
difficulty: hard
minutes: 30
summary: Define the list that a finished function returns, precisely enough for its callers.
concepts: specification, recursion, lists, loop invariant

A sensor reports a reading every second, and most of them repeat the last one. To save space, a logger keeps only the changes:

> The first reading is kept. After that, a reading is kept if it differs from the one just before it.

For `[4, 4, 7, 7, 4]` the log is `[4, 7, 4]`. The body of `solve` is right, and its contract says `ensures { ⊤ }`.

1. Complete the definitions in `specs/Lib.antt`. `changes readings` is the log for a whole list, and `after last readings` is the log for the rest when `last` was the reading just before.
2. Use `changes` in the contract of `solve`.
3. Write the loop invariant.

For each test case, a caller has to prove the whole log from your contract alone.

### Hints
- `changes` always keeps the first reading. What follows is the log of the rest, after that reading.
- `after last (x ∷ rest)` has two cases. `cond (eqb x last) a b` is `a` if they are equal and `b` otherwise. In both cases, `x` is the reading just before the rest.
- The loop has two situations: nothing read yet, or a last reading. `cond now.started a b` tells them apart, where `a` is the log still to come after `now.last`.
- The invariant then says that `now.out ++ cond now.started (...) (...)` is the log of all readings.

### Starter
```rattle
#[total]
pub fn solve(readings: &[u8]) -> Vec<u8>
    ensures { ⊤ }
{
    let mut out = Vec::new();
    let mut started = false;
    let mut last = 0;
    for &x in readings {
        if !started || x != last {
            out.push(x);
        }
        started = true;
        last = x;
    }
    out
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ
from native.Bool use eqb
from std.Bool use cond
from std.List use List, [], ◌∷◌

abbrev pub after : ℕ → List ℕ → List ℕ
after last [] = []
after last (x ∷ rest) = []

abbrev pub changes : List ℕ → List ℕ
changes [] = []
changes (x ∷ rest) = []

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌
from std.Bool use cond
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use after, changes
from std.List use ◌++◌

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. now.out ≡ now.out;
}

//@ proofs/Lib.antt
pub from Rattle.core.specs.Lemmas.Auto use auto
from std.List use append-nil, append_assoc

pub ruleset default_tactic = (auto, append-nil, append_assoc)
```

### Solution
```rattle
#[total]
pub fn solve(readings: &[u8]) -> Vec<u8>
    ensures { result ≡ specs.changes readings.now }
{
    let mut out = Vec::new();
    let mut started = false;
    let mut last = 0;
    for &x in readings {
        if !started || x != last {
            out.push(x);
        }
        started = true;
        last = x;
    }
    out
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ
from native.Bool use eqb
from std.Bool use cond
from std.List use List, [], ◌∷◌

abbrev pub after : ℕ → List ℕ → List ℕ
after last [] = []
after last (x ∷ rest) = cond (eqb x last) (after x rest) (x ∷ after x rest)

abbrev pub changes : List ℕ → List ℕ
changes [] = []
changes (x ∷ rest) = x ∷ after x rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌
from std.Bool use cond
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use after, changes
from std.List use ◌++◌

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. now.out ++ cond now.started (after now.last now.x-iterator) (changes now.x-iterator)
      ≡ changes now.readings.now;
}

//@ proofs/Lib.antt
pub from Rattle.core.specs.Lemmas.Auto use auto
from std.List use append-nil, append_assoc

pub ruleset default_tactic = (auto, append-nil, append_assoc)
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(readings):
    return [x for i, x in enumerate(readings) if i == 0 or readings[i - 1] != x]

def cases():
    return [dict(zip(['readings'], values)) for values in [
        ([4, 4, 7, 7, 4],),
        ([],),
        ([0],),
        ([0, 0, 0],),
        ([1, 2, 3],),
        ([255, 255, 0, 0, 255],),
        ([5, 6, 5, 6],),
    ]]

def build():
    return Problem(slug="changes_contract", title='Specify a log of changes', difficulty="hard",
                   summary='Define the list that a finished function returns, precisely enough for its callers.',
                   params=['readings'], reference=reference, functional_cases=cases)
```

### Editorial
The first reading needs care. A definition that starts with “the last reading was 0” drops a first reading of 0, and the case `[0]` catches it. The body has the same problem, and its variable `started` solves it. In the definition, two functions do: `changes` for the start and `after` for everything else.

The invariant shows the same two situations. Before the first pass `started` is false, and the log still to come is `changes` of everything.

Notice what the contract makes plain: the log forgets how long each reading lasted, so nobody can restore the readings from it. A real logger keeps the times too.

```rattle
#[total]
pub fn solve(readings: &[u8]) -> Vec<u8>
    ensures { result ≡ specs.changes readings.now }
{
    let mut out = Vec::new();
    let mut started = false;
    let mut last = 0;
    for &x in readings {
        if !started || x != last {
            out.push(x);
        }
        started = true;
        last = x;
    }
    out
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ
from native.Bool use eqb
from std.Bool use cond
from std.List use List, [], ◌∷◌

abbrev pub after : ℕ → List ℕ → List ℕ
after last [] = []
after last (x ∷ rest) = cond (eqb x last) (after x rest) (x ∷ after x rest)

abbrev pub changes : List ℕ → List ℕ
changes [] = []
changes (x ∷ rest) = x ∷ after x rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌
from std.Bool use cond
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use after, changes
from std.List use ◌++◌

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. now.out ++ cond now.started (after now.last now.x-iterator) (changes now.x-iterator)
      ≡ changes now.readings.now;
}

//@ proofs/Lib.antt
pub from Rattle.core.specs.Lemmas.Auto use auto
from std.List use append-nil, append_assoc

pub ruleset default_tactic = (auto, append-nil, append_assoc)
```
