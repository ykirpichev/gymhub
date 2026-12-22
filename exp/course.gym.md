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
4. Two lemmas say what the definition does. `insert-from` keeps a list in order, and `insert-count` adds one to the count of the new item. Each goes through the list by induction, as in the last chapter.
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

The contract has two parts: the result is falling, and every number occurs as often as in `scores`. The definition `insert` in `specs/Lib.antt` is right. Three things are missing:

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

pub ruleset default_tactic = (auto, append-nil, append_assoc, reverse-cons, reverse-last, split-last)
```

**Expected output**

```text
4 7 0
```

**Step by step**

1. `Value` is `List ℕ`, so a contract sees a queue as one list. The line `ghost Queue` says which list: `front` read backward, followed by `back`.
2. `push` promises that the item is added at the end of the list. It never mentions a vector.
3. `pop` has more to do when `front` is empty. The loop moves everything from `back` to `front`, which turns the order around. The list that the queue stands for is the same before and after.
4. Callers get two facts from `pop`: the result was the first item, and the others are left. An empty queue gives 0.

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

pub ruleset default_tactic = (auto, append-nil, append_assoc, reverse-cons, reverse-last, split-last)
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

pub ruleset default_tactic = (auto, append-nil, append_assoc, reverse-cons, reverse-last, split-last)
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

pub ruleset default_tactic = (auto, append-nil, append_assoc, reverse-cons, reverse-last, split-last)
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
4. `at-most-all` is a **law**, a fact that has to hold for every list if the definition means what you think. A streak can’t be longer than the running one plus all days left. The loop needs this law as well: it shows that the count fits in a `u8`.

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
from RattleGenerated.Prelude use ℕ, List, [], ◌∷◌, ◌+◌, ◌≡◌
from native.List use set, get_elem?
from std.Option use some as Some
from Rattle.dock.specs use total
from Rattle.core.specs.Lemmas.Auto use auto

pub total-set : (xs : List ℕ) (i old new : ℕ) → get_elem? xs i ≡ Some old
    → total (set xs i new) + old ≡ total xs + new
total-set [] i old new found = grind
total-set (x ∷ rest) zero old new found = grind
total-set (x ∷ rest) (suc i) old new found = grind (total-set rest i old new found)

pub ruleset default_tactic = (auto, total-set)
```

**Expected output**

```text
[4, 9, 250]
```

**Step by step**

1. The contract compares one number before and after the call: the total of all bins. The two positions must exist, and nothing else is asked of the caller.
2. The body checks everything before the first write. If the first bin has too few boxes or the second has no room, nothing changes. The second call in `main` is refused for that reason, since 250 + 7 is more than 255.
3. `total-set` says what one changed item does to the total: the new total plus the old item equals the old total plus the new item. It avoids subtraction, which would stop at 0.
4. The tactic uses the lemma twice, once for each changed bin. The `count` taken from one bin is the `count` added to the other, so the two changes cancel out.

**What the law doesn’t say.** A conservation law is strong and still incomplete. Here are bodies that keep it:

| Body | Total | What is wrong |
|---|---|---|
| Do nothing | Same | Every move is refused |
| Move the boxes to the wrong bin | Same | The caller’s bins have the wrong counts |
| Move one box fewer | Same | The caller asked for `count` |

So use it as one clause among others. The other clauses may be long and may change with every version of the program. This one stays, and it is the one to show to an auditor.

**The same bin twice.** Why does the body ask `from == to`? Remove that test, and the checker can’t show that the last addition fits. The room was checked before the first write, and if both positions are the same, that write changed the bin. A version that reads both bins first and then writes both sums would be worse: with one bin in both roles it creates boxes from nothing. This pair of equal arguments is a famous source of bugs in payment code.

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

For `[9, 4, 250]`, from 0 to 1, with 5 coins, the result is `[4, 9, 250]`. From 1 to 2 with 7 coins, nothing changes.

The starter uses `saturating_add`, so coins vanish when the receiver is nearly full. Repair the body. Then complete the lemma `total-set` in `proofs/Lib.antt`, which says what one changed item does to a total.

### Hints
- Before anybody pays, ask whether the coins fit: `book[to] > 255 - amount`. Then an ordinary addition is safe, unless the receiver’s account changed in between. When does that happen?
- The lemma has the same shape as in the lesson: the new total plus the old item equals the old total plus the new item.
- Its proof splits on the position. For position 0, the changed item is the first one, and `grind` can finish. For `suc i`, give `grind` the lemma for `rest` and `i`.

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
from RattleGenerated.Prelude use ℕ, List, [], ◌∷◌, ◌+◌, ◌≡◌
from native.List use set, get_elem?
from std.Option use some as Some
from Rattle.dock.specs use total
from Rattle.core.specs.Lemmas.Auto use auto

pub total-set : (xs : List ℕ) (i old new : ℕ) → get_elem? xs i ≡ Some old
    → total (set xs i new) + old ≡ total xs + new
total-set xs i old new found = ?

pub ruleset default_tactic = (auto, total-set)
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
from RattleGenerated.Prelude use ℕ, List, [], ◌∷◌, ◌+◌, ◌≡◌
from native.List use set, get_elem?
from std.Option use some as Some
from Rattle.dock.specs use total
from Rattle.core.specs.Lemmas.Auto use auto

pub total-set : (xs : List ℕ) (i old new : ℕ) → get_elem? xs i ≡ Some old
    → total (set xs i new) + old ≡ total xs + new
total-set [] i old new found = grind
total-set (x ∷ rest) zero old new found = grind
total-set (x ∷ rest) (suc i) old new found = grind (total-set rest i old new found)

pub ruleset default_tactic = (auto, total-set)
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

The test `from == to` keeps the check for room valid. Without it, `book[to]` might be the account that has just paid, and the checker can’t connect it with the value that you compared before. A transfer to yourself changes nothing, so refusing it gives the right accounts.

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
from RattleGenerated.Prelude use ℕ, List, [], ◌∷◌, ◌+◌, ◌≡◌
from native.List use set, get_elem?
from std.Option use some as Some
from Rattle.dock.specs use total
from Rattle.core.specs.Lemmas.Auto use auto

pub total-set : (xs : List ℕ) (i old new : ℕ) → get_elem? xs i ≡ Some old
    → total (set xs i new) + old ≡ total xs + new
total-set [] i old new found = grind
total-set (x ∷ rest) zero old new found = grind
total-set (x ∷ rest) (suc i) old new found = grind (total-set rest i old new found)

pub ruleset default_tactic = (auto, total-set)
```
