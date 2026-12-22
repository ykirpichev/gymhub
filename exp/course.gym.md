---
id: rattle
title: Rattle
publish: upload
langs: rattle
gpu: false
---

Trial.

# 1 · Trial

## Describe data with structs, enums and traits
id: rust_quick_types
minutes: 12
summary: Refresh how Rust models a choice, a record and a shared ability.
concepts: Rust refresher, struct, enum, match, trait, generics

A struct holds several values at once. An enum holds one of several alternatives. A trait names an ability that different types can have. This page shows all three together, and chapter 8 practices each of them. The Rust course has more on [structs](https://gymhub.dev/gyms/rust/rust_structs) and [traits](https://gymhub.dev/gyms/rust/rust_traits).

A garage charges a car by the hour and a bike a flat fee. A lost ticket costs the daily maximum.

```rattle
#[derive(Clone, Copy)]
enum Vehicle {
    Bike,
    Car { hours: u8 },
    LostTicket,
}

trait Priced {
    fn price(&self) -> u8;
}

impl Priced for Vehicle {
    fn price(&self) -> u8 {
        match *self {
            Vehicle::Bike => 2,
            Vehicle::Car { hours } => hours.saturating_mul(3).min(40),
            Vehicle::LostTicket => 40,
        }
    }
}

#[derive(Clone, Copy)]
struct Season {
    monthly: u8,
}

impl Priced for Season {
    fn price(&self) -> u8 {
        self.monthly
    }
}

fn dearer<A: Priced, B: Priced>(a: &A, b: &B) -> u8 {
    a.price().max(b.price())
}

#[unconfined]
fn main() {
    println!("{}", Vehicle::Car { hours: 4 }.price());
    println!("{}", Vehicle::Bike.price());
    println!("{}", dearer(&Season { monthly: 35 }, &Vehicle::LostTicket));
}
```

**Expected output**

```text
12
2
40
```

**Step by step**

1. A `Vehicle` is exactly one of three things. Only `Car` carries a number, so no code can ask for the hours of a bike.
2. `match` takes the value apart. Each arm names what it needs, such as `hours`.
3. `Season` is a different type with the same ability. `dearer` accepts any two types that have `Priced`.

| To say | Write | Watch out for |
|---|---|---|
| “All of these” | `struct S { a: u8, b: u8 }` | In Rattle a struct also needs `#[derive(Drop)]` if you let it go out of scope |
| “One of these” | `enum E { A, B(u8), C { n: u8 } }` | A `match` must cover every variant |
| “Belongs to this type” | `impl S { fn f(&self) { .. } }` | `&self` reads, `&mut self` changes, `self` uses up |
| “Can do this” | `trait T { fn f(&self); }` | Each type needs its own `impl T for S` |
| “Any type that can” | `fn g<A: T>(a: &A)` | The body may use only what `T` offers |

**One difference from Rust.** These types derive `Copy`, so nothing has to be cleaned up. In Rust you could leave every derive out. Rattle refuses to lose a value silently unless its type says that this is fine. Chapter 17 turns that rule into a tool.

**Predict** · You add a variant `Vehicle::Truck`. Which line stops compiling?

<details><summary>Show the reasoning</summary>

The `match` in `price`, because it no longer covers every variant. That is the reason to avoid a `_` arm on your own enums. With one, the truck would silently get some other vehicle’s price.

</details>

## Drive a turnstile
id: turnstile
difficulty: medium
minutes: 12
summary: Model a small state machine with an enum and match on state and event together.
concepts: enum, match, tuples, state machine

A turnstile is locked or open. Read a list of events and return how many people got through.

| State | Event | What happens |
|---|---|---|
| Locked | 1, a coin | It opens |
| Locked | 2, a push | Nothing |
| Open | 1, a coin | It stays open |
| Open | 2, a push | One person passes, and it locks |
| Either | 9, an alarm | It locks and ignores all later events |

Ignore any other event. The turnstile starts locked, and the count stops at 255. For `[1, 2, 2, 1, 1, 2]` return 2.

Use an enum for the state. The starter tracks only a `bool`, and it has no way to remember an alarm.

### Hints
- How many states does the table really have? The alarm changes what later events do.
- Match on a pair: `match (gate, event) { (Gate::Locked, 1) => .., .. }`.
- Let every arm give the next state, so that the loop body is `gate = match (gate, event) { .. };`. Put the arm for the alarm first, and one `(same, _) => same` last.

### Starter
```rattle
pub fn solve(events: &[u8]) -> u8 {
    let mut open = false;
    let mut passed: u8 = 0;
    for &event in events {
        if event == 1 {
            open = true;
        } else if event == 2 && open {
            passed = passed.saturating_add(1);
            open = false;
        }
    }
    passed
}
```

### Solution
```rattle
pub fn solve(events: &[u8]) -> u8 {
    #[derive(Clone, Copy)]
    enum Gate {
        Locked,
        Open,
        Sealed,
    }

    let mut gate = Gate::Locked;
    let mut passed: u8 = 0;
    for &event in events {
        gate = match (gate, event) {
            (_, 9) => Gate::Sealed,
            (Gate::Locked, 1) => Gate::Open,
            (Gate::Open, 2) => {
                passed = passed.saturating_add(1);
                Gate::Locked
            }
            (same, _) => same,
        };
    }
    passed
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(events):
    is_open, passed = False, 0
    for event in events:
        if event == 9:
            break
        if event == 1:
            is_open = True
        elif event == 2 and is_open:
            is_open = False
            passed = min(255, passed + 1)
    return passed

def cases():
    return [dict(zip(['events'], values)) for values in [
        ([1, 2, 2, 1, 1, 2],),
        ([],),
        ([2, 2, 2],),
        ([1, 2, 9, 1, 2],),
        ([1, 9, 2],),
        ([1, 7, 2, 0, 1, 2],),
        ([9],),
    ]]

def build():
    return Problem(slug="turnstile", title='Drive a turnstile', difficulty="medium",
                   summary='Model a small state machine with an enum and match on state and event together.',
                   params=['events'], reference=reference, functional_cases=cases)
```

### Editorial
The table hides a third state, `Sealed`. No event leaves it, so the last arm covers it without a special case.

With two `bool`s, `open` and `sealed`, the program could also hold “open and sealed”, which means nothing. The enum has only the states that exist. That matters more once you prove things, because a proof has to deal with every value that a type allows.

```rattle
pub fn solve(events: &[u8]) -> u8 {
    #[derive(Clone, Copy)]
    enum Gate {
        Locked,
        Open,
        Sealed,
    }

    let mut gate = Gate::Locked;
    let mut passed: u8 = 0;
    for &event in events {
        gate = match (gate, event) {
            (_, 9) => Gate::Sealed,
            (Gate::Locked, 1) => Gate::Open,
            (Gate::Open, 2) => {
                passed = passed.saturating_add(1);
                Gate::Locked
            }
            (same, _) => same,
        };
    }
    passed
}
```

## Integers: a reference card
id: integer_card
minutes: 14
summary: Pick a width, cross between types and read signed numbers in a contract.
concepts: integer types, casts, signed arithmetic, reference card

This page is a card to come back to. It answers the same six questions that the other cards in this course answer. The program shows the answers at work.

```rattle
#[total]
fn drift(start: i16, change: i16) -> i16
    requires { (pos 0 ≤ℤ start) × (start ≤ℤ pos 100) }
    requires small { (pos 0 -ℤ pos 100 ≤ℤ change) × (change ≤ℤ pos 100) }
    ensures { result ≡ start +ℤ change }
{
    start + change
}

#[total]
fn low_byte(n: u16) -> u8
    ensures { result ≡ n % 256 }
{
    (n % 256) as u8
}

#[unconfined]
fn main() {
    println!("{} {}", drift(5, -12), low_byte(300));
    println!("{} {} {}", -7i16 / 2, -7i16 % 2, (-7i16).rem_euclid(2));
    println!("{:?} {}", u8::try_from(300u16), 200u8.wrapping_add(100));
}
```

**Expected output**

```text
-7 44
-3 -1 1
Err(TryFromIntError(PosOverflow)) 44
```

**What is it for?** Whole numbers with a fixed number of bits. `u8`, `u16`, `u32`, `u64` and `usize` start at 0. `i8` to `i64` and `isize` also hold negative numbers. Use `usize` for positions and lengths, a small type for data that has a known range, and a wider one for a sum on the way to a small result.

**How do you write it?** `7` takes its type from its use, `7u16` has a suffix, and `0b1010`, `0xff` and `1_000` are other spellings. `n as u16` converts.

**What must you prove?** One fact for each operator, wherever you use it. Nothing checks these at run time.

| You write | You prove | If you can’t, consider |
|---|---|---|
| `a + b`, `a * b` | The result fits in the type | A wider type, `checked_add`, `saturating_add`, `wrapping_add` |
| `a - b` | It isn’t below the type’s minimum | Test `b <= a` first, `saturating_sub`, `abs_diff` |
| `a / b`, `a % b` | `b` isn’t 0 | Test it, or ask for it in `requires` |
| `a << n`, `a >> n` | `n` is less than the number of bits | |
| `n as u8` | `n` fits in a `u8` | `n % 256` first, or `u8::try_from(n)` |

**What does a contract see?** A mathematical number without a limit.

| Type | In a contract | Write |
|---|---|---|
| `u8`, `u16`, `usize` | A natural number, `ℕ` | `a + b`, `a - b` (stops at 0), `a ≤ b`, `a < 256` |
| `i8`, `i16`, `i64` | An integer, `ℤ` | `a +ℤ b`, `a -ℤ b`, `a ≤ℤ b`, `pos 100` for the constant 100 |

The second row looks clumsy, and it is there for a reason. On `ℕ` the difference `3 - 5` is 0, and on `ℤ` it is −2. The different signs keep you from mixing up the two.

**What differs from Rust?** Rust’s `300u16 as u8` silently gives 44. Rattle’s `as` is a claim that the number fits, so `300u16 as u8` doesn’t compile. Overflow in `+` panics in a Rust debug build and wraps in a release build. In Rattle it can’t happen in proved code.

**What goes wrong first?** Three things:

- You convert after the overflow. `(a + b) as u16` adds bytes first. Write `a as u16 + b as u16`.
- You divide a negative number. `/` rounds toward zero, so `-7 / 2` is −3 and `-7 % 2` is −1. `rem_euclid` never gives a negative remainder.
- You subtract in a contract and forget that `ℕ` stops at 0. `result ≡ a - b` also holds for `result = 0` whenever `a < b`. If you mean “no underflow”, write `result + b ≡ a`.

**Predict** · Which of these need a proof that a caller must help with: `a.wrapping_add(b)`, `a.checked_add(b)`, `a + b`?

<details><summary>Show the reasoning</summary>

Only `a + b`, for bytes `a` and `b` about which you know nothing. The other two are defined for every input. `wrapping_add` gives the sum modulo 256, and `checked_add` gives `None` when the sum doesn’t fit.

</details>

## Correct a thermometer
id: thermometer
difficulty: medium
minutes: 12
summary: Go below zero on the way and come back to a byte with a proof.
concepts: signed arithmetic, casts, clamping

A thermometer’s reading needs two corrections: add `up`, then subtract `down`. The display shows 0 to 255. Results below 0 show as 0, and results above 255 show as 255. Only the final result is limited. For a reading of 250 with `up` 20 and `down` 30, show 240.

The starter limits every step, so it returns 225 for that reading. Compute the exact sum in a type that can hold it, then limit it once.

In the contract, `base + up - down` already stops at 0 because it is a natural number.

### Hints
- What are the smallest and largest values that `base + up - down` can take? Pick a signed type that holds both.
- `base as i16` turns the byte into a signed number. Compare it with `0` and `255`.
- In the last branch the checker knows that the number is between 0 and 255, so `n as u8` is allowed there.

### Starter
```rattle
#[total]
pub fn solve(base: u8, up: u8, down: u8) -> u8
    ensures { result ≡ min 255 (base + up - down) }
{
    base.saturating_add(up).saturating_sub(down)
}
```

### Solution
```rattle
#[total]
pub fn solve(base: u8, up: u8, down: u8) -> u8
    ensures { result ≡ min 255 (base + up - down) }
{
    let n = base as i16 + up as i16 - down as i16;
    if n < 0 {
        0
    } else if n > 255 {
        255
    } else {
        n as u8
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(base, up, down):
    return max(0, min(255, base + up - down))

def cases():
    return [dict(zip(['base', 'up', 'down'], values)) for values in [
        (250, 20, 30),
        (100, 5, 10),
        (0, 0, 1),
        (255, 255, 255),
        (255, 255, 0),
        (0, 0, 255),
        (3, 4, 7),
    ]]

def build():
    return Problem(slug="thermometer", title='Correct a thermometer', difficulty="medium",
                   summary='Go below zero on the way and come back to a byte with a proof.',
                   params=['base', 'up', 'down'], reference=reference, functional_cases=cases)
```

### Editorial
The exact result lies between −255 and 510, and `i16` holds both. Each of the two operators is safe because of those bounds, and the checker works them out from the types of the inputs.

The comparisons do two jobs. They choose the answer, and they give the checker the fact that it needs for `n as u8`.

Limiting early loses information: 250 + 20 becomes 255, and the 15 degrees that were cut off never come back. You could also stay unsigned in a `u16`, add first and use `saturating_sub`. That works because the only subtraction comes last.

```rattle
#[total]
pub fn solve(base: u8, up: u8, down: u8) -> u8
    ensures { result ≡ min 255 (base + up - down) }
{
    let n = base as i16 + up as i16 - down as i16;
    if n < 0 {
        0
    } else if n > 255 {
        255
    } else {
        n as u8
    }
}
```

## Claims and what counts as a proof
id: antt_claims
minutes: 16
summary: Read a claim as a shape and build a proof that fits it.
concepts: AnTT, propositions, pairs, alternatives, implication, tactics

So far the default tactic proved your goals. Tactics give up on harder ones, and then you need the language underneath. AnTT has one idea to learn: **a claim is a type, and a proof is a value of that type.** A proof is checked the way a program’s types are.

The shape of the claim tells you what the proof looks like.

| Claim | Read it as | A proof is | You use it by |
|---|---|---|---|
| `P × Q` | `P` and `Q` | A pair, `(p, q)` | `h.0` and `h.1` |
| `P ⊎ Q` | `P` or `Q` | `inl p` or `inr q` | `elim h [ inl p ↦ .. \| inr q ↦ .. ]` |
| `P → Q` | If `P` then `Q` | A function, `λ p. ..` | Calling it: `h p` |
| `(n : ℕ) → P n` | `P` holds for every `n` | A function of `n` | Calling it: `h 7` |
| `(n : ℕ) × P n` | Some `n` has `P` | The number and its proof, `(7, p)` | `h.0` and `h.1` |
| `a ≡ b` | They are equal | `refl`, if both sides compute to the same value | Rewriting, or a tactic |
| `⊥` | False | Nothing | `absurd h` proves anything |

The table is the whole logic. In the next program the last part, below `//@ proofs/Lib.antt`, is a file of AnTT.

```rattle
#[total]
fn split_even(total: u8) -> (u8, u8)
    ensures all { result.0 + result.1 ≡ total }
    ensures close { (result.0 ≡ result.1) ⊎ (result.0 ≡ result.1 + 1) }
{
    let small = total / 2;
    (total - small, small)
}

#[unconfined]
fn main() {
    println!("{:?} {:?}", split_even(9), split_even(4));
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌≡◌, ◌≤◌, ◌<◌, ◌⊎◌, inl, inr, refl
pub from Rattle.core.specs.Lemmas.Auto use auto as default_tactic

-- "And": give both halves.
both : (a : ℕ) → a ≤ 3 → (a < 4) × (a ≤ 10)
both a small = (omega, omega)

-- "Or": choose a side and prove it.
either : (a : ℕ) → (a ≡ a) ⊎ (a ≡ 7)
either a = inl refl

-- "If": take the proof apart and build a new one.
swap : (a b : ℕ) → (a ≡ b) ⊎ (a < b) → (a < b) ⊎ (a ≡ b)
swap a b known = elim known [ inl same ↦ inr same | inr less ↦ inl less ]

-- "For some": name the number.
halfway : (a : ℕ) → a ≤ 8 → (b : ℕ) × (a + b ≡ 8)
halfway a small = (8 - a, omega)
```

**Expected output**

```text
(5, 4) (2, 2)
```

**Step by step**

1. `both a small` takes a number and a proof that it is at most 3. The result is a pair, and the tactic `omega` proves each half by arithmetic.
2. `either` picks the left side with `inl`. The left claim `a ≡ a` has the same thing on both sides, so `refl` proves it.
3. `swap` gets a proof of an “or” and doesn’t know which side holds. `elim` covers both, like a `match`.
4. `halfway` proves that a number exists by giving it, `8 - a`, with a proof that it fits.

None of these four lemmas is needed for `split_even`. They are there to read and to change. The checker rejects the file if any of them is wrong.

**How to write AnTT.** Comments start with `--`. A function call has no parentheses or commas: `swap a b known`. Put spaces around every operator, since `a+b` is one name. Each name you use must be imported, even `ℕ` and `≡`.

**Two tactics to begin with.** `omega` proves facts about adding, subtracting and comparing numbers, and about division by a constant. `grind` also combines equations, cases and lemmas that you list, as in `grind (swap a b h)`. A `?` in place of a proof stops the checker and prints what is wanted there.

**Predict** · Which proof fits `(3 < 5) × ((2 ≡ 2) ⊎ (2 ≡ 3))`: `(omega, refl)` or `(omega, inl refl)`?

<details><summary>Show the reasoning</summary>

The second. The right half is an “or”, so its proof has to say which side it proves. A bare `refl` proves an equation and isn’t a proof of an “or”.

</details>

## Prove a fair split
id: fair_split_proof
difficulty: medium
minutes: 16
summary: Build the proof of an “and” that contains an “or”.
concepts: pairs, inl, inr, elim, omega

Split `total` crates between two trucks as evenly as possible, and return the smaller load. For 9 return 4.

The body is done. The contract says two things: the result isn’t larger than the total, and the rest is the same load or one more. Here no default tactic covers `solve`. Replace the `?` with a proof.

`known.args.total` is the total inside the proof. Decide first whether it is even or odd:

```
let cases : (known.args.total % 2 ≡ 0) ⊎ (known.args.total % 2 ≡ 1) = omega in ..
```

Then finish each case with a pair.

### Hints
- What is the outermost shape of the contract? Your proof starts with the same shape in both cases.
- After the `let`, write `elim cases [ inl even ↦ ? | inr odd ↦ ? ]` and run it to see both goals.
- The right half of the pair is an “or”. Choose `inl omega` for one case and `inr omega` for the other.

### Starter
```rattle
#[total]
pub fn solve(total: u8) -> u8
    ensures { (result ≤ total) × ((total ≡ result + result) ⊎ (total ≡ result + result + 1)) }
{
    total / 2
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌%◌, ◌≡◌, ◌⊎◌, inl, inr, refl
use Rattle.dock.crate.needs as needs
pub from Rattle.core.specs.Lemmas.Auto use auto as main-default_tactic

pub solve {𝓁} : needs.solve-needs {𝓁}
solve = record {
  returns = λ known. ?;
}
```

### Solution
```rattle
#[total]
pub fn solve(total: u8) -> u8
    ensures { (result ≤ total) × ((total ≡ result + result) ⊎ (total ≡ result + result + 1)) }
{
    total / 2
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌%◌, ◌≡◌, ◌⊎◌, inl, inr, refl
use Rattle.dock.crate.needs as needs
pub from Rattle.core.specs.Lemmas.Auto use auto as main-default_tactic

pub solve {𝓁} : needs.solve-needs {𝓁}
solve = record {
  returns = λ known.
    let cases : (known.args.total % 2 ≡ 0) ⊎ (known.args.total % 2 ≡ 1) = omega in
    elim cases [
      | inl even ↦ (omega, inl omega)
      | inr odd ↦ (omega, inr omega)
    ];
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(total):
    return total // 2

def cases():
    return [dict(zip(['total'], values)) for values in [
        (9,),
        (8,),
        (0,),
        (1,),
        (255,),
        (254,),
    ]]

def build():
    return Problem(slug="fair_split_proof", title='Prove a fair split', difficulty="medium",
                   summary='Build the proof of an “and” that contains an “or”.',
                   params=['total'], reference=reference, functional_cases=cases)
```

### Editorial
The proof follows the claim. Outside is a pair, and inside its second half you choose a side. You can’t choose before you know whether the total is even, so the case split comes first.

`grind` can prove the whole goal in one step. Try it after you have your own proof. The proof by hand shows what such a tactic has to find, and you will need these shapes when it doesn’t find them.

```rattle
#[total]
pub fn solve(total: u8) -> u8
    ensures { (result ≤ total) × ((total ≡ result + result) ⊎ (total ≡ result + result + 1)) }
{
    total / 2
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌%◌, ◌≡◌, ◌⊎◌, inl, inr, refl
use Rattle.dock.crate.needs as needs
pub from Rattle.core.specs.Lemmas.Auto use auto as main-default_tactic

pub solve {𝓁} : needs.solve-needs {𝓁}
solve = record {
  returns = λ known.
    let cases : (known.args.total % 2 ≡ 0) ⊎ (known.args.total % 2 ≡ 1) = omega in
    elim cases [
      | inl even ↦ (omega, inl omega)
      | inr odd ↦ (omega, inr omega)
    ];
}
```

## Prove a fact about every list
id: antt_induction
minutes: 18
summary: Write a recursive lemma and hand it to the tactic.
concepts: AnTT, recursion, induction, lemmas, rule sets

Tactics are good at arithmetic and at trying cases. They never do one thing: **induction**, the argument that a fact holds for every list because it holds for the empty list and survives one more item. You write that part, and it looks like a recursive function.

Here `both_shelves` adds two sums. Its contract speaks about one list made of the two. Nothing the tactic knows says that the total of a joined list is the sum of the totals, so the file proves it.

```rattle
#[total]
fn sum(items: &[u8]) -> u8
    requires { specs.total items.now < 256 }
    ensures { result ≡ specs.total items.now }
{
    let mut sum = 0;
    for &item in items {
        sum += item;
    }
    sum
}

#[total]
fn both_shelves(left: &[u8], right: &[u8]) -> u8
    requires { specs.total (left.now ++ right.now) < 256 }
    ensures { result ≡ specs.total (left.now ++ right.now) }
{
    sum(left) + sum(right)
}

#[unconfined]
fn main() {
    println!("{}", both_shelves(&[1, 2, 3], &[10, 20]));
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, List, [], ◌∷◌, ◌+◌

abbrev pub total : List ℕ → ℕ
total [] = 0
total (x ∷ rest) = x + total rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌+◌, ◌≡◌
from Rattle.dock.crate.given use sum-given
from Rattle.dock.specs use total

abbrev pub sum {𝓁} : sum-given {𝓁, _}
sum = record {
  loop-item = λ now. now.sum + total now.item-iterator ≡ total now.items.now;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ℕ, List, [], ◌∷◌, ◌+◌, ◌++◌, ◌≡◌
from Rattle.dock.specs use total
from Rattle.core.specs.Lemmas.Auto use auto

pub total-append : (xs ys : List ℕ) → total (xs ++ ys) ≡ total xs + total ys
total-append [] ys = omega
total-append (x ∷ xs) ys = omega (total-append xs ys)

pub ruleset default_tactic = (auto, total-append)
```

**Expected output**

```text
36
```

**Read it from the top**

1. `specs/Lib.antt` defines `total`, the words that the contracts use. `[]` is the empty list, and `x ∷ rest` is a list whose first item is `x`. `xs ++ ys` joins two lists.
2. `proofs/Invariants.antt` says what stays true in the loop of `sum`: what is added so far, plus the total of the items left, is the total of all. The next chapter is about finding such facts.
3. `proofs/Lib.antt` proves `total-append`. Its last line adds the lemma to the default tactic, so every goal may use it.

**Step by step through the lemma**

1. The first line is the claim, for any two lists.
2. For the empty list, `total ([] ++ ys)` computes to `total ys`, and `total []` to 0. `omega` finishes the arithmetic.
3. For `x ∷ xs`, both sides start with `x +`. What is left is the same claim for the shorter list `xs`. `total-append xs ys` is a call of the lemma itself, and `omega` may use what it proves.

Isn’t a proof that uses itself circular? No, because each call has a shorter list, so it ends at `[]`. The checker refuses a recursive proof whose argument doesn’t get smaller.

| When you see | Do this |
|---|---|
| The goal has `f (xs ++ ys)`, `f (take i xs)` or `f (reverse xs)` with your own `f` | Prove how `f` treats `++`, `take` or `reverse` |
| “The goal does not follow”, and the values shown look impossible | A lemma is missing. State the fact that rules the values out |
| Your recursive case fails | Compare the goal for `x ∷ xs` with the lemma for `xs`. If they don’t line up, claim something more general |

**Predict** · Would the lemma still hold if `total` also added 1 for the empty list, so `total [] = 1`?

<details><summary>Show the reasoning</summary>

No. A joined list ends once and would get a single 1, while the right side adds two. The case for `[]` fails: it would need `total ys ≡ 1 + total ys`.

</details>

## Count free bays in two halls
id: free_bays_proof
difficulty: hard
minutes: 22
summary: Prove by induction that a count over a joined list adds up.
concepts: induction, list append, lemmas

Each byte describes a bay, and 0 means free. Two halls are scanned one after the other. Return the number of free bays in both. For `[0, 3, 0]` and `[7, 0]` return 3.

The contract counts the zeros of the joined list. The body and the invariants are done. What’s missing is the lemma that connects the joined list with the two loops.

State and prove `free-append` in `proofs/Lib.antt`, then use it in `default_tactic`. The definition of `free` uses `cond`: `cond (eqb x 0) 1 0` is 1 if `x` is 0, and otherwise 0.

### Hints
- Copy the shape of `total-append` and replace `total` with `free`.
- The case for `[]` is arithmetic. In the case for `x ∷ xs`, both sides start with the same `cond`.
- If `omega` doesn’t finish the second case, `grind (free-append xs ys)` does.
- Don’t forget the last line: `pub ruleset default_tactic = (auto, free-append)`.

### Starter
```rattle
#[total]
pub fn solve(left: &[u8], right: &[u8]) -> u8
    requires { specs.free (left.now ++ right.now) < 256 }
    ensures { result ≡ specs.free (left.now ++ right.now) }
{
    let mut count = 0;
    for &a in left {
        if a == 0 {
            count += 1;
        }
    }
    for &b in right {
        if b == 0 {
            count += 1;
        }
    }
    count
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, List, [], ◌∷◌, ◌+◌, cond, eqb

abbrev pub free : List ℕ → ℕ
free [] = 0
free (x ∷ rest) = cond (eqb x 0) 1 0 + free rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌+◌, ◌≡◌
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use free

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-a = λ now. now.count + free now.a-iterator ≡ free now.left.now;
  loop-b = λ now. now.count + free now.b-iterator ≡ free now.left.now + free now.right.now;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ℕ, List, [], ◌∷◌, ◌+◌, ◌++◌, ◌≡◌
from Rattle.dock.specs use free
from Rattle.core.specs.Lemmas.Auto use auto

pub ruleset default_tactic = (auto)
```

### Solution
```rattle
#[total]
pub fn solve(left: &[u8], right: &[u8]) -> u8
    requires { specs.free (left.now ++ right.now) < 256 }
    ensures { result ≡ specs.free (left.now ++ right.now) }
{
    let mut count = 0;
    for &a in left {
        if a == 0 {
            count += 1;
        }
    }
    for &b in right {
        if b == 0 {
            count += 1;
        }
    }
    count
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, List, [], ◌∷◌, ◌+◌, cond, eqb

abbrev pub free : List ℕ → ℕ
free [] = 0
free (x ∷ rest) = cond (eqb x 0) 1 0 + free rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌+◌, ◌≡◌
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use free

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-a = λ now. now.count + free now.a-iterator ≡ free now.left.now;
  loop-b = λ now. now.count + free now.b-iterator ≡ free now.left.now + free now.right.now;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ℕ, List, [], ◌∷◌, ◌+◌, ◌++◌, ◌≡◌
from Rattle.dock.specs use free
from Rattle.core.specs.Lemmas.Auto use auto

pub free-append : (xs ys : List ℕ) → free (xs ++ ys) ≡ free xs + free ys
free-append [] ys = omega
free-append (x ∷ xs) ys = grind (free-append xs ys)

pub ruleset default_tactic = (auto, free-append)
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(left, right):
    count = left.count(0) + right.count(0)
    if count > 255:
        raise ValueError("requires fewer than 256 free bays")
    return count

def cases():
    return [dict(zip(['left', 'right'], values)) for values in [
        ([0, 3, 0], [7, 0]),
        ([], []),
        ([0], []),
        ([], [0]),
        ([1, 2], [3]),
        ([0, 0, 0], [0, 0]),
    ]]

def build():
    return Problem(slug="free_bays_proof", title='Count free bays in two halls', difficulty="hard",
                   summary='Prove by induction that a count over a joined list adds up.',
                   params=['left', 'right'], reference=reference, functional_cases=cases)
```

### Editorial
Each loop ends with a fact about its own list. The contract is about the joined list. `free-append` is the bridge, and no tactic builds it, because it needs induction.

Why does the lemma speak about any two lists `xs` and `ys`, and not about `left` and `right`? The recursive call needs the claim for the rest of the list. A claim about the two halls alone would say nothing about a hall with its first bay removed. Proving more than you need is often easier, because the recursive call gives you more too.

You will write such a lemma for nearly every function that you define on lists: how it treats `++`. Keep the pattern.

```rattle
#[total]
pub fn solve(left: &[u8], right: &[u8]) -> u8
    requires { specs.free (left.now ++ right.now) < 256 }
    ensures { result ≡ specs.free (left.now ++ right.now) }
{
    let mut count = 0;
    for &a in left {
        if a == 0 {
            count += 1;
        }
    }
    for &b in right {
        if b == 0 {
            count += 1;
        }
    }
    count
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, List, [], ◌∷◌, ◌+◌, cond, eqb

abbrev pub free : List ℕ → ℕ
free [] = 0
free (x ∷ rest) = cond (eqb x 0) 1 0 + free rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌+◌, ◌≡◌
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use free

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-a = λ now. now.count + free now.a-iterator ≡ free now.left.now;
  loop-b = λ now. now.count + free now.b-iterator ≡ free now.left.now + free now.right.now;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ℕ, List, [], ◌∷◌, ◌+◌, ◌++◌, ◌≡◌
from Rattle.dock.specs use free
from Rattle.core.specs.Lemmas.Auto use auto

pub free-append : (xs ys : List ℕ) → free (xs ++ ys) ≡ free xs + free ys
free-append [] ys = omega
free-append (x ∷ xs) ys = grind (free-append xs ys)

pub ruleset default_tactic = (auto, free-append)
```

## Give a loop the lemma it needs
id: countdown_lemma
minutes: 16
summary: Find the missing fact behind a failed loop goal and prove it once.
concepts: lemmas, measures, rule sets, reading goals

Your invariant is right, the code is right, and the checker still says no. Often one small fact is missing. This page shows how to find it.

The program counts the cans in a triangular stack from the bottom row up. The recursive definition peels off the largest row, `suc n`. The loop peels off the row `left`.

```rattle
#[total]
fn cans(rows: u8) -> u8
    requires { specs.triangle rows < 256 }
    ensures { result ≡ specs.triangle rows }
{
    let mut sum = 0;
    let mut left = rows;
    while left > 0 {
        sum += left;
        left -= 1;
    }
    sum
}

#[unconfined]
fn main() {
    println!("{} {}", cans(9), cans(22));
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌
from Prim.Native.Nat use zero, suc

abbrev pub triangle : ℕ → ℕ
triangle zero = 0
triangle (suc n) = suc n + triangle n

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌+◌, ◌≡◌
from Rattle.dock.crate.given use cans-given
from Rattle.dock.specs use triangle

abbrev pub cans {𝓁} : cans-given {𝓁, _}
cans = record {
  loop-left = λ now. now.sum + triangle now.left ≡ triangle now.args.rows;
  loop-left-measure = λ now. now.left;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌-◌, ◌<◌, ◌≡◌
from Prim.Native.Nat use zero, suc
from std.Path use ap, sym
from Rattle.dock.specs use triangle
from Rattle.core.specs.Lemmas.Auto use auto

pub peel : (n : ℕ) → 0 < n → triangle n ≡ n + triangle (n - 1)
peel zero some = absurd omega
peel (suc n) some =
    let back : suc n - 1 ≡ n = omega in
    ap (λ m. suc n + triangle m) (sym back)

pub ruleset default_tactic = (auto, peel)
```

**Expected output**

```text
45 253
```

**From the failure to the lemma**

1. Remove `peel` from the last line and run the program. Two goals stay open: the addition `sum + left` might overflow, and the invariant might not survive a pass.
2. Look at what the goals mention: `triangle left` before the pass and `triangle (left - 1)` after it. The definition speaks about `suc n` and `n`. The two forms mean the same, but nothing says so.
3. Write that sentence down as a lemma: for `n` above 0, `triangle n` is `n + triangle (n - 1)`.
4. Prove it by cases. For `zero` the assumption `0 < 0` is impossible, so `absurd` closes the case. For `suc n` the only work is that `suc n - 1` is `n`.

**Two new words.** `ap f p` turns a proof of `a ≡ b` into a proof of `f a ≡ f b`. `sym p` turns `a ≡ b` around. With `λ m. suc n + triangle m` as `f`, the equation about numbers becomes the equation about stacks.

**A method for a stuck goal**

| Step | Ask |
|---|---|
| 1 | Is it true? Try the numbers that the message shows. If they can really happen, fix the code or the invariant |
| 2 | Which of my own definitions does the goal mention, and with which arguments? |
| 3 | What connects those arguments? Write it as a sentence for every `n` or every list |
| 4 | Prove the sentence alone, by cases, and add it to the rule set |

**Predict** · Would a loop that counts up, from row 1 to `rows`, need `peel` as well?

<details><summary>Show the reasoning</summary>

Probably not in this form. Its invariant is `sum ≡ triangle row`, and the next row is `row + 1`, which `grind` matches with `suc row`. The lemma you need depends on the direction in which your loop and your definition walk. When you can choose, let them walk the same way.

</details>

## Prove a pyramid of boxes
id: pyramid_proof
difficulty: hard
minutes: 24
summary: Write an invariant, a measure and the lemma that a loop over squares needs.
concepts: invariants, measures, lemmas, squares

A pyramid has square layers. The top layer has 1 box, the next 4, then 9, and layer `k` has `k * k`. Return the number of boxes in `layers` layers. For 3 layers return 14.

The loop is ready and runs from the bottom layer to the top. Three parts of the proof are missing:

1. `loop-left` in `proofs/Invariants.antt`, the fact that every pass keeps.
2. `loop-left-measure`, a number that gets smaller on every pass.
3. The lemma `peel` in `proofs/Lib.antt`. Its statement is there, and the case for `suc n` isn’t.

### Hints
- What is `boxes` plus the pyramid that is still to be counted?
- The measure is the number of layers left, as in the lesson.
- For `suc n` the lesson’s `ap` works with another function: `λ m. suc n * suc n + pyramid m`.

### Starter
```rattle
#[total]
pub fn solve(layers: u8) -> u8
    requires { specs.pyramid layers < 256 }
    ensures { result ≡ specs.pyramid layers }
{
    let mut boxes = 0;
    let mut left = layers;
    while left > 0 {
        boxes += left * left;
        left -= 1;
    }
    boxes
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌*◌
from Prim.Native.Nat use zero, suc

abbrev pub pyramid : ℕ → ℕ
pyramid zero = 0
pyramid (suc n) = suc n * suc n + pyramid n

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌+◌, ◌≡◌
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use pyramid

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-left = λ now. now.boxes ≡ now.boxes;
  loop-left-measure = λ now. 0;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌*◌, ◌-◌, ◌<◌, ◌≡◌
from Prim.Native.Nat use zero, suc
from std.Path use ap, sym
from Rattle.dock.specs use pyramid
from Rattle.core.specs.Lemmas.Auto use auto

pub peel : (n : ℕ) → 0 < n → pyramid n ≡ n * n + pyramid (n - 1)
peel zero some = absurd omega
peel (suc n) some = ?

pub ruleset default_tactic = (auto, peel)
```

### Solution
```rattle
#[total]
pub fn solve(layers: u8) -> u8
    requires { specs.pyramid layers < 256 }
    ensures { result ≡ specs.pyramid layers }
{
    let mut boxes = 0;
    let mut left = layers;
    while left > 0 {
        boxes += left * left;
        left -= 1;
    }
    boxes
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌*◌
from Prim.Native.Nat use zero, suc

abbrev pub pyramid : ℕ → ℕ
pyramid zero = 0
pyramid (suc n) = suc n * suc n + pyramid n

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌+◌, ◌≡◌
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use pyramid

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-left = λ now. now.boxes + pyramid now.left ≡ pyramid now.args.layers;
  loop-left-measure = λ now. now.left;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌*◌, ◌-◌, ◌<◌, ◌≡◌
from Prim.Native.Nat use zero, suc
from std.Path use ap, sym
from Rattle.dock.specs use pyramid
from Rattle.core.specs.Lemmas.Auto use auto

pub peel : (n : ℕ) → 0 < n → pyramid n ≡ n * n + pyramid (n - 1)
peel zero some = absurd omega
peel (suc n) some =
    let back : suc n - 1 ≡ n = omega in
    ap (λ m. suc n * suc n + pyramid m) (sym back)

pub ruleset default_tactic = (auto, peel)
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(layers):
    boxes = sum(k * k for k in range(layers + 1))
    if boxes > 255:
        raise ValueError("requires fewer than 256 boxes")
    return boxes

def cases():
    return [dict(zip(['layers'], values)) for values in [
        (3,),
        (0,),
        (1,),
        (2,),
        (5,),
        (8,),
    ]]

def build():
    return Problem(slug="pyramid_proof", title='Prove a pyramid of boxes', difficulty="hard",
                   summary='Write an invariant, a measure and the lemma that a loop over squares needs.',
                   params=['layers'], reference=reference, functional_cases=cases)
```

### Editorial
The invariant says “counted plus not yet counted is everything”. That pattern fits most loops that take a whole apart. At the end `left` is 0, the pyramid of 0 layers is 0, and the invariant becomes the promise.

`peel` does two jobs. It shows that the invariant survives a pass. It also shows that neither `left * left` nor the sum overflows, because both are part of a total below 256.

Eight layers give 204 boxes, and nine would give 285. The contract leaves that limit to the caller, and doesn’t name the number 8.

```rattle
#[total]
pub fn solve(layers: u8) -> u8
    requires { specs.pyramid layers < 256 }
    ensures { result ≡ specs.pyramid layers }
{
    let mut boxes = 0;
    let mut left = layers;
    while left > 0 {
        boxes += left * left;
        left -= 1;
    }
    boxes
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌*◌
from Prim.Native.Nat use zero, suc

abbrev pub pyramid : ℕ → ℕ
pyramid zero = 0
pyramid (suc n) = suc n * suc n + pyramid n

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌+◌, ◌≡◌
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use pyramid

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-left = λ now. now.boxes + pyramid now.left ≡ pyramid now.args.layers;
  loop-left-measure = λ now. now.left;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌*◌, ◌-◌, ◌<◌, ◌≡◌
from Prim.Native.Nat use zero, suc
from std.Path use ap, sym
from Rattle.dock.specs use pyramid
from Rattle.core.specs.Lemmas.Auto use auto

pub peel : (n : ℕ) → 0 < n → pyramid n ≡ n * n + pyramid (n - 1)
peel zero some = absurd omega
peel (suc n) some =
    let back : suc n - 1 ≡ n = omega in
    ap (λ m. suc n * suc n + pyramid m) (sym back)

pub ruleset default_tactic = (auto, peel)
```

## Show callers a number, not your fields
id: type_model
minutes: 14
summary: Give a type a model so that its contracts say what it means.
concepts: model, ghost field, abstraction, representation

A type invariant says which values are allowed. A **model** says what a value means. Contracts then speak about the meaning, and callers never see how you store it.

A water meter stores whole liters and tenths in two bytes. To its callers it is one number: the tenths of a liter that have passed.

```rattle
use core::marker::Model;

#[derive(Drop)]
struct Meter {
    whole: u8,
    tenths: u8,
    ghost tidy: { tenths < 10 },
}

impl Model for Meter {
    ghost Value = { ℕ };
    ghost Meter = { λ whole tenths. whole * 10 + tenths };
    ghost any = { 0 };
}

impl Meter {
    #[total]
    fn read(&self) -> u16
        ensures { result ≡ self.now }
    {
        self.whole as u16 * 10 + self.tenths as u16
    }

    #[total]
    fn tick(&mut self)
        requires { self.old < 2559 }
        ensures { self.new ≡ self.old + 1 }
    {
        if self.tenths == 9 {
            self.whole += 1;
            self.tenths = 0;
        } else {
            self.tenths += 1;
        }
    }
}

#[unconfined]
fn main() {
    let mut meter = Meter { whole: 4, tenths: 9 };
    meter.tick();
    println!("{} {} {}", meter.whole, meter.tenths, meter.read());
}
```

**Expected output**

```text
5 0 50
```

**Step by step**

1. `ghost Value = { ℕ };` says that contracts see a `Meter` as a natural number.
2. `ghost Meter = { λ whole tenths. .. };` computes that number from the fields, in the order of the struct.
3. `tick` promises `self.new ≡ self.old + 1`. The carry from tenths to liters is a detail of the body.
4. The bound 2559 is the largest value that the two bytes can show: 255 liters and 9 tenths.
5. `ghost any` is some value of the model. The checker wants to know that there is one.

| | Invariant | Model |
|---|---|---|
| Answers | Which field values may occur? | What does the value stand for? |
| Written as | `ghost name: { CLAIM },` in the struct | `impl Model for T` |
| Seen by callers | Only through contracts | In every contract, as `self.now`, `self.old` and `self.new` |
| Here | Tenths stay below 10 | `whole * 10 + tenths` |

**Why bother?** Suppose you later store a single `u16` instead. The invariant and the model change, and the contracts of `read` and `tick` don’t. Every caller’s proof still holds. This is the usual promise of hidden fields, now checked.

**What goes wrong first?** With a model, `self.now` is a number, so `self.now.tenths` in a contract is an error. If callers need the tenths, promise them in terms of the model: `result ≡ self.now % 10`.

**Predict** · Remove the ghost field `tidy` and keep the rest. Does `tick` still keep its promise?

<details><summary>Show the reasoning</summary>

No. The fields 0 and 255 would be allowed, and `tick` would try to compute `255 + 1` for the tenths. The invariant is what makes the body’s single test for 9 enough.

</details>

## Count down a kitchen timer
id: timer_model
difficulty: hard
minutes: 20
summary: Prove a borrow from minutes to seconds against a one-number model.
concepts: model, type invariant, remainder

A kitchen timer stores minutes and seconds. Return the seconds it shows after one tick. For 2 minutes and 0 seconds the timer goes to 1:59, so return 59.

The model is ready: contracts see a `Timer` as its total number of seconds. Two methods aren’t done:

1. `tick` handles only the case where the seconds are above 0. Make it borrow from the minutes, and promise that the total falls by one.
2. `shown` returns the seconds, but its contract promises nothing. State the promise in terms of the model.

Add the type invariant that both need.

### Hints
- Which values may `seconds` have on a real timer? Put that into a ghost field.
- In `tick`, `self.old` is the total. The caller promises `0 < self.old`. What does that say about the minutes if the seconds are 0?
- With `minutes * 60 + seconds` as the total, how do you get the seconds back with `%`?

### Starter
```rattle
#[total]
pub fn solve(minutes: u8, seconds: u8) -> u8
    requires { (seconds < 60) × (0 < minutes * 60 + seconds) }
    ensures { result ≡ (minutes * 60 + seconds - 1) % 60 }
{
    #[derive(Drop)]
    struct Timer {
        minutes: u8,
        seconds: u8,
    }

    impl core::marker::Model for Timer {
        ghost Value = { ℕ };
        ghost Timer = { λ minutes seconds. minutes * 60 + seconds };
        ghost any = { 0 };
    }

    impl Timer {
        #[total]
        fn tick(&mut self)
            requires { 0 < self.old }
        {
            if self.seconds > 0 {
                self.seconds -= 1;
            }
        }

        #[total]
        fn shown(&self) -> u8 {
            self.seconds
        }
    }

    let mut timer = Timer { minutes, seconds };
    timer.tick();
    timer.shown()
}
```

### Solution
```rattle
#[total]
pub fn solve(minutes: u8, seconds: u8) -> u8
    requires { (seconds < 60) × (0 < minutes * 60 + seconds) }
    ensures { result ≡ (minutes * 60 + seconds - 1) % 60 }
{
    #[derive(Drop)]
    struct Timer {
        minutes: u8,
        seconds: u8,
        ghost tidy: { seconds < 60 },
    }

    impl core::marker::Model for Timer {
        ghost Value = { ℕ };
        ghost Timer = { λ minutes seconds. minutes * 60 + seconds };
        ghost any = { 0 };
    }

    impl Timer {
        #[total]
        fn tick(&mut self)
            requires { 0 < self.old }
            ensures { self.new + 1 ≡ self.old }
        {
            if self.seconds > 0 {
                self.seconds -= 1;
            } else {
                self.minutes -= 1;
                self.seconds = 59;
            }
        }

        #[total]
        fn shown(&self) -> u8
            ensures { result ≡ self.now % 60 }
        {
            self.seconds
        }
    }

    let mut timer = Timer { minutes, seconds };
    timer.tick();
    timer.shown()
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(minutes, seconds):
    if seconds >= 60 or minutes * 60 + seconds == 0:
        raise ValueError("requires seconds < 60 and some time left")
    return (minutes * 60 + seconds - 1) % 60

def cases():
    return [dict(zip(['minutes', 'seconds'], values)) for values in [
        (2, 0),
        (0, 1),
        (0, 59),
        (1, 0),
        (255, 0),
        (255, 59),
        (7, 30),
    ]]

def build():
    return Problem(slug="timer_model", title='Count down a kitchen timer', difficulty="hard",
                   summary='Prove a borrow from minutes to seconds against a one-number model.',
                   params=['minutes', 'seconds'], reference=reference, functional_cases=cases)
```

### Editorial
In the `else` branch the seconds are 0 and the total isn’t, so the minutes are above 0 and the subtraction is safe. The precondition speaks about the total, and the model connects it with the fields.

`shown` needs the invariant. Without `seconds < 60`, the timer could store 1 minute and 75 seconds, and the remainder of 135 by 60 is 15.

`solve` never looks inside the timer. It composes two sentences: the total falls by one, and the display is the total modulo 60.

```rattle
#[total]
pub fn solve(minutes: u8, seconds: u8) -> u8
    requires { (seconds < 60) × (0 < minutes * 60 + seconds) }
    ensures { result ≡ (minutes * 60 + seconds - 1) % 60 }
{
    #[derive(Drop)]
    struct Timer {
        minutes: u8,
        seconds: u8,
        ghost tidy: { seconds < 60 },
    }

    impl core::marker::Model for Timer {
        ghost Value = { ℕ };
        ghost Timer = { λ minutes seconds. minutes * 60 + seconds };
        ghost any = { 0 };
    }

    impl Timer {
        #[total]
        fn tick(&mut self)
            requires { 0 < self.old }
            ensures { self.new + 1 ≡ self.old }
        {
            if self.seconds > 0 {
                self.seconds -= 1;
            } else {
                self.minutes -= 1;
                self.seconds = 59;
            }
        }

        #[total]
        fn shown(&self) -> u8
            ensures { result ≡ self.now % 60 }
        {
            self.seconds
        }
    }

    let mut timer = Timer { minutes, seconds };
    timer.tick();
    timer.shown()
}
```

## Keep the contract, replace the loop
id: closed_form
minutes: 16
summary: Prove that a formula gives the same answer as a sum with many steps.
concepts: optimization, refinement, induction, closed form

A slow program with a clear contract is a good place to start. You can then rewrite the body as cleverly as you like. If the checker accepts it, no caller can tell the difference, except by the clock.

A display stand has rows of 1, 2, 3 and more cans. The contract defines the number of cans in `n` rows by adding row after row. The body doesn’t loop at all.

```rattle
#[total]
fn cans(rows: u8) -> u8
    requires { specs.triangle rows < 256 }
    ensures { result ≡ specs.triangle rows }
{
    (rows as u16 * (rows as u16 + 1) / 2) as u8
}

#[unconfined]
fn main() {
    println!("{} {}", cans(4), cans(22));
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌
from Prim.Native.Nat use zero, suc

abbrev pub triangle : ℕ → ℕ
triangle zero = 0
triangle (suc n) = suc n + triangle n

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌*◌, ◌≡◌, refl
from Prim.Native.Nat use zero, suc
from Rattle.dock.specs use triangle
from Rattle.dock.crate.needs use cans-returns-goal, cans-cast-result-3-goal
pub from Rattle.core.specs.Lemmas.Auto use auto as default_tactic

doubled : (n : ℕ) → 2 * triangle n ≡ n * (n + 1)
doubled zero = refl
doubled (suc n) = grind (doubled n)

pub cans-returns {𝓁} : cans-returns-goal {𝓁}
cans-returns known = grind (doubled known.args.rows)

pub cans-cast-result-3 {𝓁} : cans-cast-result-3-goal {𝓁}
cans-cast-result-3 known = grind (doubled known.args.rows)
```

**Expected output**

```text
10 253
```

**Step by step**

1. `triangle` is written for people. `zero` and `suc n` are the two shapes of a natural number: 0, and one more than `n`. The definition says “no rows need no cans, and row `n + 1` adds `n + 1` cans”.
2. The body is written for the machine: one multiplication, whatever the number of rows.
3. `doubled` connects them. Its proof is an induction on numbers, just like the one on lists. The claim is about `2 * triangle n`, so no division gets in the way.
4. The last two answers use the lemma for this call’s `rows`: once for the result, and once to show that the quotient fits in a byte.

**A specification isn’t a slow program.** `triangle` never runs. Choose the definition that a reader can check at a glance, and let the proof deal with the distance to the fast body.

| Where the speed comes from | What you have to prove |
|---|---|
| A formula instead of a loop | The formula equals the recursive definition |
| Multiply and shift instead of dividing | They agree for every input in the range |
| Stop early | The rest couldn’t change the answer |
| Keep a running value | It always equals what you would recompute |

**How fast is it?** The checker makes no promise about time. Measure that separately, with a real input and an optimized build. The proof says that the answer stayed the same. The measurement says whether the change was worth it.

**Predict** · Why does the body convert to `u16`, when the result fits in a byte?

<details><summary>Show the reasoning</summary>

The product is twice the result before the division. For 22 rows it is 506. The contract limits the result, not the steps on the way there.

</details>

## Sum odd numbers without a loop
id: odd_sum_formula
difficulty: hard
minutes: 20
summary: Find a formula, prove it by induction and use it for the result.
concepts: closed form, induction, optimization

A theater has 1 seat in the first row, 3 in the second, 5 in the third, and so on. Return the number of seats in the first `rows` rows. The contract defines it as a sum. Write a body without a loop.

For 3 rows return 9.

Work out the first few sums and guess the formula. Then prove it as the lemma `formula` in `proofs/Lib.antt`. The two answers at the end of the file already use the lemma. At most 15 rows are allowed, so the result fits in a byte.

### Hints
- The sums are 0, 1, 4, 9, 16. What are they?
- State the lemma for every `n`: `formula : (n : ℕ) → specs-value ≡ your-formula`, with `odds n` on the left.
- The proof has two cases, `zero` and `suc n`. The second uses `formula n`, and `grind` can multiply out the product.

### Starter
```rattle
#[total]
pub fn solve(rows: u8) -> u8
    requires { rows < 16 }
    ensures { result ≡ specs.odds rows }
{
    rows
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌*◌
from Prim.Native.Nat use zero, suc

abbrev pub odds : ℕ → ℕ
odds zero = 0
odds (suc n) = 2 * n + 1 + odds n

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌*◌, ◌≡◌, refl
from Prim.Native.Nat use zero, suc
from Rattle.dock.specs use odds
from Rattle.dock.crate.needs use solve-returns-goal
pub from Rattle.core.specs.Lemmas.Auto use auto as default_tactic

formula : (n : ℕ) → odds n ≡ n
formula zero = refl
formula (suc n) = ?

pub solve-returns {𝓁} : solve-returns-goal {𝓁}
solve-returns known = grind (formula known.args.rows)
```

### Solution
```rattle
#[total]
pub fn solve(rows: u8) -> u8
    requires { rows < 16 }
    ensures { result ≡ specs.odds rows }
{
    rows * rows
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌*◌
from Prim.Native.Nat use zero, suc

abbrev pub odds : ℕ → ℕ
odds zero = 0
odds (suc n) = 2 * n + 1 + odds n

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌*◌, ◌≡◌, refl
from Prim.Native.Nat use zero, suc
from Rattle.dock.specs use odds
from Rattle.dock.crate.needs use solve-returns-goal
pub from Rattle.core.specs.Lemmas.Auto use auto as default_tactic

formula : (n : ℕ) → odds n ≡ n * n
formula zero = refl
formula (suc n) = grind (formula n)

pub solve-returns {𝓁} : solve-returns-goal {𝓁}
solve-returns known = grind (formula known.args.rows)
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(rows):
    if rows >= 16:
        raise ValueError("requires rows < 16")
    return rows * rows

def cases():
    return [dict(zip(['rows'], values)) for values in [
        (3,),
        (0,),
        (1,),
        (2,),
        (10,),
        (15,),
    ]]

def build():
    return Problem(slug="odd_sum_formula", title='Sum odd numbers without a loop', difficulty="hard",
                   summary='Find a formula, prove it by induction and use it for the result.',
                   params=['rows'], reference=reference, functional_cases=cases)
```

### Editorial
Adding the next odd number turns one square into the next: `n * n + 2 * n + 1` is `(n + 1) * (n + 1)`. That sentence is the whole proof, and `grind` checks the algebra.

The product fits because 15 × 15 is 225. For 16 rows it would be 256, one too many, which is why the contract stops there.

Trying small cases finds the formula, and only the induction shows that it never stops working. Many patterns hold for the first few numbers and then break.

```rattle
#[total]
pub fn solve(rows: u8) -> u8
    requires { rows < 16 }
    ensures { result ≡ specs.odds rows }
{
    rows * rows
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌*◌
from Prim.Native.Nat use zero, suc

abbrev pub odds : ℕ → ℕ
odds zero = 0
odds (suc n) = 2 * n + 1 + odds n

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌*◌, ◌≡◌, refl
from Prim.Native.Nat use zero, suc
from Rattle.dock.specs use odds
from Rattle.dock.crate.needs use solve-returns-goal
pub from Rattle.core.specs.Lemmas.Auto use auto as default_tactic

formula : (n : ℕ) → odds n ≡ n * n
formula zero = refl
formula (suc n) = grind (formula n)

pub solve-returns {𝓁} : solve-returns-goal {𝓁}
solve-returns known = grind (formula known.args.rows)
```

## Divide without dividing
id: magic_division
minutes: 12
summary: Replace a division with a multiplication and a shift, and prove that no input tells them apart.
concepts: optimization, multiply and shift, exhaustive reasoning

Division is one of the slowest integer instructions. When the divisor is a constant, compilers replace it with a multiplication and a shift, using a **magic number**. For a byte, `n / 10` becomes `n * 205 / 2048`, and dividing by 2,048 is a shift by 11.

It works because 205 / 2048 is about 0.1001, a little more than a tenth. The error is too small to matter, as long as `n` isn’t too large. “Isn’t too large” is where such tricks go wrong, and where a proof is useful.

```rattle
#[total]
fn tens(n: u8) -> u8
    ensures { result ≡ n / 10 }
{
    ((n as u32 * 205) >> 11) as u8
}

#[unconfined]
fn main() {
    println!("{} {} {}", tens(9), tens(99), tens(255));
}
```

**Expected output**

```text
0 9 25
```

**Step by step**

1. The contract keeps the simple form, `n / 10`. A reader never needs to understand 205.
2. The body multiplies in `u32`, where the largest product, 52,275, fits easily.
3. The checker proves that the two agree for every byte. A shift right by 11 is a division by `2 ^ 11` in the logic, so the goal is about products and quotients by constants, which tactics handle.

**Find the limit.** Change the parameter to `u16` and keep 205. The checker gives you a number for which the trick fails. The smallest one is 1,029: the formula gives 103 and the right answer is 102.

**How to find a magic number.** To divide by `d` with a shift by `k`, start with `2^k / d`, rounded up. A larger `k` makes the error smaller and the product larger. Then prove it, or find out from the counterexample that `k` was too small.

You rarely need to write this yourself, since an optimizing compiler does it for constants. The method is what matters: keep the clear formula as the contract, and let the body be strange.

**Predict** · Would rounding down to 204 work as well?

<details><summary>Show the reasoning</summary>

No. 204 / 2048 is a little less than a tenth, so exact multiples come out too small. For `n = 10` the product is 2,040, and dividing by 2,048 gives 0 where the answer is 1.

</details>

## Repair a magic number
id: magic_thirds
difficulty: medium
minutes: 12
summary: Read a counterexample and find the constant that divides every byte by three.
concepts: multiply and shift, counterexamples, rounding

A colleague sped up `n / 3` with a multiplication and a shift by 9. It is wrong for many inputs, and the checker says so.

Find the constant that makes it right for every byte. Keep the shift by 9 and the `u32`, and don’t use `/` in the body.

### Hints
- Run the starter and read the value of `n` in the message. Is the result too small or too large there?
- `512 / 3` isn’t a whole number. Which way did your colleague round it?
- Round up. Then ask the checker whether the error stays small enough up to 255.

### Starter
```rattle
#[total]
pub fn solve(n: u8) -> u8
    ensures { result ≡ n / 3 }
{
    ((n as u32 * 170) >> 9) as u8
}
```

### Solution
```rattle
#[total]
pub fn solve(n: u8) -> u8
    ensures { result ≡ n / 3 }
{
    ((n as u32 * 171) >> 9) as u8
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(n):
    return n // 3

def cases():
    return [dict(zip(['n'], values)) for values in [
        (3,),
        (0,),
        (2,),
        (6,),
        (127,),
        (254,),
        (255,),
    ]]

def build():
    return Problem(slug="magic_thirds", title='Repair a magic number', difficulty="medium",
                   summary='Read a counterexample and find the constant that divides every byte by three.',
                   params=['n'], reference=reference, functional_cases=cases)
```

### Editorial
`512 / 3` is 170.67. With 170 every exact multiple of 3 falls just short, so 3 gives 0. With 171 the product is slightly too large, by at most a third of `n`. For a byte that is less than 85 out of 512, and a step to the next whole number needs at least 170. So the extra never reaches the next answer.

The argument has a limit. For `n = 512` the product is 87,552 and the shifted value 171, while `512 / 3` is 170. A proof for `u8` says nothing about `u16`, and the checker won’t let you forget it.

```rattle
#[total]
pub fn solve(n: u8) -> u8
    ensures { result ≡ n / 3 }
{
    ((n as u32 * 171) >> 9) as u8
}
```

## Let a caller test your contract
id: contract_strength
minutes: 12
summary: Find out whether a clause says enough by proving something with it.
concepts: specification, modularity, strongest postcondition

When the checker proves a caller, it reads the contract of the function that is called, and never its body. So a caller is the best test of a contract. If a caller that should be provable isn’t, the clause says too little.

```rattle
#[total]
fn larger(x: u8, y: u8) -> u8
    ensures at_least { (x ≤ result) × (y ≤ result) }
    ensures one_of { (result ≡ x) ⊎ (result ≡ y) }
{
    if x < y { y } else { x }
}

#[total]
fn largest(a: u8, b: u8, c: u8) -> u8
    ensures { result ≡ max a (max b c) }
{
    larger(a, larger(b, c))
}

#[unconfined]
fn main() {
    println!("{} {}", largest(9, 4, 1), largest(3, 4, 4));
}
```

**Expected output**

```text
9 4
```

**Step by step**

1. Chapter 1 showed that `at_least` alone allows a body that returns 255.
2. `one_of` closes that gap. Together the two clauses leave one possible result for each input.
3. `largest` calls `larger` twice and proves an exact answer. That works only because the clauses fix the result.

**See what a caller sees.** Remove the clause `one_of`. `larger` still passes. The error moves to `largest`, with values that make no sense if you think of the body:

```
goal returns : ⟦result ≡ max a (max b c)⟧
  -- the goal fails, at result = 1, a = 0, b = 0, c = 0
```

`larger(0, 0)` never returns 1. But its contract doesn’t say so, and the contract is all that `largest` may use. When a counterexample looks impossible, look for a clause that is missing, not for a bug in the body.

**Three ways to say the same thing**

| Style | For “the larger one” | Good when |
|---|---|---|
| Equation | `result ≡ max x y` | A clear mathematical definition exists |
| Properties | `at_least` and `one_of` | You know what must hold, and there is no simple formula |
| Relation of old and new | `x.new + result ≡ x.old + count` | The function changes something |

Prefer an equation when it is simpler than the code. If it only repeats the code in other symbols, it repeats the bugs too, and properties say more.

**Predict** · Does `largest` still pass if `larger` promises only `one_of`?

<details><summary>Show the reasoning</summary>

No. For 9 and 4, `larger` could then return 4. The counterexample would show a result that is one of the inputs and not the largest.

</details>

## Write the contract of a withdrawal
id: withdrawal_contract
difficulty: hard
minutes: 18
summary: Describe both outcomes of a function that changes a balance or refuses.
concepts: postconditions, cases, old and new

`withdraw` takes money from a balance and returns `true`, or leaves the balance alone and returns `false`. `solve` calls it once and returns the balance. If the money isn’t enough, it returns 255 as a signal.

All the bodies are right, and `solve` still can’t be proved, because the contract of `withdraw` is too weak. It would also accept a body that returns `false` and empties the account.

Replace the `ensures` clause of `withdraw`. Describe both outcomes: when each happens, what the result is, and what the balance is afterward. Don’t change any body.

### Hints
- There are two outcomes, so the clause has the form `(...) ⊎ (...)`.
- Each side needs three facts joined with `×`: the condition, the result as `result ≡ true` or `result ≡ false`, and the new balance.
- For the balance after a withdrawal, write `balance.new + amount ≡ balance.old`. Don’t forget to say that a refusal changes nothing.

### Starter
```rattle
#[total]
pub fn solve(start: u8, amount: u8) -> u8
    ensures { result ≡ cond (leb amount start) (start - amount) 255 }
{
    #[total]
    fn withdraw(balance: &mut u8, amount: u8) -> bool
        ensures { balance.new ≤ balance.old }
    {
        if amount <= *balance {
            *balance -= amount;
            true
        } else {
            false
        }
    }

    let mut balance = start;
    if withdraw(&mut balance, amount) { balance } else { 255 }
}
```

### Solution
```rattle
#[total]
pub fn solve(start: u8, amount: u8) -> u8
    ensures { result ≡ cond (leb amount start) (start - amount) 255 }
{
    #[total]
    fn withdraw(balance: &mut u8, amount: u8) -> bool
        ensures {
            ((amount ≤ balance.old) × (result ≡ true) × (balance.new + amount ≡ balance.old))
            ⊎ ((balance.old < amount) × (result ≡ false) × (balance.new ≡ balance.old))
        }
    {
        if amount <= *balance {
            *balance -= amount;
            true
        } else {
            false
        }
    }

    let mut balance = start;
    if withdraw(&mut balance, amount) { balance } else { 255 }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(start, amount):
    return start - amount if amount <= start else 255

def cases():
    return [dict(zip(['start', 'amount'], values)) for values in [
        (9, 4),
        (4, 9),
        (0, 0),
        (255, 255),
        (255, 0),
        (0, 1),
        (7, 7),
    ]]

def build():
    return Problem(slug="withdrawal_contract", title='Write the contract of a withdrawal', difficulty="hard",
                   summary='Describe both outcomes of a function that changes a balance or refuses.',
                   params=['start', 'amount'], reference=reference, functional_cases=cases)
```

### Editorial
Each side of the “or” is one row of a table: when, what you get back, and what changed. Clauses in this form are easy to review, because you can check the rows one at a time and ask whether a row is missing.

`solve` doesn’t need the last fact, that a refusal leaves the balance alone, since it returns 255 in that case. The checker accepts your clause without it. Write it anyway. The next caller will try again with a smaller amount, and will need to know that nothing was lost.

The condition matters as well. Without `balance.old < amount`, a bank that always refuses would meet the contract.

```rattle
#[total]
pub fn solve(start: u8, amount: u8) -> u8
    ensures { result ≡ cond (leb amount start) (start - amount) 255 }
{
    #[total]
    fn withdraw(balance: &mut u8, amount: u8) -> bool
        ensures {
            ((amount ≤ balance.old) × (result ≡ true) × (balance.new + amount ≡ balance.old))
            ⊎ ((balance.old < amount) × (result ≡ false) × (balance.new ≡ balance.old))
        }
    {
        if amount <= *balance {
            *balance -= amount;
            true
        } else {
            false
        }
    }

    let mut balance = start;
    if withdraw(&mut balance, amount) { balance } else { 255 }
}
```

## Say what stays the same
id: frame_condition
minutes: 14
summary: Promise that a change to one item leaves the others alone.
concepts: frame condition, mutable slices, set, quantifiers

“Set bin 1 to 40” sounds complete. A lawyer would ask about the other bins. So does the checker: a contract that only mentions bin 1 allows a body that erases the rest.

A promise about what doesn’t change is called a **frame condition**. People forget it more often than any other clause.

```rattle
ghost { from native.List use set };

#[total]
fn restock(bins: &mut [u8], place: usize, count: u8)
    requires { place < length bins.old }
    ensures { bins.new ≡ set bins.old place count }
{
    bins[place] = count;
}

#[total]
fn first_after_restock() -> u8
    ensures { result ≡ 5 }
{
    let mut bins = [5u8, 6, 7];
    restock(&mut bins, 1, 40);
    bins[0]
}

#[unconfined]
fn main() {
    println!("{}", first_after_restock());
}
```

**Expected output**

```text
5
```

**Step by step**

1. `ghost { from native.List use set };` imports a name for the contracts in this file. `set xs i v` is the list `xs` with item `i` replaced by `v`.
2. The clause is one equation about the whole list. It covers the changed bin, the other bins and the length.
3. `first_after_restock` changes bin 1 and reads bin 0. It can promise 5, because the equation says that bin 0 is untouched.

**Two ways to write it**

| Form | Clause |
|---|---|
| One equation | `bins.new ≡ set bins.old place count` |
| Point by point | The new item, then `(i : ℕ) → i ≢ place → get_elem? bins.new i ≡ get_elem? bins.old i` |

`get_elem? xs i` is `Some v` if position `i` holds `v`, and `None` past the end. Read the second form as “for every `i`, if `i` isn’t `place`, then the items at `i` are equal”. Use the equation if you can. Use the second form if a body changes several places and no single `set` describes it.

**Where to look for a missing frame.** Go through everything that the function could change:

- Other items of a list, and its length
- Other fields of a struct behind `&mut self`
- The state after a failure. Is it the old state, or a half-finished one?

**Predict** · A method on a `Bin { used, size }` promises only `self.new.used ≡ 0`. What could a wrong body do?

<details><summary>Show the reasoning</summary>

It could change `size` to anything, even 0. Add `self.new.size ≡ self.old.size`. You met this in the exercise with the bin’s type invariant, where the second delivery couldn’t be proved without it.

</details>

## Protect the neighbors
id: frame_repair
difficulty: hard
minutes: 18
summary: Add the frame condition that lets a caller read an untouched slot.
concepts: frame condition, quantifiers, arrays

A panel has three lamps with a brightness each. `solve` sets the lamp in the middle and then returns the brighter one of the first lamp and the middle lamp.

`put` promises the new value at `place` and nothing about the other lamps, so `solve` knows nothing about the first lamp after the call. Add the missing promise to the clause of `put`. Leave all bodies alone.

You can use the equation with `set` or the form for every position. The file `specs/Lib.antt` brings in both names, so write `specs.set` and `specs.get_elem?`.

### Hints
- Which lamp does `solve` read that `put` didn’t write?
- Point by point: for every `other : ℕ`, if `other ≢ place`, then the old and the new item there are equal.
- Or replace the whole clause with one equation, `panel.new ≡ specs.set panel.old place value`.

### Starter
```rattle
#[total]
pub fn solve(left: u8, middle: u8, wanted: u8) -> u8
    ensures { result ≡ max left wanted }
{
    #[total]
    fn put(panel: &mut [u8; 3], place: usize, value: u8)
        requires { place < 3 }
        ensures { specs.get_elem? panel.new place ≡ Some value }
    {
        panel[place] = value;
    }

    let mut panel = [left, middle, 0];
    put(&mut panel, 1, wanted);
    if panel[0] < panel[1] { panel[1] } else { panel[0] }
}

//@ specs/Lib.antt
pub from native.List use get_elem?, set
```

### Solution
```rattle
#[total]
pub fn solve(left: u8, middle: u8, wanted: u8) -> u8
    ensures { result ≡ max left wanted }
{
    #[total]
    fn put(panel: &mut [u8; 3], place: usize, value: u8)
        requires { place < 3 }
        ensures { panel.new ≡ specs.set panel.old place value }
    {
        panel[place] = value;
    }

    let mut panel = [left, middle, 0];
    put(&mut panel, 1, wanted);
    if panel[0] < panel[1] { panel[1] } else { panel[0] }
}

//@ specs/Lib.antt
pub from native.List use get_elem?, set
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(left, middle, wanted):
    return max(left, wanted)

def cases():
    return [dict(zip(['left', 'middle', 'wanted'], values)) for values in [
        (9, 1, 4),
        (1, 9, 4),
        (0, 0, 0),
        (255, 0, 254),
        (0, 255, 1),
        (5, 5, 5),
    ]]

def build():
    return Problem(slug="frame_repair", title='Protect the neighbors', difficulty="hard",
                   summary='Add the frame condition that lets a caller read an untouched slot.',
                   params=['left', 'middle', 'wanted'], reference=reference, functional_cases=cases)
```

### Editorial
The old clause was true, and it answered the question “what did you write?” The caller had another question: “what did you leave alone?”

The equation with `set` answers both, and it also says that the panel still has three lamps. The point-by-point form reads `(specs.get_elem? panel.new place ≡ Some value) × ((other : ℕ) → other ≢ place → specs.get_elem? panel.new other ≡ specs.get_elem? panel.old other)`. It is longer and useful when no single operation describes the change.

In Rust the only protection here is that somebody reads the body of `put`. With the frame in the contract, the body can change and `solve` stays proved.

```rattle
#[total]
pub fn solve(left: u8, middle: u8, wanted: u8) -> u8
    ensures { result ≡ max left wanted }
{
    #[total]
    fn put(panel: &mut [u8; 3], place: usize, value: u8)
        requires { place < 3 }
        ensures { panel.new ≡ specs.set panel.old place value }
    {
        panel[place] = value;
    }

    let mut panel = [left, middle, 0];
    put(&mut panel, 1, wanted);
    if panel[0] < panel[1] { panel[1] } else { panel[0] }
}

//@ specs/Lib.antt
pub from native.List use get_elem?, set
```

## Contracts that say less than they seem to
id: misleading_contracts
minutes: 14
summary: Recognize clauses that look strict and accept almost anything.
concepts: audit, patterns, shadowing, vacuous preconditions

A weak contract is easy to overlook when it looks strong. Rattle’s own documentation lists a number of such traps, and the compiler accepts them without a warning. This page shows the three that you are most likely to meet.

```rattle
const LIMIT: u8 = 10;

#[total]
fn looks_strict(_n: u8) -> Option<u8>
    ensures { elim result [ Some LIMIT ↦ ⊤ | None ↦ ⊥ ] }
{
    Some(77)
}

#[total]
fn is_strict(_n: u8) -> Option<u8>
    ensures { result ≡ Some types.LIMIT }
{
    Some(LIMIT)
}

#[total]
fn nobody_can_call(n: u8) -> u8
    requires { (n < 5) × (9 < n) }
    ensures { result ≡ 1000 }
{
    n
}

#[unconfined]
fn main() {
    println!("{:?} {:?}", looks_strict(0), is_strict(0));
}
```

**Expected output**

```text
Some(77) Some(10)
```

**Trap 1: a name in a pattern.** `looks_strict` seems to promise `Some(10)`, and it returns `Some(77)`. In a pattern, a name that isn’t a constructor makes a new variable. So `Some LIMIT` matches every `Some`, and calls what is inside `LIMIT`. `⊤` is the claim that is always true. Write an equation instead, `result ≡ Some types.LIMIT`, or bind a fresh name and compare: `Some k ↦ k ≡ types.LIMIT`.

**Trap 2: a precondition that nobody can meet.** No number is below 5 and above 9. From an impossible assumption everything follows, even that a byte is 1000. The function is proved, and no proved code can ever call it. The defense is to call it: write one small caller with ordinary values.

**Trap 3: arithmetic that stops at zero.** `result ≡ a - b` looks like “the difference”. For `a < b` it says 0, because a contract’s `-` on natural numbers stops there. If the two may come in either order, say what you want in each.

| Looks like | Says | Write |
|---|---|---|
| `Some LIMIT ↦ ⊤` | Any `Some` | `result ≡ Some types.LIMIT` |
| `requires { P }`, with `P` impossible | Nothing at all | A caller that proves `P` for real values |
| `result ≡ a - b` | 0 if `a < b` | `result + b ≡ a`, with `requires { b ≤ a }` |
| `a / b ≡ 3` | 0 on the left if `b` is 0 | Add `0 < b` |

**How to audit a contract.** Work through these four questions:

1. Which body would I hate, and does the clause reject it?
2. Is every name in a pattern a constructor? Is every constant written as `types.NAME`?
3. Does some real caller meet the precondition?
4. If I break the body on purpose, does the build fail?

The last one is quick and catches the most. Change a `+` to a `-` and run the checker. If it still accepts the function, nobody was guarding it.

**Predict** · What does `ensures { elim result [ Some n ↦ n ≡ n | None ↦ ⊤ ] }` promise?

<details><summary>Show the reasoning</summary>

Nothing. Each case is true whatever the function returns. The clause has the shape of a case analysis without its content.

</details>

## Audit a cursor
id: cursor_audit
difficulty: hard
minutes: 18
summary: Find the pattern that shadows a parameter and write the promise it was meant to be.
concepts: audit, elim, shadowing, Option

`last_index` returns the last index of a list with `size` items, or `None` for an empty list. `solve` uses it and promises `size - 1`, which is 0 for an empty list.

The clause of `last_index` looks as if it talked about `size`. The checker accepts `last_index` and rejects `solve`. Find out what the clause really says, then rewrite it so that it fixes the result in both cases. Keep the bodies.

First, try this on the starter: change the body of `last_index` to `Some(200)` and run it. What does that tell you about the clause?

### Hints
- Which `size` does the `Some` arm mean, the parameter or the value inside the `Some`?
- Give the value its own name: `Some last ↦ ...`. How are `last` and `size` related?
- The `None` arm needs a claim too. When does the function return `None`?

### Starter
```rattle
#[total]
pub fn solve(size: u8) -> u8
    ensures { result ≡ size - 1 }
{
    #[total]
    fn last_index(size: u8) -> Option<u8>
        ensures { elim result [ Some size ↦ size ≡ size | None ↦ ⊤ ] }
    {
        if size > 0 { Some(size - 1) } else { None }
    }

    match last_index(size) {
        Some(index) => index,
        None => 0,
    }
}
```

### Solution
```rattle
#[total]
pub fn solve(size: u8) -> u8
    ensures { result ≡ size - 1 }
{
    #[total]
    fn last_index(size: u8) -> Option<u8>
        ensures { elim result [ Some last ↦ last + 1 ≡ size | None ↦ size ≡ 0 ] }
    {
        if size > 0 { Some(size - 1) } else { None }
    }

    match last_index(size) {
        Some(index) => index,
        None => 0,
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(size):
    return max(0, size - 1)

def cases():
    return [dict(zip(['size'], values)) for values in [
        (9,),
        (1,),
        (0,),
        (2,),
        (255,),
    ]]

def build():
    return Problem(slug="cursor_audit", title='Audit a cursor', difficulty="hard",
                   summary='Find the pattern that shadows a parameter and write the promise it was meant to be.',
                   params=['size'], reference=reference, functional_cases=cases)
```

### Editorial
In the starter’s clause, the `size` in `Some size` is a new variable that hides the parameter. The arm then says that the value equals itself. With `Some(200)` as its body, `last_index` still passes, and that is the proof that the clause is empty.

The repaired clause has a real claim in each arm. `last + 1 ≡ size` is better than `last ≡ size - 1`, because it also says that `size` isn’t 0. The arm for `None` says that the list was empty. Without it, a body that always returns `None` would pass.

`solve` is the caller that revealed the problem. If nobody had called `last_index` in a proof, the empty clause would still be there.

```rattle
#[total]
pub fn solve(size: u8) -> u8
    ensures { result ≡ size - 1 }
{
    #[total]
    fn last_index(size: u8) -> Option<u8>
        ensures { elim result [ Some last ↦ last + 1 ≡ size | None ↦ size ≡ 0 ] }
    {
        if size > 0 { Some(size - 1) } else { None }
    }

    match last_index(size) {
        Some(index) => index,
        None => 0,
    }
}
```

## Ask callers for no more than you need
id: precondition_design
minutes: 12
summary: Find the weakest precondition, and choose between a demand and a check.
concepts: preconditions, weakest precondition, API design

A postcondition should be strong and a precondition weak. Every extra demand makes the function harder to call, and somebody has to prove it at each call.

```rattle
#[total]
fn seats_left(seats: u8, sold: u8, held: u8) -> u8
    requires { sold + held ≤ seats }
    ensures { result + sold + held ≡ seats }
{
    seats - sold - held
}

#[total]
fn try_seats_left(seats: u8, sold: u8, held: u8) -> Option<u8>
    ensures { result ≡ cond (leb (sold + held) seats) (Some (seats - sold - held)) None }
{
    let rest = seats.checked_sub(sold)?;
    rest.checked_sub(held)
}

#[unconfined]
fn main() {
    println!("{} {:?}", seats_left(200, 150, 50), try_seats_left(200, 150, 51));
}
```

**Expected output**

```text
0 None
```

**Step by step**

1. `seats_left` subtracts twice. The two subtractions are safe exactly when `sold + held ≤ seats`. A weaker demand would let a bad call through, and a stronger one would refuse good calls.
2. `try_seats_left` demands nothing. It checks at run time and answers `None` if the numbers don’t work out. Its clause says for which inputs that happens.
3. In the contract, `sold + held` is the real sum, even when it is above 255. In the body, `sold + held` could overflow, so the body subtracts one at a time.

**How to find the weakest precondition.** Start at the end of the body and walk back:

1. Write down what must hold for the last operation. Here it is `held ≤ seats - sold`.
2. Go back one step and express it with the values before that step. Add what that step itself needs, `sold ≤ seats`.
3. Simplify. The two together are `sold + held ≤ seats`.

**Demand it or check it?**

| | `requires` | `Option` or `Result` |
|---|---|---|
| Who does the work | The caller, once, in a proof | The function, on every call |
| Cost at run time | None | A test |
| Fits when | The caller already knows, such as an index from a loop | The value comes from outside: a file, a network, a person |
| A mistake shows up | When you build | When you run |

A useful pattern has both: a check at the edge of the program, and `requires` everywhere inside. The check turns an unknown value into one with a known property, and the inner functions rely on it.

**Predict** · Is `(sold < 100) × (held < 100) × (200 ≤ seats)` also enough for `seats_left`? Is it a good precondition?

<details><summary>Show the reasoning</summary>

It is enough, since the sum is then at most 198. It isn’t good: a hall with 80 seats could never use the function, although the subtraction would be safe. The rule describes one hall instead of what the code needs.

</details>

## Loosen a demanding helper
id: weakest_demand
difficulty: medium
minutes: 14
summary: Weaken a precondition until every honest call is allowed.
concepts: weakest precondition, division, callers

Pack `items` into boxes that hold `width` items each, and return how many boxes you need. Nine items in boxes of four need 3 boxes, and no items need none.

`solve` rounds up by calling `full_boxes` for all items but one. The body of `full_boxes` is right, but its precondition refuses some of the calls that `solve` makes.

Find the weakest precondition that keeps `full_boxes` safe, and leave its body and its `ensures` clause alone. You don’t need to change `solve`.

### Hints
- Which operation in `full_boxes` can fail at all?
- Run the starter. Which call does the checker complain about, and for which values?
- Is a division of 0 items a problem? Are fewer items than one box a problem?

### Starter
```rattle
#[total]
pub fn solve(items: u8, width: u8) -> u8
    requires { 0 < width }
    ensures { result ≡ (items + width - 1) / width }
{
    #[total]
    fn full_boxes(count: u8, size: u8) -> u8
        requires { (0 < size) × (size ≤ count) }
        ensures { result ≡ count / size }
    {
        count / size
    }

    if items == 0 {
        return 0;
    }
    full_boxes(items - 1, width) + 1
}
```

### Solution
```rattle
#[total]
pub fn solve(items: u8, width: u8) -> u8
    requires { 0 < width }
    ensures { result ≡ (items + width - 1) / width }
{
    #[total]
    fn full_boxes(count: u8, size: u8) -> u8
        requires { 0 < size }
        ensures { result ≡ count / size }
    {
        count / size
    }

    if items == 0 {
        return 0;
    }
    full_boxes(items - 1, width) + 1
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(items, width):
    if width == 0:
        raise ValueError("requires 0 < width")
    return (items + width - 1) // width

def cases():
    return [dict(zip(['items', 'width'], values)) for values in [
        (9, 4),
        (8, 4),
        (0, 4),
        (1, 4),
        (255, 1),
        (255, 255),
        (3, 200),
    ]]

def build():
    return Problem(slug="weakest_demand", title='Loosen a demanding helper', difficulty="medium",
                   summary='Weaken a precondition until every honest call is allowed.',
                   params=['items', 'width'], reference=reference, functional_cases=cases)
```

### Editorial
Division fails only for a divisor of 0, so `0 < size` is all that the body needs. The demand `size ≤ count` came from an idea about boxes, “there should be at least one full one”. The function answers 0 there, and that is correct.

A precondition that is too strong doesn’t make the function wrong. It makes correct programs impossible to write. You notice only when a caller fails, so test a contract with callers at the edges: here one item, and fewer items than a box holds.

`items + width - 1` in a body would overflow for large inputs. Subtracting first avoids that, at the price of a separate case for 0.

```rattle
#[total]
pub fn solve(items: u8, width: u8) -> u8
    requires { 0 < width }
    ensures { result ≡ (items + width - 1) / width }
{
    #[total]
    fn full_boxes(count: u8, size: u8) -> u8
        requires { 0 < size }
        ensures { result ≡ count / size }
    {
        count / size
    }

    if items == 0 {
        return 0;
    }
    full_boxes(items - 1, width) + 1
}
```

## Values that must not get lost
id: linear_values
minutes: 14
summary: Use a type without Drop to make a forgotten step a compile error.
concepts: linear types, Drop, must use, protocols

Some steps come in pairs. What you open you must close, and what you reserve you must confirm or cancel. In most languages a forgotten second step is a bug that you find in production.

In Rattle a type is **linear** unless it says otherwise. A linear value has to be used up. Letting it go out of scope is an error, and you can’t copy it either.

```rattle
struct Seal {
    door: u8,
}

#[total]
fn open(door: u8) -> Seal
    ensures { result.door ≡ door }
{
    Seal { door }
}

#[total]
fn close(seal: Seal) -> u8
    ensures { result ≡ seal.door }
{
    let Seal { door } = seal;
    door
}

#[unconfined]
fn main() {
    let seal = open(7);
    println!("closed door {}", close(seal));
}
```

**Expected output**

```text
closed door 7
```

**Step by step**

1. `Seal` has no `#[derive(Drop)]`, so it is linear. Whoever holds one owes something.
2. `open` hands a seal to its caller, and with it the duty to close the door.
3. `close` takes the seal apart with a pattern that names every field. That is how a linear value ends.

**Forget a step.** Delete the call of `close` in `main`, and print something else. The program doesn’t compile:

```
error: a value that can't be dropped is lost here; pass it on, or give its type `Drop` by a derive or a bound
```

Nothing was proved here, and nobody wrote a contract about closing. The rule is part of the type.

| A type with | Can be copied | Can be forgotten | Fits |
|---|---|---|---|
| `#[derive(Clone, Copy)]` | Yes | Yes | Numbers and small records |
| `#[derive(Drop)]` | No | Yes, and its memory is cleaned up | Most of your own types |
| Neither | No | No | Seals, tickets, reservations, open transactions |

**How does this differ from Rust?** In Rust every value may be dropped at any time. `#[must_use]` gives a warning when a result is ignored, and a destructor can clean up. But a destructor can’t report an error or choose between “commit” and “cancel”. A linear type makes the caller choose.

**The price.** Generic code has to say `T: Drop` if it drops a `T`. An early `return` or `?` can’t skip a seal, so each path has to deal with it. That is the point, but it takes some getting used to.

**A gap to know about.** Linear means that safe code can’t lose the value by accident. It can still park it forever, for example in a static or in a cycle of `Rc`s. And a panic ends the process before any later step runs.

**Predict** · Can `close(seal)` be called twice with the same seal?

<details><summary>Show the reasoning</summary>

No. The first call takes ownership, as with any value that isn’t `Copy`. Together the two rules say “exactly once”: moves forbid a second use, and linearity forbids having none.

</details>

## Settle every reservation
id: settle_hold
difficulty: medium
minutes: 16
summary: Give back a linear reservation on the path that forgets it.
concepts: linear types, protocols, early return

A shop reserves items before it asks the customer to pay. If the payment works, the reservation is committed and the stock stays lower. If not, the reservation is canceled and the items go back. Return the stock at the end.

`paid` is 0 if the payment failed. For a stock of 9, an order of 4 and a failed payment, return 9. If the order is larger than the stock, nothing is reserved and the stock stays as it is.

The starter forgets the reservation when the payment fails. Read the error, then deal with the `Hold` on every path. Use the methods and leave them unchanged.

### Hints
- On which path does the starter lose `hold`?
- `cancel` uses the hold up and returns the stock with the items back in it.
- `cancel` has a precondition. The contract of `reserve` gives you what you need for it.

### Starter
```rattle
#[total]
pub fn solve(stock: u8, order: u8, paid: u8) -> u8
    ensures { result ≡ cond (eqb paid 0) stock (cond (leb order stock) (stock - order) stock) }
{
    struct Hold {
        left: u8,
        taken: u8,
    }

    impl Hold {
        #[total]
        fn reserve(stock: u8, count: u8) -> Hold
            requires { count ≤ stock }
            ensures { (result.left + result.taken ≡ stock) × (result.taken ≡ count) }
        {
            Hold { left: stock - count, taken: count }
        }

        #[total]
        fn commit(self) -> u8
            ensures { result ≡ self.left }
        {
            let Hold { left, taken: _ } = self;
            left
        }

        #[total]
        fn cancel(self) -> u8
            requires { self.left + self.taken < 256 }
            ensures { result ≡ self.left + self.taken }
        {
            let Hold { left, taken } = self;
            left + taken
        }
    }

    if order > stock {
        return stock;
    }
    let hold = Hold::reserve(stock, order);
    if paid == 0 {
        return stock;
    }
    hold.commit()
}
```

### Solution
```rattle
#[total]
pub fn solve(stock: u8, order: u8, paid: u8) -> u8
    ensures { result ≡ cond (eqb paid 0) stock (cond (leb order stock) (stock - order) stock) }
{
    struct Hold {
        left: u8,
        taken: u8,
    }

    impl Hold {
        #[total]
        fn reserve(stock: u8, count: u8) -> Hold
            requires { count ≤ stock }
            ensures { (result.left + result.taken ≡ stock) × (result.taken ≡ count) }
        {
            Hold { left: stock - count, taken: count }
        }

        #[total]
        fn commit(self) -> u8
            ensures { result ≡ self.left }
        {
            let Hold { left, taken: _ } = self;
            left
        }

        #[total]
        fn cancel(self) -> u8
            requires { self.left + self.taken < 256 }
            ensures { result ≡ self.left + self.taken }
        {
            let Hold { left, taken } = self;
            left + taken
        }
    }

    if order > stock {
        return stock;
    }
    let hold = Hold::reserve(stock, order);
    if paid == 0 {
        return hold.cancel();
    }
    hold.commit()
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(stock, order, paid):
    return stock if paid == 0 or order > stock else stock - order

def cases():
    return [dict(zip(['stock', 'order', 'paid'], values)) for values in [
        (9, 4, 0),
        (9, 4, 1),
        (4, 9, 1),
        (4, 9, 0),
        (0, 0, 1),
        (255, 255, 1),
        (255, 255, 0),
    ]]

def build():
    return Problem(slug="settle_hold", title='Settle every reservation', difficulty="medium",
                   summary='Give back a linear reservation on the path that forgets it.',
                   params=['stock', 'order', 'paid'], reference=reference, functional_cases=cases)
```

### Editorial
The starter returns the right number on the failed path, and it is still wrong. A real shop would have sent the reservation to a database, and those four items would stay blocked forever. A test that looks only at the result wouldn’t notice.

The type notices because `Hold` can’t be dropped. The two ways to end one are `commit` and `cancel`, so each path has to pick one.

The contracts do the arithmetic. `reserve` promises that the two parts add up to the stock. So `cancel` returns exactly the old stock, and the sum fits in a byte.

```rattle
#[total]
pub fn solve(stock: u8, order: u8, paid: u8) -> u8
    ensures { result ≡ cond (eqb paid 0) stock (cond (leb order stock) (stock - order) stock) }
{
    struct Hold {
        left: u8,
        taken: u8,
    }

    impl Hold {
        #[total]
        fn reserve(stock: u8, count: u8) -> Hold
            requires { count ≤ stock }
            ensures { (result.left + result.taken ≡ stock) × (result.taken ≡ count) }
        {
            Hold { left: stock - count, taken: count }
        }

        #[total]
        fn commit(self) -> u8
            ensures { result ≡ self.left }
        {
            let Hold { left, taken: _ } = self;
            left
        }

        #[total]
        fn cancel(self) -> u8
            requires { self.left + self.taken < 256 }
            ensures { result ≡ self.left + self.taken }
        {
            let Hold { left, taken } = self;
            left + taken
        }
    }

    if order > stock {
        return stock;
    }
    let hold = Hold::reserve(stock, order);
    if paid == 0 {
        return hold.cancel();
    }
    hold.commit()
}
```

## Conserve what you pass around
id: linear_resources
minutes: 14
summary: Combine a linear type with contracts so that money is neither lost nor invented.
concepts: linear types, conservation, split and merge

A linear type stops you from losing a value. It doesn’t say anything about what is inside. A contract does. Put the two together and you can state a law such as “no operation creates or destroys money”.

```rattle
struct Coins {
    amount: u8,
}

#[total]
fn split(coins: Coins, part: u8) -> (Coins, Coins)
    requires { part ≤ coins.amount }
    ensures { (result.0.amount ≡ part) × (result.0.amount + result.1.amount ≡ coins.amount) }
{
    let Coins { amount } = coins;
    (Coins { amount: part }, Coins { amount: amount - part })
}

#[total]
fn merge(a: Coins, b: Coins) -> Coins
    requires { a.amount + b.amount < 256 }
    ensures { result.amount ≡ a.amount + b.amount }
{
    let Coins { amount: x } = a;
    let Coins { amount: y } = b;
    Coins { amount: x + y }
}

#[total]
fn deposit(coins: Coins) -> u8
    ensures { result ≡ coins.amount }
{
    let Coins { amount } = coins;
    amount
}

#[unconfined]
fn main() {
    let purse = Coins { amount: 50 };
    let (fare, rest) = split(purse, 20);
    let (tip, rest) = split(rest, 5);
    let driver = merge(fare, tip);
    println!("{} {}", deposit(driver), deposit(rest));
}
```

**Expected output**

```text
25 25
```

**Step by step**

1. `split` uses up one purse and returns two. The clause says that they add up to the old one.
2. `merge` does the reverse. It needs to know that the sum fits in a byte.
3. In `main` each purse is used exactly once. The second `split` takes the `rest` of the first and gives a new `rest`.
4. `deposit` is the only way out. Every coin that was created ends there.

**Who guards what**

| Mistake | Caught by |
|---|---|
| `rest` is forgotten | The type, since `Coins` is linear |
| `purse` is spent twice | The type, since the first use moves it |
| `split` hands out more than it got | The contract of `split` |
| Somebody writes `Coins { amount: 99 }` | Neither, inside the same module |

The last row needs a boundary. Put the type in a module of its own and keep the field private. Then only that module can create coins, and it is the only code that you have to read. In one file, as here, that is a convention.

**Where this pattern helps.** Tickets and seats, bytes in a buffer that is split and joined, tokens that allow a request, memory that an allocator hands out. In each case the total is fixed and the pieces move around.

**Predict** · What happens to a purse with 0 coins? May you forget it?

<details><summary>Show the reasoning</summary>

No. The type doesn’t know that the amount is 0. You could write a function `discard_empty` that takes a purse and asks for `coins.amount ≡ 0`. The caller then proves that nothing is lost.

</details>

## Pay and return the change
id: pay_exact
difficulty: hard
minutes: 20
summary: Split and merge linear purses so that a proof accounts for every coin.
concepts: linear types, conservation, contracts

A buyer with `purse` coins pays `price` to a shop that already has `till` coins. Return the shop’s new amount. If the buyer can’t pay, the whole purse goes back and the till stays as it is.

The three helpers are proved, but `split` promises too little, and `solve` loses coins. Fix both:

1. Strengthen the clause of `split` so that a caller knows both amounts.
2. Finish `solve`. Every purse has to end in `merge`, or in `deposit`, which here returns the amount.

`till + purse` always fits in a byte. For a purse of 30, a price of 12 and a till of 5, return 17.

### Hints
- Which purses exist after the call to `split`, and where should each one go?
- The buyer’s change also has to end somewhere. Bind the result of its `deposit` to a name such as `_change`.
- In the branch where the buyer can’t pay, `money` still exists. Use it up there too.

### Starter
```rattle
#[total]
pub fn solve(purse: u8, price: u8, till: u8) -> u8
    requires { purse + till < 256 }
    ensures { result ≡ till + cond (leb price purse) price 0 }
{
    struct Coins {
        amount: u8,
    }

    #[total]
    fn split(coins: Coins, part: u8) -> (Coins, Coins)
        requires { part ≤ coins.amount }
        ensures { result.0.amount ≤ coins.amount }
    {
        let Coins { amount } = coins;
        (Coins { amount: part }, Coins { amount: amount - part })
    }

    #[total]
    fn merge(a: Coins, b: Coins) -> Coins
        requires { a.amount + b.amount < 256 }
        ensures { result.amount ≡ a.amount + b.amount }
    {
        let Coins { amount: x } = a;
        let Coins { amount: y } = b;
        Coins { amount: x + y }
    }

    #[total]
    fn deposit(coins: Coins) -> u8
        ensures { result ≡ coins.amount }
    {
        let Coins { amount } = coins;
        amount
    }

    let money = Coins { amount: purse };
    let shop = Coins { amount: till };
    if price > purse {
        return deposit(shop);
    }
    let (payment, change) = split(money, price);
    deposit(merge(shop, payment))
}
```

### Solution
```rattle
#[total]
pub fn solve(purse: u8, price: u8, till: u8) -> u8
    requires { purse + till < 256 }
    ensures { result ≡ till + cond (leb price purse) price 0 }
{
    struct Coins {
        amount: u8,
    }

    #[total]
    fn split(coins: Coins, part: u8) -> (Coins, Coins)
        requires { part ≤ coins.amount }
        ensures { (result.0.amount ≡ part) × (result.0.amount + result.1.amount ≡ coins.amount) }
    {
        let Coins { amount } = coins;
        (Coins { amount: part }, Coins { amount: amount - part })
    }

    #[total]
    fn merge(a: Coins, b: Coins) -> Coins
        requires { a.amount + b.amount < 256 }
        ensures { result.amount ≡ a.amount + b.amount }
    {
        let Coins { amount: x } = a;
        let Coins { amount: y } = b;
        Coins { amount: x + y }
    }

    #[total]
    fn deposit(coins: Coins) -> u8
        ensures { result ≡ coins.amount }
    {
        let Coins { amount } = coins;
        amount
    }

    let money = Coins { amount: purse };
    let shop = Coins { amount: till };
    if price > purse {
        let _refund = deposit(money);
        return deposit(shop);
    }
    let (payment, change) = split(money, price);
    let _change = deposit(change);
    deposit(merge(shop, payment))
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(purse, price, till):
    if purse + till > 255:
        raise ValueError("requires purse + till < 256")
    return till + price if price <= purse else till

def cases():
    return [dict(zip(['purse', 'price', 'till'], values)) for values in [
        (30, 12, 5),
        (10, 12, 5),
        (12, 12, 0),
        (0, 0, 0),
        (0, 1, 255),
        (255, 255, 0),
        (100, 1, 155),
    ]]

def build():
    return Problem(slug="pay_exact", title='Pay and return the change', difficulty="hard",
                   summary='Split and merge linear purses so that a proof accounts for every coin.',
                   params=['purse', 'price', 'till'], reference=reference, functional_cases=cases)
```

### Editorial
Follow the purses. `money` becomes `payment` and `change`. `payment` and `shop` become one purse, and that one is deposited. `change` goes back to the buyer. On the other path `money` goes back whole. Each name is used exactly once on each path, which is what the compiler checks.

`merge` needs `till + price < 256`. That follows from `price ≤ purse` and the contract of `solve`, but only once `split` says that the payment is exactly `price`.

`solve` itself promises only the till. A stronger contract would return the change as well and say that the two add up to `purse + till`. That sentence, the total before equals the total after, is the one to look for when you review code that moves things around.

```rattle
#[total]
pub fn solve(purse: u8, price: u8, till: u8) -> u8
    requires { purse + till < 256 }
    ensures { result ≡ till + cond (leb price purse) price 0 }
{
    struct Coins {
        amount: u8,
    }

    #[total]
    fn split(coins: Coins, part: u8) -> (Coins, Coins)
        requires { part ≤ coins.amount }
        ensures { (result.0.amount ≡ part) × (result.0.amount + result.1.amount ≡ coins.amount) }
    {
        let Coins { amount } = coins;
        (Coins { amount: part }, Coins { amount: amount - part })
    }

    #[total]
    fn merge(a: Coins, b: Coins) -> Coins
        requires { a.amount + b.amount < 256 }
        ensures { result.amount ≡ a.amount + b.amount }
    {
        let Coins { amount: x } = a;
        let Coins { amount: y } = b;
        Coins { amount: x + y }
    }

    #[total]
    fn deposit(coins: Coins) -> u8
        ensures { result ≡ coins.amount }
    {
        let Coins { amount } = coins;
        amount
    }

    let money = Coins { amount: purse };
    let shop = Coins { amount: till };
    if price > purse {
        let _refund = deposit(money);
        return deposit(shop);
    }
    let (payment, change) = split(money, price);
    let _change = deposit(change);
    deposit(merge(shop, payment))
}
```

## Say what a canceled task leaves behind
id: cancel_safety
minutes: 14
summary: Prove what holds when a future is dropped halfway.
concepts: async, cancellation, canceled clause, atomic update

Dropping a future cancels it. Its code stops at the `await` where it was waiting, and nothing after that line runs. A timeout does this all the time. If the task had changed half of its data, that half stays.

An `async` function can promise what holds in that case, with a `canceled` clause.

```rattle
use std::future::Future;
use std::task::{Context, Poll, Waker};

#[derive(Drop)]
struct Pause {
    waited: bool,
}

impl Future for Pause {
    type Output = ();

    #[total]
    fn poll(&pin mut self, _context: &mut Context<'_>) -> Poll<()> {
        if self.waited {
            return Poll::Ready(());
        }
        self.waited = true;
        Poll::Pending
    }

    fn finish(pin self) {}
}

async fn move_one(from: &mut u8, to: &mut u8)
    requires { (0 < from.old) × (to.old < 255) }
    ensures { (from.new + 1 ≡ from.old) × (to.new ≡ to.old + 1) }
    canceled { (from.new ≡ from.old) × (to.new ≡ to.old) }
{
    Pause { waited: false }.await;
    *from -= 1;
    *to += 1;
}

fn poll_times(polls: u8) -> (u8, u8) {
    let mut from = 3;
    let mut to = 0;
    {
        let mut job = std::pin::pin!(move_one(&mut from, &mut to));
        let mut context = Context::from_waker(Waker::noop());
        for _ in 0..polls {
            if job.as_mut().poll(&mut context).is_ready() {
                break;
            }
        }
    }
    (from, to)
}

#[unconfined]
fn main() {
    println!("{:?} {:?}", poll_times(1), poll_times(2));
}
```

**Expected output**

```text
(3, 0) (2, 1)
```

**Step by step**

1. `Pause` is a future that isn’t ready the first time. It stands for a network reply.
2. `move_one` waits first and changes both numbers afterward. There is no `await` between the two changes, so nobody can stop it in between.
3. `poll_times(1)` polls once and drops the future at the end of the block. The numbers are still 3 and 0.
4. `poll_times(2)` lets the task finish. The numbers are 2 and 1.

The three clauses cover the three things a caller can meet:

| Clause | When it holds |
|---|---|
| `requires` | The caller proves it when it makes the future |
| `ensures` | The future became ready |
| `canceled` | The future was dropped before that |

**Break it.** Move `*from -= 1;` above the `await`. The program prints `(2, 0)` for one poll, and one item has vanished. The checker refuses that version, because the `canceled` clause is false at the `await`.

**Three ways to be safe**

- Do all waiting first, then change everything in one go, as here.
- Work on a copy, and write it back after the last `await`.
- Allow a partial state, and say in `canceled` exactly what it can be. Callers then know what they have to repair.

**Predict** · Would `canceled { from.new + to.new ≡ from.old + to.old }` also reject the broken version?

<details><summary>Show the reasoning</summary>

Yes. At the `await` the sum would be one too small. This clause is weaker than the one in the program, and it might be all that a caller needs: nothing is lost, although it could be in either place.

</details>

## Make a refill cancel-safe
id: cancel_refill
difficulty: hard
minutes: 18
summary: Reorder an async body until a canceled call changes nothing.
concepts: async, canceled, ordering

A pump refills a tank: it waits for a valve, then adds `amount`. Here the caller changes its mind and drops the job before it is polled, so the tank must still have its old level. Return the level at the end, which is `level`.

`refill` promises in its `canceled` clause that a dropped job changes nothing. The starter’s body breaks that promise, because it adds before it waits. Reorder the body, and leave the clauses as they are.

### Hints
- At which line can the job stop forever?
- What must be true of `tank` at that line, by the `canceled` clause?
- Move the change below the last `await`.

### Starter
```rattle
#[total]
pub fn solve(level: u8, amount: u8) -> u8
    requires { level + amount < 256 }
    ensures { result ≡ level }
{
    #[total]
    async fn refill<V: core::future::Future<Output = ()> + Drop>(tank: &mut u8, amount: u8, valve: V)
        requires { tank.old + amount < 256 }
        ensures { tank.new ≡ tank.old + amount }
        canceled { tank.new ≡ tank.old }
    {
        *tank += amount;
        valve.await;
    }

    let mut tank = level;
    let job = refill(&mut tank, amount, core::future::ready(()));
    drop(job);
    tank
}
```

### Solution
```rattle
#[total]
pub fn solve(level: u8, amount: u8) -> u8
    requires { level + amount < 256 }
    ensures { result ≡ level }
{
    #[total]
    async fn refill<V: core::future::Future<Output = ()> + Drop>(tank: &mut u8, amount: u8, valve: V)
        requires { tank.old + amount < 256 }
        ensures { tank.new ≡ tank.old + amount }
        canceled { tank.new ≡ tank.old }
    {
        valve.await;
        *tank += amount;
    }

    let mut tank = level;
    let job = refill(&mut tank, amount, core::future::ready(()));
    drop(job);
    tank
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(level, amount):
    if level + amount > 255:
        raise ValueError("requires level + amount < 256")
    return level

def cases():
    return [dict(zip(['level', 'amount'], values)) for values in [
        (7, 5),
        (0, 0),
        (0, 255),
        (255, 0),
        (100, 155),
    ]]

def build():
    return Problem(slug="cancel_refill", title='Make a refill cancel-safe', difficulty="hard",
                   summary='Reorder an async body until a canceled call changes nothing.',
                   params=['level', 'amount'], reference=reference, functional_cases=cases)
```

### Editorial
Every `await` is a place where the function may end without returning. So read each one as a hidden exit, and ask whether the state there is one you would hand to a caller.

`refill` works with any valve, and that is why the proof can’t assume that waiting is short. For a valve that is always ready the bug would never show up in a test.

`solve` proves its result from the `canceled` clause alone. It never looks at the body of `refill`.

```rattle
#[total]
pub fn solve(level: u8, amount: u8) -> u8
    requires { level + amount < 256 }
    ensures { result ≡ level }
{
    #[total]
    async fn refill<V: core::future::Future<Output = ()> + Drop>(tank: &mut u8, amount: u8, valve: V)
        requires { tank.old + amount < 256 }
        ensures { tank.new ≡ tank.old + amount }
        canceled { tank.new ≡ tank.old }
    {
        valve.await;
        *tank += amount;
    }

    let mut tank = level;
    let job = refill(&mut tank, amount, core::future::ready(()));
    drop(job);
    tank
}
```
